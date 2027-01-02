-- Managed by NosArch

Name = "record"
NamePretty = "Record"
Parent = "capture"
Cache = false
HideFromProviderlist = true
FixedOrder = true

Action = "%VALUE%"

function GetEntries()
    return {
        {
            Text = "Record screen",
            Icon = "",
            Value = "sleep 0.2s; nosarch-record start --record-output"
        },
        {
            Text = "Record Screen with Camera and Mic",
            Icon = "",
            Value = "sleep 0.2s; nosarch-record start --record-output --record-input --show-webcam"
        },
        {
            Text = "Stop Recording",
            Icon = "",
            Value = "nosarch-record stop"
        }
    }
end
