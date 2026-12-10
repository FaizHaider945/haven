"""Tiny retrieval over the self-help library (BM25, no extra RAM for embeddings).

Each file in knowledge_base/ is Markdown:
    # Title
    tags: comma, separated, keywords
    body...
"""

import math
import re
from dataclasses import dataclass
from pathlib import Path

_TOKEN = re.compile(r"[a-z]+")
_STOP = set(
    "a an the and or but if then so to of in on at for with from by about as is are was were be "
    "been being am i me my you your it its this that these those we they them he she his her "
    "do does did have has had not no can could would should will just really very feel feeling "
    "like what how why when where which who all any some more most much too also get got".split()
)


def _stem(word: str) -> str:
    for suffix in ("ingly", "ing", "edly", "ed", "ies", "es", "s", "ly"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def tokenize(text: str) -> list[str]:
    return [_stem(w) for w in _TOKEN.findall(text.lower()) if w not in _STOP]


@dataclass
class Note:
    title: str
    tags: list[str]
    body: str
    evidence: str = ""   # how strong the research is, in plain words
    sources: str = ""    # studies the note is based on

    def as_context(self) -> str:
        parts = [f"## {self.title}"]
        if self.evidence:
            parts.append(f"Evidence: {self.evidence}")
        if self.sources:
            parts.append(f"Sources: {self.sources}")
        parts.append(self.body.strip())
        return "\n".join(parts)


class KnowledgeBase:
    K1, B = 1.5, 0.75

    def __init__(self, folder: Path):
        self.notes: list[Note] = []
        self._docs: list[list[str]] = []
        for path in sorted(Path(folder).glob("*.md")):
            note = self._parse(path.read_text(encoding="utf-8"))
            self.notes.append(note)
            # Title and tags count extra so they dominate matching.
            weighted = f"{note.title} {note.title} " + " ".join(note.tags * 3) + " " + note.body
            self._docs.append(tokenize(weighted))
        n = len(self._docs) or 1
        self._avgdl = sum(map(len, self._docs)) / n
        df: dict[str, int] = {}
        for doc in self._docs:
            for term in set(doc):
                df[term] = df.get(term, 0) + 1
        self._idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    @staticmethod
    def _parse(text: str) -> Note:
        """# Title, then optional 'tags:', 'evidence:' and 'sources:' lines, then the body."""
        lines = text.strip().splitlines()
        title = lines[0].lstrip("# ").strip()
        meta = {"tags": "", "evidence": "", "sources": ""}
        start = 1
        while start < len(lines):
            key, _, value = lines[start].partition(":")
            if key.strip().lower() in meta and value:
                meta[key.strip().lower()] = value.strip()
                start += 1
            else:
                break
        tags = [t.strip() for t in meta["tags"].split(",") if t.strip()]
        return Note(title, tags, "\n".join(lines[start:]).strip(), meta["evidence"], meta["sources"])

    def search(self, query: str, k: int = 2, min_score: float = 2.0) -> list[Note]:
        terms = tokenize(query)
        scored = []
        for note, doc in zip(self.notes, self._docs):
            score = 0.0
            for term in terms:
                tf = doc.count(term)
                if tf:
                    norm = tf + self.K1 * (1 - self.B + self.B * len(doc) / self._avgdl)
                    score += self._idf.get(term, 0) * tf * (self.K1 + 1) / norm
            if score >= min_score:
                scored.append((score, note))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [note for _, note in scored[:k]]
