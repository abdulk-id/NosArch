-- Managed by NosArch

Name = "main"
NamePretty = "Main Menu"
Cache = false
HideFromProviderlist = true
FixedOrder = true
SearchName = true

Action = "%VALUE%"

function GetEntries()
    return {
        {
            Text = "Applications",
            Icon = "󰀻",
            Value = "walker -m desktopapplications -t nosarch-apps"
        },
        {
            Text = "Capture",
            Icon = "",
            SubMenu = "capture"
        },
        {
            Text = "Share",
            Icon = "",
            SubMenu = "share"
        },
        {
            Text = "Packages",
            Icon = "",
            SubMenu = "packages"
        },
        {
            Text = "Settings",
            Icon = "",
            SubMenu = "settings"
        },
        {
            Text = "Help",
            Icon = "󰋖",
            SubMenu = "help"
        },
        {
            Text = "Session",
            Icon = "",
            SubMenu = "session"
        }
    }
end
