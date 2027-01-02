# Changing NosArch's config

NosArch keeps its config outside your home folder, and yours goes where each app normally reads it. `mise apply`
never overwrites what you put there.

## Your file adds to NosArch's

Write only what you want to change.

| App | Where your settings go |
|---|---|
| Hyprland | any `*.lua` file directly in `~/.config/hypr/` |
| Waybar | `~/.config/waybar/config.jsonc` and `style.css` |
| SwayNC styling | `~/.config/swaync/style.css` |
| SwayOSD styling | `~/.config/swayosd/style.css` |
| Ghostty | `~/.config/ghostty/config.ghostty` |
| Bash | `~/.bashrc.d/*.bashrc`, in a file of your own |
| Git | `~/.gitconfig` |
| Session variables | `~/.config/environment.d/*.conf`, `~/.config/uwsm/env` |
| systemd user units | a drop-in in `~/.config/systemd/user/<unit>.d/` |

Waybar, SwayNC and SwayOSD look for your file when they start, so after creating one, restart the app (or log out).

### Hyprland

Your files load after NosArch's, in alphabetical order, so what they set wins. For example,
`~/.config/hypr/my-input.lua`:

```lua
hl.config({ input = { kb_layout = "de", touchpad = { natural_scroll = false } } })
```

Binding a key that is already bound adds a second action. To replace one, unbind it first:

```lua
hl.unbind("SUPER + W")
hl.bind("SUPER + Q", hl.dsp.window.close(), { description = "Close window" })
```

Files in subfolders are not loaded. The monitor layout you save in hyprmoncfg loads after your files.

To use your own Hyprland config instead of NosArch's, set `HYPRLAND_CONFIG` to it in a file in
`~/.config/environment.d/`.

### Bash

`~/.bashrc` is NosArch's and gets overwritten, and it loads your files in `~/.bashrc.d/`. NosArch sets the prompt before
every command line, so to use your own `PS1`, also `unset PROMPT_COMMAND`.

## Your file replaces NosArch's

These apps read one file of each name. Copy NosArch's file from `/usr/share/nosarch/xdg/` to the same place under
`~/.config/`, and edit the copy. It no longer gets NosArch's changes.

- `hypr/`: `hypridle.conf`, `hyprlock.conf`, `hyprpaper.conf`, `hyprsunset.conf`
- `swaync/config.json`, `swayosd/config.toml`, `satty/config.toml`
- `walker/config.toml`, and `walker/themes/nosarch/` for its look
- `elephant/*.toml`. A menu in `~/.config/elephant/menus/` replaces the NosArch menu of the same name.
- `hyprland-preview-share-picker/`, `xdg-desktop-portal/portals.conf`, `xdg-terminals.list`

## Still written into your home folder

These have no other place to go, so `mise apply` overwrites them: `~/.bashrc`, `~/.bash_profile`, NosArch's files in
`~/.bashrc.d/`, `~/.config/btop/btop.conf`, `~/.config/ghostty/config`, `~/.config/hypr/xdph.conf`, `~/.config/obsidian/user-flags.conf` and
`~/.config/yay/config.json`.
