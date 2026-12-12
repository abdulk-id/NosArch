-- Managed by NosArch

hl.window_rule({
    name = "1password-rules",
    match = {
        class = "^(1[pP]assword|com\\.onepassword\\.OnePassword)$"
    },
    -- Static effects
    float = true,
    size = { "875", "600" },
    center = true,

    -- Dynamic effects
    no_screen_share = true,
})
