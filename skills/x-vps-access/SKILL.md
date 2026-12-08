---
name: x-vps-access
description: 'Reach the host this project now runs on (178.18.245.136, Contabo vmi3576435) from Windows: the one key that works, the fact that it is a SHARED host where X owns only /opt/x, the vps.py runner that removes every quoting layer, why the pipeline runs as user x rather than root, and the traps that cost time (the 0-byte ssh on PATH, ssh-keygen turning -N "" into a literal passphrase, git "dubious ownership" in an x-owned tree). Use when you need to run anything on that server, when a connection is refused, or when a new agent needs to know how to get in without touching another product.'
---

# Getting in — a shared host, and only our corner of it

`178.18.245.136` is **shared**. ForChi (`/opt/forchi`, `/opt/voice`, `/opt/v61`), REZMO (`/opt/rezmo*` and every
container) and this project (`/opt/x`) are tenants on one machine. There is exactly one public `443`, and it belongs
to REZMO's ingress. Log in as root to deploy, act only inside `/opt/x`, and read [AGENTS.md](../../AGENTS.md) §1 first.

## When to use

- You need to run a command, copy a file, or restart an `x-*` unit on that host.
- A connection is refused and you need to know whether it is the credential, the key, or the network.
- You are a new agent and need the way in before you can do anything.

## The host

| | |
| :--- | :--- |
| Address | `178.18.245.136` |
| Contabo instance | `vmi3576435`, Ubuntu 24.04.5 LTS, 6 vCPU / 12 GB / 193 GB |
| Login | `root`, port 22, key only |
| Pipeline user | **`x`** — `x-daily`, `x-watchdog` and `x-site` all run as it |
| What we own | `/opt/x` and those three units. Nothing else |
| What we must not touch | `/opt/forchi`, `/opt/voice`, `/opt/v61`, `/opt/rezmo*`, any `rezmo-*` container, `docker`, the shared edge config |
| Old host | `169.58.212.7` — **removed 2026-12-08**. Not a target, not a fallback |

## The supported way in

```powershell
cd C:\Users\hp\Downloads\X
python scripts\vps.py --check
python scripts\vps.py "systemctl list-timers 'x-*' --no-pager"
python scripts\vps.py "runuser -u x -- git -C /opt/x log --oneline -1"
python scripts\vps.py --file deploy.sh
python scripts\vps.py --put local.txt /opt/x/local.txt
```

`vps.py` reads `.env` (`CONTABO_IP_ADDRESS`, `REMOTE_ROOT=/opt/x`), connects, **writes your command to a file on the
server and runs that file**, then prints stdout, stderr and `__EXIT__=<code>`, and deletes the file. The indirection
is the point: it removes every quoting layer between PowerShell, SSH and bash, which is where `$`, backticks, quotes
and `&&` get silently mangled.

## The credential

| | |
| :--- | :--- |
| **Key** | `CONTABO_SSH_KEY_PATH` -> `C:\Users\hp\.ssh\vmi3576435-ed25519`, ED25519, unencrypted |
| **Password** | none. `CONTABO_LOGIN_PASSWORD` is empty on purpose — the only password this project held belonged to the deleted VPS |
| Server side | that key is accepted for `root` |

Confirmed working 2026-12-08: `vmi3576435 / root / Ubuntu 24.04.5 LTS / cores: 6` from a key-only client.

## Two identities, on purpose

Root deploys. The pipeline runs as `x`, with `NoNewPrivileges=yes`, `PrivateTmp=yes`, `ProtectSystem=strict` and
`ReadWritePaths=/opt/x`. Consequences you will meet:

- Anything run by hand as `x` needs `runuser -u x -- …`, because `/opt/x` is `x`-owned and root is not the owner.
- Files you upload as root end up root-owned; `chown -R x:x` them, or the next `git pull` as `x` refuses them.
- The units cannot read `/opt/forchi/.env`. That is why the six mail settings live in `/opt/x/.env` (see
  [AGENTS.md](../../AGENTS.md) §9).

## Dead ends — do not retry these

| Attempted | Result |
| :--- | :--- |
| `C:\Users\hp\.ssh\x-vps-ed25519` (the old VPS's key) on this host | refused — the key was never installed here, and the host it belonged to is gone |
| `C:\Users\hp\.ssh\id_ed25519` as `root@178.18.245.136` | refused |
| `forchi@178.18.245.136` with the deploy key | refused — that user has no such key, and this project is not ForChi |
| a REZMO key (`keys\rezmo-*.key`) | never. Different product, different trust boundary |

## Trap 1 — `ssh` on PATH does nothing

`C:\WINDOWS\system32\ssh` is a **0-byte file that exits 0 and prints nothing**. A scripted
`ssh host "systemctl restart x"` therefore reports success while doing nothing.

```powershell
& 'C:\Windows\System32\OpenSSH\ssh.exe' -i $key root@178.18.245.136 "hostname; id -un"
```

The tell is an exit code of 0 beside an empty log. Also do not pipe an `ssh` call in PowerShell
(`... 2>&1 | Select-Object` fails with *"Cannot run a document in the middle of a pipeline"*); redirect with `*>` and
read the file.

## Trap 2 — `ssh-keygen -N '""'` makes an encrypted key

In PowerShell, `-N '""'` passes the two literal quote characters as the passphrase. The key looks fine, then fails
unattended:

```text
paramiko.ssh_exception.PasswordRequiredException: Private key file is encrypted
```

Generate through `cmd.exe`, where an empty argument is passed as empty, then **prove** it is unencrypted (an
unencrypted key prints its public half instead of prompting):

```powershell
& $env:ComSpec /c "`"C:\Windows\System32\OpenSSH\ssh-keygen.exe`" -y -f `"$keyPath`" -P `"`""
```

## Trap 3 — git says "dubious ownership" in `/opt/x`

`/opt/x` is owned by `x`; root is a different owner, and modern git refuses to work in a tree it does not own.

```bash
runuser -u x -- git -C /opt/x pull --ff-only
```

Do **not** add `/opt/x` to root's `safe.directory`. That silences the warning and hides the real mistake — commands
that touch the worktree should run as its owner.

## Verifying a command actually ran

**Exit code 0 proves nothing here.** Make the remote command print its own evidence:

```bash
hostname; id -un; date -Is
```

If those lines do not come back, nothing ran, whatever the status said.

## Recovery, in order

1. `python scripts\vps.py --check` and read the **last** line — it names the method tried and the error.
2. Key removed or rotated: get onto the box through the Contabo panel (`vmi3576435` -> console or rescue mode) and
   append the public key to `/root/.ssh/authorized_keys`. There is no password fallback to do it for you.
3. SSH itself refused: the host is down. Contabo panel -> restart or rescue. Remember two other products live there;
   a restart is not a private action, so say so before doing it.