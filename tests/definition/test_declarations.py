"""Rules that hold for everything the definition declares, on a machine with everything switched on."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

import nosarch.engine
import nosarch.engine.module
import nosarch.engine.steps.files

REPO: Path = Path(__file__).resolve().parents[2]
MODULES: Path = REPO / "nosarch" / "definition" / "modules"

Build = Callable[..., nosarch.engine.Setup]

# The state file is keyed by module name. See `test_module_names_are_stable`.
MODULE_NAMES: tuple[str, ...] = (
    "system",
    "desktop",
    "theming",
    "homebrew",
    "flatpak",
    "basic_setup",
    "ai_setup",
    "creative_setup",
    "dev_setup",
    "gaming_setup",
    "user_defined",
    "apply",
)


def _declared(setup: nosarch.engine.Setup) -> Iterator[tuple[str, str, nosarch.engine.File, dict[str, str]]]:
    for module in setup.modules:
        variables: dict[str, str] = module.file_variables()
        for target, file in module.files().items():
            yield module.name, target, file, variables
        for target_directory, directory in module.directories().items():
            for target, file in directory.files(target_directory).items():
                yield module.name, target, file, variables


def test_every_declared_file_renders(build: Build) -> None:
    """A missing source, or a binary file without `bin_file` in a module that has variables, fails here."""
    for name, target, file, variables in _declared(build()):
        try:
            file.render(variables)
        except (OSError, UnicodeError) as error:
            raise AssertionError(
                f"{name}: {target} does not render: {error}. A binary file in a module with `file_variables` needs "
                "bin_file=True."
            ) from error


def test_no_target_is_declared_twice(build: Build) -> None:
    setup: nosarch.engine.Setup = build()
    targets: list[str] = [target for _, target, _, _ in _declared(setup)]
    targets += [target for module in setup.modules for target in module.symlinks()]
    assert sorted({target for target in targets if targets.count(target) > 1}) == []


def test_every_dotfile_is_declared(build: Build) -> None:
    """A file in a module's `dotfiles/` that no module declares is silently never applied."""
    declared: set[Path] = {Path(file.source_file) for _, _, file, _ in _declared(build()) if file.source_file}
    present: set[Path] = {
        path for path in MODULES.glob("*/dotfiles/**/*") if path.is_file() and "__pycache__" not in path.parts
    }
    assert present, "No dotfiles found"
    assert sorted(str(path.relative_to(MODULES)) for path in present - declared) == []


def test_home_files_are_only_those_with_no_system_place(build: Build) -> None:
    """NosArch's config goes outside the home folder, so the user's files there override it and are never overwritten.

    Add a path here only for an app that reads nowhere else, or for a file that is the user's own data.
    """
    home: str = "/home/alice/"
    found: set[str] = {target.removeprefix(home) for _, target, _, _ in _declared(build()) if target.startswith(home)}
    found = {path for path in found if not path.startswith(".local/share/nosarch/current-theme/")}
    assert sorted(found) == [
        ".bash_profile",
        ".bashrc",  # Only /etc/bash.bashrc is system-wide, and the bash package owns it. Users add to ~/.bashrc.d
        ".bashrc.d/dev.bashrc",
        ".bashrc.d/homebrew.bashrc",
        ".config/btop/btop.conf",  # btop has no system-wide config
        ".config/ghostty/config",  # Nor has Ghostty. The user's config.ghostty is read after it
        ".config/hypr/xdph.conf",  # The portal reads only this path
        ".config/obsidian/user-flags.conf",
        ".config/yay/config.json",
        "Codespace/Language-Tooling/.npmrc",
        "Codespace/Language-Tooling/.trackerignore",
        "Codespace/Tries/.trackerignore",
        "Templates/Textfile.txt",
    ]


def test_only_theming_declares_whole_directories(build: Build) -> None:
    """A directory declaration ships whatever is in the tree, editor backups included. Name files one by one."""
    assert [module.name for module in build().modules if module.directories()] == ["theming"]


def test_custom_packages_end_in_nosarch(build: Build) -> None:
    """AUR helpers key off the name: a custom `cursor-cli` would be replaced by the AUR package of that name."""
    for module in build().modules:
        for name in nosarch.engine.module.declarations(module)["custom"]:
            assert name.endswith("-nosarch"), f"{module.name} declares custom package {name!r}"


def test_module_names_are_stable(build: Build) -> None:
    """Renaming a module is a removal plus an addition to the engine.

    `on_disable` does not run, changes `on_change` has not seen are dropped, and `on_enable` runs again with every
    package and unit reported as new. Edit MODULE_NAMES only when adding a module, or when that is what you want.
    """
    setup: nosarch.engine.Setup = build()
    assert sorted(module.name for module in setup.modules) == sorted(MODULE_NAMES)


def test_apply_module_runs_last(build: Build) -> None:
    """Its `after_update` runs what the other modules requested, so it has to be registered after all of them."""
    assert build().modules[-1].name == "apply"


def test_switched_off_modules_stay_registered(build: Build) -> None:
    """The engine only calls `on_disable` on a module it was given with `enabled=False`."""
    setup: nosarch.engine.Setup = build(enabled=False)
    registered: set[str] = {module.name for module in [*setup.modules, *setup.disabled_modules]}
    with_teardown: set[str] = {
        module.name for module in build().modules if type(module).on_disable is not nosarch.engine.Module.on_disable
    }
    assert with_teardown - registered == set()


class _Recorded(nosarch.engine.Changes):
    """Answers no to every question and remembers which paths were asked about."""

    def __init__(self) -> None:
        super().__init__()
        self.files: set[str] = set()
        self.directories: set[str] = set()

    def files_changed(self, *paths: str) -> bool:
        self.files.update(paths)
        return False

    def files_changed_in_dirs(self, *target_dirs: str) -> bool:
        self.directories.update(target_dirs)
        return False


def test_on_change_only_asks_about_declared_paths(build: Build) -> None:
    """A typo in a path given to `files_changed` means the hook never fires, with no error."""
    setup: nosarch.engine.Setup = build()
    targets: set[str] = {target for _, target, _, _ in _declared(setup)}
    changes: _Recorded = _Recorded()
    for module in setup.modules:
        module.on_change(changes)

    # Asked about and declared by no module, so these cannot change on a normal run.
    unmanaged: set[str] = {"/etc/systemd/system.conf"}
    assert sorted(changes.files - targets - unmanaged) == []
    unused: list[str] = [
        directory
        for directory in changes.directories
        if not any(target.startswith(f"{directory}/") for target in targets)
    ]
    assert sorted(unused) == []
