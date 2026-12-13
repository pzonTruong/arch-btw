
-- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
-- PERSONAL HYPRLAND CONFIG.                             --
-- EDIT THIS CONFIG ACCORDING TO THE WIKI INSTRUCTIONS.  --
-- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --


-- This is an example Hyprland Lua config file.
-- Refer to the wiki for more information.
-- https://wiki.hypr.land/configuring/

-- Please note not all available settings / options are set here.
-- For a full list, see the wiki

-- You can (and should!!) split this configuration into multiple files
-- Create your files separately and then require them like this:
-- require("myColors")


------------------
---- MONITORS ----
------------------

-- See https://wiki.hypr.land/configuring/core/monitors/
hl.monitor({
    output   = "",
    mode     = "preferred",
    position = "auto",
    scale    = "1", -- Preserved from uploaded config; change to "1.2" if desired.
})


---------------------
---- MY PROGRAMS ----
---------------------

-- Set programs that you use
local terminal    = "ghostty"
local fileManager = "dolphin"
local home = assert(os.getenv("HOME"), "HOME is not set")
local config = os.getenv("XDG_CONFIG_HOME") or home .. "/.config"
local function shell_quote(path)
    return "'" .. path:gsub("'", "'\\''") .. "'"
end
local waybar = shell_quote(config .. "/waybar-custom/launch.sh")
local scripts = shell_quote(config .. "/hypr/scripts")


-------------------
---- AUTOSTART ----
-------------------

-- See https://wiki.hypr.land/configuring/core/autostart/

-- Autostart necessary processes (like notifications daemons, status bars, etc.)
-- Or execute your favorite apps at launch like this:
--
hl.on("hyprland.start", function()
    hl.exec_cmd("fcitx5 -d")
    hl.exec_cmd(waybar)
    hl.exec_cmd("swaync")
    hl.exec_cmd("nm-applet --indicator")
    hl.exec_cmd(scripts .. "/start-menus.sh")
    hl.exec_cmd("hyprpaper")
    hl.exec_cmd("playerctld daemon")
    hl.exec_cmd("hyprlauncher -d")
end)


-------------------------------
---- ENVIRONMENT VARIABLES ----
-------------------------------

-- See https://wiki.hypr.land/configuring/core/environment-variables/

hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")

-- Input method environment variables
hl.env("XMODIFIERS", "@im=fcitx")
hl.env("QT_IM_MODULE", "fcitx")
hl.env("QT_IM_MODULES", "wayland;fcitx;ibus")

-----------------------
----- PERMISSIONS -----
-----------------------

-- See https://wiki.hypr.land/configuring/core/advanced-configuration/permissions/
-- Please note permission changes here require a Hyprland restart and are not applied on-the-fly
-- for security reasons

-- hl.config({
--   ecosystem = {
--     enforce_permissions = true,
--   },
-- })

-- hl.permission("/usr/(bin|local/bin)/grim", "screencopy", "allow")
-- hl.permission("/usr/(lib|libexec|lib64)/xdg-desktop-portal-hyprland", "screencopy", "allow")
-- hl.permission("/usr/(bin|local/bin)/hyprpm", "plugin", "allow")


-----------------------
---- LOOK AND FEEL ----
-----------------------

-- Refer to https://wiki.hypr.land/configuring/core/config-options/
hl.config({
    general = {
        gaps_in  = 3,
        gaps_out = 6,

        border_size = 2,

        col = {
            active_border   = { colors = {"rgba(d1c8dbff)", "rgba(b9d5dfff)"}, angle = 45 },
            inactive_border = "rgba(756d80ff)",
        },

        -- Set to true to enable resizing windows by clicking and dragging on borders and gaps
        resize_on_border = false,

        -- Please see https://wiki.hypr.land/configuring/extra/tearing/ before you turn this on
        allow_tearing = false,

        layout = "dwindle",
    },

    decoration = {
        rounding       = 6,
        rounding_power = 2,

        -- Change transparency of focused and unfocused windows
        active_opacity   = 0.90,
        inactive_opacity = 0.88,

        shadow = {
            enabled      = true,
            range        = 4,
            render_power = 3,
            color        = 0x661f1a2a,
        },

        blur = {
            enabled   = true,
            size      = 6,
            passes    = 2,
            vibrancy  = 0.1,
        },
    },

    animations = {
        enabled = true,
    },
})

-- Animate regular workspace changes with a short slide and fade.
hl.animation({ leaf = "global", enabled = false })
hl.animation({ leaf = "workspaces", enabled = true, speed = 1.5, bezier = "default", style = "slidefade 12%" })
hl.animation({ leaf = "specialWorkspace", enabled = false })

-- Ref https://wiki.hypr.land/configuring/core/rules/workspace-rules/
-- "Smart gaps" / "No gaps when only"
-- uncomment all if you wish to use that.
-- hl.workspace_rule({ workspace = "w[tv1]", gaps_out = 0, gaps_in = 0 })
-- hl.workspace_rule({ workspace = "f[1]",   gaps_out = 0, gaps_in = 0 })
-- hl.window_rule({
--     name  = "no-gaps-wtv1",
--     match = { float = false, workspace = "w[tv1]" },
--     border_size = 0,
--     rounding    = 0,
-- })
-- hl.window_rule({
--     name  = "no-gaps-f1",
--     match = { float = false, workspace = "f[1]" },
--     border_size = 0,
--     rounding    = 0,
-- })

-- See https://wiki.hypr.land/configuring/layouts/dwindle-layout/ for more
hl.config({
    dwindle = {
        preserve_split = true, -- You probably want this
    },
})

-- See https://wiki.hypr.land/configuring/layouts/master-layout/ for more
hl.config({
    master = {
        new_status = "master",
    },
})

-- See https://wiki.hypr.land/configuring/layouts/scrolling-layout/ for more
hl.config({
    scrolling = {
        fullscreen_on_one_column = true,
    },
})

----------------
----  MISC  ----
----------------

hl.config({
    misc = {
        force_default_wallpaper = -1,    -- Set to 0 or 1 to disable the anime mascot wallpapers
        disable_hyprland_logo   = false, -- If true disables the random hyprland logo / anime girl background. :(
    },
})


----------------
---- LAYERS ----
----------------

hl.config({
    layers = {
        allow_new_top_layers_over_existing_fullscreen = true, -- Set to false to make newly mapped top layers render below existing covering fullscreen window
    },
})


---------------
---- INPUT ----
---------------

hl.config({
    input = {
        kb_layout  = "us",
        kb_variant = "",
        kb_model   = "",
        kb_options = "",
        kb_rules   = "",

        follow_mouse = 1,

        sensitivity = 0, -- -1.0 - 1.0, 0 means no modification.

        touchpad = {
            natural_scroll = true,
		scroll_factor = 0.5
        },
    },
})

hl.gesture({
    fingers = 3,
    direction = "horizontal",
    action = "workspace"
})

-- Example per-device config
-- See https://wiki.hypr.land/configuring/core/devices/ for more
hl.device({
    name        = "epic-mouse-v1",
    sensitivity = -0.5,
})


---------------------
---- KEYBINDINGS ----
---------------------

local mainMod = "SUPER" -- Sets "Windows" key as main modifier

-- Example binds, see https://wiki.hypr.land/configuring/core/binds/ for more
hl.bind(mainMod .. " + Q", hl.dsp.exec_cmd(terminal))
local closeWindowBind = hl.bind(mainMod .. " + C", hl.dsp.window.close())
-- closeWindowBind:set_enabled(false)
hl.bind(mainMod .. " + M", hl.dsp.exec_cmd("command -v hyprshutdown >/dev/null 2>&1 && hyprshutdown || hyprctl dispatch 'hl.dsp.exit()'"))
hl.bind(mainMod .. " + E", hl.dsp.exec_cmd(fileManager))
hl.bind(mainMod .. " + V", hl.dsp.window.float({ action = "toggle" }))
hl.bind(mainMod .. " + R", hl.dsp.exec_cmd(scripts .. "/toggle-pastel-search.sh"))
local switcher_hold
local switcher_starting = false
local open_window_switcher = hl.dsp.exec_cmd(scripts .. "/switch-pastel-window.sh")

local function accept_window_switcher()
    local runtime = os.getenv("XDG_RUNTIME_DIR")
    if not runtime then return false end
    local pid_file = io.open(runtime .. "/rofi-pastel-windows.pid", "r")
    if not pid_file then return false end
    local pid = tonumber(pid_file:read("*l"))
    pid_file:close()
    for _, layer in ipairs(hl.get_layers({ namespace = "rofi" })) do
        if layer.mapped and layer.pid == pid then
            hl.dispatch(hl.dsp.send_key_state({ mods = "", key = "Return", state = "down" }))
            hl.dispatch(hl.dsp.send_key_state({ mods = "", key = "Return", state = "up" }))
            return true
        end
    end
    return false
end

hl.bind("ALT + Tab", function()
    if switcher_hold or switcher_starting then return end
    switcher_hold = hl.timer(function()
        switcher_hold = nil
        switcher_starting = true
        hl.dispatch(open_window_switcher)
    end, { timeout = 220, type = "oneshot" })
end)

hl.on("input.keyboard.key", function(keycode, _, state)
    -- Hyprland reports XKB keycodes for the left and right Alt keys.
    if state ~= 0 or (keycode ~= 64 and keycode ~= 108) then return end
    if switcher_hold then
        switcher_hold:set_enabled(false)
        switcher_hold = nil
        hl.dispatch(hl.dsp.focus({ last = true }))
    elseif switcher_starting and not accept_window_switcher() then
        -- Alt can come up between launching Rofi and its layer being mapped.
        hl.timer(accept_window_switcher, { timeout = 120, type = "oneshot" })
    end
    switcher_starting = false
end)
hl.bind(mainMod .. " + P", hl.dsp.window.pseudo())
hl.bind(mainMod .. " + J", hl.dsp.layout("togglesplit"))    -- dwindle only

-- Focus, move, or resize a window with the arrow keys.
for _, arrow in ipairs({ {"left", -40, 0}, {"right", 40, 0}, {"up", 0, -40}, {"down", 0, 40} }) do
    local direction, x, y = table.unpack(arrow)
    hl.bind(mainMod .. " + " .. direction, hl.dsp.focus({ direction = direction }))
    hl.bind(mainMod .. " + SHIFT + " .. direction, hl.dsp.window.move({ direction = direction }))
    hl.bind(mainMod .. " + CTRL + " .. direction,
        hl.dsp.window.resize({ x = x, y = y, relative = true }), { repeating = true })
end

-- Cycle through existing workspaces on the current monitor.
hl.bind(mainMod .. " + Tab", hl.dsp.focus({ workspace = "m+1" }))

-- Switch workspaces with mainMod + [0-9]
-- Move active window to a workspace with mainMod + SHIFT + [0-9]
for i = 1, 10 do
    local key = i % 10 -- 10 maps to key 0
    hl.bind(mainMod .. " + " .. key,             hl.dsp.focus({ workspace = i}))
    hl.bind(mainMod .. " + SHIFT + " .. key,     hl.dsp.window.move({ workspace = i }))
end

-- Example special workspace (scratchpad)
hl.bind(mainMod .. " + S",         hl.dsp.workspace.toggle_special("magic"))
hl.bind(mainMod .. " + CTRL + S", hl.dsp.window.move({ workspace = "special:magic" }))

-- Scroll through existing workspaces with mainMod + scroll
hl.bind(mainMod .. " + mouse_down", hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mainMod .. " + mouse_up",   hl.dsp.focus({ workspace = "e-1" }))

-- Move/resize windows with mainMod + LMB/RMB and dragging
hl.bind(mainMod .. " + mouse:272", hl.dsp.window.drag(),   { mouse = true })
hl.bind(mainMod .. " + mouse:273", hl.dsp.window.resize(), { mouse = true })

-- Laptop multimedia keys for volume and LCD brightness
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+"), { locked = true, repeating = true })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"),      { locked = true, repeating = true })
hl.bind("XF86AudioMute",        hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"),     { locked = true, repeating = true })
hl.bind("XF86AudioMicMute",     hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"),   { locked = true, repeating = true })
hl.bind("XF86MonBrightnessUp",  hl.dsp.exec_cmd("brightnessctl -e4 -n2 set 5%+"),                  { locked = true, repeating = true })
hl.bind("XF86MonBrightnessDown",hl.dsp.exec_cmd("brightnessctl -e4 -n2 set 5%-"),                  { locked = true, repeating = true })

-- Requires playerctl
hl.bind("XF86AudioNext",  hl.dsp.exec_cmd("playerctl next"),       { locked = true })
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPlay",  hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPrev",  hl.dsp.exec_cmd("playerctl previous"),   { locked = true })


-- Custom desktop and quick settings shortcuts
hl.bind(mainMod .. " + SHIFT + B", hl.dsp.exec_cmd(waybar))
hl.bind(mainMod .. " + D", hl.dsp.exec_cmd(scripts .. "/show-desktop.sh"))
hl.bind(mainMod .. " + N", hl.dsp.exec_cmd("swaync-client -t"))
hl.bind(mainMod .. " + ALT + C", hl.dsp.exec_cmd([[python3 "${XDG_CONFIG_HOME:-$HOME/.config}/waybar-custom/calendar-popup.py"]]))
hl.bind(mainMod .. " + ALT + T", hl.dsp.exec_cmd([[python3 "${XDG_CONFIG_HOME:-$HOME/.config}/waybar-custom/clock-tools.py" --alarm]]))
hl.bind(mainMod .. " + ALT + W", hl.dsp.exec_cmd(scripts .. "/desktop-menu.sh network"))


-- ==========================================
-- LANGUAGE SWITCHING (FCITX5)
-- ==========================================

-- Toggle input method
hl.bind("ALT + SPACE",
    hl.dsp.exec_cmd("fcitx5-remote -t"))

-- English
hl.bind(mainMod .. " + ALT + 1",
    hl.dsp.exec_cmd("fcitx5-remote -s keyboard-us; fcitx5-remote -c"))

-- Vietnamese (Unikey Telex)
hl.bind(mainMod .. " + ALT + 2",
    hl.dsp.exec_cmd("fcitx5-remote -s unikey; fcitx5-remote -o"))

-- Chinese (Pinyin)
hl.bind(mainMod .. " + ALT + 3",
    hl.dsp.exec_cmd("fcitx5-remote -s pinyin; fcitx5-remote -o"))

-- Input method configuration
hl.bind(mainMod .. " + ALT + I",
    hl.dsp.exec_cmd("fcitx5-configtool"))

-- ==========================================
-- SCREENSHOTS
-- ==========================================

local screenshot = scripts .. "/screenshot.sh"

-- Select a screen region (Windows Snipping Tool)
hl.bind("SUPER + SHIFT + S",
    hl.dsp.exec_cmd(screenshot .. " region"))


--------------------------------
---- WINDOWS AND WORKSPACES ----
--------------------------------

-- See https://wiki.hypr.land/configuring/core/rules/

-- Example window rules that are useful

local suppressMaximizeRule = hl.window_rule({
    -- Ignore maximize requests from all apps. You'll probably like this.
    name  = "suppress-maximize-events",
    match = { class = ".*" },

    suppress_event = "maximize",
})
-- suppressMaximizeRule:set_enabled(false)

hl.window_rule({
    -- Fix some dragging issues with XWayland
    name  = "fix-xwayland-drags",
    match = {
        class      = "^$",
        title      = "^$",
        xwayland   = true,
        float      = true,
        fullscreen = false,
        pin        = false,
    },

    no_focus = true,
})

-- Layer rules also return a handle.
-- local overlayLayerRule = hl.layer_rule({
--     name  = "no-anim-overlay",
--     match = { namespace = "^my-overlay$" },
--     no_anim = true,
-- })
-- overlayLayerRule:set_enabled(false)

-- Hyprland-run windowrule
hl.window_rule({
    name  = "move-hyprland-run",
    match = { class = "hyprland-run" },

    move  = "20 monitor_h-120",
    float = true,
})

-- Network quick settings appearance
hl.layer_rule({
    match = { namespace = "network-layer" },
    blur = true,
    blur_popups = true,
    ignore_alpha = 0,
    no_anim = true
})

-- Pastel Glass application launcher
hl.layer_rule({
    match = { namespace = "hyprlauncher" },
    blur = true,
    ignore_alpha = 0.1
})
