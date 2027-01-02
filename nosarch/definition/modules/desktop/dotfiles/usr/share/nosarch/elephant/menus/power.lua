-- Managed by NosArch

Name = "power-profiles"
NamePretty = "Power profiles"
Parent = "settings"
Cache = false
HideFromProviderlist = true
FixedOrder = true

Action = "powerprofilesctl set %VALUE%; notify-send 'Power Profile' 'Set to %VALUE%'"

-- The launcher's search runs this on every keystroke, so ask the daemon over D-Bus:
-- powerprofilesctl is a Python script that takes over 100ms to start.
local QUERY = "busctl --system get-property org.freedesktop.UPower.PowerProfiles"
    .. " /org/freedesktop/UPower/PowerProfiles org.freedesktop.UPower.PowerProfiles"
    .. " ActiveProfile Profiles 2>/dev/null"

function GetEntries()
    local entries = {}
    local handle = io.popen(QUERY)

    if not handle then
        return entries
    end

    -- One line per property: `s "balanced"`, then every profile as `... "Profile" s "<name>" ...`.
    local current = (handle:read("*l") or ""):match('^s "(.-)"')
    local profiles = handle:read("*a") or ""

    handle:close()

    for profile_name in profiles:gmatch('"Profile" s "(.-)"') do
        local is_current = profile_name == current
        local display_name = profile_name:gsub("^%l", string.upper):gsub("-", " ")

        -- The daemon lists the slowest first, the menu the fastest.
        table.insert(entries, 1, {
            Text = display_name,
            -- Every profile has an icon, so their labels line up. The current one is ticked.
            Icon = is_current and "✓" or "󱐋",
            Value = profile_name,
            state = is_current and { "current" } or nil,
        })
    end

    return entries
end
