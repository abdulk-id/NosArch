from typing import override

import nosarch.definition.shared.apply
import nosarch.definition.shared.dotfiles
import nosarch.definition.shared.paths
import nosarch.engine
from nosarch.definition.user_config import UserConfigReader
from nosarch.engine import File
from nosarch.engine.steps import aur, pacman


class AISetupModule(nosarch.engine.Module):
    def __init__(self, user_config_reader: UserConfigReader) -> None:
        super().__init__(name="ai_setup")

        self._user_config: UserConfigReader = user_config_reader
        self._username: str = self._user_config.user.username
        self._agents: list[str] = self._user_config.setups.ai.agents
        self._apps: list[str] = self._user_config.setups.ai.apps
        self._control_planes: list[str] = self._user_config.setups.ai.control_planes

        self._dotfiles: nosarch.definition.shared.dotfiles.Dotfiles = nosarch.definition.shared.dotfiles.Dotfiles(
            nosarch.definition.shared.dotfiles.beside(__file__)
        )

    @override
    def file_variables(self) -> dict[str, str]:
        return {"%USER%": self._username}

    @override
    def files(self) -> dict[str, File]:
        files: dict[str, File] = {}

        if "t3code-desktop" in self._control_planes:
            files.update(
                self._dotfiles.files(
                    f"{nosarch.definition.shared.paths.HYPR_DIR}/app-permissions/t3code.lua",
                    f"{nosarch.definition.shared.paths.HYPR_DIR}/binds/t3code.lua",
                )
            )

        return files

    @override
    def on_change(self, changes: nosarch.engine.Changes) -> None:
        if changes.files_changed_in_dirs(nosarch.definition.shared.paths.HYPR_DIR):
            nosarch.definition.shared.apply.reload_hyprland()

    @pacman.packages
    def pkgs(self) -> set[str]:
        pkgs: set[str] = set()

        # Agents
        if "codex" in self._agents:
            pkgs.add("openai-codex")

        if "opencode" in self._agents:
            pkgs.add("opencode")

        if "gemini-cli" in self._agents:
            pkgs.add("gemini-cli")

        # Apps
        if "opencode-desktop" in self._apps:
            pkgs.add("opencode-desktop")

        return pkgs

    @aur.packages
    def aur_pkgs(self) -> set[str]:
        aur_pkgs: set[str] = set()

        # Agents
        if "kilocode" in self._agents:
            aur_pkgs.add("kilo-bin")

        # Control planes
        if "t3code-desktop" in self._control_planes:
            aur_pkgs.add("t3code-nightly-bin")

        return aur_pkgs

    @aur.custom_packages
    def custom_pkgs(self) -> set[str]:
        custom_pkgs: set[str] = set()

        # Agents
        if "antigravity-cli" in self._agents:
            custom_pkgs.add("antigravity-cli-nosarch")

        if "claude-code" in self._agents:
            custom_pkgs.add("claude-code-nosarch")

        if "copilot-cli" in self._agents:
            custom_pkgs.add("github-copilot-cli-nosarch")

        if "grok-build-cli" in self._agents:
            custom_pkgs.add("grok-build-cli-nosarch")

        if "devin-cli" in self._agents:
            custom_pkgs.add("devin-cli-nosarch")

        if "pi" in self._agents:
            custom_pkgs.add("pi-nosarch")

        if "crush" in self._agents:
            custom_pkgs.add("crush-nosarch")

        if "omp" in self._agents:
            custom_pkgs.add("omp-nosarch")

        if "mimocode" in self._agents:
            custom_pkgs.add("mimocode-nosarch")

        if "muse-code" in self._agents:
            custom_pkgs.add("muse-code-nosarch")

        # Apps
        if "chatgpt-desktop" in self._apps:
            custom_pkgs.add("chatgpt-desktop-nosarch")

        if "claude-desktop" in self._apps:
            custom_pkgs.add("claude-desktop-nosarch")

        if "grok-build" in self._apps:
            custom_pkgs.add("grok-build-nosarch")

        if "devin-desktop" in self._apps:
            custom_pkgs.add("devin-desktop-nosarch")

        if "github-copilot-app" in self._apps:
            custom_pkgs.add("github-copilot-app-nosarch")

        # Control planes
        if "openchamber" in self._control_planes:
            custom_pkgs.add("openchamber-nosarch")

        if "t3code-cli" in self._control_planes:
            custom_pkgs.add("t3code-cli-nosarch")

        if "zeron" in self._control_planes:
            custom_pkgs.add("zeron-nosarch")

        return custom_pkgs
