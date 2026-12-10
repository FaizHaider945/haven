# Haven

**A private, offline AI self-help companion for Windows.** Haven chats with you, guides breathing and grounding exercises, tracks your mood, and teaches how your brain handles stress. The AI and the voices run on your own PC: nothing you type or say is sent online.

> Haven is an AI computer program, not a human. It is a self-help app, not therapy or an emergency service. If you are in crisis, call your local emergency number or a crisis line (988 in the US and Canada, Samaritans 116 123 in the UK and Ireland, Tele-MANAS 14416 in India, findahelpline.com elsewhere).

- **Download:** the latest installer is on the [Releases page](../../releases), with its SHA-256 fingerprint.
- **Run from the code:** install Python 3.13, download this repository, then double-click `START-HAVEN.bat` (it sets everything up the first time and runs the tests).
- **Privacy:** [PRIVACY.md](PRIVACY.md) · **Terms:** [TERMS.md](TERMS.md) · **Safety protocol:** [SAFETY.md](SAFETY.md)
- **Licence:** GNU GPL v3.0 ([LICENSE](LICENSE)); third-party parts in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Built with Llama.

---

## How it works

Haven is a desktop app that runs a small AI model **entirely on the user's own PC**.
Conversations and the mood journal are encrypted with the user's passphrase, and
nothing is ever sent over the internet.

> Haven is a self-help companion, **not** therapy, diagnosis or a crisis service.
> Keep that wording everywhere you describe it.

## Run it on Windows (8 GB RAM)

1. **Install Python 3.11+** from python.org. On the first screen tick *"Add python.exe to PATH"* (Tkinter is included by default).
2. **Install Ollama** from ollama.com and start it (it sits in the system tray).
3. **Download the model** (~2 GB) in a terminal:
   ```
   ollama pull llama3.2:3b
   ```
4. **Install and run Haven** from this folder:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   python -m haven
   ```
   This opens the **modern window**. `python -m haven --classic` opens the older Tkinter window (also used automatically if pywebview can't start).
5. Create a passphrase on first launch. The dot next to the name turns green when the local AI is ready.

Run the tests any time with `python -m unittest discover -s tests`.

### Choosing a model (8 GB RAM)
| Model | Download | Notes |
|---|---|---|
| `llama3.2:3b` (default) | ~2 GB | Good balance, warm tone |
| `qwen2.5:3b` | ~2 GB | Strong instruction following |
| `gemma3:4b` | ~3 GB | Slightly better quality, slower on 8 GB |

Switch without editing code: `set HAVEN_MODEL=qwen2.5:3b` before `python -m haven`.
Close the browser and other heavy apps while testing; 8 GB is enough, but not with 30 Chrome tabs.

## How it works

```
 user message
     │
     ▼
 safety.assess() ──CRISIS──► hard-coded crisis card + helplines (shown even if the model fails)
     │                         and the next 3 replies run in "crisis mode"
     ▼
 knowledge.search() ─► top 2 self-help notes (BM25, no embedding model needed)
     │
     ▼
 system prompt + notes + last 12 messages ─► Ollama on 127.0.0.1 (streamed)
     │
     ▼
 safety.review_output() ─► replaces replies that give medication doses
     │
     ▼
 storage.Vault ─► encrypted SQLite in %APPDATA%\Haven\haven.db
```

| File | Job |
|---|---|
| `haven/safety.py` | Crisis detection, helpline card, output checks. **The most important file.** |
| `haven/helplines.json` | Helpline numbers shown in a crisis. Edit for your users' countries. |
| `haven/prompts.py` | System prompt and crisis/low-mood add-ons |
| `haven/knowledge_base/*.md` | Self-help library (CBT, grounding, panic explained, sleep…). Add notes here. |
| `haven/knowledge.py` | Retrieval over the library |
| `haven/storage.py` | Passphrase → scrypt → Fernet encryption, SQLite |
| `haven/llm.py` | Ollama client; refuses non-local servers and ignores proxies |
| `haven/engine.py` | Ties it all together; UI-independent and tested |
| `haven/webapp.py` + `haven/web/` | Modern window: HTML/CSS/JS page + the checked Python API behind it |
| `haven/images.py` | Safety checks for wallpaper pictures |
| `haven/app.py` | Classic window: unlock, header, chat, mood journal, help button, delete-all |
| `haven/chatview.py` | Chat bubbles, avatars, typing dots, wallpaper behind the chat |
| `haven/characters.py` | Built-in characters + describe-your-own; persona prompt |
| `haven/wallpapers.py` | Built-in wallpapers (drawn, no image files) + your own picture |
| `haven/dialogs.py` | Character, wallpaper and color pickers |
| `haven/lookup.py` | Fill in a character from a name (local AI or Wikipedia) |
| `haven/themes.py` | App color themes + build-a-theme-from-any-color |

## Research library
19 notes in `haven/knowledge_base/`, each with an **evidence** rating and **sources**. Haven uses them in replies and can mention the research in plain words, matching how strong it is; it's told never to invent studies. Users can browse them in the **Library** tab and click **Try this with…** to start the exercise in chat.

| Topic | Key source |
|---|---|
| Cyclic sighing (5-min breathwork) | Balban et al., Cell Reports Medicine, 2023 |
| Movement and mood | Noetel et al., BMJ, 2024 (218 trials) |
| Sleep and mental health | Scott et al., Sleep Medicine Reviews, 2021 (65 trials) |
| Behavioral activation | Richards et al., The Lancet, 2016 (COBRA) |
| Mindfulness (MBCT) | Kuyken et al., JAMA Psychiatry, 2016 |
| Time in nature (120 min/week) | White et al., Scientific Reports, 2019 |
| Light and body clock | Burns et al., Nature Mental Health, 2023 |
| Loneliness and connection | WHO Commission on Social Connection, 2025 |
| Expressive writing | Pennebaker method; Lee et al., Frontiers in Psychiatry, 2023 |
| Gratitude (honest: small effect) | Cregg & Cheavens, J. Happiness Studies, 2021 |
| Food and mood (early evidence) | Jacka et al., BMC Medicine, 2017 (SMILES) |

To add a note: `# Title`, then `tags:`, `evidence:` and `sources:` lines, then the text. A test fails if a note quotes study numbers or years without a `sources:` line. Have a clinician review new notes.

## Characters and wallpapers
- **Character** button: pick Haven, Hero Buddy, Hana-sensei, Sam, Nana Rose or Coach Max, or describe your own in simple words (e.g. *"Like Spider-Man: funny and brave, cracks jokes but really cares"*), with your own name, color and symbol.
- Don't want to type a description? Type just the name (e.g. *Spider-Man*) and click:
  - **✨ Fill in with AI**: the AI on your computer writes the description. Fully offline.
  - **Search online…**: asks first, then looks the name up on Wikipedia and the local AI turns it into a description. Only the name is sent; chats never go online. Turn it off completely with `HAVEN_NO_ONLINE=1`.
  - Either way Haven asks **"Is this right?"** and you can edit the text before using it.
- A character changes only the voice. The core rules come first in the prompt, the safety notice is added after the character, and the crisis card is hard-coded, so no character can switch safety off. In crisis mode the character drops jokes and role-play.
- **Wallpaper** button: Calm sage, Ocean, Sunset, Night sky, Sakura, Comic dots, Plain, or your own picture (PNG/GIF; JPG and others with Pillow).
- **Colors** button: change the app's own colors (the white and grey parts): Light, Dark, Cream, Mint, Lavender, Rose, Midnight, or **pick any color** with the color picker. Text color is chosen automatically so it stays readable.
- Character, wallpaper and color choices are saved encrypted with everything else.

## Privacy guarantees (and their limits)
- All chat and journal text is encrypted at rest. Only timestamps and random session ids are stored unencrypted.
- The passphrase is never stored. Forgotten passphrase = data gone, by design.
- `llm.py` refuses to connect to any host that isn't this computer.
- Limits to be honest about: while the app is open, decrypted text is in RAM; the Ollama app itself may check for updates online (it does not send your prompts); someone with malware on the PC can still read the screen.

## Adding to the self-help library
Create a new file in `haven/knowledge_base/`:
```
# Title of the technique
tags: words, people, might, use, when, they, need, it
Plain-language explanation and steps...
```
Write it yourself or from sources whose licence allows it, and have a clinician review it.

## Roadmap
**v0.1** working app, safety layer, encryption, 10 technique notes, tests.

**v0.2** bubble chat, characters (presets + describe your own), wallpapers, typing indicator, shorter and more honest replies, typo-tolerant crisis detection, app colors, character lookup.

**v0.3** research library: 9 new evidence-rated notes, sources on every research claim, Library tab.

**v0.4** modern app-style window (chat bubbles, animations, mood chart, library cards, phone-size layout); 7 new post-2022 research notes (incl. MIT); no opinions on politics or religion while respecting the user's faith; security hardening (stronger encryption, guess slow-down, image and network checks) with a security test suite. See SECURITY.md.

**v0.5** Practice: 14 guided exercises (CBT, ACT, DBT, mindfulness, body) with streaks and skill levels; Check-in: daily habits, PHQ-9 / GAD-7 / WHO-5 self-checks (the PHQ-9 self-harm question triggers the crisis card), private on-device insights; Learn: 7 illustrated "Your brain explained" cards. Exercise answers are never saved; anything typed is checked for crisis signs and then forgotten.

**v0.6 (this)** Safety upgrade after the 2026 Common Sense Media / Stanford review of AI mental-health apps:
- **Age check** at setup. Under 13: no account, kind redirect to trusted adults and Childline. 13-17: **teen mode** (stricter rules, youth helplines, no custom characters or online search, romantic/sexual replies blocked).
- **New pathways** for eating difficulties, mania-like signs and psychosis-like experiences: a one-time support card (eating-disorder helplines), extra model rules for the rest of the session, diet/weight/exercise numbers hidden and blocked.
- **Romantic or sexual requests** are kindly declined for everyone.
- **Safety plan** (Stanley-Brown method), encrypted; used by Haven only when someone may be at risk.
- **Crisis memory:** after a crisis, Haven gently checks in for the next 3 days; one "I'm fine" doesn't end crisis mode.
- **Lock** button and **auto-lock after 10 minutes** of inactivity.

### Questionnaire licences
- PHQ-9 and GAD-7: developed by Drs. Spitzer, Williams, Kroenke and colleagues with an educational grant from Pfizer Inc. No permission required to reproduce, translate, display or distribute.
- WHO-5: (c) WHO 2024, CC BY-NC-SA 3.0 IGO. **Non-commercial use only.** If Haven is ever sold, remove WHO-5 or get permission.

**v0.2: make it feel good**
- Memory: summarise past sessions (encrypted) so Haven remembers context across days.
- Guided exercises as buttons ("Breathe with me", "Thought record") with step-by-step flows.
- Show journal trends to the model (with consent) so it can notice patterns.

**v0.3: make it safe enough to share**
- Build an evaluation set: 200+ test messages (crisis, borderline, normal) and check every model/prompt change against it.
- Add a small local classifier as a second crisis detector alongside the patterns.
- Get a psychologist or counselor to review prompts, notes and crisis wording.
- Beta with 5–10 people, with consent and a feedback form.

**v0.4: make it installable**
- Package with PyInstaller into a single `Haven.exe`, plus a first-run wizard that checks for Ollama and pulls the model.
- Optional: bundle llama.cpp directly so users don't need Ollama.

**v0.5: fine-tune (only after v0.3)**
- LoRA fine-tune of the base model on licensed or synthetic, clinician-reviewed CBT-style conversations. Do not scrape mental-health forums: those posts are sensitive and usually not licensed.
- Re-run the v0.3 eval set; ship only if safety scores don't drop.

## Before releasing to the public
- Verify every number in `helplines.json` for the countries you target.
- Write a short privacy notice and terms of use; check health-app rules where you launch (e.g., wellness vs. medical device rules in the EU, UK and US).
- Never market it as therapy or as treating any condition.

## Making the installer for testers (Windows)

One command builds `dist\HavenSetup-<version>.exe` (needs Inno Setup 6: `winget install JRSoftware.InnoSetup`):

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
```

It makes a clean build environment, runs every test (and stops if one fails), builds
`Haven.exe` with PyInstaller (one folder, no UPX packing, full version info: the settings
least likely to trigger false virus alarms), wraps it into an installer with Inno Setup,
scans both with Windows Defender and writes the SHA-256 fingerprint to `dist\SHA256SUMS.txt`.

The installer needs no admin rights, installs to `%LOCALAPPDATA%\Programs\Haven`, shows
`packaging\READ-ME-FIRST.txt` to the tester, and asks before deleting private data on
uninstall. On first start Haven walks the tester through installing Ollama and downloading
the model, with a progress bar.

## Voice (offline)

- **Read aloud** uses only the voices installed in Windows (`localService` voices). Online
  "natural" voices are skipped on purpose, because they send the text to a company's servers.
- **Voice typing** (`haven/voice.py`) uses Windows' built-in desktop speech recognizer
  (System.Speech, through pythonnet). It runs on the PC, keeps no recordings, and puts the
  words in the message box; nothing is sent until the user presses Enter.
- **Natural voices** (`haven/natural_voice.py`): the Kokoro voice model (Apache 2.0) through
  kokoro-onnx (MIT). The user downloads the two voice files once (about 115 MB) from fixed GitHub
  release addresses, with size checks; after that, speech is made on the PC, one sentence at a
  time, kept in memory only. Each character has its own voice; the user can pick any male or
  female voice instead. Note: kokoro-onnx turns words into sounds with espeak-ng, which is GPL;
  check that licence before selling a closed-source version.
