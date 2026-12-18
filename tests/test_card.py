import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import public_repos
from card import W, build_card
from generate_svg import main

ROOT = Path(__file__).resolve().parents[1]
GITHUB = dict(repos=46, commits=15808, prs=7014)
STARS = {r: 12345 for r, _, _ in public_repos.REPOS}


class CardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dark = ET.fromstring(build_card("dark", GITHUB, STARS))

    def test_dark_and_light_build_valid_xml(self):
        for mode in ("dark", "light"):
            svg = build_card(mode, GITHUB, STARS)
            root = ET.fromstring(svg)
            self.assertTrue(root.tag.endswith("svg"))
            self.assertEqual(root.get("width"), str(W))
            self.assertLess(len(svg.encode()), 150_000)
            self.assertNotRegex(svg, r"@keyframes|<script|<image|href=")
            self.assertIn("SCTTBNSN.NFO", svg)
            self.assertIn("[ EOF ]", svg)

    def test_portrait_matches_every_pixel(self):
        path = self.dark.find(".//*[@id='portrait']")
        rows = [list("." * 104) for _ in range(132)]
        for match in re.findall(r"M(\d+) (\d+)h(\d+)", path.get("d")):
            x, y, width = map(int, match)
            rows[y][x : x + width] = "#" * width
        source = (ROOT / "portrait.txt").read_text().splitlines()
        self.assertEqual(["".join(row) for row in rows], source)

    def test_nothing_outside_viewbox(self):
        root = self.dark
        height = int(root.get("height"))
        self.assertEqual(root.get("viewBox"), f"0 0 {W} {height}")
        for element in root.iter():
            for coord, limit in [("x", W), ("y", height)]:
                self.assertTrue(0 <= float(element.get(coord, 0)) <= limit)

    def test_live_values_and_links(self):
        svg = build_card("dark", GITHUB, STARS)
        for value in ("15,808", "7,014", "46"):
            self.assertIn(f">{value}</text>", svg)
        self.assertEqual(svg.count("12,345 *"), len(STARS))
        readme = (ROOT / "README.md").read_text()
        for repo in STARS:
            self.assertIn(f">{repo.split('/')[1]}</text>", svg)
            self.assertIn(f"https://github.com/{repo}", readme)
        self.assertIn('href="https://scottbenson.dev"', readme)
        self.assertIn("https://codeswhat.com", readme)

    def test_missing_and_zero_stars_are_distinct(self):
        svg = build_card(
            "light", {}, {"CodesWhat/drydock": 0, "CodesWhat/portwing": None}
        )
        ET.fromstring(svg)
        self.assertEqual(svg.count(" *</text>"), 1)
        self.assertIn(">0 *</text>", svg)
        self.assertIn(">portwing</text>", svg)

    def test_daily_refresh_writes_both_variants(self):
        with (
            patch("generate_svg.get_github_stats", return_value=GITHUB),
            patch("generate_svg.get_claude_stats", return_value={}),
            patch("generate_svg.get_token_usage_stats", return_value={}),
            patch("generate_svg.save_stats_cache"),
            patch("generate_svg.public_repos.get_stars", return_value=STARS),
            patch.object(Path, "write_text", autospec=True) as write,
        ):
            main()
        self.assertEqual(write.call_count, 2)
        for mode in ("dark", "light"):
            write.assert_any_call(
                ROOT / f"{mode}_mode.svg",
                build_card(mode, GITHUB, STARS),
                encoding="utf-8",
            )
