-- Managed by NosArch

hl.on("hyprland.start", function()
    -- Walker has no user unit. The other session utilities are user services.
    hl.exec_cmd("walker --gapplication-service")

    -- Set systemd vars
    hl.exec_cmd("systemctl --user import-environment $(env | cut -d'=' -f 1)")
    hl.exec_cmd("dbus-update-activation-environment --systemd --all")
end)
