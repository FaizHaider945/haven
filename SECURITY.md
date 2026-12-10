# Haven security notes

Haven holds some of the most private things a person can write. This file lists what
protects that data, what Haven deliberately cannot do, and the known limits.
`tests/test_security.py` checks most of these automatically.

## What protects the user

| Area | Protection |
|---|---|
| Data at rest | Chats, journal and settings are encrypted (Fernet: AES-128-CBC + HMAC-SHA256) with a key derived from the passphrase by **scrypt N=2^17, r=8, p=1** (OWASP-recommended). Older vaults are re-encrypted automatically on the next unlock. Only timestamps and random session ids are stored in the clear. |
| Passphrase | Never stored. After 3 wrong tries, each try waits 2, 4, 8 … up to 30 seconds. Forgotten passphrase = data cannot be recovered by anyone. |
| Files | The data folder is private to the user (`%APPDATA%\Haven` on Windows, mode 700 elsewhere). SQLite `secure_delete` is on. "Delete all my data" removes the database and its journal files. |
| AI model | `llm.py` refuses any model server that isn't on this computer (loopback only) and ignores proxy settings, so conversations cannot be routed elsewhere. |
| Internet | The only network feature is the optional character **Search online**: HTTPS only, sends just the character name to Wikipedia, only after the user agrees, response capped at 512 KB, result shown to the user for review. Turn it off entirely with `HAVEN_NO_ONLINE=1`. |
| Modern window | The page is loaded as a string (no local web server for other programs to reach). Its Content-Security-Policy blocks all network access, `eval` and external content. All text from users, the AI and files is inserted with `textContent`, never as HTML, so injected code is shown as plain text and never runs. Only the listed `Api` methods are callable, and each checks its inputs (types, lengths, allowed values). |
| Pictures | Wallpapers are checked by their real file signature (not the extension), limited to 25 MB and 80 megapixels (blocks "decompression bomb" images), and re-encoded before display. |
| Safety | Crisis detection runs in the app, before and independent of the model, and tolerates typos. Medication-dose replies are replaced. Characters can't override the safety rules. No opinions on politics or religion. |
| Exercises & check-ins | Exercise answers are never stored: they are checked for crisis signs, then discarded. Only "completed exercise X, helpful 1-5" and questionnaire answers are saved, encrypted. The PHQ-9 self-harm question shows the crisis card whatever the total score. |
| Locking | A Lock button and automatic lock after 10 minutes without activity close the vault and drop the key; the screen is cleared. Locking is refused mid-reply so nothing is half-written. |
| Young people | Age group is asked at setup (stored encrypted, set once). Under-13s get no account. Teen mode adds stricter model rules, youth helplines, blocks custom characters and online search, and replaces any sexual reply. |
| Safety plan & crisis memory | The safety plan and the time of the last crisis are stored encrypted. The plan is given to the model only while someone may be at risk, clearly framed as the user's own notes (not instructions), and every field is length-capped. |
| Code | No `eval`/`exec`, no shell commands, no pickle, no telemetry, no analytics, no logging of user text. |

## Known limits (be honest with users)

- While Haven is open and unlocked, decrypted text is in memory. Malware or someone with full access to the unlocked PC can read the screen or memory. Encryption protects the data when Haven is closed.
- Ollama listens on `127.0.0.1:11434`, so other programs on the same PC can also use the model (they can't see Haven's data). Never set `OLLAMA_HOST=0.0.0.0`.
- Anyone who can change the user's environment variables can set `HAVEN_ALLOW_REMOTE=1`. That person already controls the account.
- Age is self-declared. An offline app cannot verify it; teen mode is a safety net, not a guarantee. Under-13 users who lie about their age are not detected.
- Auto-lock runs in the app window; if Haven is minimized for under 10 minutes, it stays unlocked. Lock it yourself on shared computers.
- The AI can still make mistakes. The safety layer is a strong net, not a guarantee. For a public release, add a second local safety model (for example Llama Guard 3 1B) and a large test set of risky messages.

## Release checklist

1. `python -m unittest discover -s tests` passes.
2. `pip install pip-audit && pip-audit -r requirements.txt` shows no known vulnerabilities.
3. Pin exact dependency versions with hashes for the installer (`pip-compile --generate-hashes`).
4. Sign the Windows installer so users can tell it's really yours.
5. Re-check every number in `helplines.json`.
6. Have a clinician review prompts, the crisis text and the research library.

## Reporting a problem

If you find a security issue, please report it privately to the maintainer rather than in a public issue.
