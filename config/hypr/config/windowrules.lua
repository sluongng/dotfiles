local colors = require("config/colors")

local rules = {
    { name = "float-pavucontrol", match = { class = [[^(org.pulseaudio.pavucontrol)]] }, float = true },
    { name = "float-picture-in-picture", match = { class = [[^()$]], title = [[^(Picture in picture)$]] }, float = true },
    { name = "float-save-file", match = { class = [[^()$]], title = [[^(Save File)$]] }, float = true },
    { name = "float-open-file", match = { class = [[^()$]], title = [[^(Open File)$]] }, float = true },
    { name = "float-librewolf-pip", match = { class = [[^(LibreWolf)$]], title = [[^(Picture-in-Picture)$]] }, float = true },
    { name = "float-blueman", match = { class = [[^(blueman-manager)$]] }, float = true },
    { name = "float-desktop-portals", match = { class = [[^(xdg-desktop-portal-gtk|xdg-desktop-portal-kde|xdg-desktop-portal-hyprland)(.*)$]] }, float = true },
    { name = "float-polkit", match = { class = [[^(polkit-gnome-authentication-agent-1|hyprpolkitagent|org.org.kde.polkit-kde-authentication-agent-1)(.*)$]] }, float = true },
    { name = "float-cachyos-hello", match = { class = [[^(CachyOSHello)$]] }, float = true },
    { name = "float-zenity", match = { class = [[^(zenity)$]] }, float = true },
    { name = "float-steam-updater", match = { class = [[^()$]], title = [[^(Steam - Self Updater)$]] }, float = true },
    { name = "opacity-file-managers", match = { class = [[^(thunar|nemo)$]] }, opacity = "0.92" },
    { name = "opacity-chat", match = { class = [[^(discord|armcord|webcord)$]] }, opacity = "0.96" },
    { name = "opacity-qq-telegram", match = { title = [[^(QQ|Telegram)$]] }, opacity = "0.95" },
    { name = "opacity-netease", match = { title = [[^(NetEase Cloud Music Gtk4)$]] }, opacity = "0.95" },
    -- The legacy rules also had a one-coordinate `move` expression. Lua's
    -- typed vec2 correctly rejects it, so retain normal compositor placement.
    { name = "picture-in-picture", match = { title = [[^(Picture-in-Picture)$]] }, float = true, size = { 960, 540 } },
    { name = "media-float", match = { title = [[^(imv|mpv|danmufloat|termfloat|nemo|ncmpcpp)$]] }, float = true, size = { 960, 540 } },
    { name = "pin-danmufloat", match = { title = [[^(danmufloat)$]] }, pin = true },
    { name = "round-float-terminals", match = { title = [[^(danmufloat|termfloat)$]] }, rounding = 5 },
    { name = "terminal-animation", match = { class = [[^(kitty|Alacritty)$]] }, animation = "slide right" },
    { name = "firefox-no-blur", match = { class = [[^(org.mozilla.firefox)$]] }, no_blur = true },
    { name = "floating-workspace-decoration", match = { float = true, workspace = "w[fv1-10]" }, border_size = 2, border_color = colors.light_blue, rounding = 8 },
    { name = "tiled-workspace-decoration", match = { float = false, workspace = "f[1-10]" }, border_size = 3, rounding = 4 },
    { name = "app-workspace-ghostty", match = { class = [[^com\.mitchellh\.ghostty$]] }, workspace = "1 silent", no_initial_focus = true, suppress_event = "activate activatefocus" },
    { name = "app-workspace-chrome", match = { class = [[^google-chrome$]] }, workspace = "2", focus_on_activate = true },
    { name = "app-workspace-slack", match = { class = [[^slack$]] }, workspace = "3 silent", fullscreen = true, no_initial_focus = true, suppress_event = "activate activatefocus" },
    { name = "app-workspace-discord", match = { class = [[^discord$]] }, workspace = "4 silent", no_initial_focus = true, suppress_event = "activate activatefocus" },
    { name = "app-workspace-steam", match = { class = [[^steam$]] }, workspace = "6 silent", no_initial_focus = true, suppress_event = "activate activatefocus" },
    { name = "app-workspace-deadlock", match = { initial_class = [[^steam_app_1422450$]] }, workspace = "6 silent", fullscreen = true },
    { name = "app-workspace-slay-the-spire-2", match = { initial_class = [[^Slay the Spire 2$]] }, workspace = "6 silent", fullscreen = true },
    { name = "chatgpt-xwayland-passive", match = { class = [[^Chatgpt$]] }, no_blur = true, no_initial_focus = true, focus_on_activate = false, suppress_event = "activate activatefocus" },
    -- Match both the legacy repackaged app and the official Linux ChatGPT app.
    -- `float` keeps this rule scoped to the pet overlay, not the tiled main window.
    { name = "codex-app-pet-overlay", match = { class = [[^(Codex|Chatgpt|electron)$]], title = [[^(Codex|ChatGPT)$]], float = true }, pin = true, border_size = 0, rounding = 0, no_blur = true, no_shadow = true },
    { name = "codex-app-pet-surface", match = { class = [[^Chatgpt$]], title = [[^Pet Surface .+$]], float = true }, pin = true, border_size = 0, rounding = 0, no_blur = true, no_shadow = true },
}

for _, rule in ipairs(rules) do
    hl.window_rule(rule)
end

hl.workspace_rule({ workspace = "w[tv1-10]", gaps_out = 0, gaps_in = 0 })
hl.workspace_rule({ workspace = "f[1]", gaps_out = 0, gaps_in = 0 })
-- Hyprland 0.57 no longer scales special-workspace windows. Inset the tiled
-- area on the 4K display instead, leaving floating windows and other outputs alone.
hl.workspace_rule({
    workspace = "s[true]m[HDMI-A-1]",
    gaps_out = { top = 216, right = 384, bottom = 216, left = 384 },
})

hl.layer_rule({ name = "logout-dialog-animation", match = { namespace = "logout_dialog" }, animation = "slide top" })
hl.layer_rule({ name = "waybar-animation", match = { namespace = "waybar" }, animation = "slide down" })
hl.layer_rule({ name = "wallpaper-animation", match = { namespace = "wallpaper" }, animation = "fade 50%" })
-- The packaged Grimblast still tries to set this through the removed keyword API.
hl.layer_rule({ name = "screenshot-selection-no-animation", match = { namespace = "^selection$" }, no_anim = true })
