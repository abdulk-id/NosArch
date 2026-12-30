"""Data a module leaves on disk when it is switched off. It is only deleted when the user says so.

A module calls `confirm_delete`, does whatever must happen while the data is still there, and then `delete`.
"""

import shutil
from pathlib import Path

import nosarch.engine.output


def existing(paths: list[Path]) -> list[Path]:
    # A dangling symlink does not "exist", but it is still left over.
    return [path for path in paths if path.exists() or path.is_symlink()]


def confirm_delete(
    notice: str, present: list[Path], *, warning: str, question: str, desktop_entries: list[Path] | None = None
) -> bool:
    """List what is left and ask. False when there is nothing left or the answer is no."""
    if not present and not desktop_entries:
        return False

    nosarch.engine.output.print_warning(notice)
    nosarch.engine.output.print_list("These paths can be deleted:", [str(p) for p in present], one_per_line=True)
    nosarch.engine.output.print_list(
        "These desktop entries point into the paths above:", [str(p) for p in desktop_entries or []], one_per_line=True
    )
    nosarch.engine.output.print_warning(warning)

    # Without a terminal the default is taken, so the data stays.
    return nosarch.engine.output.prompt_confirm(question, default=False)


def delete(paths: list[Path]) -> None:
    for path in paths:
        # A link is removed, never what it points at.
        if path.is_symlink() or path.is_file():
            path.unlink(missing_ok=True)
        elif path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
