# AWP - Desktop Alchemy 🧪✨

[![Python](https://img.shields.io/badge/Python-3.9%2B-green)](https://python.org)
[![Qt](https://img.shields.io/badge/Qt-6-purple)](https://qt.io)
[![Refactored](https://img.shields.io/badge/status-desktop--alchemy-brightgreen)](https://github.com/wedel-tech-art/awp-automated-wallpaper)
[![License](https://img.shields.io/badge/License-MIT%2BGPLv3-lightgrey)](LICENSE)

## 🎯 What is Desktop Alchemy?

Most wallpaper managers rotate images.
AWP **transmutes** your entire desktop environment.

Each workspace becomes a distinct visual identity — with its own themes, icons, cursors, and wallpapers — all synchronized through a unified, intelligent architecture. From a single color, AWP **bakes** complete GTK and icon themes, creating harmony across your entire system.

## 🚀 Key Features

### 🚪 AWP Launcher — The Front Door (V3.18)

**`awp_launcher.py`** is the entry point to the whole AWP toolkit — one window that shows the current state, launches the tools, and controls the daemon.

- **State dashboard:** current preset, desktop environment, daemon status (full/light/bypass), auto-rotation status, and the accent color — all live-updated every 3 seconds
- **Daemon control:** Start AWP (with a preset picker if none is active), Stop AWP, and Auto-Rotate toggle
- **Tool launcher:** Wini, Baker, Bath, DAB — each with a Launch button that turns green + disabled while the tool is running, then back to blue when it closes (single-instance-aware via `pgrep`)
- **Preset Cloner:** inline source/target combos, a "(All valid targets)" option, a live overwrite preview, and a Yes/No confirmation before running `preset_cloner.sh`
- **Details log:** the last `awp_start.sh` output is captured to `/dev/shm/awp_start.log` (raw, with ANSI codes); the Details button opens it in a scrollable dialog (ANSI codes stripped for readability)
- **Desktop menu entry:** `awp-launcher.desktop` puts the launcher in the application menu (`~/.local/share/applications/`)

> 💡 **Why a launcher?** AWP has many tools. The launcher is the "click the AWP icon" experience — the one place to see everything and start anything.

### 🏷️ Wallpaper Stamp — Identity on Every Wallpaper

The **stamp** is a small bottom-left block that identifies the workspace and the file: `[logo] WSx / divider / filename`. It comes in two forms — **render-time** (baked into the wallpaper when Wini generates it) and **runtime** (added by `nav.py` to the currently displayed wallpaper on demand).

#### Render modes

Wini's **Render** combo offers four modes. Each produces a distinct filename, so the modes never collide on disk:

| Mode | Filename | Visual |
|---|---|---|
| **Logo only** | `{logo}-{bg}-{hue}-{hex}.png` | Brand logo at template position |
| **Logo + stamp** | `{logo}-stamp-{bg}-{hue}-{hex}.png` | Logo + `WSx` / divider / filename |
| **Logo + stamp + badge** | `{logo}-stamp-badge-{bg}-{hue}-{hex}.png` | Same, with a dark translucent panel behind |
| **No logo (clean)** | `{bg}-{hue}-{hex}.png` | Background only |

Embedded backgrounds (`awp-center`, `swirldeb`, `mint`, `gnu-linux`) skip the logo and offer **Embedded** / **Embedded + stamp** / **Embedded + stamp + badge**, with filenames `stamp-{bg}-*` and `stamp-badge-{bg}-*`.

#### Runtime stamp — `nav.py stamp`

The runtime stamp is an on-demand effect, like `sharpen` or `tint`:

### Standard stamp: darkens light accents for readability
```
python3 nav.py stamp
```
### Badge stamp: full accent color, dark panel behind
```
python3 nav.py stamp --badge
```

The runtime stamp:

- **Preserves the original format** — a JPG wallpaper produces a JPG stamped output, a WebP produces WebP, an AVIF produces AVIF. The output goes to `~/awp/nav_files/` with the original extension intact.
- **Uses the AWP mark** (`awp-firma` SVG) as the stamp's logo — rendered in the same color as the text
- **Uses the workspace's `icon_color`** from the INI as the base color
- **Two modes** — the default darkens light accents (e.g. the yellow `#dcca00` on ws2 becomes a darker yellow), the `--badge` mode keeps the full accent and adds a dark translucent badge behind the stamp
- **Crisp on every format** — PNG lossless, JPEG q95 + 4:4:4 chroma, WebP lossless, AVIF q95 + `heic:chroma=444`

> 💡 **Why two modes?** A single automatic adjustment can't work for every wallpaper — a bright accent on a bright wallpaper needs darkening, the same accent on a dark wallpaper doesn't. Rather than guess, `nav.py` gives the user two modes: the **default** for wallpapers where the accent reads (or reads after darkening), the **`--badge`** for wallpapers where it doesn't.

### 🔒 Single-Instance Guarantee

Every GUI tool — Wini, Baker, Bath, DAB, and the Launcher — enforces **single-instance behavior** using `fcntl.flock` on a lock file in `/dev/shm/`.

- **How it works:** On startup, each tool acquires an exclusive lock on `/dev/shm/awp_<tool>.lock`. The lock is kernel-managed — it's released automatically when the process exits (normally or on crash), so no stale-lock handling is needed
- **What happens on a second launch:** the second instance prints "<Tool> is already running" to stderr, sends a `notify-send` notification, and exits with code 0
- **Empty marker files:** the `.lock` files persist in `/dev/shm/` (0 bytes, harmless); they're cleaned up by the logout script's `rm /dev/shm/awp*`
- **No conflicts with the CLI:** Wini's CLI mode (`--generate-wallpaper`) is *not* locked — the GUI can be open while the CLI is used (e.g. by Baker, scripts, or the `wini-regen.sh` workflow)

> 💡 **Why this matters:** two open Wini windows editing the same preset, or two Bakers baking the same theme directory, would race and corrupt output. The single-instance lock makes that impossible.

### 🧙 Wini — Wizard of INI (V3.17)

**Wini** is the new preset creator — a GUI wizard that replaces the old TEMPLATE workflow with a proper tool for building presets from scratch.

- **GUI Wizard:** Pick backend, OS, session, workspace count, and wallpaper style — no more hand-editing INI files or cloning a template preset
- **Automatic Folder Structure:** Creates the full preset tree (wallpapers, themes, icons, cursors) with all workspace folders in place
- **Wallpaper Generation Built-In:** Composes each workspace's wallpaper from the selected background + logo template, using the workspace's icon color
- **Shuffle Mode:** Randomizes colors and themes across all workspaces in one click, with smart assignment rules so no two workspaces look alike
- **Use INI Mode:** Source workspace data from the currently active preset — useful for regenerating or extending an existing setup
- **Live Preview HUD (`hud_preset`):** Shows per-workspace colors and resulting wallpaper filenames *before* you commit, so you see exactly what Wini will build
- **CLI Mode:** `wini --generate-wallpaper --template <id> --color <hex> --output <path>` for headless generation — used by the Thunar right-click "Regenerate Wallpapers" workflow
- **Safe Regeneration:** Existing wallpapers are moved to `wallpapers.old/` before a rebuild, so nothing is lost by accident

### 🖼️ Wallpaper Engine — `core/wallpaper.py` (V3.17)

The wallpaper composition engine now lives in its own module, so any AWP component can generate a wallpaper without touching the GUI:

- **`generate_wallpaper(template_id, hex_color, output_path)`** — composes one PNG from a template + color
- **`compute_wallpaper_name(hex_color, style_id)`** — canonical filename generator (`<prefix>-<hue>-<hex>.png`)

Wini uses this engine for both its GUI and CLI paths. The Wallpaper HUD (`hud_preset`) uses it for filename prediction. This means the same math drives every wallpaper AWP produces, whether it comes from a preset build or a command-line invocation.

### Wallpaper Backgrounds

The engine composes each wallpaper from a background + target color, with an optional logo stamped on top.

| Background | Type | Asset | Notes |
|---|---|---|---|
| `awp-center` | SVG | `wallpapers/svg/awp-center.svg` | AWP logo embedded |
| `swirldeb` | SVG | `wallpapers/svg/swirldeb.svg` | Debian swirl + wordmark |
| `mint` | SVG | `wallpapers/svg/mint.svg` | Mint logo |
| `deb-wav` | SVG | `wallpapers/svg/deb-wav.svg` | Debian waves (composite-ready) |
| `cave` | Image | `wallpapers/image/cave.png` | Original AWP creation |
| `fire` | Image | `wallpapers/image/fire.png` | **Not bundled** — see below |

> 💡 **`fire` background:** The `fire` raster background is not distributed in the repository. If you want to use the `*-fire` templates, drop your own `fire.png` into `~/awp/wallpapers/image/`. Any 1920×1080+ image works — the engine will hue-modulate it and composite the selected logo on top.

### 🖨️ Printer Improvements (V3.17)

The unified printer system now **auto-detects the calling module** — every log line is labeled with its real source file (`[AWP-themes]`, `[AWP-wallpaper]`, `[AWP-xfce]`, …) without any per-call configuration.

- **Auto-detection:** No more `set_backend()` calls scattered across modules — each print resolves its own module name from the call stack
- **Consistent labels:** Every AWP tool (baker, dab, bath, wini, daemons, backends, HUDs) shows accurate `[AWP-module]` prefixes in its terminal output
- **Removed the singleton footgun:** The old `set_backend()` at import time caused the last-loaded module to hijack every subsequent print. That whole class of bug is gone

### 🎨 Theme Polishing & Cinnamon Support (V3.16)

- **5 GTK Presets Polished:** Scrollbars now feature accent color "personality" — in general I used a idle (40% tint), hover (70%), and active (100%) opacity rule — with smooth transitions. All 5 themes now consistently use accent-driven scrollbars in GTK3 and GTK4.

| Preset | Status | Notes |
|--------|--------|-------|
| **Breeze** | ✅ Active | Classic, clean |
| **Mint-Relax** | ✅ Active | Darker, simpler (replaces Mint) |
| **Colloid** | ✅ Active | Gruvbox-inspired |
| **Graphite** | ✅ Active | Modern, clean |
| **Flat-Remix** | ✅ Active | Vibrant, colorful |
| ~~Mint~~ | ❌ Deprecated | Replaced by Mint-Relax |

- **Cinnamon Desktop Theme Support:** All presets now include full Cinnamon shell support. Scrollbars in Cinnamon menus and windows now match GTK behavior with accent-tinted sliders. The menu category "split" issue has been fixed with strategic padding adjustments.

- **New `mint-relax` GTK Preset:** Introduced a darker, simpler variant based on Mint-Relaxed by Dr-Mccoy (GPLv3). Mint is now deprecated in favor of mint-relax.

- **XFWM4 Polishing:** All xfwm4 themes have been refined for better consistency and visual quality.

- **Backend Fixes:** Cinnamon workspace detection improved, theme application streamlined.

### 🛁 Bath — "A Taste of AWP" Newbie-Friendly Baker-Themer (V3.15)

**Bath** is a standalone tool that gives users a **taste** of what AWP can do — without the complexity of presets, workspaces, or INI files.

- **One-Stop Shop:** GTK themes, icon themes, cursor themes, wallpaper — all in one window
- **On-the-Fly Theme Baking:** Pick any color and instantly bake a complete theme (GTK + Icons + Cursors)
- **Live Icon Preview:** See exactly what your icon theme looks like before applying it
- **Backend-Aware:** Automatically detects your DE and adapts theme application accordingly
- **System-Level Only:** Works with your current system themes — no presets, no workspaces, no complexity
- **Real-Time Feedback:** Color picker, previews, and immediate system updates

> 💡 **Bath is the gateway drug to AWP.** It's designed to show new users the power of AWP's theming engine without overwhelming them. Once you need more control (multiple workspaces, different wallpapers, presets), you graduate to **DAB + Baker**.

### 🔧 DAB — Pure Configurator (The Real Power Tool)

**DAB** is the workhorse of AWP — full preset management, workspace configuration, and system control.

- **Full Preset Access:** Switch between any preset from `presets/` directly from the dashboard
- **Tab-Free UI:** Clean, modern single-window design with workspace combo box
- **Live Theme Previews:** Color previews for GTK, Icon, and Cursor themes
- **HUD Integration:** Toggle Vertical and Horizontal (Bottom) upgraded HUDs with real-time mount detection and screen size auto-detection as well
- **Preset Indicator:** ✓ mark shows which preset is currently active in your system
- **Modern Action Buttons:** Color-coded actions matching Baker's sleek style

> 💡 **DAB is for power users.** It's the central control panel for managing multiple presets, configuring workspaces, and controlling the entire AWP ecosystem.

### 🧁 AWP Baker — Ultimate Theme Generation

**Baker** is a surgical theme generation tool with live previews and intelligent operations.

- **Live Icon Preview:** See exactly what your chosen icon template + color will look like before baking
- **Color Conflict Detection:** Prevents duplicate colors across workspaces
- **INI Theme Labels:** Shows current INI configuration for full context
- **Clean Workspace Mode:** Remove ONLY the current workspace's themes before baking
- **Fool Bake Mode:** Pure theme baking without touching your config — perfect for testing
- **Regenerate All:** Rebuild ALL themes from the INI file in one operation
- **Progress Bar:** Visual feedback with dynamic accent color matching

## 🧬 Version History (V3.7 → V3.14)

Condensed history — see the version timeline at the bottom for the full V3.x arc.

| Version | Highlights |
|---|---|
| **V3.14** | DAB presets, tab-free UI, HSV display in Baker, symlink cleanup |
| **V3.13** | DAB pure configurator, `preset_cloner.sh`, `awp_rotate.sh`, icon path enforcement, `mint` GTK preset, `awp-firma` SVG template |
| **V3.12** | Preset-based themes — self-contained presets with baked themes, symlink activation |
| **V3.11** | AWP Baker launch — standalone surgical theme generator, SVG templates, multi-preset support, Fool Bake / Regenerate / Clean modes |
| **V3.10** | Color engine evolution — refactored color math, independent icon presets, SVG-based Mint rebuild, Sweet-Hollow preset, standardized 3-value ratios |
| **V3.9**  | Light daemon mode — `_light` preset suffix, shared backends, no rotation |
| **V3.8**  | GTK/Icon/Cursor preset system — `ICON_REGISTRY`, hybrid PNG/SVG pipeline, XDG icon tree, XFWM4 support |
| **V3.7**  | Low-latency state bridge — RAM-backed `/dev/shm` sync, "park" action, backend-driven logic, unified printer, genetic theme/icon generation |

### 🚀 Desktop Environment Support

| Environment | Wallpaper | Icons | GTK | Cursors | WM Theme | Desktop Theme |
|-------------|-----------|-------|-----|---------|----------|---------------|
| **XFCE** | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| **Qtile/XFCE** | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| **Cinnamon** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **GNOME** | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| **MATE** | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| **Generic WM** | ✅ | ⚠️ | ⚠️ | ⚠️ | ❌ | ❌ |

> ⚠️ Generic WM support depends on gsettings availability

## 🚀 Quick Start (Presets and Symlinks Technology)

### 📦 Prerequisites

# Install System Tools & Python Bindings
```
sudo apt update
sudo apt install imagemagick python3-pyqt6 feh librsvg2-bin
```

# ⚡ Installation & First Run

For AWP to function correctly, the main directory must be named awp and reside in your home folder.

# Clone the repository
```
git clone https://github.com/wedel-tech-art/awp-automated-wallpaper.git
mv awp-automated-wallpaper/awp ~/awp
cd ~/awp
```

## 🎮 Usage

AWP ships with five tools — the Launcher, Bath, Dab, Baker, and Wini — plus a set of utility scripts.

## 🛁 BATH — "A Taste of AWP"

Bath is AWP's **gateway drug** — a simple, brainless tool that shows new users what AWP can do without overwhelming them with presets, workspaces, or INI files.

### ✨ Philosophy

Bath is **not** a replacement for DAB + Baker. It's a **taste** — a showcase of the theming engine that powers AWP. 

- **No Workspaces:** Just your current desktop
- **No Presets:** Works with your system as-is
- **No INI Files:** Everything is temporary and system-level
- **One Window:** All theming controls in one place

> 💡 **The Progression:** Bath → DAB → Baker. Start with Bath to see what's possible. When you need more control, move to DAB and Baker for the full AWP experience.

### 🎮 Bath Workflow

```
# Launch Bath
~/awp ./bath
```

## 🔧 DAB — The Power User's Dashboard

DAB is the central control panel for AWP. It's where you manage presets, configure workspaces, and control the entire AWP ecosystem.

### 🆕 HUD Integration

DAB now features **two HUDs** that can be toggled on/off directly from the dashboard:

- **HUD-V (Vertical):** Sidebar display showing current wallpaper, workspace info, and system stats
- **HUD-H (Horizontal):** Bottom dock display with real-time mount detection

**Features:**
- **One-Click Toggle:** Start/stop HUDs directly from DAB with the HUD-V and HUD-H buttons
- **Automatic Mount Detection:** HUDs now automatically detect and display mount information
- **State Persistence:** HUDs remember their state (on/off) across sessions
- **Keyboard Shortcuts:** `Ctrl+Shift+V` (HUD-V), `Ctrl+Shift+H` (HUD-H)

> 💡 **Why HUDs?** The HUDs provide at-a-glance information about your current workspace, wallpaper, and system state. Perfect for users who want real-time colorful feedback.

**Keyboard Shortcuts:**
- `Ctrl+B` — Backup INI
- `Ctrl+R` — Reset to INI
- `Ctrl+S` — Save INI
- `Ctrl+T` — Toggle rotation
- `Ctrl+Q` — Quit
- `Ctrl+Shift+V` — Toggle Vertical HUD
- `Ctrl+Shift+H` — Toggle Horizontal HUD

```
# Launch Dab
~/awp ./dab
```
## 🧁 BAKER — The Ultimate Theme Generation Tool

AWP Baker (`baker`) is a **standalone, surgical theme generation tool** that changes how you manage workspace colors forever.

### ✨ What Makes Baker Special

- **9 icon template presets** Pick from Adwaitaru, Neon, Mint, Breeze, Slot-Multicolor, Sweet, Sweet-Hollow, Rami, Besgnulinux.
- **5 GTK template presets** Pick from Mint, Breeze, Colloid, Graphite and Flat-Remix.
- **1 Cursor Template preset** Oxy Cursor Preset, based on Oxygen Cursors.
- **Color-Driven Design:** Pick ANY hex color → Instant SVG-based icon → Bake GTK + Icons + Cursors in one click.
- **Surgical Precision:** Update ONE workspace at a time — no more waiting for all 8 workspaces to rebuild.
- **Multi-Preset Support:** Work with ANY preset (current or not). Prepare themes for other DEs before switching.
- **SVG Template System:** Beautiful folder-style icons with 7+ templates (AWP, Debian, Ubuntu, Mint, KDE, GNOME, Plasma).
- **Fool Bake Mode:** Pure theme baking without touching your config — perfect for testing.
- **Regenerate All:** Rebuild ALL themes from the INI file in one operation.
- **Clean Start:** Remove ALL old themes before regenerating for a fresh start.
- **Clean Workspace:** Remove ONLY the current workspace's themes before baking — surgical cleanup.
- **Progress Bar:** Visual feedback with dynamic accent color matching.
- **Dark Theme with Dynamic Accents:** The UI adapts to your selected hex color in real-time.
- **INI Theme Labels:** Shows what themes are currently configured in the INI for full context.

### 🆕 Recent Enhancements

- **Icon Preview to be baked** Baker generates directly from svg templates how the new icon is going to look.
- **Clean Workspace Mode:** New checkbox to remove ONLY the current workspace's themes before baking — surgical cleanup without affecting other workspaces.
- **INI Theme Labels:** Theme presets now show what's currently configured in the INI file, giving you full context before making changes.
- **Adwaitaru Redesign:** The Adwaitaru icon preset has been updated with a more AWP-style aesthetic, maintaining its clean look while fitting the AWP design language.
- **Neon Preset Fixes:** All neon icons now have consistent color and opacity across the entire set for a more polished look.
- **Progress Bar Accent Color:** The progress bar now dynamically matches your selected hex color for a cohesive visual experience.

### 🎨 SVG Templates

| Template | Description |
|----------|-------------|
| **awp** | Custom AWP logo (stylized "AWP" in one stroke) |
| **awp-firma** | AWP signature stroke with transparent background |
| **debian** | Debian swirl, classical |
| **swirldeb** | Debian swirl + "debian" text (balanced design) |
| **ubuntu** | Ubuntu circle of friends logo |
| **mint** | Linux Mint leaf logo |
| **kde** | KDE gear logo |
| **gnome** | GNOME foot logo |
| **plasma** | Plasma/KDE logo |

### 🎮 Baker Workflow

```
# Launch Baker
~/awp ./baker
```

## 🧙 WINI — The Preset Creator Wizard

**Wini** is AWP's preset creation wizard. It replaces the old TEMPLATE workflow with a GUI that builds a complete preset from scratch — folder structure, INI file, and per-workspace wallpapers, all in one shot.

### ✨ What Makes Wini Special

- **GUI Wizard:** Pick backend, OS, session, workspace count, and wallpaper style from a single window — no hand-editing INI files, no cloning templates
- **Automatic Folder Structure:** Creates the full preset tree (`wallpapers/`, `themes/gtk`, `themes/icons`, `themes/cursors`) with all workspace folders in place
- **Wallpaper Generation Built-In:** Composes each workspace's wallpaper from your selected background + logo template, using the workspace's assigned color
- **Shuffle Mode:** Randomizes colors and themes across all workspaces in one click — with smart assignment rules so no two workspaces end up looking alike
- **Use INI Mode:** Source workspace data from the currently active preset — useful for regenerating or extending an existing setup without starting from scratch
- **Live Preview HUD:** Shows per-workspace colors and resulting wallpaper filenames *before* you commit, so you see exactly what Wini will build
- **Safe Regeneration:** Existing wallpapers are moved to `wallpapers.old/` before a rebuild — nothing is lost by accident
- **CLI Mode:** `wini --generate-wallpaper --template <id> --color <hex> --output <path>` for headless generation, useful for scripting or right-click integration

### 🎮 Wini Workflow

Launch the wizard:

```
# Launch Wini
~/awp ./wini
```

Pick your settings, hit **WINI**, and a complete preset is created in `~/awp/presets/<preset-name>/`. From there:

```
# Bake the themes for the new preset
./baker

# Activate the preset
./awp_start.sh <preset-name>
```

### 💻 CLI Mode (Headless Wallpaper Generation)

Wini also works as a headless wallpaper renderer — no GUI required:

```
# Generate a single wallpaper
wini --generate-wallpaper --template awp-center --color "#b7004f" --output ~/wallpaper.png
```

This is the same engine Wini's GUI uses. Any script or tool can call it to produce a wallpaper from a template + color pair.

> 💡 **TEMPLATE is gone.** The old `presets/TEMPLATE/` showcase preset has been retired. Wini is the new way to create presets — faster, safer, and shaped to how AWP actually works.

### 🆕 Live Preview HUD

Wini's HUD (`hud_preset`) is bundled in the wizard — toggle it on with the **HUD** button:

- **Per-workspace preview:** Shows the color and resulting wallpaper filename for every workspace
- **Live updates:** Re-renders instantly when you change backend, session, workspace count, shuffle, or wallpaper style
- **Shuffle-aware:** When Shuffle is on, the HUD shows the randomized colors that will actually be used
- **INI-aware:** When Use INI is on, the HUD reflects the source preset's real workspace data

> 💡 **Why a HUD?** Because picking a color and *seeing* what wallpaper it produces are two different things. The HUD closes that gap — you know what you're getting before you click WINI.

### Preset Cloner Tool

Clone your current preset configuration to all other presets with one command:

```
# Clone to ALL presets (except current)
./preset_cloner.sh

# Clone to a specific preset
./preset_cloner.sh xfce-debian
```
This tool ensures all your presets share the same themes, wallpapers, and configuration while keeping their individual identities (os_detected, etc.).

### Rotation Control

Toggle wallpaper rotation on/off with awp_rotate.sh:

```
# Toggle rotation (switches between full and light daemon)
./awp_rotate.sh
```
Works from terminal or as a keybinding. For Qtile, it functions as rotation on/off.

## Manual Navigation

### Next wallpaper
```
python3 nav.py next
```
### Previous wallpaper
```
python3 nav.py prev
```
### Delete current wallpaper
```
python3 nav.py delete
```
### Sharpen current wallpaper (temporary, via ImageMagick)
```
python3 nav.py sharpen
```
### Apply saturation to wallpaper (temporary, via ImageMagick)
```
python3 nav.py color
```
### Convert wallpaper to black and white (temporary, via ImageMagick)
```
python3 nav.py black
```
### Tint current wallpaper with the workspace accent (temporary, via PIL)
```
python3 nav.py tint
```
### Stamp the current wallpaper with the workspace identity (temporary)
```
python3 nav.py stamp
```
### Stamp the current wallpaper with a dark badge behind it
```
python3 nav.py stamp --badge
```

### Recommended Keybindings

- `Alt + shift + Right` → Next wallpaper
- `Alt + shift + Left` → Previous wallpaper
- `Alt + shift + d` → Delete current wallpaper
- `Alt + shift + s` → Sharpen wallpaper
- `Alt + shift + c` → Colorize wallpaper
- `Alt + shift + b` → Convert wallpaper to black and white
- `Alt + shift + t` → Tint wallpaper with workspace accent
- `Alt + shift + x` → Stamp wallpaper
- `Alt + shift + z` → Stamp wallpaper (badge)

> [!TIP]
> **Non-Destructive Editing:** Last 6 effects are applied to a temporary copy in the `awp/` folder. The original wallpaper remains untouched. If you love a modified version (e.g., a sharpened or B&W version), you can manually replace the original file in your library with the processed one from the `awp/` directory.
>
> 💡 **Tint is workspace-aware.** Unlike `sharpen`, `color`, and `black` (which transform the image blindly), `tint` reads the current workspace's accent color from `/dev/shm` and colorizes the wallpaper toward it — same hue, same saturation family, preserving original luminance. It's the only effect that changes the mood of the image rather than just how it looks.
> 💡 **Stamp modes:** `nav.py stamp` darkens light accents for readability, while `nav.py stamp --badge` keeps the full accent color and adds a dark translucent badge behind the stamp. Both preserve the original format (JPG → JPG, WebP → WebP, AVIF → AVIF) and use the AWP mark as the stamp's logo.

## Screenshots

### AWP Launcher
![Launcher Main Window](screenshots/launcher_main.png)

### Wini - Preset Creator
![Wini Main Window](screenshots/wini_main.png)
*Wini's preset creation wizard — backend, OS, session, workspace count, and wallpaper style.*

### Bath - Baker-Themer
![Bath Main Window](screenshots/bath_main.png)

### Dab - Dashboard
![Dab Main Window](screenshots/dab_main.png)

### Baker - Theme Generator
![Baker Main Window](screenshots/baker_main.png)

*Baker's main interface showing workspace selection, color picker, and theme presets.*


## 📁 Project Structure
```
awp-automated-wallpaper/
├── awp/                            # Main Application Directory
│   ├── awp_launcher.py             # 🚪 AWP Launcher (state dashboard + tools)
│   ├── bath                        # 🛁 "Taste of AWP" — for newbies baker-themer
│   ├── baker                       # 🧁 Surgical theme generator
│   ├── dab                         # 🎛️ AWP Dashboard (presets, workspaces, HUDs)
│   ├── wini                        # 🧙 Preset creator wizard (GUI + CLI)
│   ├── core/                       # Centralized business logic
│   │   ├── actions.py              # Core wallpaper operations
│   │   ├── config.py               # Configuration management
│   │   ├── constants.py            # Paths, colors, capability matrix
│   │   ├── printer.py              # 🖨️ Unified printing system (V3.6)
│   │   ├── runtime.py              # Runtime state management
│   │   ├── themes.py               # Theme baking engine (Genetic logic)
│   │   ├── wallpaper.py            # 🖼️ Wallpaper composition engine
│   │   └── utils.py                # Utility functions
│   ├── backends/                   # Desktop environment backends
│   │   ├── __init__.py             # Dynamic backend factory
│   │   ├── xfce.py                 # XFCE backend (with orchestrator)
│   │   ├── qtile_xfce.py           # Qtile/XFCE hybrid
│   │   ├── cinnamon.py             # Cinnamon backend
│   │   ├── gnome.py                # GNOME backend
│   │   ├── mate.py                 # MATE backend
│   │   └── generic.py              # Generic WM fallback
│   ├── template-theme-presets/     # GTK
│   ├── template-icon-presets/      # PNG's + scalable SVG's
│   ├── template-cursor-presets/    # Cursor preset templates (currently oxy)
│   ├── wallpapers/                 # 🖼️ Wallpaper sources
│   │   ├── image/                  # Raster backgrounds
│   │   └── svg/                    # SVG templates (hue-shifted by the engine)
│   ├── awp-icon-mom/               # The "Mother" icon template
│   ├── awp-logos.tar.gz            # 6 folders with 360 AWP icons PNG/SVG
│   ├── logos/                      # Active workspace icons (symlinks)
│   ├── daemon.py                   # Full background service (with rotation)
│   ├── daemon-light.py             # Light background service (no rotation)
│   ├── nav.py                      # Navigation controller
│   ├── hud_vertical.py             # Sidebar system monitor
│   ├── hud_bottom.py               # Bottom dock monitor
│   ├── hud_preset.py               # 🧙 Preset preview HUD (Wini)
│   ├── awp_rotate.sh               # Rotation toggle (full ↔ light daemon)
│   ├── preset_cloner.sh            # Clone current preset to all others
│   └── awp_start.sh                # Identity manager & startup script
├── screenshots/                    # GitHub previews
├── .gitignore
├── LICENSE
└── README.md
```
### 📅 Version Timeline

| Version | Date | Key Feature |
|---------|------|-------------|
| **V3.18** | Dec 2026 | 🏷️ **Stamps, Badge & Launcher** — Wallpaper stamp feature (render-time `stamp`/`stamp-badge` modes in Wini + runtime `nav.py stamp` / `nav.py stamp --badge`), the new AWP Launcher (state dashboard + tool launcher + preset cloner + details log), single-instance locks for all GUI tools, format-preserving stamp output (JPG/PNG/WebP/AVIF), and a batch of fixes. |
| **V3.17** | Oct 2026 | 🧙 **Wini Wizard & Wallpaper Engine** — New preset creation GUI (`wini`) replaces the TEMPLATE workflow. Standalone wallpaper module (`core/wallpaper.py`) with CLI mode. Auto-detecting printer labels. `hud_preset` for live previews. Numerous fixes across backends, daemons, and HUDs. |
| **V3.16** | Aug 2026 | 🎨 **Theme Polishing & Cinnamon Support** — Full Cinnamon desktop theme support with scrollbar consistency. New `mint-relax` GTK preset (based on Mint-Relaxed by Dr-Mccoy, GPLv3). Mint preset deprecated. XFWM4 polishing. Backend fixes for Cinnamon workspace detection. |
| **V3.15** | Aug 2026 | 🛁 **Bath Launch** — "Taste of AWP" newbie-friendly baker-themer. Live icon previews in Bath and Baker. Color previews in DAB. HUD integration with automatic mount detection and toggle buttons in DAB. Backend enhancements across all DEs. Executables renamed to `baker`, `dab`, `bath`. |
| **V3.14** | Jul 2026 | 🔧 Dashboard Upgrade — DAB now features presets, tab-free UI, modern buttons, preset indicator, renamed to `dab`. HSV display in Baker. Floating window fix. Symlink cleanup. Mint audio icons updated. |
| **V3.13** | Jul 2026 | 🔧 DAB Pure Configurator — Baking/color detection removed from DAB. New preset_cloner.sh and awp_rotate.sh utilities. Icon path enforcement to logos/. Daemon wallpaper index sync fixed. New GTK preset (mint) and SVG template (awp-firma). |
| **V3.12** | Jul 2026 | 🎨 Preset-Based Themes — Self-contained presets with baked themes, symlink activation, TEMPLATE showcase |
| **V3.11** | Jul 2026 | 🧁 AWP Baker — Standalone color & theme generator with SVG templates, multi-preset support, surgical operations, and progress bar |
| **V3.10** | Jun 2026 | 🧬 Color Engine Evolution — Refactored color math, independent icon presets, SVG-based Mint rebuild, Sweet-Hollow preset, standardized 3-value ratios |
| **V3.9** | Jun 2026 | 🔆 Light Daemon Mode — `_light` preset suffix for no-rotation operation, shared backends, zero duplication |
| **V3.8** | May 2026 | 🎨 GTK & Icon Preset System — Unified `ICON_REGISTRY`, hybrid PNG/SVG baking pipeline, scalable XDG icon tree with auto-generated symlinks, and mathematically pure SVG color replacement |
| **V3.7** | Mar 2026 | ⚡ Backend Logic Delegation + State Consolidation |
| **V3.6** | Feb 2026 | 🖨️ Unified Printer System + 🖱️ Cursor Refresh + 🧠 Capability Matrix |
| **V3.5** | Feb 2026 | 🧬 Dual-Genetic Baking (Themes + Icons) |
| **V3.4** | Feb 2026 | 🏗️ Core Consolidation (Zero Duplication) |
| **V3.3** | Feb 2026 | 🛰️ Runtime State Engine + Native HUDs |
| **V3.2** | Feb 2026 | 🔍 Surgical Precision + Hover-to-Hex |
| **V3.1** | Feb 2026 | 🔌 Universal Logic + Core Sanitization |
| **V3.0** | Jan 2026 | 🧠 Genetic Intelligence + Qt6 |
| **V2.2** | Jan 2026 | ⚡ Lean Mode + Hybrid Backends |
| **V2.1** | Jan 2025 | 🧰 Centralized Utilities |

## 🔧 Troubleshooting

### Start log

`awp_start.sh` output is captured to `/dev/shm/awp_start.log` when started via the launcher's **Start AWP** button. The launcher's **Details** button opens it in a scrollable dialog — useful when a dependency is missing (e.g. `qt6ct`, `feh`, `rsvg-convert`) and the start fails or warns.

If you run `awp_start.sh` manually, the output goes to the terminal — not to the log.

### Wallpaper stamp not visible?

- **Render-time stamp (Wini):** Check that the Render combo is set to "Logo + stamp" or "Logo + stamp + badge". The filename should contain `-stamp-` or `-stamp-badge-`.
- **Runtime stamp (`nav.py stamp`):** The stamp is written to `~/awp/nav_files/<original-name>.<ext>`. The original wallpaper in `~/ws/wsN/` is untouched — if you don't see the stamp, you may still be looking at the original. `nav.py park` restores the original.
- **Stamp too faint on a bright wallpaper?** Use `nav.py stamp --badge` — the dark translucent panel guarantees contrast.
- **Stamp on a WebP looks blurry?** WebP is saved lossless (no chroma smear). If you still see artifacts, check that the wallpaper isn't being re-encoded by a downstream tool.
- **Stamp on AVIF looks pixelated?** AVIF is saved at q95 with `heic:chroma=444` (full-resolution chroma — required for colored text). If it's still degraded, your ImageMagick's libheif delegate may be ignoring the flag.

### Wini not creating wallpapers?
- Ensure `imagemagick` and `rsvg-convert` are installed: `sudo apt install imagemagick librsvg2-bin`
- If a background has no logo variant available, Wini will warn at Create time
- Wallpaper colors come from each workspace's `icon_color` in the INI — check the INI's `[wsN]` sections
- Old wallpapers are preserved in `wallpapers.old/` inside the preset if you need to recover

### Baker not generating icons?
- Ensure `rsvg-convert` is installed: `sudo apt install librsvg2-bin`
- Check that SVG templates exist in `core/constants.py`
- Try Fool Bake mode to isolate the issue

### Missing Printer Prefixes?
The printer auto-detects the calling module. If you see `[AWP]` with no module name:
- The call is likely from a subprocess or an import-time top-level statement
- Ensure the module imports the printer (`from core.printer import get_printer`)
- Check that the calling function is running inside an AWP module (not a one-off script)

### Themes Not Applying?
- Run **Baker** (`./baker`) to generate missing themes for the current workspace
- Check that `~/.themes/` and `~/.icons/` contain symlinks to your preset's themes
- Ensure your DE is correctly detected in `awp_config.ini`
- Run `./awp_start.sh [PRESET_NAME]` to recreate all symlinks

### Dashboard Shows Greyed Out Options?
That's normal! The UI intelligently disables options your DE doesn't support:
- **Window Theme**: Only for XFCE, MATE, Cinnamon
- **Desktop Theme**: Only for Cinnamon

### Icon Path Issues?

AWP now enforces that all workspace icons point to `~/awp/logos/` (symlinks to presets). If you see broken icons:

1. Run `./awp_start.sh [PRESET_NAME]` to recreate symlinks
2. Check that `~/awp/logos/ws{N}.png` exists and points to the preset
3. If paths are incorrect, `awp_start.sh` will automatically fix them

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.

## 📄 License

AWP is licensed under the MIT License. However, AWP includes and integrates code and visual assets from various third-party projects under their respective licenses:

- **MIT License:** AWP core code, AWP original artwork (including the `cave` raster background and `awp-center` SVG background), AWP-Firma SVG template, AWP logo designs, and the `mint` icon preset (original AWP creation).

- **GPLv3:** GTK themes (breeze, colloid, flat-remix, graphite, mint, mint-relax), icon themes (slot-multicolor, breeze, sweet, sweet-hollow, adwaitaru, neon, rami, besgnulinux), and the Oxygen Cursors theme. See the Visual Preset Credits table for full attribution.

- **LGPL:** Breeze GTK theme from KDE Community.

All bundled assets remain under their respective upstream licenses. Modified assets are redistributed in compliance with their original license terms.

See the LICENSE file for the full MIT license text and the Visual Preset Credits section for complete attribution details of all bundled third-party assets.

### 📦 AWP Logos Asset Package

AWP includes a comprehensive asset package (`awp-logos.tar.gz`) containing **3 distinct AWP logo designs**, each available in **SVG and PNG formats**, across **360 carefully curated colors**.

```
📦 awp-logos.tar.gz
├── logos-awp-svg/                          # Scalable Vector Graphics
│   ├── awp-assets-{hue}-{color}.svg        # Design 1 × 360 colors
├── logos-dark-svg/                         # Scalable Vector Graphics
│   ├── awp-dark-{hue}-{color}.svg          # Design 2 × 360 colors
├── logos-firma-svg/                        # Scalable Vector Graphics
│   ├── awp-firma-{hue}-{color}.svg         # Design 3 × 360 colors
├── logos-awp-png/                          # PNG renders (512x512)
│   ├── awp-assets-{hue}-{color}.png        # Design 1 × 360 colors
├── logos-dark-png/                         # PNG renders (512x512)
│   ├── awp-dark-{hue}-{color}.png          # Design 2 × 360 colors
└── logos-firma-png/                        # PNG renders (512x512)
    └── awp-firma-{hue}-{color}.png         # Design 3 × 360 colors
```

**3 designs × 360 colors × 2 formats = 2,160 unique icons!** 🎨

### 🎨 The 3 AWP Designs

| Design | Description |
|--------|-------------|
| **logos-awp** | Classic AWP logo — stylized "AWP" in one continuous stroke |
| **logos-dark** | Alternative AWP logo — black background colored "AWP" logo |
| **logos-firma** | No background, just the AWP "signature" — contemporary take on the AWP identity |

> 💡 These designs are **original AWP creations**, available for use with any AWP workspace. The SVG versions are fully scalable, while the PNG versions are pre-rendered at 512x512 for immediate use.

### 🙏 Tribute & Inspiration

The SVG templates in constants.py are a tribute to the open-source community:

- **Debian and Swirldeb** — For the philosophy of freedom
- **Mint** — For the elegant Mint-Y GTK and Icon themes
- **KDE and Plasma** — For the Plasma desktop and Breeze theme

> 💙 **"We stand on the shoulders of giants."** — All community tribute templates are created as artistic reinterpretations, not endorsed by or affiliated with their respective projects.

### Visual Preset Credits (Icons, GTK & Cursor Themes)

AWP includes modified and adapted visual presets derived from the following open-source projects and redistributed and/or transformed under their respective licenses.

| Preset | Category | Based On | Author | License | Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| slot-multicolor | Icon | Slot-Multicolor-Dark-Icons | L4ki | GPLv3 | [GitHub](https://github.com/L4ki/Slot-Plasma-Themes) |
| breeze | Icon | Breeze Chameleon Dark (KDE) | L4ki | GPLv3 | [GitHub](https://github.com/L4ki/Breeze-Chameleon-Icons) |
| sweet | Icon | Sweet (filled variant) | EliverLara | GPLv3 | [GitHub](https://github.com/EliverLara/Sweet) |
| sweet-hollow | Icon | Sweet (hollow variant) | EliverLara | GPLv3 | [GitHub](https://github.com/EliverLara/Sweet) |
| adwaitaru | Icon | Adwaitaru | ricardoherreramx | GPLv3 | [GitHub](https://github.com/ricardoherreramx/adwaitaru) |
| mint | Icon | AWP Original + some added SVG/PNG | AWP Original + Various | MIT/GPLv3 | Built from scratch |
| neon | Icon | Royal-Z / Neon | SethStormR | GPLv3 | [GitHub](https://github.com/SethStormR/Royal-Z) |
| rami | Icon | Rami (based on Kora) | Rami | GPLv3 | [Gnome-Look](https://www.gnome-look.org/p/2216265) |
| besgnulinux | Icon | Besgnulinux Icon Theme | besgnulinux | **Custom Permission (GPL-compatible)** | [Gnome-Look](https://www.gnome-look.org/p/1832128) |
| breeze | GTK | Breeze GTK | KDE Community | LGPL / GPL | [Website](https://kde.org) |
| colloid | GTK | Colloid GTK Theme | vinceliuice | GPLv3 | [GitHub](https://github.com/vinceliuice/Colloid-gtk-theme) |
| flat-remix | GTK | Flat Remix GTK | daniruiz | GPLv3 | [GitHub](https://github.com/daniruiz/flat-remix-gtk) |
| graphite | GTK | Graphite GTK | vinceliuice | GPLv3 | [GitHub](https://github.com/vinceliuice/Graphite-gtk-theme) |
| mint | GTK | Mint-Y-Dark-Aqua | Linux Mint Team | GPLv3 | [Website](https://linuxmint.com) |
| mint-relax | GTK | Mint-Relaxed | Dr-Mccoy | GPLv3 | [OpenDesktop](https://www.opendesktop.org/p/2302153) |
| oxy | Cursor | Oxygen Cursors | KDE Community | LGPL / GPL | [Website](https://kde.org) |

> ℹ️ **Mint Icon Preset (AWP Original):** The `mint` preset included in AWP is **not** a direct copy of Mint-Y-Purple. It is a **completely original SVG-based rebuild** created from scratch and made to resemble Mint-Y-Purple but using svg folder structures inspired by `slot-multicolor` and label/emblem design language from `adwaitaru`. While the name pays homage to the Linux Mint aesthetic, the artwork, gradients, and color relationships are original AWP creations.

> ℹ️ **Sweet/Sweet-Hollow Presets:** Both presets are derived from the original Sweet icon theme by EliverLara. `sweet` uses the filled variant, while `sweet-hollow` uses the hollow variant with modified color relationships for a neon-inspired aesthetic. Both are redistributed under GPLv3.

> ℹ️ **Besgnulinux Preset:** Used with explicit permission from the creator (besgnulinux) who stated: *"You can share them or make changes to them."* Modified and enhanced for AWP Icon Presets. Original design available at [Gnome-Look](https://www.gnome-look.org/p/1832128/).

> ℹ️ **DeepMacOS Icons:** Trash icons used from the DeepMacOS IconTheme, distributed under GPLv3. Original design available at [OpenDesktop](https://www.opendesktop.org/p/2104775).

AWP does not claim ownership of bundled visual assets. Icon, GTK and cursor presets remain under their respective upstream licenses and are redistributed and/or modified in accordance with those terms.

## 🙏 Acknowledgments

- Built with Python 3 and PyQt6.
- Tested on Linux Mint XFCE, Debian, and other major distributions.
- Theme, cursor and visual preset workflows are inspired by the excellent work of the KDE, Linux Mint, XFCE, GNOME and wider Linux desktop communities.

- **Visual Preset Credits:** slot-multicolor (L4ki), breeze (L4ki/KDE), sweet & sweet-hollow (EliverLara), adwaitaru (ricardoherreramx), neon (SethStormR), rami (Rami author), **besgnulinux (besgnulinux)**, **deepmacos (mirabellalorenzo03)**, colloid (vinceliuice), flat-remix (daniruiz), graphite (vinceliuice), and Oxygen Cursors (KDE Community). See the License section for full attribution details.

- **Special Thanks to Dr-Mccoy** for the Mint-Relaxed GTK theme ([OpenDesktop](https://www.opendesktop.org/p/2302153)), which served as the foundation for the `mint-relax` preset. Dr-Mccoy is a retired CG artist and front-end developer who creates open-source themes for Linux as a way to share their passion and contribute to the community. Mint-Relaxed is a modern, 4k-ready GTK theme based on Mint-Y-Dark-Aqua, optimized for Cinnamon desktop, and distributed under GPLv3.

- **Special Credit:** The AWP `mint` icon preset is an **original AWP creation** — rebuilt from scratch with most assets converted to original SVG artwork. Distributed under the MIT License as part of AWP.

- **GTK Mint Theme Credit:** The AWP `mint` GTK theme is based on Mint-Y-Dark-Aqua from the Linux Mint project. Modified and enhanced for AWP's color-driven baking engine. Distributed under GPLv3.

- **AWP-Firma SVG Template:** Original AWP creation — the signature stroke design with transparent background. Available as an SVG template in Baker.

- **AWP Logo Designs:** The 3 AWP logo designs in `awp-logos.tar.gz` are original creations. Available in SVG and PNG formats across 360 colors.

- **AWP Wallpaper Backgrounds:** The `cave` raster background and `awp-center` SVG background are original AWP creations, distributed under the MIT License as part of AWP.

- **Debian-Derived Backgrounds:** `deb-wav.svg` and `swirldeb.svg` are artistic reinterpretations using Debian's public color palette and logo shapes (the Debian swirl). They are not endorsed by or affiliated with the Debian Project.

- **SVG Templates:** The AWP Baker SVG templates (awp, debian, swirldeb, ubuntu, mint, kde, gnome, plasma) are artistic reinterpretations created as tributes to the open-source projects that inspire us.

- Special thanks to the open-source community and all AWP users.
