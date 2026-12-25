"""Finding the LUKS container under the root filesystem."""

import json
import subprocess

import pytest

import nosarch.utils.dotfile.luks_uuid as luks_uuid

_ROOT_UUID: str = "0189c8b3-af76-44e7-ad1c-0f61d1e10fbe"

_LUKS_ROOT: str = json.dumps(
    {
        "blockdevices": [
            {
                "name": "/dev/mapper/cryptroot",
                "type": "crypt",
                "fstype": "btrfs",
                "uuid": "b6ebf987-3e12-4a11-802a-de5e7070c2a5",
                "children": [
                    {
                        "name": "/dev/nvme0n1p2",
                        "type": "part",
                        "fstype": "crypto_LUKS",
                        "uuid": _ROOT_UUID,
                        "children": [{"name": "/dev/nvme0n1", "type": "disk", "fstype": None, "uuid": None}],
                    }
                ],
            }
        ]
    }
)

_PLAIN_ROOT: str = json.dumps(
    {
        "blockdevices": [
            {
                "name": "/dev/nvme0n1p2",
                "type": "part",
                "fstype": "btrfs",
                "uuid": "b6ebf987-3e12-4a11-802a-de5e7070c2a5",
                "children": [{"name": "/dev/nvme0n1", "type": "disk", "fstype": None, "uuid": None}],
            }
        ]
    }
)


def _fake_commands(monkeypatch: pytest.MonkeyPatch, *, findmnt: str, lsblk: str) -> list[list[str]]:
    calls: list[list[str]] = []

    def check_output(cmd: list[str], **kwargs: object) -> str:
        calls.append(cmd)
        return findmnt if cmd[0] == "findmnt" else lsblk

    monkeypatch.setattr(subprocess, "check_output", check_output)
    return calls


def test_find_luks_uuid_under_the_root() -> None:
    assert luks_uuid.find_luks_uuid(_LUKS_ROOT) == _ROOT_UUID


def test_find_luks_uuid_without_luks() -> None:
    assert luks_uuid.find_luks_uuid(_PLAIN_ROOT) is None


def test_the_uuid_comes_from_the_root_device(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = _fake_commands(monkeypatch, findmnt="/dev/mapper/cryptroot\n", lsblk=_LUKS_ROOT)

    assert luks_uuid.get_luks_uuid() == _ROOT_UUID
    # lsblk is asked about the root device only, so another encrypted disk cannot be picked up.
    assert calls[1][0] == "lsblk"
    assert calls[1][-1] == "/dev/mapper/cryptroot"


def test_root_not_on_luks_names_the_requirement(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_commands(monkeypatch, findmnt="/dev/nvme0n1p2\n", lsblk=_PLAIN_ROOT)

    with pytest.raises(RuntimeError, match=r"requires the root filesystem to be on a LUKS-encrypted device"):
        luks_uuid.get_luks_uuid()


def test_root_that_is_not_a_block_device(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_commands(monkeypatch, findmnt="overlay\n", lsblk="")

    with pytest.raises(RuntimeError, match="LUKS"):
        luks_uuid.get_luks_uuid()


def test_findmnt_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(cmd: list[str], **kwargs: object) -> str:
        raise FileNotFoundError(cmd[0])

    monkeypatch.setattr(subprocess, "check_output", missing)

    with pytest.raises(RuntimeError, match="findmnt|root filesystem"):
        luks_uuid.get_luks_uuid()
