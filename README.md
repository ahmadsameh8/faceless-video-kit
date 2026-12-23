# Faceless Video Kit

Make short vertical videos (TikTok, Reels, Shorts) without showing your face: a strong hook, a natural AI voice, word-by-word captions, sound effects, and a check before you post. English and Arabic both work.

**New here? Follow [START-HERE.md](START-HERE.md).** It is one page, and an AI agent does the technical part.

![Every scene of the English and Arabic example videos](docs/preview.png)

It is built for ordinary laptops. There is no graphics card, no local AI model, no video editor and no browser involved. You write one text file, and Python and FFmpeg draw the video.

| | |
|---|---|
| Install size | about 100 MB, plus Python |
| Memory while rendering | about 500 MB |
| Time for a 15-second video | 7 s on a fast laptop, 44 s on the same laptop limited to its slow cores |
| Cost | $0 with the default voice |
| Needs internet | only to create the voice and AI pictures |

## 1. Set it up (once, about 10 minutes)

1. Install **Python 3.9 or newer** from [python.org](https://www.python.org/downloads/). On Windows, tick **Add Python to PATH**.
2. Download this repository: **Code → Download ZIP**, then unzip it. Or use `git clone`.
3. Open a terminal inside the folder and run:

**Windows**

```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python make.py doctor
```

**Mac or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python make.py doctor
```

`doctor` should end with **Ready**. Each time you open a new terminal, run the `activate` line again.

## 2. Make the example

```bash
python make.py render examples/email-en
```

Open `examples/email-en/out/final.mp4`. The Arabic version of the same video is `examples/email-ar`.

## 3. Make your own

1. Put your name or website and your colours in [`config/brand.json`](config/brand.json).
2. Create a video:

   ```bash
   python make.py new my-first-video
   ```

3. Edit `projects/my-first-video/brief.json`. Change the words first and leave the structure alone.
4. Put screen recordings, AI clips or images in `projects/my-first-video/media`.
5. Look before you render. This takes seconds:

   ```bash
   python make.py sheet projects/my-first-video
   ```

6. Render the final video:

   ```bash
   python make.py render projects/my-first-video
   ```

The `out` folder then holds `final.mp4`, `cover.png`, `sheet.png` and the check results in `qa.json`. Fix anything marked **FAIL**, watch the video once with the sound off, then post it yourself.

Every scene and option is explained in [docs/brief-reference.md](docs/brief-reference.md).

## Only have an idea? Start here

You do not need a website, a product or anything to record. The kit can make the pictures too.

1. Paste [prompts/0-from-an-idea.md](prompts/0-from-an-idea.md) into any AI chat and describe your idea in your own words.
2. Run `python make.py new my-idea`, and replace the text in `projects/my-idea/brief.json` with what the AI wrote.
3. Run `python make.py sheet projects/my-idea`. It writes a picture list to `out/pictures.md`.
4. Paste each prompt from that list into the free **Gemini** or **ChatGPT** app, and save the pictures in `projects/my-idea/media` as `scene-1.png`, `scene-2.png` and so on.
5. Run `python make.py render projects/my-idea`. The voice, movement, captions and sound are added for you.

![The preview of a video made only from an idea, before its two pictures are added](docs/preview-idea.png)

This is the preview of `examples/idea-en`. The grey boxes show where your two pictures go. To skip the copying in step 4, connect a free Cloudflare account and the kit makes the pictures by itself: see [docs/4-light-tools.md](docs/4-light-tools.md#ai-pictures).

In [`config/brand.json`](config/brand.json), `handle` can be a website, a username, or empty (`""`) to show nothing.

## 4. Let an AI do the writing

The strategy is written so an AI assistant can follow it.

- **Only an idea:** use [prompts/0-from-an-idea.md](prompts/0-from-an-idea.md).
- **Any chatbot:** paste [prompts/1-pitch-hooks.md](prompts/1-pitch-hooks.md) to get 10 ideas, choose, then paste [prompts/2-write-brief.md](prompts/2-write-brief.md) to get a finished `brief.json`.
- **A coding agent** (OpenCode, Claude Code, Codex and similar): open this folder and say *"Pitch me 10 videos about ..."*, or *"Make a video from this idea: ..."*. It reads [AGENTS.md](AGENTS.md) and runs the commands for you. [OpenCode](https://opencode.ai) includes some free models, which is enough to start. Its picture models are paid, so make the pictures as described above.

You keep two decisions: which ideas get made, and what gets posted.

## 5. The method

Read these once, in order. They matter more than the code.

1. [Strategy](docs/1-strategy.md): hooks, the four beats, and what makes people keep watching
2. [Weekly loop](docs/2-weekly-loop.md): find ideas, make a batch, post, measure, repeat
3. [Platforms](docs/3-platforms.md): what to change on each app
4. [Light tools](docs/4-light-tools.md): where to get footage, voices and music on a weak laptop
5. [Arabic videos](docs/5-arabic.md): wording and voice rules

## If your laptop still struggles

- Use `sheet` and `draft` while you work, and `render` only once at the end.
- Or render on GitHub's computers: put this kit in your own GitHub repository, add your project with `git add -f projects/my-first-video`, push, then open **Actions → Render a video → Run workflow** and download the result. In a public repository, everyone can see what you push.

## Good to know

- The default voice uses the read-aloud service of Microsoft Edge through the open-source `edge-tts` package. It is free but unofficial: it can fail for a moment (the kit retries), change, or stop. For client or paid work, check Microsoft's terms, or use your own voice or a paid provider.
- AI services read what you send them, and some free models use it for training. Never put names or private details in a prompt, and check the terms before using results in paid work.
- Turn on the "AI-generated" label when you post a video with an AI voice or AI footage.
- Never clone or imitate a real person's voice without their permission.

## Licence

The code and guides are under the [MIT licence](LICENSE). The IBM Plex font in `fonts/` is under the [SIL Open Font License](fonts/OFL-LICENSE.txt).
