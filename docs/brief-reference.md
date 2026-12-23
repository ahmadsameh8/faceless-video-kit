# brief.json reference

One file describes the whole video. Copy an example and change it.

## Top level

| Field | Needed | Meaning |
|---|---|---|
| `scenes` | yes | The video, in order |
| `lang` | no | `en`, `ar` or another code. Guessed from your text if missing |
| `voice` | no | `provider`, `name`, `rate` (such as `"+10%"`), and `file` for a recording |
| `label` | no | Small tag in the top right corner |
| `cover` | no | `headline` (3 to 5 words) and `badge` |
| `pronounce` | no | Single words the voice should say differently: `{"SQL": "sequel"}` |
| `music`, `music_db` | no | File name, and its volume (default `-20`) |
| `image_style` | no | One shared look, added to every picture prompt |
| `post` | no | Your caption and hashtags, kept with the video |

## Fields every scene can use

| Field | Meaning |
|---|---|
| `say` | The narration. The scene lasts as long as the voice needs |
| `seconds` | Length of a silent scene. Silent scenes must come after all spoken ones |
| `label` | Replaces the corner tag for this scene |
| `captions` | `false` hides the captions |

For a video without a voice, give every scene `seconds` and no `say`.

## Scenes

| Type | Fields | What it shows |
|---|---|---|
| `hook_split` | `headline`, `bad`, `good`, `blur` | Bad version crossed out, good version with the `blur` words hidden. `blur` must match words in `good` exactly, including punctuation |
| `hook_message` | `headline`, `sender`, `message` | A message drops in |
| `hook_strike` | `headline`, `line` | One line struck out in red |
| `hook_image` | `headline`, and `prompt` or `src` | A full-screen picture with the hook on top |
| `clip` | `src`, and the media options below | A video |
| `image` | `prompt` or `src`, and the media options below | A picture with camera movement |
| `before_after` | `before`, `after`, `before_label`, `after_label` | The payoff |
| `list` | `items`, `title` | Items appear one by one. Start an item with `x ` for a red cross. Best with 3 or 4 short items |
| `text` | `text` | Large text, word by word |
| `cta` | `text` | The closing card with your name or site |

## Media options (`clip` and `image`)

| Field | Meaning |
|---|---|
| `src` | Path from the project folder, such as `media/demo.mp4` |
| `start` | Skip to this second of the clip |
| `speed` | `1.5` is faster, `0.7` is slower |
| `zoom` | `1` to about `1.7`. Text gets soft beyond that |
| `zoom_at` | Second at which the zoom starts |
| `focus` | Where the camera looks: `[0.5, 0.4]` is the middle, slightly high |
| `spotlight` | `[left, top, width, height]`, dims everything else |
| `full` | `true` fills the whole phone screen |

Positions are fractions of the picture: `0` is left or top, `1` is right or bottom.

## AI pictures

Write a `prompt` instead of `src`:

```json
{ "type": "image", "say": "It lights up.", "prompt": "A hand holding a phone with a glowing screen." }
```

- `sheet` lists the pictures you need in `out/pictures.md` and shows grey placeholders until you add them.
- Save each one as `media/scene-N.png`, where N is the scene's position in the brief. The kit finds it by name.
- With Cloudflare connected, the kit makes them itself. Add `"seed": 2` to a scene to get a different version.
- Name the subject first, and ask for one clear thing. Use `image_style` for light and mood only: an object mentioned there will appear in every picture.

## Commands

| Command | Result |
|---|---|
| `doctor` | Checks the installation |
| `new NAME` | Creates a project from the template |
| `sheet FOLDER` | `out/sheet.png`, one picture of every scene |
| `draft FOLDER` | `out/draft.mp4`, small and quick |
| `render FOLDER` | `out/final.mp4`, `cover.png`, `sheet.png`, `qa.json` |

The voice is created again only when the words or voice settings change.

## Common problems

| Problem | Fix |
|---|---|
| The voice service did not answer | Wait a minute and try again. If it continues, try another network or `recorded` |
| `picture(s) still to make` | Open `out/pictures.md`, make them, and save them with the names shown |
| The clip freezes at the end of a scene | Lower `speed`, use an earlier `start`, or record a longer clip |
| Text in a recording is too small | Zoom the page before recording, or use `zoom` with `focus` |
| `brief.json is not valid JSON` | Look for a missing comma or quote on the line it names |
