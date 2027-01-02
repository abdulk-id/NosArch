# shellcheck shell=sh
# Managed by NosArch

# The same variables as /usr/lib/environment.d/10-nosarch-xdg.conf, for login shells. uwsm takes a login's environment
# over, and it wins over the user manager's.
case ":${XDG_CONFIG_DIRS:-/etc/xdg}:" in
    *:/usr/share/nosarch/xdg:*) ;;
    *) export XDG_CONFIG_DIRS="/usr/share/nosarch/xdg:${XDG_CONFIG_DIRS:-/etc/xdg}" ;;
esac
export HYPRLAND_CONFIG="${HYPRLAND_CONFIG:-/usr/share/nosarch/xdg/hypr/hyprland.lua}"
