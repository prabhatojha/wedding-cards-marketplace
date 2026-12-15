---
name: wedding-card-studio
description: Design and build a premium animated wedding invitation (full-screen 9:16 video) personalised with the couple's names, date, time, venue and colours. Use when the user asks for a wedding card, invitation video, save-the-date animation or a card-opening animation.
---

# Wedding card studio

You build one animated invitation per request, in the user's own project folder, using Python (Pillow, NumPy, SciPy) and ffmpeg. This skill is a design guide: it holds the looks, the quality bar and the workflow. You write the code yourself.

## Workflow

1. **Ask once** for bride and groom names, date, time, venue, a one-line message and the look (below). If they have no preference, suggest silk. Never invent real names, venues or dates; use clearly marked placeholders. Check the weekday matches the date.
2. **Check tools:** `python3 -c "import numpy, PIL, scipy"` and `which ffmpeg`. If missing, tell the user the install command and ask before installing.
3. **Plan the timeline** in seconds (closed, opening, reveal, hold) and pick the fps, then write one script that renders frames to `output/<name>_frames/` and encodes `output/<name>.mp4`. Let `python3 script.py 0 90 239` render only those frames for quick checks.
4. **Preview first:** render 4-5 test frames, make one contact sheet and look at it. Fix overlaps, clipped letters and flat shading before the full render.
5. **Full render**, then give the user the MP4 path and a two-line summary. Say plainly that sample frames were checked but the video was not watched.

## Quality bar

- Full screen, edge to edge, 1080x1920 (9:16). No frame, no letterbox.
- Slow, smooth opening: use a quintic ease (`6t^5 - 15t^4 + 10t^3`). 30 fps or more; 40-48 fps feels silkiest.
- No flicker: fixed noise seeds, noise that only slides over time, one fixed grain pattern, sub-pixel movement. Never reseed per frame.
- Draw geometry and text at 2x and downsize with LANCZOS.
- Keep wording clear of falling petals or particles; keep ornaments clear of text lines.
- Premium means believable materials: lit normals, soft shadows, foil highlights, paper fibre. Avoid flat clip-art.
- Fonts: use system fonts the user has (for example Snell Roundhand, Didot, Baskerville on macOS); suggest open-licensed fonts before commercial use. Do not add music unless the user supplies a track they may use.

## Looks (design briefs)

**Silk (best quality, 8 s, 48 fps).** Champagne silk fills the screen as two curtains joined by a domed gold heart clasp. Model each curtain as a height field: a sum of sines across the fabric coordinate (fold counts about 2, 4.5 and 9), amplitude growing as the cloth bunches, plus a rolled-hem dip. Take the gradient for normals; shade with diffuse light plus a stretched specular for satin sheen. Gold stitching (corner sprays, "The wedding of", names) is a texture sampled in fabric coordinates so it bends with the folds. The heart lifts and fades, the curtains draw apart from the middle with the pull spreading outward, revealing thick cotton paper: blind-embossed florals (blurred mask turned into a height map and lit), foil lettering with a slow light sweep, gentle push-in.

**Heart opening (9 s, 40 fps).** Maroon paper cover with gold vine corners and a heart-shaped gold outline. The heart splits down the middle; each half swings open on a perspective hinge at its outer edge, showing an ivory lining. Then the heart-shaped window grows exponentially past the screen edges, revealing the invitation. Small hearts drift at the margins at the end.

**Greek doors (8 s, 30 fps).** Full-screen weathered Aegean-blue double doors with gold Greek-key borders, brass ring knockers and an olive-wreath monogram. Light leaks through the seam, the doors swing away from the viewer, and the camera walks through into a golden-hour caldera: sky gradient with clouds, a moving sea with sun glitter, white cubic houses with blue domes, bougainvillea at the top corners, gulls and petals. Parallax layers move at different speeds. Names fade in line by line over the sky with a soft shadow for legibility.

**Royal gatefold (8 s, 30 fps).** Black embossed cover with champagne-gold damask, a central medallion that turns and melts away, two doors opening slowly on perspective hinges to a deep-emerald card with a gold arch frame, drifting gold dust and a light sweep over the foil.

**Garden envelope (5 s, 24 fps).** Sage envelope with a wax seal that pops off, a flap that opens in 3D, and an ivory watercolour-floral card that slides out and comes forward as the envelope drops away.

**Beige linen (7 s, 30 fps).** Linen cover with a debossed arch and a silk ribbon bow that unties and slides off, then the cover opens like a book onto an ivory card with pampas grass.

## Offer, don't assume

Offer to change colours (ivory, blush, emerald, wine, royal blue silk; gold, silver or rose-gold foil), length and fps. A live web version (form plus canvas/WebGL preview) is possible too; build it only if asked.
