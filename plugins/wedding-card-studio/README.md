# wedding-card-studio

A design guide plugin for Claude Code, by Prabhat Ojha. It contains no scripts or programs, only instructions.

Ask Claude for a wedding invitation video. The skill makes Claude ask for the couple's names, date, time, venue and a look (silk drapes, heart-opening paper card, Greek doors, royal gatefold, garden envelope or beige linen), then build a full-screen 9:16 animation in your own project with Python, Pillow and NumPy, check test frames, and render an MP4 with ffmpeg.

## Install
```
/plugin marketplace add prabhatojha/wedding-cards-marketplace
/plugin install wedding-card-studio@wedding-cards-marketplace
```

## Needs
- Python 3 with numpy, Pillow and scipy (`pip install numpy pillow scipy`)
- ffmpeg on your PATH

Claude writes the code in your project folder and asks before installing anything. The plugin never reads credentials or downloads anything.
