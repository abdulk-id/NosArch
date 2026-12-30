import shutil
from pathlib import Path
from typing import override

import nosarch.definition.shared.apply
import nosarch.definition.shared.dotfiles
import nosarch.engine
import nosarch.engine.output
from nosarch.definition.user_config import UserConfigReader
from nosarch.engine import File
from nosarch.engine.steps import aur, pacman, systemd

# The command each editor puts on PATH, for `EDITOR` and `VISUAL`. JetBrains IDEs have none.
_EDITOR_COMMANDS: dict[str, str] = {
    "code-oss": "code",
    "codium": "codium",
    "neovim": "nvim",
    "vscode": "code",
    "zed": "zeditor",
}
# `nano` is installed by the system module.
_FALLBACK_EDITOR: str = "nano"


def default_editor(editors: list[str]) -> str:
    """The command of the first configured editor that has one, or `nano` when none does."""
    for editor in editors:
        if editor in _EDITOR_COMMANDS:
            return _EDITOR_COMMANDS[editor]
    return _FALLBACK_EDITOR


class DevSetupModule(nosarch.engine.Module):
    def __init__(self, user_config_reader: UserConfigReader) -> None:
        super().__init__(name="dev_setup")

        self._user_config: UserConfigReader = user_config_reader
        self._username: str = self._user_config.user.username
        self._editors: list[str] = self._user_config.setups.dev.editors

        self._dotfiles: nosarch.definition.shared.dotfiles.Dotfiles = nosarch.definition.shared.dotfiles.Dotfiles(
            nosarch.definition.shared.dotfiles.root_beside(__file__)
        )
        self._userhome_dotfiles: nosarch.definition.shared.dotfiles.UserhomeDotfiles = (
            nosarch.definition.shared.dotfiles.UserhomeDotfiles(
                nosarch.definition.shared.dotfiles.root_beside(__file__), self._username
            )
        )

    def _bootstrap_lazyvim(self) -> None:
        """Install the LazyVim starter once, leaving ~/.config/nvim unmanaged afterwards."""

        if "neovim" not in self._editors:
            return

        nvim_config: Path = self._userhome() / ".config" / "nvim"

        # An existing config belongs to the user, so only install lazyvim when the directory is absent.
        if nvim_config.exists() or nvim_config.is_symlink():
            return

        _ = nosarch.engine.run(
            ["git", "clone", "--depth", "1", "https://github.com/LazyVim/starter", str(nvim_config)],
            user=self._username,
        )
        _ = nosarch.engine.run(["rm", "-rf", str(nvim_config / ".git")], user=self._username)

    @override
    def on_change(self, changes: nosarch.engine.Changes) -> None:
        home: str = f"/home/{self._username}"

        if changes.files_changed_in_dirs(f"{home}/.config/hypr"):
            nosarch.definition.shared.apply.reload_hyprland()

        if changes.files_changed_in_dirs(f"{home}/.config/environment.d"):
            # Read by `systemd-environment-d-generator` when the user manager starts.
            nosarch.definition.shared.apply.request_logout("development environment variables")

        if changes.files_changed("/etc/mise/conf.d/nosarch.toml") or changes.package_changed("mise", kinds=("pacman",)):
            # The environment from `environment.d` is not in a hook's environment, so the data directory is passed.
            mise_environment: dict[str, str] = {"MISE_DATA_DIR": self._mise_data_dir()}
            _ = nosarch.engine.run(["mise", "install"], user=self._username, env=mise_environment)
            _ = nosarch.engine.run(["mise", "prune"], user=self._username, env=mise_environment)

        if changes.package_changed("neovim", kinds=("pacman",)):
            self._bootstrap_lazyvim()

    def _userhome(self) -> Path:
        return Path("/home") / self._username

    def _mise_data_dir(self) -> str:
        # The same directory as `MISE_DATA_DIR` in environment.d/dev.conf.
        return f"/home/{self._username}/Codespace/Language-Tooling/mise"

    @override
    def on_disable(self) -> None:
        # `mise implode` also removes /usr/bin/mise and /usr/local/share/mise, which pacman owns, and it asks
        # before it does. Delete what mise keeps in the user's home instead.
        userhome: Path = self._userhome()

        paths: list[Path] = [
            Path(self._mise_data_dir()),  # The data directory from `environment.d/dev.conf`: every installed tool
            userhome / ".local/share/mise",  # The default data directory, used when that variable is not set
            userhome / ".local/state/mise",  # Trust records and tracked configs
            userhome / ".cache/mise",  # Downloads and the plugin cache
        ]
        present: list[Path] = [p for p in paths if p.exists() or p.is_symlink()]

        if not present:
            return

        nosarch.engine.output.print_warning("Development setup is disabled, but mise's data is still on disk.")
        nosarch.engine.output.print_list("These paths can be deleted:", [str(p) for p in present], one_per_line=True)
        nosarch.engine.output.print_warning(
            "Deleting them also deletes every language tool mise installed. This cannot be undone."
        )

        # Without a terminal nothing is asked, so the data stays.
        if not nosarch.engine.output.prompt_confirm("Delete all mise data?", default=False):
            return

        for path in present:
            if path.is_symlink() or path.is_file():
                path.unlink(missing_ok=True)
            elif path.is_dir():
                shutil.rmtree(path, ignore_errors=True)

        nosarch.engine.output.print_info("Deleted mise data.")

    @override
    def file_variables(self) -> dict[str, str]:
        return {"%USER%": self._username, "%EDITOR%": default_editor(self._editors)}

    @override
    def files(self) -> dict[str, File]:
        files: dict[str, File] = {}

        # ~/ files
        files.update(
            self._userhome_dotfiles.files(
                "/.bashrc.d/dev.bashrc",
                "/.config/environment.d/dev.conf",
                "/Codespace/Language-Tooling/.npmrc",
                "/Codespace/Language-Tooling/.trackerignore",
                "/Codespace/Tries/.trackerignore",
            )
        )

        if "jetbrains" in self._editors:
            files.update(self._userhome_dotfiles.files("/.config/hypr/app-windows/jetbrains.lua"))

        if "zed" in self._editors:
            files.update(self._userhome_dotfiles.files("/.config/hypr/app-windows/zed.lua"))

        # Hiding unneeded desktop entries
        files.update(
            self._userhome_dotfiles.files(
                "/.local/share/applications/cmake-gui.desktop", "/.local/share/applications/lstopo.desktop"
            )
        )

        # /etc files
        files.update(
            self._dotfiles.files(
                "/etc/containers/registries.conf.d/01-registries.conf",
                "/etc/containers/registries.conf.d/10-unqualified-search-registries.conf",
                "/etc/mise/conf.d/nosarch.toml",
            )
        )

        # /usr files
        files.update(self._dotfiles.files("/usr/local/bin/nosarch/nosarch-dev", permissions=0o755))

        return files

    @pacman.packages
    def pkgs(self) -> set[str]:
        pkgs: set[str] = {
            "bash-completion",
            "cmake",
            "github-cli",
            "lazygit",
            "llvm",
            "mise",  # Language tooling manager
            "meson",
            "ninja",
            "podman",
            "podman-compose",
            "podman-docker",
            "podman-desktop",
        }

        # Code Editors
        if self._editors.__contains__("neovim"):
            pkgs.update({"ast-grep", "luarocks", "neovim", "tectonic"})

        if self._editors.__contains__("code-oss"):
            pkgs.add("code")

        if self._editors.__contains__("zed"):
            pkgs.add("zed")

        return pkgs

    @aur.packages
    def aur_pkgs(self) -> set[str]:
        aur_pkgs: set[str] = set()

        if "codium" in self._editors:
            aur_pkgs.add("vscodium-bin")

        if "jetbrains" in self._editors:
            aur_pkgs.add("jetbrains-toolbox")

        if "vscode" in self._editors:
            aur_pkgs.add("visual-studio-code-bin")

        return aur_pkgs

    @systemd.user_units
    def desktop_user_services(self) -> dict[str, set[str]]:
        return {f"{self._username}": {"podman.socket"}}
