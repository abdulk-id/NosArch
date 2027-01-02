from typing import override

import nosarch.definition.shared.apply
import nosarch.definition.shared.dotfiles
import nosarch.definition.shared.paths
import nosarch.engine
from nosarch.definition.user_config import UserConfigReader
from nosarch.engine import File
from nosarch.engine.steps import pacman


class CreativeSetupModule(nosarch.engine.Module):
    def __init__(self, user_config_reader: UserConfigReader) -> None:
        super().__init__(name="creative_setup")

        self._user_config: UserConfigReader = user_config_reader
        self._username: str = self._user_config.user.username

        self._dotfiles: nosarch.definition.shared.dotfiles.Dotfiles = nosarch.definition.shared.dotfiles.Dotfiles(
            nosarch.definition.shared.dotfiles.beside(__file__)
        )

    @override
    def files(self) -> dict[str, File]:
        return self._dotfiles.files(f"{nosarch.definition.shared.paths.HYPR_DIR}/app-windows/davinci.lua")

    @override
    def on_change(self, changes: nosarch.engine.Changes) -> None:
        if changes.files_changed_in_dirs(nosarch.definition.shared.paths.HYPR_DIR):
            nosarch.definition.shared.apply.reload_hyprland()

    @pacman.packages
    def pkgs(self) -> set[str]:
        return {"obs-studio"}
