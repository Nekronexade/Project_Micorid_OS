import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class HorizonPaletteTests(unittest.TestCase):
    def test_palette_has_complete_dark_and_light_tokens(self):
        data = json.loads((ROOT / "themes/horizon-tokens.json").read_text(encoding="utf-8"))
        required = {"background", "surface", "surfaceRaised", "surfaceAlt", "text",
                    "muted", "outline", "accent", "accentStrong", "coral", "teal"}
        for mode in ("dark", "light"):
            self.assertTrue(required.issubset(data[mode]))
            for key in required:
                value = data[mode][key]
                self.assertRegex(value, r"^#[0-9A-Fa-f]{6}$")

    def test_installed_palette_matches_source(self):
        source = (ROOT / "themes/horizon-tokens.json").read_bytes()
        installed = (ROOT / "build/config/includes.chroot/usr/share/micorid/horizon-tokens.json").read_bytes()
        self.assertEqual(source, installed)

    def test_gtk3_and_gtk4_horizon_layers_are_seeded(self):
        base = ROOT / "build/config/includes.chroot/etc/skel/.config"
        for relative in ("gtk-3.0/gtk.css", "gtk-4.0/gtk.css"):
            css = (base / relative).read_text(encoding="utf-8")
            self.assertIn("#0D0912", css)
            self.assertIn("#C8A8FF", css)
            self.assertIn("border-radius: 12px", css)
        for relative in ("gtk-3.0/settings.ini", "gtk-4.0/settings.ini"):
            settings = (base / relative).read_text(encoding="utf-8")
            self.assertIn("gtk-application-prefer-dark-theme=1", settings)

    def test_both_kde_color_schemes_are_packaged(self):
        schemes = ROOT / "build/config/includes.chroot/usr/share/color-schemes"
        for name in ("MicoridHorizonDark.colors", "MicoridHorizonLight.colors"):
            content = (schemes / name).read_text(encoding="utf-8")
            self.assertIn("[Colors:Window]", content)
            self.assertIn("[Colors:Selection]", content)
            self.assertIn("ForegroundNormal=", content)


if __name__ == "__main__":
    unittest.main()
