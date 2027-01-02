-- Managed by NosArch

Name = "security"
NamePretty = "Security"
Parent = "settings"
Cache = false
HideFromProviderlist = true
FixedOrder = true

Action = "%VALUE%"

local function firewall_enabled()
    local handle = io.popen("nosarch-security firewall status 2>/dev/null")

    if not handle then
        return false
    end

    local status = handle:read("*l")
    handle:close()

    return status == "enabled"
end

function GetEntries()
    if firewall_enabled() then
        return {
            {
                Text = "Disable Firewall",
                Icon = "󰟾",
                Value = "nosarch-security firewall disable"
            }
        }
    end

    return {
        {
            Text = "Enable Firewall",
            Icon = "󱨑",
            Value = "nosarch-security firewall enable"
        }
    }
end
