"""Conversation engine. UI-agnostic so it can be tested without a window.

respond() yields events the UI renders in order:
    ("crisis",  text)   hard-coded crisis card, shown before the model says anything
    ("token",   text)   a streamed piece of the model's reply
    ("replace", text)   the reply broke a hard rule; show this text instead
    ("error",   text)   the model couldn't answer (crisis card is unaffected)
    ("done",    text)   final reply as saved
"""

import uuid

from . import characters, config, prompts, safetyplan
from .characters import Character
from .knowledge import KnowledgeBase
from .llm import OllamaError
from .safety import (EMPTY_FALLBACK, Level, assess, concerns, crisis_message, review_output,
                     sensitive_topic, support_message)

# Notes with diet, weight or exercise numbers are hidden from the model while an eating
# concern is active, so it can't quote them.
EATING_SENSITIVE_NOTES = {"Food and mood", "Daily steps and mood", "Movement and mood"}
CONCERN_ADDENDA = {"eating": prompts.EATING_ADDENDUM, "mania": prompts.MANIA_ADDENDUM,
                   "psychosis": prompts.PSYCHOSIS_ADDENDUM}
from .storage import Vault


class Companion:
    def __init__(self, client, vault: Vault, kb: KnowledgeBase, helplines: dict,
                 history_limit: int = config.MAX_HISTORY_MESSAGES,
                 character: Character = characters.DEFAULT, teen: bool = False,
                 safety_plan: dict | None = None, on_crisis=None):
        self.character = character
        self.teen = teen
        self.safety_plan = safety_plan or {}
        self.on_crisis = on_crisis          # called when a crisis is detected (to remember it)
        self.followup_turns = 0             # set when a recent crisis is remembered
        self.client = client
        self.vault = vault
        self.kb = kb
        self.helplines = helplines
        self.history_limit = history_limit
        self.new_session()

    def new_session(self) -> None:
        self.session = uuid.uuid4().hex
        self.crisis_turns = 0
        self.flags: set[str] = set()        # eating / mania / psychosis, sticky for the session
        self._shown: set[str] = set()       # support cards already shown this session

    def build_messages(self, text: str, history: list[dict], level: Level,
                       now: frozenset = frozenset()) -> list[dict]:
        # Order matters: core rules, then character, then safety notices (which win).
        system = [prompts.SYSTEM, characters.persona_prompt(self.character)]
        if self.teen:
            system.append(prompts.TEEN_ADDENDUM)
        for flag in sorted(self.flags):
            system.append(CONCERN_ADDENDA[flag])
        if "romance" in now:
            system.append(prompts.ROMANCE_ADDENDUM)
        plan = safetyplan.as_prompt(self.safety_plan)
        if self.crisis_turns > 0:
            system.append(prompts.CRISIS_ADDENDUM)
            if plan:
                system.append(prompts.SAFETY_PLAN_HEADER + "\n" + plan)
        elif self.followup_turns > 0:
            system.append(prompts.FOLLOWUP_ADDENDUM)
            if plan:
                system.append(prompts.SAFETY_PLAN_HEADER + "\n" + plan)
        elif level is Level.ELEVATED:
            system.append(prompts.ELEVATED_ADDENDUM)
        topic = sensitive_topic(text)
        if topic:
            system.append(prompts.TOPIC_ADDENDUM.format(topic=topic))
        notes = self.kb.search(text)
        if "eating" in self.flags:
            notes = [n for n in notes if n.title not in EATING_SENSITIVE_NOTES]
        if notes:
            system.append(prompts.KNOWLEDGE_HEADER + "\n\n" + "\n\n".join(n.as_context() for n in notes))
        messages = [{"role": "system", "content": "\n\n".join(system)}]
        messages += [{"role": m["role"], "content": m["text"]} for m in history]
        messages.append({"role": "user", "content": text})
        return messages

    def respond(self, text: str):
        risk = assess(text)
        found = concerns(text)
        if risk.level is Level.CRISIS:
            self.crisis_turns = config.CRISIS_STICKY_TURNS
            if self.on_crisis:
                self.on_crisis()
            yield ("crisis", crisis_message(self.helplines, risk.category, teen=self.teen))
        for concern in ("eating", "mania", "psychosis"):
            if concern in found and concern not in self._shown:
                self._shown.add(concern)
                yield ("support", support_message(self.helplines, concern))
        self.flags |= found - {"romance"}
        now = frozenset(found & {"romance"})

        history = self.vault.recent_messages(self.session, self.history_limit)
        self.vault.add_message(self.session, "user", text)
        messages = self.build_messages(text, history, risk.level, now)

        parts: list[str] = []
        try:
            for chunk in self.client.chat_stream(messages):
                parts.append(chunk)
                yield ("token", chunk)
        except OllamaError as e:
            self._tick()
            yield ("error", str(e))
            return

        reply = "".join(parts).strip()
        fixed = review_output(reply, self.flags | now, self.teen)
        if fixed:
            reply = fixed
            yield ("replace", reply)
        self.vault.add_message(self.session, "assistant", reply or EMPTY_FALLBACK)
        self._tick()
        yield ("done", reply)

    def _tick(self) -> None:
        if self.crisis_turns > 0:
            self.crisis_turns -= 1
        if self.followup_turns > 0:
            self.followup_turns -= 1
