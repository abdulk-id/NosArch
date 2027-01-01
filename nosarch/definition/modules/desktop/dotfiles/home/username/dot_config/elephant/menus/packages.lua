-- Managed by NosArch

Name = "packages"
NamePretty = "Packages"
Parent = "home"
Cache = false
HideFromProviderlist = true
FixedOrder = true

Action = "%VALUE%"

function GetEntries()
    return {
        {
            Text = "Install",
            Icon = "󰐕",
            SubMenu = "installing"
        },
        {
            Text = "Update",
            Icon = "",
            Value = "nosarch-launch-tui nosarch-package update"
        },
        {
            Text = "Remove",
            Icon = "󰭌",
            Value = "nosarch-launch-tui nosarch-package remove"
        },
        {
            Text = "Remove unused",
            Icon = "󰩹",
            Value = "nosarch-launch-tui nosarch-package remove-unused"
        },
        {
            Text = "Clean uninstalled package data",
            Icon = "",
            Value = "nosarch-launch-tui nosarch-package cleanup"
        },
    }
end
