<div align="center">

# ⚡ Alpha Party Window
### *A sleek, Classic Clay & Cyber-Glass Party Window overhaul for BombSquad — fast, expressive, and crafted for players.*

![Version](https://img.shields.io/badge/version-1.4-00e5ff?style=for-the-badge)
![API](https://img.shields.io/badge/BombSquad%20API-9-ff9100?style=for-the-badge)
![License](https://img.shields.io/badge/license-MIT-00e676?style=for-the-badge)
![Platform](https://img.shields.io/badge/platform-Android%20%7C%20PC%20%7C%20Mac-9e9e9e?style=for-the-badge)

[📦 Releases](../../releases) • [🐛 Report a Bug](../../issues) • [📖 Quick Usage](#-how-to-use)

</div>

---

## ✨ Features

| ✨ Feature | 📝 Description |
|------------|----------------|
| 🧱 **Unified Clay & Glass UI** | Clean single-tab **Chat** layout in both **Classic Clay** *(with sculpted clay nav dock)* and **Modern Glass** modes — switch anytime in `⚙` Menu |
| 🏷️ **Animated V2 Tag Stickers** | Dark moody animated player tag stickers (*Obsidian Mist, Crimson Velvet, Midnight Cobalt, Amethyst Dusk, Abyssal Slate, Smoked Rose, Ash Ember, Eclipse Drift, Plain*) with **Sync All / Wave** flow & live 3-pill preview |
| 🎨 **Colors & Live Preview** | Window color presets, RGB/Hex custom color picker, **Live Preview** card for Roster Player & Nickname colors *(plus `Sync Outlines` in Glass UI)* |
| 🌐 **Universal & Romanized Translate** | Translate individual chats or the entire feed — supports native scripts plus Romanized chat (*Hinglish, Arabizi, RU Translit, etc.*) |
| 💬 **Smart Chat & Clean Reply** | Tap any message to **Translate / Revert**, **Copy**, or **Reply** *(quotes up to 4 words cleanly without `@` or quotes)*; navigate with docked `▲` / `▼`, view live `ms` ping, and access `👥` / `🌐` / `Copy` / `Reply` on the right border |
| 👥 **Player Pills & 3-Way Cycle** | Tap any player pill for **Vote to Kick**, **Mention** *(clean name without `@`)*, **Kick (`cid`)**, **Custom Cmd**, **Mute**, **Auto Greet**, **Complaint**, & **Info**; tap `🔄` to cycle **Profile / V2 Tag / Nickname** (`No Nick` if unset) |
| ⚡ **Quick Replies Manager** | Tap `Quick` → **`➕ Add / Manage Quick Replies...`** to add, delete, or reset phrases in one place |
| 🐉 **Quick Icons & ⭐ Favourites** | Clean icon popup organized into **Favourites**, **Emblems**, **Others**, and **All** (`Slot #1` sets your toolbar button icon) |
| 🔇 **Per-Player Mute + Restore** | Silence noisy players cleanly — **unmuting restores** the session chats you missed while muted |
| 🛠️ **Commands & Reason Tags** | Default `/kick`, `/ban`, and `/mute` commands with duration + clickable reason tags, or build custom commands using `{cid}`, `{acc}`, `{name}`, `{nick}`, `{aid}`, `{me}`, `{dur}` |
| 👋 **Auto Greet & 📋 Player Lists** | Greet V2/AID friends on join or reply to greetings; manage **Online**, **Muted**, **Nicknames**, **Auto Greet**, and **Complaints** via the `👥` border button |
| ⭐ **Saved Servers & 🕒 History** | One-tap `★` Saved Servers button beside `Sorry!`, formatted **Complaint** builder with Account ID detection, and docked `🕒` **Server Visit History** tracking visited servers & stay duration |
| 📜 **Session Chat Logs** | Automatically logs dated chat sessions with built-in **View**, **Rename**, and **Delete** controls |
| 🔔 **Manual Update Notifications** | Checks GitHub on boot without touching your files — notifies you with **Update**, **GitHub**, and **✕**, installing **only** when you click Update |
| 🛡️ **Crash Recovery** | Creates a `.bak` backup before every update and recovers automatically on load errors |

> 🧑‍💻 **Created by** `@chrosticey`

---

## 📦 Installation

Pick whichever method suits you best:

### Method 1 — In-Game Console One-Liner ⚡ *(Easiest)*

> Works on **all platforms** — no file manager required.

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
| 🪟 **Windows** | `%APPDATA%\BombSquad\mods\` |
| 🐧 **Linux** | `~/.bombsquad/mods/` |
| 🔎 **Any** | **Settings → Advanced → Show Mods Folder** |

1. Download [`alpha_party_window.py`](../../releases/latest)
2. Drop it into your mods folder and restart BombSquad ✅

---

## 📖 How to Use

| 🎯 Goal | 🖱️ Steps |
|---------|----------|
| **Switch Clay / Glass UI** | Menu (`⚙`) → **Switch to Glass / Clay UI** |
| **Reply / Copy / Translate a message** | Tap any chat row, use `▲` / `▼` on the left dock, or `🌐` / `Copy` / `Reply` on the right dock |
| **Saved Servers & Visit History** | Tap **`★`** beside `Sorry!` for Saved Servers, or **`🕒`** at the top-right chat corner for Visit History |
| **Mention or Cycle player names** | Tap any player pill → **Mention**, or tap **`🔄`** beside the pills to cycle Profile / V2 Tag / Nickname |
| **Customize Colors & Live Preview** | Menu (`⚙`) → **Colors & Chat Style** → pick Window, Roster Name & Nickname colors with live preview |
| **Customize V2 Tag Stickers** | Menu (`⚙`) → **Colors & Chat Style** → **`🏷️ Tag Stickers`** → pick animated style & **Sync All / Wave** |
| **Add or edit Quick Replies** | Tap **`Quick`** → **`➕ Add / Manage Quick Replies...`** → type & click **Add** |
| **Customize your Icon button** | Tap the Icon button beside `Quick` → enable **Pin Fav: ON** → set **Slot #1** |
| **Set Translation languages** | Menu (`⚙`) → **Translate Settings** → **From** *(left)* / **Into** *(right)* |
| **Run or build commands** | Tap a player pill → **Custom Cmd** *(or `👥` on right border)*, or Menu (`⚙`) → **Custom Command Maker** |
| **Mute / Unmute someone** | Tap a player pill → **Mute Chat**, or **`👥`** on right border *(unmuting brings back missed chats)* |
| **Use dot commands in chat** | Send `.ip`, `.ping`, `.info`, or `.save` in the input box |
| **Full in-game guide** | Menu (`⚙`) → **Help & Feature Guide** |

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
├── alpha_party_window.py   # Main Clay & Cyber-Glass party window plugin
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
