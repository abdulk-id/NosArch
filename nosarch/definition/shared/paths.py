"""Where NosArch's own config goes, out of the user's home."""

# On `XDG_CONFIG_DIRS`, so an app reads the user's file in ~/.config first. Each app's directory mirrors the one there.
CONFIG_DIR: str = "/usr/share/nosarch/xdg"
HYPR_DIR: str = f"{CONFIG_DIR}/hypr"
