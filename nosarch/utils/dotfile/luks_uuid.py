import json
import subprocess
from typing import Any

_REQUIREMENT: str = "NosArch requires the root filesystem to be on a LUKS-encrypted device, with Btrfs inside it."


def get_luks_uuid() -> str:
    """The UUID of the LUKS container that holds the root filesystem.

    Other encrypted disks, such as a plugged-in USB drive, are not considered.
    """
    root: str = _root_device()

    try:
        output: str = subprocess.check_output(  # noqa: TID251 - read-only detection
            ["lsblk", "--inverse", "--json", "--paths", "--output", "NAME,TYPE,FSTYPE,UUID", root], text=True
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise RuntimeError(f"Could not read the devices behind the root filesystem {root}: {error}") from error

    luks_uuid: str | None = find_luks_uuid(output)
    if luks_uuid is None:
        raise RuntimeError(f"{_REQUIREMENT} The root filesystem ({root}) is not on a LUKS container.")

    return luks_uuid


def find_luks_uuid(lsblk_json: str) -> str | None:
    """The UUID of the first `crypto_LUKS` device in `lsblk --inverse --json` output, or None."""
    devices: list[dict[str, Any]] = json.loads(lsblk_json).get("blockdevices", [])

    # With --inverse the devices a device is built on are its "children".
    pending: list[dict[str, Any]] = list(devices)
    while pending:
        device: dict[str, Any] = pending.pop(0)
        if device.get("fstype") == "crypto_LUKS" and device.get("uuid"):
            return str(device["uuid"])
        pending.extend(device.get("children", []))

    return None


def _root_device() -> str:
    try:
        # `--nofsroot` drops the `[/@]` subvolume suffix Btrfs adds to the source.
        source: str = subprocess.check_output(  # noqa: TID251 - read-only detection
            ["findmnt", "--noheadings", "--nofsroot", "--output", "SOURCE", "--target", "/"], text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError) as error:
        raise RuntimeError(f"Could not find the device of the root filesystem: {error}") from error

    if not source.startswith("/dev/"):
        raise RuntimeError(f"{_REQUIREMENT} The root filesystem source is {source!r}, not a block device.")

    return source
