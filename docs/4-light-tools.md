# 4. Light tools

The usual setup for this kind of video is heavy: a browser-based renderer, AI voices running on your own machine, and a speech model for captions. That is gigabytes of installs, and it wants a strong computer. This kit replaces each heavy part.

| Job | Heavy way | What this kit does |
|---|---|---|
| Voice | A voice model on your computer | A free cloud voice. Your laptop only downloads the audio |
| Captions | A speech recognition model | The voice service sends the time of every word |
| Animation | A browser drawing each frame | Pillow draws frames directly |
| Editing | Premiere, After Effects | `brief.json` |
| Sound effects | Downloaded packs | Created by the kit, with no licence to track |
| Final check | Watching everything again and again | `sheet` for the look, then automatic checks |

## Getting footage

**Screen recording (the best choice for showing a fix)**

- Windows: `Win + Shift + S`, then choose video, or `Win + G`
- Mac: `Cmd + Shift + 5`
- Phone: the built-in screen recorder
- Weak laptop: record at 1280x720. Zoom the page to 125 or 150% first, so the text stays readable on a phone

Use a test account with invented data. Close anything private first, and turn off notifications.

**AI video clips**

Use a website that generates the clip on its own servers, such as Google's Veo or Flow, Kling, Runway, Pika or Luma. Your laptop only downloads the result. Free limits and commercial terms change, so check them before you rely on one.

- Ask for **vertical 9:16** and 4 to 8 seconds.
- Use AI clips for mood and hooks. Do not use them for screens or text, because the letters come out wrong. Let the kit draw all text.
- Add the clip with `"type": "clip"` and `"full": true` to fill the phone.

A prompt shape that works:

> Vertical 9:16. [One subject] [one action] in [place]. [Camera: slow push in / handheld]. [Light]. Realistic. No text, no logos.

**Free stock video** (Pexels, Pixabay) is often faster than generating a clip.

## AI pictures

Give an `image` or `hook_image` scene a `prompt`. Then choose one way to get the picture:

**By hand, with a chat app (free, and the best quality).** Run `sheet`. The kit writes `out/pictures.md` with a ready prompt and a file name for each picture. Paste the prompts into Gemini or ChatGPT, then save each picture under the given name. Free accounts usually include some pictures each day, and the limits change.

**Automatic, with Cloudflare Workers AI (free daily allowance).**

1. Create a free Cloudflare account, open **Workers AI**, choose **Use REST API** and create a token.
2. Set both values in the terminal you will use. Never save them in a file in this folder.

   Mac or Linux:

   ```bash
   export CLOUDFLARE_ACCOUNT_ID="your-account-id"
   export CLOUDFLARE_API_TOKEN="your-token"
   ```

   Windows:

   ```bat
   set CLOUDFLARE_ACCOUNT_ID=your-account-id
   set CLOUDFLARE_API_TOKEN=your-token
   ```

3. Run `sheet` or `render` as usual. These pictures are square, so they suit `image` scenes better than `hook_image`.

Services that need no account at all were tested for this kit and left out: the pictures ignored the prompt, carried a watermark, or took over half an hour.

Look at every picture before you post. AI still draws strange hands, clocks and screens.

## Voice options

| Provider | Cost | Notes |
|---|---|---|
| `edge` (default) | Free | Many languages. Unofficial, see the README |
| `recorded` | Free | Your own voice on your phone. The most human result, and nobody else has it |
| `elevenlabs` | Paid | Very natural. Set `ELEVENLABS_API_KEY` in your terminal. Never write a key in a file |

List every free voice:

```bash
edge-tts --list-voices
```

With `recorded`, read the `say` lines in order in one take. Caption times are estimated from the length of the words. For exact times, run `pip install faster-whisper`. It is a bigger download, but still works without a graphics card.

## Music

Music is optional. Put a file you have the right to use in `music/` and add `"music": "file.mp3"` to the brief. It becomes quieter by itself whenever the voice speaks.

Trending songs are best added inside the app when you post, because the app holds the licence.
