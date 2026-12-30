-- Managed by NosArch

hl.config({
    input = {
        kb_model = "",
        kb_layout = "us",
        kb_variant = "",
        kb_options = "",
        kb_rules = "",

        sensitivity = 0, -- -1.0 - 1.0, 0 means no modification.
        left_handed = false,

        follow_mouse = 1,

        touchpad = {
            disable_while_typing = true,
            natural_scroll = true,
        }
    },

    gestures = {
        workspace_swipe_touch = true,
    }
})

hl.gesture({
    fingers = 3,
    direction = "horizontal",
    action = "workspace"
})
