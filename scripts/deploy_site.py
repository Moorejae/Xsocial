#!/usr/bin/env python3
"""Publish web/site/ to this project's host and prove the files are there and served.

The OAuth consent screen needs public URLs for the app homepage, the privacy policy and the terms
of service. On the shared host there is exactly one public 443 listener and it belongs to another
product, so this script does **not** install nginx, edit `/etc/nginx` or bind a public port. It
copies the pages to `<REMOTE_ROOT>/site` (outside the git worktree, so a later `git pull` never
meets a root-owned file) and relies on `x-site.service`, which serves them on 127.0.0.1:8082.

Public exposure is therefore a separate, still-open decision (a hostname and a place in the shared
edge). Until it is made, the pages can be reviewed over the loopback port through an SSH tunnel:

    python scripts\\build_site.py && python scripts\\deploy_site.py
    ssh -i <key> -N -L 8082:127.0.0.1:8082 root@<host>

Then open http://127.0.0.1:8082/jephter/privacy.html.

It imports vps.py, so the same credential chain and the same "write a file, run the file" quoting
protection apply.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# Remote output is UTF-8 (apt prints arrows and dashes). A Windows console defaults to cp1252 and
# would crash on printing it, which turns a successful deploy into a traceback.
for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import vps  # noqa: E402  (local module, path set above)

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "web" / "site"
REMOTE_SITE = f"{vps.CFG['root']}/site"
SITE_PORT = 8082

VERIFY = f"""
set -uo pipefail
hostname; id -un; date -Is
echo "root:  {REMOTE_SITE}"
echo "files: $(find {REMOTE_SITE} -type f 2>/dev/null | wc -l)"
echo "unit:  $(systemctl is-active x-site.service 2>/dev/null || echo unknown)"
for u in / /jephter/ /jephter/privacy.html /jephter/terms.html /emmanuel/ /emmanuel/privacy.html /emmanuel/terms.html; do
  printf '%s %s\\n' "$(curl -s -o /dev/null -w '%{{http_code}}' --max-time 4 "http://127.0.0.1:{SITE_PORT}$u")" "$u"
done
echo "youtube-disclosure hits in jephter/privacy.html: $(grep -c 'YouTube API Services' {REMOTE_SITE}/jephter/privacy.html 2>/dev/null || echo 0)"
"""


def upload_tree(client) -> int:
    sftp = client.open_sftp()

    def mkdirs(path: str) -> None:
        parts = path.strip("/").split("/")
        cur = ""
        for part in parts:
            cur += "/" + part
            try:
                sftp.stat(cur)
            except IOError:
                sftp.mkdir(cur)

    mkdirs(REMOTE_SITE)
    count = 0
    for local in sorted(SITE.rglob("*")):
        if local.is_dir():
            continue
        rel = local.relative_to(SITE).as_posix()
        remote = f"{REMOTE_SITE}/{rel}"
        mkdirs(remote.rsplit("/", 1)[0])
        sftp.put(str(local), remote)
        sftp.chmod(remote, 0o644)
        count += 1
        print(f"  -> {remote}")
    sftp.close()
    return count


def main() -> int:
    if not SITE.exists():
        print("web/site is missing — run: python scripts\\build_site.py", file=sys.stderr)
        return 2

    client = vps.connect()
    try:
        uploaded = upload_tree(client)
        print(f"uploaded {uploaded} files to {REMOTE_SITE}")

        rc, out, err = vps.run_script(client, VERIFY)
        print(out.strip())
        if err.strip():
            print(err.strip(), file=sys.stderr)
        return rc
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())