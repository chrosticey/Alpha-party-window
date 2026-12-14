# 📋 Changelog — Alpha Party Window

All notable updates and fixes for **Alpha Party Window** by `@chrosticey`.

---

## v1.43
### ✨ Added
- **Clean 7-Item Settings Menu & Combined Hubs**:
  - Kept quick-use toggles at the top level of `⚙` (`Switch Clay/Glass UI`, `Mute/Unmute Chat`, `Screen Msgs: ON/OFF`, `Updates`).
  - **🎛️ Customization & Style Hub**: Unified dashboard with Window Size (`Small`, `Medium`, `Large`), Chat Line Gap (`Normal`, `Compact`), Mention Name in Reply (`ON/OFF`), plus navigation (with `← Back` buttons) to **Colors & Chat**, **Tag Stickers**, and **Highlights & Glow**.
  - **🛠️ Tools & Automation Hub**: Quick `Auto Greet` and `Chat Logger` toggles plus a 2×2 grid (with `← Back` buttons) for **Translate Settings**, **Chat Logs**, **Auto Greet Setup**, and **Custom Commands**.
  - **ℹ️ Help & Credits Hub**: Combined tabbed window for the scrollable **Feature Guide** and **Credits & Version** view.
- **Keyword-Only Chat Highlights & Letter Glow**:
  - Watches custom keywords and your own V2 / profile / nickname letters (without needing `@` and without triggering on your own `sender:` prefix).
  - Pure neon glyph bloom glow contoured strictly around **only the matched word's letters** (no background highlight strip).
  - Customization screen across both **Clay** and **Glass** UI with a Live Preview box, `Highlight` / `Own Name` / `Alert Sound` toggles, `Low / Med / High` glow intensity, 6 swatch colors with crisp `✓` indicator, Quick Suggestion pills, custom watch-word input, and cooldown-protected alert chime.
- **Saved Servers Live Player Count, Ping & Pinning**:
  - Live public directory **`cur/max` player counts** (e.g. `● 5/10 • 68ms`), UDP `0x0b/0x0c` latency ping, and automatic **`● Closed`** offline status detection across both **Clay** and **Glass** UI.
  - **`📌` Pin-to-Top** button keeping pinned servers sorted at the top with a subtle gold highlight, **`Edit`** button to modify saved servers while preserving pin state, and **`🔄 Refresh Ping`** button.
- **Left Dock Rejoin & Enlarged Nav Controls**:
  - Added a **`↺ Rejoin`** button to the left border dock for quick server reconnection, and enlarged the `▲` / `▼` chat navigation buttons.

### 🔧 Fixed & Improved
- Fixed active color swatch bleed (`✓` indicator + spaced swatches) and **Add Watch Word** spacing inside **Chat Highlights & Glow**.
- Fixed **Player Tag Stickers & Preview** bottom button overlap by separating `Anim: Sync All / Wave` cleanly onto its own row above `← Back` and `Done`, and removed the duplicate `Tag Stickers` button from **Colors & Chat**.
- Fixed chat synchronization (`_sync_missing_chats`) so incoming messages appear reliably without missing lines.
- Fixed textbox label overlaps across sub-windows and removed extra on-screen notices during name refreshes and reply quotes.
- Fixed Dev Console one-liner `install.py` path handling on Android & desktop builds to use `_babase.env()["python_directory_user"]` cleanly without `/data/.bombsquad` permission errors.
- Replaced deprecated `textwidget` `on_return_press_call` with `on_submit_call` across Clay & Glass chat inputs to remove console warnings.

---

## v1.4 *(Internal Updater Tag: v1.40)*
- **Unified Single-Tab Chat UI**: Switched both Classic Clay and Modern Glass modes to a clean Chat-only layout with a toggle in Settings, top-bar Saved Servers (`★`), and external border action docks (`🕒`, `👥`, `🌐`, `Copy`, `Reply`).
- **Animated Moody V2 Tag Stickers**: Added dark, non-bright animated pill styles (`Obsidian Mist`, `Crimson Velvet`, `Midnight Cobalt`, `Amethyst Dusk`, `Abyssal Slate`, `Smoked Rose`, `Ash Ember`, `Eclipse Drift`, plus `Plain`) with clean translucent rounded interiors and outer glow halos.
- **Tag Stickers Sync All & Wave Flow**: Added `Sync All` and `Wave` animation options inside the **Tag Stickers** preview window (`Wave` default), alongside a 3-pill live preview.
- **Sculpted Clay Nav Dock & Spacing**: Added a matching clay chunk behind the left `▲` / `▼` chat navigation buttons in Clay UI, and added a 5px vertical gap between stacked player pills.
- **Live Color Preview**: Added a live preview card in **Colors & Theme** and **Custom Color Picker** for Window, Roster Player Name, and Nickname colors.
- **Server Visit History**: Added automatic session logging and a docked `🕒` Server Visit History window showing servers visited, timestamps, and duration stayed.
- **Moderation & Default Commands**: Preloaded `/kick {cid} {reason}`, `/ban {cid} {dur} {reason}`, and `/mute {cid} {dur} {reason}` with duration input and clickable reason tags (`Abuse`, `Rejoin`, `Betraying`, `Parental Abuse`, `Spamming`, `Cheating`).
- **Player Pills, Mention & Menu Cleanup**:
  - Ordered player-tag menu cleanly: `Vote to Kick`, `Mention`, `Kick (cid)`, `Custom Cmd`, `Mute Chat`, `Auto Greet`, `Complaint`, `Player Info` (scrollable 4-button list, no emojis).
  - Removed `@` and type prefixes (`Profile Name`, `V2 Tag`, `Nickname`) from Mention picker and inserted text; clean Reply formatting without `@` or quotes.
  - Nickname refresh mode now displays `No Nick` when no custom nickname is saved.
  - Streamlined Settings menu and removed unused `Sync Outlines` from Clay UI.
  - Fixed bottom chat spacing so new messages remain visible on window open without scrolling.

---

## v1.32
- **3-Way Mention Selector**: Added choice to mention players by Profile Name, Account Tag (`V2`), or Custom Nickname with auto-switch to Chat input.
- **3-Way Header Name Cycle**: Upgraded the header `🔄` refresh button to cycle between Profile Names, Account Names, and Nicknames.
- **Zero-Bury Chat Bottom Anchor**: Relocated the visualizer strip to the top header and added a bottom spacer anchor with multi-frame scroll timers so the newest chat lines are never buried behind bottom controls.
- **Mobile Input Polish**: Stretched the bottom input bar and enlarged the `Send` button with zero left-margin text alignment.

---

## v1.3
- **External Right Action Dock**: Moved `▲`, `▼`, `🌐`, `Copy`, and `Reply` onto an external floating side dock to prevent accidental taps near the `Send` button on mobile.
- **Bigger Bottom Input Dock**: Stretched the bottom dock (46px height) with a larger `Send` button.
- **Clean Kick Vote Popup**: Clicking a player name under the header opened a clean single-option Kick Vote popup without emojis or scrollbars.
- **Pure Static Mode & Header Alignment**: Removed flush gaps between header players and main tabs, and cleanly hid animation strip borders when set to Off.

---

## v1.2-alpha
- **Glassmorphic UI Overhaul**: Replaced stock BombSquad clay UI with Cyber-Glass panels, outline sync toggle (`Sync Outlines`), and custom RGB/Hex Color Picker.
- **Selectable Chat Strip Animations**: Added Neon Scanner, Synth Equalizer, Pulse Wave, Prism, and Off presets.
- **Quick Replies Manager & Synced Icons**: Added `Add / Manage Quick Replies` inside the `Quick` popup and synced **Slot #1** Favourite icon onto the Quick Icons button.
- **Translation, Commands & Player Tools**: Added Universal & Romanized Chat Translation, 4-word Reply, Copy, dated Chat Logs, Custom `{var}` Command Maker, Auto Greet, Mute/Unmute with history restore, File a Complaint, and DocUI Player Info.
- **Manual GitHub Updater & Guide**: Added in-window update notification banner (`Update` / `GitHub` / `✕`), Updates details menu, Help & Feature Guide, and dot shortcuts (`.ip`, `.ping`, `.info`, `.save`).
