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
            Value = "walker -m menus:capture"
        },
        {
            Text = "Share",
            Icon = "",
            Value = "walker -m menus:share"
        },
        {
            Text = "Packages",
            Icon = "",
            Value = "walker -m menus:packages"
        },
        {
            Text = "Settings",
            Icon = "",
            Value = "walker -m menus:settings"
        },
        {
            Text = "Help",
            Icon = "󰋖",
            Value = "walker -m menus:help"
        },
        {
            Text = "Session",
            Icon = "",
            Value = "walker -m menus:session"
        }
    }
end
