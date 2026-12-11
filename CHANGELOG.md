# Changelog — Alpha Party Window

## v1.4 (Internal Updater Tag: v1.40)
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
  - Streamlined Settings menu (removed duplicate Tag Stickers and Player Lists items; placed `Colors & Chat Style` at 3rd position; removed `Sync Outlines` from Clay UI).
  - Fixed bottom chat spacing so new messages remain visible on window open without scrolling.

---

## v1.32
- **3-Way Mention Selector**: Added choice to mention players by Profile Name, Account Tag (`V2`), or Custom Nickname with auto-switch to Chat input.
- **3-Way Header Name Cycle**: Upgraded the header `🔄` refresh button to cycle between Profile Names, Account Names, and Nicknames.
- **Zero-Bury Chat Bottom Anchor**: Relocated the visualizer strip to the top header and added a 24px bottom spacer anchor with multi-frame scroll timers so the newest chat lines are never buried behind bottom controls.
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
