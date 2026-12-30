import os
import shutil
from pathlib import Path
from typing import override

import nosarch.definition.shared.dotfiles
import nosarch.definition.shared.leftovers
import nosarch.engine
import nosarch.engine.output
from nosarch.engine import File
from nosarch.engine.steps import pacman

# The .flatpakrepo file is Flathub's remote description. Kept in step with the pacman hook
# at /etc/pacman.d/hooks/10-flatpak-flathub.hook, which runs the same command.
_FLATHUB_REPO = "https://dl.flathub.org/repo/flathub.flatpakrepo"


class FlatpakModule(nosarch.engine.Module):
    """
    Installs the Flatpak runtime and prepares what the `flatpak` step drives.

    A module of its own because Flatpak needs more than a package: the runtime leaves every app's data on disk when it
    goes, so switching Flatpak off has to offer to clean that up. Enabling it also adds the Flathub remote, which is
    what install and search look at.
    """

    def __init__(self, username: str) -> None:
        super().__init__(name="flatpak")
        self._username: str = username

    @override
    def files(self) -> dict[str, File]:
        # nosarch-package sources the library when it exists and skips Flatpak when it does not, which is how the CLI
        # follows this module being enabled or disabled. The hook adds Flathub on the run that installs flatpak.
        return nosarch.definition.shared.dotfiles.Dotfiles(nosarch.definition.shared.dotfiles.beside(__file__)).files(
            "/usr/local/bin/util/package/flatpak.sh", "/etc/pacman.d/hooks/10-flatpak-flathub.hook"
        )

    @pacman.packages
    def flatpak_runtime(self) -> set[str]:
        return {"flatpak"}

    @override
    def before_update(self) -> None:
        # before_update runs before pacman, so the run that first installs flatpak has no binary yet. The hook
        # covers that run. This covers every later run, and a machine where flatpak was already installed.
        if shutil.which("flatpak") is None:
            return

        _ = nosarch.engine.run(["flatpak", "remote-add", "--if-not-exists", "--system", "flathub", _FLATHUB_REPO])

    # Runs before the pacman step, so the runtime is still installed and can uninstall the apps itself.
    @override
    def on_disable(self) -> None:
        home: Path = Path("/home") / self._username
        system_dir: Path = Path("/var/lib/flatpak")
        apps_dir: Path = home / ".local/share/applications"

        data_paths: list[Path] = [
            system_dir,  # The system install, which also holds system-wide app data
            home / ".local/share/flatpak",  # Per-user install
            home / ".var/app",  # Per-user app data, which `flatpak uninstall` never touches
        ]
        export_dirs: tuple[str, ...] = (str(system_dir / "exports"), str(home / ".local/share/flatpak/exports"))

        # Flatpak apps register themselves by symlinking into `exports/share/applications`. Uninstalling and deleting
        # remove the export dirs but not the links, so gather the links that point there before either.
        candidates: list[Path] = []
        if apps_dir.is_dir():
            for entry in sorted(apps_dir.iterdir()):
                if not entry.is_symlink():
                    continue
                if os.readlink(entry).startswith(export_dirs):
                    candidates.append(entry)

        present: list[Path] = nosarch.definition.shared.leftovers.existing(data_paths)

        if not nosarch.definition.shared.leftovers.confirm_delete(
            "Flatpak is disabled, but its apps and data are still on disk:",
            present,
            desktop_entries=candidates,
            warning="Deleting them uninstalls every Flatpak app and deletes its settings and data. This cannot be undone.",
            question="Delete all Flatpak apps and data?",
        ):
            return

        # Uninstall with Flatpak first so it drops its own runtimes and export entries before the directories go.
        # `--assumeyes`: the question above was the confirmation, and a "no" to a second one from Flatpak would not stop
        # the directories being deleted. `check=False` because anything this fails to remove is deleted by path below.
        if shutil.which("flatpak") is not None:
            uninstall: list[str] = ["flatpak", "uninstall", "--all", "--assumeyes"]
            _ = nosarch.engine.run([*uninstall, "--system"], check=False)
            _ = nosarch.engine.run([*uninstall, "--user"], user=self._username, check=False)

        nosarch.definition.shared.leftovers.delete(present)

        # Only the links broken by what was just removed.
        for entry in candidates:
            if entry.is_symlink() and not entry.exists():
                entry.unlink(missing_ok=True)

        nosarch.engine.output.print_info("Deleted Flatpak data.")
