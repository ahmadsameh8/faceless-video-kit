# Instructions for AI agents

This repository makes faceless vertical videos from one `brief.json` per video. Read `docs/1-strategy.md`, `docs/2-weekly-loop.md` and `docs/brief-reference.md` before writing anything. For Arabic, also read `docs/5-arabic.md`.

## Workflow

1. **Before pitching,** read `config/brand.json`, `templates/ideas-inbox.md`, `templates/scorecard.md` and every existing `projects/*/brief.json`. Never repeat a problem that is already covered.
2. **Pitch 10 hooks** as described in `prompts/1-pitch-hooks.md`. Stop and wait for the person to choose.
3. **Write the brief.** Run `python make.py new NAME`, then follow `prompts/2-write-brief.md`. Say exactly what they need to record.
4. **Preview.** Run `python make.py sheet projects/NAME` and look at `out/sheet.png`. Fix cropped text, empty scenes, and clips that do not match the narration.
5. **Render.** Run `python make.py render projects/NAME`. Fix every FAIL, and explain any WARN you leave.
6. **Hand over** the video path and the caption. The person watches it and posts it.

**Only an idea, nothing to record?** Skip pitching. Follow `prompts/0-from-an-idea.md`, use `prompt` for pictures, then run `sheet`. If it says pictures are still to make, show the person the prompts and file names from `out/pictures.md`, and wait until the files are in `media`. Never replace a missing picture with a made-up file. Then continue from step 4, and check that each picture shows what the voice says.

## Rules

- Never post, schedule or comment for the person.
- Never invent numbers, quotes, reviews or results. Label guesses as guesses.
- Never put real names, emails or private data in a video or a commit.
- Never write API keys to a file. Use environment variables.
- Prefer the free default voice. Ask before using a paid provider.
- The computer may be slow: use `sheet` while iterating and `render` once.

## Code

- `make.py` commands, `kit/brief.py` loading, `kit/voice.py` narration and word times, `kit/images.py` AI pictures, `kit/render.py` drawing, `kit/sound.py` effects and mix, `kit/qa.py` checks.
- Keep it light: no browser, no GPU, no local AI models in the default path.
