from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import nosarch.engine.changes
import nosarch.engine.module
import nosarch.engine.state


@dataclass(frozen=True)
class User:
    """An account. groups is the full supplementary list; system matters only when the account is created."""

    username: str
    group: str | None = None
    home: str | None = None
    shell: str | None = None
    groups: tuple[str, ...] = ()
    system: bool = False


@dataclass
class AurSettings:
    build_user: str = "nobody"
    clean_chroot: bool = True
    build_dir: str = "/var/cache/nosarch/build"
    # Built packages are kept: a clean chroot starts empty, so a foreign dependency is handed to it as a file, and
    # without the cache it would be rebuilt whenever something depending on it is.
    package_cache_dir: str = "/var/cache/nosarch/packages"
    ignored: set[str] = field(default_factory=set)
    custom_pkgbuild_dir: Callable[[str, bool], str | None] | None = None
    upgrade_devel: bool = False
    confirm_builds: bool = True


@dataclass
class Setup:
    """Everything the definition code declares."""

    modules: list[nosarch.engine.module.Module] = field(default_factory=list)
    disabled_modules: list[nosarch.engine.module.Module] = field(default_factory=list)
    users: list[User] = field(default_factory=list)
    steps: list[str] = field(default_factory=lambda: ["users", "files", "pacman", "aur", "systemd"])
    aur: AurSettings = field(default_factory=AurSettings)
    homebrew_user: str | None = None

    def add(self, module: nosarch.engine.module.Module, enabled: bool = True) -> None:
        # The name keys a module's declarations and its state, so a second module by that name would replace the first.
        if any(existing.name == module.name for existing in [*self.modules, *self.disabled_modules]):
            raise ValueError(f"Two modules are named '{module.name}'.")

        if enabled:
            self.modules.append(module)
        else:
            self.disabled_modules.append(module)


@dataclass
class Context:
    setup: Setup
    state: nosarch.engine.state.State
    dry_run: bool
    declarations: dict[str, dict[str, Any]] = field(default_factory=dict)
    changes: dict[str, nosarch.engine.changes.Changes] = field(default_factory=dict)

    def changes_for(self, module: str) -> nosarch.engine.changes.Changes:
        return self.changes.setdefault(module, nosarch.engine.changes.Changes())

    def declared(self, kind: str) -> Any:
        return nosarch.engine.module.collect(kind, self.declarations)
