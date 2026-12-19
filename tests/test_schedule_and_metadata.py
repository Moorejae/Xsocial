from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo


def test_one_post_per_channel_per_day():
    import x_scheduler

    cfg = x_scheduler.load_config()
    day = datetime(2026, 12, 21, 0, 0, tzinfo=ZoneInfo("Africa/Lagos"))
    for name in ("jephter", "emmanuel"):
        sched = x_scheduler.schedule_of(cfg[name])
        assert int(sched.get("daily_count", 0)) == 1, f"{name}: daily_count must be 1"
        slots = x_scheduler.slots_for(name, cfg[name], day)
        posts = [slot for slot in slots if slot["kind"] == "post"]
        produces = [slot for slot in slots if slot["kind"] == "produce"]
        assert len(posts) == 1, f"{name}: expected one post slot, got {len(posts)}"
        assert len(produces) == 1, f"{name}: expected one produce slot, got {len(produces)}"


def test_channel_description_keywords_have_no_em_dash():
    import youtube_upload

    cfg = youtube_upload.json.loads(youtube_upload.CONFIG.read_text(encoding="utf-8"))
    for name in ("jephter", "emmanuel"):
        workflow = cfg[name]
        assert workflow.get("channel_description"), f"{name}: missing channel_description"
        assert workflow.get("keywords"), f"{name}: missing keywords"
        assert "—" not in workflow["channel_description"]
        meta = youtube_upload.metadata_for(name, {"lines": ["I told myself I was fine."]},
                                           channel_name="Chinedu Jephtah")
        description = meta["snippet"]["description"]
        assert "—" not in description
        assert "Topics:" in description
        assert workflow["keywords"][0] in description
        assert meta["snippet"]["tags"] == [str(k).lower() for k in workflow["keywords"][:15]]
