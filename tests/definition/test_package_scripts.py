"""The shell scripts that read and write the user's config."""

import json
import os
import subprocess
from pathlib import Path

import pytest

BIN: Path = Path(__file__).resolve().parents[2] / "nosarch/definition/modules/system/dotfiles/usr/local/bin"
CONFIG: Path = BIN / "nosarch/nosarch-config"
RECORD: Path = BIN / "util/nosarch-record-packages.sh"
COMMON: Path = BIN / "util/package/common.sh"


def _config(home: Path, *arguments: str) -> str:
    return subprocess.run(
        ["sh", str(CONFIG), *arguments],
        env={"HOME": str(home), "PATH": "/usr/bin"},
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def _write(home: Path, text: str) -> Path:
    path: Path = home / ".nosarch_config.json"
    path.write_text(text, encoding="utf-8")
    return path


def _read(home: Path) -> dict:
    return json.loads((home / ".nosarch_config.json").read_text(encoding="utf-8"))


def test_items_are_added_once_after_the_ones_already_listed(tmp_path: Path) -> None:
    target: Path = tmp_path / "config.json"
    target.write_text('{"packaging": {"aur": {"install-packages": ["b", "a"]}}}', encoding="utf-8")
    (tmp_path / ".nosarch_config.json").symlink_to(target)

    _config(tmp_path, "add", "packaging.aur.install-packages", "z", "a")

    assert _config(tmp_path, "get", "packaging.aur.install-packages").split() == ["b", "a", "z"]
    assert (tmp_path / ".nosarch_config.json").is_symlink()


@pytest.mark.parametrize("key", ["packaging.arch.install-packages", "packaging.aur.install-packages"])
def test_a_change_that_changes_nothing_leaves_the_file_as_it_is(tmp_path: Path, key: str) -> None:
    text: str = '{"packaging": {"aur": {"install-packages": ["a"]}}}'
    path: Path = _write(tmp_path, text)

    _config(tmp_path, "remove", key, "other")

    assert path.read_text(encoding="utf-8") == text


@pytest.mark.parametrize(("value", "stored"), [("false", False), ("true", True), ("Ada", "Ada"), ('["a"]', ["a"])])
def test_set_reads_json_values_and_takes_the_rest_as_text(tmp_path: Path, value: str, stored: object) -> None:
    _write(tmp_path, "{}")

    _config(tmp_path, "set", "user.value", value)

    assert _read(tmp_path)["user"]["value"] == stored


@pytest.mark.parametrize(
    ("config", "asks"),
    [
        ('{"advanced": {"confirm_aur_builds": false}}', False),
        ('{"advanced": {"confirm_aur_builds": true}}', True),
        ("{}", True),
        ("not json", True),
        (None, True),
    ],
)
def test_aur_builds_are_confirmed_unless_the_config_turns_it_off(
    tmp_path: Path, config: str | None, asks: bool
) -> None:
    if config is not None:
        _write(tmp_path, config)

    completed = subprocess.run(
        ["sh", "-eu", "-c", '. "$1"; confirm_aur_builds', "sh", str(COMMON)],
        env={"HOME": str(tmp_path), "PATH": "/usr/bin", "NOSARCH_CONFIG_COMMAND": str(CONFIG)},
        check=False,
    )

    assert (completed.returncode == 0) is asks


# --- What the pacman hooks record -------------------------------------------------------------------------------------
def _machine(tmp_path: Path, native: str, foreign: str) -> dict[str, str]:
    """Stand-ins for the commands the recorder runs, with these packages explicitly installed and unrequired."""
    bin_dir: Path = tmp_path / "bin"
    bin_dir.mkdir()
    stubs: dict[str, str] = {
        "pacman": f'case "$*" in *--native*) printf "{native}";; *) printf "{foreign}";; esac',
        "pgrep": "exit 1",
        "getent": f'echo "ada:x:1000:1000::{tmp_path}:/bin/sh"',
        "runuser": 'shift 3; exec "$@"',
        "systemd-run": 'shift 3; exec sh "$RECORD" "$@"',
    }
    for name, body in stubs.items():
        (bin_dir / name).write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        (bin_dir / name).chmod(0o755)

    # The recorder names installed paths, so a copy points at this checkout.
    record: Path = tmp_path / "record.sh"
    record.write_text(
        RECORD.read_text(encoding="utf-8")
        .replace("/usr/local/bin/nosarch/nosarch-config", str(CONFIG))
        .replace("/var/lib/nosarch/state.json", str(tmp_path / "state.json")),
        encoding="utf-8",
    )
    return {"PATH": f"{bin_dir}{os.pathsep}/usr/bin", "RECORD": str(record), "HOME": "/root"}


def _hook(env: dict[str, str], action: str, *targets: str) -> None:
    subprocess.run(["sh", env["RECORD"], action, "ada"], env=env, input="\n".join(targets), text=True, check=True)


def test_only_what_was_asked_for_is_recorded(tmp_path: Path) -> None:
    env: dict[str, str] = _machine(tmp_path, native="bat\\nolder\\n", foreign="spotify\\nnosarch\\n")
    _write(tmp_path, "{}")

    # `go` is a dependency by now, and `older` was not part of this transaction.
    _hook(env, "installed", "bat", "go", "spotify", "nosarch")

    assert _read(tmp_path)["packaging"] == {
        "arch": {"install-packages": ["bat"]},
        "aur": {"install-packages": ["spotify"]},
    }


def test_apply_records_nothing(tmp_path: Path) -> None:
    env: dict[str, str] = _machine(tmp_path, native="bat\\n", foreign="")
    path: Path = _write(tmp_path, "{}")

    _hook(env | {"NOSARCH_APPLY": "1"}, "installed", "bat")

    assert path.read_text(encoding="utf-8") == "{}"


def test_removed_packages_leave_both_lists(tmp_path: Path) -> None:
    env: dict[str, str] = _machine(tmp_path, native="", foreign="")
    _write(tmp_path, '{"packaging": {"arch": {"install-packages": ["a", "b"]}, "aur": {"install-packages": ["c"]}}}')

    _hook(env, "removed", "a", "c")

    assert _read(tmp_path)["packaging"] == {"arch": {"install-packages": ["b"]}, "aur": {"install-packages": []}}


# --- The AUR picker ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("custom", "shown"), [("tool-nosarch", ["tool-git", "other"]), ("", ["tool", "tool-bin", "tool-git", "other"])]
)
def test_the_aur_packages_a_custom_one_stands_in_for_are_left_out(
    tmp_path: Path, custom: str, shown: list[str]
) -> None:
    paru: Path = tmp_path / "paru"
    paru.write_text(
        "#!/bin/sh\nprintf 'Name : tool-nosarch\\nProvides        : tool=1.0\\nConflicts With  : tool  tool-bin\\n'\n",
        encoding="utf-8",
    )
    paru.chmod(0o755)

    completed = subprocess.run(
        ["sh", "-eu", "-c", '. "$1"; without_replaced "$2"', "sh", str(COMMON), custom],
        env={"PATH": f"{tmp_path}{os.pathsep}/usr/bin"},
        input="tool\ntool-bin\ntool-git\nother\n",
        capture_output=True,
        text=True,
        check=True,
    )

    assert completed.stdout.split() == shown


def test_custom_packages_are_listed_first_under_the_name_they_stand_in_for(tmp_path: Path) -> None:
    paru: Path = tmp_path / "paru"
    paru.write_text("#!/bin/sh\n", encoding="utf-8")
    paru.chmod(0o755)

    completed = subprocess.run(
        [
            "sh",
            "-eu",
            "-c",
            'TAB_CHAR=$(printf "\\t"); . "$1"; aur_picker_rows "$2"',
            "sh",
            str(COMMON),
            "tool-nosarch",
        ],
        env={"PATH": f"{tmp_path}{os.pathsep}/usr/bin"},
        input="zed\nabc\n",
        capture_output=True,
        text=True,
        check=True,
    )

    assert completed.stdout.splitlines() == ["tool-nosarch\ttool", "abc\tabc", "zed\tzed"]


def _declare(tmp_path: Path) -> None:
    declared: dict = {"ai_setup": {"custom": ["claude-code-nosarch"]}, "user_defined": {"aur": ["spotify"]}}
    (tmp_path / "state.json").write_text(json.dumps({"declared": declared}), encoding="utf-8")


@pytest.mark.parametrize(("apply", "warns"), [("", True), ("1", False)])
def test_removing_a_setup_package_by_hand_says_that_apply_brings_it_back(
    tmp_path: Path, apply: str, warns: bool
) -> None:
    env: dict[str, str] = _machine(tmp_path, native="", foreign="")
    _declare(tmp_path)
    _write(tmp_path, '{"packaging": {"aur": {"install-packages": ["spotify", "claude-code"]}}}')

    completed = subprocess.run(
        ["sh", env["RECORD"], "removed", "ada"],
        env=env | {"NOSARCH_APPLY": apply},
        input="claude-code-nosarch\nclaude-code\nspotify",
        capture_output=True,
        text=True,
        check=True,
    )

    # Apply's own removals still leave the list, or a package it replaced would be swapped back by the next run.
    assert _read(tmp_path)["packaging"]["aur"]["install-packages"] == []
    assert ("claude-code-nosarch is declared by the ai_setup module" in completed.stdout) is warns
    assert "spotify" not in completed.stdout
