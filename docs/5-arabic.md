# 5. Arabic videos

The kit joins Arabic letters, sets the direction, and keeps English words in the right order inside Arabic lines. The writing is up to you.

## Wording

- **Write the way people speak.** Use the dialect of your audience, not formal Arabic. The examples use Egyptian.
- **Leave out diacritics (tashkeel)** on screen and in captions. The kit removes them from captions and the check fails if they appear anywhere else on screen.
- **Keep product words the way people say them.** Terms like CV, PDF, email and design are usually said in English.
- **Do not translate the English script word for word.** Rebuild the hook so it sounds natural.
- Keep voice lines short. Arabic narration often runs longer than the English version of the same video.

## Voice

| Voice | Accent |
|---|---|
| `ar-EG-ShakirNeural` | Egyptian, male |
| `ar-EG-SalmaNeural` | Egyptian, female |

For others, run `edge-tts --list-voices` and look for names that start with `ar-`.

If a word is spoken wrongly:

1. Try another word. That is usually the quickest fix.
2. Or keep the on-screen spelling and change only what the voice reads:

```json
"pronounce": { "SQL": "سيكوال" }
```

3. Or add diacritics to that word in `say`. The voice reads them, and the captions leave them out.

## Before posting

Ask a native speaker to listen once. AI voices still make mistakes that no automatic check can hear.
