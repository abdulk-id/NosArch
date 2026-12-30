-- Managed by NosArch

hl.window_rule({
    name = "bitwarden-rules",
    match = {
        class = "^([b|B]itwarden)$"
    },
    -- Static effects
    float = true,
    size = { "875", "600" },
    center = true,

    -- Dynamic effects
    no_screen_share = true,
})

hl.window_rule({
    name = "bitwarden-extension-rules",
    match = {
        class = ".*nngceckbapebfimnlniiiahkandclblb.*",
        -- The class varies by browser, profile and popup path.
    },
    -- Static effects
    float = true,
    -- The extension's popout manages its size itself.
    center = true,

    -- Dynamic effects
    no_screen_share = true,
})
