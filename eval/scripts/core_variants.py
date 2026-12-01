"""Named variants of agents/.agents/core.md for ablation runs (run.py --core-variant).

Each variant removes one "Working with the human" rule, or part of one, from the
core that the consult arm's SessionStart hook prints. Everything else in the
arm stays the same: the skills, the hook's matcher, and the agent settings. A
variant raises ValueError when the text it removes is not in core.md, so an
edit to the core cannot quietly turn an ablation into a full-core run.

Standard library only, so the tests run in CI.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parents[2]
CORE = REPO_DIR / "agents" / ".agents" / "core.md"
SECTION = "## Working with the human"
ITEM_RE = re.compile(r"^(\d+)\. ", re.MULTILINE)
CONTRACTS_BULLET_RE = re.compile(r"^   - \*\*Data and contracts\.\*\*[^\n]*\n(?:     [^\n]*\n)*", re.MULTILINE)

sys.path.insert(0, str(REPO_DIR / "scripts"))
import build_plugin  # noqa: E402  (repo scripts/, which owns the hook format)


def split_section(text: str) -> tuple[str, str, str]:
    """core.md as (everything up to the human section's heading, its body, the rest)."""
    head, found, rest = text.partition(f"\n{SECTION}\n")
    if not found:
        raise ValueError(f"core.md has no {SECTION!r} section")
    body, sep, tail = rest.partition("\n## ")
    return head + found, body, sep + tail


def drop_human_rule(text: str, number: int) -> str:
    """core.md without human rule `number`, from its numeral to the next rule or the section end."""
    head, body, tail = split_section(text)
    starts = [(int(m[1]), m.start()) for m in ITEM_RE.finditer(body)]
    for index, (rule, start) in enumerate(starts):
        if rule == number:
            end = starts[index + 1][1] if index + 1 < len(starts) else len(body)
            return head + body[:start] + body[end:].lstrip("\n") + tail
    raise ValueError(f"core.md has no human rule {number}")


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise ValueError(f"expected exactly one {old!r} in core.md")
    return text.replace(old, new)


def drop_contracts_checkpoint(text: str) -> str:
    """Human rule 1 keeps its plan checkpoint and loses the data-and-contracts one."""
    text, removed = CONTRACTS_BULLET_RE.subn("", text)
    if removed != 1:
        raise ValueError("expected exactly one data-and-contracts checkpoint in core.md")
    text = replace_once(text, "A feature has two checkpoints:", "A feature has one checkpoint:")
    return replace_once(text, "skips both.", "skips it.")


VARIANTS = {
    "no-human-1-contracts": drop_contracts_checkpoint,
    "no-human-1": lambda text: drop_human_rule(text, 1),
    "no-human-6": lambda text: drop_human_rule(text, 6),
    "no-human-8": lambda text: drop_human_rule(text, 8),
}


def variant(name: str, core_text: str | None = None) -> str:
    """The named variant of core.md (or of `core_text`)."""
    return VARIANTS[name](CORE.read_text() if core_text is None else core_text)


def hook_settings(name: str) -> dict:
    """Claude Code settings whose SessionStart hook prints the named variant, in the plugin's own hook format."""
    return json.loads(build_plugin.hooks_json(variant(name)))
