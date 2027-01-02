-- Managed by NosArch

Name = "restart"
NamePretty = "Restart"
Parent = "help"
Cache = false
HideFromProviderlist = true
FixedOrder = true

Action = "%VALUE%"

function GetEntries()
    return {
        {
            Text = "Wi-Fi",
            Icon = "󰤥",
            Value = "nosarch-restart wifi"
        },
        {
            Text = "Bluetooth",
            Icon = "",
            Value = "nosarch-restart bluetooth"
        },
        {
            Text = "Waybar",
            Icon = "󱔓",
            Value = "nosarch-restart waybar"
        },
        {
            Text = "Hyprsunset",
            Icon = "󰖔",
            Value = "nosarch-restart hyprsunset"
        },
        {
            Text = "Launcher",
            Icon = "󰌧",
            Value = "nosarch-restart launcher"
        }
    }
end
