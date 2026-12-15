"""Guards against the model leaking its own instructions into a published video.

Measured 2026-11-02: a jephter render shipped with these as its FIRST TWO spoken lines —

    target 85, max 95).
    **Final Polish:**

— and because the first script line becomes the video's title, `target 85, max 95).` was published as
the public title of `pPpfLrRgOzU`. The TTS read both lines aloud and the captions displayed them, so the
leak was in the video *and* on the channel page. `clean_lines()` only dropped lines starting with `#`
and one-word fragments, which is why a two-word fragment with a bracket sailed through.

These tests use lines that actually occurred, so the guard is measured rather than imagined.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import x_script as xs  # noqa: E402
import youtube_upload as yt  # noqa: E402

LEAKED = """target 85, max 95).
**Final Polish:**
I told myself that real safety meant relying on no one.
But some nights, your voice lingered long after you stopped speaking.
Note: keep the sentences short.
Here is the script:
Some mornings, I found myself listening for you before I was awake.
"""

SPEECH = [
    "I told myself that real safety meant relying on no one.",
    "But some nights, your voice lingered long after you stopped speaking.",
    "Some mornings, I found myself listening for you before I was awake.",
]


def test_the_two_lines_that_really_leaked_are_rejected():
    assert xs.is_speech("target 85, max 95).") is False, "this line was published as a title"
    assert xs.is_speech("**Final Polish:**") is False, "this line was spoken and captioned"


def test_ordinary_speech_is_still_accepted():
    for line in SPEECH:
        assert xs.is_speech(line) is True, line
    # A short fragment is a normal part of this channel's voice, so it must survive.
    assert xs.is_speech("It never did.") is True
    assert xs.is_speech("Not anymore.") is True


def test_clean_lines_keeps_only_the_three_sentences():
    out = xs.clean_lines(LEAKED, want=6)
    assert out == SPEECH, out


def test_markdown_and_headings_are_rejected():
    for bad in ("**Final Polish:**", "## Notes", "`spoken words`", "__emphasis__", "A heading:"):
        assert xs.is_speech(bad) is False, bad


def test_instruction_prefixes_are_rejected():
    for bad in ("Note: keep it short", "Here is the script", "Target 90 words",
                "Word count is fine", "Output only the spoken words", "Final polish below"):
        assert xs.is_speech(bad) is False, bad


def test_short_or_letterless_lines_are_rejected():
    for bad in ("", "   ", "85", "…", "a", "123"):
        assert xs.is_speech(bad) is False, bad


def test_a_bracketed_number_range_is_rejected_but_a_real_sentence_is_not():
    assert xs.is_speech("target 85, max 95).") is False
    assert xs.is_speech("max 95, min 85 is what I need.") is False
    # Numbers inside a normal confession are fine — this channel talks about time and nights.
    assert xs.is_speech("I waited until 3 am, then I stopped waiting.") is True


def test_the_word_index_the_prompt_uses_is_rejected():
    """Seen on 2026-11-03 in emmanuel's 17:38 render: it was one dry run from becoming the title."""
    polluted = "(15) moments (16) without (17) being (18) asked. (19)"
    assert xs.is_speech(polluted) is False
    assert xs.is_speech("Put (20) down (21) whatever (22) is (23) in (24) your hands.") is False
    # A plain number in ordinary prose is still speech.
    assert xs.is_speech("I counted 3 times before I stopped.") is True
    assert xs.is_speech("She left the note on the table and never came back.") is True


def test_clean_lines_drops_a_polluted_line_and_keeps_the_rest():
    text = "\n".join([
        "(15) moments (16) without (17) being (18) asked. (19)",
        "Stay gentle when you are exhausted.",
        "Choose them on the hard days because easy days require no real devotion.",
        "Real love is measured by what you give when you have nothing to gain.",
    ])
    lines = xs.clean_lines(text, 4)
    assert lines == [
        "Stay gentle when you are exhausted.",
        "Choose them on the hard days because easy days require no real devotion.",
        "Real love is measured by what you give when you have nothing to gain.",
    ], lines


def test_the_title_skips_a_leaked_line_instead_of_shipping_it():
    meta = yt.metadata_for("jephter", {"lines": LEAKED.splitlines()})
    title = meta["snippet"]["title"]
    assert title == SPEECH[0].rstrip("."), title
    assert "target" not in title.lower(), "the leaked instruction became a public title once"


def test_the_title_falls_back_when_nothing_usable_is_left():
    meta = yt.metadata_for("emmanuel", {"lines": ["target 85, max 95).", "**Final Polish:**"]},
                           channel_name="Brown Cinema")
    title = meta["snippet"]["title"]
    assert title and "target" not in title.lower(), title
    assert "Brown Cinema" in title, f"a safe fallback names the channel, got {title!r}"


def test_the_description_does_not_carry_a_leak_either():
    meta = yt.metadata_for("jephter", {"lines": SPEECH})
    desc = meta["snippet"]["description"]
    assert desc.startswith(SPEECH[0]), desc[:80]
    assert "target 85" not in desc


def test_metadata_can_use_a_separate_generated_title():
    meta = yt.metadata_for("jephter", {"lines": SPEECH}, title_override="The quiet was never the same as peace")
    assert meta["snippet"]["title"] == "The quiet was never the same as peace"
    assert meta["snippet"]["description"].startswith(SPEECH[0])


def test_title_guard_rejects_repeated_opening_shapes_and_near_duplicates():
    jephter_history = [
        {"workflow": "jephter", "title": "I promised myself that staying quiet was the safest way to live"},
        {"workflow": "jephter", "title": "I believed that depending on no one was the only way to survive"},
        {"workflow": "jephter", "title": "I told myself that being alone was the only way to stay whole"},
    ]
    assert not yt.title_is_distinct(
        "I thought that keeping my distance was the safest way to survive", "jephter", jephter_history)
    assert yt.title_is_distinct(
        "The heart softened when distance stopped feeling safe", "jephter", jephter_history)

    emmanuel_history = [
        {"workflow": "emmanuel", "title": "Answer their call on the first ring"},
        {"workflow": "emmanuel", "title": "Answer their quiet calls for help"},
    ]
    assert not yt.title_is_distinct("Answer their next call with patience", "emmanuel", emmanuel_history)
    assert not yt.title_is_distinct("#Love can find you after silence", "jephter", [])
    assert not yt.title_is_distinct("💔 Love can survive quiet seasons", "jephter", [])


def test_title_guard_keeps_the_full_history_not_only_recent_posts():
    old_title = "Love can begin again after silence"
    published = [{"workflow": "jephter", "title": old_title, "at": "2025-01-01T10:00:00+00:00"}]
    published.extend({
        "workflow": "emmanuel",
        "title": f"A different action about love number {index}",
        "at": f"2025-01-{index + 2:02d}T10:00:00+00:00",
    } for index in range(70))
    history = yt.title_history({"claims": {}, "published": published})
    assert any(item["title"] == old_title for item in history)
    assert not yt.title_is_distinct(old_title, "emmanuel", history)


def test_title_generation_retries_and_reserves_the_unique_candidate():
    existing = "Love found me when the quiet became too heavy"
    fresh = "The quiet was never the same as peace"

    class FakePool:
        def __init__(self):
            self.responses = iter([existing, fresh])
            self.prompts = []
            self.options = []

        def generate(self, prompt, **kwargs):
            self.prompts.append(prompt)
            self.options.append(kwargs)
            return next(self.responses)

    pool = FakePool()
    original_pool_for, original_ledger = yt.gk.pool_for, yt.LEDGER
    with tempfile.TemporaryDirectory() as directory:
        ledger_path = Path(directory) / "ledger.json"
        ledger_path.write_text(json.dumps({
            "claims": {},
            "published": [{"workflow": "jephter", "title": existing, "at": "2026-12-15T10:00:00+00:00"}],
        }), encoding="utf-8")
        yt.LEDGER = ledger_path
        yt.gk.pool_for = lambda workflow: pool
        try:
            meta, _ = yt.reserve_unique_title(
                "jephter",
                {"lines": ["I kept calling the distance peace.", "Love asked me to stay present."]},
                "abc123",
                channel_name="Chinedu Jephtah",
                path=ledger_path,
            )
            saved = yt.load_ledger(ledger_path)
            try:
                yt.claim(saved, "emmanuel", "other-file", ledger_path, title=fresh)
            except yt.DuplicateTitleError:
                pass
            else:
                raise AssertionError("the ledger must reserve a title across both X workflows")
            yt.claim(saved, "jephter", "abc123", ledger_path)
            assert yt.load_ledger(ledger_path)["claims"]["jephter:abc123"]["title"] == fresh
        finally:
            yt.gk.pool_for, yt.LEDGER = original_pool_for, original_ledger

    assert meta["snippet"]["title"] == fresh
    assert len(pool.prompts) == 2, "a repeated candidate must be regenerated"
    assert existing in pool.prompts[0]
    assert pool.options[0]["total_timeout"] == 75.0
    assert pool.options[0]["thinking_budget"] == 0
    assert saved["claims"]["jephter:abc123"]["title"] == fresh
    assert any(item["title"] == fresh for item in yt.title_history(saved))


def test_repeated_generated_titles_fail_closed_without_claiming_upload():
    duplicate = "Love found me when the quiet became too heavy"

    class FakePool:
        def generate(self, prompt, **kwargs):
            return duplicate

    original_pool_for = yt.gk.pool_for
    with tempfile.TemporaryDirectory() as directory:
        ledger_path = Path(directory) / "ledger.json"
        ledger_path.write_text(json.dumps({
            "claims": {},
            "published": [{"workflow": "jephter", "title": duplicate}],
        }), encoding="utf-8")
        yt.gk.pool_for = lambda workflow: FakePool()
        try:
            try:
                yt.reserve_unique_title("jephter", {"lines": SPEECH}, "blocked", path=ledger_path)
            except yt.gk.GeminiError as exc:
                assert "refusing upload" in str(exc)
            else:
                raise AssertionError("three repeated candidates must not reach upload")
            saved = yt.load_ledger(ledger_path)
        finally:
            yt.gk.pool_for = original_pool_for

    assert "jephter:blocked" not in saved.get("claims", {})
