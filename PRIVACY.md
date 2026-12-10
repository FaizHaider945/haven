# Haven privacy policy

Last updated: 9 December 2026 · Contact: [your email]

**Short version: Haven does not collect your data. Everything you type, say or record in Haven stays on your own computer, encrypted with your passphrase. We can't see it, and we don't want to.**

## What Haven stores, and where

Haven saves these things **only on your computer**, in `%APPDATA%\Haven`:

- your chats, mood check-ins, self-check answers, practice streaks, safety plan and settings
- an optional wallpaper picture you choose

They are encrypted with a key made from your passphrase (scrypt key derivation, then Fernet: AES-128 encryption with an HMAC-SHA256 integrity check). Without your passphrase nobody can read them, including the people who make Haven. If you forget your passphrase, your data cannot be recovered.

If Haven crashes, it may save a technical error report to `%LOCALAPPDATA%\Haven\logs\crash.txt`. It contains no chats or personal details, and it stays on your computer unless you choose to send it to us.

## What Haven does not do

- No accounts, sign-ups, analytics, tracking, advertising or telemetry.
- No selling or sharing of any data with anyone. Haven never sends your chats, moods or voice anywhere.
- No audio recordings. Voice typing and read-aloud run on your computer; the audio is processed in memory and then discarded.

## When Haven uses the internet

The AI and the voices run on your computer. Haven only goes online when you click a button for it:

| You click | What happens | What is sent |
| --- | --- | --- |
| Get Ollama | Opens ollama.com's download page in your normal web browser | Nothing from Haven |
| Download the AI model | The Ollama app on your computer downloads the Llama 3.2 model from Ollama's servers | The model's name |
| Download voices | Haven downloads two voice files from GitHub | Nothing about you |
| Search online (custom characters) | Haven asks Wikipedia for a short summary of a character's name | Only the name you typed |

Those websites have their own privacy policies (Ollama, GitHub, Wikipedia). Like any website, they can see your computer's internet address when it connects. After setup you can use Haven with the internet switched off.

## Children

Haven is not for children under 13, and it does not let them create an account. People aged 13–17 get a teen mode with extra protections. Haven may not be suitable for some young people.

## Your choices

- **Delete everything:** Personalize → "Delete all my data" (near the bottom of the page).
- **Uninstall:** Windows Settings → Apps → Haven. The uninstaller asks whether to delete your private data too.

## Changes

If this policy changes, the new version will be published with the release notes on Haven's GitHub page. Haven is open source, so anyone can check what the code does.
