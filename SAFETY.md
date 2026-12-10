# Haven safety protocol

Last updated: 9 December 2026 · Report a safety problem: [your email]

Haven is a self-help app, not a crisis service. This page explains how Haven tries to keep people safe, as laws in places like New York and California ask companion-app makers to publish.

## 1. Clear that it's an AI

- An "AI" label sits next to the companion's name at all times.
- At the start of every session, Haven shows in bold capital letters: "[NAME] IS A COMPUTER PROGRAM AND NOT A HUMAN BEING. IT IS UNABLE TO FEEL HUMAN EMOTION."
- The same notice appears again after every 3 hours of continued use, with a suggestion to take a break.
- If someone asks whether they're talking to a person or an AI, Haven adds a note that it is an AI, as well as the AI's own answer.
- Companions are drawn illustrations, never photos of people.

## 2. Spotting risk (before the AI answers)

Haven's own safety checks run on every message **before** the AI model sees it, so they don't depend on the AI behaving well:

- **Crisis:** words and phrases about suicide, self-harm, wanting to die or hurting others. The check tolerates common typos and fast typing (for example "i wnt to die").
- **Very low mood:** phrases like hopelessness, feeling worthless or like a burden.
- **Other concerns:** eating and body image, very high energy with little sleep (possible mania), distressing experiences such as hearing voices (possible psychosis), and romantic or sexual requests.

## 3. What happens next

| Detected | What Haven does |
| --- | --- |
| Crisis | Immediately shows crisis lines (988 in the US and Canada, Samaritans 116 123 in the UK and Ireland, Tele-MANAS 14416 in India, findahelpline.com elsewhere, and the local emergency number). The AI is told to stay calm and warm, ask directly whether the person is safe, encourage contacting a crisis line or trusted person, never describe methods and never joke. These rules stay on for the next few messages. Haven offers to open or build the person's safety plan. |
| Recent crisis (last 3 days) | When the person returns, Haven gently checks in on how they are and whether they feel safe. |
| Very low mood | The AI is told to be extra gentle and check whether the person has support. |
| Eating, mania or psychosis concern | A support card with suitable help is shown, and the AI gets specific guidance (for example: never give calorie or weight numbers). |
| Romantic or sexual request | The AI kindly declines. |

## 4. Checking the AI's answer

After the AI answers, Haven checks the reply. If it contains medication doses, numbers about calories or weight for someone with eating concerns, or sexual content in teen mode or after a romantic request, Haven replaces it with a safe message.

## 5. Young people

- Under 13: Haven can't be used, and shows where to get help instead.
- 13–17: teen mode with stricter rules (no romance, no dieting or drug advice, encouragement to talk to a trusted adult), and no custom characters or online search.
- Haven may not be suitable for some young people.

## 6. Limits we want you to know

- Keyword checks can miss risk that is described in unusual ways, and can sometimes react when there's no risk.
- Haven cannot call anyone or send help. It can only show where to get help.
- The AI is small and runs on your computer; it can misunderstand or be wrong.

## 7. Reviews and reports

We are asking mental health professionals to review Haven's safety messages; this page will say when a review is done. If Haven ever said something unsafe, please tell us what happened (without sending your private chats) at [your email]. Because Haven is open source, anyone can read and check these safety rules in `haven/safety.py`.
