# wedding-cards marketplace

A Claude Code plugin with animated wedding-invitation templates.

## Try it locally
```bash
claude --plugin-dir ./plugins/wedding-cards
```
Then ask: "make a silk wedding invitation for Aanya and Arjun" or use `/wedding-card`.

## Share it
1. Put this folder in a GitHub repository.
2. Edit `.claude-plugin/marketplace.json` (set the owner name).
3. Others run:
   ```
   /plugin marketplace add prabhatojha/wedding-cards-marketplace
   /plugin install wedding-cards@wedding-cards-marketplace
   ```

## Before sharing publicly
- Add a LICENSE file of your choice.
- Replace the macOS system fonts with open-licensed ones.
- Needs Python 3 (numpy, Pillow, scipy) and ffmpeg on the user's machine.
