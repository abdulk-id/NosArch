"""The shell libraries of nosarch-package."""

import subprocess
from pathlib import Path

import pytest

COMMON: Path = (
    Path(__file__).resolve().parents[2]
    / "nosarch/definition/modules/system/dotfiles/usr/local/bin/util/package/common.sh"
)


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
        (tmp_path / ".nosarch_config.json").write_text(config, encoding="utf-8")

    completed = subprocess.run(
        ["sh", "-c", '. "$1"; confirm_aur_builds', "sh", str(COMMON)],
        env={"HOME": str(tmp_path), "PATH": "/usr/bin"},
        check=False,
    )

    assert (completed.returncode == 0) is asks
