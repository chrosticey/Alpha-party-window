#!/usr/bin/env python3
"""
Alpha Party Window - One-Click Installer
Installs or updates alpha_party_window.py into your BombSquad user mods directory.
Version: 1.43
Repo: https://github.com/chrosticey/Alpha-party-window
"""

import ast
import os
import sys
import ssl
import platform
import urllib.request

RAW_URL = "https://raw.githubusercontent.com/chrosticey/Alpha-party-window/main/alpha_party_window.py"
FILE_NAME = "alpha_party_window.py"


def get_mods_dir() -> str:
    # 0. Inside BombSquad Dev Console: use the exact active user mods folder
    try:
        import _babase
        env = _babase.env()
        if isinstance(env, dict) and env.get("python_directory_user"):
            return str(env["python_directory_user"])
    except Exception:
        pass
    try:
        import babase
        py_user = getattr(getattr(babase.app, "env", None), "python_directory_user", None)
        if py_user:
            return str(py_user)
    except Exception:
        pass

    system = platform.system()
    home = os.path.expanduser("~")

    # 1. Windows
    if system == "Windows":
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            return os.path.join(local_app_data, "BombSquad", "mods")
        return os.path.join(home, "AppData", "Local", "BombSquad", "mods")

    # 2. macOS
    if system == "Darwin":
        return os.path.join(home, "Library", "Application Support", "BombSquad", "mods")

    # 3. Android (Termux / Pydroid / mobile shell)
    android_candidates = [
        "/storage/emulated/0/Android/data/net.froemling.bombsquad/files/mods",
        "/sdcard/Android/data/net.froemling.bombsquad/files/mods",
        "/storage/emulated/0/BombSquad/mods",
        "/sdcard/BombSquad/mods",
        os.path.join(home, "storage", "shared", "BombSquad", "mods"),
    ]
    for p in android_candidates:
        if os.path.isdir(os.path.dirname(p)):
            return p

    # 4. Linux fallback
    return os.path.join(home, ".bombsquad", "mods")


def main() -> None:
    print("=" * 60)
    print("  Alpha Party Window v1.43 Installer")
    print("=" * 60)

    target_dir = get_mods_dir()
    os.makedirs(target_dir, exist_ok=True)
    target_path = os.path.join(target_dir, FILE_NAME)

    print(f"[*] Target Directory: {target_dir}")
    print(f"[*] Downloading from: {RAW_URL}")

    try:
        req = urllib.request.Request(
            RAW_URL,
            headers={"User-Agent": "Mozilla/5.0 (AlphaPartyWindowInstaller/1.43)"}
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                content = resp.read()
        except Exception:
            ctx = ssl._create_unverified_context()
            with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
                content = resp.read()

        if len(content) < 1000:
            raise RuntimeError("Downloaded file is too small or incomplete.")

        ast.parse(content.decode("utf-8"))

        with open(target_path, "wb") as f:
            f.write(content)

        print("\n" + "=" * 60)
        print("  Installed! Please restart.")
        print(f"  Saved to: {target_path}")
        print("  Restart BombSquad to enjoy Alpha Party Window v1.43!")
        print("=" * 60)
        try:
            import babase
            babase.screenmessage("Installed! Please restart BombSquad.", color=(0.2, 1.0, 0.4))
        except Exception:
            pass
    except Exception as e:
        print("\n" + "=" * 60)
        print(f"  Installation failed: {e}")
        print(f"  Please download manually from: {RAW_URL}")
        print(f"  and place it inside: {target_dir}")
        print("=" * 60)
        if "__main__" == __name__ and "babase" not in sys.modules:
            sys.exit(1)


if __name__ == "__main__":
    main()
