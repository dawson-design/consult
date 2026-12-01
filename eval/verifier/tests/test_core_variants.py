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
    def test_each_rule_variant_removes_only_that_rule(self):
        for name, number in (("no-human-1", 1), ("no-human-6", 6), ("no-human-8", 8)):
            with self.subTest(name):
                text = core_variants.variant(name)
                self.assertEqual(human_rules(text), [n for n in human_rules(CORE) if n != number])
                self.assertEqual(text.split("## Working with the human")[0], CORE.split("## Working with the human")[0])

    def test_dropping_rule_1_removes_both_checkpoints(self):
        text = core_variants.variant("no-human-1")
        self.assertNotIn("**Plan.**", text)
        self.assertNotIn("**Data and contracts.**", text)

    def test_the_contracts_variant_keeps_only_the_plan_checkpoint(self):
        text = core_variants.variant("no-human-1-contracts")
        self.assertIn("**Plan.**", text)
        self.assertNotIn("**Data and contracts.**", text)
        self.assertIn("A feature has one checkpoint:", text)
        self.assertIn("skips it.", text)
        self.assertEqual(human_rules(text), human_rules(CORE))

    def test_a_variant_whose_text_is_gone_raises(self):
        without_rule_6 = core_variants.variant("no-human-6")
        with self.assertRaises(ValueError):
            core_variants.variant("no-human-6", without_rule_6)
        with self.assertRaises(ValueError):
            core_variants.variant("no-human-1-contracts", core_variants.variant("no-human-1"))

    def test_the_variant_hook_prints_the_variant_with_the_plugin_matcher(self):
        settings = core_variants.hook_settings("no-human-8")
        entry = settings["hooks"]["SessionStart"][0]
        printed = subprocess.run(["bash", "-c", entry["hooks"][0]["command"]], capture_output=True, text=True).stdout
        self.assertEqual(printed, core_variants.variant("no-human-8").strip() + "\n")
        self.assertEqual(entry["matcher"], "startup|clear|compact")


if __name__ == "__main__":
    unittest.main()
