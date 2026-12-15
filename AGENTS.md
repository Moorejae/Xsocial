# AGENTS.md — read this before you do anything

This is the handoff file for the **X** project. Every agent and every human who works here reads it first. It records
the rules, the verified facts about this project's server, and the two habits this workspace depends on: **a handoff
entry for every change**, and **a skill for everything you learn**.

If you are an agent: read this file top to bottom, then load the skills named in §4, *then* start.

---

## 0. MANDATORY START — no exceptions, no shortcuts

> **This is compulsory for every AI agent, now and in future.** It is not advice and it is not optional. An agent
> that skips it will re-derive a solved problem, retry a recorded dead end, or repeat a mistake that already cost
> this project a working day. The owner made this a standing instruction on 2026-11-01.

Do these three, **in this order, before your first edit or command**:

| # | Read | Minimum |
| :--- | :--- | :--- |
| 1 | **`AGENTS.md`** (this file) | all of it. §1 is a hard prohibition; §8 governs anything unattended |
| 2 | **`HANDOFF_LOG.md`** | the **newest entry first** — the file is newest-first on purpose. Keep going until you reach work you already understand |
| 3 | **`skills/`** | list the folder, then open every skill whose `description` matches the task. Descriptions say *when* to use a skill — decide from that sentence, not the title |

Then, and only then, start. And at the end, before you report done:

- **append a handoff entry** (§6 shape) that names the **skills you actually read** and shows the evidence;
- **write or extend a skill** (§7) for anything you learned that a future agent would otherwise rediscover.

`.github/copilot-instructions.md` repeats this list for editors that load it automatically; it is the same rule.

### Why "compulsory" is literal here

Each of these cost real time, and each is already written down:

| What happened | Where it is recorded |
| :--- | :--- |
| A `403` threw away **two valid refresh tokens**, because a read-back was allowed to fail the save | §12, `skills/x-publishing` |
| A scheduled task **never ran on schedule for seven passes** and wrote nothing anywhere | §8, `skills/x-watchdog` |
| A key file was one `git add` from a **public** repository | §9, `.githooks/pre-commit` |
| A voice was rejected three times before the cause was measured: **pace, not timbre** | §12, `skills/x-voice-personas` |

Skipping the reading does not save time. It spends it again.

---

## 1. THE ONE HARD BOUNDARY

# 🚫 THIS PROJECT LIVES IN `/opt/x` ON A SHARED HOST — TOUCH NOTHING ELSE

Since 2026-12-08 the pipeline runs on the same host as ForChi: **`178.18.245.136`** (Contabo `vmi3576435`). That
machine is **shared**. It carries ForChi (`/opt/forchi`, `/opt/voice`, `/opt/v61`) and, separately, **REZMO** —
another product with its own customers, database, secrets and containers. X is a tenant, not the landlord.

**What is yours:** the tree `/opt/x` and the three units `x-daily`, `x-watchdog`, `x-site`. Nothing else.

**What "not yours" means, precisely:**

- No reading, writing or listing `/opt/rezmo-api`, `/opt/rezmo-data`, `/opt/rezmo`, `/opt/rezmo-mail`,
  `/opt/rezmo-images`, `/opt/forchi`, `/opt/voice`, `/opt/v61`, or any `rezmo-*` container.
- No `docker` commands on that host at all — the containers are REZMO's.
- No service changes outside `x-daily`, `x-watchdog` and `x-site`.
- No editing the shared edge: `/opt/forchi-stack/edge/zz-forchi.conf` and everything under
  `/opt/rezmo-api/app/deploy/ingress/` belong to the other products.
- No changes to DNS for `rezmo.online`, `www.rezmo.online`, `origin.rezmo.online` or `forchi.myzelva.com`.
- No reuse of another product's credential, and no putting this project's credentials into their trees.

A read is still a connection, and a connection shows up in someone else's logs. "Just to look" is not a reason.

If a task appears to need anything outside `/opt/x`, **stop and ask the owner**. Do not find a workaround.

### Also out of scope

| Host | Status |
| :--- | :--- |
| `169.58.212.7` | **Removed by the owner on 2026-12-08; TCP 22 refused when checked.** The old X VPS. Nothing may target it, and any doc or path that still names it is stale |
| `217.77.1.187` | Old ForChi box, retired 2026-10-27. Not a target. |
| `178.18.245.136` | **This project's host — `/opt/x` only.** Shared; see the boundary above |

---

## 2. What this project is

| | |
| :--- | :--- |
| Code folder (here) | `C:\Users\hp\Downloads\X` — the repo, config, docs and scripts. **No media, no renders.** |
| **Pipeline host** | **`178.18.245.136` → `/opt/x`** — this is where the two channels produce and post. systemd timers, not Windows Task Scheduler. See §2b |
| Server | `178.18.245.136` — Contabo `vmi3576435`, Ubuntu 24.04.5 LTS, 6 vCPU / 12 GB / 193 GB, shared with ForChi and REZMO |
| Access | SSH port 22 as `root` with `C:\Users\hp\.ssh\vmi3576435-ed25519`. The units run as the unprivileged user **`x`**; root is for deployment only. See §5 |
| Secrets | `.env` in this folder (git-ignored) **and a copy at `/opt/x/.env`** (mode 600, owned by `x`), because the host runs it. Template in `.env.example` |
| Media libraries | **on both machines**, deliberately. `/opt/x/jephtah` + `/opt/x/emmanuel` is what renders; `C:\Users\hp\Downloads\X\jephtah` + `emmanuel` is the owner's working copy, where clips are added and labelled. Keep them in step with `python scripts\sync_media.py` |

Verified on 2026-12-08: `ffmpeg 6.1.1` present with the `subtitles`, `drawtext`, `zoompan`, `amix` and `alimiter`
filters; Python 3.12.3; 160 GB free; `/opt/x` owned by `x`; both channels' sealed tokens refresh and name the right
channel.

### 2b. The pipeline runs on the host, because a laptop sleeps

Measured 2026-11-03: this laptop entered sleep at **01:50:40** and returned at **11:34:35**, so the 07:00 produce
and both 10:xx posts did not exist. Nothing was broken; the machine was asleep. `-WakeToRun` helps a *sleeping*
machine but not a closed lid, and it makes the business depend on one person's laptop staying awake.

So the whole pipeline moved to a server, which is always on. On 2026-12-08 the dedicated VPS was removed and it
moved to the shared host, in a tree of its own:

| | |
| :--- | :--- |
| Repo | `/opt/x` — a clone of `Moorejae/Xsocial`, owned by user `x` |
| Python | `/opt/x/.venv` (cryptography, fonttools, numpy, pillow). ffmpeg is the distro's, 6.1.1 |
| Schedule | `x-daily.timer` every 15 min → `scripts/x_daily.sh`; `x-watchdog.timer` every 30 min → `scripts/x_watchdog.sh` |
| Logs | `/opt/x/out/scheduler.log`, `out/watchdog.log`, `out/tests.log` |
| State | `/opt/x/out/publish_ledger.json`, `out/schedule_state.json` — **the host copy is the only truth** |
| Media | on **both** machines. The host renders from its own copy; the laptop copy is where clips are added and labelled |

**Adding clips is two steps, not one.** Drop them in `jephtah/` or `emmanuel/` here, label them
(`python scripts\label_emotions.py --workflow <wf>`), then send them up — the renderer reads the host copy,
so an un-synced clip is a clip that never appears in a video:

```powershell
python scripts\sync_media.py --dry-run      # what would be sent
python scripts\sync_media.py                # send clips + the label manifests
python scripts\sync_media.py --verify       # exit 1 if the two sides differ
```

`sync_media.py` compares name + size and transfers only the difference, and it compares the label manifests
**normalised for line endings** — Windows checks out CRLF and Linux LF, so a byte-size comparison would push
four unchanged files on every run.

**The laptop's tasks are `Disabled` on purpose.** Two machines with two ledgers would double-post, and the
ledger is per-machine. Do not re-enable `X daily publish` / `X watchdog` on Windows unless the host's timers are
disabled first.

```powershell
python scripts\vps.py "systemctl list-timers 'x-*' --no-pager"
python scripts\vps.py "tail -20 /opt/x/out/scheduler.log"
python scripts\vps.py "systemctl start x-daily.service; journalctl -u x-daily -n 20 --no-pager --output=cat"
```

`vps.py` takes the host from `CONTABO_IP_ADDRESS` and the tree from `REMOTE_ROOT` in `.env`, so no command in this
project needs an IP or a path typed by hand.

---

## 3. How to reach the server

```powershell
# On this workstation `ssh` on PATH is a 0-byte file that exits 0 and prints nothing.
# ALWAYS use the real binary, by full path.
$ssh = 'C:\Windows\System32\OpenSSH\ssh.exe'
$key = "$env:USERPROFILE\.ssh\vmi3576435-ed25519"

& $ssh -i $key -o StrictHostKeyChecking=accept-new root@178.18.245.136 "hostname; id -un; uptime"

# The supported way in, and the one that reads the host and tree from .env:
python scripts\vps.py --check
python scripts\vps.py "systemctl status x-daily.service --no-pager | head -20"
```

`scripts\vps.py` reads `.env`, connects, **writes the command to a file on the server and runs that file**, then
prints stdout, stderr and the exit code. That indirection is deliberate: it removes every quoting layer between
PowerShell, SSH and the remote shell, which is where `$`, backticks and `&&` get silently mangled.

| Command | What it does |
| :--- | :--- |
| `python scripts\vps.py --check` | connects and prints `hostname`, `id -un`, OS, `nproc`, memory, disk |
| `python scripts\vps.py "<command>"` | runs a command or a whole script body |
| `python scripts\vps.py --file <local.sh>` | uploads a local script and runs it |
| `python scripts\vps.py --put <local> <remote>` | copies a file up |
| `python scripts\vps.py --install-key <pubkey>` | appends a public key to `root`'s `authorized_keys` |

**Root is for deployment; the pipeline is not root.** `x-daily`, `x-watchdog` and `x-site` all run as user `x`
with `ProtectSystem=strict` and `ReadWritePaths=/opt/x`. Anything you run by hand as `x` must be wrapped, or git
will refuse the tree as "dubious ownership":

```powershell
python scripts\vps.py "runuser -u x -- git -C /opt/x log --oneline -1"
```

### Verification that it actually ran

**Exit code 0 proves nothing on this machine.** Always make the remote command print its own proof:

```bash
hostname; id -un; date -Is
```

If those lines do not come back, the command did not run, whatever the exit status said.

---

## 4. Use the skill folder

A skill library already exists and it encodes hard-won operational knowledge. **Load the relevant skill before you
start, instead of rediscovering it.** Canonical location:

```
C:\Users\hp\Downloads\REZMO-FRONTEND-DESIGN-SPEC\.github\skills\
```

| Load this skill | When |
| :--- | :--- |
| **`contabo-vps`** | **Any time you touch this server.** The three meanings of "log in to Contabo", the paramiko pattern, the 0-byte `ssh` trap, which jobs need the panel instead of SSH. |
| **`build-fallbacks`** | **Before shipping anything that runs unattended.** Independence, retry, restart, escalation, dead-man. See §8. |
| `cloudflare-zone` | DNS, zone settings, certificates, or any `403`/`9101`-family error. Which of the four credentials works, and the error codes that tell you why a call failed. |
| `voice-pipeline`, `voice-cloning` | Text-to-speech work, F5-TTS, cloned voices, transcription. |
| `video-pipeline` | Shorts or long-form video production, ffmpeg assembly, uploads. |
| `social-scheduling` | Posting schedules, timezones, per-platform tokens, double-post risk. |
| `rezmo-*` | Only if the owner explicitly points you at REZMO. Never by default. |

**Skills are read at the start of a task, not guessed at.** If a skill contradicts something you believe, the skill
wins until the owner says otherwise — every one of them was written from a measured failure.

### Project-local skills

Skills learned *in this project* go in `X\skills\<name>\SKILL.md`, same format as the library. See
[X\skills\README.md](skills/README.md).

| Load this project skill | When |
| :--- | :--- |
| **`x-vps-access`** | Reaching `178.18.245.136` — the key, the `ssh`-on-PATH trap, and why the pipeline runs as `x` |
| **`x-gemini-key-pool`** | Anything touching Gemini keys or script writing: a failed generation, a 404/503/429, adding or rebalancing keys, or printing a config value. |
| **`x-google-console-oauth`** | Creating or fixing a client's OAuth client, consent-screen rejection, uploads that die after a week, or moving the privacy/terms pages to a real domain. |
| **`x-watchdog`** | A video did not appear, "is the schedule still alive", adding an alert or heartbeat, or any Windows task that "just does not run". |
| **`x-video-pipeline`** | Producing a short for either channel; a render with no audio, no captions, the wrong font or the wrong length; a song or clip that keeps recurring. |
| **`x-voice-personas`** | A video that sounds wrong, fast, loud or not whispery; choosing a voice; keeping the two channels' voices distinct; TTS mime or 429 problems. |
| **`x-test-video`** | The owner asks for a video, a test video, a sample or a re-render. It carries the delivery convention — `--deliver` puts the file and its report in `C:\Users\hp\Downloads`. |
| **`x-forchi-bridge`** | Anything that reaches into `C:\Users\hp\forchi`: its voice backend, its writing formats, its emotion labels. Read before touching that project from here. |
| **`x-vps-deploy`** | The pipeline runs on `178.18.245.136:/opt/x` now: redeploying after a code change, running a pass by hand, what git cannot carry, and the ordering that stops two machines double-posting. |
| **`x-host-move`** | Moving the pipeline to another machine, or rebuilding a host that was deleted: the order that avoids a double post, the YouTube call that proves an empty ledger is safe, and the traps measured on 2026-12-08. |
| **`x-publishing`** | Publishing to YouTube: the one client with three channels, the consent step, the double-post ledger, quota, and how to schedule the daily run. |
| **`x-build-from-scratch`** | "How is this built", a new channel, a new host, a rebuild, or the acceptance sweep that proves it will post tomorrow unattended. It is the **order and the gates**; the area skills above hold the detail. |

---

## 5. Getting in — current state, verified

**Status 2026-12-08: access works over a key, as `root`, for deployment. No password is held here.**

| | |
| :--- | :--- |
| Host | `178.18.245.136` = `vmi3576435` (Contabo), Ubuntu 24.04.5, 6 vCPU / 12 GB / 193 GB |
| Primary credential | **`CONTABO_SSH_KEY_PATH`** → `C:\Users\hp\.ssh\vmi3576435-ed25519` (ED25519, unencrypted) |
| Fallback | none. `CONTABO_LOGIN_PASSWORD` is **empty on purpose**: the only password this project ever held was the deleted VPS's |
| Server-side | the key is accepted for `root`; the pipeline itself runs as user **`x`**, and the SSH login is not `x` |
| Shares the host with | ForChi (`/opt/forchi`, `/opt/voice`, `/opt/v61`) and REZMO. See §1 |

```powershell
cd C:\Users\hp\Downloads\X
python scripts\vps.py --check      # prints hostname, OS, cores, memory, disk, load
```

Verified output, so you know what "working" looks like:

```text
# connected to 178.18.245.136 as root over key vmi3576435-ed25519
vmi3576435 / root / Ubuntu 24.04.5 LTS / cores: 6
```

`vps.py` tries the key first and falls back to the password only if one is set, reporting which it used.

### If you cannot get in

1. `python scripts\vps.py --check` and read the last line: it names the methods it tried and the last error.
2. If the key was removed from the server, re-install it from the Contabo panel (rescue mode or a console session) —
   there is no password fallback to re-arm it with.
3. If SSH itself is refused, the host is down: Contabo panel → `vmi3576435` → **rescue mode** or a restart. Remember
   other products live there; a restart is not a private action.

### Dead ends — do not repeat these

| Attempted | Result |
| :--- | :--- |
| `C:\Users\hp\.ssh\x-vps-ed25519` against the new host | refused — that key belonged to the deleted VPS and was not installed here |
| `C:\Users\hp\.ssh\id_ed25519` against `root@178.18.245.136` | refused |
| `keys\rezmo-contabo-ed25519.key` (a REZMO key) | never try it. Different product; it must not be copied here |
| the root password held in ForChi's `.env` | that value is empty, and was the old ForChi box's anyway |

### Traps that cost time here

- **`ssh` on PATH is a 0-byte file that exits 0 and prints nothing.** Use
  `C:\Windows\System32\OpenSSH\ssh.exe` by full path, always.
- **Generating a key in PowerShell:** `ssh-keygen -N '""'` writes the literal characters `""` as the passphrase, which
  produces an *encrypted* key that then fails unattended with `PasswordRequiredException`. Generate it through
  `cmd.exe` with `-N ""`, and check it immediately with `ssh-keygen -y -f <key> -P ""` — an unencrypted key prints its
  public half instead of prompting.
- **`git` as root in an `x`-owned tree** prints *"detected dubious ownership"*. Use `runuser -u x -- git -C /opt/x …`;
  do not add the tree to root's `safe.directory`, which only hides the ownership mistake.

---

## 6. The handoff habit — a file for every change

**Every change gets a handoff entry. No exceptions, no matter how small.** The failure this prevents is an agent
re-deriving something that was already established, or re-introducing something already fixed.

Append to [HANDOFF_LOG.md](HANDOFF_LOG.md), newest entry at the top, using this shape:

```markdown
## YYYY-MM-DD (one line naming the change)

**Skills loaded:** which `skills/<name>/SKILL.md` files you actually read for this work, and what each one
changed about your approach. "None — and why" is a valid answer; leaving it out is not.

**Plane(s):** which machine(s) and which part of the system.

**Asked:** what the owner requested, in their words if possible.

**Changed:** what you changed, file by file, with the reason.

**Verified:** the evidence. A command and its output, a URL and its status code, a test count.
"Looks right" is not evidence.

**Left open:** anything you did not finish, and the next step. Say "nothing" if nothing.
```

Rules for the log:

- **Newest first.** The next agent reads the top.
- **`Skills loaded:` is required.** It is the only visible proof that §0 happened, and it tells the next agent which
  skill to trust for this area. A change made without reading any skill is fine — an entry that does not say so is not.
- **Evidence, not assurance.** Paste the check you ran and what it returned.
- **Record the dead ends.** "Tried X, it failed with Y, do not repeat" is the most valuable line in a handoff.
- **Never a credential value.** Name the setting; never paste its contents.

---

## 7. The skill habit — a file for everything you learn

When you work something out that a future agent would otherwise have to rediscover, **write it down as a skill.**
Not a note, not a comment in a chat: a skill file.

**Both halves are compulsory for an agent working here:** *read* the folder at the start (§0), *write to* it before
you finish. The library is the project's memory of causes; an agent that only reads keeps it current, and an agent
that only writes leaves it incomplete. The owner's instruction on 2026-11-01 was that this applies to **every agent,
now and later**, and that the value extends beyond this project — these skills are reused on other work.

- Project-specific → `X\skills\<kebab-name>\SKILL.md`
- Useful to every project on this machine → also copy into the canonical library (ask the owner first, because that
  library is versioned in another repository)

Use the existing format: YAML frontmatter with `name` (must equal the folder name) and a `description` that says what
the skill contains **and when to use it**, then short sections with tables and commands. Open with the "when to use"
block so a reader can decide in five seconds.

Good candidates, from work already done in this workspace: a VPS bootstrap recipe, an unusual API's auth dance, a
failure mode that cost an hour, a deploy sequence with a trap in it.

Do **not** write a skill for something already covered — extend the existing one instead.

---

## 8. Build fallbacks, always

Nothing you ship may depend on another thing running, and nothing may fail silently. The short version:

| Rung | Requirement |
| :--- | :--- |
| **L0 retry** | transient errors retried, bounded, with backoff. Only if the operation is idempotent — a retried upload that has no ledger claim publishes twice. |
| **L1 supervise** | systemd `Restart=always` + `StartLimitBurst` so a crash-loop is visible instead of infinite. |
| **L2 detect** | a watchdog that notices a dead unit or a stuck job. |
| **L3 escalate** | when restarts are exhausted, email **`aguswigad@gmail.com`** (`.env` → `ALERT_EMAIL`) with WHAT / WHY / TRIED / ACTION. It is the mailbox ForChi already uses, so re-authorisation and failure notices land in one place the owner actually reads — a deliberate choice while this is still a testing app, not a permanent address |
| **L4 dead-man** | a heartbeat checked from **outside** the machine, so silence alerts. Errors produce logs; absence produces nothing. |

Full detail: `build-fallbacks` in the skill library. A fallback that has never been observed firing is a hope, not a
fallback — test it.

**This is no longer theory on this project** (2026-11-01). The ladder is built and both mail paths have been
observed arriving:

| Rung | Implementation | Check it |
| :--- | :--- | :--- |
| L0 | 3 attempts per slot, 10 then 25 min, only where a retry is safe (the upload ledger claims first) | `x_scheduler.py --status` |
| L1 | **host systemd timers** — `x-daily.timer` every 15 min, `x-watchdog.timer` every 30 min, `Persistent=true` so a pass missed while the box was down runs on return | `python scripts\vps.py "systemctl list-timers 'x-*' --no-pager"` |
| L2 | `scripts/x_watchdog.py` — log freshness, overdue slots, granted scope, nothing-posted-today | `python scripts\x_watchdog.py --dry-run` |
| L3 | SMTP → `ALERT_EMAIL`, WHAT / WHY / TRIED / ACTION | `python scripts\x_watchdog.py --test-mail` |
| L4 | daily heartbeat after 19:00; `out\.heartbeat` holds the last date it sent | `Get-Content out\.heartbeat` |
| **L5 gate** | `scripts/x_daily.sh` runs `tests/run_tests.py` first and **skips the pass** if any test fails, writing `TESTS FAILED` into the log the watchdog reads | `python scripts\vps.py "systemctl start x-daily.service"` |

**Why the pipeline left the laptop.** On 2026-11-03 both channels stopped: `HTTP 503` was not in the transient
set, so one fast pass over the model ladder raised `PoolExhausted` and the scheduler spent all three of a slot's
attempts on a condition that clears itself in minutes. The same day, `Get-WinEvent` showed this laptop asleep
from **01:50:40 to 11:34:35**, so the morning slots never existed at all. Both faults point the same way: an
always-on host and a fallback that is exercised. The pipeline now runs on the shared host under systemd, and the
tests run inside the workflow on every pass, because a fallback nobody exercises is a hope.

**The rule that came out of it: a transient condition must not consume a hard retry.** "The provider is busy" and
"the pipeline is broken" need opposite responses. `x_render.py` exits **75** for the first and **1** for the
second; `x_scheduler.py` retries a 75 in 4 minutes without spending an attempt, and reports a 1 as a failure.

**Why the timer was invisible** — and the reason L2 exists: a Windows task inherits
`DisallowStartIfOnBatteries = True`, so on a laptop it is skipped with no error, no log and no counter anyone
reads. That happened here for **seven consecutive passes** before anyone noticed, and again on 2026-11-03 when the
machine simply slept for ten hours. A job whose output is not redirected to a file is untraceable for the same
reason: `scripts/x_daily.sh` and `scripts/x_watchdog.sh` exist purely to redirect. Both histories are why the
schedule is on the host now (§2b) — a desktop-class failure mode removed rather than mitigated.

---

## 9. Credentials and safety

- **Never print a value** from `.env`, not even a prefix, not even "to confirm". Print a derived fact: set/unset,
  length, shape, hash.
- `node C:\Users\hp\Downloads\REZMO-FRONTEND-DESIGN-SPEC\scripts\env-shape.mjs <file>` lists settings by name with
  length and shape, and reports duplicates. It never prints a value.
- **Never commit `.env`.** `.gitignore` covers it and copies of it by shape.
- Do not copy another project's key onto this host, and do not copy this host's credential into another project.
- **`/opt/x/.env` carries six mail settings copied from ForChi's env** (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`,
  `SMTP_PASS`, `EMAIL_FROM`, `EMAIL_TO`). They are there because user `x` cannot read `/opt/forchi/.env`, and without
  them the L3 escalation and the day-4 reminders cannot send at all. They are the *same* mailbox, not a new one, and
  they live only in that mode-600 file — never in this repo, never in a transcript.
- The unprivileged user `x` owns `/opt/x`, `.env`, `secrets/` and the key file it was given. Root's SSH key is for
  deployment; do not make the pipeline depend on it.
- Destructive commands (`rm -rf`, `dd`, `mkfs`, `apt purge`, a database drop) need the owner's explicit go-ahead in
  the current conversation. "It looked safe" is not one.
- If a value ever does reach a transcript, **say so immediately**, name which value and how much of it, and ask for it
  to be rotated.

---

## 10. GitHub

| | |
| :--- | :--- |
| Remote | `origin` → `https://github.com/Moorejae/Xsocial.git` — **public** |
| Owner | `Moorejae` |
| Token | `GITHUB_TOKEN` in `.env` — fine-grained PAT. Never commit it, never print it. |
| Git auth | the **`gh` CLI credential helper** (`gh auth setup-git`), so the token is never written into `.git/config` |
| Branch | `main` |

```powershell
git add -A
git commit -m "..."
git push origin main
```

### This repository is PUBLIC

Anything committed here is world-readable and effectively permanent — deleting a commit does not un-publish it, because
forks, caches and crawlers keep copies. So:

- **Never commit `.env`, keys, tokens, or anything derived from them.** `.gitignore` covers env files by shape.
- **Never commit customer data, personal data, or logs that contain either.**
- If you need to store a secret for a workflow, use the GitHub Actions secret store, not a file.
- Before the first commit of any new file, ask: *would I be comfortable if a stranger read this?*

### Creating another repository

The owner's fine-grained PAT can push to repositories it is scoped to. Creating a **new** repository needs
`Administration: write` on the token, which a repo-scoped PAT does not have — so use the `gh` CLI, whose login carries
the `repo` scope:

```powershell
gh repo create <name> --public --description "..."
git remote add origin https://github.com/Moorejae/<name>.git
git push -u origin main
```

Via the API instead: `POST https://api.github.com/user/repos` with `{"name": "...", "private": false}`. If that answers
`403`/`404`, it is the token's scope, not the payload — the error message says "Resource not accessible" rather than
anything about permissions.

---

## 11. Before you report done

- [ ] You read `AGENTS.md`, the top of `HANDOFF_LOG.md`, and the skills that matched the task (§0).
- [ ] The thing runs, and you have the command output that proves it.
- [ ] You re-ran the check after your last change, not before it.
- [ ] Unrelated behaviour is unchanged.
- [ ] `HANDOFF_LOG.md` has an entry with evidence **and a `Skills loaded:` line**.
- [ ] Any new knowledge is a skill (written or extended), not just a paragraph in the handoff.
- [ ] No credential appears anywhere in the transcript or the repository.
- [ ] `git config core.hooksPath` returns `.githooks`, so the pre-commit guard is armed in this clone.
- [ ] Nothing outside `/opt/x` and the three X units was touched on `178.18.245.136`.

---

## 12. The product: two independent shorts workflows

Two clients, two YouTube channels, one pipeline each. They are named after the channels: **jephter** and
**emmanuel**. Everything below exists to keep them independent, because the owner's requirement is that one
channel's trouble never becomes the other's.

### The independence contract

| Resource | Rule |
| :--- | :--- |
| Google Cloud project | **one per client.** Quota is per project, so a shared project couples the two workflows |
| OAuth client + refresh token | one per client, obtained in that client's own console |
| Gemini keys | 9 / 9, disjoint (`config/gemini-pools.json`). A key is never in both pools |
| Voice persona | **Leda on all three** (jephter, emmanuel, ForChi Shorts). The channels differ by **cue**, not voice: jephter whispers (-22.8 dB), emmanuel reads clear and warm (-17.6 dB). `Umbriel` is the closest distinct voice if they ever need to diverge |
| Media (videos, music) | separate folders per workflow, and separate labels |
| Script shape | jephter **confesses** (first person, absent "you", claim → contradiction → turn → quiet want). emmanuel **instructs** (imperative, concrete commands, → a named standard). Neither describes a physical scene: they talk, they do not stage |
| Song used | separate libraries; the same track never repeats within 3 videos, and the excerpt starts somewhere different every time |
| Schedule | separate: **produce 07:00 / 14:00, post 10:00 / 17:00** Africa/Lagos, 2 videos/day each, with per-channel jitter so the two never post in the same minute |
| Re-authorisation mail | goes to the **operator's own inbox** — `reminder_email` in `config/workflows.json` (agumoorewe@gmail.com), the same address ForChi's `EMAIL_TO` uses — on **day 4 and day 5** of the refresh token's 7-day life, never before 09:00, one mail per channel. `channel_email` is the client's address and is **not** used for reminders. See `x-watchdog` |
| OAuth app status | **Testing, by the owner's decision** (2026-11-01), deliberately, for both X channels and for ForChi. So the 7-day token cliff is the standing policy: re-auth mails on day 4/5 are the mechanism, not a stopgap |

### The video brief, as the owner set it

Romance and couple-focused scripts for both channels; **each video at most 50 seconds**; each workflow uses its own
videos and its own songs; scenes are cut ForChi-style (hard cuts every ~2.6-4.8 s, never a crossfade); songs are
labelled and edited to length rather than chopped up, but **the excerpt starts somewhere different in every video so
no two videos sound the same**; captions in REZMO's own typeface (Jost) and **bold**; the Gemini keys use the same
waterfall as ForChi (a key that is refused or out of quota is demoted, and the next one is tried).

### What exists, and what runs it

| Path | Purpose | Command |
| :--- | :--- | :--- |
| `config/workflows.json` | brand, channel, contact, persona, **video/voice/caption/music settings**. No secrets | — |
| `config/gemini-pools.json` | which **key ids** belong to which workflow. No values | — |
| `config/scenes/<wf>.json` | the measured + vision-labelled clip manifest, now also carrying `emotion` and `weather` | `python scripts\label_emotions.py --workflow <wf>` |
| `config/scenes/<wf>-labels.md` | the human-readable clip → emotion → weather table | `python scripts\label_emotions.py --workflow <wf> --table` |
| `scripts/label_emotions.py` | emotion (`happy sad excited angry calm love fear surprise`) + weather labels; also labels ForChi's pool with `--forchi` | `python scripts\label_emotions.py --workflow jephter` |
| `scripts/forchi_proof.py` | runs ForChi's chain in an X writing format and delivers the mp4 to Downloads | `python scripts\forchi_proof.py --format both` |
| `scripts/youtube_upload.py` | resumable upload, ledger-guarded, private by default | `python scripts\youtube_upload.py --workflow jephter --check` |
| `scripts/x_publish.py` | one-shot publish of what exists: render if missing, upload once, never twice | `python scripts\x_publish.py --workflow both` |
| `scripts/x_scheduler.py` | the daily schedule: produce 07:00/14:00, post 10:00/17:00 with per-channel jitter, 2/day each | `python scripts\x_scheduler.py --verify` |
| `scripts/x_daily.cmd` | **disabled legacy.** The Windows entry point, kept for reference only — the host runs `x_daily.sh` now | — |
| `scripts/x_daily.sh` | what `x-daily.timer` runs: tests first, then one `--once --privacy public` pass | `python scripts\vps.py "tail -20 /opt/x/out/scheduler.log"` |
| `scripts/x_watchdog.sh` | what `x-watchdog.timer` runs: the watchdog, appended to `out/watchdog.log` | `python scripts\vps.py "tail -20 /opt/x/out/watchdog.log"` |
| `tests/run_tests.py` | the offline test suite, no dependencies. Run on every scheduled pass; a failure blocks publishing | `python tests\run_tests.py` |
| `scripts/x_watchdog.py` | L2/L3/L4: log freshness, overdue slots, credential scope, a WHAT/WHY/TRIED/ACTION email, and a daily heartbeat | `python scripts\x_watchdog.py --dry-run` |
| `scripts/x_watchdog.cmd` | what the watchdog task runs, so a watchdog failure is also logged | `Get-Content out\watchdog.log -Tail 5` |
| `config/songs/<wf>.json` | the measured song manifest | same command |
| `scripts/gemini_keys.py` | key split, rotation, model ladder, TTS, validation | `python scripts\gemini_keys.py --audit` |
| `scripts/x_media.py` | label clips and songs; `--vision` adds subject/baked-text | `python scripts\x_media.py --label jephter` |
| `scripts/x_script.py` | romance script writer + the ending guard | `python scripts\x_script.py --workflow jephter` |
| `scripts/x_voice.py` | TTS narration, one wav per line, audition mode | `python scripts\x_voice.py --workflow jephter --audition` |
| `scripts/x_render.py` | cut plan, song window, captions, assembly | `python scripts\x_render.py --workflow jephter` |
| `scripts/x_ffmpeg.py` | shared ffmpeg plumbing (peak gain, never `loudnorm`) | — |
| `scripts/make_fonts.py` | Jost Bold from REZMO's own variable font | `python scripts\make_fonts.py` |
| `scripts/make_assets.py` | the caption scrim | `python scripts\make_assets.py` |
| `scripts/bootstrap_vps.py` | ffmpeg filters + the brand fonts on the host, then verify | `python scripts\bootstrap_vps.py` |
| `scripts/youtube_auth.py` | loopback consent → refresh token → `secrets/youtube/<workflow>.json` | `python scripts\youtube_auth.py --workflow jephter` |
| `scripts/build_site.py` / `deploy_site.py` | the privacy/terms pages Google requires | `python scripts\build_site.py` |
| `jephtah/`, `emmanuel/` | the owner's clip and song libraries — **a copy on the laptop and the copy the host renders from**; keep them in step with `scripts\sync_media.py` | `python scripts\sync_media.py --verify` |
| `scripts/sync_media.py` | push new clips and the label manifests to the host; `--dry-run`, `--verify` | `python scripts\sync_media.py --dry-run` |
| `out/<workflow>/` | renders, reports, voice cache, usage ledger (git-ignored) | — |

Load `x-gemini-key-pool` before touching keys, `x-google-console-oauth` before touching a console,
`x-video-pipeline` before touching a render, and `x-voice-personas` before touching a voice.

### One command, per channel

```powershell
python scripts\x_render.py --workflow jephter  --deliver   # script -> voice -> cuts -> song -> mp4
python scripts\x_render.py --workflow emmanuel --deliver
```

`--deliver` copies the result to `C:\Users\hp\Downloads\<channel>_<stamp>_<seconds>s.mp4` **with its report beside
it** — that is the deliverable, and it is the owner's convention. Each build also writes `out/<workflow>/<name>.json`
(phrases, per-line durations, every clip with its mood/subject/letterbox rect, the song and its offset, levels,
`under_cap`). The sidecar is the evidence; read it, and look at a frame, because a file that exists is not a file
that is right.

### Two facts that decide the console setup

- **`videos.insert` has its own quota bucket: 100 calls per project per day** (Google quota calculator,
  revision 2026-10-15). Two projects therefore allow 200 uploads a day in total, and that is a ceiling worth
  knowing before a schedule is written.
- **An OAuth app left in Testing status issues refresh tokens that expire in 7 days**, unless the only scopes are
  name/email/profile. `youtube.upload` is not exempt. Publish the app, or the pipeline stops working next week.

### Guards, and the one command a fresh clone needs

```powershell
git config core.hooksPath .githooks          # per clone: the pre-commit guard is inert until this runs
python scripts\gemini_keys.py --audit        # 9/9, disjoint, balanced, nothing unowned. No network.
python scripts\youtube_auth.py --selftest    # encryption at rest actually seals. No network.
```

The refresh token and client secret are sealed with AES-GCM under a key from `X_SECRET_KEY` in `.env` (falling
back to `secrets/master.key`), because the privacy policy served to Google states that the token is encrypted at
rest. If that ever stops being true, the page text has to change in the same commit.

### Still open

- A **public URL** for the privacy/terms pages. They are built, deployed to `/opt/x/site` and served on
  `127.0.0.1:8082` by `x-site.service`, which is enough to review through an SSH tunnel but not enough for Google
  verification. The shared host's only public 443 listener belongs to another product, so exposing them needs the
  owner's decision on a hostname and a place in the shared edge — not a file this project may edit.
- **Watching the scheduled run.** The uploader and the schedule both work now — two public posts on
  2026-11-01 — but nothing reads `out\scheduler.log`, so a run that simply stops happening is still silent.
  That is exactly how seven passes were lost to `DisallowStartIfOnBatteries`. The L2 watchdog and the L3 email
  from §8 are the next rung.
- **Scheduling and the L1–L4 rungs** from §8: systemd supervision, a watchdog, an email on exhaustion, and an
  external heartbeat. The watchdog, the email and the heartbeat exist on this workstation (see §8); what is still
  missing is the check from **outside** the machine.
- **Voice cloning.** Both channels are on Gemini TTS today. A real clone per workflow (F5-TTS, as ForChi uses) needs
  one reference clip per workflow; `x_voice.synthesize_phrase` is the seam.
- **TTS quota** is the tightest limit in the pipeline. It ran out mid-build on 2026-10-28; see `x-voice-personas`.

