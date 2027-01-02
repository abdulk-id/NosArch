-- Managed by NosArch

require("looknfeel")
require("autostart")
require("input")
require("./binds/*")
require("permissions")
require("windows")

hl.config({
    ecosystem = {
        no_update_news = false,
        no_donation_nag = false,
    },

    xwayland = {
        force_zero_scaling = true,
    },
})

-- Your own config: every *.lua file in ~/.config/hypr, loaded after everything above in alphabetical order, so what it
-- sets wins. A key bound above keeps its action when bound again, so `hl.unbind` it first.
local user_dir = (os.getenv("XDG_CONFIG_HOME") or os.getenv("HOME") .. "/.config") .. "/hypr"
-- hyprmoncfg's generated monitor rules are skipped here and loaded last, below.
package.loaded[user_dir .. "/hyprmoncfg-monitors.lua"] = true
-- The error is that there are no files. Hyprland reports a broken file itself and still loads the others.
pcall(require, user_dir .. "/*.lua")

-- Added by hyprmoncfg: its generated monitor rules load last, so nothing before this can override the applied layout.
do local path = os.getenv("HOME") .. "/.config/hypr/hyprmoncfg-monitors.lua"; local file = io.open(path, "r"); if file then file:close(); dofile(path) end end
