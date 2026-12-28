# Changelog — Alpha Party Window

All notable updates and fixes for **Alpha Party Window** by `@chrosticey`.

---

## v1.46
### Fixed
- **Android Backup Permission Error**: Switched `.bak` backup and restore from `shutil.copy2()` to `shutil.copyfile()` so Android scoped/FUSE storage does not fail with `[Errno 1] Operation not permitted` during metadata copying (`utime`/`chmod`), while keeping exact byte-size backup verification.
- **Profile Name Icons Restored**: Stopped stripping BombSquad private-use icon characters (`\ue000`-`\uf8ff`) in `_apw_cache_roster_profiles()` and `_resolve_player_names()` (including the `spec_string` `sn` fallback). `_apw_clean_name()` is now used only for case-insensitive comparisons and cache keys.
- **Full Profile Name Priority**: Restored `p.get("name_full") or p.get("name")` priority across `_apw_cache_roster_profiles()`, `_refresh_header_players()`, and `_resolve_player_names()` so profile icons appear consistently in the Mention picker, inserted chat mentions, and header player pills (including between rounds).

---

## v1.45
### Security & Updater Hardening
- **Verified HTTPS Everywhere**: Removed the process-wide `ssl._create_default_https_context = ssl._create_unverified_context` override from `alpha_party_window.py`, removed the unverified SSL retry fallback from `install.py`, and updated `README.md` to use verified release-tag URLs without disabling TLS verification. All HTTPS requests (update metadata checks, plugin downloads, Google Translate, and transliteration) now explicitly enforce `ssl.create_default_context()` with hostname checking (`CERT_REQUIRED`).
- **Approved Origin Guard**: Restricted updater and installer downloads (including HTTP redirects) strictly to approved `https://raw.githubusercontent.com/chrosticey/Alpha-party-window/...` and `https://github.com/chrosticey/Alpha-party-window/...` URLs.
- **Confirmation Before Crash Repair**: Updated `_self_repair()` so that if startup fails without a usable `.bak` backup, the player is shown a confirmation prompt (**Download Repair** / **Cancel**) before downloading anything from GitHub.
- **Mandatory Backup & Atomic File Swap**: Updated `_apw_download_update()` and `install.py` to require a verified `.bak` backup before modifying an existing plugin, stage new validated downloads to a temporary `.tmp` file on the same filesystem, flush/fsync, and atomically swap via `os.replace()`.
- **API Compatibility Check**: Enforced `min_api` verification in `_apw_check_and_update()`, `_apw_install_update_async()`, and `_open_updates_window()` so incompatible future updates cannot overwrite a working installation.
- **Certificate Error Recovery**: Added clear guidance in `install.py` and `README.md` for devices encountering SSL certificate errors without bypassing TLS checks.

### Added & Improved
- **Scroll Lock & Compact Adaptive Jump Button**:
  - Prevents new incoming messages from dragging you back to the bottom while reading chat history (also guarded startup scroll timers via `_maybe_scroll_to_bottom_init()`).
  - Added a compact centered circular down button with a pixel-aligned thin chevron arrow (`+45° / -45°` mitered vertex) that smoothly animates in when scrolled up and fades out cleanly at the bottom.
  - Dynamically adapts the button fill color to `PartyWindow_Main_Color` / active theme, switching arrow ink automatically to dark charcoal on white or pale light themes using perceptual sRGB luminance.
  - Includes a `10:30` unread counter dot (`1`–`9`, `9+`), `1:30` highlight color dot, and a `2.8s` highlight jump banner for unread highlights.
- **3-Way Mention & V2 Emblem Fixes**: Restored the V2 badge on account tags and added persistent roster profile caching so Profile Name, V2 Tag, and Nickname options remain accurate even between rounds.
- **Changelog Wrapping & Timer Cleanup**: Added multi-line `textwrap.wrap` formatting in `_open_updates_window()` to prevent squished lines or right-edge clipping, and cleared `_nb_anim_timer` and `_tag_anim_timer` inside `close()`.

---

## v1.43
### Added
- **Clean 7-Item Settings Menu & Combined Hubs**:
  - Kept quick-use toggles at the top level of Settings (`Switch Clay/Glass UI`, `Mute/Unmute Chat`, `Screen Msgs: ON/OFF`, `Updates`).
  - **Customization & Style Hub**: Unified dashboard with Window Size (`Small`, `Medium`, `Large`), Chat Line Gap (`Normal`, `Compact`), Mention Name in Reply (`ON/OFF`), plus Back-navigable links to **Colors & Chat**, **Tag Stickers**, and **Highlights & Glow**.
  - **Tools & Automation Hub**: Quick `Auto Greet` and `Chat Logger` toggles plus a 2x2 grid for **Translate Settings**, **Chat Logs**, **Auto Greet Setup**, and **Custom Commands**.
  - **Help & Credits Hub**: Combined tabbed window for the scrollable **Feature Guide** and **Credits & Version** view.
- **Keyword-Only Chat Highlights & Letter Glow**:
  - Watches custom keywords and your own V2 / profile / nickname letters (without requiring `@` and without triggering on your own `sender:` prefix).
  - Neon glyph bloom contoured strictly around matched word letters (no background strip), with Live Preview, toggles, `Low / Med / High` intensity, 6 swatch colors, Quick Suggestions, custom watch-word input, and cooldown-protected alert chime.
- **Saved Servers Live Player Count, Ping & Pinning**:
  - Live public `cur/max` player counts, UDP `0x0b/0x0c` latency ping, and automatic `Closed` status detection across Clay & Glass UI.
  - Added Pin-to-Top sorting, **Edit Server**, and **Refresh Ping**.
- **Left Dock Rejoin & Enlarged Nav Controls**: Added a Rejoin button to the left border dock and enlarged the up/down chat navigation buttons.

### Fixed & Improved
- Fixed active color swatch bleed and **Add Watch Word** spacing inside **Chat Highlights & Glow**.
- Fixed **Player Tag Stickers & Preview** bottom button overlap by separating `Anim: Sync All / Wave` onto its own row above Back and Done, and removed the duplicate **Tag Stickers** button from **Colors & Chat**.
- Fixed chat synchronization (`_sync_missing_chats`) so incoming messages appear reliably without missing lines.
- Fixed textbox label overlaps across sub-windows and removed extra on-screen spam notices.
- Fixed Dev Console one-liner `install.py` path handling on Android & desktop builds to use `_babase.env()["python_directory_user"]`.
- Replaced deprecated `textwidget` `on_return_press_call` with `on_submit_call` across Clay & Glass chat inputs.

---

## v1.4 *(Internal Updater Tag: v1.40)*
- **Unified Single-Tab Chat UI**: Switched Classic Clay and Modern Glass modes to a clean Chat-only layout with top-bar Saved Servers and external border action docks.
- **Animated Moody V2 Tag Stickers**: Added dark animated pill styles (`Obsidian Mist`, `Crimson Velvet`, `Midnight Cobalt`, `Amethyst Dusk`, `Abyssal Slate`, `Smoked Rose`, `Ash Ember`, `Eclipse Drift`, plus `Plain`) with `Sync All` and `Wave` options (`Wave` default) and a live 3-pill preview.
- **Sculpted Clay Nav Dock & Spacing**: Added matching clay backing behind left chat nav buttons in Clay UI and vertical gaps between player pills.
- **Live Color Preview**: Added live previews for Window, Roster Player Name, and Nickname colors.
- **Server Visit History**: Added session tracking and a Server Visit History viewer showing servers, timestamps, and durations.
- **Moderation & Default Commands**: Preloaded `/kick {cid} {reason}`, `/ban {cid} {dur} {reason}`, and `/mute {cid} {dur} {reason}` with duration input and clickable reason tags.
- **Player Pills, Mention & Menu Cleanup**: Clean scrollable 4-button player-action menu without emojis, clean Mention & Reply formatting without `@` or quotes, and `No Nick` display when unset.

---

## v1.32
- **3-Way Mention Selector**: Mention players by Profile Name, Account Tag (`V2`), or Custom Nickname.
- **3-Way Header Name Cycle**: Header refresh button cycles Profile Names, Account Names, and Nicknames.
- **Zero-Bury Chat Bottom Anchor**: Relocated animation strip and added bottom spacer anchor so newest chat lines remain visible on window open.
- **Mobile Input Polish**: Stretched bottom input bar and enlarged `Send` button.

---

## v1.3
- **External Right Action Dock**: Moved up/down navigation, Translate, Copy, and Reply onto an external side dock to reduce accidental taps near Send on mobile.
- **Bigger Bottom Input Dock & Clean Kick Vote**: Enlarged input dock and added single-option Kick Vote popup.
- **Pure Static Mode & Header Alignment**: Hid animation strip borders cleanly when Off.

---

## v1.2-alpha
- **Glassmorphic UI Overhaul**: Introduced Cyber-Glass UI, outline sync toggle, custom RGB/Hex Color Picker, and chat strip animations.
- **Quick Replies Manager & Synced Icons**: Added Add / Manage Quick Replies and Favourite Slot #1 toolbar sync.
- **Translation, Commands & Player Tools**: Added Universal & Romanized Translation, 4-word Reply, Copy, Chat Logs, Custom `{var}` Commands, Auto Greet, Mute/Unmute history restore, Complaints, and DocUI Player Info.
- **Manual GitHub Updater & Guide**: Added update banner, Updates window, Help & Feature Guide, and dot shortcuts (`.ip`, `.ping`, `.info`, `.save`).
