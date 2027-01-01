import os
import pwd
from typing import override

import nosarch.definition.modules.desktop.mimeapps_list
import nosarch.definition.modules.desktop.theming
import nosarch.definition.shared.apply
import nosarch.definition.shared.dotfiles
import nosarch.definition.shared.hardware.chassis_type
import nosarch.definition.shared.hardware.gpu_vendor
import nosarch.engine
from nosarch.definition.user_config import UserConfigReader
from nosarch.engine import File
from nosarch.engine.steps import aur, pacman, systemd

_NVIDIA_VENDORS: set[str] = {
    nosarch.definition.shared.hardware.gpu_vendor.NVIDIA_GSP,
    nosarch.definition.shared.hardware.gpu_vendor.NVIDIA_NON_GSP,
}


# The `Name` of each Lua menu, which is not always its filename.
_LAUNCHER_MENUS: tuple[str, ...] = (
    "capture",
    "help",
    "home",
    "installing",
    "main",
    "packages",
    "power-profiles",
    "record",
    "restart",
    "security",
    "session",
    "settings",
    "share",
    "wellbeing",
)


class DesktopModule(nosarch.engine.Module):
    def __init__(self, user_config_reader: UserConfigReader) -> None:
        super().__init__(name="desktop")

        self._user_config: UserConfigReader = user_config_reader
        self._username: str = self._user_config.user.username
        self._gpu_vendors: set[str] = nosarch.definition.shared.hardware.gpu_vendor.get_gpu_vendors()

        self._dotfiles: nosarch.definition.shared.dotfiles.Dotfiles = nosarch.definition.shared.dotfiles.Dotfiles(
            nosarch.definition.shared.dotfiles.beside(__file__)
        )
        self._userhome_dotfiles: nosarch.definition.shared.dotfiles.UserhomeDotfiles = (
            nosarch.definition.shared.dotfiles.UserhomeDotfiles(
                nosarch.definition.shared.dotfiles.beside(__file__), self._username
            )
        )

    @override
    def file_variables(self) -> dict[str, str]:
        return dict(nosarch.definition.modules.desktop.theming.get_current_theme())

    @override
    def before_update(self) -> None:
        # xdg-user-dirs-update treats a configured directory that is not there as one the user deleted,
        # and rewrites that line to $HOME. The directories have to exist before the first login.
        home: str = f"/home/{self._username}"
        if not os.path.isdir(home):
            return
        try:
            account: pwd.struct_passwd = pwd.getpwnam(self._username)
        except KeyError:
            return
        for name in (
            "Desktop",
            "Downloads",
            "Templates",
            "Public",
            "Documents",
            "Music",
            "Pictures",
            "Videos",
            "Projects",
        ):
            path: str = os.path.join(home, name)
            if os.path.isdir(path):
                continue
            os.makedirs(path, mode=0o755)
            os.chown(path, account.pw_uid, account.pw_gid)

    @override
    def files(self) -> dict[str, File]:
        files: dict[str, File] = {}

        # ~/ files
        files.update(self._userhome_dotfiles.files("/Templates/Textfile.txt"))

        # ~/.config files that need a change applied after they are written
        files.update(
            self._userhome_dotfiles.files(
                "/.config/environment.d/defaults.conf",
                "/.config/hypr/app-windows/1password.lua",
                "/.config/hypr/app-windows/bitwarden.lua",
                "/.config/hypr/app-windows/browsers.lua",
                "/.config/hypr/app-windows/chromium.lua",
                "/.config/hypr/app-windows/core.lua",
                "/.config/hypr/app-windows/firefox.lua",
                "/.config/hypr/app-windows/localsend.lua",
                "/.config/hypr/app-windows/qemu.lua",
                "/.config/hypr/app-windows/spotify.lua",
                "/.config/hypr/binds/hyprbinds.lua",
                "/.config/hypr/binds/mediabinds.lua",
                "/.config/hypr/binds/userbinds.lua",
                "/.config/hypr/autostart.lua",
                "/.config/hypr/hypridle.conf",
                "/.config/hypr/hyprland.lua",
                "/.config/hypr/hyprpaper.conf",
                "/.config/hypr/hyprsunset.conf",
                "/.config/hypr/input.lua",
                "/.config/hypr/looknfeel.lua",
                "/.config/hypr/permissions.lua",
                "/.config/hypr/app-permissions/nosarch.lua",
                "/.config/hypr/windows.lua",
                "/.config/hypr/xdph.conf",
                "/.config/swaync/config.json",
                "/.config/swaync/style.css",
                "/.config/swayosd/config.toml",
                "/.config/swayosd/style.css",
                "/.config/systemd/user/nosarch-eyesight-reminder.service",
                "/.config/systemd/user/nosarch-eyesight-reminder.timer",
                "/.config/systemd/user/elephant.service",
                "/.config/systemd/user/swayosd.service",
                "/.config/uwsm/env",
                "/.config/uwsm/env-hyprland",
                "/.config/uwsm/fcitx",
                "/.config/uwsm/wayland",
                "/.config/walker/config.toml",
                "/.config/walker/themes/nosarch/layout.xml",
                "/.config/walker/themes/nosarch/style.css",
                "/.config/walker/themes/nosarch-apps/style.css",
                "/.config/waybar/config.jsonc",
                "/.config/xdg-desktop-portal/portals.conf",
            )
        )

        # ~/.config files applied by the process that reads them
        files.update(
            self._userhome_dotfiles.files(
                "/.config/btop/btop.conf",
                "/.config/elephant/menus/capture.lua",
                "/.config/elephant/menus/help.lua",
                "/.config/elephant/menus/home.lua",
                "/.config/elephant/menus/installing.lua",
                "/.config/elephant/menus/main.lua",
                "/.config/elephant/menus/packages.lua",
                "/.config/elephant/menus/power.lua",
                "/.config/elephant/menus/record.lua",
                "/.config/elephant/menus/restart.lua",
                "/.config/elephant/menus/security.lua",
                "/.config/elephant/menus/session.lua",
                "/.config/elephant/menus/settings.lua",
                "/.config/elephant/menus/share.lua",
                "/.config/elephant/menus/wellbeing.lua",
                "/.config/elephant/desktopapplications.toml",
                "/.config/elephant/menus.toml",
                "/.config/elephant/websearch.toml",
                "/.config/ghostty/config",
                "/.config/ghostty/theme.conf",
                "/.config/gtk-3.0/settings.ini",
                "/.config/gtk-4.0/settings.ini",
                "/.config/hypr/.luarc.json",
                "/.config/hypr/application-style.conf",
                "/.config/hypr/hyprlock.conf",
                "/.config/hypr/hyprqt6engine.conf",
                "/.config/hypr/hyprtoolkit.conf",
                "/.config/hyprland-preview-share-picker/config.yaml",
                "/.config/hyprland-preview-share-picker/style.css",
                "/.config/satty/config.toml",
                "/.config/user-dirs.dirs",
                "/.config/xdg-terminals.list",
                "/.config/waybar/style.css",  # waybar's stylesheet reloads on its own, `reload_style_on_change` is set.
            )
        )

        # Walker only loads item_<provider>.xml, so each provider in the default search gets the same row.
        row: File = self._userhome_dotfiles.files("/.config/walker/themes/nosarch/item.xml").popitem()[1]
        apps_row: str = "/.config/walker/themes/nosarch/item_desktopapplications.xml"
        themes: str = f"/home/{self._username}/.config/walker/themes"
        files.update({f"{themes}/nosarch/item_menus-{menu}.xml": row for menu in _LAUNCHER_MENUS})
        files[f"{themes}/nosarch/item_websearch.xml"] = row
        files.update(self._userhome_dotfiles.files(apps_row))
        # The Applications menu has no use for the "Applications" under each app.
        files[f"{themes}/nosarch-apps/item_desktopapplications.xml"] = row

        # The Applications menu's theme shares the layout, and differs in its stylesheet and rows.
        layout: File = files[f"/home/{self._username}/.config/walker/themes/nosarch/layout.xml"]
        files[f"/home/{self._username}/.config/walker/themes/nosarch-apps/layout.xml"] = layout

        # ~/.local/ files
        files.update(
            self._userhome_dotfiles.files(
                "/.local/share/applications/nosarch-appimage-installer.desktop",
                "/.local/share/nautilus-python/extensions/localsend-share.py",
                "/.local/share/nautilus-python/extensions/open-in-terminal.py",
            )
        )
        files.update(
            {
                f"/home/{self._username}/.local/share/applications/mimeapps.list": File(
                    content=nosarch.definition.modules.desktop.mimeapps_list.render_mimeapps(
                        self._user_config.setups.dev
                    ),
                    owner=f"{self._username}",
                )
            }
        )

        # Hiding unneeded desktop entries
        files.update(
            self._userhome_dotfiles.files(
                "/.local/share/applications/fcitx5-configtool.desktop",
                "/.local/share/applications/hyprmoncfg.desktop",
                "/.local/share/applications/qv4l2.desktop",
                "/.local/share/applications/qvidcap.desktop",
                "/.local/share/applications/uuctl.desktop",
                "/.local/share/applications/wiremix.desktop",
                "/.local/share/applications/xgps.desktop",
                "/.local/share/applications/xgpsspeed.desktop",
            )
        )

        # /usr files
        files.update(self._dotfiles.files("/usr/share/glib-2.0/schemas/90-nosarch-localsearch.gschema.override"))
        files.update(self._dotfiles.files("/usr/share/wayland-sessions/nosarch/nosarch-hyprland.desktop"))

        ## NosArch scripts
        files.update(
            self._dotfiles.files(
                "/usr/local/bin/nosarch/nosarch-capture",
                "/usr/local/bin/nosarch/nosarch-launch-app",
                "/usr/local/bin/nosarch/nosarch-launch-tui",
                "/usr/local/bin/nosarch/nosarch-launcher",
                "/usr/local/bin/nosarch/nosarch-record",
                "/usr/local/bin/nosarch/nosarch-restart",
                "/usr/local/bin/nosarch/nosarch-share",
                "/usr/local/bin/nosarch/nosarch-toggle",
                "/usr/local/bin/nosarch/nosarch-wellbeing",
                "/usr/local/bin/util/detect-screen-sharing.sh",
                permissions=0o755,  # Make executable
            )
        )

        # Conditional files
        ## Nvidia config
        def get_nvidia_uwsm_user_config() -> str:
            # These variables send every GLX and VA-API client to the NVIDIA GPU. On a machine with another GPU
            # the integrated one drives the display, and the NVIDIA GPU is used for offload.
            if self._gpu_vendors - _NVIDIA_VENDORS:
                return ""
            if nosarch.definition.shared.hardware.gpu_vendor.NVIDIA_GSP in self._gpu_vendors:
                return "export NVD_BACKEND=direct\nexport LIBVA_DRIVER_NAME=nvidia\nexport __GLX_VENDOR_LIBRARY_NAME=nvidia"
            return "export NVD_BACKEND=egl\nexport __GLX_VENDOR_LIBRARY_NAME=nvidia"

        if self._gpu_vendors & _NVIDIA_VENDORS:
            files.update(self._dotfiles.files("/etc/mkinitcpio.conf.d/nvidia.conf", "/etc/modprobe.d/nvidia.conf"))
            files.update(
                {
                    f"/home/{self._username}/.config/uwsm/env-nvidia": File(
                        content=get_nvidia_uwsm_user_config(), owner=f"{self._username}"
                    )
                }
            )

        return files

    @override
    def on_change(self, changes: nosarch.engine.Changes) -> None:
        home: str = f"/home/{self._username}"

        if changes.files_changed_in_dirs(f"{home}/.config/systemd/user"):
            nosarch.definition.shared.apply.reload_user_systemd(self._username)
            nosarch.definition.shared.apply.try_restart_eyesight_timer(self._username)

        if changes.files_changed("/usr/share/glib-2.0/schemas/90-nosarch-localsearch.gschema.override"):
            nosarch.definition.shared.apply.rebuild_gsettings()

        if changes.files_changed_in_dirs(f"{home}/.config/hypr"):
            nosarch.definition.shared.apply.reload_hyprland()

        if changes.files_changed(f"{home}/.config/waybar/config.jsonc"):
            nosarch.definition.shared.apply.reload_waybar()

        if changes.files_changed(f"{home}/.config/swaync/config.json"):
            nosarch.definition.shared.apply.reload_swaync_config()

        if changes.files_changed(f"{home}/.config/swaync/style.css"):
            nosarch.definition.shared.apply.reload_swaync_style()

        # Both files are read once, when the portal starts.
        if changes.files_changed(f"{home}/.config/hypr/xdph.conf", f"{home}/.config/xdg-desktop-portal/portals.conf"):
            nosarch.definition.shared.apply.restart_desktop_portal()

        # These have no reload command. Restart the user service.
        if changes.files_changed(f"{home}/.config/hypr/hypridle.conf"):
            nosarch.definition.shared.apply.restart_hypridle()

        if changes.files_changed(f"{home}/.config/hypr/hyprpaper.conf"):
            nosarch.definition.shared.apply.restart_hyprpaper()

        if changes.files_changed(f"{home}/.config/hypr/hyprsunset.conf"):
            nosarch.definition.shared.apply.restart_hyprsunset()

        if changes.files_changed_in_dirs(f"{home}/.config/walker"):
            nosarch.definition.shared.apply.restart_walker()

        if changes.files_changed_in_dirs(f"{home}/.config/swayosd"):
            nosarch.definition.shared.apply.restart_swayosd()

        if changes.files_changed_in_dirs(f"{home}/.local/share/nautilus-python"):
            nosarch.definition.shared.apply.quit_nautilus()

        if changes.files_changed_in_dirs("/etc/mkinitcpio.conf.d"):
            nosarch.definition.shared.apply.rebuild_initramfs()

        if changes.files_changed_in_dirs(f"{home}/.config/environment.d"):
            # Read by `systemd-environment-d-generator` when the user manager starts.
            nosarch.definition.shared.apply.request_logout("environment.d variables")

        if changes.files_changed_in_dirs(f"{home}/.config/uwsm"):
            # Sourced by the compositor at session start.
            nosarch.definition.shared.apply.request_logout("uwsm session environment")

        if changes.files_changed("/etc/modprobe.d/nvidia.conf"):
            # Module options are read when the module is loaded, so only a new boot picks them up.
            nosarch.definition.shared.apply.request_reboot("Nvidia module options")

    @pacman.packages
    def pkgs(self) -> set[str]:
        desktop_set: set[str] = {
            "fcitx5",
            "fcitx5-gtk",
            "fcitx5-qt",
            "ffmpeg",  # Used for webcam recording
            "ghostty",
            "gnome-text-editor",
            "gpu-screen-recorder",  # Used for screen recording
            "grim",  # Screenshot utility
            "hyprcursor",
            "hypridle",
            "hyprland",
            "hyprland-qt-support",
            "hyprlock",
            "hyprpaper",
            "hyprpicker",
            "hyprpolkitagent",
            "hyprsunset",
            "inter-font",
            "noto-fonts",
            "noto-fonts-cjk",
            "noto-fonts-emoji",
            "qt5-wayland",
            "qt6-wayland",
            "quickshell",
            "satty",  # Screenshot annotation tool
            "slurp",  # Region selection tool (used for screenshots)
            "swaync",
            "swayosd",
            "ttf-jetbrains-mono-nerd",
            "uwsm",
            "waybar",
            "wayland",
            "wayland-protocols",
            "wl-clipboard",
            "xdg-desktop-portal",
            "xdg-desktop-portal-gtk",
            "xdg-desktop-portal-hyprland",
        }

        if (
            nosarch.definition.shared.hardware.chassis_type.is_laptop()
            or nosarch.definition.shared.hardware.chassis_type.has_battery()
        ):
            desktop_set.add("brightnessctl")

        config_set: set[str] = {"bluetui"}

        graphics_set: set[str] = set()

        if nosarch.definition.shared.hardware.gpu_vendor.INTEL in self._gpu_vendors:
            graphics_set |= {
                "intel-media-driver",
                "lib32-mesa",
                "lib32-vulkan-intel",
                "libva-intel-driver",
                "libvpl",
                "mesa",
                "mesa-utils",
                "vpl-gpu-rt",
                "vulkan-mesa-layers",
                "vulkan-intel",
            }

        if nosarch.definition.shared.hardware.gpu_vendor.AMD in self._gpu_vendors:
            graphics_set |= {
                "lib32-mesa",
                "lib32-vulkan-radeon",
                "mesa",
                "mesa-utils",
                "vulkan-mesa-layers",
                "vulkan-radeon",
            }

        if nosarch.definition.shared.hardware.gpu_vendor.NVIDIA_GSP in self._gpu_vendors:
            graphics_set |= {"lib32-nvidia-utils", "libva-nvidia-driver", "nvidia-open-dkms", "nvidia-utils"}

        media_set: set[str] = {
            "alsa-utils",  # ALSA utilities
            "pipewire",  # Pipewire audio/video server
            "pipewire-alsa",  # ALSA backend for Pipewire
            "pipewire-jack",  # JACK backend for Pipewire
            "pipewire-pulse",  # PulseAudio backend for Pipewire
            "playerctl",  # Player control utility
            "wireplumber",  # WirePlumber session manager
            "wiremix",  # Audio Mixer TUI
        }

        printer_set: set[str] = {
            "cups",  # CUPS daemon
            "cups-filters",  # Filters for CUPS printing
            "cups-pdf",  # PDF printing support for CUPS
            "system-config-printer",  # System configuration tool for printers
        }

        utilities_set: set[str] = {
            "tesseract",  # OCR tool
            "tesseract-data-eng",  # OCR data for English
            "zenity",  # GUI dialog box from shell commands
        }

        apps_set: set[str] = {
            "celluloid",  # Video player (frontend for mpv)
            "firefox",
            "gnome-calculator",
            "gnome-clocks",
            "gnome-disk-utility",
            "loupe",  # Image viewer
            "nautilus",  # File manager
            "nautilus-python",  # Python bindings for Nautilus extension API; Needed for Custom Actions in Nautilus
            "papers",  # Document viewer
            # seahorse depends on the virtual org.freedesktop.secrets. An unattended install picks the first
            # provider, which is not gnome-keyring, so gnome-keyring-daemon.service would not exist.
            # gnome-keyring also installs gcr-4, which owns gcr-ssh-agent.socket.
            "gnome-keyring",
            "seahorse",  # Password and Keys GUI
        }

        merged_set: set[str] = desktop_set.union(
            config_set, graphics_set, media_set, printer_set, utilities_set, apps_set
        )
        return merged_set

    @aur.packages
    def aur_pkgs(self) -> set[str]:
        desktop_set: set[str] = {
            "elephant-bin",
            "elephant-calc-bin",
            "elephant-clipboard-bin",
            "elephant-desktopapplications-bin",
            "elephant-files-bin",
            "elephant-menus-bin",
            "elephant-providerlist-bin",
            "elephant-runner-bin",
            "elephant-snippets-bin",
            "elephant-websearch-bin",
            "hyprmoncfg",
            "hyprland-preview-share-picker-git",
            "hyprqt6engine",
            "still",
            "walker-bin",
        }

        if nosarch.definition.shared.hardware.gpu_vendor.NVIDIA_NON_GSP in self._gpu_vendors:
            desktop_set |= {"lib32-nvidia-580xx-utils", "nvidia-580xx-dkms", "nvidia-580xx-utils"}

        apps_set: set[str] = {
            "localsend-bin"  # Cross-platform file sharing app
        }

        merged_set: set[str] = desktop_set.union(apps_set)
        return merged_set

    @systemd.units
    def desktop_services(self) -> set[str]:
        return {"cups.socket"}

    @systemd.user_units
    def desktop_user_services(self) -> dict[str, set[str]]:
        desktop_user_services: set[str] = {
            "elephant.service",
            "hyprmoncfgd.service",
            "pipewire.service",
            "pipewire-pulse.service",
            "wireplumber.service",
            "xdg-user-dirs.service",
            "hypridle.service",
            "hyprpaper.service",
            "hyprpolkitagent.service",
            "hyprsunset.service",
            "swaync.service",
            "swayosd.service",
            "waybar.service",
            "nosarch-eyesight-reminder.timer",
        }

        return {f"{self._username}": desktop_user_services}
