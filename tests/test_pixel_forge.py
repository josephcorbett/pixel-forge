import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace


from scripts.pixel_forge import Profile, run, preview


class SpriteTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.config = self.root / "pixelforge.json"
        self.settings = dict(width=4, height=3, palette={"R": "#ff0000", "B": "0000ff"},
                             maxColors=1, padding=1)
        self.profile = self.load()
        self.map = "....\n.RR.\n....\n"
        self.args = SimpleNamespace(config=self.config, profile="tiny", source=self.root,
                                    output=self.root/"out", check=False, preview=None)

    def load(self, **values):
        self.config.write_text(json.dumps({"profiles": {"tiny": {**self.settings, **values}}}))
        return Profile.load(self.config, "tiny")

    def test_exact_rgba(self):
        blank = bytes(4)
        expected = blank * 5 + bytes([255, 0, 0, 255]) * 2 + blank * 5
        self.assertEqual(self.profile.render(self.map).tobytes(), expected)

    def test_invalid_maps(self):
        for text in [self.map[:-2], self.map + "....", self.map.replace("R", "X"),
                     self.map.replace("RR", "RB"), self.map.replace("R", "."),
                     self.map.replace(".RR.", "RR..")]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.profile.render(text)

    def test_bad_config(self):
        for kw in [dict(width=True), dict(height=0), dict(maxColors=-1), dict(padding=2),
                   dict(palette={"X":"zzzzzz"}), dict(palette={".":"112233"}), dict(typo=1)]:
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.load(**kw)

    def test_relative_palette(self):
        (self.root/"colors.json").write_text('{"R":"#ffffff"}')
        self.assertEqual(self.load(palette="colors.json").render(self.map).getpixel((1,1)),
                         (255,255,255,255))

    def test_opaque_list_palette(self):
        p = self.load(palette=["#000000"], padding=0, transparency=False)
        self.assertEqual(p.render("AAAA\n"*3).getbbox(), (0,0,4,3))
        with self.assertRaises(ValueError):
            p.render("A...\n"*3)

    def test_invalid_alpha_and_rgb(self):
        for rgba in [(255,0,0,127), (0,255,0,255)]:
            im = self.profile.render(self.map)
            im.putpixel((1,1), rgba)
            with self.assertRaises(ValueError):
                self.profile.validate(im)

    def test_batch_validation_before_write(self):
        (self.root/"a.txt").write_text(self.map)
        (self.root/"b.txt").write_text("broken")
        with self.assertRaises(ValueError):
            run(self.args)
        self.assertFalse(self.args.output.exists())

    def test_stale_png(self):
        src = self.root/"a.txt"
        src.write_text(self.map)
        run(self.args)
        self.args.check = True
        run(self.args)
        src.write_text(self.map.replace("RR", "BB"))
        with self.assertRaisesRegex(ValueError, "differs"):
            run(self.args)

    def test_integer_zoom(self):
        sheet = preview({"test": self.profile.render(self.map)}, self.profile, 4, 1)
        self.assertEqual(sheet.crop((22,16,30,20)).getcolors(), [(32,(255,0,0))])

    def test_public_examples(self):
        base = Path(__file__).resolve().parents[1]/"examples"
        self.args.source = base/"maps"
        self.args.profile = "garden"
        self.args.config = base/"pixelforge.json"
        run(self.args)
        self.assertEqual(len(list(self.args.output.glob("*.png"))), 2)
