from pathlib import Path
from typing import override

import nosarch.definition.shared.dotfiles
import nosarch.definition.shared.leftovers
import nosarch.engine
import nosarch.engine.output
from nosarch.engine import File, Symlink
from nosarch.engine.steps import aur, systemd


class SnapModule(nosarch.engine.Module):
    """
    Installs snapd and prepares what the `snap` step drives.

    snapd comes from the AUR. `snapd.socket` launches the daemon when a snap command asks for it, and
    `snapd.apparmor.service` loads the AppArmor profiles that confine snaps.

    A module of its own, like Homebrew's, because Snap needs more than a package and a service: it also needs a link
    in place before a classic snap can install, and teardown when it is switched off.
    """

    def __init__(self, username: str) -> None:
        super().__init__(name="snap")
        self._username: str = username

    @override
    def files(self) -> dict[str, File]:
        # nosarch-package sources this when it exists and skips Snap when it does not, which is how the CLI follows
        # this module being enabled or disabled.
        return nosarch.definition.shared.dotfiles.Dotfiles(nosarch.definition.shared.dotfiles.beside(__file__)).files(
            "/usr/local/bin/util/package/snap.sh"
        )

    @override
    def symlinks(self) -> dict[str, str | Symlink]:
        # Classic-confined snaps resolve their files under /snap, which snapd does not ship.
        #
        # The files step creates the link without checking that the target exists, so this is fine even on the run that
        # installs snapd: /var/lib/snapd/snap only appears once snapd does, and nothing reads /snap until the snap
        # step, which runs after. Disabling the module drops the declaration and the files step removes the
        # link.
        return {"/snap": "/var/lib/snapd/snap"}

    @aur.packages
    def snapd(self) -> set[str]:
        return {"snapd"}

    @systemd.units
    def snap_services(self) -> set[str]:
        return {"snapd.socket", "snapd.apparmor.service"}

    # Runs before the AUR step, so snapd would still be installed.
    @override
    def on_disable(self) -> None:
        userhome: Path = Path("/home") / self._username

        paths: list[Path] = [
            Path("/var/lib/snapd"),  # The system install
            Path("/snap"),  # The link above, pointing into it
            userhome / "snap",  # Per-user app data, for system-wide snaps too
        ]
        present: list[Path] = nosarch.definition.shared.leftovers.existing(paths)

        if not nosarch.definition.shared.leftovers.confirm_delete(
            "Snap is disabled, but its data is still on disk.",
            present,
            warning="Deleting them also deletes every Snap app's settings and data. This cannot be undone.",
            question="Delete all Snap data?",
        ):
            return

        # Snapd holds squashfs mounts of its own. Stopping the socket tears the daemon down so the directories
        # underneath are not in use. There is no `snap remove --all`, so the snaps go with the directories.
        _ = nosarch.engine.run(["systemctl", "stop", "snapd.socket"], check=False)

        nosarch.definition.shared.leftovers.delete(present)
        nosarch.engine.output.print_info("Deleted Snap data.")
