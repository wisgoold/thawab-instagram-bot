"""Unit tests for quote selection, state cycling, and 1080x1080 rendering."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from src.main import load_quotes, save_state, load_state, select_next_quote
from src.renderer import CANVAS_SIZE, render_quote_card


class TestThawabBot(unittest.TestCase):
    def test_quotes_schema_is_valid(self) -> None:
        quotes = load_quotes()
        self.assertGreaterEqual(len(quotes), 20)
        for q in quotes:
            for key in ("id", "type", "text", "source", "page", "caption"):
                self.assertIn(key, q)
                self.assertTrue(str(q[key]).strip())

    def test_select_next_quote_skips_posted_and_cycles(self) -> None:
        quotes = [
            {"id": 1, "text": "أ", "source": "م1"},
            {"id": 2, "text": "ب", "source": "م2"},
        ]
        state = {"posted_ids": [1], "last_posted_at": None}
        nxt = select_next_quote(quotes, state)
        self.assertEqual(nxt["id"], 2)

        state["posted_ids"] = [1, 2]
        cycled = select_next_quote(quotes, state)
        self.assertEqual(cycled["id"], 1)
        self.assertEqual(state["posted_ids"], [])

    def test_render_quote_card_outputs_1080_png(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "card.png"
            render_quote_card(
                text="«نَضَّرَ اللَّهُ امْرَأً سَمِعَ مِنَّا شَيْئًا فَبَلَّغَهُ كَمَا سَمِعَ، فَرُبَّ مُبَلِّغٍ أَوْعَى مِنْ سَامِعٍ»",
                source="رواه الترمذي (2657)",
                output_path=out,
            )
            self.assertTrue(out.is_file())
            with Image.open(out) as img:
                self.assertEqual(img.size, CANVAS_SIZE)
                self.assertEqual(img.format, "PNG")

    def test_state_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "state.json"
            save_state({"posted_ids": [3, 7], "last_posted_at": "2026-12-31T00:00:00Z"}, p)
            loaded = load_state(p)
            self.assertEqual(loaded["posted_ids"], [3, 7])
            self.assertTrue(json.loads(p.read_text(encoding="utf-8"))["last_posted_at"])


if __name__ == "__main__":
    unittest.main()
