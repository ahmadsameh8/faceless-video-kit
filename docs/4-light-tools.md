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

**AI images** work the same way with `"type": "image"`. The kit adds slow camera movement. **Free stock video** (Pexels, Pixabay) is often faster than generating a clip.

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
