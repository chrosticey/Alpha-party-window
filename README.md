<div align="center">

# Alpha Party Window
### *A Dual Clay & Cyber-Glass Party Window overhaul for BombSquad — fast, customizable, and built for players.*

![Version](https://img.shields.io/badge/version-1.46-00e5ff?style=for-the-badge)
![API](https://img.shields.io/badge/BombSquad%20API-9-ff9100?style=for-the-badge)
![License](https://img.shields.io/badge/license-MIT-00e676?style=for-the-badge)
![Platform](https://img.shields.io/badge/platform-Android%20%7C%20PC%20%7C%20Mac-9e9e9e?style=for-the-badge)

[Releases](../../releases) • [Changelog](CHANGELOG.md) • [Report a Bug](../../issues) • [Quick Usage](#-how-to-use)

</div>

---

## Stuck on v1.45 on Android? Quick 1-Time Fix

If tapping **Update Now** in `v1.45` shows **`[Errno 1] Operation not permitted`**, update to `v1.46` **once** using this one-line command (no file manager needed):

1. Open **BombSquad** → **Settings** → **Advanced** → **Dev Tools** → turn ON **Show Developer Console**
2. Go back to the main menu, tap **`Dev`**, paste this line, and press **Enter**:

```python
import urllib.request,ssl; exec(urllib.request.urlopen("https://raw.githubusercontent.com/chrosticey/Alpha-party-window/main/install.py",context=ssl.create_default_context(),timeout=15).read().decode("utf-8"))
```

3. Restart BombSquad. From `v1.46` onward, future in-game updates work normally on Android.

*(Prefer manual download? Direct file: [alpha_party_window.py](https://raw.githubusercontent.com/chrosticey/Alpha-party-window/main/alpha_party_window.py))*

---

## Features

| Feature | Description |
|---------|-------------|
| **Dual Clay & Cyber-Glass UI** | Switch anytime between classic **Clay UI** and **Glass UI** in a unified Chat layout with sculpted external side & top docks, plus **Small / Medium / Large** sizing |
| **Scroll Lock & Adaptive Jump Button** | Stays anchored while reading older messages; displays a compact centered circular down button that adapts to your party window color (including automatic dark arrow contrast on white shades), hides smoothly at the bottom, and shows a `10:30` unread dot (`1`–`9`, `9+`), `1:30` highlight dot, and `2.8s` highlight jump banner |
| **3-Way Mention Picker & V2 Emblem** | Click any player pill to mention by **Profile Name**, **V2 Account Tag** (with V2 icon), or **Nickname**, with persistent profile caching across rounds |
| **Keyword-Only Text Glow & Alerts** | Glows only matched watch-word and your own name letters (no background strip), with alert sound, 6 colors, `Low / Med / High` intensity, and Live Preview |
| **Live Saved Servers & History** | Pin favorite servers, view live `cur/max` player counts, UDP latency (`ms`) or `Closed` status, edit saved entries, one-tap **Rejoin**, and inspect **Server Visit History** |
| **Animated V2 Player Tag Stickers** | Moody translucent rounded pill styles (*Obsidian Mist, Crimson Velvet, Midnight Cobalt, Amethyst Dusk, etc.*) with **Wave** / **Sync All** animations and a live preview editor |
| **Universal & Romanized Translate** | Translate individual messages or the live chat stream — supports native scripts plus Romanized chat (*Hinglish, Arabizi, RU Translit, etc.*) |
| **Smart Chat & Reply Customization** | Tap any row or use side dock Translate, `Copy`, `Reply`, `Up` / `Down`; customize **Chat Line Gap** (`Normal` / `Compact`), **Reply Name ON/OFF**, and view live `ms` ping inside the empty input bar |
| **Quick Replies & Custom Commands** | Manage custom quick replies in `Quick`, or build Instant / Draft commands (`Kick`, `Ban`, `Mute`, placeholders & reason tags) from the 4-button player menu |
| **Live Theme, Roster & Nick Colors** | Customize window, roster name, and nickname colors with live preview cards (`No Nick` displayed when unset) |
| **Quick Icons & Favourites** | Clean icon popup organized into **Favourites**, **Emblems**, **Others**, and **All** (`Slot #1` sets your toolbar icon) |
| **Auto Greet, Mute Restore & Logs** | Greet V2/AID friends cleanly, restore missed chats when unmuting players, manage **Player Lists**, file **Complaints**, and view dated **Session Chat Logs** |
| **Verified Opt-In Updates & Safe Recovery** | Verifies GitHub HTTPS certificates, validates `min_api`, writes verified `.bak` backups + atomic swaps on explicit user update, and asks confirmation before downloading any crash-repair copy |

> Created by `@chrosticey`

---

## Installation

> **Important Upgrade Note for Existing v1.43 Users:**  
> Earlier builds (`v1.43` and below) skipped HTTPS certificate verification in the in-game updater. In-game updates still work, or for a safer upgrade download [`alpha_party_window.py`](../../releases/latest) directly in your web browser, replace the file in your BombSquad mods folder, and fully restart BombSquad.

### Method 1 — In-Game Console One-Liner *(Recommended)*

> Works on Android, Windows, macOS, and Linux — no file manager required.

1. Open **BombSquad** → **Settings** → **Advanced** → **Dev Tools** → enable **Show Developer Console**
2. Return to the main menu and open **`Dev`**
3. Paste this verified HTTPS release-tag command and press **Enter**:

```python
import urllib.request,ssl; exec(urllib.request.urlopen("https://raw.githubusercontent.com/chrosticey/Alpha-party-window/main/install.py",context=ssl.create_default_context(),timeout=15).read().decode("utf-8"))
```

4. Wait for **"Installed! Please restart."**, then **restart BombSquad**.

> **If you see an HTTPS certificate error:** Do **not** disable SSL verification or install unverified files. Check that your device clock/date is accurate and system CA certificates are up to date, or use Method 3 below to download directly from GitHub Releases in a browser.

---

### Method 2 — Ballistica Workspace Sync

> Requires a free **V2 / Ballistica account** at [ballistica.net](https://ballistica.net).

1. Sign in to [ballistica.net](https://ballistica.net) and in BombSquad under **Settings → Account**
2. Open **Workspace** on [ballistica.net](https://ballistica.net) and select your workspace
3. Upload [`alpha_party_window.py`](../../releases/latest)
4. In BombSquad open **Settings → Account → Workspace** → **Sync Now** → **Restart BombSquad**

---

### Method 3 — Manual File Copy

| Platform | Mods Folder Path |
|----------|------------------|
| **Android** | `Android/data/net.froemling.bombsquad/files/mods/` |
| **Mac** | `~/Library/Application Support/BombSquad/mods/` |
| **Windows** | `%LOCALAPPDATA%\BombSquad\mods\` *(or `%APPDATA%\BombSquad\mods\`)* |
| **Linux** | `~/.bombsquad/mods/` |
| **Any** | **Settings → Advanced → Show Mods Folder** |

1. Download [`alpha_party_window.py`](../../releases/latest) from the `v1.46` GitHub Release
2. Copy it into your BombSquad mods folder and restart BombSquad.

---

## How to Use

| Goal | Steps |
|------|-------|
| **Switch Clay / Glass UI** | Menu → **Switch to Glass UI / Switch to Clay UI** |
| **Jump back to latest chat** | While scrolled up, tap the centered circular arrow button (shows unread count + highlight dot) or the highlight jump banner |
| **Window Size, Gap, Reply, Colors, Tags & Glow** | Menu → **Customization & Style** |
| **Translate, Chat Logs, Auto Greet & Commands** | Menu → **Tools & Automation** |
| **Saved Servers, Live Count & Pin** | Tap top **`★`** button → view `cur/max` players, ping / `Closed`, Pin, Edit, Join, or Save |
| **Rejoin / Visit History** | Left dock **Rejoin** button to reconnect, or top-right history dock for **Server Visit History** |
| **Player Actions & Quick Refresh** | Tap any player pill above chat for **Kickvote / Mention / Commands / Mute / AutoGreet / Complaint / Info**; tap refresh to cycle name modes |
| **Reply / Copy / Translate Chat** | Tap any chat row, or use `▲` / `▼` and right dock Translate, `Copy`, `Reply` |
| **Add or edit Quick Replies** | Tap **`Quick`** → **Add / Manage Quick Replies...** → enter text & press **Add** |
| **Help, Feature Guide & Credits** | Menu → **Help & Credits** |
| **Use dot commands in chat** | Send `.ip`, `.ping`, `.info`, or `.save` in the input box |

---

## Verified Update System

```text
Game Launch ──(8s)──▶ Check version.json via verified HTTPS (read-only + min_api check)
                          │
   Compatible update? ────┴──▶ Show Update Banner + Updates Window
                                  ├── [Update Now] ──▶ Download from approved origin
                                  │                    ──▶ Verify AST + Create .bak backup
                                  │                    ──▶ Atomic os.replace() + Prompt Restart
                                  ├── [View GitHub] ──▶ Open repo to inspect code
                                  └── [Dismiss]     ──▶ Hide until next launch
```

- **Strict opt-in updates**: never overwrites your plugin until you explicitly press **Update Now**
- **Verified HTTPS & origin allowlist**: rejects untrusted `download_url` redirects and invalid SSL certificates
- **Strict backup & atomic replace**: aborts safely without touching your live plugin if backup creation or syntax validation fails
- **Crash recovery prompt**: restores `.bak` automatically if usable, or asks before downloading a repair from GitHub
- To disable automatic boot version checks completely, set `APW_UPDATE_CHECK = False` near line `55` of `alpha_party_window.py`

---

## Uninstall

Paste into the BombSquad developer console:

```python
import os,_babase; os.remove(os.path.join(_babase.env()["python_directory_user"],"alpha_party_window.py")); print("Removed. Restart BombSquad.")
```

Or delete `alpha_party_window.py` from your mods folder manually.

---

## Repository Structure

```text
Alpha-party-window/
├── alpha_party_window.py   # Main Dual Clay & Glass party window plugin
├── install.py              # Verified HTTPS installer
├── version.json            # Release version, min_api, and changelog metadata
├── CHANGELOG.md            # Version history & release notes
├── README.md               # Documentation
├── LICENSE                 # MIT License
└── .gitignore
```

---

## Credits & Inspiration

**Massive thanks and inspiration from *Fluffy Party Window* and *Advanced Party Window* for shaping many ideas behind this project.**

*MIT License • Made for the BombSquad community by `@chrosticey`*
