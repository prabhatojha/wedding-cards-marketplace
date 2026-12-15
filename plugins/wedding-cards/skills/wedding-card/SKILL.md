---
name: wedding-card
description: Create a premium animated wedding invitation (full-screen 9:16 video or live web card) from ready-made templates, personalised with the couple's names, date, time, venue, message and colours. Use when the user asks for a wedding card, invitation video, save-the-date animation or a card-opening animation.
---

# Wedding card templates

Ready-made templates, all drawn by code (NumPy + Pillow) and rendered to full-screen 1080x1920 MP4. One template, silk, also exists as a live web page with a form.

## Templates

| Script | Look | Length / fps |
|---|---|---|
| `wedding_silk.py` | Champagne silk drapes part to show embossed cotton paper. Best quality. | 8 s, 48 fps |
| `wedding_heart.py` | Maroon and gold paper cover; a heart splits open | 9 s, 40 fps |
| `wedding_greece.py` | Blue Santorini doors open onto a sunset caldera | 8 s, 30 fps |
| `wedding_royal.py` | Black, gold and emerald gatefold | 8 s, 30 fps |
| `wedding_garden.py` | Sage envelope with wax seal | 5 s, 24 fps |
| `wedding_beige.py` | Beige linen cover with ribbon | 7 s, 30 fps |
| `wedding.py` | Original maroon gatefold (also the shared helpers the others import) | 5 s, 20 fps |
| `web/index.html` | Silk card as a live form + preview in the browser | |

## Steps

1. **Ask** for anything missing: bride and groom names, date, time, venue, short message, and which template (show the table). If the user has no preference, suggest silk. Use clearly marked placeholders for anything they leave out. Never invent real names, venues or dates.
2. **Check tools:** `python3 -c "import numpy, PIL, scipy"` and `which ffmpeg`. If something is missing, tell the user the install command and stop; do not install without asking.
3. **Work on a copy.** The plugin folder is read-only, so copy the scripts to the user's project:
   `cp -R "${CLAUDE_PLUGIN_ROOT}/scripts" ./wedding-work` and work inside `./wedding-work`.
   If `${CLAUDE_PLUGIN_ROOT}` is empty, find the folder with `find ~/.claude -type d -name wedding-cards -path "*plugins*"`.
4. **Personalise:** edit the `TEXT = dict(...)` block at the top of the chosen script (names, date line, time, venue). For `wedding_heart.py` and `wedding_royal.py`, which import `wedding.py`, also edit its `TEXT`. In `web/index.html`, the defaults are the `value="..."` attributes in the form.
   Check the weekday matches the date. Long names are not auto-fitted in the Python scripts: if a name is long, reduce its font size and look at a test frame.
5. **Preview first:** render only a few frames, e.g. `python3 wedding_silk.py 0 130 240 383`, and look at them (one contact sheet). Fix overlaps (ornaments touching text, clipped letters) before the full render.
6. **Full render:** `python3 wedding_silk.py` writes frames to `output/<name>_frames/` and the video to `output/<name>.mp4`. It takes about 1-2 minutes. Do not run two renders of the same script at once.
7. **Deliver:** give the user the MP4 path and a two-line summary. Say plainly that sample frames were checked but the video was not watched.

## Rules

- Output is always full screen 9:16. No frames, no letterboxing.
- Keep motion slow and smooth; no random per-frame noise (it flickers).
- Fonts are macOS system fonts (Snell Roundhand, Didot, Baskerville). On other systems, or before commercial use, replace them with open-licensed fonts and say so.
- Do not add music unless the user supplies a track they are allowed to use.
- To preview the web version: `python3 -m http.server 8765 --directory web` inside `./wedding-work`, then open http://localhost:8765.
