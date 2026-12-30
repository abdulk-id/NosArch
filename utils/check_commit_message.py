"""Git's commit-msg hook: the subject is `Area: Action summary`. See CONTRIBUTING.md."""

from __future__ import annotations

import re
import sys
from pathlib import Path

_SUBJECT: re.Pattern[str] = re.compile(r"[A-Z][A-Za-z0-9 _()+-]*: \S.*")

# Git writes these subjects itself.
_GENERATED: tuple[str, ...] = ("Merge ", "Revert ", "fixup! ", "squash! ", "amend! ")


def problem(message: str) -> str | None:
    lines: list[str] = [line for line in message.splitlines() if not line.startswith("#")]
    subject: str = lines[0] if lines else ""

    if subject.startswith(_GENERATED) or _SUBJECT.fullmatch(subject):
        return None

    return f"Commit subject {subject!r} is not `Area: Action summary`, such as `Engine: Reject duplicate targets`."


def main(argv: list[str]) -> int:
    found: str | None = problem(Path(argv[0]).read_text(encoding="utf-8"))

    if found is not None:
        print(found, file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
