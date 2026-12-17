"""Render and check text sprites using a project's fixed pixel grid."""
import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw

CLEAR = (0, 0, 0, 0)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate key {key!r}")
        obj[key] = value
    return obj


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def positive(value, name):
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


def color(value):
    if not isinstance(value, str) or not re.fullmatch("#?[0-9a-fA-F]{6}", value):
        raise ValueError(f"expected #RRGGBB, got {value!r}")
    return tuple(bytes.fromhex(value.lstrip("#"))) + (255,)


@dataclass
class Profile:
    size: tuple[int, int]
    colors: dict
    limit: int
    padding: int
    background: tuple

    @classmethod
    def load(cls, config, name):
        path = Path(config)
        doc = read_json(path)
        if not isinstance(doc, dict) or not isinstance(doc.get("profiles"), dict):
            raise ValueError("config requires a profiles object")
        p = doc["profiles"].get(name)
        if not isinstance(p, dict):
            raise ValueError(f"unknown or invalid profile {name!r}")
        unknown = set(p) - {"width", "height", "palette", "maxColors",
                            "padding", "transparency", "background"}
        if unknown:
            raise ValueError(f"unknown profile settings: {sorted(unknown)}")
        w, h = (positive(p.get(k), k) for k in ("width", "height"))
        pad = p.get("padding", 0)
        if type(pad) is not int or pad < 0 or 2 * pad >= min(w, h):
            raise ValueError("padding must leave a drawable interior")
        raw = p.get("palette")
        if isinstance(raw, str):
            raw = read_json(path.parent / raw)
        if isinstance(raw, list):
            keys = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
            if len(raw) > len(keys):
                raise ValueError("use a symbol map for palettes above 62 entries")
            raw = dict(zip(keys, raw))
        if not isinstance(raw, dict) or not raw:
            raise ValueError("expected a nonempty palette")
        colors = {}
        for k, v in raw.items():
            if len(k) != 1 or not 33 <= ord(k) <= 126 or k == ".":
                raise ValueError(f"invalid palette symbol {k!r}")
            colors[k] = color(v)
        limit = positive(p.get("maxColors", len(colors)), "maxColors")
        transparent = p.get("transparency", True)
        if type(transparent) is not bool or (pad and not transparent):
            raise ValueError("transparency must be boolean and enabled for padding")
        if transparent:
            colors["."] = CLEAR
        return cls((w, h), colors, limit, pad, color(p.get("background", "#20242E")))

    def validate(self, image):
        if image.size != self.size:
            raise ValueError(f"expected {self.size}, got {image.size}")
        rgba = image.convert("RGBA")
        used = {pixel for _, pixel in rgba.getcolors(self.limit + 1) or []}
        if not used or len(used - {CLEAR}) > self.limit:
            raise ValueError(f"exceeds {self.limit} colors")
        if used - set(self.colors.values()):
            raise ValueError("off-palette color or invalid alpha")
        box = rgba.getbbox()
        if not box:
            raise ValueError("empty sprite")
        x, y, right, bottom = box
        if min(x, y, rgba.width - right, rgba.height - bottom) < self.padding:
            raise ValueError("insufficient transparent padding")

    def render(self, text):
        rows = text.splitlines()
        w, h = self.size
        if len(rows) != h:
            raise ValueError(f"expected {h} rows, got {len(rows)}")
        pixels = []
        for y, row in enumerate(rows, 1):
            if len(row) != w:
                raise ValueError(f"row {y}: expected {w} columns, got {len(row)}")
            for x, symbol in enumerate(row, 1):
                if symbol not in self.colors:
                    raise ValueError(f"row {y}, column {x}: unknown symbol {symbol!r}")
                pixels.append(self.colors[symbol])
        image = Image.new("RGBA", self.size)
        image.putdata(pixels)
        self.validate(image)
        return image


def preview(sprites, profile, scale, columns):
    """Lay out sprites in input order with integer nearest-neighbor zoom."""
    if not sprites:
        raise ValueError("empty preview")
    cols = min(positive(columns, "columns"), len(sprites))
    zoom = positive(scale, "scale")
    w, h = (v * zoom for v in profile.size)
    cw = max(w + 24, 24 + 7 * max(len(name) for name in sprites))
    ch = h + 42
    sheet = Image.new("RGB", (cw * cols, ch * ((len(sprites)+cols-1)//cols)), "#171B24")
    draw = ImageDraw.Draw(sheet)
    for i, (name, image) in enumerate(sprites.items()):
        x, y = i % cols * cw, i // cols * ch
        draw.rectangle((x+2, y+2, x+cw-3, y+h+21), fill=profile.background[:3])
        thumb = image.resize((w, h), Image.Resampling.NEAREST)
        sheet.paste(thumb, (x+(cw-w)//2, y+12), thumb)
        draw.text((x+10, y+h+25), name, fill="white")
    return sheet


def run(args):
    profile = Profile.load(args.config, args.profile)
    inputs = sorted(args.source.glob("*.txt")) if args.source.is_dir() else [args.source]
    if not inputs:
        raise ValueError("no .txt maps found")
    sprites = {}
    for path in inputs:
        try:
            image = profile.render(path.read_text(encoding="utf-8"))
            if args.check:
                with Image.open(args.output / (path.stem + ".png")) as existing:
                    if existing.format != "PNG" or existing.is_animated:
                        raise ValueError("expected a static PNG")
                    profile.validate(existing)
                    if existing.convert("RGBA").tobytes() != image.tobytes():
                        raise ValueError("PNG differs from map")
            sprites[path.stem] = image
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
    if args.preview:
        if args.preview.suffix.lower() != ".png":
            raise ValueError("preview requires a .png filename")
        if args.preview.resolve() in {(args.output / (s + ".png")).resolve() for s in sprites}:
            raise ValueError("preview would overwrite a sprite")
        sheet = preview(sprites, profile, args.scale, args.columns)
    if not args.check:
        args.output.mkdir(parents=True, exist_ok=True)
        for name, image in sprites.items():
            image.save(args.output / (name + ".png"))
    if args.preview:
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        sheet.save(args.preview)
    print(f"{'Checked' if args.check else 'Rendered'} {len(sprites)} sprites ({args.profile})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile")
    parser.add_argument("source", type=Path, help="one text map or a folder of .txt maps")
    parser.add_argument("output", type=Path, help="directory for native PNGs")
    parser.add_argument("--config", type=Path, default=Path("pixelforge.json"))
    parser.add_argument("--check", action="store_true", help="compare existing PNGs without replacing them")
    parser.add_argument("--preview", type=Path, help="optional separate contact sheet PNG")
    parser.add_argument("--scale", type=int, default=8)
    parser.add_argument("--columns", type=int, default=4)
    try:
        run(parser.parse_args())
    except (ValueError, OSError, Image.DecompressionBombError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
