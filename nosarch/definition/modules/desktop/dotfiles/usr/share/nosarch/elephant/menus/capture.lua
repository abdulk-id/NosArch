-- Managed by NosArch

Name = "capture"
NamePretty = "Capture"
Parent = "home"
Cache = false
HideFromProviderlist = true
FixedOrder = true

Action = "%VALUE%"

function GetEntries()
    return {
        {
            Text = "Screenshot a region",
            Icon = "",
            Value = "sleep 0.2s; nosarch-capture screenshot region"
        },
        {
            Text = "Screenshot a window",
            Icon = "",
            Value = "sleep 0.2s; nosarch-capture screenshot window"
        },
        {
            Text = "Screenshot a monitor",
            Icon = "󰹑",
            Value = "sleep 0.2s; nosarch-capture screenshot monitor"
        },
        {
            Text = "Record",
            Icon = "",
            SubMenu = "record"
        },
        {
            Text = "Extract text from screen",
            Icon = "󰴑",
            Value = "sleep 0.2s; nosarch-capture extract-text"
        },
        {
            Text = "Color picker",
            Icon = "󰃉",
            Value = "sleep 0.2s; nosarch-capture colorpick"
        }
    }
end
