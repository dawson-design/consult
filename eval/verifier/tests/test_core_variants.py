"""Core variants for ablation runs: each removes only its rule, and the hook prints it.

python3 -m unittest discover eval/verifier/tests
"""

from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(EVAL_DIR / "scripts"))

import core_variants

CORE = core_variants.CORE.read_text()


def human_rules(text: str) -> list[int]:
    _, body, _ = core_variants.split_section(text)
    return [int(n) for n in re.findall(r"^(\d+)\. ", body, re.MULTILINE)]


class CoreVariantTests(unittest.TestCase):
    def test_a_rule_variant_removes_only_that_rule(self):
        text = core_variants.variant("no-human-8")
        self.assertEqual(human_rules(text), [n for n in human_rules(CORE) if n != 8])
        self.assertEqual(text.split("## Working with the human")[0], CORE.split("## Working with the human")[0])

    def test_a_variant_whose_text_is_gone_raises(self):
        without_rule_8 = core_variants.variant("no-human-8")
        with self.assertRaises(ValueError):
            core_variants.variant("no-human-8", without_rule_8)

    def test_the_variant_hook_prints_the_variant_with_the_plugin_matcher(self):
        settings = core_variants.hook_settings("no-human-8")
        entry = settings["hooks"]["SessionStart"][0]
        printed = subprocess.run(
            ["bash", "-c", entry["hooks"][0]["command"]], check=True, capture_output=True, text=True
        ).stdout
        self.assertEqual(printed, core_variants.variant("no-human-8").strip() + "\n")
        self.assertEqual(entry["matcher"], "startup|clear|compact")


if __name__ == "__main__":
    unittest.main()
