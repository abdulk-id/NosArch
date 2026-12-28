-- Managed by NosArch

-- === WINDOWS AND WORKSPACES ===
hl.config({
    misc = {
        focus_on_activate = true,
        on_focus_under_fullscreen = 1,

        enable_anr_dialog = true,
        anr_missed_pings = 3,

        -- Solve issue of windows opening in workspace 1 when called from other workspaces
        initial_workspace_tracking = 0
    }
})

hl.window_rule({
    name = "suppress-maximize-events",
    match = {
        class = ".*"
    },
    -- Static effects
    suppress_event = "maximize",
})

hl.window_rule({
    name = "fix-xwayland-drags",
    match = {
        class = "^$",
        title = "^$",
        xwayland = true,
        float = true,
        fullscreen = false,
        pin = false,
    },
    -- Dynamic effects
    no_focus = true
})

hl.window_rule({
    name = "move-hyprland-run",
    match = {
        class = "hyprland-run",
    },
    -- Static effects
    float = true,
    center = true
})

hl.layer_rule({
    name = "walker-blur",
    match = { namespace = "walker" },
    blur = true,
    ignore_alpha = 0.41,
})

-- App-specific tweaks
require("./app-windows/*")
