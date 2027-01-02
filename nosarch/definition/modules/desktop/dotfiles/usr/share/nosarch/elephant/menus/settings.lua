-- Managed by NosArch

Name = "settings"
NamePretty = "Settings"
Parent = "home"
Cache = false
HideFromProviderlist = true
FixedOrder = true

Action = "%VALUE%"

function GetEntries()
    return {
        {
            Text = "Network",
            Icon = "󰤨",
            Value = "nosarch-launch-tui nmtui"
        },
        {
            Text = "Bluetooth",
            Icon = "",
            Value = "nosarch-launch-tui bluetui"
        },
        {
            Text = "Security",
            Icon = "󰒃",
            SubMenu = "security"
        },
        {
            Text = "Audio",
            Icon = "",
            Value = "nosarch-launch-tui wiremix"
        },
        {
            Text = "Displays",
            Icon = "󰍹",
            Value = "nosarch-launch-tui hyprmoncfg"
        },
        {
            Text = "Power Profiles",
            Icon = "󱐋",
            SubMenu = "power-profiles"
        },
        {
            Text = "Wellbeing",
            Icon = "󰋑",
            SubMenu = "wellbeing"
        },
    }
end
