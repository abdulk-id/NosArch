-- Managed by NosArch

Name = "help"
NamePretty = "Help"
Parent = "home"
Cache = false
HideFromProviderlist = true
FixedOrder = true

Action = "%VALUE%"

function GetEntries()
    return {
        {
            Text = "Restart service",
            Icon = "󰜉",
            SubMenu = "restart"
        }
    }
end
