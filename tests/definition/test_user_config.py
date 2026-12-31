"""Reading and saving the config file."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from nosarch.definition.user_config import UserConfigReader, flag, read_into


def _read(username: str) -> UserConfigReader:
    return read_into(UserConfigReader, {"user": {"username": username}})


@pytest.mark.parametrize("username", ["alice", "abdulk", "_svc", "a", "dev-user", "user_1", "a0"])
def test_valid_usernames(username: str) -> None:
    assert _read(username).user.username == username


@pytest.mark.parametrize(
    "username",
    ["../../etc", "a b", "x;rm -rf /", "", "Alice", "1user", "-user", "user$", "user\n", "a/b", "root", "$(id)", "é"],
)
def test_invalid_usernames(username: str) -> None:
    with pytest.raises(ValueError, match="user.username"):
        _read(username)


def _load(directory: Path, config: dict[str, Any]) -> UserConfigReader:
    path: Path = directory / "config.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    return UserConfigReader.load(path)


def test_reads_values_and_uses_field_defaults(tmp_path: Path) -> None:
    config: UserConfigReader = _load(
        tmp_path,
        {
            "user": {"username": "ada", "fullname": "Ada Lovelace"},
            "setups": {"dev": {"enabled": True, "languages": ["python", "rust"]}},
            "packaging": {"flatpak": {"install-packages": ["org.gimp.GIMP"]}},
            "system": {"enable_lts_kernel": True},
        },
    )

    assert config.user.username == "ada"
    assert config.user.fullname == "Ada Lovelace"
    assert config.user.git_email == ""
    assert config.setups.dev.enabled
    assert config.setups.dev.editors == []
    assert not config.setups.basic.enable_virtualization
    assert config.packaging.flatpak.install_packages == ["org.gimp.GIMP"]
    assert config.packaging.flatpak.install_user_packages == []
    assert config.system.enable_lts_kernel
    assert not config.advanced.enable_nosarch_works
    assert not config.advanced.enable_swapfile

    config.save()
    saved: dict[str, Any] = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert saved["packaging"]["arch"]["install-packages"] == []
    assert saved["user"]["git_email"] == ""


def test_true_default_is_used_when_the_setting_is_missing() -> None:
    @dataclass
    class Sample:
        enabled: bool = flag("Starts on", default=True)

    assert read_into(Sample, {}).enabled
    assert not read_into(Sample, {"enabled": False}).enabled


def test_wrong_json_type_raises(tmp_path: Path) -> None:
    with pytest.raises(TypeError):
        _load(tmp_path, {"user": {"username": "ada"}, "system": {"enable_lts_kernel": "yes"}})


def test_unknown_choice_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="some-editor"):
        _load(tmp_path, {"user": {"username": "ada"}, "setups": {"dev": {"editors": ["some-editor"]}}})


def test_the_username_alone_is_a_complete_config(tmp_path: Path) -> None:
    """The install script writes this, so it must stay valid."""
    config: UserConfigReader = _load(tmp_path, {"user": {"username": "ada"}})

    assert config.user.username == "ada"
    assert config.user.fullname == ""
    assert config.user.git_email == ""


def test_missing_required_value_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="user.username"):
        _load(tmp_path, {"user": {"fullname": "Ada"}})
