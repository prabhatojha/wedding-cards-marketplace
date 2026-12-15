# wedding-cards

Animated wedding-invitation templates for Claude Code, by Prabhat Ojha.

Ask Claude for a wedding card, or run `/wedding-card`. The plugin asks for the couple's names, date, time, venue and a template (silk, heart, Greek doors, royal, garden or beige), then renders a full-screen 9:16 MP4. A live web form with the silk card is included in `scripts/web/index.html`.

## Install
```
/plugin marketplace add prabhatojha/wedding-cards-marketplace
/plugin install wedding-cards@wedding-cards-marketplace
```
Or in one line from a terminal: `/plugin install wedding-cards --marketplace prabhatojha/wedding-cards-marketplace`

## Needs
- Python 3 with numpy, Pillow and scipy (`pip install -r scripts/requirements.txt`)
- ffmpeg on your PATH
- macOS system fonts (Snell Roundhand, Didot, Baskerville), or replace them with open-licensed fonts

## How it works
Claude copies the scripts into your project folder, edits the wording at the top of the chosen script, renders a few test frames to check the layout, then renders the full video into `output/`.
