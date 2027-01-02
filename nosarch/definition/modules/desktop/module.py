import os
import pwd
from typing import override

import nosarch.definition.modules.desktop.mimeapps_list
import nosarch.definition.modules.desktop.theming
import nosarch.definition.shared.apply
import nosarch.definition.shared.dotfiles
import nosarch.definition.shared.hardware.chassis_type
import nosarch.definition.shared.hardware.gpu_vendor
import nosarch.definition.shared.paths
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
        config: str = nosarch.definition.shared.paths.CONFIG_DIR
        hypr: str = nosarch.definition.shared.paths.HYPR_DIR

        # ~/ files. Only what has no system-wide place: see `test_home_files_are_only_those_with_no_system_place`.
        files.update(
            self._userhome_dotfiles.files(
                "/Templates/Textfile.txt",
                "/.config/btop/btop.conf",
                "/.config/ghostty/config",
                "/.config/hypr/xdph.conf",
            )
        )

        # Where the session and login shells are told to read NosArch's config
        files.update(
            self._dotfiles.files("/usr/lib/environment.d/10-nosarch-xdg.conf", "/etc/profile.d/nosarch-xdg.sh")
        )

        # Config that needs a change applied after it is written
        files.update(
            self._dotfiles.files(
                "/usr/lib/environment.d/20-nosarch-defaults.conf",
                f"{hypr}/app-windows/1password.lua",
                f"{hypr}/app-windows/bitwarden.lua",
                f"{hypr}/app-windows/browsers.lua",
                f"{hypr}/app-windows/chromium.lua",
                f"{hypr}/app-windows/core.lua",
                f"{hypr}/app-windows/firefox.lua",
                f"{hypr}/app-windows/localsend.lua",
                f"{hypr}/app-windows/qemu.lua",
                f"{hypr}/app-windows/spotify.lua",
                f"{hypr}/binds/hyprbinds.lua",
                f"{hypr}/binds/mediabinds.lua",
                f"{hypr}/binds/userbinds.lua",
                f"{hypr}/autostart.lua",
                f"{hypr}/hypridle.conf",
                f"{hypr}/hyprland.lua",
                f"{hypr}/hyprpaper.conf",
                f"{hypr}/hyprsunset.conf",
                f"{hypr}/input.lua",
                f"{hypr}/looknfeel.lua",
                f"{hypr}/permissions.lua",
                f"{hypr}/app-permissions/nosarch.lua",
                f"{hypr}/windows.lua",
                f"{config}/swaync/config.json",
                "/usr/share/nosarch/layered/swaync/style.css",
                f"{config}/swayosd/config.toml",
                "/usr/share/nosarch/layered/swayosd/style.css",
                "/usr/lib/systemd/user/nosarch-eyesight-reminder.service",
                "/usr/lib/systemd/user/nosarch-eyesight-reminder.timer",
                "/usr/lib/systemd/user/elephant.service",
                "/usr/lib/systemd/user/swayosd.service",
                "/usr/lib/systemd/user/swaync.service.d/10-nosarch.conf",
                "/usr/lib/systemd/user/waybar.service.d/10-nosarch.conf",
                f"{config}/uwsm/env",
                f"{config}/uwsm/env-hyprland",
                f"{config}/uwsm/env.d/10-fcitx",
                f"{config}/uwsm/env.d/20-wayland",
                f"{config}/walker/config.toml",
                f"{config}/walker/themes/nosarch/layout.xml",
                f"{config}/walker/themes/nosarch/style.css",
                f"{config}/walker/themes/nosarch-apps/style.css",
                "/usr/share/nosarch/layered/waybar/config.jsonc",
                f"{config}/xdg-desktop-portal/portals.conf",
            )
        )

        # Config applied by the process that reads it
        files.update(
            self._dotfiles.files(
                f"{config}/elephant/desktopapplications.toml",
                f"{config}/elephant/menus.toml",
                f"{config}/elephant/websearch.toml",
                f"{config}/gtk-3.0/settings.ini",
                f"{config}/gtk-4.0/settings.ini",
                f"{hypr}/application-style.conf",
                f"{hypr}/hyprlock.conf",
                f"{hypr}/hyprqt6engine.conf",
                f"{hypr}/hyprtoolkit.conf",
                f"{config}/hyprland-preview-share-picker/config.yaml",
                f"{config}/hyprland-preview-share-picker/style.css",
                f"{config}/satty/config.toml",
                f"{config}/xdg-terminals.list",
                "/usr/share/nosarch/elephant/menus/capture.lua",
                "/usr/share/nosarch/elephant/menus/help.lua",
                "/usr/share/nosarch/elephant/menus/home.lua",
                "/usr/share/nosarch/elephant/menus/installing.lua",
                "/usr/share/nosarch/elephant/menus/main.lua",
                "/usr/share/nosarch/elephant/menus/packages.lua",
                "/usr/share/nosarch/elephant/menus/power.lua",
                "/usr/share/nosarch/elephant/menus/record.lua",
                "/usr/share/nosarch/elephant/menus/restart.lua",
                "/usr/share/nosarch/elephant/menus/security.lua",
                "/usr/share/nosarch/elephant/menus/session.lua",
                "/usr/share/nosarch/elephant/menus/settings.lua",
                "/usr/share/nosarch/elephant/menus/share.lua",
                "/usr/share/nosarch/elephant/menus/wellbeing.lua",
                "/usr/share/nosarch/ghostty/theme",
                # waybar's stylesheet reloads on its own, `reload_style_on_change` is set.
                "/usr/share/nosarch/layered/waybar/style.css",
            )
        )
        # Walker only loads item_<provider>.xml, so each provider in the default search gets the same row.
        themes: str = f"{config}/walker/themes"
        row: File = self._dotfiles.files(f"{themes}/nosarch/item.xml").popitem()[1]
        files.update({f"{themes}/nosarch/item_menus-{menu}.xml": row for menu in _LAUNCHER_MENUS})
        files[f"{themes}/nosarch/item_websearch.xml"] = row
        files.update(self._dotfiles.files(f"{themes}/nosarch/item_desktopapplications.xml"))
        # The Applications menu has no use for the "Applications" under each app.
        files[f"{themes}/nosarch-apps/item_desktopapplications.xml"] = row

        # The Applications menu's theme shares the layout, and differs in its stylesheet and rows.
        files[f"{themes}/nosarch-apps/layout.xml"] = files[f"{themes}/nosarch/layout.xml"]

        files.update(
            {
                f"{config}/mimeapps.list": File(
                    content=nosarch.definition.modules.desktop.mimeapps_list.render_mimeapps(
                        self._user_config.setups.dev
                    ),
                    owner="root",
                )
            }
        )

        files.update(
            self._dotfiles.files(
                "/usr/local/share/applications/nosarch-appimage-installer.desktop",
                "/usr/share/nautilus-python/extensions/localsend-share.py",
                "/usr/share/nautilus-python/extensions/open-in-terminal.py",
            )
        )

        # Hiding unneeded desktop entries
        files.update(
            self._dotfiles.files(
                "/usr/local/share/applications/fcitx5-configtool.desktop",
                "/usr/local/share/applications/hyprmoncfg.desktop",
                "/usr/local/share/applications/qv4l2.desktop",
                "/usr/local/share/applications/qvidcap.desktop",
                "/usr/local/share/applications/uuctl.desktop",
                "/usr/local/share/applications/wiremix.desktop",
                "/usr/local/share/applications/xgps.desktop",
                "/usr/local/share/applications/xgpsspeed.desktop",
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
                "/usr/local/bin/nosarch/nosarch-layered",
                "/usr/local/bin/nosarch/nosarch-record",
                "/usr/local/bin/nosarch/nosarch-restart",
                "/usr/local/bin/nosarch/nosarch-share",
                "/usr/local/bin/nosarch/nosarch-share-picker",
                "/usr/local/bin/nosarch/nosarch-toggle",
                "/usr/local/bin/nosarch/nosarch-wellbeing",
                "/usr/local/bin/util/detect-screen-sharing.sh",
                permissions=0o755,  # Make executable
            )
        )

        # Conditional files
        ## Nvidia config
        def get_nvidia_uwsm_config() -> str:
            # These variables send every GLX and VA-API client to the NVIDIA GPU. On a machine with another GPU
            # the integrated one drives the display, and the NVIDIA GPU is used for offload.
            if self._gpu_vendors - _NVIDIA_VENDORS:
                return ""
            if nosarch.definition.shared.hardware.gpu_vendor.NVIDIA_GSP in self._gpu_vendors:
                return "export NVD_BACKEND=direct\nexport LIBVA_DRIVER_NAME=nvidia\nexport __GLX_VENDOR_LIBRARY_NAME=nvidia"
            return "export NVD_BACKEND=egl\nexport __GLX_VENDOR_LIBRARY_NAME=nvidia"

        if self._gpu_vendors & _NVIDIA_VENDORS:
            files.update(self._dotfiles.files("/etc/mkinitcpio.conf.d/nvidia.conf", "/etc/modprobe.d/nvidia.conf"))
            files.update({f"{config}/uwsm/env.d/30-nvidia": File(content=get_nvidia_uwsm_config(), owner="root")})

        return files

    @override
    def on_change(self, changes: nosarch.engine.Changes) -> None:
        home: str = f"/home/{self._username}"
        config: str = nosarch.definition.shared.paths.CONFIG_DIR
        hypr: str = nosarch.definition.shared.paths.HYPR_DIR
        layered: str = "/usr/share/nosarch/layered"

        if changes.files_changed_in_dirs("/usr/lib/systemd/user"):
            nosarch.definition.shared.apply.reload_systemd()
            nosarch.definition.shared.apply.reload_user_systemd(self._username)
            nosarch.definition.shared.apply.try_restart_eyesight_timer(self._username)

        if changes.files_changed("/usr/share/glib-2.0/schemas/90-nosarch-localsearch.gschema.override"):
            nosarch.definition.shared.apply.rebuild_gsettings()

        if changes.files_changed_in_dirs(hypr) or changes.files_changed(f"{home}/.config/hypr/xdph.conf"):
            nosarch.definition.shared.apply.reload_hyprland()

        if changes.files_changed(f"{layered}/waybar/config.jsonc"):
            nosarch.definition.shared.apply.reload_waybar()

        if changes.files_changed(f"{config}/swaync/config.json"):
            nosarch.definition.shared.apply.reload_swaync_config()

        if changes.files_changed(f"{layered}/swaync/style.css"):
            nosarch.definition.shared.apply.reload_swaync_style()

        # Both files are read once, when the portal starts.
        if changes.files_changed(f"{home}/.config/hypr/xdph.conf", f"{config}/xdg-desktop-portal/portals.conf"):
            nosarch.definition.shared.apply.restart_desktop_portal()

        # These have no reload command. Restart the user service.
        if changes.files_changed(f"{hypr}/hypridle.conf"):
            nosarch.definition.shared.apply.restart_hypridle()

        if changes.files_changed(f"{hypr}/hyprpaper.conf"):
            nosarch.definition.shared.apply.restart_hyprpaper()

        if changes.files_changed(f"{hypr}/hyprsunset.conf"):
            nosarch.definition.shared.apply.restart_hyprsunset()

        if changes.files_changed_in_dirs(f"{config}/walker"):
            nosarch.definition.shared.apply.restart_walker()

        if changes.files_changed_in_dirs(f"{config}/swayosd", f"{layered}/swayosd"):
            nosarch.definition.shared.apply.restart_swayosd()

        if changes.files_changed_in_dirs("/usr/share/nautilus-python"):
            nosarch.definition.shared.apply.quit_nautilus()

        if changes.files_changed_in_dirs("/etc/mkinitcpio.conf.d"):
            nosarch.definition.shared.apply.rebuild_initramfs()

        if changes.files_changed_in_dirs("/usr/lib/environment.d"):
            # Read by `systemd-environment-d-generator` when the user manager starts.
            nosarch.definition.shared.apply.request_logout("environment.d variables")

        if changes.files_changed_in_dirs(f"{config}/uwsm"):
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
