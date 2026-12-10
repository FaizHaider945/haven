import unittest

from haven import themes

KEYS = {"bg", "panel", "ink", "muted", "line", "hover", "dark", "accent", "help"}


def contrast(a, b):
    def lum(h):
        def ch(c):
            c = c / 255
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        r, g, b_ = themes._rgb(h)
        return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b_)
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class TestThemes(unittest.TestCase):
    def test_every_theme_complete_and_readable(self):
        for tid in themes.THEMES:
            t = themes.build(tid)
            with self.subTest(theme=tid):
                self.assertEqual(set(t), KEYS)
                self.assertGreaterEqual(contrast(t["ink"], t["panel"]), 7)
                self.assertGreaterEqual(contrast(t["muted"], t["panel"]), 3)

    def test_custom_colors_stay_readable(self):
        for color in ("#FFFFFF", "#000000", "#FFD1DC", "#1E90FF", "#7B2D8E", "#FFFF00", "#808080"):
            t = themes.build("custom", color)
            with self.subTest(color=color):
                self.assertEqual(t["panel"], color.upper())
                self.assertGreaterEqual(contrast(t["ink"], t["panel"]), 4.5)

    def test_bad_custom_color_falls_back(self):
        self.assertEqual(themes.build("custom", "red")["panel"], themes.THEMES["light"][1]["panel"])
        self.assertEqual(themes.build("nope")["panel"], themes.THEMES["light"][1]["panel"])

    def test_apply_changes_shared_dict_in_place(self):
        ref = themes.current
        themes.apply("dark")
        self.assertIs(themes.current, ref)
        self.assertTrue(ref["dark"])
        themes.apply("light")
        self.assertFalse(ref["dark"])


if __name__ == "__main__":
    unittest.main()
