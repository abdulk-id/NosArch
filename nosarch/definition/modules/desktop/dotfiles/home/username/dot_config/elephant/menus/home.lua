-- Managed by NosArch

-- Where Esc leads from the top-level menus. Going straight back to `main` would leave Walker searching that menu
-- only. A plain `walker` call switches the open window to searching everything, without closing it.
Name = "home"
NamePretty = "Home"
Cache = false
HideFromProviderlist = true

function GetEntries()
    -- In the background, as Walker is waiting for these entries.
    os.execute("walker >/dev/null 2>&1 &")

    return {}
end
