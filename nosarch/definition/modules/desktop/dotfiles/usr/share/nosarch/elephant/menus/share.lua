-- Managed by NosArch

Name = "share"
NamePretty = "Share"
Parent = "home"
Cache = false
HideFromProviderlist = true
FixedOrder = true

Action = "%VALUE%"

function GetEntries()
    return {
        {
            Text = "Share Clipboard",
            Icon = "",
            Value = "nosarch-share clipboard"
        },
        {
            Text = "Share Files",
            Icon = "",
            Value = "nosarch-share files"
        },
        {
            Text = "Share Folder",
            Icon = "",
            Value = "nosarch-share folder"
        },
        {
            Text = "Share Text",
            Icon = "",
            Value = "nosarch-share text"
        }
    }
end
