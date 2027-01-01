-- Managed by NosArch

Name = "wellbeing"
NamePretty = "Wellbeing"
Parent = "settings"
Cache = false
HideFromProviderlist = true
FixedOrder = true

Action = "%VALUE%"

local function eyesight_reminders_enabled()
    local handle = io.popen("nosarch-wellbeing eyesight status 2>/dev/null")

    if not handle then
        return false
    end

    local status = handle:read("*l")
    handle:close()

    return status == "enabled"
end

function GetEntries()
    if eyesight_reminders_enabled() then
        return {
            {
                Text = "Disable Eyesight reminders",
                Icon = "󰈉",
                Value = "nosarch-wellbeing eyesight disable"
            }
        }
    end

    return {
        {
            Text = "Enable Eyesight reminders",
            Icon = "󰈈",
            Value = "nosarch-wellbeing eyesight enable"
        }
    }
end
