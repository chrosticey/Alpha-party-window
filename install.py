#!/usr/bin/env python3
"""
Alpha Party Window - Installer
Installs or updates alpha_party_window.py into your BombSquad user mods directory.
Version: 1.45
Repo: https://github.com/chrosticey/Alpha-party-window
"""

import ast
import os
import sys
import ssl
import platform
import urllib.error
import urllib.parse
import urllib.request

VERSION = "1.45"
REPO_RELEASES_URL = "https://github.com/chrosticey/Alpha-party-window/releases"
RAW_URL = f"https://raw.githubusercontent.com/chrosticey/Alpha-party-window/v{VERSION}/alpha_party_window.py"
APPROVED_PREFIXES = (
    ("raw.githubusercontent.com", "/chrosticey/Alpha-party-window/"),
    ("github.com", "/chrosticey/Alpha-party-window/"),
)
FILE_NAME = "alpha_party_window.py"


def _is_approved_url(url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(str(url or "").strip())
        if parsed.scheme != "https":
            return False
        host = (parsed.hostname or "").lower()
        path = parsed.path or ""
        return any(host == h and path.startswith(p) for h, p in APPROVED_PREFIXES)
    except Exception:
        return False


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


def install_plugin(url: str = RAW_URL, target_dir: str = "", ssl_context=None) -> str:
    if not _is_approved_url(url):
        raise ValueError(f"Unapproved download URL: {url}")

    dest_dir = target_dir or get_mods_dir()
    os.makedirs(dest_dir, exist_ok=True)
    target_path = os.path.join(dest_dir, FILE_NAME)
    tmp_path = target_path + ".tmp"

    ctx = ssl_context or ssl.create_default_context()
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED

    req = urllib.request.Request(
        url,
        headers={"User-Agent": f"Mozilla/5.0 (AlphaPartyWindowInstaller/{VERSION})"},
    )
    with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
        final_url = resp.geturl() or url
        if not _is_approved_url(final_url):
            raise ValueError(f"Blocked redirect to unapproved origin: {final_url}")
        content = resp.read()

    if len(content) < 1000:
        raise RuntimeError("Downloaded file is too small or incomplete.")

    ast.parse(content.decode("utf-8"))

    try:
        with open(tmp_path, "wb") as f:
            f.write(content)
            f.flush()
            try:
                os.fsync(f.fileno())
            except Exception:
                pass
        os.replace(tmp_path, target_path)
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
    return target_path


def main() -> None:
    print("=" * 60)
    print(f"  Alpha Party Window v{VERSION} Installer")
    print("=" * 60)

    target_dir = get_mods_dir()
    print(f"[*] Target Directory: {target_dir}")
    print(f"[*] Downloading from: {RAW_URL}")

    try:
        target_path = install_plugin(RAW_URL, target_dir=target_dir)

        print("\n" + "=" * 60)
        print("  Installed! Please restart.")
        print(f"  Saved to: {target_path}")
        print(f"  Restart BombSquad to use Alpha Party Window v{VERSION}.")
        print("=" * 60)
        try:
            import babase
            babase.screenmessage("Installed! Please restart BombSquad.", color=(0.2, 1.0, 0.4))
        except Exception:
            pass
    except Exception as e:
        print("\n" + "=" * 60)
        print(f"  Installation failed: {e}")
        err_reason = getattr(e, "reason", e)
        if isinstance(err_reason, ssl.SSLError) or isinstance(e, ssl.SSLError) or "CERTIFICATE_VERIFY_FAILED" in str(e):
            print("  HTTPS certificate verification failed. Existing files were not changed.")
            print("  Fix: ensure your device clock and CA certificates are up to date, or")
            print(f"  download alpha_party_window.py in your browser from: {REPO_RELEASES_URL}")
        else:
            print(f"  Please download manually from: {REPO_RELEASES_URL}")
        print(f"  Place alpha_party_window.py inside: {target_dir}")
        print("=" * 60)
        if "__main__" == __name__ and "babase" not in sys.modules:
            sys.exit(1)


if __name__ == "__main__":
    main()
