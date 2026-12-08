"""Posting must not be gated on a client the sealed token already carries.

The failure this pins (2026-12-08): `credentials()` asked `.env` — then ForChi's env — for the OAuth
client *before* it looked at the sealed token. On the new host neither file had it, so the scheduler
gated both channels with "no OAuth client found" and refused to post, while the sealed token was
complete and the upload would have succeeded. The token is self-contained; the env client is only a
fallback for older tokens that lack one.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import youtube_auth as ya  # noqa: E402
import youtube_upload as yt  # noqa: E402


def _no_client(workflow: str):
    raise SystemExit(f"no OAuth client found for {workflow}")


class _Stub:
    """Swap youtube_upload + youtube_auth attributes, restore them however the test exits."""

    def __init__(self, sealed: dict | None):
        self.sealed = sealed
        self.saved = {}

    def __enter__(self):
        self.saved = {"shared_client": yt.shared_client, "env": yt.env, "load": ya.load}
        yt.shared_client = _no_client
        yt.env = lambda name: ""
        ya.load = lambda workflow: dict(self.sealed or {})
        return self

    def __exit__(self, *_exc):
        yt.shared_client = self.saved["shared_client"]
        yt.env = self.saved["env"]
        ya.load = self.saved["load"]
        return False


def test_a_sealed_token_with_its_own_client_needs_no_env_client():
    sealed = {"refresh_token": "rt-from-token",
              "client_id": "cid-from-token",
              "client_secret": "secret-from-token"}
    with _Stub(sealed):
        cred = yt.credentials("jephter")
    assert cred["refresh_token"] == "rt-from-token", cred
    assert cred["client_id"] == "cid-from-token", cred
    assert cred["client_secret"] == "secret-from-token", cred


def test_a_token_without_a_client_still_requires_the_shared_one():
    with _Stub({"refresh_token": "rt-only"}):
        try:
            yt.credentials("emmanuel")
        except SystemExit as exc:
            assert "no OAuth client" in str(exc), exc
        else:
            raise AssertionError("a token that carries no client must not post without one")
