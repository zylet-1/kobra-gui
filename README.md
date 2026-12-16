# Kobra GUI

**Version 1.3.0 — realistic Geometry Dash game-menu theme** on top of the
deep touchscreen themes: deep blue grid background, big square buttons
with thick white borders and a black outline, neon glow, and a bigger,
more spread-out button layout.

A themed GUI for Anycubic Kobra printers running
[Rinkhals](https://github.com/rinkhals-community/Rinkhals), with themes
downloaded from GitHub Pages. Pick a theme in the app settings and the
**entire touchscreen** changes look: gradient page/button/bar
backgrounds, button corner radius, border width and color, font size —
on the Anycubic home screen, menus, settings and print screen, plus the
Rinkhals screens (Manage apps, App Store, Updates) — and the web
dashboard to match. Or publish your own design.

- **Touchscreen theme (1.1.0, deep styling since 1.2.0, game-menu layout since 1.3.0):** the stock Anycubic UI (`K3SysUi`,
  a closed Qt binary) keeps its stylesheet palette as plain-text hex colors
  inside the binary, and the Rinkhals touch UI keeps its colors in
  `lvgl_rinkhals.py`. Kobra GUI recolors both from the chosen theme. The
  stock binary file on disk is never modified (Rinkhals checks its MD5 at
  boot): a themed copy is swapped in, the UI restarts, and the stock file
  goes back — the same dance Rinkhals itself uses for its UI patch, and the
  themed copy is built from the Rinkhals-patched binary so the
  Settings → Rinkhals entry keeps working. Originals are backed up in the
  app's `screen_backup/` folder before anything changes. The screen
  restarts once when the theme changes, **never during a print** (a change
  made mid-print applies when the printer is back in standby). Icons and
  the logo are images inside the stock binary and keep their stock colors;
  backgrounds, bars, buttons, text and accents change. A reboot always
  boots the stock UI first, then the app re-applies your theme.
- Dashboard on port **7137**: nozzle/bed temperatures, print state and
  progress, current file and layer, ACE Pro slots, Pause / Resume / Cancel
  buttons, and links to the other Kobra Tools apps (ports 7130-7136).
- Themes are small JSON files fetched over the internet and cached on the
  printer, so the GUI keeps its look even without a connection. A built-in
  theme is used as a fallback.
- Pure Python, no dependencies.

## Install

1. Download the `.swu` file for your printer from the
   [latest release](../../releases/latest):
   - `app-kobra-gui-k2p-k3.swu` — Kobra 2 Pro / 3 / 3 V2
   - `app-kobra-gui-ks1.swu` — Kobra S1
   - `app-kobra-gui-k3m.swu` — Kobra 3 Max
2. Copy it to a FAT32 USB drive as `aGVscF9zb3Nf/update.swu`
   (the file must be renamed to `update.swu`).
3. Plug the USB drive into the powered-on printer and wait for the beep.
4. Enable **Kobra GUI** in Rinkhals **Manage apps**.
5. Open `http://PRINTER-IP:7137/` in your browser.

## Change the theme

**On the printer screen:** open Rinkhals **Manage apps**, tap the settings
icon next to **Kobra GUI** and pick a theme from the **Theme** list
(Geometry Dash, Geometry Dash Christmas, Fortnite, Skibidi, Minecraft,
Roblox, Neon Night, Clean Light, Custom, or Default). Within a few seconds the whole touchscreen
restarts in the new look and returns to Manage apps. For your own design
choose **custom** and paste its URL into **Custom theme URL**. The themes
list address can be changed under the advanced **Themes list URL** setting.

**Restore the stock look:** pick **default** in the Theme list, or set
**Touchscreen theme** to **off** (keeps the theme on the web dashboard
only), or stop/disable the Kobra GUI app — all three put the original
Anycubic colors back. Over SSH you can also run
`python /useremain/home/rinkhals/apps/kobra-gui/kobra_gui.py --restore-screen`.
Backups of the original files live in
`/useremain/home/rinkhals/apps/kobra-gui/screen_backup/`.

**In the browser:** open `http://PRINTER-IP:7137/settings`:

- **Pick a theme from GitHub Pages** — the list is loaded from
  `https://zylet-1.github.io/kobra-gui/themes.json`. Choose one and click
  **Apply theme**.
- **Your own theme URL** — paste a link to any theme JSON file (for example
  from your own GitHub Pages) and click **Apply custom theme**.
- **Themes list URL** — point the app at a different `themes.json` if you
  host your own theme gallery.

Both places save to the same Rinkhals config file
(`/useremain/home/rinkhals/apps/kobra-gui.config`) and the theme file is
cached on the printer, so it survives reboots and works offline.

## Included themes

| Theme | Look |
|---|---|
| Geometry Dash | Realistic game-menu look: deep blue grid, big square green button, thick white borders with black outline, neon glow, larger button layout |
| Geometry Dash Christmas | Christmas game-menu look: deep pine-blue grid, red and green square buttons, thick white borders, ornament dots, neon glow |
| Fortnite | Purple-to-blue gradient, very rounded buttons, yellow accents |
| Skibidi | Pink-to-cyan gradient buttons, huge rounding, thick pink borders, bigger fonts, dotted dashboard |
| Minecraft | Flat green/brown, square buttons, thick brown borders, checkerboard dashboard |
| Roblox | Flat red/gray, chunky buttons with thick gray borders |
| Neon Night | Black-to-purple gradient, pink/cyan neon borders, striped dashboard |
| Clean Light | Flat bright background, soft rounding, thin borders |

Preview them all on the
[themes page](https://zylet-1.github.io/kobra-gui/).

## Make your own theme

A theme is one JSON file:

```json
{
  "id": "my-theme",
  "name": "My Theme",
  "description": "Short description shown in the picker",
  "colors": {
    "background": "#050a1f",
    "surface": "#0b1e4b",
    "accent": "#00ffcc",
    "accent2": "#00a2ff",
    "text": "#eafff8",
    "muted": "#7fb8d8"
  },
  "font": "Orbitron",
  "radius": 12,
  "glow": true,
  "gradient": "linear-gradient(160deg,#050a1f,#0a2a6b)",
  "background_image": null,
  "screen": {
    "background": "gradient",
    "background_to": "#000814",
    "primary_to": "#00e676",
    "button_radius": 2,
    "border_width": 5,
    "border_color": "#ffffff",
    "font_scale": 1.1,
    "pattern": "grid",
    "shadow": true,
    "layout": "gd-menu",
    "glow_strength": 3,
    "button_height": 84,
    "button_padding": 16,
    "button_spacing": 14,
    "bar_color": "#000d2e",
    "grid_color": "#2e9bff",
    "primary_border_color": "#ffffff"
  }
}
```

- `colors` — page background, card surface, main accent, button color,
  text and muted text (hex colors). The same colors drive the touchscreen:
  `background`/`surface` become the screen backgrounds and rows, `accent`
  (or `accent2`, when white text on `accent` would be unreadable) becomes
  the primary-button color, and `text`/`muted` become the screen text
  colors. `radius` also sets the Rinkhals UI button corner radius.
- `font` — a Google Fonts family name (loaded automatically), or a system
  font name.
- `radius` — corner rounding in pixels (0 = sharp, 28 = very round).
- `glow` — neon glow around cards and headings.
- `gradient` — optional CSS gradient for the page background.
- `background_image` — optional image URL for the page background.
- `screen` — optional deep touchscreen style (new in 1.2.0); every field
  is optional and old themes without it keep working with defaults derived
  from `colors`/`radius`/`glow`:
  - `background` — `"gradient"` (page/bar/panel backgrounds become
    gradients) or `"flat"`.
  - `background_to` — gradient end color for page backgrounds.
  - `primary_to` — gradient end color for the primary (Print) button.
  - `button_radius` — button corner radius on the touchscreen (0-28).
  - `border_width` / `border_color` — button and panel borders (0-4 px).
  - `font_scale` — touchscreen font size multiplier (0.9-1.15).
  - `pattern` — dashboard background pattern and Rinkhals gradient
    direction: `none`, `grid`, `dots`, `stripes` or `checker`.
  - `shadow` — button shadow/glow on the Rinkhals screens and dashboard.
  - `layout` — `"classic"` (default) or `"gd-menu"` (new in 1.3.0): a
    game-main-menu layout with big square buttons, thick borders and
    more spacing. On the Rinkhals screens this truly moves things
    (shared size helpers drive the flex layouts: spacing, title-bar and
    large-button height, button/icon geometry). On the Anycubic screens
    the button positions are set by the closed firmware binary and
    cannot be rearranged, so there the layout grows button sizes,
    padding and margins in the stylesheet and gives every button the
    thick themed border instead.
  - `glow_strength` — 0-3, neon glow/shadow strength.
  - `button_height` — Rinkhals button height in px (0 = stock).
  - `button_padding` / `button_spacing` — button padding and layout
    spacing in px.
  - `bar_color` — bottom-bar color in the `gd-menu` layout.
  - `grid_color` — dashboard grid pattern color.
  - `primary_border_color` — border color for primary/menu buttons.
  - `border_width` now accepts 0-6 px.

### Publish it on GitHub Pages

1. Fork this repository (or create your own).
2. Add your theme JSON to `docs/themes/` and add an entry to
   `docs/themes.json` with its public URL.
3. In the repository settings, enable **GitHub Pages** from the `docs/`
   folder on the `main` branch.
4. Your gallery is now at `https://YOUR-USERNAME.github.io/kobra-gui/`
   and the list at `https://YOUR-USERNAME.github.io/kobra-gui/themes.json`.
   Paste that list URL (or a single theme URL) in the printer GUI settings.

## Endpoints

- `GET /` — dashboard
- `GET /settings` — theme settings page
- `POST /settings` — save `theme_url` and/or `themes_index_url` (JSON)
- `GET /status` — printer status from Moonraker (JSON)
- `GET /themes` — theme list from GitHub Pages, cached (JSON)
- `GET /theme` — currently applied theme (JSON)
- `GET /screen-theme` — touchscreen theme status: selected/applied theme,
  palette replacements, stock binary MD5, last error (JSON)
- `POST /action` — `pause`, `resume`, `cancel`, `heaters_off` (JSON)
