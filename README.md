<div align="center">

# ⚡ Alpha Party Window
### *A sleek, Dual Clay & Cyber-Glass Party Window overhaul for BombSquad — fast, expressive, and crafted for players.*

![Version](https://img.shields.io/badge/version-1.43-00e5ff?style=for-the-badge)
![API](https://img.shields.io/badge/BombSquad%20API-9-ff9100?style=for-the-badge)
![License](https://img.shields.io/badge/license-MIT-00e676?style=for-the-badge)
![Platform](https://img.shields.io/badge/platform-Android%20%7C%20PC%20%7C%20Mac-9e9e9e?style=for-the-badge)

[📦 Releases](../../releases) • [🐛 Report a Bug](../../issues) • [📖 Quick Usage](#-how-to-use)

</div>

---

## ✨ Features

| ✨ Feature | 📝 Description |
|------------|----------------|
| 🧱 **Dual Clay & Cyber-Glass UI** | Switch anytime between classic **Clay UI** and **Glass UI** in a unified Chat layout with sculpted external side & top docks, plus **Small / Medium / Large** sizing |
| ✨ **Keyword-Only Text Glow & Alerts** | Automatically glows **only matched watch words** and your own V2 / profile / nickname letters (no background strip), with alert sound, 6 colors, `Low/Med/High` glow & Live Preview |
| ⭐ **Live Saved Servers & History** | Pin favorite servers (`📌`), view live **`cur/max` player count**, UDP latency (`ms`) or **`● Closed`** status, **Edit** saved entries, one-tap **Rejoin**, and inspect **Server Visit History** |
| 🏷️ **Animated V2 Player Tag Stickers** | Stylish pill themes (*Obsidian Mist, Crimson Velvet, Midnight Cobalt, Amethyst Dusk, etc.*) with **Wave** / **Sync All** animations and a live preview editor |
| 🌐 **Universal & Romanized Translate** | Translate individual chats or the entire feed — supports native scripts plus Romanized chat (*Hinglish, Arabizi, RU Translit, etc.*) |
| 💬 **Smart Chat & Reply Customization** | Tap any row or use side dock `🌐`, `Copy`, `Reply`, `▲` / `▼`; customize **Chat Line Gap** (`Normal` / `Compact`), **Reply Name ON/OFF**, and view live `ms` ping inside the input bar |
| ⚡ **Quick Replies & Custom Commands** | Tap `Quick` → **`➕ Add / Manage Quick Replies...`**, or build Instant / Draft commands (`Kick`, `Ban`, `Mute`, + placeholders & reason tags) with a 4-button player menu |
| 🎨 **Live Theme, Roster & Nick Colors** | Customize window, roster name, and nickname colors with live preview cards (`No Nick` shown neatly when unset) |
| 🐉 **Quick Icons & ⭐ Favourites** | Clean icon popup organized into **Favourites**, **Emblems**, **Others**, and **All** (`Slot #1` sets your toolbar button icon) |
| 👋 **Auto Greet, Mute Restore & Logs** | Greet V2/AID friends cleanly, restore missed chats when unmuting players, track **Player Lists**, build formatted **Complaints**, and review dated **Session Chat Logs** |
| 🔔 **Manual Update Notifications** | Checks GitHub on boot without touching your files — notifies you with **Update**, **GitHub**, and **✕**, installing **only** when you click Update |
| 🛡️ **Crash Recovery** | Creates a `.bak` backup before every update and recovers automatically on load errors |

> 🧑‍💻 **Created by** `@chrosticey`

---

## 📦 Installation

Pick whichever method suits you best:

### Method 1 — In-Game Console One-Liner ⚡ *(Easiest)*

> Works on **all platforms** (Android, Windows, Mac, Linux) — no file manager required.

1. Open **BombSquad** → **Settings** → **Advanced** → **Dev Tools** → enable **Show Developer Console**
2. Go back to the main menu and tap the **`Dev`** button
3. Paste this line and press **Enter**:

```python
import urllib.request,os,ssl,babase,_babase; exec(urllib.request.urlopen("https://raw.githubusercontent.com/chrosticey/Alpha-party-window/main/install.py",context=ssl._create_unverified_context()).read().decode())
```

4. Wait for **"Installed! Please restart."**, then **restart BombSquad** ✅

---

### Method 2 — Ballistica Workspace Sync 🌐 *(No file manager needed)*

> Requires a free **V2 / Ballistica account** at [ballistica.net](https://ballistica.net).

1. Sign in to [ballistica.net](https://ballistica.net) and in BombSquad under **Settings → Account**
2. Open **Workspace** on [ballistica.net](https://ballistica.net) and create/select a workspace
3. Click **Add Files / Folders → Upload file** and upload [`alpha_party_window.py`](alpha_party_window.py)
4. In BombSquad go to **Settings → Account → Workspace** → **Sync Now** → **Restart BombSquad** ✅

---

### Method 3 — Manual File Copy 🗂️

| 🖥️ Platform | 📂 Mods Folder Path |
|-------------|---------------------|
| 🤖 **Android** | `Android/data/net.froemling.bombsquad/files/mods/` |
| 🍎 **Mac** | `~/Library/Application Support/BombSquad/mods/` |
| 🪟 **Windows** | `%APPDATA%\BombSquad\mods\` (`%LOCALAPPDATA%\BombSquad\mods\` on newer builds) |
| 🐧 **Linux** | `~/.bombsquad/mods/` |
| 🔎 **Any** | **Settings → Advanced → Show Mods Folder** |

1. Download [`alpha_party_window.py`](../../releases/latest)
2. Drop it into your mods folder and restart BombSquad ✅

---

## 📖 How to Use

| 🎯 Goal | 🖱️ Steps |
|---------|----------|
| **Switch Clay / Glass UI** | Menu (`⚙`) → **Switch to Glass UI / Switch to Clay UI** |
| **Window Size, Gap, Reply, Colors, Tags & Glow** | Menu (`⚙`) → **Customization & Style** *(unified hub with Size, Gap, Reply, Colors, Tag Stickers & Highlights)* |
| **Translate, Chat Logs, Auto Greet & Commands** | Menu (`⚙`) → **Tools & Automation** *(quick toggles + setup managers)* |
| **Saved Servers, Live Count & Pin** | Tap top **`★`** button → view `cur/max` players, ping / `Closed`, **`📌` Pin**, **Edit**, **Join**, or **Save** |
| **Rejoin / Visit History** | Left dock **`↺ Rejoin`** button to reconnect quickly, or top-right **`🕒`** dock for **Server Visit History** |
| **Player Actions & Quick Refresh** | Tap any player pill above chat for **Kickvote / Mention / Commands / Mute / AutoGreet / Complaint / Info**; tap `🔄` to cycle names |
| **Reply / Copy / Translate Chat** | Tap any chat row, or use `▲` / `▼` and right dock `🌐`, `Copy`, `Reply` |
| **Add or edit Quick Replies** | Tap **`Quick`** → **`➕ Add / Manage Quick Replies...`** → type & click **Add** |
| **Help, Feature Guide & Credits** | Menu (`⚙`) → **Help & Credits** |
| **Use dot commands in chat** | Send `.ip`, `.ping`, `.info`, or `.save` in the input box |

---

## 🔔 Manual Update System

```text
Game Launch ──(8s)──▶ Check version.json on GitHub (read-only)
                          │
        New version? ─────┴──▶ Show Update Banner + Updates Menu
                                  ├── [Update] ──▶ Backup .bak + Download + Validate + Prompt Restart
                                  ├── [GitHub] ──▶ Open repo to inspect code
                                  └── [✕]      ──▶ Hide until next game launch
```

- **Strict opt-in updates**: the plugin **never** modifies itself until you explicitly tap **Update**
- **Syntax verified**: downloads are checked with Python `ast.parse` and backed up to `.bak` before saving
- Prefer no version check at all? Set `APW_UPDATE_CHECK = False` near line `54` of `alpha_party_window.py`

---

## 🗑️ Uninstall

Paste into the BombSquad console:

```python
import os,_babase; os.remove(os.path.join(_babase.env()["python_directory_user"],"alpha_party_window.py")); print("Removed. Restart BombSquad.")
```

Or delete `alpha_party_window.py` from your mods folder manually.

---

## 📁 Repository Structure

```text
Alpha-party-window/
├── alpha_party_window.py   # Main Dual Clay & Glass party window plugin
├── install.py              # One-liner BombSquad console installer
├── version.json            # Version & changelog metadata for update checks
├── README.md               # Documentation
├── LICENSE                 # MIT License
└── .gitignore
```

---

## 🙌 Credits & Inspiration

<div align="center">

**Massive thanks and huge inspiration from ✨ *Fluffy Party Window* ✨ and *Advanced Party Window* — thank you for shaping the ideas and features behind this project.**

*MIT License • Made for the BombSquad community by `@chrosticey`*

</div>
