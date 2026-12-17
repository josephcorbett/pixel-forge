# Pixel Forge

Draw sprites with text and render them as native-resolution RGBA PNGs. Each character owns one pixel. Codex or a human draws the maps. Python and Pillow handle rendering, palette limits, validation and enlarged previews.

## Try it

Use Python 3.10+ and a virtual environment. From the repository root on Linux or macOS, run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/pixel_forge.py garden examples/maps build/garden \
  --config examples/pixelforge.json --preview build/garden-review.png --scale 16
.venv/bin/python scripts/pixel_forge.py garden examples/maps build/garden \
  --config examples/pixelforge.json --check
.venv/bin/python -m unittest discover -s tests -v
```

Open `build/garden-review.png` to compare the cactus and sprout. Edit a map and rerun to see the change. On Windows use `.venv\Scripts\python.exe` and put each command on one line.

## Use with Codex

Clone the repository once into your personal skills folder. If you already cloned it elsewhere, symlink the repository root into that folder instead.

```sh
mkdir -p ~/.agents/skills
git clone https://github.com/josephcorbett/pixel-forge.git ~/.agents/skills/pixel-forge
cd ~/.agents/skills/pixel-forge
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Open your game project in Codex. Invoke the skill explicitly, for example

> $pixel-forge Draw a 16×16 copper key and a matching padlock using this project's item palette. Save the maps and PNGs, check them, and show an enlarged preview.

For repository-scoped use, place the skill under `.agents/skills/pixel-forge` in that repository. Set up the skill and Pillow in each environment that runs the renderer. An existing game can consume the PNGs without Python.

## Define a profile

By default the CLI reads `pixelforge.json` in the current directory. Keep one or more profiles in each project. This sample accepts the map below.

```json
{
  "profiles": {
    "gem": {
      "width": 7,
      "height": 5,
      "palette": {"K": "#201D35", "B": "#4999EC", "W": "#FFFFFF"},
      "maxColors": 3,
      "padding": 1,
      "transparency": true,
      "background": "#DBE2EC"
    }
  }
}
```

Save the following as `gem.txt` with exactly five rows.

```text
.......
..KKK..
.KWBBK.
..KKK..
.......
```

Run `python scripts/pixel_forge.py gem gem.txt build/gems --preview build/gems-review.png` in an activated environment.

- Width and height are positive integer pixel counts. Every row must have exactly the specified width.
- Palette keys are single printable non-space ASCII characters. A period represents fully transparent black. Set transparency to false for entirely opaque tiles.
- Palette values are six-digit RGB hex strings with an optional leading #. A palette may also be a JSON file path relative to the config or a list of colors assigned A–Z, a–z, then 0–9.
- maxColors limits distinct visible colors per sprite. It defaults to palette size. Transparency is excluded. Padding defaults to zero and sets the minimum empty border in pixels on all sides.
- Background only affects previews. All sprites have binary alpha. Empty sprites fail validation.

## Batch and verification

Pass a single map or a folder. Folder mode processes direct `.txt` children in filename order. Each output uses the input stem plus `.png`. Rendering validates every input before writing and replaces matching output PNGs. Use separate output directories for different profiles. Use trusted project paths and sensible canvas and batch sizes, since batches and previews are held in memory.

Use `--preview path.png` to create a labeled sheet with nearest-neighbor enlargement. Defaults are `--scale 8 --columns 4`. Use a dedicated review path.

Use `--check` to compare each expected PNG with its source map, including dimensions, palette, transparency, padding and decoded RGBA pixels. Missing or stale files fail the command. Unrelated files are ignored. An explicitly requested preview still gets written. Compare decoded pixels across environments because PNG compression can vary.

## Python API

From the repository root, or with it on the Python import path, run

```python
from pathlib import Path
from scripts.pixel_forge import Profile

profile = Profile.load("examples/pixelforge.json", "garden")
sprite = profile.render(Path("examples/maps/sprout.txt").read_text())
profile.validate(sprite)
sprite.save("sprout.png")
```
