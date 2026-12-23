# Prompt 0: from an idea to a finished video

Use this when you have no website, no product and nothing to record. You bring one idea, and the AI writes the rest, including the picture descriptions.

Copy everything below the line into any AI chat. Then paste `examples/idea-en/brief.json` and `docs/brief-reference.md` after it.

---

My idea, in my own words: [say it the way you would tell a friend]

- Who it is for: [be specific]
- Language and dialect: [for example, English, or Egyptian Arabic]
- Feeling: [calm, funny, urgent, surprising]
- Name to show on screen: [your username, or "none"]

Turn it into one complete `brief.json`, in the same format as the example.

Rules:
1. If the idea holds several points, keep the strongest one and tell me what you left out.
2. 15 to 25 seconds. 40 to 55 spoken words in English, 35 to 45 in Arabic.
3. Start with `hook_image` or another hook scene. The hook is about 6 words, 8 at most, and opens a question.
4. Use 3 or 4 AI pictures at most: scenes of type `hook_image` or `image` with a `prompt`. Do not use `clip`, because I have nothing to record.
5. Mix the pictures with `text`, `list` or `before_after` scenes, so the video does not become a slideshow.
6. Write each picture prompt in English, in one short sentence. Name the subject first, then the action and the place. Each picture must show what the voice is saying at that moment.
7. Never ask for text, screens with readable words, logos, famous people or real people in a picture.
8. Put one shared look in `image_style`: light and mood only, never objects.
9. The voice must not read the headline aloud.
10. Do not invent facts, numbers or quotes. If the idea needs a fact, mark it for me to check.
11. End with one small action, and put a 2 to 4 line caption in `post`.

First show me 3 hooks and say which one you chose. Then output the JSON.
