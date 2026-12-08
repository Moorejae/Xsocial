---
name: x-host-move
description: 'Move the two X channels to a different machine (a new VPS, a shared host, or a rebuild after a host is deleted): the order that avoids double posting, what git cannot carry, which YouTube call proves the ledger is safe to start empty, and the traps measured on 2026-12-08 (buffered logs, root-owned files breaking the next git pull, a deploy script that wants to bind :80, and mail settings that lived only on the dead box). Use when the pipeline host changes, when a host is deleted, or when a fresh machine has to start posting tomorrow.'
---

# Moving the pipeline to another machine

The ledger is the only thing that stops the same video being posted twice, and it is **per machine**. So a move is not
a copy: it is *prove what has already been published, then hand the claim over*. Done in that order on 2026-12-08 it
took one pass to be live again; done in the other order it republishes a day.

## When to use

- The host was deleted, replaced, or is being rebuilt.
- You are standing up a second machine and need to know why "just start the timer" is the wrong first step.
- A fresh clone needs to know which files are not in git.

## The order

```
1. read the target channel state from YouTube      (before touching anything)
2. stage the code, venv, secrets, media on the new host
3. run the tests there                              (71 passed, 0 failed)
4. install the units and timers but leave them disabled
5. only then `enable --now`, and watch the first pass
6. disable / delete the old machine's timers or task
```

Step 1 is the one people skip. There is no local copy of the ledger — it lives on the host that renders — so if that
host is gone, the ledger is gone. That is safe **only** if nothing was published today. Prove it:

```bash
# on the new host, as the pipeline user, with the sealed token already in place
python3 - <<'PY'
import json, sys, urllib.request
sys.path.insert(0, "/opt/x/scripts")
import youtube_auth as ya
for wf in ("jephter", "emmanuel"):
    tok = ya.refresh(wf)
    hdr = {"Authorization": f"Bearer {tok}"}
    d = json.load(urllib.request.urlopen(urllib.request.Request(
        "https://www.googleapis.com/youtube/v3/channels?part=contentDetails,snippet&mine=true",
        headers=hdr), timeout=30))
    ch = d["items"][0]
    up = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    d2 = json.load(urllib.request.urlopen(urllib.request.Request(
        f"https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId={up}&maxResults=5",
        headers=hdr), timeout=30))
    print(wf, ch["snippet"]["title"])
    for it in d2["items"]:
        print("   ", it["snippet"]["publishedAt"], "|", it["snippet"]["title"][:60])
PY
```

`publishedAt` on the uploads playlist **is** the post time. If a channel has an entry dated today, do not start the
scheduler for that channel until you have seeded `out/publish_ledger.json` (a `published[]` entry with
`workflow`, `at`, `video_id`) — the scheduler's own "already published today" check reads that file, not YouTube.

Measured 2026-12-08: newest posts were `2026-11-28T09:16:29Z` (jephter) and `2026-11-28T09:45:52Z` (emmanuel), so an
empty ledger was safe and the first pass was today's catch-up.

## What git cannot carry

| Item | Why | How |
| :--- | :--- | :--- |
| `.env` | git-ignored; carries the host, the key path and the mail settings | `scp` it, then `chmod 600` and `chown` it to the pipeline user |
| `Gemini api key` | git-ignored **by shape** | `scp`, `chmod 600` |
| `secrets/master.key`, `secrets/youtube/*.json` | sealed tokens | `scp -r secrets`, `chmod 600`, `chmod 700` the dirs |
| `jephtah/`, `emmanuel/` | ~443 MB of media, git-ignored | `scp -q -r`, then `sync_media.py --verify` must print `identical` |
| the ledger, the renders, the logs | host-only, regenerable except the ledger | see step 1 |

**Mail settings hide in the old host's `.env`.** L3 escalation cannot send without `SMTP_HOST`, `SMTP_PORT`,
`SMTP_USER`, `SMTP_PASS`, `EMAIL_FROM`, `EMAIL_TO`, and they are not in the repo. On a shared host the pipeline user
usually cannot read the other product's env, so copy those six values into this project's own env (mode 600) and prove
it: `x_watchdog.py --test-mail` -> `mail: sent to … via smtp.gmail.com:587`.

## Traps measured on 2026-12-08

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| `out/scheduler.log` and `journalctl` stay empty during a render | the wrapper redirects Python's stdout with `exec … >> log`, so it is block-buffered until the process exits | watch `pgrep -af x_render` and `out/` instead of tailing; the log fills at the end |
| `git` refuses `/opt/x`: *"detected dubious ownership"* | root is not the owner of the tree | `runuser -u x -- git -C /opt/x …`; do not add a `safe.directory` entry |
| the next `git pull` fails with permission denied on uploaded files | `scp` as root leaves root-owned files in the worktree | `chown -R x:x`; deploy the site to a path **outside** the worktree |
| `deploy_site.py` wants to `apt install nginx` and bind `:80` | it was written for a dedicated VPS | on a shared host serve `127.0.0.1:8082` from a unit and copy pages to `<REMOTE_ROOT>/site` |
| the first pass renders and posts much later than the slot | this is catch-up, by design: the scheduler serves *today's* slots, not history | expected; missed *days* are not backfilled and that is a separate decision |

## Verification

```bash
systemctl is-enabled x-daily.timer x-watchdog.timer     # enabled enabled
systemctl list-timers 'x-*' --no-pager                  # next elapse within 15 / 30 min
/opt/x/.venv/bin/python /opt/x/tests/run_tests.py       # 0 failed, on the host
/opt/x/.venv/bin/python /opt/x/scripts/x_scheduler.py --status   # today's four slots per channel
```

Then one real pass, and read what it actually did — a claimed post is only proven by the upload:
`tail -20 /opt/x/out/scheduler.log`, and the ledger's `published[]` entry with the video id.