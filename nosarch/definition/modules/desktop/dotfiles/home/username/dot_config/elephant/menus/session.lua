-- Managed by NosArch

Name = "session"
NamePretty = "Session"
Parent = "home"
Cache = false
HideFromProviderlist = true
FixedOrder = true

Action = "%VALUE%"

function GetEntries()
    return {
        {
            Text = "Toggle Idling",
            Icon = "󱫖",
            Value = "nosarch-session idle-lock toggle"
        },
        {
            Text = "Lock",
            Icon = "",
            Value = "nosarch-session lock"
        },
        {
            Text = "Suspend",
            Icon = "󰒲",
            Value = "systemctl suspend"
        },
        {
            Text = "Log Out",
            Icon = "󰍃",
            Value = "nosarch-session logout"
        },
        {
            Text = "Restart",
            Icon = "󰜉",
            Value = "nosarch-session restart"
        },
        {
            Text = "Shutdown",
            Icon = "󰐥",
            Value = "nosarch-session shutdown"
        }
    }
end
