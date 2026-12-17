---
name: pixel-forge
description: Draw, revise, validate and preview fixed-grid pixel art, sprites, icons and tiles from editable text maps. Use for strict palette or pixel-size constraints. Skip photographs and smooth illustrations.
---

# Pixel Forge

Work in the target project. Resolve scripts relative to this SKILL.md. Use the skill's .venv interpreter if available, or Python 3.10+ with Pillow installed.

1. Read the project's art direction, asset conventions, pixelforge.json and relevant approved examples. Preserve character identity, pose, framing, accessories and stable filenames. Keep project files in the project.
2. Choose the requested profile. If the project has no configuration, use the example in README.md as a starting point and state any assumptions. Respect the requested canvas and color budget throughout.
3. Draw a UTF-8 .txt grid with one palette symbol per pixel and a period for transparency where enabled. Start with the silhouette, then place recognizable features. Use stepped edges, square pixel clusters and restrained highlights. Simplify details that cannot fit. Edit existing grids locally for small revisions.
4. Run the renderer with explicit project paths. Replace placeholders below. Use a new output directory for exploratory work. The renderer overwrites matching PNGs.

       python <skill>/scripts/pixel_forge.py <profile> <map-or-folder> <output> --config <project>/pixelforge.json --preview <review>.png

5. Inspect the review sheet and the native PNGs. Check silhouettes, facial expressions, seams, negative space, contrast and consistency across variants. Correct the grids and rerender as needed. For large batches, inspect a small representative sample first.
6. Repeat the command with --check and omit --preview to verify saved images without rewriting them. Report asset paths, sizes, validation results and remaining visual concerns. Keep preview labels and backgrounds separate from game assets.

See README.md for configuration, script usage and installation. The renderer has no network or model dependency.
