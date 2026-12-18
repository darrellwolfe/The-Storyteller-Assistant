from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from storyteller.updater import (
    UpdateError,
    automatic_update_check_due,
    is_newer_release,
    _expected_checksum,
    find_latest_release,
)


@pytest.mark.parametrize(
    ("candidate", "current", "expected"),
    [
        ("0.2.1", "0.2.0", True),
        ("0.3.0-beta.1", "0.2.0", True),
        ("0.3.0-beta.2", "0.3.0-beta.1", True),
        ("0.3.0-beta.1", "0.3.0-beta.2", False),
        ("0.3.0", "0.3.0-rc.1", True),
        ("0.2.0", "0.2.0", False),
    ],
)
def test_release_version_comparison(candidate: str, current: str, expected: bool):
    assert is_newer_release(candidate, current) is expected


def test_daily_update_check_uses_one_day():
    now = datetime(2026, 12, 7, tzinfo=timezone.utc)
    assert automatic_update_check_due(None, now)
    assert automatic_update_check_due("invalid", now)
    assert not automatic_update_check_due("2026-12-06T12:00:00+00:00", now)
    assert automatic_update_check_due("2026-12-06T00:00:00+00:00", now)


def test_checksum_manifest_requires_exact_filename():
    digest = "a" * 64
    manifest = (
        f"{digest}  The-Storyteller-Assistant-Setup.exe\n"
        f"{'b' * 64}  Storyteller-Android.apk\n"
    )

    assert (
        _expected_checksum(manifest, "The-Storyteller-Assistant-Setup.exe")
        == digest
    )
    with pytest.raises(UpdateError, match="does not contain"):
        _expected_checksum(manifest, "Other.exe")


def test_stable_update_skips_release_missing_windows_assets(monkeypatch):
    releases = [
        {
            "tag_name": "v0.4.6",
            "prerelease": False,
            "draft": False,
            "assets": [
                {
                    "name": "Storyteller-Android-v0.4.6-debug.apk",
                    "browser_download_url": "https://example.invalid/android.apk",
                }
            ],
        },
        {
            "tag_name": "v0.3.5",
            "prerelease": False,
            "draft": False,
            "assets": [
                {
                    "name": "The-Storyteller-Assistant-Setup.exe",
                    "browser_download_url": "https://example.invalid/setup.exe",
                },
                {
                    "name": "SHA256SUMS.txt",
                    "browser_download_url": "https://example.invalid/SHA256SUMS.txt",
                },
            ],
        },
    ]
    monkeypatch.setattr("storyteller.updater._read_json", lambda url: releases)

    release = find_latest_release("stable")

    assert release is not None
    assert release.version == "0.3.5"
    assert release.installer_url == "https://example.invalid/setup.exe"
