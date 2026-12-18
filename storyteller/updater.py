from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from PySide6.QtCore import QObject, Signal


LOGGER = logging.getLogger("storyteller.updater")
REPOSITORY = "darrellwolfe/The-Storyteller-Assistant"
RELEASES_API = f"https://api.github.com/repos/{REPOSITORY}/releases"
WINDOWS_INSTALLER_NAME = "The-Storyteller-Assistant-Setup.exe"
CHECKSUMS_NAME = "SHA256SUMS.txt"
UPDATE_INTERVAL_DAYS = 1


class UpdateError(RuntimeError):
    pass


@dataclass(frozen=True)
class ReleaseInfo:
    version: str
    name: str
    notes: str
    page_url: str
    installer_url: str
    checksums_url: str
    is_prerelease: bool


def parse_version(value: str) -> tuple[int, int, int, int, int]:
    match = re.fullmatch(
        r"v?(\d+)\.(\d+)\.(\d+)(?:-(alpha|beta|rc)(?:[.-]?(\d+))?)?",
        value.strip().casefold(),
    )
    if not match:
        raise UpdateError(f"Unsupported release version: {value}")
    major, minor, patch = (int(item) for item in match.group(1, 2, 3))
    prerelease = match.group(4)
    prerelease_rank = {
        "alpha": 0,
        "beta": 1,
        "rc": 2,
        None: 3,
    }[prerelease]
    prerelease_number = int(match.group(5) or 0)
    return major, minor, patch, prerelease_rank, prerelease_number


def is_newer_release(candidate: str, current: str) -> bool:
    return parse_version(candidate) > parse_version(current)


def automatic_update_check_due(
    last_check: object,
    now: datetime | None = None,
) -> bool:
    if not isinstance(last_check, str) or not last_check.strip():
        return True
    try:
        previous = datetime.fromisoformat(last_check.replace("Z", "+00:00"))
    except ValueError:
        return True
    if previous.tzinfo is None:
        previous = previous.replace(tzinfo=timezone.utc)
    reference = now or datetime.now(timezone.utc)
    return (reference - previous).total_seconds() >= UPDATE_INTERVAL_DAYS * 86400


def _read_json(url: str, timeout: float = 20.0) -> Any:
    request = Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"TheStorytellerAssistant/{REPOSITORY}",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise UpdateError(
            f"GitHub update service returned HTTP {error.code}."
        ) from error
    except (URLError, OSError, UnicodeError, json.JSONDecodeError) as error:
        raise UpdateError(f"Could not check for updates: {error}") from error


def _release_info(value: dict[str, Any]) -> ReleaseInfo:
    assets = {
        str(asset.get("name", "")): str(asset.get("browser_download_url", ""))
        for asset in value.get("assets", [])
        if isinstance(asset, dict)
    }
    missing = [
        name
        for name in (WINDOWS_INSTALLER_NAME, CHECKSUMS_NAME)
        if not assets.get(name)
    ]
    if missing:
        raise UpdateError(
            f"The selected release is missing: {', '.join(missing)}."
        )
    return ReleaseInfo(
        version=str(value.get("tag_name", "")).lstrip("v"),
        name=str(value.get("name") or value.get("tag_name") or "Update"),
        notes=str(value.get("body") or "No release notes were provided."),
        page_url=str(value.get("html_url") or ""),
        installer_url=assets[WINDOWS_INSTALLER_NAME],
        checksums_url=assets[CHECKSUMS_NAME],
        is_prerelease=bool(value.get("prerelease")),
    )


def find_latest_release(channel: str = "stable") -> ReleaseInfo | None:
    releases = _read_json(f"{RELEASES_API}?per_page=30")
    if not isinstance(releases, list):
        raise UpdateError("GitHub returned an unexpected update response.")
    for value in releases:
        if not isinstance(value, dict) or value.get("draft"):
            continue
        is_prerelease = bool(value.get("prerelease"))
        if channel == "stable" and is_prerelease:
            continue
        if channel == "beta" and not is_prerelease:
            continue
        try:
            return _release_info(value)
        except UpdateError as error:
            LOGGER.warning(
                "Skipping release %s because required assets are missing: %s",
                value.get("tag_name", "unknown"),
                error,
            )
            continue
    return None


def get_available_update(
    current_version: str,
    channel: str = "stable",
) -> ReleaseInfo | None:
    release = find_latest_release(channel)
    if release is None:
        return None
    return (
        release
        if is_newer_release(release.version, current_version)
        else None
    )


def _expected_checksum(manifest: str, filename: str) -> str:
    for line in manifest.splitlines():
        match = re.fullmatch(r"\s*([0-9a-fA-F]{64})\s+\*?(.+?)\s*", line)
        if match and match.group(2) == filename:
            return match.group(1).casefold()
    raise UpdateError(f"The checksum file does not contain {filename}.")


def download_verified_update(
    release: ReleaseInfo,
    destination: Path,
    timeout: float = 60.0,
) -> Path:
    manifest_request = Request(
        release.checksums_url,
        headers={"User-Agent": f"TheStorytellerAssistant/{REPOSITORY}"},
    )
    installer_request = Request(
        release.installer_url,
        headers={"User-Agent": f"TheStorytellerAssistant/{REPOSITORY}"},
    )
    try:
        with urlopen(manifest_request, timeout=timeout) as response:
            expected = _expected_checksum(
                response.read().decode("utf-8"),
                WINDOWS_INSTALLER_NAME,
            )
        destination.parent.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256()
        with (
            urlopen(installer_request, timeout=timeout) as response,
            destination.open("wb") as output,
        ):
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                output.write(chunk)
    except (HTTPError, URLError, OSError, UnicodeError) as error:
        destination.unlink(missing_ok=True)
        raise UpdateError(f"Could not download the update: {error}") from error
    if digest.hexdigest() != expected:
        destination.unlink(missing_ok=True)
        raise UpdateError("The downloaded installer failed its integrity check.")
    return destination


class UpdateCheckWorker(QObject):
    completed = Signal(object)
    failed = Signal(str)

    def __init__(self, current_version: str, channel: str):
        super().__init__()
        self.current_version = current_version
        self.channel = channel

    def run(self) -> None:
        try:
            self.completed.emit(
                get_available_update(self.current_version, self.channel)
            )
        except UpdateError as error:
            LOGGER.warning("Update check failed: %s", error)
            self.failed.emit(str(error))


class UpdateDownloadWorker(QObject):
    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, release: ReleaseInfo, destination: Path):
        super().__init__()
        self.release = release
        self.destination = destination

    def run(self) -> None:
        try:
            path = download_verified_update(self.release, self.destination)
            self.completed.emit(str(path))
        except UpdateError as error:
            LOGGER.warning("Update download failed: %s", error)
            self.failed.emit(str(error))
