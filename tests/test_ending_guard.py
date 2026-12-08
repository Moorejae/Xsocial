"""The ending guard must not crash on the path it exists for.

Measured 2026-12-08 on the new host: emmanuel's render died with
`NameError: name 'DANGLING' is not defined`, raised inside `repair_ending` — the guard that closes a
real sentence or drops a truncated one. The name it meant is the predicate `truncated()`, which is
what `complete_ending()` already uses, so the guard only failed on scripts that actually needed it.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import x_script  # noqa: E402


def test_a_long_line_missing_only_its_full_stop_is_closed():
    lines = ["I kept the door unlocked in case you came back",
             "Some evenings the house was too quiet"]
    kept, dropped = x_script.repair_ending(lines)
    assert kept[-1] == "Some evenings the house was too quiet.", kept
    assert dropped == [], dropped


def test_a_line_ending_on_a_dangling_word_is_dropped():
    lines = ["I kept the door unlocked in case you came back.",
             "And then I realised that I was not"]
    kept, dropped = x_script.repair_ending(lines)
    assert kept == ["I kept the door unlocked in case you came back."], kept
    assert dropped == ["And then I realised that I was not"], dropped


def test_a_short_line_ending_on_a_preposition_is_dropped():
    lines = ["The radio plays the songs we used to love.",
             "You just stand together in"]
    kept, dropped = x_script.repair_ending(lines)
    assert kept == ["The radio plays the songs we used to love."], kept
    assert dropped == ["You just stand together in"], dropped
