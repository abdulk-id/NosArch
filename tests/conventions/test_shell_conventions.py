"""Shell conventions ShellCheck has no rule for. ShellCheck itself checks POSIX syntax, with `--shell=sh`."""

from __future__ import annotations

import re
import shlex
from pathlib import Path

import pytest

REPO: Path = Path(__file__).resolve().parents[2]
_SHEBANG: re.Pattern[str] = re.compile(r"^#!.*[/ ](ba|da)?sh( |$)")


def _is_script(path: Path) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as file:
        first: str = file.readline(200).decode("utf-8", errors="replace").rstrip("\n")
    return _SHEBANG.match(first) is not None


SCRIPTS: list[Path] = [
    REPO / "install.sh",
    REPO / "packaging" / "arch" / "nosarch-apply",
    *sorted(path for path in (REPO / "nosarch" / "definition" / "modules").glob("*/dotfiles/**/*") if _is_script(path)),
]
# Run by a person, directly or through the `nosarch` command.
USER_FACING: list[Path] = [
    path for path in SCRIPTS if path.name == "install.sh" or path.name.startswith(("nosarch-", "steamos-"))
]
USER_FACING = [path for path in USER_FACING if path.name != "nosarch-apply" and path.suffix != ".desktop"]
USER_FACING = [path for path in USER_FACING if "util" not in path.parts] + [
    path for path in SCRIPTS if path.name == "nosarch"
]
LIBRARIES: list[Path] = sorted((REPO / "nosarch" / "definition" / "modules").glob("*/dotfiles/**/util/package/*.sh"))

# GNU commands with long options. `[ -f x ]`, `command -v` and `id -u` are POSIX shell, which has none.
_COMMANDS: str = "awk|chmod|chown|cp|curl|cut|grep|head|jq|ls|mkdir|mktemp|mv|pacman|paru|rm|sed|sort|tail|tr|uniq|wc"
_SHORT_OPTION: re.Pattern[str] = re.compile(rf"(?:^|[|;&(]|\$\()\s*(?:sudo\s+)?({_COMMANDS})\s+(-[a-zA-Z]+)(?=\s|$)")


def _name(path: Path) -> str:
    return str(path.relative_to(REPO))


def _code(path: Path) -> list[str]:
    return [line for line in path.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#")]


@pytest.mark.parametrize("path", SCRIPTS, ids=_name)
def test_errors_stop_the_script(path: Path) -> None:
    assert "set -eu" in _code(path)


@pytest.mark.parametrize("path", SCRIPTS + LIBRARIES, ids=_name)
def test_long_options_are_used(path: Path) -> None:
    found: list[str] = [line.strip() for line in _code(path) if _SHORT_OPTION.search(line)]
    assert found == [], "write the long form, such as `jq --raw-output` for `jq -r`"


@pytest.mark.parametrize("path", USER_FACING, ids=_name)
def test_user_facing_scripts_have_main_and_help(path: Path) -> None:
    code: list[str] = [line for line in _code(path) if line.strip()]
    assert "main() {" in code
    # A script that is also sourced guards the call in a `case`, so it is the last statement rather than the last line.
    assert any('main "$@"' in line for line in code[-3:]), 'call main "$@" at the end'
    text: str = "\n".join(code)
    assert re.search(r"help\s*\|", text) and "--help" in text and "-h" in text, "handle help, -h and --help"


@pytest.mark.parametrize("path", [path for path in USER_FACING if path.name.startswith("nosarch-")], ids=_name)
def test_nosarch_commands_describe_themselves(path: Path) -> None:
    """The `nosarch` command reads `# nosarch:summary=` from the leading comment block."""
    block: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines()[:40]:
        if line and not line.startswith("#"):
            break
        block.append(line)
    assert any(re.match(r"#\s*nosarch:summary=\S", line) for line in block)


def _previews(path: Path) -> list[str]:
    """The command of each `register_preview` call, as the shell passes it. A call may span lines."""
    previews: list[str] = []
    call: str = ""
    for line in _code(path):
        if not call and not line.startswith("register_preview "):
            continue
        call += f"{line}\n"
        try:
            previews.append(shlex.split(call)[2])
            call = ""
        except ValueError:  # an unclosed quote: the call goes on
            continue
    assert not call, f"could not read {call!r}"
    return previews


@pytest.mark.parametrize("path", SCRIPTS + LIBRARIES, ids=_name)
def test_preview_placeholders_are_not_double_quoted(path: Path) -> None:
    """fzf replaces `{3}` with an already quoted value, so inside double quotes the quote marks become part of it."""
    assert [command for command in _previews(path) if re.search(r'"[^"\n]*\{\d*\}[^"\n]*"', command)] == []
