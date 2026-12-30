"""The config `install.sh` writes has to be one NosArch accepts."""

from __future__ import annotations

import subprocess
from pathlib import Path

from nosarch.definition.user_config import UserConfigReader

REPO: Path = Path(__file__).resolve().parents[2]


def test_the_config_the_installer_writes_loads(tmp_path: Path) -> None:
    """A setting made required in `user_config.py` has to be written by `write_config` too."""
    functions: str = (REPO / "install.sh").read_text(encoding="utf-8").removesuffix('main "$@"\n')
    subprocess.run(
        ["sh", "-c", f"{functions}\nconfig_user() {{ printf alice; }}\nid() {{ echo 1000; }}\nwrite_config"],
        check=True,
        capture_output=True,
        env={"HOME": str(tmp_path), "PATH": "/usr/bin"},
    )

    config: UserConfigReader = UserConfigReader.load(tmp_path / ".nosarch_config.json")

    assert config.user.username == "alice"
