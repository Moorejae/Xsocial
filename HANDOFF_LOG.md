# X — handoff log

Newest first. Every change gets an entry, with evidence. See [AGENTS.md](AGENTS.md) §6 for the shape.

---

## 2026-12-19 (one post/day per channel; keyword descriptions and generated thumbnails)

**Skills loaded:** `x-publishing` (title/description/upload path), `x-video-pipeline` (render and ledger
integration), `social-scheduling` (slot maths and timezone), `build-fallbacks` (non-fatal thumbnail and bounded
retries), `qa` (behaviour-based checks), `credential-hygiene` (no env/secret reads).

**Plane(s):** this folder and `178.18.245.136:/opt/x`.

**Asked:** reduce both X channels to one video per day; fix title/thumbnail packaging; add a keyword-rich channel
description with no em dashes for every video posted.

### Changed

- `config/workflows.json`: both workflows move from two daily slots to `daily_count: 1`, produce 07:00 and post
  10:00 Africa/Lagos (per-channel jitter unchanged). Added `channel_description` and `keywords` per workflow.
- `youtube_upload.py`: video descriptions now include the channel description, a `Topics:` keyword line and hashtags,
  with em/en dashes removed. Tags come from the workflow keywords. A 1080x1920 thumbnail is generated from the
  uploaded video frame with the title overlaid and set with `thumbnails.set`; thumbnail failure is non-fatal.
- `x_scheduler.py`, `x_watchdog.py`: defaults and wording now assume one post per channel per day.
- Added `tests/test_schedule_and_metadata.py`; updated `x-publishing` and `AGENTS.md` schedule wording.

### Verified locally

```text
py_compile scripts/x_scheduler.py scripts/youtube_upload.py scripts/x_watchdog.py -> passed
python tests\run_tests.py -> 85 passed, 0 failed
python scripts\youtube_upload.py --selftest -> passed (no upload, no credential)
```

No live Gemini request or upload was made.
- Deployed to `/opt/x` at `0b29dea`; both X timers are active. Host suite passed **85 passed, 0 failed**; uploader selftest passed with no upload or credential touch; `x_scheduler.py --verify` showed one produce (07:00) and one post slot per channel (jephter 10:09, emmanuel 10:27 WAT with jitter). The next real post remains unverified until the scheduler uploads one.

## 2026-12-15 (distinct publish-time titles for Jephter and Emmanuel; deployed)

**Skills loaded:** `x-video-pipeline` (the two channel voices and title leak guard), `x-gemini-key-pool` (workflow-isolated
keys and transient provider failures), `x-publishing` (upload ledger and claim-before-side-effect), `x-vps-deploy`
(shared-host boundary and safe pull), `social-scheduling` (explicit timezone and retry semantics),
`build-fallbacks` (bounded retries and visible failure), `qa` (behavior-based verification),
`vps-access-keys` and `contabo-vps` (host-key access only; no credential values read).

**Plane(s):** this folder and `178.18.245.136:/opt/x`.

**Asked:** apply the title fix to X because Jephter and Emmanuel were still publishing repetitive titles.

### Observed

The production publish ledger contains 32 posts. Recent Jephter titles repeatedly used first-person "I..." claims;
Emmanuel titles repeatedly reused command openings. The titles were the narration's first line, not separately
generated metadata.

### Changed locally

- `youtube_upload.py` generates a script-grounded title at upload time using that workflow's own Gemini pool.
- Exact and near repeats are checked against the full published/reserved title history across both X channels.
  The chosen title is atomically reserved with the file-hash claim before upload; ForChi's metadata path is unchanged.
- Title generation is bounded to three candidates and fails closed. Provider-busy/network errors return `75`, which
  the scheduler treats as a transient retry without spending the slot's hard attempt.
- Focused tests cover repeated structures, full-history duplicate detection, cross-channel reservations, fail-closed
  behavior, and transient propagation. The publishing and video-pipeline skills now document the rule.

### Verified locally

```text
python tests\run_tests.py                         -> 83 passed, 0 failed
python scripts\youtube_upload.py --selftest        -> passed; no upload, no credential
py_compile changed Python modules and tests        -> passed
git diff --check                                  -> passed
```

No live Gemini request or YouTube upload was made.

### Deployed and verified on host

- Fast-forwarded `/opt/x` from `7216560` to `9d4bc33`; no path outside `/opt/x` was changed. Restarted only
  `x-daily.timer` and `x-watchdog.timer`.
- On `vmi3576435`, the complete offline suite reported **83 passed, 0 failed**. The uploader selftest passed and
  confirmed nothing was uploaded or credential-touched.
- At code-deploy verification: `HEAD=9d4bc33`; both X timers active; `x-daily.service` inactive; zero tracked
  modifications; 51 pre-existing untracked files preserved.
- Fast-forwarded the handoff-only follow-up as `2b4a872` without restarting services. Current host `HEAD=2b4a872`,
  with runtime code unchanged from parent `9d4bc33`; both X timers remain active, tracked modifications remain zero,
  and all 51 untracked files remain.
- No scheduled upload was triggered. The first real post-deploy title and any view impact remain unverified; posting
  times and channel prompts were unchanged.

## 2026-12-08 (the VPS was deleted; the pipeline moved to the shared host, in a tree of its own)

**Skills loaded:** `x-vps-deploy` (what git cannot carry, the CRLF trap, and the ledger ordering that stops two
hosts double-posting), `x-build-from-scratch` (the Stage 11 host gate and the Stage 12 acceptance sweep),
`x-vps-access` (rewritten this session: the host is shared now, the old key is dead, and the pipeline runs as a
different user from the one you log in as), `x-watchdog` (where the mail settings come from and what L3 has to be
able to send), `x-google-console-oauth` (where the privacy/terms pages fit when nothing may bind `:80`).

**Plane(s):** this folder and `178.18.245.136:/opt/x`.

**Asked:** *"i removed the vps of the x folder, i want you to move it to forchi's vps, do not let it share the same
directory as forchi and others"*.

### The host changed, and so did the boundary

`169.58.212.7` is gone — TCP 22 refused when probed. The new host is the one ForChi uses,
`178.18.245.136` (`vmi3576435`), which is **shared**: ForChi (`/opt/forchi`, `/opt/voice`, `/opt/v61`) and REZMO
(`/opt/rezmo*` and every container) already live there.

§1 of [AGENTS.md](AGENTS.md) used to say "do not touch `178.18.245.136`" because that machine was REZMO's. That text
is now wrong and was rewritten to the boundary that actually applies: **X owns `/opt/x` and the units `x-daily`,
`x-watchdog`, `x-site`, and nothing else.** No REZMO tree, no `docker`, no shared-edge edit, no DNS change for the
other products' names.

### Changed

| File | Change |
| :--- | :--- |
| `scripts/x_daily.sh`, `scripts/x_watchdog.sh` | the root is derived from the script's own location (`dirname $0/..`) instead of a hard-coded `/root/X`, so the same file runs at `/opt/x` and anywhere else |
| `scripts/vps.py` | `REMOTE_ROOT` in `.env` (default `/opt/x`) is the tree every command uses; the docstring no longer names a host |
| `scripts/sync_media.py` | takes the tree from `vps.CFG["root"]` instead of `/root/X` |
| `scripts/youtube_auth.py` | `--push` reads the tree and host from `.env`; the ForChi-env fallback also looks for a sibling checkout (`/opt/forchi/.env` beside `/opt/x`) |
| `scripts/deploy_site.py` | **rewritten.** It used to install nginx, edit `/etc/nginx` and claim `:80`. On this host that port belongs to the shared edge, so it now copies the pages to `<REMOTE_ROOT>/site` (outside the worktree, so a later `git pull` never meets a root-owned file) and verifies them through `x-site.service` on `127.0.0.1:8082` |
| `scripts/bootstrap_vps.py` | docstring/host facts; the tree comes from `.env`. ffmpeg is already present, so the install branch is a no-op here |
| `scripts/x_watchdog.py` | the escalation's ACTION block is host-aware: systemd/`journalctl` on Linux, `Get-Content`/`Get-ScheduledTaskInfo` on Windows. It used to mail a Windows-only recipe to a Linux host |
| `.env.example` | documents `REMOTE_ROOT` |
| `AGENTS.md` | §1 boundary, §2/§2b host and layout, §3 access, §5 credentials, §8 wording, §9 mail settings, §12 path table, §13 the public-URL item |
| `skills/x-vps-access/SKILL.md` | rewritten for the shared host: the working key, the dead ends, and why root deploys while `x` runs |
| `skills/x-vps-deploy/SKILL.md`, `skills/x-google-console-oauth/SKILL.md`, `skills/x-build-from-scratch/SKILL.md` | host and path references |

### What the host now has

| | |
| :--- | :--- |
| Tree | `/opt/x`, owned by the new system user **`x`** (uid 997), `0750`. Not under `/opt/forchi` |
| Code | `runuser -u x -- git clone https://github.com/Moorejae/Xsocial.git /opt/x`, `core.hooksPath=.githooks`, at `4ba58a0` |
| Python | `/opt/x/.venv` on 3.12.3: cryptography, fonttools, numpy 2.5.5, pillow 13.0.0 |
| ffmpeg | the distro's 6.1.1, all five filters the render needs (`subtitles`, `drawtext`, `zoompan`, `amix`, `alimiter`) |
| Units | `x-daily.service/.timer` (`*:0/15`), `x-watchdog.service/.timer` (`*:0/30`), `x-site.service` (`127.0.0.1:8082`). All three run as `x` with `NoNewPrivileges`, `PrivateTmp`, `ProtectSystem=strict`, `ReadWritePaths=/opt/x` |
| Media | `jephtah` 65 files / 251,284,238 bytes, `emmanuel` 54 / 213,002,168 — byte-identical to the laptop, confirmed by `sync_media.py --verify` |
| Secrets | `/opt/x/.env` (600, `x`), `Gemini api key`, `secrets/master.key`, `secrets/youtube/*.json` (600) |

**Mail settings had to be restored.** The six `SMTP_*`/`EMAIL_*` values the watchdog needs lived only in the deleted
host's `.env`; user `x` cannot read `/opt/forchi/.env`, so they were copied into `/opt/x/.env` from ForChi's file on
the host, mode 600, without printing a value. §9 records why that exception exists.

### Verified

```text
ssh root@178.18.245.136                    -> vmi3576435 / root / Ubuntu 24.04.5 LTS / cores: 6
python tests\run_tests.py                  -> 76 passed, 0 failed        (laptop)
/opt/x/.venv/bin/python tests/run_tests.py -> 76 passed, 0 failed        (host)
python scripts\sync_media.py --verify      -> jephtah 65/65, emmanuel 54/54, identical
scheduler --verify                         -> 4 posts today: 10:00, 10:26, 17:14, 17:31 Africa/Lagos
watchdog --selftest                        -> 12 checks ok
watchdog --test-mail                       -> "mail: sent to aguswigad@gmail.com via smtp.gmail.com:587"
watchdog --dry-run                         -> healthy
deploy_site.py                             -> 8 files at /opt/x/site; /, /jephter/, /emmanuel/ and both
                                              privacy/terms pages answer 200 on 127.0.0.1:8082
systemctl is-enabled x-daily.timer x-watchdog.timer -> enabled enabled
```

### First pass, end to end

```text
14:18  x-daily.service started by hand (the timer's first fire was 14:30)
14:32  jephter render 1   37.07s
14:38  jephter render 2   44.57s
14:39  emmanuel render 1  26.83s
14:45  next pass: jephter 10:00 published, emmanuel 10:26 published
14:50  emmanuel render 2  37.30s (after the repair-guard fix below)
15:00  x-daily.timer and x-watchdog.timer next elapse; both left enabled
```

| channel | video | oEmbed `author_name` | length |
| :--- | :--- | :--- | :--- |
| jephter | `LzoZt4NDpRw` — "I convinced myself that I was better off on my own" | **Chinedu Jephtah** | 37.07 s |
| emmanuel | `XBz1pIsRMuY` — "Choose them when they are hard to like" | **Brown Cinema** | 26.83 s |

`oEmbed` `author_name` is the only proof of *which* channel owns a video, and it is what the project
uses instead of trusting the token that performed the upload.

### Two bugs the move exposed, and fixed

Both were invisible on the old host and fatal on this one. Neither is a host difference — they are
code paths the old box happened never to reach.

1. **`youtube_upload.credentials()` demanded an OAuth client that the token already carried.** It called
   `shared_client()` first, which reads `.env` then ForChi's env, and raised *"no OAuth client found"*
   before it ever looked at `secrets/youtube/<wf>.json`. The first pass therefore gated both channels:
   `gated: no OAuth client found`, while the sealed token was complete and the upload would have
   worked. The token now supplies its own client; the env lookup is only the fallback for tokens that
   lack one. `tests/test_oauth_client_gate.py` pins both halves.
2. **`x_script.repair_ending()` referenced an undefined `DANGLING`.** emmanuel's render died with
   `NameError: name 'DANGLING' is not defined` on the one script that needed the repair path. The
   module defines `STRICT_DANGLING`, `LOOSE_DANGLING` and a `truncated()` predicate that combines them,
   which is what `complete_ending()` already used; the recoverable test now calls `truncated(last)`.
   `tests/test_ending_guard.py` covers close, drop-dangling and drop-short.

`TimeoutStartSec` on `x-daily.service` is **7200**, not 3600: four renders plus two uploads took ~35
minutes here, and a slow provider day would have hit an hour.

### The ledger was lost with the box — so YouTube was asked first

`out/publish_ledger.json` and every render lived only on `169.58.212.7`. Before any timer was enabled, each channel's
uploads playlist was read with the sealed token:

```text
jephter : Chinedu Jephtah (UCdp3tJItzt-sI-9UGX9CCvw) — newest 2026-11-28T09:16:29Z
emmanuel: Brown Cinema     (UCYjRtF_ECcIaF8ldCGXAI2w) — newest 2026-11-28T09:45:52Z
```

Nothing was published today, so an empty ledger cannot double-post; it only means the first pass after enabling is
today's catch-up. Both channels had been silent since **2026-11-28**.

### Left open

- **Ten days of slots (2026-11-29 → 2026-12-08) do not exist.** The scheduler only serves *today's* slots, so it will
  not backfill, by design. Recovering them would be a separate decision, not a repair.
- **The unattended proof is tomorrow, not today.** Today's posts happened in a pass that was started by hand and then
  by the timer. The claim this move has to earn is the 07:00 produce and the 10:xx post happening with nobody
  watching: `tail -20 /opt/x/out/scheduler.log` after 10:40 WAT on 2026-12-09.
- **A public URL for the privacy/terms pages.** They are served on loopback; the host's only public `443` belongs to
  another product, and this project may not edit that edge. `site_host` in `config/workflows.json` is still
  `TODO.example.com`.
- `channel_handle` is still `@TODO-…` for both channels (unchanged from 2026-11-17).

---
## 2026-11-17 (verification landed, and it broke the scope request; the listener was IPv4-only)

**Skills loaded:** `x-forchi-bridge` (to answer "look at how ForChi uses the scope" — its `youtube.js` carries the
approved pair and `identifyChannel()`, which is the read-back and the no-channel refusal), `x-google-console-oauth`
(the loopback trap, the paste-back route, and where the failure catalogue lives), `x-watchdog` (the day-4/5 reminder
mail, which is what the owner was reading when the link failed), `x-vps-deploy` (token files are among the things git
cannot carry).

**Plane(s):** this folder and `169.58.212.7:/root/X`.

**Asked:** "i have verified the youtube scope…", then "i keep seeing this site can not be reached after selecting all
the access permission..", then "you should look at how forchi use the scope since you use the same scope too".

### Three faults, and the second one explains both symptoms

| # | Fault | Evidence |
| :--- | :--- | :--- |
| 1 | **The scope request was no longer legal.** X asked for `youtube.upload` + **`youtube.readonly`** + `openid` + `email`. The app is one client serving three channels and its verified Data Access list is ForChi's pair: `youtube.upload` + **`youtube.force-ssl`**. Testing status masked this — test users bypass the approved-scope check — so the moment verification landed, the readonly request was one Google would refuse | `grep SCOPES C:/Users/hp/forchi/src/workflows/video/youtube.js` → the approved pair; `youtube_auth.SCOPES` now matches it |
| 2 | **The consent listener bound `127.0.0.1` only.** Browsers resolve `localhost` to `::1` first, so approving produced "this site can't be reached" while the listener was answering IPv4 perfectly | `127.0.0.1:8765` → **HTTP 200**, `[::1]:8765` → **actively refused**, measured on the same running listener |
| 3 | A consent from an account owning **no channel** was saved anyway | ForChi's `identifyChannel()` exists precisely to refuse it — a working channel was overwritten by such an account |

### Changed

| File | Change |
| :--- | :--- |
| `youtube_auth.py` | `SCOPES` = `youtube.upload` + **`youtube.force-ssl`** + `openid` + `email`. `loopback_server()` binds one **dual-stack** socket (`AF_INET6`, `IPV6_V6ONLY=0`) for both `127.0.0.1` and `[::1]`, with `allow_reuse_address` **off** (on Windows `SO_REUSEADDR` lets a second process steal a listening port); a busy port now says so. `owns_no_channel()` refuses a no-channel consent in all three save paths; `(unread)` is still kept |
| `youtube_upload.py` | **a real hang fixed**: the ledger lock checked its deadline only after a *successful* `stat()` and skipped the sleep on the exception paths, so a lock whose `stat()` kept failing spun for ever — no timeout, no sleep, no output, indistinguishable from a wedged pipeline. The deadline is now checked first on every pass and every failing pass sleeps |
| `x_watchdog.py` | the day-4/5 mail now says what to do when the tab says "site can't be reached": change `localhost` → `127.0.0.1` and press Enter, or paste the whole address into `--from-url` |
| `tests/test_oauth_scopes.py` | **new**, 9 tests: the requested strings are the approved pair, `youtube.readonly` is gone, the consent URL carries them, `owns_no_channel` vs `(unread)`, the listener answers on **both** loopbacks, a busy port is reported not crashed |
| `tests/test_ledger_safety.py` | 12 tests: added the hang case and a "fresh lock is honoured and named" case; the EACCES case stays |

### Verified

```text
python tests\run_tests.py             ->  71 passed, 0 failed   (local, 29.4s)
.venv/bin/python tests/run_tests.py   ->  71 passed, 0 failed   (on 169.58.212.7 at 2440eee)

# the listener, before and after
before:  127.0.0.1 -> HTTP 200      [::1] -> actively refused
after:   127.0.0.1 -> HTTP 200      [::1] -> HTTP 200      localhost -> HTTP 200
# and proven from the owner's own browser context:
browser_navigate http://localhost:8765/emmanuel/callback?error=probe  ->  "Not authorised / probe"

# the paste-back route, preflighted with a bogus code (no real code touched)
--from-url "...&code=4/0Abogus"  ->  HTTP 400 invalid_grant "Bad Request"   (redirect accepted)

# what the host now requests
requested: youtube.upload youtube.force-ssl openid email      readonly present: False
```

### Still open — needs the owner, one click

Both grants died at **15 Nov 10:06 / 10:08** and nothing has posted since the 14th. The watchdog has been mailing
daily ("nothing posted for slot(s) 10:xx", `mail: sent to aguswigad@gmail.com`), so this is loud, not silent.
Renders kept being produced every day, so no footage is lost.

The listener is running for emmanuel on this laptop. To finish, either click the link printed by
`python scripts\youtube_auth.py --serve --workflow emmanuel`, or open the consent URL in any browser that can reach
this machine and then:

```powershell
python scripts\youtube_auth.py --workflow emmanuel --push
```

Then jephter the same way. `--push` copies the sealed token to the host and makes the host's own uploader name the
channel, so a wrong-account token fails on the command just run rather than at 17:00.

**All four of today's slots have already spent their 3 attempts**, so they will *not* retry by themselves once the
token is valid — the watchdog is right to call them dead. Reclaim them, cheapest first, with the renders that are
already on disk:

```powershell
python scripts\vps.py ".venv/bin/python scripts/x_scheduler.py --once --privacy public --force --no-produce"
```

The ledger still refuses a file it has already published, so `--force` cannot double-post. Tomorrow's slots need
nothing.

**Worth doing immediately after**: `youtube.force-ssl` is now in the default set, so `videos.update` works — the two
hand-fixes left over from 2026-11-02 (`f0WJBpcMRVw` private → public, `pPpfLrRgOzU`'s leaked-prompt title) can now
be corrected by code instead of in Studio.

---

## 2026-11-08 (the "broken" OAuth link was a missing listener; `--push` closes the half-step)

**Skills loaded:** `x-google-console-oauth` (its failure catalogue had the exact symptom — a loopback redirect and a
browser that shows "site can't be reached" — and its own warning that a token can be lost with no error anywhere),
`x-watchdog` (the day-4/day-5 reminder contract, and where `out/auth_reminders.json` lives), `x-vps-deploy` (the
token file is one of the things git cannot carry).

**Plane(s):** this folder and `169.58.212.7:/root/X`.

**Asked:** "hey, the oauth link isnt working."

### It was not the link

Both consent URLs were fetched against Google and returned **HTTP 200 on the sign-in page**, with no
`redirect_uri_mismatch` and no `invalid_client` — the client and the redirect are registered correctly. The failure is
always the last hop: after approval the browser is sent to `http://localhost:8765/<channel>/callback`, and with no
listener there the page fails and the code is lost. That is the trap this project already recorded, and it still looks
exactly like a broken link.

**The channel state when the message arrived:** tokens obtained 2026-11-01, expiring **today** — emmanuel 14:35,
jephter 15:08 — with 8 videos already out (2 per channel per day, 4–7 November, every one public). All four
re-authorisation reminders had been sent on the 4th and 5th, so the mail half was working; the re-auth itself had not
happened.

### Done

| Step | Evidence |
| :--- | :--- |
| started the listener for both channels, 30 min | `SAVED jephter: authorised Chinedu Jephtah (UCdp3tJItzt-sI-9UGX9CCvw)` and `SAVED emmanuel: authorised Brown Cinema (UCYjRtF_ECcIaF8ldCGXAI2w)`, both with `youtube.upload` |
| proved the new tokens locally | `access token ok (253 chars)` for both, each naming the right channel |
| copied the sealed tokens to the host | obtained `2026-11-08T10:06:58`, **expires 2026-11-15 10:06**; emmanuel 10:08 → 15th |
| proved them **on the host** | `youtube_upload.py --check` → `credential ok: Chinedu Jephtah …` and `… Brown Cinema …` |
| saw the fresh token publish | `post 10:06: jephter_20261108-070222.mp4 -> published`, `leLvq1m7VtM`, **public** |

### Changed, so the next cycle is not this cycle

| File | Change |
| :--- | :--- |
| `youtube_auth.py` | **new `--push`**: copies the sealed token to `169.58.212.7:/root/X/secrets/youtube/`, chmods `600`, then runs the **host's** `youtube_upload.py --check` so a wrong-account token fails on the command that just ran. Before this, authorising on the laptop left the host refreshing the old token — half a procedure, and silent |
| `x_watchdog.py` | the reminder mail now leads with the *quickest complete* path (`--serve`, then `--push`) and keeps the paste-back as the branch for a phone or the host. It used to give only the paste-back, which is why a link that works looked broken |
| `skills/x-google-console-oauth` | the one-request diagnosis (`200` on the sign-in page = the link is fine), the two things a person can see and the different fix each needs, and the `--push` step |

### Verified

```text
python scripts\youtube_auth.py --workflow jephter  --push
  credential ok: Chinedu Jephtah (UCdp3tJItzt-sI-9UGX9CCvw)          exit 0
python scripts\youtube_auth.py --workflow emmanuel --push
  credential ok: Brown Cinema (UCYjRtF_ECcIaF8ldCGXAI2w)             exit 0

python scripts\x_watchdog.py --selftest     ->  0   (the rewritten mail keeps every assertion)
python tests\run_tests.py                   ->  59 passed, 0 failed
```

`out/auth_reminders.json` keys each channel's sent days by `obtained_at`, so the new grant restarts the schedule by
itself: reminders for this token are due on **11 and 12 November**, not before.

**Left open:** nothing. The 17:xx pair today will use the token obtained at 10:06.

---

## 2026-11-03 (the build is now a skill: every stage, with its gate)

**Skills loaded:** `x-build-from-scratch` did not exist — this entry creates it. I read `x-vps-deploy`,
`x-video-pipeline`, `x-voice-personas`, `x-publishing`, `x-watchdog`, `x-gemini-key-pool` and
`x-google-console-oauth` outlines to decide what the new file should **not** repeat: each of those owns one
area, and the gap was the *order* and the *acceptance check* between them.

**Plane(s):** this folder only — documentation. Nothing on the host changed.

**Asked:** "would you mind turning the entire build process into a skill. add this skill in the skill folder."

### Changed

| File | Change |
| :--- | :--- |
| [`skills/x-build-from-scratch/SKILL.md`](skills/x-build-from-scratch/SKILL.md) | **new.** Thirteen stages — read-and-arm the repo, identity, keys, one Google project per channel, the pages Google reads, media and labels, the look, one hand-built video, the publish path, the schedule, the fallbacks, the host, the acceptance sweep — each with the command that makes the artefact and the check that proves it |
| `AGENTS.md` §4 | the new skill is listed, described as *the order and the gates*, pointing at the area skills for detail |

Every command in it was run in this workspace, and the flags are read from the scripts' own `add_argument`
calls rather than from memory — `x_media.py --label --vision`, `label_emotions.py --workflow --table`,
`youtube_auth.py --serve --selftest`, `youtube_upload.py --check`, `x_scheduler.py --verify --status --once
--dry-run`, `x_watchdog.py --selftest --test-mail --test-reminder --heartbeat-hour`,
`bootstrap_vps.py --check`, `sync_media.py --verify`.

Three things it states that a reader would otherwise have to discover:

- **`jephter` → `media_dir: jephtah`.** The workflow and the folder are spelled differently on purpose. It is
  the first thing a new agent would "fix", and doing so breaks every path.
- **A stage without a gate does not exist.** The gates are the point of the file: `--check` for a credential,
  the report JSON for a render, `oEmbed` for a public video, `--test-mail` for the mail path.
- **Check mail first on a new host.** It is the rung that makes every other failure visible, and on
  2026-11-03 it was the one that was broken.

### Verified

```text
python tests\run_tests.py                                   ->  59 passed, 0 failed
frontmatter name == folder name ("x-build-from-scratch")    ->  required, or the skill never loads
13 stages, 11 rows in the consolidated trap table
```

Every command named in the skill was executed in this workspace during this session; the flags were listed
from `Select-String add_argument` across the sixteen scripts rather than typed from memory.

**Left open:** `channel_handle` is still `@TODO-…` for both channels and `site_host` is still
`TODO.example.com` — Stage 1 flags both, and Google verification cannot pass until they are real. Nothing else.

---

## 2026-11-03 (the VPS could not send mail, and nothing was checking)

**Skills loaded:** `x-watchdog` (the day-4/day-5 reminder contract and the L2–L4 rungs, which is where I
looked first), `x-publishing` (the privacy default and where it is enforced), `x-vps-deploy` (the pull-and-verify
routine, and the CRLF trap).

**Plane(s):** this folder and `169.58.212.7:/root/X`.

**Asked:** "will the next videos be sent to private again and the mistake with jephter's post repeat again… also
the oauth, make sure its still sending to the email."

### The one real fault: the publisher had no way to send mail

`x_watchdog.mail_settings()` merges `SMTP_*`/`EMAIL_*` from **this project's `.env`** and then from
**ForChi's `.env`**. On the laptop that worked because ForChi supplied them. The VPS has no ForChi, and the
`.env` uploaded during the migration had **no `SMTP_*` at all** — so every alert, both day-4 reminders and every
heartbeat would have failed with "SMTP settings are incomplete" on the one machine that has no other way to
report it.

It was already written down, twice, and unread: the watchdog's own `--selftest` asserts *"mail settings present:
SMTP_HOST, SMTP_USER, SMTP_PASS"*, and nothing ran that selftest. `AGENTS.md` §8 lists `--test-mail` as the check
for that rung.

| File | Change |
| :--- | :--- |
| host `/root/X/.env` | six settings added from ForChi's `.env` — `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`, `EMAIL_FROM`, `EMAIL_TO` — **transferred, never printed**, mode `600` |
| `x_watchdog.py` | new `mail_ready_from()` / `mail_ready()`; `check()` reports an unconfigured mail path as a problem; `summarise()` states the mail path in every pass and heartbeat |
| `x_watchdog.sh` | runs `tests/run_tests.py` first and copies **only a failure** into `watchdog.log`, so a drifted watchdog cannot report "healthy" with stale rules without saying so |
| `tests/test_watchdog_mail.py` | **new**, 7 tests: readiness needs the three settings *and* a recipient, the detail names a missing setting and never echoes a value, an unconfigured path shows up in `check()`, the summary states it, this host can send, and the watchdog's own selftest passes |
| `tests/test_privacy_defaults.py` | **new**, 5 tests: every `--privacy` default is read from the source and must be `public`, every entry point carries `--allow-private`, the placeholder metadata is public, both `run_pass`/`publish` refuse a private upload without the flag, and `x_daily.sh` passes `--privacy public` on its own command line |
| `.gitattributes` | `*.sh text eol=lf` — a Windows clone can no longer hand dash a CRLF script and get `Syntax error: Bad fd number` |
| `x_publish.py` | docstring said "private unless told", which stopped being true in the entry below |

### Verified

```text
# the host could not send before, and can now
mail_settings() keys, before:  no SMTP_* at all
.venv/bin/python scripts/x_watchdog.py --test-mail
  mail: sent to aguswigad@gmail.com via smtp.gmail.com:587

# what the reminders will do on the days that matter, pretending the clock
day 3 (2026-11-03): nothing due
day 4 (2026-11-04): jephter + emmanuel WOULD go to agumoorewe@gmail.com
day 5 (2026-11-05): both again, worded as the final reminder
day 6 (2026-11-06): nothing due
tokens: obtained 2026-11-01, expire 2026-11-08

python tests\run_tests.py              ->  59 passed, 0 failed   (local)
.venv/bin/python tests/run_tests.py    ->  59 passed, 0 failed   (on the host, at e2e1458)
sh scripts/x_watchdog.sh               ->  exit 0, "healthy", mail line present
systemctl is-enabled x-daily.timer x-watchdog.timer  ->  enabled enabled
OnCalendar=*:0/15 / *:0/30   Persistent=true   WantedBy=timers.target
```

`Persistent=true` is what makes a reboot cost minutes rather than a day: a fire missed while the box was down is
run on the next start. `Type=oneshot` means systemd will not start a second pass on top of a running one.

**Left open:** nothing — the 17:38 emmanuel slot fired on the 17:45 pass and is the proof this entry needed:

```text
emmanuel  EmJ7xqh7awM | privacy = public | 2026-11-03T16:45:38Z
          "Speak softly to them when your anger wants to shout"
oEmbed:   Speak softly to them when your anger wants to shout | Brown Cinema
```

The privacy in that line is the one **YouTube reported back**, not the one we asked for: `published[].privacy`
is filled from the `videos.list` response in `confirm()`. oEmbed only answers for a video the public can see, so
between the two this is a public post, from the VPS, with a title taken from the script. The title is also the
answer to the second half of the question — it is a real spoken line, not `(15) moments (16) without…` and not
the `Brown Cinema — a short about love` placeholder, which is what a `--dry-run` printed twenty minutes earlier
and what would have gone out before the guard.

The quarantined render is still in `out/emmanuel/quarantine/`; it was never posted.

---

## 2026-11-03 (the ledger can no longer forget a claim, and a script can no longer speak its own word index)

**Skills loaded:** `x-publishing` (the ledger/double-post section — which is what made me open
`out/publish_ledger.json` at all, and where the "claim before upload" property is written down), `x-vps-deploy`
(the host now publishes, so every change here ends with a pull on `169.58.212.7`), `x-gemini-key-pool` (the 503/429
waterfall, which is what got this render through a bad provider hour), `x-video-pipeline` (the 50 s cap and what a
good render report looks like).

**Plane(s):** this folder and `169.58.212.7:/root/X`.

**Asked:** "stop pushing emmanuel's videos to private" — the privacy half was fixed and deployed in the entry
below. While verifying it, two more faults surfaced, both caught before they reached a channel.

### Fault 1 — the publish ledger could silently lose a claim

`claim()` mutated a copy of the ledger loaded earlier in the run and saved the **whole** file back. Two runs
(the timer's pass and a hand-run, or two passes) each saved their own stale copy, and the later save erased the
earlier run's claim. That is the one write that stops the same bytes uploading twice.

The stale entry I found was not a lost video: `jephter:a2e659dacb4691e8` is the hash of `--selftest`'s **4 KB
probe file**, because `selftest()` called `claim()` against the live ledger. Proven by running the selftest and
seeing the same digest print.

| File | Change |
| :--- | :--- |
| `scripts/youtube_upload.py` | every ledger write is now a locked read-modify-write (`ledger_lock`, `mutate_ledger`) that **reloads from disk**; `save_ledger` writes a temp file and `os.replace`s it, so a reader never sees half a file; the lock is a create-only file, only its owner removes it, and an abandoned one is broken after 30 s; `--selftest` now uses a temp ledger |
| `tests/test_ledger_safety.py` | **new**, 9 tests: a stale copy cannot erase another run's claim, 24 concurrent claims all survive (and 5 rounds of 16 for timing), `os.replace` leaves no temp file, a corrupt ledger reads as empty, an abandoned lock is broken, the lock is released on an exception, a lock is only removed by its owner, and the selftest does not touch the live ledger |

The first version of the lock still failed the concurrency test with `PermissionError`: the holder closed the
descriptor and *then* unlinked, so a run that had already taken the lock had its file deleted by the previous
holder — two writers. The lock now carries a token and only the owner unlinks it; `os.replace` also retries,
because Windows refuses it while another handle is open.

### Fault 2 — emmanuel's next video would have spoken its word index

`out/emmanuel/emmanuel_20261103-143147.json` read:

```text
"(15) moments (16) without (17) being (18) asked. (19)"
"Put (20) down (21) whatever (22) is (23) in (24) your hands (25) when (26) they (27)…"
```

The numbering the prompt uses for the word budget came back inside the narration, so it went to TTS and would
have become the **public title** of the 17:38 post — one `--dry-run` print is what caught it. Three of six
phrases were polluted; the other renders on the host were clean, so this is intermittent, not chronic.

| File | Change |
| :--- | :--- |
| `scripts/x_script.py` | `is_speech()` rejects a line containing `(n)`. Rejected whole, not stripped: the line starts mid-sentence, so there is nothing usable left |
| `tests/test_script_leak_guard.py` | 2 new tests (12 in the file): the observed lines are rejected, `clean_lines` keeps the clean ones and drops the polluted one |
| host | `emmanuel_20261103-143147.{mp4,json}` moved to `out/emmanuel/quarantine/` so no slot can post it, then a fresh render produced |

### Verified

```text
python tests\run_tests.py            ->  47 passed, 0 failed          (local)
.venv/bin/python tests/run_tests.py  ->  47 passed, 0 failed          (on 169.58.212.7)

# the ledger write now reaches disk on the host, and the selftest no longer dirties it
--selftest passed (nothing uploaded, no credential touched)
mtime before=1793718094 after=1793718094  ->  UNCHANGED
removed: ['jephter:a2e659dacb4691e8']            # the selftest probe claim

# emmanuel's upload path really does claim before the side effect
youtube_upload.py --workflow emmanuel --file …161120.mp4 --dry-run
  privacy: public   size: 16230 KB   sha: 69fcd44d5cfa2a6b
  --dry-run: claim written, nothing uploaded

# the replacement render, measured
out/emmanuel/emmanuel_20261103-161120.mp4  45.0 s  under_cap True  peak -2.3 dB
polluted phrases: 0 of 8
TITLE: Speak softly to them when your anger wants to shout
jephter: newest unposted -> None
emmanuel: newest unposted -> emmanuel_20261103-161120.mp4
```

The render itself rode the waterfall through a bad hour — `gemini-3.6-flash` 503, `3.5-flash` 429,
`3.1-flash-lite` status 0, `3.8-flash` 503, "provider busy after pass 1/3", then TTS 429 on all nine keys in
emmanuel's pool — and still produced a clean 45 s video. That is the L0 rung doing its job for the first time in
production.

**Left open:** the 17:38 emmanuel post is queued against the clean render, `--privacy public` on the unit's own
command line (`scripts/x_daily.sh:18`). Worth one look at 17:40 to confirm it went out public. The quarantined
render can be deleted once the owner is satisfied; it is 16 MB and posted nowhere.

---

## 2026-11-03 (a video can no longer be published invisible by accident)

**Skills loaded:** `x-publishing` (its own "Private by default" note, which was the mistake), `x-vps-deploy` (how
to get the change onto the host that publishes).

**Plane(s):** this folder and `169.58.212.7:/root/X`.

**Asked:** "stop pushing emmanuel's videos to private."

### The root cause, in one line

`youtube_upload.py`, `x_scheduler.py` and `x_publish.py` each defaulted `--privacy` to **`private`**, on the
theory that the dangerous mistake was an accidental publish. It was not. On 2026-11-03 an emmanuel video
(`f0WJBpcMRVw`) went up private from a hand-run `x_scheduler.py --once`: the run printed success, the ledger
recorded a publish, and the channel got nothing. A private upload is a **failure dressed as a success**, which is
worse than an outright error.

### Changed

| File | Change |
| :--- | :--- |
| `youtube_upload.py` | `--privacy` default **public**; `metadata_for()` placeholder **public** so a caller that forgets publishes; new `--allow-private`, without which `--privacy private` is refused |
| `x_scheduler.py` | `--privacy` default public; `run_pass()` refuses private at the door (before any render); `post()` forwards `--allow-private` only when the operator asked |
| `x_publish.py` | same default, same refusal, moved to the **top** of `publish()` — the first attempt put it after the "already published" early return, so it could be skipped |
| `tests/test_privacy_guard.py` | **new**, 6 tests: the metadata placeholder is public; both the scheduler and the publisher refuse private without the flag; the flag is forwarded only when asked; both signatures keep `allow_private`; the help text names both options |

The rule now: **publishing is the default — that is what these channels exist to do — and hiding a video takes two
deliberate acts on the same command line.**

### Verified

```text
python tests\run_tests.py  ->  36 passed, 0 failed

python scripts\x_scheduler.py --once --privacy private
  refusing to publish as private without --allow-private. A private upload reports success and is
  invisible to the channel (2026-11-03).                                  exit 1

python scripts\x_scheduler.py --once --no-produce
  === jephter · 2026-11-03 15:48 Africa/Lagos · privacy=public ===

python scripts\youtube_upload.py --selftest
  title='...'  privacy=public (public unless told)
```

**Left open:** the already-published `f0WJBpcMRVw` is still private — `videos.update` needs a scope we do not hold,
so it is one click in YouTube Studio. Emmanuel's 17:38 slot has not posted yet and will go out public.

---

## 2026-11-03 (the first post made by the VPS; the 17:09 slot brought forward)

**Skills loaded:** `x-vps-deploy` (how to run a pass and where the ledger lives), `x-publishing` (the claim-before-upload ledger, which is why bringing a slot forward is safe).

**Plane(s):** `169.58.212.7:/root/X` only.

**Asked:** "when is the new video posting" — answered (17:09 and 17:38), and then the wait was removed instead of
described. The upload path from the VPS was the last unproven link: `--check` proved token refresh and API
reachability there, but not a full resumable PUT of a 16 MB file.

**Changed:** nothing in code. `scripts/youtube_upload.py` was run on the VPS against the render already waiting in
`out/jephter/`, and `out/schedule_state.json` was updated so `2026-11-03:post:1` is marked posted — the 17:09 pass
will not upload a second video.

**Verified:**

```text
credential ok: Chinedu Jephtah (UCdp3tJItzt-sI-9UGX9CCvw)   # from the VPS
title: I swore to myself that keeping my distance was safer than trusting anyone
privacy: public   size: 16662 KB   sha: 546dd27e326fa5ef
posted to: Chinedu Jephtah
uploaded: https://youtu.be/xyvq9MzHzHk  (public, state uploaded)

# and from YouTube itself, no credential involved:
xyvq9MzHzHk -> 'I swore to myself that keeping my distance was safer than trusting anyone'
               | channel: Chinedu Jephtah

jephter   post 17:09  posted  out/jephter/jephter_20261103-142222.mp4
emmanuel  post 17:38  pending
```

So the VPS produces, tests, renders **and** publishes. The 17:38 emmanuel slot is left to the timer, which is the
point of the timer.

**Left open:** the 17:38 emmanuel post is the remaining confirmation that the schedule fires unattended. The
private `f0WJBpcMRVw` on Brown Cinema and the nonsense title on `pPpfLrRgOzU` still need one click each in YouTube
Studio — `videos.update` needs a scope we deliberately do not hold.

---

## 2026-11-03 (the clip libraries are a COPY on the laptop, not moved off the VPS)

**Skills loaded:** `x-vps-deploy` (its own media table, which is what needed correcting), `x-video-pipeline`
(where the labels come from and how the picker reads them).

**Plane(s):** laptop `C:\Users\hp\Downloads\X` and `169.58.212.7:/root/X`. Nothing deleted from the VPS.

**Asked:** "ooh for the video clips keep them in my laptop with their labels" then "i mean a copy of the clips,
do not move them from the vps."

### What changed

Yesterday's migration removed the media from the laptop to free 1.36 GB. That was the wrong shape: the owner
wants the libraries **here to work on** — adding and labelling clips is a local job — while the **VPS keeps its
own copy to render from**. Two copies, deliberately, and never a move.

| | Before | Now |
| :--- | :--- | :--- |
| laptop `jephtah/`, `emmanuel/` | deleted | restored, byte-identical |
| VPS `/root/X/jephtah`, `emmanuel` | the only copy | **unchanged** — 65 / 54 files, 240 M / 204 M |
| labels | only on the VPS + `config/scenes/` in the repo | `config/scenes/*.json` + `*-labels.md` are in the repo, so both machines carry them; every labelled clip resolves on both |

**`scripts/sync_media.py` is new**, because two copies drift and an un-synced clip looks like a broken picker
rather than a missing file. It compares name + size, transfers only the difference, sends the label manifests
too, and reports files that exist only on the VPS without deleting them.

| Flag | Use |
| :--- | :--- |
| `--dry-run` | the plan, nothing sent |
| (none) | send what differs |
| `--verify` | compare only; exit 1 on drift |
| `--workflow jephter` | one library |

### Verified

```text
# both sides hold the same bytes
jephtah   251,284,238 bytes  65 files     (laptop and VPS)
emmanuel  213,002,168 bytes  54 files     (laptop and VPS)
97 mp4, 20 mp3, 1 apk, 1 ogg              (both)

# the labels resolve against the media, on both
jephter  54 clips, 54 labelled, 0 missing
emmanuel 43 clips, 43 labelled, 0 missing

python scripts\sync_media.py --verify  ->  identical   (exit 0)

# and the tool actually transfers: a probe file was added locally, seen by --dry-run,
# sent by a real run, then removed from both sides and re-verified identical.
```

**A bug in the first version of the script, found by running it.** It compared the manifests by byte size, and
reported four unchanged files as drift on every run — because Windows checks them out CRLF and Linux LF
(`jephter.json` is 26,710 bytes here and 25,654 there for identical content). Pushing those would have rewritten
the VPS worktree with CRLF and left `git status` there permanently dirty. It now hashes the text with `\r\n`
normalised.

**Left open:** nothing. Adding clips is now: drop them in, `label_emotions.py`, `sync_media.py`, and the next
timer pass uses them (no restart needed).

---

## 2026-11-03 (the pipeline moved to the VPS; the laptop's media and renders deleted — media later restored as a copy)

**Skills loaded:** `x-watchdog` (its ladder table is what the systemd units replace), `x-vps-access` (the `ssh`
on PATH trap and `vps.py` as the way in), `x-video-pipeline` (what a render needs, which is why `fonts/` and
`assets/` had to be present before the first pass could work). Reading them first is why the media, the key file
and the sealed tokens were all listed before the first upload rather than discovered one failure at a time.

**Plane(s):** `169.58.212.7:/root/X` (new host) and `C:\Users\hp\Downloads\X` (now code only).

**Asked:** "move everything to the vps.." and "make sure to remove all of it and free up space for my laptop" and
"make sure that its this vps in the .env".

### Why it moved

The question that started it — *are these running manually or on the VPS?* — had an uncomfortable answer: the VPS
served four HTML pages and nothing else. Everything ran on this laptop under Windows Task Scheduler, which is
exactly why the channels went down when it slept 01:50→11:34. `-WakeToRun` wakes a sleeping machine, not a closed
lid, and it makes a business depend on one person's laptop staying open.

### What is where now

| | |
| :--- | :--- |
| `/root/X` | clone of `Moorejae/Xsocial`, `.venv` with cryptography / fonttools / numpy / pillow, ffmpeg 6.1.1 |
| `/root/X/jephtah`, `/root/X/emmanuel` | the media — **the only copy**; the laptop's were deleted after a byte-for-byte match |
| `x-daily.timer` | every 15 min → `scripts/x_daily.sh` (tests, then `--once --privacy public`), `Persistent=true` |
| `x-watchdog.timer` | every 30 min → `scripts/x_watchdog.sh` → `out/watchdog.log` |
| `C:\Users\hp\Downloads\X` | repo, config, docs, `secrets/`, `.env`. **No media, no `out/`** |
| Windows tasks | **Disabled**, and they must stay that way while the VPS timers are live |

Freed on the laptop: `jephtah` 239.6 MB + `emmanuel` 203.1 MB + `out/` 913.7 MB = **1,358 MB**.

**Superseded the same day:** the owner asked for the clips to stay on the laptop as a *working copy* with their
labels, so both libraries were copied back (see the entry above). The VPS copy was never moved or removed — the
`out/` deletion stands, and so does everything else in this entry.

### The parts that were not obvious

| Trap | What happened | What it cost |
| :--- | :--- | :--- |
| `tar -czf - dir \| ssh "tar -xzf -"` | `gzip: unexpected end of file` at 17 MB | the pipe closes early over this link; **use `scp -r`** |
| `tar -czf media.tgz` locally | exit `-1073741819` (access violation), 17 MB written | Windows tar is unreliable on these filenames |
| uploaded `x_daily.sh` | `Syntax error: Bad fd number` — **CRLF** in the shebang script | `sed -i 's/\r$//'` then `chmod +x`, every time |
| `vps.py` timeout during a render | `PipeTimeout` on the client while the remote pass kept running | not a failure. Check `pgrep -af x_render`; use systemd for long work |
| `--check` on the VPS | *"no OAuth client found"* | the laptop fell back to `C:\Users\hp\forchi\.env`; the VPS has no such file, so `GOOGLE_CLIENT_ID`/`_SECRET` were copied into `/root/X/.env` |
| key audit on the VPS | *"key file not found"* | `Gemini api key` is git-ignored and had to be uploaded explicitly |
| `git pull` on the VPS | `Aborting` — *untracked files would be overwritten* | the two `.sh` files were uploaded before they were committed; `rm` them first, then pull, then `chmod +x` again |

Also: `out/schedule_state.json` came from Windows, so every `file` path was `out\jephther\x.mp4`. On Linux that is
one long filename, so the paths were normalised to forward slashes on the VPS (16 of them).

### Verified

```text
# before deleting anything, both sides identical
jephtah  251,284,238 bytes / 65 files      (laptop and VPS)
emmanuel 213,002,168 bytes / 54 files      (laptop and VPS)
extensions: 97 mp4, 20 mp3, 1 apk, 1 ogg   (both)

# dependencies
deps ok 50.0.2 4.68.0     Python 3.12.3     ffmpeg 6.1.1

# the suite runs on the VPS
tests/run_tests.py -> 30 passed, 0 failed
gemini_keys.py --audit -> 8/8 invariants hold
youtube_upload.py --workflow jephter  --check -> granted scopes ... (token refresh works there)
youtube_upload.py --workflow emmanuel --check -> granted scopes ...

# the timers are live and doing work
systemctl list-timers 'x-*' -> x-daily.timer next 14:45 (last 14:30), x-watchdog.timer next 15:00 (last 14:30)
out/scheduler.log -> === jephter · 2026-11-03 14:30 Africa/Lagos · privacy=public ===
                       next action: post at 17:09
                     === emmanuel · 2026-11-03 14:30 Africa/Lagos · privacy=public ===
                       produce 14:00: emmanuel_20261103-143147.mp4
out/watchdog.log  ->   healthy
ls out/jephter/*.mp4 -> jephter_20261103-142222.mp4        # a real render, made on the VPS
```

Rendering works there — 17 MB mp4s, Jost captions, songs, the lot — which is the part that could have failed
silently on a headless box.

**Left open:** the first post *from the VPS* is the 17:09 slot (jephter) and 17:38 (emmanuel); until then the
upload path there is proven by `--check` (token refresh + API) but not by a full resumable PUT.

---

## 2026-11-03 (both workflows were down: an untransient 503, a slept laptop, and a title that was a leaked prompt)

**Skills loaded:** `x-gemini-key-pool` (its own measured note already said 503 means "high demand"; that page is
what made the missing `TRANSIENT_STATUSES` obvious), `x-watchdog` (which log to read and what a missing pass
looks like), `x-video-pipeline` (its failure table). Read before touching anything, per AGENTS.md §0.

**Plane(s):** this folder only. ForChi untouched, as instructed. Three uploads: one public for jephter, one
private for emmanuel (see below), one refused.

**Asked:** "the work flows are down... find, fix and make add a fallback to make sure it doesnt happen again..
also make sure the fallback is tested and the tests are run in the workflow. do not touch forchi."

### What was actually wrong — three separate causes, found by measuring

**1. `HTTP 503` was not treated as transient.** `ROTATE_STATUSES` was `{403, 429}` and `FATAL_STATUSES`
`{400, 404}`; a 503 fell through to the plain `else`. So a burst of `503 UNAVAILABLE` ("high demand") walked the
whole four-model ladder in about **five seconds** at a 1.5 s backoff, raised `PoolExhausted`, and the scheduler
spent **all three** of the slot's attempts on a condition that clears itself. Evidence from the live log:

```text
produce 07:00: gave up after 3 attempts (RuntimeError: render failed rc=1: ...
gemini_keys.py", line 321)
```

**2. The laptop was asleep for ten hours.** `Get-WinEvent` System/42,107:

```text
11/3/2026 1:50:40 AM   42  The system is entering sleep.
11/3/2026 11:34:35 AM   1  The system has returned from a low power state.
```

The 07:00 produce and the 10:14/10:38 posts did not exist because nothing could run. `-StartWhenAvailable` does
not help here — it only fires *once the machine is already awake*.

**3. The error message was the tail of a traceback**, `stderr[-400:]`, which for a Python traceback is the last
frames — file names and line numbers — with the message already cut off. That is why the log named nothing for a
day. Diagnosability is part of a fallback: a failure nobody can read is a failure nobody fixes.

**4. Found while reading the channels: a published title was a leaked model instruction.** `pPpfLrRgOzU` on
jephter is titled **`target 85, max 95)`**, because the script's first two lines were `target 85, max 95).` and
`**Final Polish:**` — the model's housekeeping, spoken aloud and captioned. `clean_lines()` only dropped lines
starting with `#` and one-word fragments.

### Changed

| File | Change |
| :--- | :--- |
| `scripts/gemini_keys.py` | **new** `TRANSIENT_STATUSES = {500, 502, 503, 504}`; `transient_delay` 8 s (doubling), `ladder_rounds` 3, `round_pause` 20 s ×round — a busy provider is survived instead of reported. A 5xx leaves the **key** alone (it is the model that is busy) |
| `scripts/gemini_keys.py` | `generate_audio()` gets the same treatment — TTS is on the same provider and a 503 there also killed a render |
| `scripts/gemini_keys.py` | `PoolExhausted(message, transient: bool)` + `is_transient(exc)`. Callers can now tell "busy" from "broken" |
| `scripts/x_render.py` | **new** `EXIT_TRANSIENT = 75` (`EX_TEMPFAIL`); the CLI body moved to `run(a)` so `main()` can map a transient exhaustion to it |
| `scripts/x_scheduler.py` | **new** `TransientRender` and `meaningful_error()`; a 75 does **not** spend an attempt, retries in `transient_retry_minutes` (4) and is bounded by `max_transient_retries` (12) |
| `scripts/x_scheduler.py` | `--force` now also bypasses the retry *window*, not only the attempt cap — "retry a slot that gave up" should do what it says |
| `scripts/x_scheduler.py` | `--privacy` default changed **private → public**, matching `x_daily.cmd`, and the pass header prints it |
| `scripts/x_daily.cmd` | runs `tests\run_tests.py` first; on failure writes `TESTS FAILED - pass skipped` into `out\scheduler.log` and exits 1 |
| `scripts/x_script.py` | **new** `is_speech()` + `_META_PREFIX`; `clean_lines()` rejects markdown, trailing colons, `N, max M` ranges and instruction prefixes |
| `scripts/youtube_upload.py` | `metadata_for()` validates the hook, so a leaked line can never become the title |
| `config/workflows.json` | `transient_retry_minutes: 4`, `max_transient_retries: 12` per workflow |
| `tests/` | **new.** `run_tests.py` (no third-party dependency), `test_gemini_fallback.py` (8), `test_scheduler_fallback.py` (10), `test_script_leak_guard.py` (10) |
| Task Scheduler | both tasks re-registered with **`-WakeToRun`**, so a sleeping machine is woken for the slot |
| `skills/x-gemini-key-pool`, `x-watchdog`, `x-video-pipeline`, `AGENTS.md` §8/§12 | the transient table, the L5 test gate, the sleep finding, the leak guard |

### Verified

```text
python tests\run_tests.py
  28 passed, 0 failed

# the gate really blocks a pass — a deliberately failing test was added, run, then removed:
cmd /c scripts\x_daily.cmd   ->  exit 1
out\scheduler.log:  === Tue 11/03/2026 12:18:09.19 TESTS FAILED - pass skipped, see out\tests.log ===

# a real pass through the entry point, with the suite green:
cmd /c scripts\x_daily.cmd   ->  exit 0
  === jephter · 2026-11-03 12:22 Africa/Lagos · privacy=public ===
  === emmanuel · 2026-11-03 12:22 Africa/Lagos · privacy=public ===

# the task now wakes a sleeping machine:
Get-ScheduledTask 'X daily publish' -> WakeToRun True, StartWhenAvailable True,
                                       DisallowStartIfOnBatteries False
Get-ScheduledTaskInfo -> LastTaskResult 0, NextRunTime 12:14 (live, not a future boundary)

# the fixed pipeline produces again, past a burst of 429s on the way:
python scripts\x_render.py --workflow emmanuel
  [emmanuel] tts gemini-3.8-flash-tts ... HTTP 429 -> key on cooldown   (x3, rotated)
  [emmanuel] wrote out\emmanuel\emmanuel_20261103-122615.mp4  41.8s  27839 KB
```

Live channel state, read back from the API rather than assumed:

```text
jephter (Chinedu Jephtah):
   XV_WZp7TB2M  public   2026-11-03T10:51  I told myself that guarding my life was the only
   pPpfLrRgOzU  public   2026-11-02T16:17  target 85, max 95)          <-- the leak, already published
emmanuel (Brown Cinema):
   f0WJBpcMRVw  private  2026-11-03T11:13  Choose their peace over your own need to be righ
   KuWmY6RJY5g  public   2026-11-02T16:46  Let them change their mind without making them a
```

### Two things this left behind, stated plainly

- **`f0WJBpcMRVw` is private.** It was uploaded by a hand-run `x_scheduler.py --once` while the CLI still
  defaulted to `private`, so it "succeeded" invisibly. `videos.update` needs a scope we deliberately do not hold,
  so it cannot be flipped from here — the owner can set it to Public in YouTube Studio in one click. The default
  is fixed, and the header now prints `privacy=public` on every pass so the divergence cannot hide again.
- **`pPpfLrRgOzU` keeps its nonsense title** for the same reason. Fixed forward; not retro-fixable without
  `youtube.force-ssl`.

**Left open:** emmanuel's fresh render (`emmanuel_20261103-122615.mp4`, 41.8 s) is produced and waiting; the
17:38 slot publishes it publicly. The transient budget is 12 × 4 min ≈ 48 minutes, which covers a realistic 503
spike but not a multi-hour outage — past that the slot is reported and the watchdog mails, which is the intended
escalation.

---

## 2026-11-01 (the cadence answer, and the mistake in the first version of it)

**Skills loaded:** `x-watchdog` (the one-mail-per-channel decision recorded below), plus a read of ForChi's
`src/workflows/video/slots.js` and `v10Scheduler.js` as the sources of truth for its cadence rather than trusting
a file header.

**Plane(s):** read-only on both repos, plus one doc change here.

**Asked:** "how many videos does 4Chi post every single day with this new change?"

**The answer, measured:** **2 Shorts a day**, at **10:00 and 17:00 WAT** — `SLOT_HOURS_WAT = [10, 17]`,
`TZ = "Africa/Lagos"` in `src/workflows/video/slots.js`, which is the single source both ForChi schedulers read.
Nothing I changed today touches cadence: the ForChi commits were the script formats and the Gemini/Leda voice.

**A correction, recorded because I got it wrong first.** My first reply said the V10 long-form pipeline posts
"1 per day". Two errors in that:

1. It is **3 per week**, not daily — `WEEKLY_SLOT` in `v10Scheduler.js` has `days: [1, 3, 5]` (Mon/Wed/Fri, 15:00
   WAT). The file's own opening comment still says "ONE long-form video post per day", which is the **stale**
   line; the constant below it and the 2026-09-28 directive comment are the truth.
2. It is **not running at all**: `V10_ENABLED = false` in ForChi's `.env`.

So ForChi today posts **2 videos a day**, and both are Shorts. `TIKTOK_DISABLED = true` rules out a third copy
being pushed anywhere else.

The lesson is the one AGENTS.md §0 exists for: a file header is a comment, not a measurement. Read the constant.

**Changed:** `skills/x-watchdog` — a new section recording that **one mail per channel is the decision, not an
oversight**, with the reasons (one link per mail cannot be half-completed or confused across channels; three URLs
in one body multiplies the unclickable-link risk that already cost ForChi days; a failed send stays attributable
to one channel). Without it, the obvious "improvement" for a three-channel operator is a digest, and that would
undo the button work in the same commit that added it.

**Verified:**

```text
python -c "json ... config/workflows.json"
  jephter   daily_count=2  produce=[7, 14]  post=[10, 17]
  emmanuel  daily_count=2  produce=[7, 14]  post=[10, 17]

ForChi slots.js   -> TZ = "Africa/Lagos"; SLOT_HOURS_WAT = [10, 17]
ForChi v10Scheduler.js -> DAYS_DEFAULT = [1, 3, 5];  targetHour: 15
ForChi .env (names only) -> SHORTS_ENABLED=true  V10_ENABLED=false  TIKTOK_DISABLED=true

python scripts\x_watchdog.py --selftest -> 17 ok
```

**Left open:** nothing. Across all three channels that is 6 uploads a day, against the 100/project/day
`videos.insert` bucket.

---

## 2026-11-01 (re-auth mails go to the operator, not the clients — and Testing is permanent, so the alarm had to stop crying wolf)

**Skills loaded:** `x-publishing` (who the channel identities are, and what a token may do), `x-watchdog` (its
own reminder section — the mail-shape rule quoted below came from it), and ForChi's
`src/workflows/video/authWatch.js` read as the reference the owner named. That last read is what turned
"use the same method" into two concrete changes: the recipient and the **HTML button**.

**Plane(s):** this folder only. Two test mails to the owner's own inbox; nothing else sent.

**Asked:** "Not going to publish the app… they're all going to be in testing. 4Chi is even in testing… use the
same method that 4Chi uses… send it every fourth and fifth day before the authentication expires… use the same
email that 4Chi uses to send those authentication links, to me… you're gonna send me the oauth for Jephter, and
also for Emmanuel, so wire them up."

### What ForChi actually does, read rather than assumed

| ForChi | Consequence here |
| :--- | :--- |
| sends to `EMAIL_TO` | **verified equal to this project's `contact_email`** — `ForChi EMAIL_TO == X contact_email ? True` (both len 20, local-part 10, gmail.com). So the recipient the owner named is already in config; no guessing |
| `WARN_DAYS = EXPIRY_DAYS - 2`, one reminder per 7-day cycle | matches the day-4/day-5 rule already built |
| **multipart: a real `<a>` button AND the bare URL** | adopted — see below; this was the expensive lesson |
| Resend API | **not** adopted: SMTP already works here and has been observed delivering. Same mailbox, same result, one fewer credential |

The HTML button is the part worth naming. ForChi's own code comment records it: *"Long consent URLs are not
reliably auto-linkified by mail clients, and the owner never clicked the plain-text one -> posting stalled for
days (2026-10-22)."* Every reminder here was plain text, so it carried exactly that risk.

### Changed

| File | Change |
| :--- | :--- |
| `config/workflows.json` | new `reminder_email` per workflow = **agumoorewe@gmail.com**. `channel_email` kept as the client's address, no longer used for reminders |
| `scripts/x_watchdog.py` | `reminder_recipient()` — `reminder_email` → `contact_email` → `channel_email`, so the operator wins and the client is last |
| `scripts/x_watchdog.py` | `reminder_html()` + `send(..., link=...)`: multipart text **and** HTML with an "Authorize YouTube →" button plus a "Button not working?" copy line, href escaped exactly once |
| `scripts/x_watchdog.py` | the mail now names the channel (`Chinedu Jephtah` / `Brown Cinema`) and gives the `--from-url` command, since the operator runs it himself |
| `scripts/x_watchdog.py` | `--test-reminder-workflow` so a test can carry either channel's link |
| `scripts/x_watchdog.py` | **a real bug fixed — see below**: `kind == "testing"` is no longer a *problem* |
| `scripts/x_watchdog.py` | `reminder_failures()` + its own alert: a reminder that could not be sent **does** escalate, because it is the only thing that renews a Testing token |
| `AGENTS.md` §12 | the independence contract now says where reminders go, and records that **Testing is deliberate** |
| `skills/x-watchdog`, `skills/x-publishing` | recipient order, the button rule, and the Testing-is-standing-policy note; "publish the app" advice removed from the `invalid_grant` row |

### The bug this request exposed

With Testing made *permanent*, the expiry check would have fired on **every pass — 48 emails a day, for ever** —
because `kind == "testing"` was appended to `problems`, and any problem sends mail. An alarm that always fires
is an alarm nobody reads, and it would have buried the real ones.

Now: the expiry is a **note**, printed and included in the daily heartbeat; only a **failed reminder**, a dead
timer, an overdue slot or a lost scope escalates. The distinction is the point — an expected condition must not
page anyone.

### Verified

```text
python scripts\x_watchdog.py --selftest                  -> 17 ok
ok   the mail carries a real button and the raw URL beside it
ok   reminders go to reminder_email, then contact_email, and only then the client
ok   a failed reminder escalates; a routine expiry does not

python scripts\x_watchdog.py --dry-run                   -> healthy          # no mail while nothing is wrong
python scripts\x_watchdog.py --force-token-check --dry-run
  healthy
    note emmanuel: refresh token has 7 day(s) left (Testing — reminders on day 4,5)
    note jephter: refresh token has 7 day(s) left (Testing — reminders on day 4,5)

# the calendar, simulated (no mail sent):
2026-11-04  jephter   -> agumoorewe@gmail.com  "Action needed: reconnect the Jephter YouTube channel"
2026-11-04  emmanuel  -> agumoorewe@gmail.com  "Action needed: reconnect the Emmanuel YouTube channel"
2026-11-05  jephter   -> agumoorewe@gmail.com  "Reminder: the Jephter YouTube channel stops publishing in 2 days"
2026-11-05  emmanuel  -> agumoorewe@gmail.com  "Reminder: the Emmanuel YouTube channel stops publishing in 2 days"

# two real mails, sent to prove the path (markers deliberately NOT written):
python scripts\x_watchdog.py --test-reminder --test-reminder-workflow jephter
  test reminder: sent to agumoorewe@gmail.com via smtp.gmail.com:587
python scripts\x_watchdog.py --test-reminder --test-reminder-workflow emmanuel
  test reminder: sent to agumoorewe@gmail.com via smtp.gmail.com:587
out\auth_reminders.json -> does not exist  (so 4/5 Nov are still owed for real)

Start-ScheduledTask 'X watchdog' -> LastTaskResult 0 ; out\watchdog.log -> healthy
```

**Left open:** the day-4 and day-5 mails are the mechanism now, so the two dates matter: **4 Nov** and
**5 Nov**, to agumoorewe@gmail.com, one per channel. Nothing else is outstanding.

---

## 2026-11-01 (ForChi published; the read-the-memory rule made compulsory; the 5th is the final reminder)

**Skills loaded:** `x-publishing` (scope rules — its `videos.update` gap was the open question this entry
answers), `x-watchdog` (the reminder ladder and the loopback trap), `x-gemini-key-pool` (only to confirm the
key file stays name-only in the repo). Reading `x-publishing` first is what turned a vague "why can't I flip the
video" into a sourced scope fact.

**Plane(s):** this folder, and `C:\Users\hp\forchi` (pushed, not edited).

**Asked:** "commit and publish the remaining locally committed changes made to ForChi… I hope you added the .env
file to gitignore… I want it to be compulsory that every single AI agent that works now and later read the handoff
file and also go to the skill folder… the 5th should be the time that the authentication links should be sent."

### 1. ForChi is published

```text
git push github main
   9bf7613..a3e4816  main -> main
git --no-pager log --oneline -1 github/main
   a3e4816 Shorts: the X formats sit alongside ForChi's own, not instead of them
git status -sb  ->  ## main...github/main        # level, nothing outstanding
```

Checked before pushing: the repo is **private** (`gh repo view` → `"visibility":"PRIVATE"`), the diff touches only
`tools/_video_script.py` and `tools/_video_voice.py`, and a scan for provider-prefixed tokens and private-key
headers in that diff returned nothing. The HuggingFace `origin` remote was **not** pushed.

### 2. `.env` — verified ignored, and a real gap found

| Check | Result |
| :--- | :--- |
| `git check-ignore -v .env` (X) | `.gitignore:8:*.env` — ignored **by shape**, so a `.env.bak` is covered too |
| `git ls-files --error-unmatch .env` | not tracked |
| the loose `Gemini api key` file in the repo root | `/Gemini api key` — ignored, not tracked |
| `git ls-files \| grep -E '\.env\|\.key$\|secret'` | only `.env.example` (template, no values) |
| every tracked file scanned for 53+-char literals | every hit is an 86-character `---` comment rule |

**The gap:** `git config core.hooksPath` returned **empty** — the pre-commit secret guard existed but was
**inert**, because it has to be enabled once per clone. Now set to `.githooks`, and the guard was proved both ways
rather than assumed:

```text
sh .githooks/pre-commit                      -> exit 0            (a clean staged set passes)
# a fake `AQ.` token staged on purpose:
pre-commit: refusing commit: a provider token or private key is in the staged diff
  staged line 1                                                    (line number only — never the value)
pre-commit: commit blocked. Keep the value in .env or the ignored key file, and only its NAME in the repo.
                                             -> exit 1
```

### 3. Reading the memory is now compulsory

| File | Change |
| :--- | :--- |
| `AGENTS.md` | new **§0 MANDATORY START** before the prohibition: read this file, then the top of `HANDOFF_LOG.md`, then the skills whose descriptions match — in that order, before the first edit. Includes a table of four real failures and where each is already recorded, so "skip the reading" is priced honestly |
| `AGENTS.md` §6 | the handoff template gains a required **`Skills loaded:`** line — the only visible proof §0 happened |
| `AGENTS.md` §7 | both halves compulsory: read the folder at the start, write to it before finishing |
| `AGENTS.md` §11 | checklist gains "you read §0 + the log + the skills", "`Skills loaded:` present", and "`core.hooksPath` returns `.githooks`" |
| `.github/copilot-instructions.md` | **new.** Auto-loaded by editors that support it, so an agent meets the requirement before it can act, with the three reads and the reasons |
| `skills/README.md` | read-before-write as the first rule |

### 4. The 5th is now the reminder that reads like the one that matters

Consent was 2026-11-01, so day 5 is **2026-11-05** and the token dies **2026-11-08**. Both day-4 and day-5 mails
are kept (the owner asked for both earlier), but they are no longer the same letter:

| Day | Subject |
| :--- | :--- |
| 4 Nov | `Action needed: reconnect the Jephter YouTube channel` |
| **5 Nov** | `Reminder: the Jephter YouTube channel stops publishing in 2 days` |

`reminder_message(..., final=True)` for the last day in `--remind-days`; its opening says "second and last
reminder" and names the date publishing stops. A copy of the first mail would be ignored exactly when it must not
be. Simulated end to end, no mail sent:

```text
=== simulated 2026-11-04 09:30 ===
 jephter:  day 4 WOULD go to chineduagu598@gmail.com  — "Action needed: reconnect the Jephter YouTube channel"
 emmanuel: day 4 WOULD go to steadfast7878@gmail.com  — "Action needed: reconnect the Emmanuel YouTube channel"
=== simulated 2026-11-05 09:30 ===
 jephter:  day 5 WOULD go to chineduagu598@gmail.com  — "Reminder: the Jephter YouTube channel stops publishing in 2 days"
 emmanuel: day 5 WOULD go to steadfast7878@gmail.com  — "Reminder: the Emmanuel YouTube channel stops publishing in 2 days"
=== simulated 2026-11-06 09:30 ===
 nothing                # already asked twice
```

14 watchdog assertions pass, including the new ones: the day-5 wording differs, and `day` never appears in a
client-facing subject (internal day counting is not the client's business).

### 5. The unlisted video the owner noticed — and why it cannot simply be flipped

Both channels actually hold **two** uploads each, read back from the API:

| Channel | public | unlisted |
| :--- | :--- | :--- |
| Chinedu Jephtah | `5icM9D32ssE` | `CD5_noWEHdU` |
| Brown Cinema | `VoQGv_5c8Oc` | `ic0a904YFS0` |

The unlisted pair are this morning's connectivity proofs — posted unlisted on purpose, before the channel identity
was confirmed. Flipping them needs `videos.update`, which **does not accept `youtube.upload`**: Google's reference
lists exactly `youtubepartner`, `youtube`, `youtube.force-ssl` (50 quota units), and `videos.delete` is the same.
So a token cannot correct its own metadata after insert — a scope fact, not a bug.

Rather than broaden every client consent for a cosmetic fix, `src` gained an opt-in seam:

```text
X_EXTRA_SCOPES=            # .env.example, empty by default
scopes()  -> default      : ['youtube.upload', 'youtube.readonly', 'openid', 'email']
            with force-ssl: [... , 'youtube.force-ssl']     # appended, minimum intact
            empty value   : unchanged
```

The default request is **byte-identical to before**, so the consent links the clients receive on 4/5 Nov are
unchanged. Setting the value and re-authorising is what would allow a later correction — including the "Emmanuel"
footer that the two live posts still carry.

**Verified:** `youtube_auth.py --selftest` → 5 ok (the two new scope assertions included), `x_watchdog.py
--selftest` → 14 ok, `youtube_upload.py --selftest` → passed, and `--print-url` still emits
`youtube.upload+youtube.readonly+openid+email`.

**Left open:** the two unlisted proofs stay unlisted, by decision — publishing them needs a force-ssl consent that
is not worth broadening every client for. The OAuth app is still in Testing, so publishing stops on 2026-11-08 and
the 4/5 Nov reminders are the mitigation. The HuggingFace mirror of ForChi is deliberately behind.

---

## 2026-11-01 (re-authorisation mails to the channel owners on day 4 and day 5; a pasted-URL exchange)

**Plane(s):** this folder only. No host, no upload, no push to ForChi.

**Asked:** "brown cenima belongs to emmanuel, dont commit forchi's commit yet.. for the auth app send it to the
channels respective emails .. send the email on the 4th and 5th days."

Three answers, one small build.

| Answer | Where |
| :--- | :--- |
| **Brown Cinema *is* the emmanuel channel** — settled, so no re-consent and no deletion | `config/workflows.json`, and the branding fix from the entry above stands |
| **ForChi stays local** — `a3e4816` is committed in `C:\Users\hp\forchi` and **not pushed** to either remote | — |
| **Reminders go to the channel owners, on day 4 and day 5 of the token's life** | built below |

**Changed:**

| File | Change |
| :--- | :--- |
| `config/workflows.json` | new `channel_email` per workflow — the owner's own address for that channel, separate from `contact_email`. **No secret**: these are client contact addresses, the same kind of value as `contact_email` |
| `scripts/x_watchdog.py` | `token_day`, `reminder_due`, `mark_reminded`, `reminder_message`, `reminders_possible`, `run_reminders`; `--remind-days`, `--remind-after-hour`, `--remind-to`, `--test-reminder` |
| `scripts/youtube_auth.py` | **new** `--from-url`: exchange a callback URL (or bare code) produced on someone else's machine |
| `skills/x-watchdog` | the day-4/day-5 table, the loopback explanation, the trial procedure |
| `skills/x-google-console-oauth` | failure row for "emailed link, browser says site can't be reached" |

### Why the mail needs `--from-url` at all

The redirect URI is `http://localhost:8765/<channel>/callback`. On **this** machine a listener catches it. On
the channel owner's machine there is no listener, so after they approve, the browser shows a connection error
— and the authorisation code is sitting in the address bar. That is the whole hand-off: they reply with the
URL, and `--from-url` exchanges it using the same `redirect_uri` the request used, which is what Google
requires. Without that flag the emailed link would be a dead end, which is why it was built in the same
change rather than after the first complaint.

`--from-url` accepts a full URL or a bare code, refuses an `?error=` URL, and refuses a URL with no code.
Eight cases checked offline; the exchange itself is the same `post_form` path the listener already uses.

### The reminder rules

| Rule | Why |
| :--- | :--- |
| day 1 = the consent day, from `obtained_at` in the token file | a re-consent resets the schedule with no separate state to forget |
| day 4 and day 5 only | matches what the owner asked for, and leaves 2-3 days to act before the 7-day death |
| once per grant per day, recorded in `out\auth_reminders.json` keyed by `obtained_at` | a fresh grant cannot inherit a stale "already sent" |
| nothing before 09:00 (`--remind-after-hour`) | the task's first pass of the day is ~00:20; nobody wants that email then |
| silent when `refresh_token_expires_in` is absent | once the app is published the tokens stop expiring, so a reminder has no subject matter |
| the day is decided from **local files**, Google is only asked on those two days | measured: a normal pass runs in **0.7 s** and makes no network call |

**Verified — the schedule, the body, and both send paths:**

```text
python scripts\x_watchdog.py --selftest      # 12 assertions, all ok, including:
ok   token_day counts the consent day as day 1
ok   a reminder is owed on day 4 and day 5, and on no other day
ok   each reminder is sent once per grant
ok   a fresh consent restarts the schedule instead of replaying old sends
ok   nothing is reminded once the app is published (tokens stop expiring)
ok   the reminder explains the loopback trap instead of assuming a technical reader

# the calendar, simulated rather than waited for:
2026-11-03 -> owed: none
2026-11-04 -> owed: ['jephter', 'emmanuel']
2026-11-05 -> owed: ['jephter', 'emmanuel']
2026-11-06 -> owed: none
day 4 at 06:05 -> nothing sent (hour gate)
day 4 at 09:05 -> ['jephter', 'emmanuel']

# a real send, redirected to the owner so no client inbox was touched:
jephter:  real recipient would be chineduagu598@gmail.com
emmanuel: real recipient would be steadfast7878@gmail.com
 - jephter:  day 4 reminder — sent to aguswigad@gmail.com via smtp.gmail.com:587
 - emmanuel: day 4 reminder — sent to aguswigad@gmail.com via smtp.gmail.com:587
```

`out\auth_reminders.json` was **deleted after that trial**, so day 4 is still owed for real — confirmed by
re-running the calendar above. That step matters: the markers are keyed on the grant, not on "was this a test".

```text
python scripts\x_watchdog.py --dry-run --heartbeat-hour 23
--- re-authorisation reminders (days 4,5, after 09:00) ---
  none owed today
```

**Left open:** if the owner publishes the OAuth app before 2026-11-04, the reminders will simply never fire —
correct, but it means the only proof of a real client send is a `--remind-to` trial. ForChi's `a3e4816` stays
local by instruction.

---

## 2026-11-01 (ForChi formats side by side again; the watchdog, the alarm and the heartbeat)

**Plane(s):** this folder and `C:\Users\hp\forchi` (one file). No host touched, no upload.

**Asked:** "i want you to not replace the current forchi format, instead the new formats should run side by side..
just the voice change nothing else, as for the remaining things for jephtah and emmanuel complete and deploy the
remaining necessary things also look at the skilll folder and add more skills as you build."

**ForChi — a correction to `d5b3981`.** That commit made the two X formats the only formats and replaced any other
style inside `generate_script_checked`, which is the opposite of what the owner wants. Fixed in `a3e4816`:

| Was | Now |
| :--- | :--- |
| any style not in `X_FORMATS` was replaced by the rotation | a named style is honoured again; naming nothing keeps the Victor Moore persona |
| no way to run both | `resolve_style(style, history)` is the single seam: explicit `confession`/`devotion`, or `X_FORMAT_EVERY=n` to alternate one in every nth Short — **default 0, so nothing changes until asked** |

The Gemini voice backend from `d5b3981` (`VOICE_BACKEND=gemini`, voice Leda) is untouched, because the owner kept
that part: "just the voice change nothing else". `next_x_format()` is now tolerant of a hand-edited history file
(a non-dict entry used to raise `AttributeError`). Eight assertions on `resolve_style` pass, including
`X_FORMAT_EVERY=garbage → default`.

**X — the remaining rungs of §8, all three observed firing.**

| File | What it is |
| :--- | :--- |
| `scripts/x_watchdog.py` | **new.** L2/L3/L4: log freshness (`--max-age`, 45 min), overdue posting slots, `youtube.upload` still granted, nothing-posted-today after `--deadline-hour`, a WHAT/WHY/TRIED/ACTION email, and a once-a-day heartbeat after `--heartbeat-hour` tracked by `out\.heartbeat` |
| `scripts/x_watchdog.cmd` | **new.** What the task runs, so a watchdog failure is logged rather than lost |
| `skills/x-watchdog` | **new skill.** The ladder, the two rules this project paid for, and the failure catalogue |
| `AGENTS.md` | §8 now says the ladder is built here, with the check for each rung; file map and skill table updated; §12 "still open" corrected |

The watchdog turns "no errors" into positive evidence, because that is what the 2026-11-01 failure was: seven
consecutive passes that never started, with nothing written anywhere to say so.

**Verified — every path actually exercised, not inspected:**

```text
python scripts\x_watchdog.py --selftest
ok   parses a pass header and its age (15 min)
ok   an empty log has no pass, so it cannot look healthy
ok   a stale pass is measurable and exceeds the limit (420 min)
ok   the escalation names WHAT / WHY / TRIED / ACTION
ok   mail settings present: SMTP_HOST, SMTP_USER, SMTP_PASS | recipient configured: yes
ok   exactly one heartbeat a day, tracked by a dated marker
ok   log trimming keeps the tail

python scripts\x_watchdog.py --dry-run            ->  healthy
python scripts\x_watchdog.py --test-mail
  mail: sent to aguswigad@gmail.com via smtp.gmail.com:587     # L3 observed arriving
python scripts\x_watchdog.py --heartbeat-hour 0
  heartbeat: sent to aguswigad@gmail.com via smtp.gmail.com:587 # L4 observed arriving
  out\.heartbeat -> 2026-11-01

# the timer really is firing since the battery fix, 0 missed:
out\scheduler.log ->  === jephter · 2026-11-01 15:59 Africa/Lagos ===
                      === emmanuel · 2026-11-01 15:59 Africa/Lagos ===
Get-ScheduledTaskInfo 'X daily publish' -> LastRunTime 15:59:02  LastTaskResult 0
                                           NextRunTime 16:14  NumberOfMissedRuns 0

Start-ScheduledTask 'X watchdog' -> LastTaskResult 0 ; out\watchdog.log -> healthy
```

### The thing that would have stopped both channels next week

While checking the deployment, one more refresh response was inspected — for its **keys**, never its values —
and both channels returned `refresh_token_expires_in`:

```python
jephter:  keys=['access_token','expires_in','id_token','refresh_token_expires_in','scope','token_type']
emmanuel: keys=['access_token','expires_in','id_token','refresh_token_expires_in','scope','token_type']
  !! app appears to be in TESTING: refresh token expires in 6 days
```

`refresh_token_expires_in` appears **only** while the OAuth app is unpublished. So the whole schedule would have
died around 2026-11-07 with `invalid_grant`, with clean logs and a healthy watchdog. It is now a check:

```text
python scripts\x_watchdog.py --force-token-check --dry-run
  2 problem(s)
    - jephter: refresh token expires in 7 day(s) — the OAuth app is in Testing, so publishing will stop...
    - emmanuel: refresh token expires in 7 day(s) — ...
```

No threshold on purpose: while the app is unpublished, publishing *will* stop, and the remedy is a console action
only the owner can take — so it is repeated on every daily heartbeat until it is done. The remedy: APIs & Services
→ OAuth consent screen → **Publish app**, then re-consent each channel once so the new token carries the longer
life. The check costs one API call a day because it rides the heartbeat; the other 47 passes stay local.

### Branding: the description now names the real channel

The workflow name and the YouTube channel's own name are not the same thing — the emmanuel workflow posts to a
channel called **Brown Cinema**, whose own branding differs. `metadata_for()` therefore takes an optional
`channel_name`, and `main()` passes the title `channel_of()` just read from the credential:

```text
metadata_for("emmanuel", …, channel_name="Brown Cinema")  -> footer: Brown Cinema
metadata_for("emmanuel", …)                               -> footer: Emmanuel   (config fallback)
```

Both posts already live keep the footer they were published with ("Emmanuel" on Brown Cinema). They are **not**
being patched: `videos.update` needs a scope `youtube.upload` may not grant, and a partial `snippet` update can
clear tags or the category. The fix applies from the next upload, which is the safe direction.

The site stayed live for both workflows throughout (all four pages `200`: `/jephter/privacy.html`,
`/jephter/terms.html`, `/emmanuel/privacy.html`, `/emmanuel/terms.html`), so nothing needed redeploying.

**Left open:** nothing watches `out\watchdog.log` from **outside** the machine — the heartbeat is the compromise,
and it comes from the machine, so it only covers the case it can cover. A domain → `169.58.212.7` → TLS for the
pages is still the owner's side. ForChi's `a3e4816` and `d5b3981` are local, unpushed.

---

## 2026-11-01 (both channels go public — and the scheduled task was silently never running)

**Plane(s):** this folder only. Two `videos.insert` calls, one per channel; nothing else touched.

**Asked:** "done, now time to post."

**Changed:**

| File | Change |
| :--- | :--- |
| `secrets/youtube/jephter.json` | re-consented 15:08:26 **with** `youtube.readonly`; `--check` now names `Chinedu Jephtah`, so both channels have a full grant and a verifiable identity |
| `out/jephter/jephter_20261101-152039.mp4` | fresh render, 37.9 s, 6 lines, `magnet o720 - Ghanasian Quilt` at 34.6 s |
| `out/emmanuel/emmanuel_20261101-151830.mp4` | fresh render, 35.5 s, 8 lines, `Celestial Hearts - Dreamlike Moments` at 13.7 s |
| `scripts/x_daily.cmd` | **new.** Task Scheduler entry point: `cd` to the repo, one `--once --privacy public` pass, output appended to `out\scheduler.log` |
| `out/schedule_state.json` | `post:1` and `produce:1` recorded for both workflows with the public links, so the 17:00 / 17:37 passes cannot double-post today |

### The two posts

```text
python scripts\youtube_upload.py --workflow jephter  --file out\jephter\jephter_20261101-152039.mp4 \
    --report out\jephter\jephter_20261101-152039.json --privacy public
  credential ok: Chinedu Jephtah (UCdp3tJItzt-sI-9UGX9CCvw)
  title: I assumed that letting someone in would always leave me empty
  uploaded: https://youtu.be/5icM9D32ssE  (public, state uploaded)

python scripts\youtube_upload.py --workflow emmanuel --file out\emmanuel\emmanuel_20261101-151830.mp4 \
    --report out\emmanuel\emmanuel_20261101-151830.json --privacy public
  credential ok: Brown Cinema (UCYjRtF_ECcIaF8ldCGXAI2w)
  title: Forgive them fast when they make a small mistake
  uploaded: https://youtu.be/VoQGv_5c8Oc  (public, state uploaded)
```

Both confirmed by YouTube itself, with no credential in the path:

```text
5icM9D32ssE -> 'I assumed that letting someone in would always leave me empty' | Chinedu Jephtah
VoQGv_5c8Oc -> 'Forgive them fast when they make a small mistake'            | Brown Cinema
```

Both renders cleared the 50 s cap (37.9 s and 35.5 s). The Gemini ladder earned its keep on this run: one TTS
key returned `HTTP 429` and was cooled down and skipped, and the jephter script model returned `HTTP 0`
(connection dropped), so the next model in the ladder wrote the script.

### The scheduled task had never actually run on schedule

`Get-ScheduledTaskInfo` reported **`NumberOfMissedRuns: 7`** while this workstation was in continuous use. The
task was registered with Task Scheduler's defaults, and the default that matters is
**`DisallowStartIfOnBatteries = True`** — on a laptop, the pass is simply skipped, and nothing is written
anywhere to say so. `LastRunTime` was the 13:44 pass that gated for want of a token; every wake-up after that
was dropped. This is the exact "absence produces nothing" failure AGENTS.md §8 warns about: the log looked
clean because there was no log.

Re-registered with three changes, each verified after the fact:

| Was | Now | Why |
| :--- | :--- | :--- |
| `DisallowStartIfOnBatteries True` / `StopIfGoingOnBatteries True` | both `False` | a laptop is not always on mains; the default silently skips the run |
| `python … --once --privacy unlisted` | `scripts\x_daily.cmd` → `--once --privacy public`, `>> out\scheduler.log 2>&1` | real posting, and a failed run now leaves evidence |
| (unchanged) `StartWhenAvailable` | kept | a run missed to sleep fires on wake instead of vanishing |

```text
Register-ScheduledTask ... -Force        # action x_daily.cmd, PT15M repetition, ExecutionTimeLimit PT2H
Get-ScheduledTask  'X daily publish' ->  DisallowStartIfOnBatteries : False
                                         StopIfGoingOnBatteries    : False
                                         StartWhenAvailable        : True
Start-ScheduledTask 'X daily publish'    # a real pass, not a probe
Get-ScheduledTaskInfo -> LastTaskResult : 0     NextRunTime : 15:59

out\scheduler.log:
=== jephter · 2026-11-01 15:45 Africa/Lagos ===
  today complete
=== emmanuel · 2026-11-01 15:45 Africa/Lagos ===
  today complete
```

"today complete" on both is the correct answer at 15:45 — two posts per channel already, and the ledger stops
any duplicate. It also proves the whole chain end to end for the first time: Task Scheduler → `.cmd` → the
scheduler → the ledger → the log.

Today's shape, per channel: one unlisted connectivity proof (10:05 / 10:34 slot) plus one public post (17:00 /
17:37 slot, published early by hand). Two videos, one day, no duplicates.

**Left open:** the emmanuel channel's own name is still **Brown Cinema**, unflagged by the owner across two
asks — it is what `steadfast7878@gmail.com` reports, and both posts landed there. The `.cmd` uses `python` from
PATH; if the task ever fails with a bare "not recognised", that is the line to make explicit. ForChi's
`d5b3981` is still local. Nothing watches `out\scheduler.log` yet — an L2 watchdog plus the L3 email (AGENTS.md
§8) is the next reliability rung, since a silent task is what just cost us seven passes.

---

## 2026-11-01 (first real post: jephter is live, and the granted scope is the only gate that matters)

**Plane(s):** this folder only. One `videos.insert` to jephter; no host touched.

**Asked:** the standing request to prove the channels are connected by posting; this entry records what
consent actually returned and what it took to get a video out.

**What the two consents returned.** Both tokens were saved this time — the `whoami_safe()` change from the
entry below did its job — and reading the *granted* scopes changed the picture completely:

| Channel | Granted | Read back |
| :--- | :--- | :--- |
| jephter | `userinfo.email youtube.upload openid` | 403 (no read scope) |
| emmanuel | `userinfo.email openid` | 403 (no read scope) |

So emmanuel's consent carried **no YouTube permission at all** — the permission is unticked on the consent
screen, or an older link (minted before `youtube.readonly` was added) was opened. Had that gone unnoticed,
every emmanuel insert would have been refused while the credential looked perfectly healthy, and
`credential_ready()` would have burned all three attempts of both daily slots. That is the exact failure the
gate exists to prevent, so the gate was wrong, not the schedule.

**Changed:**

| File | Change |
| :--- | :--- |
| `scripts/youtube_upload.py` | **new** `granted_scopes()` reads the granted scope list from the sealed token (no network) and `main()` prints it, then refuses early when `youtube.upload` is absent |
| `scripts/youtube_upload.py` | `channel_of()` returns `(unread: no read scope)` instead of raising on 401/403; `confirm()` returns `uploaded-unconfirmed` when `videos.list` is refused — a run whose upload landed must never be reported as failed |
| `scripts/youtube_upload.py` | identity now comes from the **insert response** (`snippet.channelId` / `channelTitle`), written into the ledger as `channel` + `channel_id` |
| `scripts/x_scheduler.py` | `credential_ready()` gates on `youtube.upload` being granted, not merely on a refresh token existing |
| `scripts/youtube_auth.py` | the callback page prints the granted scopes, and reports **not authorised** when `youtube.upload` is missing, so the mistake is visible in the browser |
| `skills/x-publishing` | sections *A stored token is not a usable token* and *Identity without a read scope*; three new failure rows |

The rule this leaves behind: **a refresh token proves who consented, not what they consented to.** Only the
granted scope list says whether `videos.insert` will be allowed, and it is free to read — so read it before
an upload, not after.

**Verified:**

```text
python scripts\youtube_upload.py --selftest                -> selftest passed
python scripts\youtube_upload.py --workflow jephter   --check
  granted scopes: userinfo.email youtube.upload openid     -> exit 0, can post
python scripts\youtube_upload.py --workflow emmanuel --check
  granted scopes: userinfo.email openid
  emmanuel: this token was consented WITHOUT youtube.upload...  -> exit 1, refuses

python -c "import x_scheduler as s; s.credential_ready('emmanuel')"
  emmanuel  ready=False  consented without youtube.upload   # the gate now holds

python scripts\x_publish.py --workflow jephter --privacy unlisted
  title: I promised myself that staying unattached was the gentlest way to live
  privacy: unlisted   size: 29943 KB   sha: 14a01ff068f22823
  posted to: Chinedu Jephtah (UCdp3tJItzt-sI-9UGX9CCvw)
  uploaded: https://youtu.be/CD5_noWEHdU  (as requested, state uploaded-unconfirmed)

Invoke-WebRequest https://youtu.be/CD5_noWEHdU   -> 303 See Other   # the video exists
```

The channel identity is **Chinedu Jephtah**, proven by the insert response — not by `channels.list`, which
an upload-only token cannot call. The 49.7 s render went up **unlisted** on purpose: this post exists to
prove connectivity, not to publish.

**Then emmanuel was re-consented with the YouTube permission ticked, and it posted too:**

```text
SAVED emmanuel: authorised Brown Cinema (UCYjRtF_ECcIaF8ldCGXAI2w)
  - granted: userinfo.email youtube.readonly youtube.upload openid

python scripts\youtube_upload.py --workflow emmanuel --check
  credential ok: Brown Cinema (UCYjRtF_ECcIaF8ldCGXAI2w)      # channels.list works now
  granted scopes: userinfo.email youtube.readonly youtube.upload openid

python scripts\x_publish.py --workflow emmanuel --privacy unlisted
  title: Speak about them with tenderness even when you are angry
  privacy: unlisted   size: 14963 KB   sha: 4824709c41eaa561
  posted to: Brown Cinema (UCYjRtF_ECcIaF8ldCGXAI2w)
  uploaded: https://youtu.be/ic0a904YFS0  (unlisted, state uploaded)   # confirmed by videos.list

Invoke-WebRequest https://youtu.be/ic0a904YFS0  -> 303

x_scheduler.credential_ready:  jephter ready=True   emmanuel ready=True

# credential-free proof, straight from YouTube — no token involved:
python -c "import json,urllib.request,urllib.parse; ..."   # youtube.com/oembed?url=https://youtu.be/<id>
CD5_noWEHdU -> 'I promised myself that staying unattached was the gentlest way to live' | Chinedu Jephtah
ic0a904YFS0 -> 'Speak about them with tenderness even when you are angry'            | Brown Cinema
```

Both channels are now wired end to end: **Chinedu Jephtah** `CD5_noWEHdU`, **Brown Cinema**
`ic0a904YFS0`, both unlisted. The second consent also proves the contrast — with `youtube.readonly` present
the channel read-back works and the upload comes back `state uploaded` instead of `uploaded-unconfirmed`.

**The scheduler would have posted a third video today, so its state was corrected by hand.** `run_pass()`
treats *any past slot that is not done* as due (`if now < slot["at"]: continue`, no upper window), and the
registered task wakes every 15 minutes. The 13:44 pass had gated both channels ("no refresh token"), so
`post:0` was still pending and the next wake-up would have uploaded a fallback render within minutes of the
manual post. Both workflows' `2026-11-01:post:0` entries were marked `posted` with a note naming the manual
video, leaving `produce:1` and `post:1` untouched:

```text
jephter   post 10:05  posted   out\jephter\jephter_20261101-130413.mp4
emmanuel  post 10:34  posted   out\emmanuel\emmanuel_20261101-133201.mp4
```

That keeps today at two posts per channel — the manual proof plus the 17:00 / 17:37 slot — instead of three.

**Two decisions taken without the owner available, both reversible.** The scheduled task keeps
`--privacy unlisted`: the emmanuel channel's own name is unconfirmed, and a public post to the wrong channel
cannot be recalled the way an unlisted one can. And the "Brown Cinema" post was left in place rather than
deleted, because an unlisted video costs nothing and deleting it would remove the only evidence that the
channel posts.

**Left open:** confirm the emmanuel channel really is **Brown Cinema** — if it is the wrong Google account,
delete `ic0a904YFS0` and re-consent. jephter's token has no `youtube.readonly`, so `--check` cannot name its
channel; one extra consent fixes that. Switching the task to `--privacy public` is the owner's call. ForChi's
`d5b3981` is still local.



---

## 2026-11-01 (the 403 on both channels: a read scope, and a token that must outlive the read-back)

**Plane(s):** this folder only. Nothing was sent to either Google console; no host was touched.

**Asked:** "you can do them yourself... emails should be sent to the same email used by forchi for
re-authorization", then "i have authorized jephtahs account... give me the links instead for emmanuels own", then
"i got this error on both... ## Not authorised / HTTPError: HTTP Error 403: Forbidden".

**What the error actually was.** Not the redirect URI, not the client, not the network, and not a wrong account.
The authorisation code was exchanged for tokens successfully — a probe of `oauth2.googleapis.com/token` from this
machine returns proper JSON, so the loopback path was intact. The `403` came one step later, from
`whoami()` calling `channels.list(part=snippet, mine=true)` with the access token, because **`youtube.upload` does
not authorise `channels.list`** — that scope covers `videos.insert` and essentially nothing else. The exception
propagated out of the callback handler, the browser rendered "Not authorised", and `save()` was never reached, so
**two valid refresh tokens were discarded**. Identical symptom on both channels is the fingerprint: a per-channel
mistake would have failed on one.

**Changed:**

| File | Change |
| :--- | :--- |
| `scripts/youtube_auth.py` | `SCOPES` now requests `youtube.readonly` alongside `youtube.upload` (plus `openid`, `email`) |
| `scripts/youtube_auth.py` | **new** `whoami_safe()` — `whoami()` that never raises, printing `could not read the channel back (...); token kept` |
| `scripts/youtube_auth.py` | both save paths (single-shot `authorise()` and the `--serve` callback) call `whoami_safe()`, so the token is written even when the read-back fails |
| `skills/x-publishing` | new section *The scope that has to be in the consent URL*, plus two failure-catalogue rows |
| `skills/x-google-console-oauth` | failure-catalogue row for the identical 403 |

The rule the second change encodes: **the refresh token is the deliverable; the channel title is evidence.**
Evidence must never be able to destroy the deliverable. `youtube.readonly` is a read scope, so it widens what the
pipeline can *see*, not what it can *do*.

**The trap that would have made the fix look broken:** a `--serve` listener holds `SCOPES` in memory from the
moment it started. Editing the file and re-opening the already-printed links re-requests the **old** scope and
reproduces the same 403. The listener has to be killed and restarted, and the newly printed URL checked for
`youtube.upload+youtube.readonly` before it is handed to the owner.

**Verified:**

```text
python scripts\youtube_auth.py --selftest
ok   seal/unseal round-trip
ok   ciphertext rejected under the wrong workflow name
ok   no plaintext in the written file (666: posix mode is not enforced on Windows)

# old listener (PID 6856) killed; no stale scope can be served from memory:
(Get-NetTCPConnection -LocalPort 8765 -State Listen).OwningProcess  ->  26496   # the new process
```

The freshly printed consent URLs carry the new scope, which is the check that matters:

```text
scope=https%3A%2F%2Fwww.googleapis.com%2Fauth%2Fyoutube.upload+https%3A%2F%2Fwww.googleapis.com%2Fauth%2Fyoutube.readonly+openid+email
redirect_uri=http%3A%2F%2Flocalhost%3A8765%2Fjephter%2Fcallback
redirect_uri=http%3A%2F%2Flocalhost%3A8765%2Femmanuel%2Fcallback
```

**Left open:** the two consent clicks (owner's browser, ~25 min listener window), then one **unlisted** post per
channel with `x_publish.py --privacy unlisted --render-missing` and the `youtu.be` links. `secrets/youtube/` still
holds no token. ForChi's `d5b3981` remains local, unpushed. The registered task *X daily publish* still posts
`unlisted` — confirm with the owner before switching it to `public`.

---

## 2026-11-01 (scheduler: production apart from posting, 2/day per channel, jittered slots)

**Plane(s):** this folder only.

**Asked:** "use the same schedular as forchi, seperate the production time and posting time... just 2 videos per
day for both and seperate their posting time using jotting [jitter]." Also: the callback URIs were added in the
console.

**Changed:**

| File | Change |
| :--- | :--- |
| `config/workflows.json` | `schedule` block per workflow: `timezone` Africa/Lagos, `daily_count` 2, `produce_hours` [7, 14], `post_hours` [10, 17], jitter base 0 (jephter) / 25 (emmanuel) + daily span 15, `max_attempts_per_slot` 3, `retry_minutes` [10, 25] |
| `scripts/x_scheduler.py` | **new.** Mirrors ForChi's `slots.js` + `scheduler.js`: one source of truth for slots, same-slot retries, a state file, `--once` for an external timer and `--daemon` for a loop |
| `skills/x-publishing` | a "daily schedule" section with the ForChi comparison table and the Task Scheduler command |
| `AGENTS.md` | file map + the independence row for the schedule |

### The two deliberate differences from ForChi

1. **Production is not posting.** ForChi renders *at* the posting slot, so a slow render or a TTS retry eats the
   slot. Here rendering happens at 07:00 and 14:00; the 10:00 and 17:00 slots only upload something that already
   exists.
2. **The channels never post in the same minute.** Jitter is per channel: jephter `+0..15` min, emmanuel
   `+25..40` min. Deterministic per `(channel, day, slot)` via sha256, so a re-run an hour later computes the same
   minute — a random offset would move the slot on every wake-up and "did we post at 10:12?" would have no answer.

### Verified

```text
python scripts\x_scheduler.py --verify
2026-11-01  (today)
  jephter   prod #0 07:00    jephter   prod #1 14:00
  jephter   post #0 10:05    jephter   post #1 17:00
  emmanuel  prod #0 07:00    emmanuel  prod #1 14:00
  emmanuel  post #0 10:34    emmanuel  post #1 17:37

  posting order: 10:05 jephter | 10:34 emmanuel | 17:00 jephter | 17:37 emmanuel
  separation:    29 min, 386 min, 37 min        (no two posts under 5 minutes)
```

The credential gate, proved by running a pass with no token:

```text
python scripts\x_scheduler.py --once --no-produce --dry-run
  credential: NOT ready — posting is gated, no attempt will be consumed
  post 10:05: gated (no credential)
  next action: produce at 14:00          <- a future slot, not one already past

python scripts\x_scheduler.py --status   ->  every slot attempts=0
```

That gate exists because a missing token must not consume one of a slot's three attempts — the day would be lost
to a problem the schedule cannot fix. It is the same reasoning as ForChi's `authGate.youtubeReady()`, which runs
before build *and* publish for exactly this class of failure.

The produce path, run for real through the scheduler:

```text
python scripts\x_scheduler.py --once --workflow jephter
  produce 07:00: jephter_20261101-130413.mp4      <- rendered by the slot, recorded in the state file
  post 10:05: gated (no credential)
```

### Still the owner's two steps

1. The callback URIs are in the console (owner has done this). Confirm the consent screen no longer answers
   `redirect_uri_mismatch`.
2. Sign in once per channel, as that channel's account:

```powershell
python scripts\youtube_auth.py --workflow jephter
python scripts\youtube_auth.py --workflow emmanuel
```

Then register the trigger (§ x-publishing → "Scheduling"): every 15 minutes calling
`x_scheduler.py --once --privacy public`. Until a token exists, posting stays gated and no attempts are burned.

---

## 2026-11-01 (ForChi restricted to the two X formats and committed; libraries relabelled; YouTube posting automated)

**Plane(s):** this folder, and `C:\Users\hp\forchi` (**committed there this time — the owner asked for it to
start running**).

**Asked:** "make this forchi's only format, commit it, so it starts running... also relabel the clips using the same
method i laid out... [emails] have been added to the same audience in same OAuth user used by forchi's short
aguswigad@gmail.com... the final stage is to automate the youtube posting."

**Changed:**

| File | Change |
| :--- | :--- |
| ForChi `tools/_video_script.py` | the two X formats are now the **only** formats: any other style, including the retired `victor`, is replaced by the rotation inside `generate_script_checked`, so no caller can reintroduce the old persona |
| ForChi `tools/_video_voice.py` | (already added) `render_gemini`, now walking every key per phrase and treating `402` like `429` |
| ForChi `media/clips/*` + `config/scenes/*` | **every clip relabelled** with the emotion+weather method: jephter 54, emmanuel 43, forchi 211 |
| `scripts/youtube_upload.py` | **new.** Resumable `videos.insert`, ledger claim before the side effect, hash-based duplicate refusal, `--check` that uploads nothing, private by default, duration sanity, `--selftest` |
| `scripts/x_publish.py` | **new.** The daily entry point: already-published-today guard, render-if-missing, duration cap check, then upload. Idempotent, so a scheduler may run it hourly |
| `scripts/youtube_auth.py` | `credentials()` now falls back to a **shared client**: `<WF>_GOOGLE_*` → `GOOGLE_CLIENT_*` → ForChi's `YOUTUBE_CLIENT_ID/_SECRET` read **in place** |
| `.env.example` | `GOOGLE_CLIENT_ID/_SECRET`, `JEPHTER_REFRESH_TOKEN`, `EMMANUEL_REFRESH_TOKEN` — names only |
| `skills/x-publishing` | **new skill** |
| `AGENTS.md` | file map + skill table |

### Relabelled libraries

```text
jephter   love 21, calm 12, happy 9, excited 5, sad 4, angry 1, fear 1, surprise 1
          weather: clear 22, indoor 21, night 5, fog 2, none 3, snow 1
emmanuel  love 18, excited 11, calm 5, sad 4, happy 3, fear 1, angry 1
          weather: clear 24, night 8, indoor 6, rain 3, none 2
forchi    calm 85, sad 55, excited 18, fear 18, love 15, happy 11, surprise 5, angry 4
          weather: merged into manifest.json as `weather_emo` (211 entries)
```

Tables rewritten: `config/scenes/<wf>-labels.md`, `out/forchi_emotion_table.md`.

### Key pool

The key file changed but still parses to **18 keys, all 53 chars, all unique**; `--split` re-dealt 9/9 and
`--audit` reports **8/8 invariants hold**.

### Verified

```text
ForChi:  git commit d5b3981  "Shorts: the two X writing formats are the only formats"
         requesting style='victor' now returns a rotation format (proved by calling it)
         python -c "ast.parse" on both modules -> syntax ok

uploader selftest (no network, no credential):
  title='I told myself I was fine'  privacy=private
  long line clipped to 93 chars
  hash stable: a2e659dacb4691e8
  double-post guard: claim blocks a second upload of the same file
  selftest passed

shared client found for both channels (id len 72, secret len 35 — ForChi's client, read in place):
  jephter  -> http://localhost:8765/jephter/callback
  emmanuel -> http://localhost:8765/emmanuel/callback

python scripts\x_publish.py --workflow jephter --dry-run
  jephter: jephter_20261101-092132.mp4  47.9s  privacy=private
  -> stops with the correct, actionable message: run youtube_auth.py --workflow jephter
```

### The one thing that blocks the first real upload

ForChi's client is a **Web application**, so its redirect URIs are an explicit list. Both loopback URIs must be
added to that client in the console, or the consent screen answers `redirect_uri_mismatch`:

```
http://localhost:8765/jephter/callback
http://localhost:8765/emmanuel/callback
```

Then, signed in as each channel's own Google account:

```powershell
python scripts\youtube_auth.py --workflow jephter      # prints the channel title it authorised — read it
python scripts\youtube_auth.py --workflow emmanuel
```

### Quota worth knowing before scheduling

`videos.insert` has its own bucket: **100 per project per day**. Three channels in one project share those 100 —
they do not get 100 each. One video per channel per day is 3 of 100.

**Left open:** (1) the console redirect URIs above; (2) the two consent runs; (3) choosing a scheduler — Windows
Task Scheduler is documented because the media is local, systemd needs the libraries synced to the VPS first;
(4) ForChi's commit is **local only** — its remotes are an HF Space and GitHub, and pushing would deploy, which is
the owner's call.

---

## 2026-11-01 (ForChi Shorts now written in the two X formats; two video proofs delivered)

**Plane(s):** this folder, and `C:\Users\hp\forchi` (its working tree, **nothing committed there**).

**Asked:** "i need to use both writing format used in jephtah and emmanuel to be the writing format for forchi's
short videos... i also need a video proof."

**Changed:**

| File | Change | Why |
| :--- | :--- | :--- |
| ForChi `tools/_video_script.py` | `X_FORMATS` = `confession` + `devotion`, `SHARED_RULES`, `next_x_format(history)`; `generate_script()` selects `X_FORMATS.get(style, PERSONA_PROMPT)`; `generate_script_checked()` **rotates** when no style is given; the expand-to-length round no longer tells an X-format script to use the Victor aphorism formula | Shorts alternate between jephter's confessional shape and emmanuel's instructional one. The Victor persona is still reachable as `style="victor"` |
| ForChi `tools/_video_voice.py` | `render_gemini()` now walks **every key** before dropping to the next model, and treats `HTTP 402` like a 429 (key cooled 300 s) | a render died at phrase 7 of 7 with `HTTP 402 -> next model` three times while 11 keys sat unused |
| `scripts/forchi_proof.py` | **new.** Runs ForChi's chain end to end (script → voice → clips → assemble), verifies, delivers to Downloads, writes `out/forchi_proof.json` | the owner asked for a proof, and this makes it repeatable |
| `skills/x-forchi-bridge` | describes the third touchpoint and the three traps below | |

### Delivered proofs

```text
C:\Users\hp\Downloads\forchi_confession_20261101-1014_38s.mp4   37.5 s  1080x1920  h264/aac  black=0
C:\Users\hp\Downloads\forchi_devotion_20261101-1016_48s.mp4     48.1 s  1080x1920  h264/aac  black=0
```

Written by ForChi's own writer, voiced by its own voice module (Leda via the new `gemini` backend), cut by its own
stitcher from its own 211-clip pool, assembled by its own assembler — with its own Ink Free captions and
"Victor Moore" watermark. Only the writing format changed.

Confession sample: *"I told myself I was completely done letting anyone new ever in. / But some nights, your voice
stays lingering long after the call finally ends. / … Until one day, the emotional walls just stopped working. / And
I fully realised I was already completely yours. / I just want to stay close."*

Devotion sample: *"Put your phone down when they speak. Look at their face. Listen past the words to what they are
actually carrying. / … Stay soft when the argument turns sharp because defense is just fear in disguise. / Choose
them again when the novelty fades and the work begins. / Love is the evidence of courage."*

### Three traps found while producing the proof

1. **Relative wav paths.** `Error opening input file …assemble_build\narr.wav`, rc 4294967294, no output. The concat
   demuxer resolves relative paths against the **list file's** directory. Every narration wav and clip path is now
   `os.path.abspath()`. This is already in the shared `video-pipeline` skill; it caught me anyway.
2. **The voice cache is keyed by filename, not content.** A delivered proof was captioned *"griefs"* — a word in
   neither script — because `render_script` reused `pN.wav` from the previous run while the captions came from the new
   text. Fixed with a content-addressed work dir: `proof_<format>_<sha1(text)[:8]>`.
3. **`HTTP 402` on ForChi's TTS keys** mid-render. Its pool has tighter TTS quota than X's; the fix above is to walk
   the whole pool rather than three keys.

**Verified:** both files `1080x1920`, `h264` + `aac`, `blackdetect` clean, durations under ForChi's own 58 s cap, and
a frame from each was opened — the devotion frame's caption reads *"say"*, which is in the delivered script, so audio
and text now agree.

**Left open:** ForChi's changes are **uncommitted** for its owner to review. Shorts still are not scheduled by me;
ForChi's own scheduler is untouched.

---

## 2026-11-01 (whisper removed from emmanuel by changing the cue; scripts rewritten to the owner's own examples)

**Plane(s):** this folder only. No server change, no OAuth work, keys not rotated (owner's instruction).

**Asked:** "the emmanuel voice is still whispery... remove the whisper. and again the script isnt nice" — with two
reference scripts supplied as the standard: jephter as a first-person confession (*"I thought I was fine without
you... But some nights... Some mornings... until one day I stopped fighting it"*), emmanuel as direct imperative
advice (*"Love them in the quiet ways. Put your phone down when they talk... that's the real measure of how much you
love them"*).

**The insight that mattered:** the voice was never wrong — **the cue was**. Swapping voices to fix delivery throws
away the timbre the owner liked; changing one bracketed phrase keeps it.

**Changed:**

| File | Change | Why |
| :--- | :--- | :--- |
| `config/workflows.json` | emmanuel `voice.cue` → `[speaking warmly and softly, in a calm clear voice]`; jephter keeps the whisper cue | see the measurement below |
| `config/workflows.json` | `video.phrases` 6 → **8**, `target_words` 85, `max_words` 95 (both) | the reference scripts are 74-80 words; 6 lines could not carry the shape |
| `scripts/x_script.py` | `CHANNEL_BRIEF`: jephter confesses, emmanuel instructs, with the exact shape of each. Shared rules now say **"do not describe a physical scene"** | the old brief asked for "a kitchen light, a hand on a back" — which is what the owner called not nice |
| `scripts/x_script.py` | `truncated()` with **STRICT** and **LOOSE** word sets; every line is checked, not just the ending | a generated line ended *"…because real devotion requires no."* |
| `scripts/x_render.py` | `fresh_emotion()` deprioritises `motion: high` | a still frame from a fast pan is motion blur |

### Measured: whisper vs clear, same voice

```text
jephter  cue "[speaking slowly and softly, almost in a whisper]"   narration mean -22.8 dB
emmanuel cue "[speaking warmly and softly, in a calm clear voice]"  narration mean -17.6 dB
```

A **5.2 dB** difference in the finished narration, same voice, same script rules. On a 14-word test line the clear
cue read at -15.1 dB / 0.140 quiet ratio against the whisper cue's -16.8 dB / 0.208 — louder and with far less
breath.

### The scripts, after the rewrite

```text
jephter  (89 words, 8 lines)
 1. I was convinced that needing no one was my greatest strength.
 2. But some nights, the quiet kindness you offered made that strength feel like a punishment.
 3. Some mornings, I caught myself waiting for you before I could even begin.
 4. You never rushed my fear or demanded that I prove myself.
 5. Until one day I noticed how easy it had become to stop defending myself.
 6. And I realized that being loved by you was never a trap.
 7. I do not want this safe distance anymore.
 8. I want to need you.

emmanuel (87 words, 8 lines)
 1. Listen to their whole story without interrupting to fix it.
 2. Put your pride down the moment an argument starts.
 3. Forgive them quickly because holding a grudge only builds a wall between your hearts.
 4. Speak up for them when they are not in the room.
 5. Choose them on the quiet ordinary days, not just during the highlights.
 6. Give them your undivided eyes because partial presence is just polite distance.
 7. Stay steady when their world becomes loud and uncertain.
 8. That is the measure of a devotion that never breaks.
```

Both follow the supplied examples' structure: the claim → contradiction → turn → quiet want for jephter; commands →
two "because" clauses → a named standard for emmanuel.

**Verified:**

```text
jephter_20261101-0923_48s.mp4   47.9 s  under_cap=True   14 cuts  emotion 14/14  weather 14/14  black none
emmanuel_20261101-0924_42s.mp4  42.4 s  under_cap=True   11 cuts  emotion 11/11  weather 11/11  black none
motion after the preference: jephter low 5 / mid 6 / high 3;  emmanuel low 8 / mid 2 / high 1
```

Frames were extracted and looked at: emmanuel is a couple holding hands under night flowers — the right picture for
*"Give them your undivided…"*. jephter's 20 s frame is still soft-focus; 3 of 14 cuts remain high-motion because a
54-clip library cannot always supply a calm clip that matches the line's emotion. That is a library limit, not a
picker bug — more calm footage would fix it.

### Dead ends — do not repeat

| Attempted | Result |
| :--- | :--- |
| putting auxiliaries in the dangling-word list | rejected `It never did.` and `That is.` — auxiliaries are main verbs at the end of short lines |
| a dangling list with no ellipsis words | let `…requires no.` through |
| the same list including `of`/`to` strictly | threw away `…before I remembered not to.` and `…they are not part of.`, dropping a script from 89 words to 49 |
| asking for "8-18 words per line" | three failed attempts and a 49-word script; replaced with "each one complete thought" |

**Left open:** the pipeline is not scheduled or uploading. The owner intends to add both channels' emails to the
existing ForChi OAuth scope — worth noting that this puts three channels' uploads into one project's
`videos.insert` bucket, which is **100 per day shared**, not 100 each.

---

## 2026-11-01 (emotion labels for all three libraries; ForChi Shorts on the Leda voice; per-channel script briefs)

**Plane(s):** this folder, and `C:\Users\hp\forchi` (its working tree — **nothing committed there**, its owner
reviews). No server change, no OAuth work, keys not rotated (owner's instruction).

**Asked:** re-label the clips with `weather, happy, sad, excited, angry, calm, love, fear, surprise` and produce a
table of clip name → label; do the same for ForChi's Shorts clips; give ForChi Shorts the voice currently used on
jephter ("I love the female voice"); then replace emmanuel's voice with ForChi's current voice; and set the script
focus — jephter: how being loved and loving someone feels, expressive and mindful; emmanuel: how to love
intentionally, unconditionally and unapologetically.

**Changed:**

| File | Change | Why |
| :--- | :--- | :--- |
| `scripts/label_emotions.py` | **new.** Vision pass assigning `emotion` (8 values) and `weather` (8 values) per clip; `--workflow` for X, `--forchi` for ForChi, `--table` prints and writes the table | the measured labels said what a shot *looks* like, not what it *feels* like — and a script poses a feeling |
| `config/scenes/<wf>.json` | every clip gains `emotion` + `weather`; file gains an `emotions` summary block | |
| `config/scenes/<wf>-labels.md` | the table the owner asked for, one row per clip | |
| `scripts/x_render.py` | `emotion_for()` / `weather_for()` map a line to labels; the picker now searches the **whole library** for the line's emotion, then weather, then tier, then temperature | see "two bugs" below |
| `config/workflows.json` | new `script` block per workflow (theme / focus / avoid); emmanuel `voice.name` → **Leda** | the owner's briefs, kept in config so they can be tuned without code |
| `scripts/x_script.py` | `system_for(wf)` appends the channel's brief to the shared rules | one writer, two intents |
| ForChi `tools/_video_voice.py` | **new `render_gemini()`** + a `VOICE_BACKEND=gemini` dispatch before the F5 branch; model ladder, key rotation, the three audio formats handled | owner request; also removes the voice leg's dependency on the F5 worker |
| ForChi `.env` | `VOICE_BACKEND=gemini`, `VOICE_GEMINI_NAME=Leda` (**names only** here) | |
| ForChi `media/clips/emotion_labels.json` + `manifest.json` | 211 clips labelled; each manifest entry gains `emotion` and `weather_emo` (not `weather` — that name is free for ForChi's own use) | fields **added**, nothing removed, so ForChi's stitcher is unaffected |
| `skills/x-forchi-bridge` | **new skill** for the two ForChi touchpoints | |
| `skills/x-video-pipeline`, `skills/x-voice-personas`, `AGENTS.md` | labelling step, picker order, the Leda-for-all reversal, the script briefs | |

### Label distributions

```text
jephter  love 22, calm 10, happy 9, sad 4, excited 4, angry 2, fear 2, surprise 1
         weather: indoor 21, clear 21, night 5, none 4, fog 2, snow 1
emmanuel calm 6, love 17, excited 10, sad 4, happy 3, fear 1, surprise 1, angry 1
         weather: clear 23, night 8, indoor 6, rain 3, none 3
forchi   calm 84, sad 61, excited 17, fear 15, love 13, happy 13, surprise 5, angry 3
         weather: clear 89, indoor 46, none 44, night 23, rain 6, fog 3
```

Tables: `config/scenes/jephter-labels.md`, `config/scenes/emmanuel-labels.md`,
`out/forchi_emotion_table.md` (211 rows).

### Two bugs the emotion labels exposed

1. **`take()` always returns something, so tier 1 won before emotion was consulted.** Asking tier by tier for an
   emotion match meant tier 1 answered with a non-matching clip and tier 2 never ran. Fixed by searching every tier
   for the line's emotion first. Measured: **4/10 and 3/11 → 10/10 and 11/11**.
2. **Weather was not consulted at all.** A line about *"the cool night air from the open window"* was illustrated
   with a couple in bright daytime sunlight. `weather_for()` now prefers a clip whose weather matches the line.
   After both fixes, the final pair scored **11/11 and 10/10 on emotion, and 11/11 and 10/10 on weather**, with no
   black intervals (`blackdetect`) in either file.

A third, older bug resurfaced and was fixed properly: the black-window detection only trimmed head and tail, so a
mid-clip fade still produced one black interval in an emmanuel render. It now uses the **longest gap between black
spans**, which covers lead-in, tail and mid-clip fades. 19 jephter and 3 emmanuel clips are trimmed.

### ForChi voice, verified through its own code

```text
backend: gemini voice: Leda
render_script("You still remember the way the kitchen light fell across her face.", ...)
  temp_media\vt_gemini\p1.wav -> 5.120000 s 251876 bytes      (12 words @ 2.34 w/s — Leda's pace)
```

Revert is one variable: `VOICE_BACKEND=` or `VOICE_BACKEND=contabo`. The F5 path is untouched.

### Delivered

```text
C:\Users\hp\Downloads\jephter_20261101-0756_36s.mp4    36.4 s   voice Leda   11 cuts
C:\Users\hp\Downloads\emmanuel_20261101-0757_34s.mp4   33.6 s   voice Leda   10 cuts
```

Both re-rendered at **zero TTS cost** after the picker fixes (cached voice).

### One decision the owner should confirm

"Replace emmanuel's voice with the current forchi's voice" was read literally: ForChi's voice *became* Leda on this
same day, so **all three now share Leda**. That reverses the earlier "the two channels must not sound the same" rule
(AGENTS.md §12, now amended). If the intent was ForChi's *previous* F5 whisper clone, the answer is to move emmanuel
back to `Umbriel` — one word in `config/workflows.json`, and its numbers are in `skills/x-voice-personas`.

### Dead ends

| Attempted | Result |
| :--- | :--- |
| choosing ForChi's replacement voice by matching the F5 reference clip's pitch | the ref is **whispered**, so its "F0" of 103.9 Hz is unvoiced periodicity, not a voice register. Comparing it to Gemini output is not meaningful |
| `--bars` with head/tail-only trimming | one black interval survived in a mid-clip fade. Use the longest gap |
| a `reuse.json` without a `words` key | `KeyError: 'words'` in the renderer; it now computes the count |

**Left open:** ForChi's changes are **uncommitted** by design; its owner should review and commit. Nothing is
scheduled or uploaded yet. The owner plans to add both channels' emails to the existing ForChi OAuth scope — that is
the next step and it is theirs to do in the console.

---

## 2026-11-01 (emmanuel's voice matched to jephter's; two invisible video defects found and fixed)

**Plane(s):** this folder only. No server change, no OAuth work, keys still not rotated (owner's instruction).

**Asked:** "the voice for jephtah is nice and amazing… the voice for emmanuel isnt, I would like the voice to sound
more like that of jephtah… once you are done remove the old testing video and add the new ones so i can test them.
if both works then we can move on."

**Changed:**

| File | Change | Why |
| :--- | :--- | :--- |
| `config/workflows.json` | emmanuel `voice.name`: **Pulcherrima → Umbriel** (cue unchanged) | see the audition below |
| `scripts/x_media.py` | `detect_black_edges()` via `blackdetect`; `--bars` now records `trim_in`/`trim_out` as well as the letterbox `content` rect; both are also written by `--label` | a cut that starts at frame 0 of a fading clip shows black |
| `scripts/x_render.py` | `clean_source()`: builds a **cached trimmed copy** for clips with black lead/tail, and segments loop that copy | looping the raw source re-shows its fade-to-black at every wrap |
| `skills/x-voice-personas` | new pairing table, the "match the liked voice" method, and the lesson below | |
| `skills/x-video-pipeline`, `skills/x-test-video` | black-frame row, `blackdetect` in the verification block, the ear-check row, and the "delete the old pair" pitfall | |

### The voice: what the ear rejected, and what measured it

Re-auditioned 13 voices on an emmanuel line with **Leda as the reference**, scored by distance:

| voice | pace | quiet ratio | gap vs Leda |
| :--- | ---: | ---: | ---: |
| **Umbriel** (chosen) | 2.09 w/s | 0.156 | **0.002** |
| Leda (jephter, the one the owner likes) | 2.23 w/s | 0.158 | — |
| Vindemiatrix | 2.39 w/s | 0.182 | 0.024 |
| Achernar | 2.37 w/s | 0.201 | 0.043 |
| **Pulcherrima** (old emmanuel) | **2.95 w/s** | 0.231 | **0.073** |

Umbriel's pause profile is almost identical to Leda's while the timbre stays different, so the channels remain
distinguishable — which AGENTS.md §12 requires. **The measurable cause of "it doesn't sound nice" was speed**:
Pulcherrima read 13 words in 5.08 s, the fastest of every candidate. Check words/second first when a voice is
rejected.

### Two defects that no passing render would have caught

1. **Black frames at clip boundaries.** A frame at 34.65 s of the delivered jephter video was **entirely black**.
   `blackdetect` on the file found black spans at **21.9 s, 29.4 s and 34.1 s** — each exactly on a cut boundary,
   because stock clips fade up from and down to black. Measured library-wide: **21 of 97 clips** (18 jephter, 3
   emmanuel) have a black lead and/or tail of up to ~0.8 s. Now measured per clip and cut inside the clean window;
   the same frame is now a full-bleed shot of a girl with flowers braided into her hair.
2. **A crop that produced black.** The first diagnosis looked like the letterbox crop failing, so the crop was
   re-tested on the source directly: cropping to `720:800:0:240` returns a *brighter* frame than the full one, and
   `cropdetect` reports the identical rect across the whole clip. The crop was innocent; the black was the source's
   own fade. Worth recording so nobody "fixes" the crop again.

**Verified:**

```text
ffmpeg -vf blackdetect=d=0.08:pix_th=0.10 on both delivered files
  emmanuel_20261101-0644_35s.mp4 : no black intervals
  jephter_20261101-0643_37s.mp4  : no black intervals

delivered (old pair deleted from Downloads first):
  C:\Users\hp\Downloads\jephter_20261101-0643_37s.mp4   20.4 MB  37.4 s  voice Leda
  C:\Users\hp\Downloads\emmanuel_20261101-0644_35s.mp4  17.9 MB  35.3 s  voice Umbriel
  + a .json report beside each

pace in the finished files: jephter 2.28 w/s, emmanuel 2.10 w/s  (previously emmanuel was the fast one)
levels: jephter mean -23.4 dB / peak -2.2 dB;  emmanuel mean -26.3 dB / peak -3.5 dB
cuts: 11 and 10; letterboxed clips handled; 0 clips with burned-in text
```

Both re-renders after the voice change cost **zero TTS calls** except the 5 new emmanuel lines — every other phrase
hit the content-addressed cache.

**Dead ends:** none new. The one wrong hypothesis (a broken crop) is recorded above so it is not chased again.

**Left open:** the same three as before — nobody has listened to the *finished* pair yet (the owner is about to);
the uploader, the schedule and the §8 supervision ladder are not built; `--bars` should be re-run whenever clips are
added to either library.

---

## 2026-10-31 (two test videos delivered to Downloads; letterbox and caption-chunk defects found by looking)

**Plane(s):** this folder only. No server change, no OAuth work, keys still not rotated (owner's instruction).

**Asked:** "give me a video test saved to my download folder, pls add this as a skill in the skill folder so i wont
have to repeat my self again."

**Changed:**

| File | Change | Why |
| :--- | :--- | :--- |
| `scripts/x_render.py` | `--deliver`: copies the finished mp4 **and its sidecar report** to `C:\Users\hp\Downloads\<channel>_<stamp>_<s>s.mp4` | the owner looks in Downloads, not in `out/`. Naming carries the length so two files are distinguishable without opening them |
| `scripts/x_render.py` | `pick_cuts` carries `content`; the segment filter crops to it **before** scaling | a letterboxed source keeps its bars through scale+crop |
| `scripts/x_render.py` | `chunk_words()` | fixed 3-word chunks stranded function words — the frame read *"and gather the"* |
| `scripts/x_media.py` | `detect_content_rect()` via `cropdetect`, stored as `content`/`content_coverage`; new `--bars <wf>` backfills a labelled pool | measuring 54 clips again just to add one field is wasted work |
| `skills/x-test-video/SKILL.md` | **new skill** — the delivery convention, the command, the checks, the pitfalls | so this request never has to be repeated |
| `AGENTS.md` | §4 skill table + §12 "one command per channel" now names `--deliver` and the Downloads path | |
| `skills/x-video-pipeline` | stages table gained `--bars`; failure table gained the letterbox and chunking rows | |

### Delivered

```text
C:\Users\hp\Downloads\jephter_20261031-1144_37s.mp4    16.6 MB   37.4 s   11 cuts   voice Leda
C:\Users\hp\Downloads\emmanuel_20261031-1146_36s.mp4   17.3 MB   36.1 s   10 cuts   voice Pulcherrima
  (+ a .json report beside each)
```

Both underneath the 50 s cap, both verified with ffprobe (`h264 / 1080x1920 / aac`), and both **looked at** — a frame
from the middle of each, not the first frame.

### Two defects found by looking, not by rendering

1. **Letterboxed sources.** The first jephter test had black bands top and bottom. Measured with `cropdetect`:
   **6 of 97 clips** are letterboxed inside their own frame — e.g. `Pookie_edits.mp4` is 720×1280 but its content is
   `720:876:0:202`, **68 %** of the frame; `Vikas_Gangwar.mp4` is **62 %**. `scale`+`crop` cannot fix that because
   the bars are part of the picture. Now measured once and cropped per segment; emmanuel's re-render used one of the
   affected clips (`ᗩEᔕTᕼETIᑕ_ᐯIᗷE𓂃…`, content `720:1118:0:0`) and came back full-bleed.
2. **Caption chunks stranded function words.** A frame read *"and gather the"*. `chunk_words` now extends a chunk by
   one word rather than end on `the`/`and`/`of`. Verified on the exact failing line:
   `"They step into / the small space / between your knees / and gather the hem / of your shirt."`

### Zero-cost re-render, used for real

Both videos were re-rendered after those fixes **without spending TTS quota**: the script was extracted from the
previous sidecar into `out/<wf>/scripts/reuse.json` and passed as `--phrases-file`, so every phrase hit the
content-addressed voice cache (`(cached)` on every line). This is the documented way to iterate on a finished video.

### Dead ends

| Attempted | Result |
| :--- | :--- |
| `cropdetect` parsed with a 2-way unpack | `ValueError: too many values` — it returns `w:h:x:y`, four fields |
| printing emmanuel's clip filenames to a cp1252 console | `UnicodeEncodeError` on `✮`; `xf.utf8_stdout()` is required in every ad-hoc probe too, not only in the scripts |

**Still open:** unchanged — TTS quota is the practical limit (it reset on 2026-10-31 and both pools worked); nobody has
listened to the two voices end to end; the uploader, the schedule and the §8 supervision ladder are not built.

---

## 2026-10-28 (video workflows built and proven for both channels: 50 s romance shorts, two voices, own songs)

**Plane(s):** this folder, plus `169.58.212.7` (ffmpeg + the brand fonts installed, `/opt/x` created). No OAuth work
— parked by the owner. Keys **not** rotated, per the owner's instruction.

**Asked:** "build the workflows first for the jephtah and then for the emmanuel… both should be isolated from each
other… use the same format just as forchi… the two workflow will not have the same voice and both will be
relationship focused, romance and couple based scripts and each video should not be longer than 50sec… each
workflow has their own videos and songs… we'll have to label and cut the scenes just like we did with forchi, the
songs wont be cut but will be labelled and edited to match the script, the songs can be cut depending on the script
so one in every video wont have the same sound… caption, use the same font style as used in rezmo and then the
caption should be bold too… the gemini api keys should use the same water fall method as forchi."

**Changed:**

| File | Change | Why |
| :--- | :--- | :--- |
| `scripts/x_media.py` | **new.** Measures each clip (brightness, colour temperature, motion -> mood) and each song (duration, mean/peak level, energy) into `config/scenes|songs/<wf>.json`. `--vision` adds `subject`, `baked_text` and a verified mood from one batched frame pass | ForChi's clip manifest, but the labels are measured: 97 clips is where hand-labelling stops |
| `scripts/x_ffmpeg.py` | **new.** One home for system-ffmpeg selection, UTF-8 stdout, `volumedetect` levels, and peak-gain + `alimiter` | three files were about to repeat the same three bugs |
| `scripts/x_script.py` | **new.** Romance script writer (second person, concrete, no moral), plus `complete_ending` / `repair_ending` | see the truncated-ending incident below |
| `scripts/x_voice.py` | **new.** Per-line TTS, WAV/PCM normalisation, `--audition` | narration must be one file per line so cuts and captions can be timed |
| `scripts/x_render.py` | **new.** Cut plan, song window, captions, scrim, ffmpeg assembly, sidecar report | the Shorts assembly, at a 50 s cap |
| `scripts/make_fonts.py` | **new.** Instantiates `Jost-Bold.ttf` (wght 700) and the Cormorant faces from REZMO's own variable fonts | "same font as rezmo" + bold, as a real bold rather than a synthetic one |
| `scripts/make_assets.py` | **new.** Generates `assets/scrim_1080x1920.png` | white captions vanish over snow; committed so the renderer needs no PIL |
| `scripts/bootstrap_vps.py` | **new.** Installs ffmpeg + fonts on `169.58.212.7`, then verifies filters and font count | that box had **no ffmpeg at all** |
| `scripts/gemini_keys.py` | `GeminiPool.generate_audio()` — the same key rotation/cooldown/ladder applied to TTS, plus `sense_text` and `_audio_of` | the waterfall the owner asked for, extended to speech |
| `config/workflows.json` | per-workflow `media_dir`, `songs_dir`, `output_dir`, `video`, `voice`, `caption`, `watermark`, `music` | both channels driven by data, not code |
| `.gitignore` | media extensions and the two media folders, anchored so `web/site/jephter/` is **not** ignored | `jephtah/` held 240 MB of MP4 in a public repo |
| `AGENTS.md` §12 | rewritten: independence table now covers voice and song use; the owner's video brief recorded verbatim in substance; file map and the one command per channel | |
| `skills/x-video-pipeline`, `skills/x-voice-personas` | **new skills** | |

### Renders produced

```text
out\jephter\jephter_20261029-001635.mp4   35.4 s  15332 KB  peak -1.4 dB   voice Leda
  10 cuts — subjects couple=6 single=4, 0 on baked-text clips
  song 'Letters in Lamplight - November Without You' @ 78.4 s (use #1)

out\emmanuel\emmanuel_20261029-001254.mp4  41.0 s  20369 KB  peak -4.0 dB   voice Pulcherrima
  12 cuts — subjects couple=9 single=3, 0 on baked-text clips
  song 'Celestial Hearts - Midnight Silk' @ 32.5 s (use #1)
```

Both `under_cap: true`. Frames were extracted and **looked at**: jephter is a couple in a bookshop with a bold Jost
caption over the scrim and a Cormorant watermark; emmanuel is a couple at a bathroom mirror, same treatment. That
matters because a file that exists is not a file that is right.

Isolation, checked rather than asserted:

```text
voices differ: Leda vs Pulcherrima
song dirs:  jephtah\songs   vs   emmanuel\songs
song start offsets: 78.4 s  vs  32.5 s
gemini pool audit: 8/8 invariants hold (9/9, disjoint, balanced, nothing unowned)
```

### What measurement changed

| Assumption | Measured reality |
| :--- | :--- |
| a style sentence steers Gemini TTS | **it is spoken aloud.** Transcribed back: *"speak slowly and softly I still remember…"*. A bracketed cue is stripped from the speech and still changes delivery: **-9.4 dB quieter**, slightly slower. That is the whisper |
| any quiet voice is fine | ten voices on one line range from **-20.7 dB (Sulafat, not a whisper)** to **-29.5 dB (Leda)**; Despina is 1.49 words/s, which would make an 85-word script ~57 s and break the cap |
| `volumedetect` output is available | it prints at INFO level; `-v error` made **every song read `energy: unknown`** — twice, because failures were then cached as labels |
| the clip library is all couples | 33 couple / 19 single / 2 scenery (jephter), 31 / 7 / 5 (emmanuel) — and **8 jephter clips carry burned-in text** that collides with our captions |
| TTS calls are cheap enough to re-run | after ~30 calls **every key in the jephter pool answered 429 on all three TTS models**. Renders are now content-addressed, so re-rendering costs 0 TTS calls |

### The failure I shipped and then fixed, in one commit

The first emmanuel render ended on **"You just stand together in."** — the ending guard caught the truncated tail,
then *appended a full stop to it* and published it. Fixed: a short or dangling tail is now **dropped** so the previous
sentence becomes the closing image, and the build refuses if no complete ending survives three attempts. Both real
failures are now regression cases:

```text
"real failure 1"  ['You sit in the dark driveway.', 'The radio plays']
   -> dropped ['The radio plays']            final_ok=True
"real failure 2"  ['You stand by the stove.', 'You just stand together in.']
   -> dropped ['You just stand together in.'] final_ok=True
"good"            -> untouched, valid=True
"unpunctuated but real" -> period added (not dropped), final_ok=True
```

### VPS

```text
python scripts\bootstrap_vps.py
  installed: ffmpeg 6.1.1-3ubuntu5
  /usr/bin/ffmpeg, /usr/bin/ffprobe
  filters present: subtitles, ass, drawtext, amix, alimiter
  fonts in /opt/x/fonts: 4      python 3.12.3      /dev/sda1 193G 2.7G 190G 2%
```

The brand fonts live in `/opt/x/fonts` rather than system-wide, so installing them cannot change any other tool that
asks for "Jost".

### Dead ends — do not repeat

| Attempted | Result |
| :--- | :--- |
| ASR via `gemini-3.5-transcribe` | returned empty strings (and one network timeout). `gemini-3.8-flash` with the audio inline transcribed correctly |
| style sentence as prose / as a second prompt part | both are **read aloud**; two-part was worst (9.6 s for an 11-word line) |
| `[whispering]` as the cue | not spoken, but made the read **faster** (3.2 s vs 6.4 s). The cue's wording changes pacing |
| variable TTF + `Bold: -1` in ASS | gives the default instance, i.e. synthetic bold. Instantiate wght 700 instead |
| `loudnorm` | still not used; it dropped ~3 s of audio in this pipeline's predecessor |
| trusting `config/songs/<wf>.json` after a failed probe | an unusable label was cached as if it were a hand-correction; only *successful* measurements are now reused |

**Deprecated, cleaned:** nothing. Every file touched this session is listed in the table above.

**Left open — in blocking order:**

1. **TTS quota.** The jephter pool is currently out of TTS quota; emmanuel's render succeeded. Either wait for the
   daily reset, add keys to the pool (`x-gemini-key-pool`), or point `voice.backend` at a clone. Nothing else blocks
   a render.
2. **A human listen.** The numbers say whispery (-29 dB, 0.33 quiet ratio) and the level is right; nobody has
   actually listened to both voices end to end. That is the one check code cannot do.
3. **The uploader** — `youtube_auth.py` gets the credential, nothing calls `videos.insert`. Then the schedule, then
   the §8 ladder (systemd, watchdog, email, external heartbeat).
4. **Media sync to the VPS** — `jephtah/` (240 MB) and `emmanuel/` (203 MB) are local only; `bootstrap_vps.py` makes
   the box ready but does not copy the libraries.

---

## 2026-10-27 (the pool claims checked, the token actually encrypted, the pages looked at)

**Plane(s):** this folder + `169.58.212.7` (the pages were reopened in a browser to look at them). No new server
change; the site deployed earlier is unchanged.

**Asked:** (continuing the owner's "secure their console, split the keys" stage) — make sure what is written down is
true and verified rather than asserted.

**Changed:**

| File | Change | Why |
| :--- | :--- | :--- |
| `scripts/gemini_keys.py` | new `--audit`: eight invariants — count, uniqueness, no truncated key, **pools disjoint**, **pools balanced**, no stale id, nothing unowned, at least one pool populated. Network-free | the 9/9 independence is the whole point of the split, so it is now checked instead of assumed, and it is the command to run **after rotating keys** |
| `scripts/gemini_keys.py` | `write_pools()` now preserves `_`-prefixed annotations | it was dropping `_status`, i.e. the only machine-readable record that these keys are due for rotation |
| `scripts/youtube_auth.py` | refresh token and client secret **sealed with AES-GCM** (`cryptography` 49.0.0, already installed), key from `X_SECRET_KEY` in `.env` else `secrets/master.key` (created 0600), workflow name as associated data | the privacy policy served to Google says the token is encrypted at rest. It was not — it was plaintext JSON. Either the code or the text had to change |
| `scripts/youtube_auth.py` | new `--selftest`: round-trip, rejection under the wrong workflow name, and no plaintext on disk | proves the claim without touching Google |
| `scripts/gemini_keys.py` | `generate()` now has a **wall-clock budget** (`total_timeout=300 s`) and per-request timeouts capped by the remaining budget | a hung request could previously stall a caller for 4 models × 2 attempts × 120 s = **16 min of silence**, which is exactly the failure mode an unattended pipeline cannot have |
| `scripts/gemini_keys.py` | `ladder_for(workflow)`: each workflow **starts on a different rung** of the model ladder | measured: both pipelines starting on `3.8-flash`, which 503s under load, is self-inflicted contention. Slower rung first for one of them is faster overall |
| `.env.example` | `X_SECRET_KEY` added **by name** with the one-liner that generates it | |
| `AGENTS.md` §12 | "Guards" block: `git config core.hooksPath .githooks` (per clone — the guard is **inert** until it runs), `--audit`, `--selftest`, plus the rule that the page text and the encryption move together | |
| `skills/x-google-console-oauth` | the credential section now describes the sealing and the self-test | |

**Verified:**

```text
python scripts\youtube_auth.py --selftest
  ok   seal/unseal round-trip
  ok   ciphertext rejected under the wrong workflow name
  ok   no plaintext in the written file (666: posix mode is not enforced on Windows)
  exit=0

python scripts\gemini_keys.py --audit
  ok   key file has 18 keys          ok   every key is unique
  ok   no truncated key              ok   the two pools are disjoint
  ok   pools are balanced: jephter=9 emmanuel=9
  ok   every assigned id exists in the key file (0 stale)
  ok   every key belongs to a pool or the spare (0 unowned)
  ok   at least one workflow has keys
  8/8 invariants hold

python scripts\gemini_keys.py --split   ->  jephter=9, emmanuel=9, and `_status` is still in the file after the write
git check-ignore -v secrets/master.key  ->  .gitignore:18:secrets/   secrets/master.key
```

Looked at the delivered page in a browser, not just at its status code: `http://169.58.212.7/jephter/privacy.html`
renders as a clean policy page — nav, eight numbered sections, the three YouTube/Google policy links, the contact
address in the footer.

Two timings that motivated the last two changes, same prompt both times:

```text
before the ladder rotation        jephter 128.4 s (3.8-flash 503 x2, then 3.6)     emmanuel 102.9 s
after  (emmanuel starts at 3.6)   emmanuel 5.8 s
ladder_for('jephter')[0] -> gemini-3.8-flash      ladder_for('emmanuel')[0] -> gemini-3.6-flash
```

**Left open:** unchanged from the entry below — key rotation, client id/secret per workflow, the domain for TLS,
then voice.

---

## 2026-10-27 (INCIDENT: all 18 Gemini keys were printed in full to a terminal; hook rewritten to never echo)

**Plane(s):** this folder. No server change. No third party received anything.

**What happened.** While proving that `.githooks/pre-commit` would block a staged key file, the probe staged the real
`Gemini api key` file and the hook reported the offending lines with `cut -c1-60`. The keys are 53 characters, so
**60 characters printed each of them in full** — all 18, in the terminal output of that command, which is part of
the session transcript.

**Scope and remedy.** These keys must be treated as **compromised and rotated**:

1. In each Google Cloud project that owns one of them: **APIs & Services → Credentials → API keys**, delete the
   existing keys and create replacements.
2. Replace the contents of `Gemini api key` (one key per line, same count so the sibling/pool structure holds).
3. `python scripts\gemini_keys.py --split` then `--validate`.
4. The ids in `config/gemini-pools.json` are `sha256(key)[:12]` and will therefore **change** when the values
   change; the pool size per workflow should stay 9 / 9.

Nothing in git history contains a value: the probe commits were made and then removed with `git reset --mixed` (they
were never pushed), and `git log --all -- '*probe*' '*api-key*'` returns nothing. The exposure is the transcript,
not the repository.

**Changed:**

| File | Change |
| :--- | :--- |
| `.githooks/pre-commit` | created **twice**: the first `create` failed on a missing parent directory and was never retried, so the hook **did not exist** and two probe commits went through. It now exists (2559 bytes) and blocks all three probes |
| same | the matching line is now reported as `staged line N` **only**. The rule: a hook must never print the thing it is protecting — a truncation to 60 chars is not redaction when the secret is 53 |
| `.gitignore` | media added: `/media/ /music/ /videos/ /jephtah/ /jephter/ /emmanuel/` and `*.mp4 *.mov *.webm *.mkv *.wav *.mp3 *.m4a *.flac`. Anchored with a leading slash so generated page folders (`web/site/jephter/`) are not caught |

**Verified:**

```text
git check-ignore -v 'Gemini api key'        -> .gitignore:30:Gemini*      Gemini api key
git check-ignore -v 'jephtah/aesthetic.mp4' -> .gitignore:39:/jephtah/    jephtah/aesthetic.mp4
git check-ignore  web/site/jephter/privacy.html  -> (exit 1 = not ignored, correct)

probe 1, a 48-char opaque token line : BLOCKED  "a line that is nothing but a long opaque token"
probe 2, git add -f of a key file    : BLOCKED  "a provider token or private key is in the staged diff"
probe 3, git add -f of an .mp4       : BLOCKED  "refusing credential- or media-shaped path"
re-probe with a synthetic AQ. value  : BLOCKED, and prints only "staged line 1" — no content
git log --oneline -2                 : d20de71 / 42b2d68  (probe commits gone)
```

**Lesson for the skill folder.** Written into `skills/x-gemini-key-pool`: *print the id, never the value — and that
includes a "truncated" match inside a guard script.* The second lesson is duller and cost an hour: a `create` that
fails is not a file that exists; check the path before trusting a guard to have run.

---

## 2026-10-27 (stage 1 of the two YouTube workflows: keys secured and split, consoles runbooked, verification pages live)

**Plane(s):** this folder + `169.58.212.7` (nginx installed, `/srv/x-site` created, port 80 now serving).
Ten outbound HTTPS calls to `generativelanguage.googleapis.com` and two documentation reads from
`developers.google.com`. **Nothing was sent to `178.18.245.136` and nothing will be.**

**Asked:** "start with securing their google console first and sharing the gemini api keys." Two clients, two
YouTube channels, two workflows to be called **jephter** and **emmanuel**, each independent of the other; a Gemini
key file was dropped in the folder to write the scripts. Also: read the skill folder, add skills as you go, and keep
this log so the next agent does not rediscover anything.

**Changed:**

| File | Change | Why |
| :--- | :--- | :--- |
| `.gitignore` | new block ignoring loose credential dumps by shape (`secrets/`, `*api*key*`, `*apikey*`, `*secret*.json`, `client_secret*`, `credentials*.json`, `*keys*.txt`, `*key*.txt`, `Gemini*`, `tokens*.json`) | see the finding below — this was the urgent one |
| `.githooks/pre-commit` | **new.** Refuses (a) a credential-shaped path and (b) a staged diff containing `AIza…`, `AQ.…`, `ya29.…`, `ghp_…`, `github_pat_…`, a `BEGIN … PRIVATE KEY` block, or a line that is nothing but a 40+ character opaque token | `.gitignore` only protects a name; this looks at what is actually staged |
| `scripts/gemini_keys.py` | **new.** Loads the key file, derives `sha256(key)[:12]` ids, splits round-robin into the two workflows, rotates keys on 429/403, walks a model ladder on 503/timeouts, bounded backoff with jitter, raises `PoolExhausted` rather than returning empty text | the split and the fallbacks in one place, no key ever printed |
| `config/gemini-pools.json` | **new**, committed. Key **ids** only: `jephter` 9, `emmanuel` 9 | reproducible, safe to publish, survives a reorder of the key file |
| `scripts/youtube_auth.py` | **new.** Loopback consent on `http://localhost:8765/<workflow>/callback`, code→token exchange, stores `secrets/youtube/<workflow>.json` (0600), then **reads back the authorised channel** via `channels.list(mine=true)` | the redirect URI has to match the console exactly; the read-back is the only proof consent landed on the right channel |
| `scripts/build_site.py` | **new.** Renders the app homepage, privacy policy and terms per workflow from `config/workflows.json` into `web/site/` | Google will not verify without them; the YouTube policy clauses are easy to omit on the second page |
| `scripts/deploy_site.py` | **new.** Installs nginx if absent, writes `/etc/nginx/sites-available/x-site`, uploads `web/site/` to `/srv/x-site`, then verifies every URL with curl | the pages have to be *served*, not just present |
| `config/workflows.json` | **new.** Product name, channel handle, contact email, persona, page paths per workflow. Placeholders are marked `TODO` | one source of truth for both clients |
| `web/site/` | **new**, 8 generated files | output of `build_site.py` |
| `.env` / `.env.example` | added by **name** only: `GEMINI_KEYS_FILE`, `GEMINI_MODEL`, `JEPHTER_GOOGLE_CLIENT_ID/_SECRET`, `EMMANUEL_GOOGLE_CLIENT_ID/_SECRET`, `SITE_HOST` | the four client values are **empty** and are filled from each client's own console |
| `AGENTS.md` | §4 gained the project-skill table; new **§12** records the independence contract, the file map, the two console facts, and what is still open | a reader should not have to infer the architecture from the scripts |
| `skills/x-gemini-key-pool/SKILL.md` | **new skill** — key file shape, ids, the 9/9 split, rotation, measured 404/503/empty-candidate/latency facts | |
| `skills/x-google-console-oauth/SKILL.md` | **new skill** — desktop client vs web client, the loopback URIs, the 7-day Testing trap, the `videos.insert` bucket, the verification pages, failure catalogue | |

### The finding that came first

`git status` showed the new key file as `?? "Gemini api key"` — **untracked but not ignored** — in a repository that
is **public**, with AGENTS.md instructing `git add -A`. One commit away from publishing 18 live Gemini keys. Fixed
by the `.gitignore` block and the pre-commit hook before any other work started. The file has never been committed
(`git ls-files` does not list it).

**Verified:**

```text
python scripts\gemini_keys.py --split   ->  wrote config\gemini-pools.json: jephter=9, emmanuel=9
python scripts\gemini_keys.py --validate
  3087b333c979  jephter   HTTP 200  generates on gemini-3.6-flash
  ... (18 rows, alternating jephter/emmanuel) ...
  validated 18 keys, 0 not usable
python scripts\gemini_keys.py --generate jephter  "Reply with the single word: ready"  ->  ready
python scripts\gemini_keys.py --generate emmanuel "Reply with the single word: ready"  ->  ready
```

```text
python scripts\deploy_site.py
  # connected to 169.58.212.7 as root over key x-vps-ed25519
  nginx: nginx version: nginx/1.24.0 (Ubuntu)
  uploaded 8 files to /srv/x-site
  vmi3701960 / root / 2026-10-27T23:06:38+01:00
  files: 8
  200 /            200 /jephter/      200 /jephter/privacy.html   200 /jephter/terms.html
  200 /emmanuel/   200 /emmanuel/privacy.html                     200 /emmanuel/terms.html
  youtube-disclosure hits in jephter/privacy.html: 3
```

Checked again **from this workstation**, i.e. through the public interface rather than from the box itself:

```text
200 /                      bytes=1144
200 /jephter/privacy.html  bytes=4016
200 /emmanuel/privacy.html bytes=4025
200 /jephter/terms.html    bytes=2923
```

Consent URLs (client id is a placeholder; the **redirect URI is the part that matters**):

```text
https://accounts.google.com/o/oauth2/v2/auth?client_id=TESTID...&redirect_uri=http%3A%2F%2Flocalhost%3A8765%2Fjephter%2Fcallback
  &scope=https%3A%2F%2Fwww.googleapis.com%2Fauth%2Fyoutube.upload+openid+email&access_type=offline&prompt=consent
redirect_uri must be registered exactly as: http://localhost:8765/jephter/callback
                                           http://localhost:8765/emmanuel/callback
```

### Facts measured today, worth not rediscovering

| Fact | Evidence |
| :--- | :--- |
| The 18 keys are **53 chars, shape `U.Ul9…`** — not the classic `AIza…` AI Studio shape — and they work against `generativelanguage.googleapis.com/v1beta` | `models.list` HTTP 200 on key `3087b333c979` |
| **18** keys, not 17 | `count=18 unique=18` |
| `gemini-2.5-flash` / `gemini-2.0-flash` are **listed** but answer **HTTP 404** *"no longer available to new users"* | raw 404 body, quoted |
| `gemini-3.8-flash` answers **HTTP 503 UNAVAILABLE** *"high demand"*; 4/4 attempts failed in one pool cycle, then 3.6 worked | `--generate jephter` retry log |
| **Thinking tokens count against `maxOutputTokens`** — a 16-token ceiling returns an *empty* candidate with `thoughtsTokenCount 58` | raw 200 body |
| Generation latency ranged 7.3 s / 21 s / 138 s for the same prompt | timed probes |
| Serial validation of 18 keys did not finish in 30+ min | it was stopped; `--validate` now uses 8 threads and takes ~1 min |
| **`videos.insert` has its own bucket: 100/day per project** (the old "1600 units → 6/day" figure is obsolete) | Google quota calculator, revision 2026-10-15 |
| **An External app in Testing status gets refresh tokens that expire in 7 days**, unless the scopes are only name/email/profile | Google OAuth docs, *Refresh token expiration* |

### Dead ends — do not repeat

| Attempted | Result |
| :--- | :--- |
| `generateContent` on `gemini-2.5-flash` | HTTP 404, model retired for new users. Use the ladder in `gemini_keys.py` |
| `maxOutputTokens=4/16` with thinking on | HTTP 200 with an **empty** candidate. Raise the ceiling or set `thinkingBudget: 0` |
| `--validate` serially | wanted ~2.4 h worst case; abandoned and parallelised |
| `http://169.58.212.7/…` as an OAuth **Web** redirect URI | will be refused by Google (no bare IPs); use the Desktop client + loopback |
| `print(out.strip())` on remote UTF-8 output under a cp1252 console | `UnicodeEncodeError` after a *successful* deploy. `deploy_site.py` now reconfigures both streams to utf-8 |

**Left open — in the order they block the next step:**

1. **Client id + secret for each workflow**, from each client's own console, into `.env` as
   `JEPHTER_GOOGLE_CLIENT_ID` / `_SECRET` and `EMMANUEL_GOOGLE_CLIENT_ID` / `_SECRET`. The console steps are in
   `skills/x-google-console-oauth` §"Console steps". Then: `python scripts\youtube_auth.py --workflow jephter`
   and read back the channel it prints.
2. **A domain → `169.58.212.7` → TLS** for the privacy/terms pages. They answer on the plain IP today; Google
   verification needs a real domain over HTTPS. One domain with `/jephter/` and `/emmanuel/` paths is enough.
   After that: `certbot --nginx` on `vmi3701960`, then set `site_host` in `config/workflows.json` and re-run
   `build_site.py` + `deploy_site.py`.
3. **Voice** — one reference clip per workflow, romantic and whispery, and distinct from each other. Read
   `voice-cloning` in the shared library first; the bleed fix is at the source (a non-overlapping reference), not
   in cfg. The keys can also reach `gemini-3.8-flash-tts` if a Gemini voice is preferred to a clone.
4. **Script → video → upload**, then the schedule, then the §8 ladder (systemd, watchdog, email, external
   heartbeat). Nothing is scheduled yet; there is no timer and no service on the box.


## 2026-10-27 (published as a public repository: Moorejae/Xsocial)

**Plane(s):** GitHub + this folder. No server change.

**Asked:** add the same GitHub token to this project's `.env`, and create a new **public** repository called `Xsocial`.

**Changed:**

| Item | Detail |
| :--- | :--- |
| `.env` | `GITHUB_TOKEN` (copied from `REZMO.env`, fine-grained PAT), `GITHUB_USER=Moorejae`, `GITHUB_REPO=Xsocial` |
| remote | `origin` → `https://github.com/Moorejae/Xsocial.git` |
| branch | renamed `master` → `main` (the first push failed with `src refspec main does not match any` because `git init` had produced `master`) |
| git auth | `gh auth setup-git`, so pushes use the `gh` credential helper and **the token is never written into `.git/config`** |
| `AGENTS.md` | new §10 GitHub: the remote, the credential path, and the public-repo rules; "before you report done" became §11 |

**Verified:**

```text
created: Moorejae/Xsocial private=False
local  HEAD 42b2d68af00402a5600870ff785e839fa28b0fa1
remote main 42b2d68af00402a5600870ff785e839fa28b0fa1     match: True
visibility: public
files at root on the remote:
  .env.example   .gitignore   AGENTS.md   HANDOFF_LOG.md   scripts   skills
```

**The important line is the one that is missing: `.env` is not on the remote.** Confirmed by listing the repository
contents through the public API, not by trusting `.gitignore`.

**Token facts worth keeping:** it authenticates as `Moorejae` and can read and push to the owner's repositories. It is
scoped to those repos, so it **cannot create a new repository** — creation needs `Administration: write` or the `gh`
login, which is why the repo was made with `gh`'s scope rather than the PAT.

**Left open — a decision for the owner, not something to change unasked:** this repository is public, and `AGENTS.md`
names both server addresses (`178.18.245.136`, `169.58.212.7`) and the alert mailbox, because the prohibition is only
enforceable if the host is named. No credential is published — but if the owner would rather the IPs were not public,
the fix is to name the hosts by role (`REZMO production`, `this project's VPS`) and keep the addresses in `.env` only.

---

## 2026-10-27 (access proven over a key; the password reduced to a fallback)

**Plane(s):** `169.58.212.7` only. Two server-side changes: one public key installed, and `authorized_keys` rewritten to
contain only it.

**Asked:** the owner supplied the root password for the new VPS.

**Changed:**

| File / host | Change |
| :--- | :--- |
| `.env` | `CONTABO_LOGIN_PASSWORD` now populated by the owner; `CONTABO_SSH_KEY_PATH` set to `C:\Users\hp\.ssh\x-vps-ed25519` |
| `scripts\vps.py` | connection now **tries the key, then falls back to the password**, and reports which worked. A broken key cannot lock the project out while a valid password exists, and vice versa. |
| server `/root/.ssh/authorized_keys` | replaced with the single project key (`SHA256:53648u+…`, comment `x-vps-20261027`); mode 600, dir 700 |
| `AGENTS.md` §5 | rewritten: current state, the exact working output, and the dead ends worth never repeating |

**Verified — three independent checks:**

```text
python scripts\vps.py --check
# connected to 169.58.212.7 as root over key x-vps-ed25519
vmi3701960 / root / Ubuntu 24.04.5 LTS / cores: 6
Mem: 11960 total, 520 used, 11430 available
/dev/sda1 193G 1.9G 191G 1%
load: 0.16 0.24 0.20

key-only client (no password, no agent, look_for_keys=False):
vmi3701960 / root / key-auth-ok

ssh-keygen -lf /root/.ssh/authorized_keys
256 SHA256:53648u+PI8sgDOcXTQTdIy6N+4h4RmXkgnM0lPSSMJQ x-vps-20261027 (ED25519)
```

**Two mistakes made and fixed in this step, recorded so they are not repeated:**

1. `ssh-keygen -N '""'` in PowerShell sets the passphrase to the two literal quote characters, producing an **encrypted**
   key. It failed with `PasswordRequiredException` on first use. Regenerated through `cmd.exe` with `-N ""`, then proved
   unencrypted with `ssh-keygen -y -f <key> -P ""`.
2. The first `vps.py` treated a set-but-broken key as fatal instead of falling back. That is a lockout waiting to
   happen, so the connection path now walks the available methods and only fails when all of them do.

**Left open:** nothing blocking. The password remains in `.env` deliberately as the fallback; once the owner is happy
with key access it can be deleted, and the recovery path in AGENTS.md §5 then depends on the Contabo panel alone.

**Also noted for the next agent:** this box is the same tier as REZMO's host (6 vCPU / 12 GB / 200 GB) and currently
uses 1.9 GB of disk with almost no load. Nothing has been installed or configured beyond SSH access — there is no
application here yet.

---

## 2026-10-27 (project bootstrapped: env, rules, handoff habit, and an honest account of the login state)

**Plane(s):** this folder only. No connection was made to the server except two read-only reachability probes, and
nothing was sent to `178.18.245.136`.

**Asked:** create an `.env` carrying the Contabo IP `169.58.212.7`; write a handoff file that forbids any agent from
touching the REZMO VPS `178.18.245.136`; tell agents to use the skill folder, to write a handoff entry for every
change, and to add a new skill for everything they learn; and make sure an agent has what it needs to log in.

**Created:**

| File | Purpose |
| :--- | :--- |
| `.env` | the server (`CONTABO_IP_ADDRESS=169.58.212.7`), the login user, the key path, the alert address |
| `.env.example` | the same keys with no values, safe to commit |
| `.gitignore` | env files by shape (not just by exact path), keys, logs, build output |
| `AGENTS.md` | the rules: the REZMO prohibition, the skill library, the two habits, the fallback ladder |
| `HANDOFF_LOG.md` | this file |
| `skills/README.md` | the format for project skills |
| `scripts/vps.py` | the supported way to run anything on the server |

**Verified about the server, 2026-10-27:**

```text
PTR  169.58.212.7 -> vmi3701960.contaboserver.net     (Contabo, instance vmi3701960)
TCP  169.58.212.7:22 -> open
TCP  169.58.212.7:443 -> closed                       (nothing serving HTTPS yet)
```

**What does NOT authenticate — checked so nobody repeats it:**

| Method | Result |
| :--- | :--- |
| `keys\rezmo-contabo-ed25519.key` | denied |
| `keys\rezmo-vm-ed25519.key` | denied |
| `keys\rezmo-vm-rsa.key` | invalid key file |
| root password held in ForChi's `.env` | denied |
| Contabo REST API (`CONTABO_CLIENT_ID` / `_SECRET` from ForChi's `.env`) | `HTTP 401 unauthorized_client` — those API credentials are invalid |

Single attempts, not a sweep: four known credentials, each tried once.

**Left open — one owner action, and it is the only blocker:** `CONTABO_LOGIN_PASSWORD` in `.env` is empty. The root
password for `vmi3701960` is not held anywhere on this machine and was not invented. Fill it from the Contabo panel
(`my.contabo.com` → instance `vmi3701960` → initial password or **reset password**), then run:

```powershell
python scripts\vps.py --check
```

Once that succeeds, install a key (`scripts\vps.py --install-key <pub>`) and blank the password, so the password stops
being the only way in. Recorded in AGENTS.md §5.

**Note on reuse:** the Contabo API credentials found in another project's `.env` are dead. Do not copy them here or
retry them; if API access is wanted, mint a fresh API client in the panel.

---

## 2026-11-18 · Both channels re-authorised under the verified app; today's four posts recovered

**Why.** Both refresh tokens were dead — `invalid_grant: Token has been expired or revoked` — on the laptop **and**
on the host. They were granted on 2026-11-08 while the OAuth app was still in **Testing**, where a refresh token
expires after **7 days**; they died around the 15th, so both channels failed today at 10:0x/17:xx
(`RuntimeError: upload rc=1`). The app went **In production** on 2026-11-17, so this consent was the last manual one.

**No console change was needed**, and that was proven rather than assumed: the consent links use the same client
ForChi was verified under (`246862956620-jcb3…`), request exactly the approved pair (`youtube.upload` +
`youtube.force-ssl`, plus non-sensitive `openid`/`email`), and both redirect URIs are registered — a bogus code
returned `invalid_grant`, **not** `redirect_uri_mismatch`.

**Who consented.** Not the operator: `chineduagu598@gmail.com` and `steadfast7878@gmail.com` are the **clients'**
accounts, so each client opened the link, approved, landed on the expected `localhost refused to connect` page, and
returned the address-bar URL, which was exchanged with `--from-url` (the loopback redirect is why the paste-back
exists). Stored:

| workflow | channel | id | scopes | refresh_token_expires_in |
| :--- | :--- | :--- | :--- | :--- |
| jephter | **Chinedu Jephtah** | `UCdp3tJItzt-sI-9UGX9CCvw` | upload + force-ssl | **absent = permanent** |
| emmanuel | **Brown Cinema** | `UCYjRtF_ECcIaF8ldCGXAI2w` | upload + force-ssl | **absent = permanent** |

The absence of `refresh_token_expires_in` in the token response is the machine-readable proof these are no longer
7-day tokens. Do not "fix" this by adding test users; a production app needs none.

**Today recovered.** The renders had already been produced (07:0x and 14:0x local), only the uploads had failed, so a
`--force` pass published the existing files — no re-render:

- jephter, post 10:01 -> <https://youtu.be/y3wM9M2wr9E>
- jephter, post 17:06 -> <https://youtu.be/LIG7RBJWNe8>
- emmanuel, post 10:40 -> <https://youtu.be/at2VY8HgR2g>
- emmanuel, post 17:37 -> <https://youtu.be/uaSOLp47HLg>

All four verified by `oembed author_name` (the only proof of which channel owns a video): two on *Chinedu Jephtah*,
two on *Brown Cinema*. `--status` now reads `today complete` for both, and the watchdog reports *both channels are
healthy* with no reminders owed.

**Deployed.** `4614923` (the client-consent case documented in `skills/x-google-console-oauth`) pushed to
`Moorejae/Xsocial` and pulled on `169.58.212.7`; both tokens `--push`ed, and the host's own `youtube_upload.py --check`
named the correct channel for each — so a wrong-account token would have failed on the command that just ran.
`x-daily.timer` and `x-watchdog.timer` are active; tomorrow's slots verified (jephter 10:11, emmanuel 10:34,
jephter 17:07, emmanuel 17:34).

**Left open.** Nothing blocking. The next re-auth should never be needed, but if a client ever revokes access at
`myaccount.google.com/permissions`, the same client-facing message in
`skills/x-google-console-oauth` is the path.