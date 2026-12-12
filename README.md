# Kobra GUI

A themed web dashboard for Anycubic Kobra printers running
[Rinkhals](https://github.com/rinkhals-community/Rinkhals), with themes
downloaded from GitHub Pages. Change the whole look of your printer GUI in
the app settings, or publish your own design.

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
(Geometry Dash, Fortnite, Skibidi, Minecraft, Roblox, Neon Night, Clean
Light, or Custom). For your own design choose **custom** and paste its URL
into **Custom theme URL**. The change applies immediately, no restart
needed. The themes list address can be changed under the advanced
**Themes list URL** setting.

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
| Geometry Dash | Neon blue-green on dark, glowing edges, square buttons |
| Fortnite | Purple-blue gradient, bright accents, rounded cards |
| Skibidi | Crazy bright colors, huge rounding, strong contrast |
| Minecraft | Green and brown, pixel vibe, sharp edges |
| Roblox | Red and gray, clean, chunky buttons |
| Neon Night | Black with pink and cyan neon |
| Clean Light | Bright and minimal |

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
  "background_image": null
}
```

- `colors` — page background, card surface, main accent, button color,
  text and muted text (hex colors).
- `font` — a Google Fonts family name (loaded automatically), or a system
  font name.
- `radius` — corner rounding in pixels (0 = sharp, 28 = very round).
- `glow` — neon glow around cards and headings.
- `gradient` — optional CSS gradient for the page background.
- `background_image` — optional image URL for the page background.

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
- `POST /action` — `pause`, `resume`, `cancel`, `heaters_off` (JSON)
