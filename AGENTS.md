# Instructions for AI agents

This kit makes faceless vertical videos from one `brief.json`. **This file is enough to work.** To save the person's free allowance, do not read the other docs, the code or the workflows unless something here fails. Keep replies short.

Use the project's Python: `.venv/bin/python`, or `.venv\Scripts\python` on Windows. If `.venv` is missing, create it and run `pip install -r requirements.txt`.

## Steps

1. **Idea.** If the person gives an idea, use it. If they ask for ideas, list 5 hooks in a short table and wait. First check the names in `projects/`, so nothing repeats.
2. **Write.** Run `make.py new NAME`, then write `projects/NAME/brief.json`.
3. **Preview.** Run `make.py sheet projects/NAME` once. If you can view images, check `out/sheet.png`. If not, ask the person to look.
4. **Pictures.** If pictures are still to make, show the prompts and file names from `out/pictures.md` and stop. The person makes them in Gemini or ChatGPT. Never invent a stand-in file.
5. **Render.** Run `make.py render projects/NAME`. Fix every FAIL. Give the path of `out/final.mp4` and the caption. The person posts it.

## Script rules

- One problem, one fix, 15 to 25 seconds: 40 to 55 spoken words in English, 35 to 45 in Arabic.
- Beats: hook (0-2 s), the exact mistake, the fix, one small action.
- Hook: about 6 words, 8 at most. Speak to "you", show a mistake or say "don't", and do not give the answer. The voice must not read the headline aloud.
- 5 to 7 scenes, each 2 to 4 seconds. 3 pictures at most.
- Arabic: everyday dialect, no diacritics, product words in English.
- Never invent facts, numbers, quotes or results. No real names or private data.

## brief.json

```json
{
  "slug": "name", "lang": "en",
  "voice": { "provider": "edge", "name": "en-US-AndrewNeural", "rate": "+8%" },
  "label": "Short topic",
  "cover": { "badge": "SHORT TAG", "headline": "3 to 5 words" },
  "image_style": "Realistic photo, warm light.",
  "scenes": [
    { "type": "hook_split", "say": "...", "headline": "...", "bad": "...", "good": "...", "blur": "exact last words of good" },
    { "type": "image", "say": "...", "prompt": "Subject first, then action and place." },
    { "type": "before_after", "say": "...", "before": "...", "after": "..." },
    { "type": "cta", "say": "...", "text": "..." }
  ],
  "post": { "caption": "2 to 4 lines, not the script", "hashtags": ["#one"] }
}
```

Other scenes: `hook_strike` (`headline`, `line`), `hook_message` (`headline`, `sender`, `message`), `hook_image` (`headline`, `prompt`), `text` (`text`), `list` (`title`, `items`; start an item with `x ` for a red cross), `clip` (`src`: a recording in `media/`).

Arabic voices: `ar-EG-ShakirNeural` (male), `ar-EG-SalmaNeural` (female). The on-screen name is `handle` in `config/brand.json`; use `""` for none.

More detail, only if needed: `docs/brief-reference.md` for options, `docs/1-strategy.md` for hooks.

## Never

- Post, schedule or comment for the person.
- Write API keys to a file.
- Use a paid service without asking.
