# -*- coding: utf-8 -*-
# ba_meta require api 9
'''
Alpha Party Window - Glassmorphic Edition
by @chrosticey

Upgraded with Clear Glass UI, Interactive Tabs,
Quick Icons Popup, Universal Translate, and v1.8+ Clean Moderation.

Version : 1.45
API     : 9
'''

import traceback
import ast
import codecs
import json
import random
import re
import zlib
import sys
import shutil
import copy
import urllib
import urllib.request
import urllib.parse
import os
import socket
import threading
import weakref
import base64
import datetime
import ssl
import math
import time
import textwrap
import colorsys
from typing import List, Sequence, Optional, Dict, Any, Union, Tuple, cast
from _thread import start_new_thread

import babase
import bauiv1 as bui
import bascenev1 as bs
import _babase
import bauiv1lib.party as bascenev1lib_party
from bauiv1lib.popup import PopupMenuWindow, PopupWindow
from babase._general import CallPartial, CallStrict

version_str = "1.45"

APW_REPO_URL     = "https://github.com/chrosticey/Alpha-party-window"
APW_GITHUB_RAW   = "https://raw.githubusercontent.com/chrosticey/Alpha-party-window/main"
APW_VERSION_URL  = APW_GITHUB_RAW + "/version.json"
APW_PLUGIN_URL   = APW_GITHUB_RAW + "/alpha_party_window.py"
APW_UPDATE_CHECK = True
_APW_APPROVED_PREFIXES = (
    ("raw.githubusercontent.com", "/chrosticey/Alpha-party-window/"),
    ("github.com", "/chrosticey/Alpha-party-window/"),
)

_apw_update_state: Dict[str, Any] = {
    "checking": False,
    "checked": False,
    "available": False,
    "api_compatible": True,
    "remote_version": "",
    "min_api": 9,
    "changelog": "",
    "added": [],
    "changed": [],
    "download_url": APW_PLUGIN_URL,
    "error": "",
    "dismissed_this_boot": False,
    "installing": False,
    "installed_pending_restart": False,
}


def _apw_ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    return ctx


def _apw_is_approved_download_url(url: str) -> bool:
    try:
        parsed = urllib.parse.urlparse(str(url or "").strip())
        if parsed.scheme != "https":
            return False
        host = (parsed.hostname or "").lower()
        path = parsed.path or ""
        return any(host == h and path.startswith(p) for h, p in _APW_APPROVED_PREFIXES)
    except Exception:
        return False


def _apw_current_api_version() -> int:
    try:
        api_v = getattr(getattr(babase, "app", None), "env", None)
        if api_v is not None and hasattr(api_v, "api_version"):
            return int(api_v.api_version)
    except Exception:
        pass
    try:
        env = _babase.env()
        if isinstance(env, dict) and env.get("api_version") is not None:
            return int(env["api_version"])
    except Exception:
        pass
    return 9


def _apw_get_plugin_path() -> str:
    return os.path.join(_babase.env()["python_directory_user"], "alpha_party_window.py")


def _apw_version_tuple(v: str):
    nums = re.findall(r'\d+', v)
    return tuple(int(x) for x in nums)


def _apw_download_update(reason: str = "update", url_override: Optional[str] = None) -> bool:
    tmp_path = None
    try:
        src_url = (url_override or _apw_update_state.get("download_url") or APW_PLUGIN_URL).strip()
        if not _apw_is_approved_download_url(src_url):
            raise ValueError(f"Blocked unapproved update URL: {src_url}")
        req = urllib.request.Request(
            src_url,
            headers={"User-Agent": "BombSquad-APW-Updater"})
        with urllib.request.urlopen(req, timeout=20, context=_apw_ssl_context()) as resp:
            final_url = resp.geturl() or src_url
            if not _apw_is_approved_download_url(final_url):
                raise ValueError(f"Blocked redirect to unapproved origin: {final_url}")
            data = resp.read()
        if len(data) < 1000:
            raise ValueError("Downloaded plugin file is incomplete or too small.")
        ast.parse(data.decode("utf-8"))
        dest = _apw_get_plugin_path()
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        backup = dest + ".bak"
        if os.path.exists(dest):
            shutil.copy2(dest, backup)
            if not os.path.exists(backup) or os.path.getsize(backup) <= 0:
                raise IOError("Backup verification failed; aborting overwrite.")
        tmp_path = dest + ".tmp"
        with open(tmp_path, "wb") as f:
            f.write(data)
            f.flush()
            try:
                os.fsync(f.fileno())
            except Exception:
                pass
        os.replace(tmp_path, dest)
        tmp_path = None
        print(f"[APW] {reason.capitalize()} successful. Restart BombSquad to apply.")
        return True
    except Exception as e:
        print(f"[APW] Download failed ({reason}):", e)
        return False
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass


def _apw_restore_backup():
    dest   = _apw_get_plugin_path()
    backup = dest + ".bak"
    if os.path.exists(backup):
        try:
            shutil.copy2(backup, dest)
            print("[APW] Restored backup file.")
            return True
        except Exception as e:
            print("[APW] Backup restore failed:", e)
    return False


def _apw_check_and_update(on_checked=None):
    if not APW_UPDATE_CHECK:
        return
    _apw_update_state["checking"] = True
    _apw_update_state["error"] = ""
    try:
        req = urllib.request.Request(
            APW_VERSION_URL,
            headers={"User-Agent": "BombSquad-APW-Updater"})
        with urllib.request.urlopen(req, timeout=10, context=_apw_ssl_context()) as resp:
            final_url = resp.geturl() or APW_VERSION_URL
            if not _apw_is_approved_download_url(final_url):
                raise ValueError(f"Blocked unapproved metadata origin: {final_url}")
            raw = resp.read()
        info = json.loads(raw.decode("utf-8"))
        remote_version = str(info.get("version", "0.0")).strip()
        try:
            min_api = int(info.get("min_api", 9) or 9)
        except Exception:
            min_api = 9
        cur_api = _apw_current_api_version()
        api_ok = (min_api <= cur_api)
        raw_dl_url = str(info.get("download_url") or APW_PLUGIN_URL).strip()
        safe_dl_url = raw_dl_url if _apw_is_approved_download_url(raw_dl_url) else APW_PLUGIN_URL
        if raw_dl_url != safe_dl_url:
            print(f"[APW] Ignored untrusted download_url in version metadata: {raw_dl_url}")
        cl_raw = info.get("changelog", "")
        if isinstance(cl_raw, list):
            cl_txt = "\n".join(f"• {x}" for x in cl_raw if str(x).strip())
        else:
            cl_txt = str(cl_raw or "").strip()
        added_raw = info.get("added", [])
        changed_raw = info.get("changed", [])
        is_newer = _apw_version_tuple(remote_version) > _apw_version_tuple(version_str)
        _apw_update_state.update({
            "checking": False,
            "checked": True,
            "available": is_newer and api_ok and not _apw_update_state.get("installed_pending_restart", False),
            "api_compatible": api_ok,
            "remote_version": remote_version,
            "min_api": min_api,
            "changelog": cl_txt,
            "added": list(added_raw) if isinstance(added_raw, list) else [],
            "changed": list(changed_raw) if isinstance(changed_raw, list) else [],
            "download_url": safe_dl_url,
            "error": "",
        })
        if is_newer and not api_ok:
            print(f"[APW] Update {remote_version} requires API {min_api} (current: {cur_api}); skipped.")
        elif is_newer:
            print(f"[APW] New version available: {remote_version} (current: {version_str})")
        else:
            print(f"[APW] Up to date ({version_str}).")
    except Exception as e:
        _apw_update_state["checking"] = False
        _apw_update_state["checked"] = True
        _apw_update_state["error"] = str(e)
        print("[APW] Update check failed:", e)

    def _ui_refresh():
        try:
            inst = _apw_active_window_ref() if _apw_active_window_ref is not None else None
            if inst is not None and hasattr(inst, '_refresh_header_players'):
                inst._refresh_header_players(force=True)
            if callable(on_checked):
                on_checked()
        except Exception:
            pass
    try:
        _babase.pushcall(_ui_refresh, from_other_thread=True)
    except Exception:
        pass


def _apw_install_update_async(on_done=None) -> None:
    if _apw_update_state.get("installing"):
        return
    try:
        req_api = int(_apw_update_state.get("min_api", 9) or 9)
    except Exception:
        req_api = 9
    cur_api = _apw_current_api_version()
    if req_api > cur_api or not _apw_update_state.get("api_compatible", True):
        babase.screenmessage(
            f"Update requires BombSquad API {req_api} (current API {cur_api}).",
            color=(1.0, 0.45, 0.35))
        if callable(on_done):
            on_done(False)
        return
    _apw_update_state["installing"] = True
    target_ver = _apw_update_state.get("remote_version") or "latest"

    def _worker():
        ok = _apw_download_update("manual-update")
        _apw_update_state["installing"] = False
        if ok:
            _apw_update_state["available"] = False
            _apw_update_state["installed_pending_restart"] = True

        def _finish():
            try:
                if ok:
                    babase.screenmessage(
                        f"Updated to {target_ver}! Restart BombSquad to apply.",
                        color=(0.25, 1.0, 0.45))
                else:
                    babase.screenmessage("Update download failed. Check console/GitHub.", color=(1.0, 0.35, 0.35))
                inst = _apw_active_window_ref() if _apw_active_window_ref is not None else None
                if inst is not None and hasattr(inst, '_refresh_header_players'):
                    inst._refresh_header_players(force=True)
                if callable(on_done):
                    on_done(ok)
            except Exception:
                pass
        try:
            _babase.pushcall(_finish, from_other_thread=True)
        except Exception:
            pass

    start_new_thread(_worker, ())


cache_chat = []
draft_chat_text = ''
connect = bs.connect_to_party
disconnect = bs.disconnect_from_host
unmuted_names = []
muted_chat_names = set()
chatlogger = False
screenmsg = True
ip_add = "127.0.0.1"
p_port = 43210
current_ping = 0.0


def newconnect_to_party(address, port=43210, print_progress=False):
    global ip_add, p_port
    try:
        dd = bs.get_connection_to_host_info_2()
        title = getattr(dd, 'name', '') if dd else ''
        if dd and title:
            bs.chatmessage("Left: " + str(title))
        ip_add = address
        p_port = port
        bs.chatmessage(f"Connecting to IP {address} PORT {port}")
        if bool(dd):
            bs.disconnect_from_host()
        connect(address, port, print_progress)
    except Exception as e:
        bui.screenmessage("Connection failed: " + str(e), color=(1, 0.3, 0.3))


class PingThread(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)

    def run(self) -> None:
        global current_ping
        while True:
            sock: Optional[socket.socket] = None
            try:
                from babase._net import get_ip_address_type
                socket_type = get_ip_address_type(ip_add)
                sock = socket.socket(socket_type, socket.SOCK_DGRAM)
                sock.settimeout(1.0)
                sock.connect((ip_add, p_port))
                starttime = time.time()
                for _ in range(2):
                    sock.send(b'\x0b')
                    try:
                        result = sock.recv(10)
                        if result == b'\x0c':
                            ping = (time.time() - starttime) * 1000.0
                            current_ping = round(ping, 2)
                            break
                    except Exception:
                        pass
                    time.sleep(0.5)
            except Exception:
                pass
            finally:
                if sock is not None:
                    try:
                        sock.close()
                    except Exception:
                        pass
            time.sleep(3.5)


def _apw_probe_server_ping(addr: str, port: int, timeout: float = 0.85) -> Optional[float]:
    """Probe a BombSquad server via UDP 0x0b/0x0c; returns latency in ms or None if closed/offline."""
    host = str(addr or '').strip()
    if not host or host == '?':
        return None
    try:
        port_i = int(port)
        if not (1 <= port_i <= 65535):
            return None
    except Exception:
        return None

    try:
        infos = socket.getaddrinfo(host, port_i, 0, socket.SOCK_DGRAM)
    except Exception:
        return None
    if not infos:
        return None

    af, socktype, proto, _, sockaddr = infos[0]
    sock: Optional[socket.socket] = None
    try:
        sock = socket.socket(af, socktype, proto)
        sock.settimeout(timeout)
        sock.connect(sockaddr)
        for _ in range(2):
            t0 = time.monotonic()
            try:
                sock.send(b'\x0b')
                data = sock.recv(64)
                if data and data[:1] == b'\x0c':
                    ms = max(0.1, (time.monotonic() - t0) * 1000.0)
                    return round(ms, 1)
            except (ConnectionResetError, ConnectionRefusedError):
                return None
            except socket.timeout:
                continue
            except OSError:
                return None
    except Exception:
        return None
    finally:
        if sock is not None:
            try:
                sock.close()
            except Exception:
                pass
    return None


def _apw_query_public_party_counts(callback) -> None:
    """Query BombSquad's public server directory for live player counts {(addr, port): (cur, max)}."""
    plus = getattr(babase.app, 'plus', None)
    if plus is None or not hasattr(plus, 'add_v1_account_transaction'):
        try:
            callback({})
        except Exception:
            pass
        return
    try:
        proto = (
            bs.protocol_version() if hasattr(bs, 'protocol_version')
            else getattr(getattr(babase.app, 'classic', None), 'protocol_version', 35)
        )
    except Exception:
        proto = 35
    try:
        lang = getattr(getattr(babase.app, 'lang', None), 'language', 'English') or 'English'
    except Exception:
        lang = 'English'

    def _on_res(result):
        counts_map: Dict[Tuple[str, int], Tuple[int, int]] = {}
        try:
            entries = result.get('l', []) if isinstance(result, dict) else []
            for p_info in entries:
                if not isinstance(p_info, dict):
                    continue
                addr_s = str(p_info.get('a', p_info.get('address', '')) or '').strip()
                port_v = p_info.get('p', p_info.get('port', 43210))
                cur_v = p_info.get('s', p_info.get('size', None))
                max_v = p_info.get('sm', p_info.get('size_max', None))
                if addr_s and cur_v is not None and max_v is not None:
                    try:
                        counts_map[(addr_s, int(port_v))] = (int(cur_v), int(max_v))
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            callback(counts_map)
        except Exception:
            pass

    try:
        plus.add_v1_account_transaction(
            {'type': 'PUBLIC_PARTY_QUERY', 'proto': proto, 'lang': lang},
            callback=_on_res)
        plus.run_v1_account_transactions()
    except Exception:
        try:
            callback({})
        except Exception:
            pass


RecordFilesDir = os.path.join(_babase.env()["python_directory_user"], "Configs" + os.sep)
if not os.path.exists(RecordFilesDir):
    try:
        os.makedirs(RecordFilesDir)
    except Exception:
        pass

Current_Lang = None
SystemEncode = sys.getfilesystemencoding()
if not isinstance(SystemEncode, str):
    SystemEncode = "utf-8"

PingThread().start()


_apw_chatlog_state: Dict[str, Any] = {
    "server_key": "",
    "file_path": "",
    "last_msg": None,
}


def _apw_get_chatlogs_dir() -> str:
    d = os.path.join(RecordFilesDir, "ChatLogs")
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


def _apw_is_chatlogger_enabled() -> bool:
    return bool(babase.app.config.get('APW_ChatLogger_Enabled', False))


def _apw_set_chatlogger_enabled(enabled: bool) -> None:
    global chatlogger
    chatlogger = bool(enabled)
    babase.app.config['APW_ChatLogger_Enabled'] = chatlogger
    babase.app.config.commit()


def _apw_sync_chatlogger_cfg() -> None:
    global chatlogger
    chatlogger = _apw_is_chatlogger_enabled()


def _apw_chatlog_tick() -> None:
    try:
        if not _apw_is_chatlogger_enabled():
            _apw_chatlog_state["server_key"] = ""
            _apw_chatlog_state["file_path"] = ""
            _apw_chatlog_state["last_msg"] = None
            return

        roster = bs.get_game_roster() or []
        msgs = bs.get_chat_messages() or []
        info = bs.get_connection_to_host_info_2()
        if isinstance(info, dict):
            sname = str(info.get('name', '') or '').strip()
            saddr = str(info.get('address', '') or '').strip()
        else:
            sname = str(getattr(info, 'name', '') or '').strip() if info else ''
            saddr = str(getattr(info, 'address', '') or '').strip() if info else ''

        if not roster and not sname:
            _apw_chatlog_state["server_key"] = ""
            _apw_chatlog_state["file_path"] = ""
            _apw_chatlog_state["last_msg"] = None
            return

        server_key = f"{sname}|{saddr}"
        now_dt = datetime.datetime.now()
        date_str = now_dt.strftime("%Y-%m-%d %H:%M")
        safe_srv = re.sub(r'[^A-Za-z0-9 _-]+', '', sname or 'Party').strip()[:32] or 'Party'

        if server_key != _apw_chatlog_state["server_key"] or not _apw_chatlog_state["file_path"]:
            fname = f"log_{now_dt.strftime('%Y%m%d_%H%M%S')}_{safe_srv.replace(' ', '_')}.json"
            fpath = os.path.join(_apw_get_chatlogs_dir(), fname)
            _apw_chatlog_state["server_key"] = server_key
            _apw_chatlog_state["file_path"] = fpath
            _apw_chatlog_state["last_msg"] = None
            seed_lines = [f"[{now_dt.strftime('%H:%M:%S')}] {m}" for m in msgs]
            if msgs:
                _apw_chatlog_state["last_msg"] = msgs[-1]
            payload = {
                "title": f"{date_str} - {sname or 'Party'}",
                "date": now_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "server": sname or "Party",
                "addr": f"{ip_add}:{p_port}",
                "messages": seed_lines,
            }
            if seed_lines:
                with open(fpath, "w", encoding="utf-8") as f:
                    json.dump(payload, f, ensure_ascii=False, indent=2)
            return

        if not msgs:
            return

        last_seen = _apw_chatlog_state["last_msg"]
        if last_seen is None:
            new_msgs = list(msgs)
        elif last_seen in msgs:
            idx = len(msgs) - 1 - msgs[::-1].index(last_seen)
            new_msgs = msgs[idx + 1:]
        else:
            new_msgs = msgs[-5:]

        if not new_msgs:
            return

        _apw_chatlog_state["last_msg"] = msgs[-1]
        fpath = _apw_chatlog_state["file_path"]
        data = {
            "title": f"{date_str} - {sname or 'Party'}",
            "date": now_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "server": sname or "Party",
            "addr": f"{ip_add}:{p_port}",
            "messages": [],
        }
        if os.path.isfile(fpath):
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    data.update(loaded)
            except Exception:
                pass
        stamp = now_dt.strftime("%H:%M:%S")
        for m in new_msgs:
            data.setdefault("messages", []).append(f"[{stamp}] {m}")
        with open(fpath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _apw_list_chatlogs() -> List[Dict[str, Any]]:
    logs_dir = _apw_get_chatlogs_dir()
    items = []
    try:
        for fn in sorted(os.listdir(logs_dir), reverse=True):
            if not fn.endswith(".json"):
                continue
            fpath = os.path.join(logs_dir, fn)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    data["_path"] = fpath
                    data.setdefault("title", fn[:-5])
                    data.setdefault("date", "")
                    data.setdefault("server", "Party")
                    data.setdefault("addr", "")
                    if not isinstance(data.get("messages"), list):
                        data["messages"] = []
                    items.append(data)
            except Exception:
                pass
    except Exception:
        pass
    return items


def _apw_rename_chatlog(fpath: str, new_title: str) -> bool:
    try:
        if not os.path.isfile(fpath):
            return False
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return False
        data["title"] = new_title.strip()[:60]
        with open(fpath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def _apw_delete_chatlog(fpath: str) -> bool:
    try:
        if os.path.isfile(fpath):
            os.remove(fpath)
            return True
    except Exception:
        pass
    return False


class chatloggThread:
    def run(self) -> None:
        _apw_set_chatlogger_enabled(True)


class mututalServerThread:
    def run(self):
        self.timer = babase.AppTimer(10, self.checkPlayers, repeat=True)

    def checkPlayers(self):
        if bool(bs.get_connection_to_host_info_2()):
            info = bs.get_connection_to_host_info_2()
            server_name = info.get("name", "Unnamed Server") if isinstance(info, dict) else getattr(info, "name", "Unnamed Server")
            players = [ros["display_string"] for ros in bs.get_game_roster()]
            start_new_thread(dump_mutual_servers, (players, server_name,))


def dump_mutual_servers(players, server_name):
    filePath = os.path.join(RecordFilesDir, "players.json")
    data = {}
    if os.path.isfile(filePath):
        try:
            with open(filePath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}
    for player in players:
        if player in data:
            if server_name not in data[player]:
                data[player].insert(0, server_name)
                data[player] = data[player][:3]
        else:
            data[player] = [server_name]
    try:
        with open(filePath, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass


mututalServerThread().run()


class customchatThread:
    def __init__(self):
        global cache_chat
        self.saved_msg = []
        try:
            for msg in bs.get_chat_messages():
                cache_chat.append(msg)
        except Exception:
            pass

    def run(self) -> None:
        self.timerr = babase.AppTimer(5.0, self.chatcheck, repeat=True)

    def chatcheck(self):
        global unmuted_names, cache_chat
        try:
            chats = bs.get_chat_messages()
        except Exception:
            chats = []
        try:
            temp_muted = babase.app.config.get('TempMuted', {})
            if isinstance(temp_muted, dict):
                now = time.time()
                expired = [k for k, v in temp_muted.items() if v <= now]
                if expired:
                    for k in expired:
                        del temp_muted[k]
                    babase.app.config['TempMuted'] = temp_muted
                    babase.app.config.commit()
        except Exception:
            temp_muted = {}
        for msg in chats:
            if msg not in cache_chat:
                sender = msg.split(":")[0]
                is_temp_muted = isinstance(temp_muted, dict) and sender in temp_muted
                is_chat_muted = sender in muted_chat_names
                if not is_temp_muted and not is_chat_muted:
                    if sender in unmuted_names:
                        bs.broadcastmessage(msg, color=(0.6, 0.9, 0.6))
                cache_chat.append(msg)
                if len(self.saved_msg) > 45:
                    cache_chat.pop(0)
            if not babase.app.config.resolve('Chat Muted'):
                self.timerr = None


def chatloggerstatus():
    return "Turn off Chat Logger" if chatlogger else "Turn on chat logger"


def _getTransText(text, isBaLstr=False, same_fb=False):
    global Current_Lang, Language_Texts
    if Current_Lang != 'English':
        Current_Lang = 'English'
        Language_Texts = {
            "Chinese": {},
            "English": {
                "Add_a_Quick_Reply": "Add a Quick Reply",
                "Admin_Command_Kick_Confirm": "Are you sure to use admin command to kick %s?",
                "Ban_For_%d_Seconds": "Ban for %d second(s).",
                "Ban_Time_Post": "Enter the time you want to ban(Seconds).",
                "Credits_for_This": "Credits & About",
                "Custom_Action": "Custom Action",
                "Debug_for_Host_Info": "Host Info Debug",
                "Kick_ID": "Kick ID:%d",
                "Mention_this_guy": "Mention this guy",
                "Modify_Main_Color": "Modify Main Color",
                "No_valid_player_found": "Can't find a valid player.",
                "No_valid_player_id_found": "Can't find a valid player ID.",
                "Normal_kick_confirm": "Are you sure to kick %s?",
                "Remove_a_Quick_Reply": "Remove a Quick Reply",
                "Send_%d_times": "Send for %d times",
                "Something_is_added": "'%s' is added.",
                "Something_is_removed": "'%s' is removed.",
                "Times": "Times",
                "Translator": "Translator",
                "chatloggeroff": "Turn off Chat Logger",
                "chatloggeron": "Turn on Chat Logger",
                "screenmsgoff": "Hide ScreenMessage",
                "screenmsgon": "Show ScreenMessage",
                "unmutethisguy": "unmute this guy",
                "mutethisguy": "mute this guy",
                "muteall": "Mute all",
                "unmuteall": "Unmute all",
                "copymsg": "Copy message",
                "reply": "Reply",
                "banthisguy": "Ban this guy",
                "mutethisguytemp": "Mute (temp)",
                "ban_duration_title": "Select Ban Duration",
                "mute_duration_title": "Select Mute Duration",
                "Ban_For_%d_Minutes": "Ban for %d minute(s).",
                "Mute_For_%d_Minutes": "Mute for %d minute(s).",
                "complaint": "Complaint",
                "complaint_window_title": "File a Complaint",
                "complaint_select_offender": "Select Offender",
                "complaint_description_hint": "Describe the offense...",
                "complaint_copy": "Copy Complaint",
                "complaint_copied": "Complaint copied!",
                "change_color": "Change Window Color",
                "mute_success": "Player muted for %d min(s).",
                "ban_success": "Player banned for %d min(s)."
            }
        }
        Language_Texts = Language_Texts.get(Current_Lang, {})
        try:
            from Language_Packs import ModifiedPartyWindow_LanguagePack as ext_lan_pack
            if isinstance(ext_lan_pack, dict) and isinstance(ext_lan_pack.get(Current_Lang), dict):
                for key, item in ext_lan_pack.get(Current_Lang).items():
                    Language_Texts[key] = item
        except Exception:
            pass

    res = Language_Texts.get(text, "#Unknown Text#" if not same_fb else text)
    return babase.Lstr(resource="??Unknown??", fallback_value=res) if isBaLstr else res


def _get_popup_window_scale() -> float:
    uiscale = bui.app.ui_v1.uiscale
    return (2.2 if uiscale is babase.UIScale.SMALL else 1.55 if uiscale is babase.UIScale.MEDIUM else 1.2)


def _creat_Lstr_list(string_list: list = []) -> list:
    return [babase.Lstr(resource="??Unknown??", fallback_value=item) for item in string_list]


customchatThread().run()


EMOJI_SCALES = {
    '\ue047': 1.08,
    '\ue046': 0.90,
    '\ue049': 0.62,
    '\ue02a': 0.72,
    '\ue048': 0.72,
    '\ue04f': 0.72,
    '\ue043': 0.76,
    '\ue027': 0.76,
    '\ue067': 0.76,
    '\ue01e': 0.80,
    '\ue01f': 0.80,
    '\ue028': 0.78,
    '\ue044': 0.78,
    '\ue045': 0.80,
    '\ue04a': 0.78,
    '\ue04d': 0.78,
    '\ue064': 0.80,
    '\ue065': 0.80,
}


def _sc_str(sc) -> str:
    """Resolve SpecialChar enum member to unicode character across API 9 & v1.8+."""
    try:
        if isinstance(sc.value, str):
            return sc.value
        return bui.charstr(sc)
    except Exception:
        return ''


def _get_categorized_special_chars() -> Dict[str, List[tuple]]:
    """Return all available BombSquad SpecialChars grouped into browsable categories."""
    all_items = []
    emblems = []
    flags = []
    gamepad = []

    flag_keywords = ('FLAG_',)
    gamepad_keywords = (
        'ARROW', 'BUTTON', 'DICE', 'DPAD', 'PLAY_', 'PAUSE', 'REWIND',
        'FAST_FORWARD', 'OUYA', 'PLAY_STATION', 'STEAM', 'DISCORD',
        'OCULUS', 'NVIDIA', 'GOOGLE_PLAY', 'GAME_CENTER', 'GAME_CIRCLE',
        'DELETE', 'SHIFT', 'BACK', 'POPUP_ICON',
    )
    skip_names = {'CLOSE'}

    seen_chars = set()
    try:
        members = list(bui.SpecialChar)
    except Exception:
        members = []

    for sc in members:
        name = getattr(sc, 'name', '')
        if name in skip_names:
            continue
        ch = _sc_str(sc)
        if not ch or ch in seen_chars:
            continue
        seen_chars.add(ch)
        label = name.replace('FLAG_', '').replace('_FULL', ' ★').replace('_', ' ').title()
        item = (ch, label, name)
        all_items.append(item)

        if any(k in name for k in flag_keywords):
            flags.append(item)
        elif any(k in name for k in gamepad_keywords):
            gamepad.append(item)
        else:
            emblems.append(item)

    return {
        'All': all_items,
        'Emblems': emblems,
        'Flags': flags,
        'Gamepad': gamepad,
    }


def get_emoji_scale(char: str) -> float:
    if char in EMOJI_SCALES:
        return EMOJI_SCALES[char]
    try:
        code = ord(char[0])
        if 0xE06B <= code <= 0xE0AA:
            return 0.72
        if 0xE02A <= code <= 0xE02F:
            return 0.70
        if (0xE032 <= code <= 0xE040) or (0xE050 <= code <= 0xE061):
            return 0.84
        if 0xE001 <= code <= 0xE01C:
            return 0.76
    except Exception:
        pass
    return 0.80


def _apw_compute_outline_color(color) -> tuple:
    """Compute cyber-glass neon outline color, optionally harmonized with party window color."""
    if not bool(babase.app.config.get('APW_Sync_Outline', True)):
        return (0.40, 1.00, 0.55)
    try:
        r, g, b = [max(0.0, min(1.0, float(v))) for v in color[:3]]
    except Exception:
        return (0.40, 1.00, 0.55)
    mx = max(r, g, b, 0.01)
    nr, ng, nb = r / mx, g / mx, b / mx
    return (
        min(1.0, nr * 0.62 + 0.34),
        min(1.0, ng * 0.62 + 0.34),
        min(1.0, nb * 0.62 + 0.34),
    )


def _apw_get_theme_colors():
    """Return (bg_color, dark_frame_color, neon_outline_color) from current theme config."""
    base = babase.app.config.get("PartyWindow_Main_Color", (0.25, 0.45, 0.35))
    if not isinstance(base, (list, tuple)) or len(base) != 3:
        base = (0.25, 0.45, 0.35)
    r, g, b = float(base[0]), float(base[1]), float(base[2])
    dark = (r * 0.14 + 0.03, g * 0.14 + 0.04, b * 0.14 + 0.06)
    ol = _apw_compute_outline_color(base)
    return base, dark, ol


def _apw_clay_panel_color():
    """Return BombSquad Clay container color matching the active Clay party window."""
    base, _, _ = _apw_get_theme_colors()
    r, g, b = float(base[0]), float(base[1]), float(base[2])
    if max(r, g, b) < 0.14:
        return (max(0.16, r), max(0.20, g), max(0.22, b))
    return (r, g, b)


def _apw_glass_to_clay(color):
    """Lift dark Cyber-Glass RGB tones into visible BombSquad clay button colors."""
    try:
        r, g, b = float(color[0]), float(color[1]), float(color[2])
    except Exception:
        return (0.24, 0.32, 0.40)
    lum = r * 0.299 + g * 0.587 + b * 0.114
    if lum < 0.28:
        return (min(0.88, r * 1.55 + 0.14), min(0.88, g * 1.55 + 0.16), min(0.88, b * 1.55 + 0.18))
    return (min(1.0, r * 1.05), min(1.0, g * 1.05), min(1.0, b * 1.05))


def _draw_panel_bg(parent, x, y, w, h, color=(0.05, 0.07, 0.11), opacity=0.90):
    """Draw a full-bleed dark frosted backing panel (or soft recess/transparent root in Clay UI)."""
    if _apw_get_ui_style() == 'clay':
        # Root modal containers already use BombSquad Clay containerwidget; hide full-frame dark overlays.
        if x == 0 and y == 0 and h >= 120 and color == (0.05, 0.07, 0.11):
            return bui.imagewidget(
                parent=parent,
                size=(1, 1),
                position=(-9000, -9000),
                texture=bui.gettexture('empty'),
                opacity=0.0,
                color=(0, 0, 0))
        # Preserve vivid swatch previews (e.g. color picker) while softening dark glass inner cards.
        eff_opacity = opacity if (opacity >= 0.90 and h <= 60) else min(0.22, opacity * 0.32)
        return bui.imagewidget(
            parent=parent,
            size=(w, h),
            position=(x, y),
            texture=bui.gettexture('softRect'),
            opacity=eff_opacity,
            color=color)
    return bui.imagewidget(
        parent=parent,
        size=(w, h),
        position=(x, y),
        texture=bui.gettexture('white'),
        opacity=opacity,
        color=color)


_apw_aid_cache: Dict[Any, str] = {}


def _apw_resolve_aid(client_id=None, v2_id=None, is_self=False) -> Optional[str]:
    """Resolve a player's verified BombSquad Account ID (a-... or pb-...) if exposed locally."""
    if is_self:
        try:
            plus = babase.app.plus
            if plus is not None and hasattr(plus, 'accounts') and getattr(plus.accounts, 'primary', None) is not None:
                aid = getattr(plus.accounts.primary, 'accountid', None)
                if aid:
                    return aid
        except Exception:
            pass
        try:
            classic = bui.app.classic
            if classic is not None and hasattr(classic, 'host_ui'):
                aid = classic.host_ui.get_client_account_id(-1)
                if aid:
                    return aid
        except Exception:
            pass

    if client_id is not None and client_id in _apw_aid_cache:
        return _apw_aid_cache[client_id]
    if v2_id and v2_id in _apw_aid_cache:
        return _apw_aid_cache[v2_id]

    try:
        classic = bui.app.classic
        if client_id is not None and classic is not None and hasattr(classic, 'host_ui'):
            aid = classic.host_ui.get_client_account_id(client_id)
            if aid:
                return aid
    except Exception:
        pass

    try:
        for entry in (bs.get_game_roster() or []):
            cid_match = (client_id is not None and entry.get('client_id') == client_id)
            tag_match = (v2_id is not None and entry.get('display_string') == v2_id)
            if cid_match or tag_match:
                aid = entry.get('account_id')
                if isinstance(aid, str) and (aid.startswith('a-') or aid.startswith('pb-')):
                    return aid
                spec_raw = entry.get('spec_string')
                if spec_raw:
                    try:
                        spec = json.loads(spec_raw)
                        sa = spec.get('a') or spec.get('account_id')
                        if isinstance(sa, str) and (sa.startswith('a-') or sa.startswith('pb-')):
                            return sa
                    except Exception:
                        pass
    except Exception:
        pass
    return None


_apw_docui_hooked = False
_apw_active_window_ref: Optional[weakref.ref] = None
_apw_session_chat_history: List[str] = []
_apw_last_bs_snapshot: List[str] = []
_apw_session_total_count: int = 0
_apw_extra_pending: List[str] = []


def _apw_sync_session_history(extra_msg: Optional[str] = None) -> List[str]:
    global _apw_last_bs_snapshot, _apw_session_total_count
    try:
        bs_msgs = list(bs.get_chat_messages() or [])
    except Exception:
        bs_msgs = []

    prev = _apw_last_bs_snapshot
    added_from_bs = 0
    if bs_msgs != prev:
        if not prev:
            new_items = bs_msgs
        else:
            overlap = 0
            max_k = min(len(prev), len(bs_msgs))
            for k in range(max_k, 0, -1):
                if prev[-k:] == bs_msgs[:k]:
                    overlap = k
                    break
            new_items = bs_msgs[overlap:] if overlap > 0 else bs_msgs
        for m in new_items:
            if not m:
                continue
            if _apw_extra_pending and _apw_extra_pending[0] == m:
                _apw_extra_pending.pop(0)
                continue
            _apw_session_chat_history.append(m)
            _apw_session_total_count += 1
            added_from_bs += 1
        _apw_last_bs_snapshot = bs_msgs

    if extra_msg and added_from_bs == 0:
        if not bs_msgs or bs_msgs[-1] != extra_msg:
            _apw_session_chat_history.append(extra_msg)
            _apw_session_total_count += 1
            _apw_extra_pending.append(extra_msg)
            if len(_apw_extra_pending) > 30:
                del _apw_extra_pending[:-30]

    if len(_apw_session_chat_history) > 250:
        del _apw_session_chat_history[:-250]
    return list(_apw_session_chat_history)


def _apw_get_ui_style() -> str:
    val = str(babase.app.config.get('APW_UI_Style', 'clay') or 'clay').lower()
    return val if val in ('clay', 'glass') else 'clay'


def _apw_get_chat_anim_style() -> str:
    return 'off'


def _apw_should_show_update_banner() -> bool:
    return bool(
        _apw_update_state.get("available")
        and not _apw_update_state.get("dismissed_this_boot")
        and not _apw_update_state.get("installed_pending_restart")
    )


def _apw_show_header_players() -> bool:
    if _apw_get_ui_style() == 'clay':
        return True
    return bool(babase.app.config.get('APW_Show_Header_Players', False))


def _install_docui_and_account_theme():
    """Keep BombSquad DocUIWindow and AccountViewerWindow 100% native while
    passively sniffing Host DocUI ShowAccount AIDs when exposed."""
    global _apw_docui_hooked
    if _apw_docui_hooked:
        return
    _apw_docui_hooked = True

    try:
        import bauiv1lib.hostdocui as _hostdocui_mod
        from bacommon.docui.walk import page_actions
        _HostCtrl = _hostdocui_mod.HostDocUIController
        if not getattr(_HostCtrl, '_apw_aid_hooked', False):
            _orig_fulfill = _HostCtrl.fulfill_request

            def _sniffer_fulfill(self, request):
                resp = _orig_fulfill(self, request)
                try:
                    req_args = getattr(request, 'args', None)
                    if isinstance(req_args, dict) and hasattr(resp, 'page'):
                        cid = None
                        for k in ('id', 'client_id', 'clientid'):
                            if isinstance(req_args.get(k), int):
                                cid = req_args[k]
                                break
                        if cid is None:
                            for v in req_args.values():
                                if isinstance(v, int):
                                    cid = v
                                    break
                        if cid is not None:
                            for act in page_actions(resp.page):
                                if getattr(act, 'name', None) == 'show_account':
                                    args_d = getattr(act, 'args', None) or {}
                                    aid = args_d.get('a') or args_d.get('account_id')
                                    if isinstance(aid, str) and aid.startswith('a-'):
                                        _apw_aid_cache[cid] = aid
                                        break
                except Exception:
                    pass
                return resp

            _HostCtrl.fulfill_request = _sniffer_fulfill
            _HostCtrl._apw_aid_hooked = True
    except Exception:
        pass


def _draw_border(parent, x, y, w, h, color=(0.4, 1.0, 0.5), opacity=0.70, thickness=1.5, draw_controller=None):
    """Draws 4 edge lines forming a laser-sharp neon border outline."""
def _draw_border(parent, x, y, w, h, color=(0.4, 1.0, 0.5), opacity=0.75, thickness=1.5, draw_controller=None):
    if _apw_get_ui_style() == 'clay':
        return []
    t = thickness
    edges = [
        (x,         y + h - t, w,     t),
        (x,         y,         w,     t),
        (x,         y,         t,     h),
        (x + w - t, y,         t,     h),
    ]
    lines = []
    for rx, ry, rw, rh in edges:
        kw = {
            "parent": parent,
            "size": (rw, rh),
            "position": (rx, ry),
            "texture": bui.gettexture('white'),
            "opacity": opacity,
            "color": color,
        }
        if draw_controller is not None:
            kw["draw_controller"] = draw_controller
        lines.append(bui.imagewidget(**kw))
    return lines


def _draw_glass_textbox(parent, x, y, w, h, ol=(0.4, 1.0, 0.5),
                        text='', max_chars=120, description='',
                        opacity=0.78, border_opacity=0.60, border_thickness=1.1,
                        autoselect=True):
    """Draws an editable textbox (native Clay box in Clay UI; Cyber-Glass in Glass UI)."""
    if _apw_get_ui_style() == 'clay':
        cs = 0.72
        eff_w = w / cs
        eff_h = h / cs
        return bui.textwidget(
            parent=parent,
            position=(x, y),
            size=(eff_w, eff_h),
            text=text,
            editable=True,
            autoselect=autoselect,
            max_chars=max_chars,
            maxwidth=max(20, eff_w * 0.92),
            h_align='left',
            v_align='center',
            padding=4,
            flatness=1.0,
            shadow=0.3,
            corner_scale=cs,
            description=description)
    _draw_panel_bg(parent, x, y, w, h, color=(0.02, 0.04, 0.07), opacity=opacity)
    field = bui.textwidget(
        parent=parent,
        position=(x, y),
        size=(w, h),
        text=text,
        editable=True,
        autoselect=autoselect,
        max_chars=max_chars,
        maxwidth=max(20, w - 16),
        h_align='left',
        v_align='center',
        padding=4,
        flatness=1.0,
        shadow=0.3,
        scale=1.0,
        description=description)
    _draw_border(parent, x, y, w, h, color=ol, opacity=border_opacity, thickness=border_thickness)
    return field


def get_emoji_y_offset(char: str) -> float:
    """Pull superscript SpecialChar glyphs downward slightly so they sit vertically centered in tall boxes."""
    try:
        code = ord(char[0])
        if 0xE01D <= code <= 0xE06A:
            return -4.5
        if 0xE06B <= code <= 0xE0AA:
            return -1.0
    except Exception:
        pass
    return -1.5


class GlassButton:
    """Adaptive action button: native BombSquad Clay button in Clay UI, Cyber-Glass in Glass UI."""

    def __init__(self, parent, position, size, label='',
                 bg_color=(0.12, 0.16, 0.24), opacity=0.25,
                 text_color=(0.90, 0.95, 1.0), text_scale=0.7,
                 text_y_offset=0.0,
                 border=False, border_color=(0.4, 1.0, 0.5), border_opacity=0.70,
                 border_thickness=1.5,
                 touch_border_scale=0.65,
                 on_activate_call=None):
        self.default_bg = bg_color
        self.default_opacity = opacity
        self.default_text_color = text_color
        self.position = position
        self.size = size
        self.border_lines = []
        self.border_thickness = border_thickness
        self.text_y_offset = text_y_offset
        self._is_clay = (_apw_get_ui_style() == 'clay')

        w, h = size
        x, y = position

        is_col = False
        try:
            is_col = 'column' in str(type(parent)).lower()
        except Exception:
            pass

        if is_col:
            self._holder = bui.containerwidget(parent=parent, size=size, background=False)
            actual_parent = self._holder
            actual_pos = (0, 0)
        else:
            self._holder = None
            actual_parent = parent
            actual_pos = position

        ax, ay = actual_pos
        safe_lbl = babase.Lstr(value=label) if (isinstance(label, str) and label.lstrip().startswith('{')) else label

        if self._is_clay:
            clay_col = _apw_glass_to_clay(bg_color)
            clay_txt_scale = max(0.58, min(1.32, float(text_scale) * 1.12))
            self.widget = bui.buttonwidget(
                parent=actual_parent,
                position=actual_pos,
                size=size,
                button_type='square',
                label=safe_lbl,
                text_scale=clay_txt_scale,
                color=clay_col,
                textcolor=text_color,
                autoselect=True,
                extra_touch_border_scale=min(0.65, touch_border_scale),
                on_activate_call=on_activate_call)
            self.shadow = None
            self.bg = None
            self.label_widget = None
            return

        self.widget = bui.buttonwidget(
            parent=actual_parent,
            position=actual_pos,
            size=size,
            texture=bui.gettexture('empty'),
            label='',
            color=(1, 1, 1),
            autoselect=True,
            extra_touch_border_scale=touch_border_scale,
            on_activate_call=on_activate_call)

        self.shadow = bui.imagewidget(
            parent=actual_parent,
            size=(w, h),
            position=(ax, ay - 1),
            texture=bui.gettexture('softRect'),
            opacity=0.35,
            color=(0.0, 0.0, 0.0))

        self.bg = bui.imagewidget(
            parent=actual_parent,
            size=size,
            position=actual_pos,
            texture=bui.gettexture('softRect'),
            opacity=opacity,
            color=bg_color,
            draw_controller=self.widget)

        if border:
            self.border_lines = _draw_border(
                actual_parent, ax, ay, w, h,
                color=border_color, opacity=border_opacity, thickness=border_thickness,
                draw_controller=self.widget)

        self.label_widget = bui.textwidget(
            parent=actual_parent,
            size=(0, 0),
            position=(ax + w * 0.5, ay + h * 0.5 + text_y_offset),
            text=safe_lbl,
            scale=text_scale,
            color=text_color,
            h_align='center',
            v_align='center',
            maxwidth=max(8, w - 6),
            draw_controller=self.widget)

    def set_color(self, bg_color=None, text_color=None, opacity=None):
        if self._is_clay:
            kw = {}
            if bg_color is not None:
                self.default_bg = bg_color
                kw['color'] = _apw_glass_to_clay(bg_color)
            if text_color is not None:
                self.default_text_color = text_color
                kw['textcolor'] = text_color
            if kw:
                bui.buttonwidget(edit=self.widget, **kw)
            return
        if bg_color is not None:
            self.default_bg = bg_color
            bui.imagewidget(edit=self.bg, color=bg_color)
        if opacity is not None:
            self.default_opacity = opacity
            bui.imagewidget(edit=self.bg, opacity=opacity)
        if text_color is not None:
            self.default_text_color = text_color
            bui.textwidget(edit=self.label_widget, color=text_color)

    def set_border_color(self, color=None, opacity=None):
        if self._is_clay:
            return
        for line in self.border_lines:
            try:
                if color is not None:
                    bui.imagewidget(edit=line, color=color)
                if opacity is not None:
                    bui.imagewidget(edit=line, opacity=opacity)
            except Exception:
                pass

    def set_text(self, text):
        safe_txt = babase.Lstr(value=text) if (isinstance(text, str) and text.lstrip().startswith('{')) else text
        if self._is_clay:
            bui.buttonwidget(edit=self.widget, label=safe_txt)
            return
        bui.textwidget(edit=self.label_widget, text=safe_txt)

    def set_on_activate(self, on_activate_call):
        bui.buttonwidget(edit=self.widget, on_activate_call=on_activate_call)

    def set_position(self, x, y):
        if self._holder is not None:
            return
        self.position = (x, y)
        bui.buttonwidget(edit=self.widget, position=(x, y))
        if self._is_clay:
            return
        w, h = self.size
        t = self.border_thickness
        bui.imagewidget(edit=self.shadow, position=(x, y - 1))
        bui.imagewidget(edit=self.bg, position=(x, y))
        bui.textwidget(edit=self.label_widget, position=(x + w * 0.5, y + h * 0.5 + self.text_y_offset))
        if len(self.border_lines) == 4:
            bui.imagewidget(edit=self.border_lines[0], position=(x, y + h - t))
            bui.imagewidget(edit=self.border_lines[1], position=(x, y))
            bui.imagewidget(edit=self.border_lines[2], position=(x, y))
            bui.imagewidget(edit=self.border_lines[3], position=(x + w - t, y))

    def delete(self):
        if self._holder is not None:
            try:
                self._holder.delete()
                return
            except Exception:
                pass
        for line in self.border_lines:
            try:
                line.delete()
            except Exception:
                pass
        for w in (self.shadow, self.bg, self.label_widget, self.widget):
            if w is None:
                continue
            try:
                w.delete()
            except Exception:
                pass


_APW_SORRY_WORDS = [
    "Sryyy", "Sorryy", "Sry", "Sowwy", "Forgive me",
]
_APW_SORRY_CONFESSIONS = [
    "My bad", "My fault", "My mistake", "My apologies", "Shouldn't have done that",
]
_APW_SORRY_ARGUMENTS = [
    "%, It's on me",
    "Ah! %!",
    "Ah, I slipped, %...",
    "Ah, % about that!",
    "Ah, $, %!",
    "A- I did that, $!",
    "$! Wasn't my intention!",
    "$, Forgive the error...!",
    "$!",
    "%, didn't mean to mess up!",
    "%, Totally $!",
    "Didn't mean to trouble, %",
]
_APW_SORRY_DELAY = 5.0
_apw_sorry_ready_at = 0.0


def _apw_random_sorry() -> str:
    return (
        random.choice(_APW_SORRY_ARGUMENTS)
        .replace('%', random.choice(_APW_SORRY_WORDS))
        .replace('$', random.choice(_APW_SORRY_CONFESSIONS))
    )


def _apw_get_muted_registry() -> Dict[str, Dict[str, str]]:
    raw = babase.app.config.get('APW_Chat_Muted', None)
    if isinstance(raw, dict):
        out: Dict[str, Dict[str, str]] = {}
        for k, v in raw.items():
            if isinstance(v, dict):
                out[str(k)] = {"v2": str(v.get("v2", k)), "aid": str(v.get("aid", ""))}
            else:
                out[str(k)] = {"v2": str(v or k), "aid": ""}
        return out
    return {}


def _apw_sync_muted_set_from_cfg() -> None:
    try:
        reg = _apw_get_muted_registry()
        for k, info in reg.items():
            v2 = info.get("v2") or k
            if v2:
                muted_chat_names.add(v2)
    except Exception:
        pass


def _apw_set_chat_muted(acc: str, muted: bool, client_id: Optional[int] = None) -> None:
    reg = _apw_get_muted_registry()
    clean_key = _apw_clean_name(acc) or acc
    if muted:
        muted_chat_names.add(acc)
        aid = ""
        try:
            aid = str(_apw_resolve_aid(client_id=client_id, v2_id=acc) or "")
        except Exception:
            aid = ""
        reg[clean_key] = {"v2": acc, "aid": aid}
    else:
        for item in list(muted_chat_names):
            if item == acc or _apw_clean_name(item) == clean_key:
                muted_chat_names.discard(item)
        reg.pop(clean_key, None)
        reg.pop(acc, None)
    cfg = babase.app.config
    cfg['APW_Chat_Muted'] = reg
    cfg.commit()


_APW_GREET_TRIGGERS = (
    "hi", "hii", "hiii", "hey", "heyy", "heya", "hai", "hoi",
    "hlo", "hei", "hello", "helo", "halo", "hallo", "hemlo",
    "hmlo", "ello", "hewwo", "hewo", "yo", "yow", "yoo",
    "wsp", "wsg", "sup", "greeting", "pagi", "siang", "sore", "malam",
)
_APW_GREET_REPLIES = [
    "Hoi", "Ello", "Hi There", "Heyy", "Hii", "Hello", "Yow", "Heya", "Hiee", "Hloo",
]
_APW_GREET_RE = re.compile(r'\b(' + '|'.join(_APW_GREET_TRIGGERS) + r')\b', re.IGNORECASE)

_apw_greet_state: Dict[str, Any] = {
    "server_key": "",
    "known_accounts": set(),
    "greeted_accounts": set(),
    "seeded": False,
    "last_msg": None,
    "reply_cooldown": {},
}


def _apw_clean_name(s: str) -> str:
    return re.sub(r'[\ue000-\uf8ff]', '', str(s or '')).strip()


_apw_profile_cache: Dict[str, str] = {}


def _apw_extract_depiction_icon(entry: dict) -> str:
    """Extract account badge glyph (e.g. V2 \ue048) from roster entry across BS 1.7 & 1.8+."""
    acc_raw = str(entry.get("display_string") or "").strip()
    if acc_raw and '\ue000' <= acc_raw[0] <= '\uf8ff':
        return acc_raw[0]
    dep = entry.get("account_name_depiction")
    if isinstance(dep, str) and dep:
        m = re.search(r'[\ue000-\uf8ff]', dep)
        if m:
            return m.group(0)
        if '"v2"' in dep.lower() or '"g"' in dep:
            return '\ue048'
    spec_s = str(entry.get("spec_string") or "")
    if spec_s:
        m2 = re.search(r'[\ue000-\uf8ff]', spec_s)
        if m2:
            return m2.group(0)
        try:
            sp = json.loads(spec_s)
            if isinstance(sp, dict) and str(sp.get("a") or "").upper() == "V2":
                return '\ue048'
        except Exception:
            pass
    aid = str(entry.get("account_id") or "").strip()
    if aid.startswith("pb-"):
        return '\ue048'
    return ''


def _apw_cache_roster_profiles(roster: Optional[list] = None) -> None:
    """Cache live player profile names so Mention & Header pills keep real names between rounds."""
    if roster is None:
        try:
            roster = bs.get_game_roster() or []
        except Exception:
            roster = []
    for entry in (roster or []):
        if not isinstance(entry, dict):
            continue
        cid = entry.get("client_id")
        aid = str(entry.get("account_id") or "").strip()
        acc_clean = _apw_clean_name(entry.get("display_string", ""))
        ps = entry.get("players") or []
        if not ps:
            continue
        p_names = [str(p.get("name") or p.get("name_full") or "").strip() for p in ps]
        p_names = [_apw_clean_name(x) or x for x in p_names if x]
        prof_name = ", ".join(x for x in p_names if x)
        if not prof_name:
            continue
        if cid is not None:
            _apw_profile_cache[f"cid:{cid}"] = prof_name
        if aid:
            _apw_profile_cache[f"aid:{aid}"] = prof_name
        if acc_clean and prof_name.lower() != acc_clean.lower():
            _apw_profile_cache[f"acc:{acc_clean.lower()}"] = prof_name


def _apw_reply_include_name() -> bool:
    return bool(babase.app.config.get('APW_Reply_Include_Name', True))


def _apw_get_chat_gap_mode() -> str:
    val = str(babase.app.config.get('APW_Chat_Gap', 'normal') or 'normal').strip().lower()
    return val if val in ('normal', 'compact') else 'normal'


_APW_HL_COLORS = [
    ('Solar Gold', (1.00, 0.80, 0.24)),
    ('Cyber Cyan', (0.25, 0.94, 1.00)),
    ('Hot Magenta', (1.00, 0.36, 0.86)),
    ('Neon Emerald', (0.30, 1.00, 0.56)),
    ('Crimson Alert', (1.00, 0.36, 0.42)),
    ('Electric Violet', (0.72, 0.48, 1.00)),
]

_apw_last_hl_sound_ts: float = 0.0


def _apw_get_highlight_cfg() -> dict:
    raw = babase.app.config.get('APW_Highlight_Cfg', None)
    cfg = dict(raw) if isinstance(raw, dict) else {}
    enabled = bool(cfg.get('enabled', True))
    auto_name = bool(cfg.get('auto_name', True))
    sound = bool(cfg.get('sound', True))
    intensity = str(cfg.get('intensity', 'medium') or 'medium').strip().lower()
    if intensity not in ('low', 'medium', 'high'):
        intensity = 'medium'
    col_raw = cfg.get('color', [1.0, 0.80, 0.24])
    try:
        col = (
            max(0.0, min(1.0, float(col_raw[0]))),
            max(0.0, min(1.0, float(col_raw[1]))),
            max(0.0, min(1.0, float(col_raw[2]))),
        )
    except Exception:
        col = (1.0, 0.80, 0.24)
    kws_raw = cfg.get('keywords', [])
    kws: list = []
    seen = set()
    if isinstance(kws_raw, list):
        for w in kws_raw:
            ws = str(w or '').strip()
            if ws and ws.lower() not in seen:
                seen.add(ws.lower())
                kws.append(ws[:32])
    return {
        'enabled': enabled,
        'auto_name': auto_name,
        'sound': sound,
        'intensity': intensity,
        'color': col,
        'keywords': kws,
    }


def _apw_save_highlight_cfg(cfg: dict) -> None:
    col = cfg.get('color', (1.0, 0.80, 0.24))
    clean_cfg = {
        'enabled': bool(cfg.get('enabled', True)),
        'auto_name': bool(cfg.get('auto_name', True)),
        'sound': bool(cfg.get('sound', True)),
        'intensity': cfg.get('intensity', 'medium') if cfg.get('intensity') in ('low', 'medium', 'high') else 'medium',
        'color': [float(col[0]), float(col[1]), float(col[2])],
        'keywords': [str(w).strip()[:32] for w in cfg.get('keywords', []) if str(w).strip()],
    }
    babase.app.config['APW_Highlight_Cfg'] = clean_cfg
    babase.app.config.commit()


def _apw_get_local_names() -> list:
    names: list = []
    seen = set()

    def _add(nm: str):
        clean = re.sub(r'[\ue000-\uf8ff]', '', str(nm or '')).strip().strip("'")
        if len(clean) >= 2 and clean.lower() not in seen:
            seen.add(clean.lower())
            names.append(clean)

    acc_disp = ''
    try:
        if babase.app.plus:
            acc_disp = babase.app.plus.get_v1_account_display_string() or ''
            _add(acc_disp)
    except Exception:
        pass
    try:
        roster = bs.get_game_roster() or []
        acc_clean = re.sub(r'[\ue000-\uf8ff]', '', acc_disp).strip().lower()
        for cl in roster:
            if not isinstance(cl, dict):
                continue
            ds = re.sub(r'[\ue000-\uf8ff]', '', str(cl.get('display_string', '') or '')).strip()
            if acc_clean and ds.lower() == acc_clean:
                for p in (cl.get('players') or []):
                    if isinstance(p, dict):
                        _add(p.get('name', ''))
                        _add(p.get('name_full', ''))
    except Exception:
        pass
    try:
        nicks = babase.app.config.get('APW_Nicknames', {})
        if isinstance(nicks, dict) and acc_disp:
            acc_clean = re.sub(r'[\ue000-\uf8ff]', '', acc_disp).strip()
            for nk_k, nk_v in nicks.items():
                if acc_clean and acc_clean.lower() in str(nk_k).lower():
                    _add(nk_v)
    except Exception:
        pass
    return names


def _apw_is_self_chat_msg(msg: str) -> bool:
    if ':' not in str(msg or ''):
        return False
    sender = str(msg).split(':', 1)[0]
    sender_clean = re.sub(r'[\ue000-\uf8ff]', '', sender).strip().strip("'").lower()
    if not sender_clean:
        return False
    local_lows = {n.lower() for n in _apw_get_local_names()}
    return sender_clean in local_lows


def _apw_term_in_text(term: str, body_lower: str) -> bool:
    tl = (term or '').strip().lower()
    if not tl or not body_lower:
        return False
    pat = re.escape(tl)
    if tl[0].isalnum():
        pat = r'(?<!\w)' + pat
    if tl[-1].isalnum():
        pat = pat + r'(?!\w)'
    try:
        return re.search(pat, body_lower) is not None
    except Exception:
        return tl in body_lower


def _apw_match_highlight(msg: str) -> Tuple[bool, str]:
    cfg = _apw_get_highlight_cfg()
    if not cfg.get('enabled', True):
        return False, ''
    raw_msg = str(msg or '')
    if ':' in raw_msg:
        body = raw_msg.split(':', 1)[1].strip()
    else:
        body = raw_msg.strip()
    body_clean = re.sub(r'[\ue000-\uf8ff]', '', body).lower()
    if not body_clean:
        return False, ''
    for kw in cfg.get('keywords', []):
        if _apw_term_in_text(kw, body_clean):
            return True, kw
    if cfg.get('auto_name', True):
        for nm in _apw_get_local_names():
            if _apw_term_in_text(nm, body_clean):
                return True, nm
    return False, ''


def _apw_find_highlight_spans(disp: str, cfg: Optional[dict] = None,
                              force_terms: Optional[list] = None) -> list:
    """Return sorted non-overlapping (start, end) spans inside disp body matching watched terms."""
    if cfg is None:
        cfg = _apw_get_highlight_cfg()
    if not cfg.get('enabled', True) or not disp:
        return []
    colon_idx = disp.find(':')
    if colon_idx != -1:
        body_start = colon_idx + 1
    elif disp.startswith('>> '):
        body_start = 3
    else:
        body_start = 0
    body = disp[body_start:]
    if not body:
        return []
    raw_terms = list(force_terms) if force_terms is not None else (
        list(cfg.get('keywords', [])) + (_apw_get_local_names() if cfg.get('auto_name', True) else [])
    )
    terms = []
    seen = set()
    for t in sorted((str(x or '').strip() for x in raw_terms), key=len, reverse=True):
        if t and t.lower() not in seen:
            seen.add(t.lower())
            terms.append(t)
    if not terms:
        return []
    spans = []
    occupied = []
    for t in terms:
        pat = re.escape(t)
        if t[0].isalnum():
            pat = r'(?<!\w)' + pat
        if t[-1].isalnum():
            pat = pat + r'(?!\w)'
        try:
            for m in re.finditer(pat, body, flags=re.IGNORECASE):
                s = m.start() + body_start
                e = m.end() + body_start
                if e <= s:
                    continue
                if any(not (e <= os or s >= oe) for os, oe in occupied):
                    continue
                occupied.append((s, e))
                spans.append((s, e))
                if len(spans) >= 6:
                    break
        except Exception:
            pass
        if len(spans) >= 6:
            break
    spans.sort(key=lambda pr: pr[0])
    return spans


def _apw_measure_text_px(text: str, t_scale: float) -> float:
    if not text:
        return 0.0
    try:
        return float(bui.get_string_width(text, suppress_warning=True)) * t_scale
    except Exception:
        return len(text) * 11.0 * t_scale


def _apw_build_span_glow_widgets(parent, disp: str, spans: list, base_x: float,
                                 center_y: float, row_h: float, t_scale: float,
                                 max_w: float, hl_col: tuple, hl_int: str,
                                 draw_controller=None) -> list:
    """Render letter-only neon glyph bloom + luminous core over ONLY matched keyword text (no strip)."""
    if not spans or not disp:
        return []
    created = []
    full_raw = _apw_measure_text_px(disp, t_scale)
    squeeze = min(1.0, max_w / max(1.0, full_raw)) if full_raw > max_w else 1.0
    eff_scale = t_scale * squeeze
    sc_f = max(0.75, eff_scale / 0.56)
    hr, hg, hb = hl_col

    if hl_int == 'high':
        rings = [
            (1.65 * sc_f, (min(1.6, hr * 1.15), min(1.6, hg * 1.15), min(1.6, hb * 1.15), 0.22)),
            (0.80 * sc_f, (min(1.8, hr * 1.35 + 0.12), min(1.8, hg * 1.35 + 0.12), min(1.8, hb * 1.35 + 0.12), 0.35)),
        ]
        core_col = (
            min(2.3, hr * 1.75 + 0.35),
            min(2.3, hg * 1.75 + 0.35),
            min(2.3, hb * 1.75 + 0.35),
            1.0,
        )
    elif hl_int == 'low':
        rings = [
            (0.55 * sc_f, (min(1.4, hr * 1.10), min(1.4, hg * 1.10), min(1.4, hb * 1.10), 0.18)),
        ]
        core_col = (
            min(1.8, hr * 1.25 + 0.20),
            min(1.8, hg * 1.25 + 0.20),
            min(1.8, hb * 1.25 + 0.20),
            1.0,
        )
    else:
        rings = [
            (0.85 * sc_f, (min(1.6, hr * 1.25 + 0.08), min(1.6, hg * 1.25 + 0.08), min(1.6, hb * 1.25 + 0.08), 0.28)),
        ]
        core_col = (
            min(2.0, hr * 1.48 + 0.26),
            min(2.0, hg * 1.48 + 0.26),
            min(2.0, hb * 1.48 + 0.26),
            1.0,
        )

    for s, e in spans:
        kw_txt = disp[s:e]
        pref_raw = _apw_measure_text_px(disp[:s], t_scale)
        x_kw = base_x + pref_raw * squeeze

        for rad, b_col in rings:
            for dx, dy in ((-rad, 0.0), (rad, 0.0), (0.0, -rad), (0.0, rad)):
                kw_b = {
                    'parent': parent,
                    'text': babase.Lstr(value=kw_txt),
                    'position': (x_kw + dx, center_y + dy),
                    'h_align': 'left',
                    'v_align': 'center',
                    'size': (0, 0),
                    'scale': eff_scale,
                    'color': b_col,
                    'maxwidth': max_w,
                    'shadow': 0.0,
                    'flatness': 1.0,
                }
                if draw_controller is not None:
                    kw_b['draw_controller'] = draw_controller
                created.append(bui.textwidget(**kw_b))

        kw_t = {
            'parent': parent,
            'text': babase.Lstr(value=kw_txt),
            'position': (x_kw, center_y),
            'h_align': 'left',
            'v_align': 'center',
            'size': (0, 0),
            'scale': eff_scale,
            'color': core_col,
            'maxwidth': max_w,
            'shadow': 0.0,
            'flatness': 1.0,
        }
        if draw_controller is not None:
            kw_t['draw_controller'] = draw_controller
        created.append(bui.textwidget(**kw_t))
    return created


def _apw_play_highlight_sound() -> None:
    global _apw_last_hl_sound_ts
    now = time.monotonic()
    if now - _apw_last_hl_sound_ts < 1.2:
        return
    _apw_last_hl_sound_ts = now
    try:
        bui.getsound('dingSmallHigh').play()
    except Exception:
        try:
            bui.getsound('click01').play()
        except Exception:
            pass


def _apw_get_window_size_mode() -> str:
    val = str(babase.app.config.get('APW_Window_Size', 'small') or 'small').strip().lower()
    return val if val in ('small', 'medium', 'large') else 'small'


def _apw_get_ui_element_scale() -> float:
    mode = _apw_get_window_size_mode()
    if mode == 'medium':
        return 1.09
    if mode == 'large':
        return 1.18
    return 1.00


def _apw_get_window_geometry(uiscale) -> tuple:
    """Return (width, height, scale, stack_offset) for the selected Party Window size preset."""
    mode = _apw_get_window_size_mode()
    if mode == 'medium':
        if uiscale is babase.UIScale.SMALL:
            return 590, 428, 1.56, (-6, -4)
        if uiscale is babase.UIScale.MEDIUM:
            return 595, 535, 1.24, (175, 0)
        return 595, 635, 1.02, (265, 10)
    if mode == 'large':
        if uiscale is babase.UIScale.SMALL:
            return 668, 444, 1.54, (-4, -2)
        if uiscale is babase.UIScale.MEDIUM:
            return 668, 565, 1.25, (140, 0)
        return 668, 660, 1.06, (230, 5)
    if uiscale is babase.UIScale.SMALL:
        return 520, 405, 1.56, (-6, -6)
    if uiscale is babase.UIScale.MEDIUM:
        return 520, 505, 1.20, (210, 0)
    return 520, 615, 0.95, (300, 15)


def _apw_format_reply_prefix(raw_msg: str) -> str:
    parts = str(raw_msg or '').split(":", 1)
    sender = _apw_clean_name(parts[0]).strip(" '\"")
    include_name = _apw_reply_include_name()
    body = _apw_clean_name(parts[1]).strip() if len(parts) > 1 else ""
    if not sender and not body:
        return ""
    words = body.split()
    if not words:
        return f"{sender}: " if (include_name and sender) else ""
    snippet = " ".join(words[:4]) + ("....." if len(words) > 4 else "")
    if include_name and sender:
        return f"{sender}: {snippet} "
    return f"{snippet} "


_APW_CHAT_PALETTE = [
    (0.45, 0.95, 1.00),
    (1.00, 0.85, 0.38),
    (0.55, 1.00, 0.62),
    (1.00, 0.58, 0.68),
    (0.76, 0.65, 1.00),
    (0.48, 0.78, 1.00),
    (1.00, 0.72, 0.44),
    (0.75, 1.00, 0.42),
    (1.00, 0.62, 0.92),
    (0.42, 1.00, 0.86),
    (0.98, 0.96, 0.52),
    (0.65, 0.72, 1.00),
]


def _apw_is_colorful_chat() -> bool:
    return bool(babase.app.config.get('APW_Colorful_Chat', False))


def _apw_get_chat_sender_color(msg: str, default_col=(0.90, 0.95, 1.00)) -> tuple:
    if ':' not in msg:
        return default_col
    sender_raw = msg.split(':', 1)[0]
    key = _apw_clean_name(sender_raw).strip(" '\"").lower()
    if not key:
        return default_col
    seed = int(babase.app.config.get('APW_Chat_Color_Seed', 1337) or 1337)
    idx = (zlib.crc32(key.encode('utf-8', 'ignore')) ^ seed) % len(_APW_CHAT_PALETTE)
    return _APW_CHAT_PALETTE[idx]


def _apw_get_roster_colors() -> tuple:
    cfg = babase.app.config
    p_col = cfg.get('APW_Roster_PlayerColor', (0.95, 0.97, 1.00))
    n_col = cfg.get('APW_Roster_NickColor', (0.40, 1.00, 0.80))
    if not (isinstance(p_col, (list, tuple)) and len(p_col) == 3):
        p_col = (0.95, 0.97, 1.00)
    if not (isinstance(n_col, (list, tuple)) and len(n_col) == 3):
        n_col = (0.40, 1.00, 0.80)
    return (tuple(p_col), tuple(n_col))


_APW_TRANSLATE_LANGS = [
    ("English", "en"),
    ("Arabic (العربية)", "ar"),
    ("Russian (Русский)", "ru"),
    ("Hindi (हिन्दी)", "hi"),
    ("Spanish (Español)", "es"),
    ("Indonesian (ID)", "id"),
    ("Urdu (اردو)", "ur"),
    ("Persian (فارسی)", "fa"),
    ("Bengali (বাংলা)", "bn"),
    ("French (Français)", "fr"),
    ("German (Deutsch)", "de"),
    ("Portuguese (PT)", "pt"),
    ("Turkish (Türkçe)", "tr"),
    ("Japanese (日本語)", "ja"),
    ("Korean (한국어)", "ko"),
    ("Chinese Simp (中文)", "zh-CN"),
    ("Chinese Trad (繁體)", "zh-TW"),
    ("Ukrainian (Українська)", "uk"),
    ("Italian (Italiano)", "it"),
    ("Vietnamese (Tiếng Việt)", "vi"),
    ("Thai (ไทย)", "th"),
    ("Polish (Polski)", "pl"),
    ("Dutch (Nederlands)", "nl"),
    ("Greek (Ελληνικά)", "el"),
    ("Hebrew (עברית)", "iw"),
    ("Tamil (தமிழ்)", "ta"),
    ("Telugu (తెలుగు)", "te"),
    ("Marathi (मराठी)", "mr"),
    ("Gujarati (ગુજરાતી)", "gu"),
    ("Punjabi (ਪੰਜਾਬੀ)", "pa"),
    ("Malayalam (മലയാളം)", "ml"),
    ("Kannada (ಕನ್ನಡ)", "kn"),
    ("Nepali (नेपाली)", "ne"),
    ("Sinhala (සිංහල)", "si"),
    ("Malay (Melayu)", "ms"),
    ("Filipino (Tagalog)", "tl"),
    ("Swahili (Kiswahili)", "sw"),
    ("Czech (Čeština)", "cs"),
    ("Romanian (Română)", "ro"),
    ("Hungarian (Magyar)", "hu"),
    ("Swedish (Svenska)", "sv"),
    ("Finnish (Suomi)", "fi"),
    ("Danish (Dansk)", "da"),
    ("Norwegian (Norsk)", "no"),
    ("Kazakh (Қазақша)", "kk"),
    ("Uzbek (Oʻzbek)", "uz"),
]

_APW_ROMANIZED_ITC_BY_LANG = {
    "hi": "hi-t-i0-und",
    "ar": "ar-t-i0-und",
    "ru": "ru-t-i0-und",
    "fa": "fa-t-i0-und",
    "ja": "ja-t-i0-und",
    "zh-CN": "zh-t-i0-pinyin",
    "zh": "zh-t-i0-pinyin",
    "bn": "bn-t-i0-und",
    "ur": "ur-t-i0-und",
    "ta": "ta-t-i0-und",
    "te": "te-t-i0-und",
    "mr": "mr-t-i0-und",
    "gu": "gu-t-i0-und",
    "pa": "pa-t-i0-und",
    "ml": "ml-t-i0-und",
    "kn": "kn-t-i0-und",
    "ne": "ne-t-i0-und",
    "or": "or-t-i0-und",
    "si": "si-t-i0-und",
    "th": "th-t-i0-und",
    "iw": "he-t-i0-und",
    "he": "he-t-i0-und",
    "el": "el-t-i0-und",
    "uk": "uk-t-i0-und",
    "sr": "sr-t-i0-und",
    "bg": "bg-t-i0-und",
    "be": "be-t-i0-und",
    "am": "am-t-i0-und",
}

_APW_ROMANIZED_PROFILES = [
    ("gu", "gu-t-i0-und", {
        "kem", "cho", "chho", "che", "chhe", "chu", "chhu", "su", "shu", "maja", "majama",
        "tame", "tamne", "mane", "tane", "hu", "hun", "ame", "apde", "aapde", "nathi",
        "avjo", "aavjo", "aavu", "aavo", "ramu", "ramye", "ramiye", "khabar", "saras",
        "saru", "ketla", "kyare", "kyan", "bahu", "bou", "thodu", "vadhu", "pachhi", "pachi",
        "bhaila", "bhaibandh", "karsu", "karu", "kare", "karyu", "hatu", "hati", "hata",
        "hoy", "thayu", "jaiye", "malye", "maliye", "chalse", "chaalse", "etle", "badhu",
        "kain", "kashu", "aaje", "kaale", "kale", "kemcho", "kemche", "ghare", "bol", "bolo",
        "chalo", "aave", "thay", "pan", "ane", "mate", "gando", "gandi", "dikra",
    }),
    ("ar", "ar-t-i0-und", {
        "salam", "salamo", "alaikom", "3alikom", "3aleikom", "ahlan", "ahla", "marhaba",
        "mar7aba", "kifak", "keefak", "kefak", "kifek", "keefek", "izzayak", "ezayak",
        "ezayyak", "3amel", "3amla", "eih", "shlonak", "shlonek", "shaku", "maku",
        "tamam", "kwayes", "kwayyes", "kwais", "zein", "zain", "helw", "7elw", "helwa",
        "7elwa", "habibi", "7abibi", "habibti", "7abibti", "habib", "akhi", "ya5i",
        "o5ti", "sa7bi", "sahbi", "shukran", "shokran", "yalla", "yala", "inshallah",
        "inshalla", "nshallah", "mashallah", "mashalla", "alhamdulillah", "al7amdulillah",
        "hamdullah", "subhanallah", "khalas", "mabsut", "mabsoot", "ana", "inta", "enti",
        "enta", "e7na", "ehna", "nahna", "howa", "heya", "homa", "lesh", "leish", "laish",
        "leh", "leih", "wein", "fein", "feen", "fen", "wen", "fain", "sabah", "sabaho",
        "masa", "masaa", "aywa", "aiwa", "mamnoon", "kalam", "tayeb", "tayyib", "wallah",
        "wallahi", "yaani", "ya3ni", "yani", "mish", "mesh", "mush", "mafish", "mafeesh",
        "mafesh", "mafi", "moshkela", "moshkila", "mushkila", "mumtaz", "kbeer", "sagheer",
        "shabab", "khoya", "keda", "kida", "hek", "haik", "heik", "dilwa2ti", "delwa2ti",
        "hassa", "hala2", "ba3den", "ba3dain", "bukra", "bokra", "sawa", "ta3al", "ta3ala",
        "emshi", "imshi", "ro7", "roo7", "estanna", "stanna", "shoof", "shouf", "shuf",
        "nel3ab", "al3ab", "la3ba", "le3ba", "faiz", "fayez", "khaser", "khasran",
        "kheer", "kheir", "kher", "kteer", "ktir", "ketir", "awi", "2awi", "shway",
        "shwaya", "shweya", "biddi", "badi", "3ayez", "3ayza", "ayez", "lazem", "laazem",
        "momken", "mumkin", "akeed", "akid", "tab3an", "gamed", "jamil", "gamil",
        "2albi", "albi", "galbi", "ro7i", "sa7", "ghalat", "mabrook", "mabruk", "shu", "sho",
    }),
    ("hi", "hi-t-i0-und", {
        "hai", "hain", "kya", "kaise", "kaisa", "kaisi", "bhai", "yaar", "nahi", "nhi",
        "haan", "hn", "aaja", "aao", "jao", "karo", "karna", "raha", "rahi", "rahe",
        "mera", "tera", "meri", "teri", "humko", "tumko", "aap", "tum", "hum", "kuch", "sabko",
        "bhi", "toh", "mat", "abhi", "jaldi", "ruk", "khel", "khelna", "khele", "khelte",
        "jeet", "haar", "pata", "samajh", "bol", "baat", "accha", "acha", "theek",
        "thik", "badiya", "mast", "bekar", "pagal", "saale", "kahan", "kidhar", "idhar",
        "udhar", "kyun", "kyu", "kab", "kaun", "kitna", "bahut", "bohot", "thoda", "zyada",
        "gaya", "gayi", "gaye", "diya", "liya", "hua", "hui", "hoga", "hogi", "honge",
        "chahiye", "sakta", "dekh", "dekho", "sun", "suno", "maar", "maaro", "bhag",
        "bhago", "nikal", "band", "chalu", "shuru", "khatam", "bilkul", "sach", "jhooth",
        "mazak", "abe", "oye", "yr", "wala", "wali", "wale", "lagta", "chup",
    }),
    ("ur", "ur-t-i0-und", {
        "shukriya", "meherbani", "khuda", "hafiz", "khudahafiz", "assalamualaikum",
        "walekum", "waqt", "waqai", "zindagi", "duniya", "mohabbat", "madad", "huzoor",
        "janaab", "janab", "jazakallah", "khairiyat", "mizaj", "tashreef", "farmaiye",
    }),
    ("mr", "mr-t-i0-und", {
        "kasa", "kashi", "kay", "aahe", "aahes", "aahet", "mala", "tula", "amhi",
        "tumhi", "kheluya", "chala", "jhala", "jhale", "bhava", "bhau", "mitra",
        "kuthe", "kevha", "bara", "chan", "chhan", "nako", "houde", "sang", "sanga",
    }),
    ("pa", "pa-t-i0-und", {
        "haiga", "haige", "haigi", "veere", "veer", "paaji", "paji", "pajji",
        "satsriakal", "changa", "vadiya", "wadhiya", "tussi", "tusi", "assi",
        "mainu", "tenu", "kiddan", "kida", "kidda", "ohnu", "chakk", "khedna", "khed",
    }),
    ("te", "te-t-i0-und", {
        "unnav", "unnaru", "unnavu", "unna", "bagunnava", "bagunna", "enti", "cheppu",
        "randi", "velli", "manchidi", "nenu", "nuvvu", "meeru", "ekkadiki", "ekkada",
        "annaya", "thammudu", "ela", "emi", "aadudam", "bavundi",
    }),
    ("ml", "ml-t-i0-und", {
        "sukhamano", "sukham", "enthu", "vishesham", "evide", "njan", "nee", "ningal",
        "chetta", "chechi", "aliyan", "machane", "mwone", "mone", "adipoli", "pwoli",
        "kollam", "kollaam", "ariyilla", "nanni", "entha", "enthaanu", "poyi", "varu",
        "kalikkam", "enda", "machan", "sugham",
    }),
    ("kn", "kn-t-i0-und", {
        "hegiddiya", "hegiddira", "chennagide", "chennagiddini", "naanu", "neenu", "yelli",
        "elli", "macha", "magane", "gottilla", "baro", "banni", "hogo", "hogona",
        "aadu", "aadona", "yenu", "enu", "dhanyavada", "sakkath", "chindi", "maga",
    }),
    ("ne", "ne-t-i0-und", {
        "kasto", "chha", "chhau", "chhu", "sanchai", "thikai", "tapai", "timi", "hami",
        "kaha", "kahan", "kati", "kina", "khelne", "khelau", "daju", "sathi", "ramro",
        "dhanyabad", "thahachaina", "huncha", "hoina", "gardai", "namaste",
    }),
    ("bn", "bn-t-i0-und", {
        "kemon", "acho", "achi", "bhalo", "valobashi", "nomoshkar", "dhonnobad",
        "kothay", "tumi", "korcho", "bhaijan", "khub", "sundor", "khelbo", "cholo",
    }),
    ("ta", "ta-t-i0-und", {
        "vanakkam", "eppadi", "irukkeenga", "irukka", "nandri", "nalla", "machan",
        "machi", "thambi", "enna", "pannura", "vaanga", "ponga", "sollu", "theriyala",
    }),
    ("si", "si-t-i0-und", {
        "ayubowan", "kohomada", "sthuthi", "istuti", "hondai", "machan", "yaluwa",
        "mokada", "koheda", "ennako", "palayan", "sellam", "karamu",
    }),
    ("or", "or-t-i0-und", {
        "namaskar", "kemiti", "achanti", "acha", "bhala", "bhal", "dhanyabad",
        "kouthi", "kaha", "kheliba", "bhaina",
    }),
    ("th", "th-t-i0-und", {
        "sawadee", "sawasdee", "khap", "khrap", "krup", "kha", "sabai", "sabaidee",
        "khop", "khun", "khob", "chai", "mai", "jing", "len", "aroi", "sanuk",
    }),
    ("iw", "he-t-i0-und", {
        "shalom", "nishma", "toda", "raba", "sababa", "yofi", "achla", "ken",
        "boker", "tov", "erev", "laila", "slicha", "chaver", "achi", "efo",
    }),
    ("el", "el-t-i0-und", {
        "kalimera", "kalispera", "kalinichta", "geia", "efharisto", "efxaristo",
        "parakalo", "kaneis", "kanis", "kala", "eimai", "pame", "file", "aderfe",
        "ochi", "tipota", "oraia", "wraia", "malaka",
    }),
    ("ru", "ru-t-i0-und", {
        "privet", "kak", "dela", "spasibo", "brat", "bratan", "chto", "delaesh", "horosho",
        "khorosho", "davai", "davay", "pochemu", "poka", "zdravstvuy", "ponyal", "ladno",
        "kruto", "zachem", "kuda", "kogda", "tebya", "menya", "ochen", "bystro", "igra",
        "igrat", "pobeda", "pozhaluysta", "izvini", "drug", "molodets", "konechno", "nikak",
    }),
    ("uk", "uk-t-i0-und", {
        "pryvit", "yak", "spravy", "dyakuyu", "dobre", "budlaska", "tse", "shcho",
        "chomu", "kudy", "koli", "mene", "tebe", "druze", "brate", "hrayemo",
        "hraty", "peremoha", "garazd", "harazd",
    }),
    ("sr", "sr-t-i0-und", {
        "zdravo", "kako", "brate", "hvala", "dobro", "izvini", "hajde", "igraj",
        "pobeda", "gde", "zasto", "super", "druze", "molim", "nema", "problema",
    }),
    ("bg", "bg-t-i0-und", {
        "zdravei", "zdravey", "kak", "si", "blagodarya", "mersi", "dobre", "bratle",
        "priyatel", "hajde", "igraem", "pobeda", "kade", "zashto",
    }),
    ("be", "be-t-i0-und", {
        "pryvit", "pryvitannie", "dzyakuy", "dobra", "kali", "laska", "syabra", "gulnya",
    }),
    ("fa", "fa-t-i0-und", {
        "chetori", "khobi", "khoobi", "dadash", "khodahafez", "chera",
        "koja", "hastam", "hasti", "kheili", "khosh", "befarma", "farda", "emrooz",
        "raftam", "oomadam", "azizam", "khaste", "chetor", "kojaei", "mersi",
    }),
    ("am", "am-t-i0-und", {
        "selam", "endemin", "indemin", "dehna", "ameseginalehu", "wendime", "wendim",
        "betam", "konjo", "eshi", "ishi", "yene", "aydelem",
    }),
    ("ja", "ja-t-i0-und", {
        "ohayou", "konnichiwa", "konbanwa", "arigatou", "arigato", "sumimasen", "gomen",
        "gomenasai", "genki", "desu", "nani", "sugoi", "kawaii", "sayonara",
        "onegaishimasu", "wakarimasen", "yatta", "daijoubu", "tomodachi", "yoroshiku",
    }),
    ("zh-CN", "zh-t-i0-pinyin", {
        "nihao", "xiexie", "zaijian", "shenme", "weishenme", "duibuqi", "meiguanxi",
        "jiayou", "pengyou", "laoshi", "xihuan", "zenme", "bukeqi",
    }),
]
_APW_GU_CASUAL_MAP = {
    "cho": "chho",
    "che": "chhe",
    "chu": "chhu",
    "su": "shu",
    "pachi": "pachhi",
    "kemcho": "kem chho",
    "kemche": "kem chhe",
    "majama": "maja ma",
}
_APW_ARABIZI_IGNORE = {"v2", "2d", "3d", "4k", "h2o", "b2b", "ps3", "ps4", "ps5", "mp3", "mp4", "m4a"}
_apw_translate_cache: Dict[tuple, str] = {}


def _apw_get_translate_cfg() -> Dict[str, Any]:
    cfg = babase.app.config
    tl = str(cfg.get('APW_Translate_Lang', 'en') or 'en').strip() or 'en'
    sl = str(cfg.get('APW_Translate_Source', 'auto') or 'auto').strip() or 'auto'
    return {
        "enabled": bool(cfg.get('APW_AutoTranslate_Chat', False)),
        "tl": tl,
        "sl": sl,
        "romanized": bool(cfg.get('APW_Translate_Romanized', cfg.get('APW_Translate_Hinglish', True))),
    }


def _apw_get_lang_label(code: str) -> str:
    if code == 'auto':
        return 'Auto-Detect (All)'
    for lname, lcode in _APW_TRANSLATE_LANGS:
        if lcode.lower() == code.lower():
            return f"{lname} [{lcode}]"
    return f"Custom [{code}]"


def _apw_prepare_romanized_text(text: str, lang_code: str) -> str:
    """Normalize casual phonetic Romanized spellings before Google Input Tools."""
    if lang_code != "gu":
        return text
    out = []
    for tok in re.split(r"(\s+)", text):
        if tok.isspace() or not tok:
            out.append(tok)
        else:
            m = re.match(r"^([^a-zA-Z0-9]*)([a-zA-Z0-9]+)([^a-zA-Z0-9]*)$", tok)
            if m and m.group(2).lower() in _APW_GU_CASUAL_MAP:
                out.append(f"{m.group(1)}{_APW_GU_CASUAL_MAP[m.group(2).lower()]}{m.group(3)}")
            else:
                out.append(tok)
    return "".join(out)


def _apw_score_romanized_profiles(text: str, exclude_lang: Optional[str] = None) -> List[tuple]:
    tokens = re.findall(r"[0-9a-zA-Z]+", text.lower())
    if not tokens:
        return []
    arabizi_digits = sum(
        1 for w in tokens
        if w not in _APW_ARABIZI_IGNORE
        and re.search(r"(?:^[235789][a-z]{2,}|[a-z]+[235789][a-z]+|[a-z]{2,}[2357]$)", w)
    )
    scored = []
    for lang_code, itc, vocab in _APW_ROMANIZED_PROFILES:
        if exclude_lang and lang_code == exclude_lang:
            continue
        hits = sum(1 for w in tokens if w in vocab)
        if lang_code == "ar":
            hits += arabizi_digits
        if hits > 0:
            scored.append((hits, lang_code, itc))
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored


def _apw_detect_romanized_profile(text: str) -> Optional[tuple]:
    """Detect non-Latin languages written in English letters (Gujarati, Arabizi, Hinglish, RU Translit, etc.)."""
    tokens = re.findall(r"[0-9a-zA-Z]+", text.lower())
    scored = _apw_score_romanized_profiles(text)
    if not scored:
        return None
    best_hits, lang_code, itc = scored[0]
    if best_hits >= 2 or (best_hits == 1 and len(tokens) <= 4):
        return (lang_code, itc)
    return None


def _apw_gtrans_raw(text: str, sl: str, tl: str) -> tuple:
    url = 'https://translate.googleapis.com/translate_a/single?' + urllib.parse.urlencode({
        'client': 'gtx', 'sl': sl, 'tl': tl, 'dt': 't', 'q': text,
    })
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=5, context=_apw_ssl_context()) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    out = ''.join(seg[0] for seg in (data[0] or []) if seg and seg[0])
    src = data[2] if len(data) > 2 else sl
    return out.strip(), str(src or sl)


def _apw_translit_itc(text: str, itc: str) -> str:
    url = 'https://inputtools.google.com/request?' + urllib.parse.urlencode({
        'text': text, 'itc': itc, 'num': 1, 'cp': 0, 'cs': 1,
        'ie': 'utf-8', 'oe': 'utf-8', 'app': 'demopage',
    })
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=5, context=_apw_ssl_context()) as resp:
        data = json.loads(resp.read().decode('utf-8'))
    if isinstance(data, list) and len(data) > 1 and data[0] == 'SUCCESS':
        parts = [item[1][0] for item in data[1] if isinstance(item, list) and len(item) > 1 and item[1]]
        if parts:
            return ' '.join(parts)
    return text


def _apw_translit_and_translate(clean: str, src_lang: str, tl: str) -> Optional[str]:
    itc = _APW_ROMANIZED_ITC_BY_LANG.get(src_lang)
    if not itc:
        return None
    prep_txt = _apw_prepare_romanized_text(clean, src_lang)
    native_txt = _apw_translit_itc(prep_txt, itc)
    if tl == src_lang:
        return native_txt
    tr_lang = "iw" if src_lang == "he" else src_lang
    tr_txt, _ = _apw_gtrans_raw(native_txt, tr_lang, tl)
    return tr_txt or None


def _apw_translate_sync(text: str, tl: str, sl: str = 'auto', romanized: bool = True) -> str:
    clean = _apw_clean_name(text).strip()
    if not clean:
        return text
    key = (clean, sl, tl, romanized)
    if key in _apw_translate_cache:
        return _apw_translate_cache[key]

    try:
        if sl != 'auto' and romanized and clean.isascii() and sl in _APW_ROMANIZED_ITC_BY_LANG:
            tr_forced = _apw_translit_and_translate(clean, sl, tl)
            if tr_forced:
                _apw_translate_cache[key] = tr_forced
                return tr_forced

        if sl == 'auto' and romanized and clean.isascii():
            prof = _apw_detect_romanized_profile(clean)
            if prof is not None:
                p_lang, _ = prof
                tr_rom = _apw_translit_and_translate(clean, p_lang, tl)
                if tr_rom:
                    _apw_translate_cache[key] = tr_rom
                    return tr_rom

        translated, detected_src = _apw_gtrans_raw(clean, sl, tl)

        if sl == 'auto' and romanized and clean.isascii():
            c_toks = re.findall(r"[a-zA-Z0-9]+", clean.lower())
            t_toks = set(re.findall(r"[a-zA-Z0-9]+", (translated or "").lower()))
            unchanged_ratio = (sum(1 for w in c_toks if w in t_toks) / len(c_toks)) if c_toks else 1.0

            if unchanged_ratio >= 0.45 or detected_src == tl:
                if detected_src and detected_src != tl and detected_src in _APW_ROMANIZED_ITC_BY_LANG:
                    tr_det = _apw_translit_and_translate(clean, detected_src, tl)
                    if tr_det and tr_det.lower() != clean.lower():
                        translated = tr_det
                        t_toks = set(re.findall(r"[a-zA-Z0-9]+", translated.lower()))
                        unchanged_ratio = (sum(1 for w in c_toks if w in t_toks) / len(c_toks)) if c_toks else 1.0

                if unchanged_ratio >= 0.55 or translated.lower() == clean.lower():
                    scored = _apw_score_romanized_profiles(clean, exclude_lang=tl)
                    if scored:
                        _, p_lang, _ = scored[0]
                        tr2 = _apw_translit_and_translate(clean, p_lang, tl)
                        if tr2 and tr2.lower() != clean.lower():
                            translated = tr2

        result = translated or text
        _apw_translate_cache[key] = result
        return result
    except Exception:
        return text


def _apw_translate_async(text: str, callback) -> None:
    tcfg = _apw_get_translate_cfg()
    tl = tcfg["tl"]
    sl = tcfg["sl"]
    romanized = tcfg["romanized"]
    clean = _apw_clean_name(text).strip()
    if not clean:
        return
    cached = _apw_translate_cache.get((clean, sl, tl, romanized))
    if cached is not None:
        callback(cached)
        return

    def _worker():
        res = _apw_translate_sync(clean, tl, sl=sl, romanized=romanized)
        try:
            _babase.pushcall(babase.CallPartial(callback, res), from_other_thread=True)
        except Exception:
            pass

    start_new_thread(_worker, ())


def _apw_get_autogreet_players() -> Dict[str, Dict[str, str]]:
    """Return {aid_or_key: {'v2': v2_tag, 'aid': aid_str}} for auto-greeted players."""
    raw = babase.app.config.get('APW_AutoGreet_Players', None)
    if not isinstance(raw, dict):
        return {}
    out: Dict[str, Dict[str, str]] = {}
    for k, v in raw.items():
        if isinstance(v, dict):
            v2 = str(v.get("v2") or k).strip()
            aid = str(v.get("aid") or k).strip()
            out[str(k)] = {"v2": v2, "aid": aid}
        elif v:
            out[str(k)] = {"v2": str(v), "aid": str(k)}
    return out


def _apw_save_autogreet_players(players_map: Dict[str, Dict[str, str]]) -> None:
    cfg = babase.app.config
    cfg['APW_AutoGreet_Players'] = dict(players_map)
    cfg.commit()


def _apw_find_autogreet_key(aid: str, v2_tag: str, ag_map: Dict[str, Dict[str, str]]) -> Optional[str]:
    if aid and aid in ag_map:
        return aid
    if v2_tag and v2_tag in ag_map:
        return v2_tag
    v2_clean = _apw_clean_name(v2_tag).lower()
    for k, info in ag_map.items():
        if v2_tag and info.get("v2") == v2_tag:
            return k
        if aid and info.get("aid") == aid:
            return k
        if v2_clean and _apw_clean_name(info.get("v2", "")).lower() == v2_clean:
            return k
    return None


def _apw_get_autogreet_cfg() -> Dict[str, Any]:
    cfg = babase.app.config
    join_mode = str(cfg.get('APW_AutoGreet_JoinMode', 'list')).lower()
    if join_mode == 'friends':
        join_mode = 'list'
    if join_mode not in ('list', 'all', 'off'):
        join_mode = 'list'
    return {
        "enabled": bool(cfg.get('APW_AutoGreet_Enabled', True)),
        "chat_reply": bool(cfg.get('APW_AutoGreet_Chat', True)),
        "join_mode": join_mode,
        "join_msg": str(cfg.get('APW_AutoGreet_Message', 'Hey {name}, welcome!') or 'Hey {name}, welcome!'),
        "reply_msg": str(cfg.get('APW_AutoGreet_Reply', 'Hey {name}!') or 'Hey {name}!'),
        "nicks": str(cfg.get('APW_AutoGreet_Nicks', '') or ''),
    }


def _apw_format_greet_msg(template: str, disp_name: str, v2_tag: str) -> str:
    t = (template or '').strip()
    if not t:
        t = f"{random.choice(_APW_GREET_REPLIES)} {{name}}!"
    return t.replace('{name}', disp_name).replace('$name', disp_name).replace('{acc}', v2_tag).replace('$acc', v2_tag)


def _apw_get_my_account() -> str:
    try:
        if babase.app.plus is not None:
            return str(babase.app.plus.get_v1_account_display_string() or '').strip()
    except Exception:
        pass
    return ''


def _apw_send_delayed_greet(msg_text: str, acc_key: str, expected_server: str) -> None:
    try:
        if _apw_greet_state.get("server_key") != expected_server:
            return
        roster = bs.get_game_roster() or []
        if not roster:
            return
        bs.chatmessage(msg_text)
        if acc_key:
            _apw_greet_state["greeted_accounts"].add(acc_key)
        bui.screenmessage(f"Auto Greeted: {acc_key}", color=(0.45, 0.95, 0.72))
    except Exception:
        pass


def _apw_autogreet_tick() -> None:
    try:
        roster = bs.get_game_roster() or []
        msgs = bs.get_chat_messages() or []
        info = bs.get_connection_to_host_info_2()
        if isinstance(info, dict):
            sname = str(info.get('name', '') or '')
            saddr = str(info.get('address', '') or '')
        else:
            sname = str(getattr(info, 'name', '') or '') if info else ''
            saddr = str(getattr(info, 'address', '') or '') if info else ''
        server_key = f"{sname}|{saddr}" if (roster or sname) else ""

        if not roster or server_key != _apw_greet_state["server_key"]:
            if server_key != _apw_greet_state["server_key"]:
                _apw_session_chat_history.clear()
                _apw_last_bs_snapshot.clear()
            _apw_greet_state["server_key"] = server_key
            _apw_greet_state["known_accounts"].clear()
            _apw_greet_state["greeted_accounts"].clear()
            _apw_greet_state["reply_cooldown"].clear()
            _apw_greet_state["seeded"] = False
            _apw_greet_state["last_msg"] = msgs[-1] if msgs else None
            _apw_sync_session_history()
            return

        _apw_sync_session_history()
        cfg = _apw_get_autogreet_cfg()
        if not cfg["enabled"]:
            _apw_greet_state["last_msg"] = msgs[-1] if msgs else _apw_greet_state["last_msg"]
            for r in roster:
                acc = str(r.get("display_string") or "").strip()
                if acc:
                    _apw_greet_state["known_accounts"].add(acc)
            return

        my_acc = _apw_get_my_account()
        my_clean = _apw_clean_name(my_acc).lower()

        ag_players = _apw_get_autogreet_players()
        ag_updated = False

        join_mode = cfg["join_mode"]
        if join_mode in ('list', 'all'):
            greet_queue = []
            first_scan = not _apw_greet_state["seeded"]
            for r in roster:
                acc = str(r.get("display_string") or "").strip()
                if not acc:
                    continue
                cid = r.get("client_id", -1)
                aid = ""
                try:
                    aid = str(_apw_resolve_aid(client_id=cid, v2_id=acc, is_self=(cid == -1)) or "").strip()
                except Exception:
                    aid = ""

                matched_key = _apw_find_autogreet_key(aid, acc, ag_players)
                if matched_key is not None and acc and ag_players[matched_key].get("v2") != acc:
                    ag_players[matched_key]["v2"] = acc
                    ag_updated = True

                is_new = acc not in _apw_greet_state["known_accounts"]
                _apw_greet_state["known_accounts"].add(acc)

                if not is_new:
                    continue
                if acc == my_acc or _apw_clean_name(acc).lower() == my_clean:
                    continue
                if acc in muted_chat_names or acc in _apw_greet_state["greeted_accounts"]:
                    continue

                is_listed = matched_key is not None
                if first_scan:
                    if join_mode == 'list' and is_listed and len(greet_queue) < 2:
                        greet_queue.append((r, acc))
                else:
                    if join_mode == 'all' or is_listed:
                        greet_queue.append((r, acc))

            if ag_updated:
                _apw_save_autogreet_players(ag_players)

            _apw_greet_state["seeded"] = True
            for i, (r_entry, acc) in enumerate(greet_queue):
                players = r_entry.get("players") or []
                pname = ""
                if players and isinstance(players, list):
                    pname = str(players[0].get("name_full") or players[0].get("name") or "").strip()
                disp = _apw_clean_name(pname or acc) or acc
                _apw_greet_state["greeted_accounts"].add(acc)
                msg_out = _apw_format_greet_msg(cfg["join_msg"], disp, acc)
                babase.apptimer(
                    1.6 + i * 1.1 + random.uniform(0.0, 0.4),
                    babase.CallPartial(_apw_send_delayed_greet, msg_out, acc, server_key),
                )
        else:
            for r in roster:
                acc = str(r.get("display_string") or "").strip()
                if acc:
                    _apw_greet_state["known_accounts"].add(acc)
            _apw_greet_state["seeded"] = True

        if cfg["chat_reply"] and msgs:
            last_seen = _apw_greet_state["last_msg"]
            if last_seen is None:
                _apw_greet_state["last_msg"] = msgs[-1]
                return

            new_msgs = []
            if last_seen in msgs:
                idx = len(msgs) - 1 - msgs[::-1].index(last_seen)
                new_msgs = msgs[idx + 1:]
            else:
                new_msgs = msgs[-2:]
            _apw_greet_state["last_msg"] = msgs[-1]

            my_triggers = set()
            if my_clean:
                my_triggers.add(my_clean)
                first_tok = my_clean.split()[0]
                if len(first_tok) >= 3:
                    my_triggers.add(first_tok)
            for r in roster:
                acc = str(r.get("display_string") or "").strip()
                if acc == my_acc:
                    for p in (r.get("players") or []):
                        pn = _apw_clean_name(p.get("name_full") or p.get("name") or "").lower()
                        if len(pn) >= 3:
                            my_triggers.add(pn)
            for tok in cfg["nicks"].split(','):
                tk = tok.strip().lower()
                if len(tk) >= 2:
                    my_triggers.add(tk)

            now = time.monotonic()
            for raw_m in new_msgs[-3:]:
                if ':' not in raw_m:
                    continue
                sender_raw, body_raw = raw_m.split(':', 1)
                sender_clean = _apw_clean_name(sender_raw).strip(" '\"")
                sender_key = sender_clean.lower()
                if not sender_key or sender_key == my_clean:
                    continue
                if any(_apw_clean_name(m).lower() == sender_key for m in muted_chat_names):
                    continue
                if now < _apw_greet_state["reply_cooldown"].get(sender_key, 0.0):
                    continue

                body_clean = _apw_clean_name(body_raw).lower()
                if not _APW_GREET_RE.search(body_clean):
                    continue
                if not any(re.search(r'\b' + re.escape(tr) + r'\b', body_clean) for tr in my_triggers):
                    continue

                _apw_greet_state["reply_cooldown"][sender_key] = now + 15.0
                reply_out = _apw_format_greet_msg(cfg["reply_msg"], sender_clean, sender_clean)
                babase.apptimer(
                    1.2 + random.uniform(0.1, 0.6),
                    babase.CallPartial(_apw_send_delayed_greet, reply_out, sender_clean, server_key),
                )
    except Exception:
        pass


_APW_TAG_STYLES = [
    {
        "id": "anim_obsidian", "name": "Obsidian Mist", "anim": True,
        "glow": (0.56, 0.64, 0.78), "glow_b": (0.26, 0.30, 0.40),
        "fill": (0.04, 0.05, 0.08), "text": (0.94, 0.96, 1.00),
    },
    {
        "id": "anim_crimson", "name": "Crimson Velvet", "anim": True,
        "glow": (0.76, 0.16, 0.24), "glow_b": (0.40, 0.06, 0.12),
        "fill": (0.20, 0.03, 0.06), "text": (0.98, 0.93, 0.94),
    },
    {
        "id": "anim_cobalt", "name": "Midnight Cobalt", "anim": True,
        "glow": (0.28, 0.50, 0.86), "glow_b": (0.14, 0.24, 0.54),
        "fill": (0.04, 0.08, 0.22), "text": (0.94, 0.97, 1.00),
    },
    {
        "id": "anim_amethyst", "name": "Amethyst Dusk", "anim": True,
        "glow": (0.62, 0.36, 0.84), "glow_b": (0.34, 0.16, 0.54),
        "fill": (0.14, 0.05, 0.22), "text": (0.96, 0.94, 1.00),
    },
    {
        "id": "anim_abyss", "name": "Abyssal Slate", "anim": True,
        "glow": (0.28, 0.64, 0.78), "glow_b": (0.12, 0.34, 0.48),
        "fill": (0.03, 0.12, 0.19), "text": (0.93, 0.97, 1.00),
    },
    {
        "id": "anim_rose", "name": "Smoked Rose", "anim": True,
        "glow": (0.78, 0.36, 0.56), "glow_b": (0.44, 0.16, 0.30),
        "fill": (0.20, 0.05, 0.13), "text": (0.98, 0.94, 0.97),
    },
    {
        "id": "anim_ash", "name": "Ash Ember", "anim": True,
        "glow": (0.74, 0.34, 0.24), "glow_b": (0.34, 0.28, 0.34),
        "fill": (0.12, 0.06, 0.07), "text": (0.97, 0.94, 0.94),
    },
    {
        "id": "anim_eclipse", "name": "Eclipse Drift", "anim": True,
        "glow": (0.48, 0.40, 0.76), "glow_b": (0.64, 0.24, 0.44),
        "fill": (0.05, 0.05, 0.10), "text": (0.95, 0.96, 1.00),
    },
    {
        "id": "plain", "name": "Plain (No Sticker)", "anim": False,
        "glow": (0.0, 0.0, 0.0), "glow_b": (0.0, 0.0, 0.0),
        "fill": (0.0, 0.0, 0.0), "text": (0.95, 0.97, 1.00),
    },
]
_APW_TAG_STYLE_MAP = {s["id"]: s for s in _APW_TAG_STYLES}


def _apw_get_tag_style() -> str:
    val = str(babase.app.config.get('APW_Tag_Style', 'anim_obsidian') or 'anim_obsidian')
    return val if val in _APW_TAG_STYLE_MAP else 'anim_obsidian'


def _apw_set_tag_style(style_id: str) -> None:
    if style_id not in _APW_TAG_STYLE_MAP:
        return
    babase.app.config['APW_Tag_Style'] = style_id
    babase.app.config.commit()


def _apw_get_tag_anim_mode() -> str:
    val = str(babase.app.config.get('APW_Tag_Anim_Mode', 'wave') or 'wave').strip().lower()
    return val if val in ('sync', 'wave') else 'wave'


def _apw_set_tag_anim_mode(mode: str) -> None:
    if mode not in ('sync', 'wave'):
        return
    babase.app.config['APW_Tag_Anim_Mode'] = mode
    babase.app.config.commit()


def _apw_eval_anim_rim(style_id: str, t_now: float, offset: float = 0.0,
                       anim_mode: Optional[str] = None):
    mode = anim_mode if anim_mode is not None else _apw_get_tag_anim_mode()
    eff_offset = 0.0 if mode == 'sync' else float(offset)
    phase = t_now * 2.4 - eff_offset * 0.85
    if style_id == "anim_eclipse":
        # Smooth moody cycle avoiding bright green/yellow (violet -> cobalt -> rose -> crimson)
        mix = 0.5 + 0.5 * math.sin(t_now * 0.85 - eff_offset * 0.60)
        h = (0.58 + 0.38 * mix) % 1.0
        r, g, b = colorsys.hsv_to_rgb(h, 0.58, 0.72)
        return (r, g, b), 0.66 + 0.20 * math.sin(phase)
    spec = _APW_TAG_STYLE_MAP.get(style_id, _APW_TAG_STYLES[0])
    ca = spec["glow"]
    cb = spec.get("glow_b", ca)
    mix = 0.5 + 0.5 * math.sin(phase)
    col = (
        cb[0] + (ca[0] - cb[0]) * mix,
        cb[1] + (ca[1] - cb[1]) * mix,
        cb[2] + (ca[2] - cb[2]) * mix,
    )
    return col, 0.64 + 0.22 * mix


def _apw_draw_player_pill(parent, bx: float, by: float, cell_w: float, row_h: float,
                          disp: str, style_id: str, is_host: bool = False,
                          t_scale: float = 0.52, draw_controller=None,
                          anim_list: Optional[list] = None, anim_idx: int = 0,
                          text_color: Optional[tuple] = None):
    """Draw a crisp transparent rounded-corner rectangle with animated outer glow & player tag."""
    spec = _APW_TAG_STYLE_MAP.get(style_id, _APW_TAG_STYLES[0])
    try:
        raw_tw = float(bui.get_string_width(disp, suppress_warning=True)) * t_scale
    except Exception:
        raw_tw = len(disp) * 7.2

    created = []
    if spec["id"] == "plain":
        nw = bui.textwidget(
            parent=parent,
            position=(bx, by),
            size=(max(16, cell_w - 4), row_h),
            h_align='center', v_align='center',
            text=babase.Lstr(value=disp),
            scale=t_scale,
            color=text_color if text_color is not None else spec["text"],
            maxwidth=max(20, cell_w - 8),
            shadow=0.45, flatness=0.0,
            draw_controller=draw_controller)
        created.append(nw)
        return created, nw

    pill_w = min(max(60.0, cell_w - 4.0), max(60.0, raw_tw + 24.0))
    pill_h = max(18.0, row_h - 1.0)
    pill_x = bx + (cell_w - 4.0 - pill_w) * 0.5
    pill_y = by + (row_h - pill_h) * 0.5

    if spec["anim"]:
        glow_col, glow_op = _apw_eval_anim_rim(spec["id"], time.monotonic(), offset=float(anim_idx))
    else:
        glow_col, glow_op = spec["glow"], 0.85

    # 1. Soft outer ambient halo glow (behind crisp rounded rectangle)
    halo_w = bui.imagewidget(
        parent=parent,
        position=(pill_x - 3.5, pill_y - 3.0),
        size=(pill_w + 7.0, pill_h + 6.0),
        texture=bui.gettexture('softRect'),
        opacity=min(0.42, glow_op * 0.38),
        color=glow_col,
        draw_controller=draw_controller)
    created.append(halo_w)

    # 2. Crisp translucent rounded-corner interior tint using sharp 'white' rects
    fill_op = 0.42
    for fx, fy, fw, fh in (
        (pill_x + 1.0, pill_y + 2.0, pill_w - 2.0, pill_h - 4.0),
        (pill_x + 2.0, pill_y + pill_h - 2.0, pill_w - 4.0, 1.0),
        (pill_x + 2.0, pill_y + 1.0, pill_w - 4.0, 1.0),
    ):
        if fw > 0 and fh > 0:
            fw_w = bui.imagewidget(
                parent=parent,
                position=(fx, fy), size=(fw, fh),
                texture=bui.gettexture('white'),
                opacity=fill_op, color=spec["fill"],
                draw_controller=draw_controller)
            created.append(fw_w)

    # 3. Crisp glowing rounded-corner border lines (top, bottom, left, right + 4 corner chamfer dots)
    t = 1.3
    border_parts = []
    edge_specs = [
        (pill_x + 2.0, pill_y + pill_h - t, pill_w - 4.0, t),
        (pill_x + 2.0, pill_y, pill_w - 4.0, t),
        (pill_x, pill_y + 2.0, t, pill_h - 4.0),
        (pill_x + pill_w - t, pill_y + 2.0, t, pill_h - 4.0),
        (pill_x + 1.0, pill_y + 1.0, t, t),
        (pill_x + pill_w - 2.3, pill_y + 1.0, t, t),
        (pill_x + 1.0, pill_y + pill_h - 2.3, t, t),
        (pill_x + pill_w - 2.3, pill_y + pill_h - 2.3, t, t),
    ]
    for ex, ey, ew, eh in edge_specs:
        if ew > 0 and eh > 0:
            ew_w = bui.imagewidget(
                parent=parent,
                position=(ex, ey), size=(ew, eh),
                texture=bui.gettexture('white'),
                opacity=glow_op, color=glow_col,
                draw_controller=draw_controller)
            border_parts.append(ew_w)
            created.append(ew_w)

    txt_col = spec["text"]
    nw = bui.textwidget(
        parent=parent,
        position=(pill_x + 2.0, pill_y),
        size=(max(16.0, pill_w - 4.0), pill_h),
        h_align='center', v_align='center',
        text=babase.Lstr(value=disp),
        scale=t_scale,
        color=txt_col,
        maxwidth=max(20.0, pill_w - 8.0),
        shadow=0.35, flatness=1.0,
        draw_controller=draw_controller)
    created.append(nw)
    if spec["anim"] and anim_list is not None:
        anim_list.append((halo_w, border_parts, spec["id"], anim_idx))
    return created, nw


_apw_history_active: Dict[str, Any] = {
    "key": "",
    "entry_id": "",
    "started_mono": 0.0,
    "last_flush_mono": 0.0,
}


def _apw_history_path() -> str:
    try:
        os.makedirs(RecordFilesDir, exist_ok=True)
    except Exception:
        pass
    return os.path.join(RecordFilesDir, "ServerHistory.json")


def _apw_load_server_history() -> List[Dict[str, Any]]:
    p = _apw_history_path()
    try:
        if os.path.isfile(p):
            with open(p, 'r', encoding='utf-8') as f:
                data = json.loads(f.read() or '[]')
            if isinstance(data, list):
                return [x for x in data if isinstance(x, dict)]
    except Exception:
        pass
    return []


def _apw_save_server_history(items: List[Dict[str, Any]]) -> None:
    try:
        with open(_apw_history_path(), 'w', encoding='utf-8') as f:
            f.write(json.dumps(items[:120], ensure_ascii=False, indent=2))
    except Exception:
        pass


def _apw_fmt_duration(sec: int) -> str:
    sec = max(0, int(sec))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h}h {m}m"
    if m > 0:
        return f"{m}m {s:02d}s"
    return f"{s}s"


def _apw_server_history_tick() -> None:
    try:
        info = bs.get_connection_to_host_info_2()
        sname = ""
        if isinstance(info, dict):
            sname = str(info.get("name") or "").strip()
        elif info is not None:
            sname = str(getattr(info, "name", "") or "").strip()
        roster = bs.get_game_roster() or []
        has_conn = bool(sname or (len(roster) > 0 and any(r.get('client_id', -1) != -1 for r in roster)))
        now_m = time.monotonic()

        if not has_conn:
            if _apw_history_active["key"]:
                dur = int(max(1, now_m - _apw_history_active["started_mono"]))
                items = _apw_load_server_history()
                for it in items:
                    if it.get("id") == _apw_history_active["entry_id"]:
                        it["duration_sec"] = dur
                        it["active"] = False
                        break
                _apw_save_server_history(items)
                _apw_history_active["key"] = ""
                _apw_history_active["entry_id"] = ""
                _apw_history_active["started_mono"] = 0.0
            return

        disp_name = sname or "BombSquad Party"
        cur_ip = str(ip_add or "").strip()
        try:
            cur_port = int(p_port or 43210)
        except Exception:
            cur_port = 43210
        key = f"{disp_name}|{cur_ip}|{cur_port}"

        if key != _apw_history_active["key"]:
            items = _apw_load_server_history()
            if _apw_history_active["key"]:
                prev_dur = int(max(1, now_m - _apw_history_active["started_mono"]))
                for it in items:
                    if it.get("id") == _apw_history_active["entry_id"]:
                        it["duration_sec"] = prev_dur
                        it["active"] = False
            for it in items:
                it["active"] = False
            eid = f"{int(time.time() * 1000)}_{random.randint(100, 999)}"
            new_rec = {
                "id": eid,
                "name": disp_name,
                "ip": cur_ip,
                "port": cur_port,
                "joined_at": time.strftime("%d %b %Y, %I:%M %p"),
                "joined_ts": time.time(),
                "duration_sec": 0,
                "active": True,
            }
            items.insert(0, new_rec)
            _apw_save_server_history(items)
            _apw_history_active["key"] = key
            _apw_history_active["entry_id"] = eid
            _apw_history_active["started_mono"] = now_m
            _apw_history_active["last_flush_mono"] = now_m
        else:
            if (now_m - _apw_history_active["last_flush_mono"]) >= 8.0:
                dur = int(max(1, now_m - _apw_history_active["started_mono"]))
                items = _apw_load_server_history()
                for it in items:
                    if it.get("id") == _apw_history_active["entry_id"]:
                        it["duration_sec"] = dur
                        it["active"] = True
                        break
                _apw_save_server_history(items)
                _apw_history_active["last_flush_mono"] = now_m
    except Exception:
        pass


def _apw_bg_daemon_tick() -> None:
    _apw_autogreet_tick()
    _apw_chatlog_tick()
    _apw_server_history_tick()


class AlphaPopupMenu:
    def __init__(self, position=(0.0, 0.0), choices=None, choices_display=None, current_choice='', delegate=None, scale=None):
        uiscale = bui.app.ui_v1.uiscale
        if scale is None:
            scale = _get_popup_window_scale()

        choices = choices or []
        choices_display = choices_display or []
        self._delegate_ref = weakref.ref(delegate) if delegate is not None else None
        is_clay = (_apw_get_ui_style() == 'clay')

        item_h   = 42
        visible  = 4
        pad      = 10 if is_clay else 8

        eval_labels = [
            disp.evaluate() if isinstance(disp, babase.Lstr) else str(disp if disp else ch)
            for ch, disp in zip(choices, choices_display)
        ]
        max_lbl_w = 0.0
        for lbl in eval_labels:
            try:
                w_px = float(bui.get_string_width(lbl, suppress_warning=True)) * 0.72 if lbl.isascii() else len(lbl) * 10.5
            except Exception:
                w_px = len(lbl) * 10.5
            if w_px > max_lbl_w:
                max_lbl_w = w_px

        c_width  = min(440, max(280, int(max_lbl_w) + 64))
        list_h   = min(len(choices), visible) * item_h
        c_height = list_h + pad * 2

        base_col, _, _ol = _apw_get_theme_colors()

        def _make_cb(ch, c_ref):
            def _cb():
                try:
                    bui.containerwidget(edit=c_ref, transition='out_scale')
                except Exception:
                    pass
                dlg = self._delegate_ref() if self._delegate_ref is not None else None
                if dlg is not None:
                    dlg.popup_menu_selected_choice(self, ch)
            return _cb

        if is_clay:
            cr, cg, cb_v = base_col
            clay_bg = (max(0.18, cr * 0.72), max(0.22, cg * 0.72), max(0.20, cb_v * 0.72))
            self.root_widget = cnt = bui.containerwidget(
                scale=scale, size=(c_width, c_height), transition='in_scale',
                color=clay_bg, parent=bui.get_special_widget('overlay_stack'))

            if len(choices) <= visible:
                content_parent = bui.containerwidget(
                    parent=cnt, size=(c_width - 14, list_h),
                    position=(7, pad), background=False)
                col = bui.columnwidget(parent=content_parent, border=0, margin=0)
            else:
                scroll = bui.scrollwidget(
                    parent=cnt, size=(c_width - 14, list_h),
                    position=(7, pad), color=clay_bg, highlight=False,
                    border_opacity=0.45, simple_culling_v=10)
                col = bui.columnwidget(parent=scroll, border=0, margin=0)

            for ch, label in zip(choices, eval_labels):
                is_curr = (ch == current_choice)
                row = bui.containerwidget(parent=col, size=(c_width - 20, item_h), background=False)
                btn_col = (min(1.0, cr * 0.95 + 0.15), min(1.0, cg * 0.95 + 0.22), min(1.0, cb_v * 0.95 + 0.12)) if is_curr else (cr * 0.65 + 0.08, cg * 0.65 + 0.10, cb_v * 0.65 + 0.12)
                bui.buttonwidget(
                    parent=row,
                    position=(2, 3),
                    size=(c_width - 24, item_h - 6),
                    button_type='square',
                    label=babase.Lstr(value=label),
                    text_scale=0.80,
                    color=btn_col,
                    textcolor=(1.0, 0.96, 0.45) if is_curr else (0.95, 0.98, 1.0),
                    autoselect=True,
                    extra_touch_border_scale=0.35,
                    on_activate_call=_make_cb(ch, cnt))

            bui.containerwidget(edit=cnt, on_outside_click_call=babase.CallPartial(bui.containerwidget, edit=cnt, transition='out_scale'))
            return

        self.root_widget = cnt = bui.containerwidget(
            scale=scale, size=(0, 0), transition='in_scale',
            background=False,
            color=(0, 0, 0), parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(
            parent=cnt,
            x=-c_width * 0.5, y=-c_height * 0.5,
            w=c_width, h=c_height,
            color=(0.05, 0.07, 0.11), opacity=0.95)

        _draw_border(
            parent=cnt,
            x=-c_width * 0.5, y=-c_height * 0.5,
            w=c_width, h=c_height,
            color=_ol, opacity=0.80, thickness=1.5)

        if len(choices) <= visible:
            content_parent = bui.containerwidget(
                parent=cnt, size=(c_width - 8, list_h),
                position=(4 - c_width * 0.5, pad - c_height * 0.5),
                background=False)
            col = bui.columnwidget(parent=content_parent, border=0, margin=0)
        else:
            scroll = bui.scrollwidget(
                parent=cnt, size=(c_width - 8, list_h),
                position=(4 - c_width * 0.5, pad - c_height * 0.5),
                color=(0, 0, 0), highlight=False, border_opacity=0.0, simple_culling_v=10)
            col = bui.columnwidget(parent=scroll, border=0, margin=0)

        for ch, label in zip(choices, eval_labels):
            is_curr = (ch == current_choice)
            row = bui.containerwidget(parent=col, size=(c_width - 14, item_h), background=False)
            hit = bui.buttonwidget(
                parent=row, position=(0, 2), size=(c_width - 14, item_h - 4),
                texture=bui.gettexture('empty'), label='', color=(1, 1, 1),
                autoselect=True, extra_touch_border_scale=0.35,
                on_activate_call=_make_cb(ch, cnt))
            bui.imagewidget(
                parent=row, size=(c_width - 14, item_h - 4), position=(0, 2),
                texture=bui.gettexture('softRect'),
                opacity=0.38 if is_curr else 0.16,
                color=(0.20, 0.45, 0.70) if is_curr else (0.10, 0.13, 0.18),
                draw_controller=hit)
            bui.textwidget(
                parent=row, size=(c_width - 14, item_h - 4), position=(0, 2),
                text=babase.Lstr(value=label), scale=0.70, maxwidth=c_width - 28,
                color=(1.0, 0.95, 0.4) if is_curr else (0.92, 0.96, 1.0),
                h_align='center', v_align='center',
                draw_controller=hit)

        bui.containerwidget(edit=cnt, on_outside_click_call=babase.CallPartial(bui.containerwidget, edit=cnt, transition='out_scale'))


class AlphaPartyWindow(bui.Window):
    def __init__(self, *, origin: Sequence[float] = (0, 0)):
        global _apw_active_window_ref
        self._uiopenstate = bui.UIOpenState('classicparty')
        self._r = 'partyWindow'
        self.msg_user_selected = ''
        self._popup_type: Optional[str] = None
        self._popup_party_member_client_id: Optional[int] = None
        self._popup_party_member_is_host: Optional[bool] = None
        self._complaint_cnt = None
        self._ui_style = _apw_get_ui_style()
        self._origin_ref = origin

        self._bg_color = babase.app.config.get("PartyWindow_Main_Color", (0.25, 0.45, 0.35))
        if not isinstance(self._bg_color, (list, tuple)) or len(self._bg_color) != 3:
            self._bg_color = (0.25, 0.45, 0.35)

        self._outline_color = _apw_compute_outline_color(self._bg_color)
        self._header_players_box_bg: Optional[bui.Widget] = None
        self._header_players_box_borders: List[bui.Widget] = []
        self._header_players_widgets: List[bui.Widget] = []
        self._header_players_rows: int = -1
        self._header_name_mode: str = babase.app.config.get('APW_Header_Name_Mode', 'profile')
        self._header_refresh_gb: Optional[Any] = None
        self._update_banner_widgets: List[Any] = []
        self._update_banner_borders: List[Any] = []
        self._clay_side_buttons: List[Any] = []
        self._clay_nav_chunk: Optional[bui.Widget] = None
        self._sorry_button_clay: Optional[bui.Widget] = None
        self._sorry_button_gb: Optional[GlassButton] = None
        self._emoji_popup_clay_btn: Optional[bui.Widget] = None
        self._emoji_popup_btn: Optional[GlassButton] = None
        self._chat_auto_trans_clay_btn: Optional[bui.Widget] = None
        self._chat_auto_trans_gb: Optional[GlassButton] = None
        self._quick_button_clay: Optional[bui.Widget] = None
        self._quick_button: Optional[GlassButton] = None
        self._send_button_clay: Optional[bui.Widget] = None
        self._send_button: Optional[GlassButton] = None
        self._saved_servers_refresh_fn = None

        self.active_tab = "chat"
        self.ping_widget = None
        _babase.ping_widget = None

        self._chat_texts: List[bui.Widget] = []
        self._chat_texts_haxx: List[bui.Widget] = []
        self._chat_items: List[Dict[str, Any]] = []
        self._selected_chat_idx: int = -1
        self._chat_empty_holder: Optional[bui.Widget] = None
        self._chat_bottom_spacer: Optional[bui.Widget] = None
        self._opened_scrolled: bool = False
        self._roster_widgets: List[bui.Widget] = []
        self._roster: Optional[List[Dict[str, Any]]] = None
        self._chat_nav_widgets: List[Any] = []
        self._anim_widgets: List[Any] = []
        self._anim_bars: List[Any] = []
        self._anim_track_borders: List[Any] = []
        self._anim_timer = None
        self._tag_anim_targets: List[Any] = []
        self._tag_anim_timer: Optional[Any] = None
        self._chat_nav_label: Optional[bui.Widget] = None
        self._inp_y: float = 26.0
        self._inp_h: float = 28.0
        self._user_scrolled_up: bool = False
        self._unread_msg_count: int = 0
        self._unread_hl_count: int = 0
        self._unread_hl_target: Optional[Dict[str, Any]] = None
        self._hl_pop_epoch: int = 0
        self._scroll_notif_widgets: Dict[str, Any] = {}
        self._notif_layout: Dict[str, Any] = {}
        self._nb_anim_prog: float = 0.0
        self._nb_anim_target: float = 0.0
        self._nb_anim_timer: Optional[Any] = None

        if self._ui_style == 'clay':
            self._build_clay_ui(origin)
        else:
            self._build_glass_ui(origin)

        self._refresh_sorry_btn()

        _apw_active_window_ref = weakref.ref(self)
        try:
            if getattr(babase.app, 'classic', None) is not None and hasattr(babase.app.classic, 'party_window'):
                babase.app.classic.party_window = weakref.ref(self)
        except Exception:
            pass
        self._refresh_header_players(force=True)

        msgs = _apw_sync_session_history()
        visible_msgs = [m for m in msgs if not self._is_msg_muted(m)]
        if visible_msgs:
            for msg in visible_msgs[-50:]:
                self._add_msg(msg, ignore_mute=True)
        else:
            self._render_empty_chat_banner()
        self._synced_chat_total = _apw_session_total_count

        self._scroll_to_bottom()
        babase.apptimer(0.05, babase.WeakCallStrict(self._maybe_scroll_to_bottom_init))
        babase.apptimer(0.15, babase.WeakCallStrict(self._maybe_scroll_to_bottom_init))
        babase.apptimer(0.35, babase.WeakCallStrict(self._maybe_scroll_to_bottom_init))
        babase.apptimer(0.60, babase.WeakCallStrict(self._maybe_scroll_to_bottom_init))

        self._update_timer = babase.AppTimer(1.0, babase.WeakCallStrict(self._update), repeat=True)
        self._ping_hint_timer = babase.AppTimer(0.15, babase.WeakCallStrict(self._refresh_input_ping_hint), repeat=True)
        self._update()

    def _reopen_window(self) -> None:
        origin = getattr(self, '_origin_ref', (0, 0))
        self.close()

        def _reopen():
            try:
                AlphaPartyWindow(origin=origin)
            except Exception:
                pass

        babase.apptimer(0.05, _reopen)

    def _toggle_ui_style(self) -> None:
        nxt = 'glass' if self._ui_style == 'clay' else 'clay'
        babase.app.config['APW_UI_Style'] = nxt
        babase.app.config.commit()
        self._reopen_window()
        bui.screenmessage(
            f"Switched to {'Clay (Classic)' if nxt == 'clay' else 'Glass (Modern)'} UI",
            color=(0.45, 1.0, 0.70))

    def _build_clay_ui(self, origin: Sequence[float] = (0, 0)) -> None:
        uiscale = bui.app.ui_v1.uiscale
        k = self._ui_k = _apw_get_ui_element_scale()
        _W, _H, win_scale, win_offset = _apw_get_window_geometry(uiscale)
        self._width = _W
        self._height = _H

        bui.Window.__init__(self, root_widget=bui.containerwidget(
            size=(_W, _H),
            transition='in_scale',
            color=self._bg_color,
            parent=bui.get_special_widget('overlay_stack'),
            on_outside_click_call=self.close_with_sound,
            scale_origin_stack_offset=origin,
            scale=win_scale,
            stack_offset=win_offset))

        r, g, b = self._bg_color
        btn_tint = (max(0.15, r * 0.85), max(0.18, g * 0.85), max(0.18, b * 0.85))
        t_on = _apw_get_translate_cfg()["enabled"]

        # Slim interior safe inset inside BombSquad Clay rocky frame; scroll uses full interior width
        PAD_X = round(26 * k)
        top_btn_h = round(30 * k)
        close_w = round(34 * k)
        gear_w = round(34 * k)
        sorry_w = round(48 * k)
        srv_w = round(30 * k)
        hgap = round(8 * k)

        self._left_x = PAD_X
        self._right_x = _W - PAD_X
        self._content_w = _W - PAD_X * 2
        self._scroll_width = self._content_w
        top_y = _H - round(20 + top_btn_h)
        self._header_y = top_y - 4
        self._base_tab_y = top_y - 4

        self._close_button = bui.buttonwidget(
            parent=self._root_widget,
            position=(PAD_X, top_y),
            size=(close_w, top_btn_h),
            button_type='square',
            label='✕',
            text_scale=0.72 * k,
            color=(0.72, 0.24, 0.24),
            textcolor=(1.0, 0.95, 0.95),
            autoselect=True,
            extra_touch_border_scale=0.45,
            on_activate_call=self.close)
        self._cancel_button = bui.buttonwidget(
            parent=self._root_widget,
            position=(-9000, -9000),
            size=(1, 1),
            label='',
            on_activate_call=self.close)
        bui.containerwidget(edit=self._root_widget, cancel_button=self._cancel_button)

        gear_x = _W - PAD_X - gear_w
        sorry_x = gear_x - hgap - sorry_w
        srv_x = sorry_x - hgap - srv_w
        self._header_max_w = max(110, srv_x - (PAD_X + close_w + round(8 * k)))

        srv_btn = bui.buttonwidget(
            parent=self._root_widget,
            position=(srv_x, top_y),
            size=(srv_w, top_btn_h),
            button_type='square',
            label='★',
            text_scale=0.80 * k,
            color=(0.65, 0.48, 0.14),
            textcolor=(1.0, 0.92, 0.35),
            autoselect=True,
            extra_touch_border_scale=0.4,
            on_activate_call=self._open_saved_servers_window)

        self._sorry_button_clay = bui.buttonwidget(
            parent=self._root_widget,
            position=(sorry_x, top_y),
            size=(sorry_w, top_btn_h),
            button_type='square',
            label='Sorry!',
            text_scale=0.54 * k,
            color=(0.55, 0.38, 0.20),
            textcolor=(1.0, 0.92, 0.72),
            autoselect=True,
            extra_touch_border_scale=0.4,
            on_activate_call=self._on_sorry_press)

        self._menu_button = bui.buttonwidget(
            parent=self._root_widget,
            position=(gear_x, top_y),
            size=(gear_w, top_btn_h),
            button_type='square',
            label='⚙',
            text_scale=0.72 * k,
            color=btn_tint,
            textcolor=(0.92, 0.98, 0.92),
            autoselect=True,
            extra_touch_border_scale=0.45,
            on_activate_call=self._on_menu_button_press)

        info = bs.get_connection_to_host_info_2()
        title = info.get("name", "Party") if isinstance(info, dict) else (getattr(info, "name", "Party") if info else "Party")
        title_cx = (PAD_X + close_w + 2 + srv_x) * 0.5
        self._title_text = bui.textwidget(
            parent=self._root_widget,
            scale=0.82 * k,
            color=(0.96, 1.0, 0.68),
            text=title,
            size=(0, 0),
            position=(title_cx, top_y + top_btn_h * 0.5),
            selectable=False,
            maxwidth=self._header_max_w,
            h_align='center', v_align='center')

        # Uniform bottom input bar inside rocky bezel scaled proportionally with k
        INP_Y = 26
        BTN_H = round(28 * k)
        self._inp_y = float(INP_Y)
        self._inp_h = float(BTN_H)
        TF_H = round(26 * k)
        QUICK_W = round(52 * k)
        ICON_BTN_W = round(36 * k)
        SEND_W = round(54 * k)
        GAP = round(6 * k)

        # Sculpted clay dock chunk behind bigger ▲ / ▼ attached outside left border next to Quick
        nav_s = round(30 * k)
        nav_gap = round(5 * k)
        chunk_px = round(8 * k)
        chunk_py = round(6 * k)
        self._clay_nav_chunk = bui.containerwidget(
            parent=self._root_widget,
            position=(-round(24 * k), INP_Y - round(10 * k)),
            size=(nav_s + round(20 * k), nav_s * 2 + nav_gap + chunk_py * 2 + 1),
            background=True,
            color=self._bg_color)
        up_b = bui.buttonwidget(
            parent=self._clay_nav_chunk, position=(chunk_px, chunk_py + nav_s + nav_gap), size=(nav_s, nav_s),
            button_type='square', label='▲', text_scale=0.54 * k,
            color=btn_tint, textcolor=(0.82, 0.96, 1.0),
            autoselect=False, extra_touch_border_scale=0.25,
            on_activate_call=babase.CallPartial(self._nav_chat_msg, -1))
        dn_b = bui.buttonwidget(
            parent=self._clay_nav_chunk, position=(chunk_px, chunk_py), size=(nav_s, nav_s),
            button_type='square', label='▼', text_scale=0.54 * k,
            color=btn_tint, textcolor=(0.82, 0.96, 1.0),
            autoselect=False, extra_touch_border_scale=0.25,
            on_activate_call=babase.CallPartial(self._nav_chat_msg, 1))

        x_cur = PAD_X
        self._quick_button_clay = bui.buttonwidget(
            parent=self._root_widget,
            position=(x_cur, INP_Y),
            size=(QUICK_W, BTN_H),
            button_type='square',
            label='Quick',
            text_scale=0.60 * k,
            color=btn_tint,
            textcolor=(0.92, 0.96, 1.0),
            autoselect=True,
            extra_touch_border_scale=0.4,
            on_activate_call=self._on_quick_button_click)
        x_cur += QUICK_W + GAP

        _q_icon_cfg = babase.app.config.get('APW_Quick_Emojis')
        _q_icon = _q_icon_cfg[0] if (isinstance(_q_icon_cfg, list) and _q_icon_cfg) else '\ue048'
        self._emoji_popup_clay_btn = bui.buttonwidget(
            parent=self._root_widget,
            position=(x_cur, INP_Y),
            size=(ICON_BTN_W, BTN_H),
            button_type='square',
            label=_q_icon,
            text_scale=get_emoji_scale(_q_icon) * 0.94 * k,
            color=btn_tint,
            textcolor=(1.0, 0.92, 0.55),
            autoselect=True,
            extra_touch_border_scale=0.4,
            on_activate_call=self._open_emoji_insert_popup)
        x_cur += ICON_BTN_W + GAP

        # Extra 4px clearance before _text_field so its outer focus bezel never touches Emoji
        field_x = x_cur + 4
        send_x = _W - PAD_X - SEND_W
        field_box_w = send_x - 8 - field_x
        cs = 0.65 * k
        eff_tf_w = field_box_w / cs
        eff_tf_h = TF_H / cs

        self._text_field = bui.textwidget(
            parent=self._root_widget,
            editable=True,
            size=(eff_tf_w, eff_tf_h),
            position=(field_x, INP_Y + 1),
            text=draft_chat_text,
            maxwidth=eff_tf_w * 0.92,
            shadow=0.3,
            flatness=1.0,
            description=babase.Lstr(resource=self._r + '.chatMessageText'),
            autoselect=True,
            v_align='center',
            corner_scale=cs)

        self._empty_ping_hint = bui.textwidget(
            parent=self._root_widget,
            size=(0, 0),
            position=(field_x + field_box_w * 0.5, INP_Y + BTN_H * 0.5),
            h_align='center', v_align='center',
            scale=0.50 * k,
            selectable=False,
            flatness=1.0,
            shadow=0.2,
            color=(0.55, 0.95, 0.72),
            maxwidth=field_box_w - 20,
            text=f"{current_ping:.2f}ms" if not draft_chat_text else "")

        self._send_button_clay = bui.buttonwidget(
            parent=self._root_widget,
            position=(send_x, INP_Y),
            size=(SEND_W, BTN_H),
            button_type='square',
            label='Send',
            text_scale=0.60 * k,
            color=(0.20, 0.56, 0.30),
            textcolor=(0.92, 1.0, 0.92),
            autoselect=True,
            extra_touch_border_scale=0.45,
            on_activate_call=self._send_chat_message)

        # Dock 👥, 🌐, Copy, Reply OUTSIDE right border, joined flush into the rocky outer rim
        rx_out = _W - round(10 * k)
        s_bw = round(38 * k)
        base_bh = 28 if uiscale is babase.UIScale.SMALL else (34 if uiscale is babase.UIScale.MEDIUM else 38)
        s_bh = round(base_bh * k)
        s_gap = round((6 if uiscale is babase.UIScale.SMALL else 8) * k)
        s_y0 = INP_Y + BTN_H + round(6 * k)

        def _ry(slot_from_bottom: int) -> float:
            return s_y0 + slot_from_bottom * (s_bh + s_gap)

        tools_y = _ry(3)
        tools_btn = bui.buttonwidget(
            parent=self._root_widget,
            position=(rx_out, tools_y),
            size=(s_bw, s_bh),
            button_type='square',
            label='',
            color=btn_tint,
            autoselect=False,
            extra_touch_border_scale=0.30,
            on_activate_call=babase.CallPartial(self._open_player_lists_window, "online"))
        tools_ico_s = round(20 * k)
        tools_ico = bui.imagewidget(
            parent=self._root_widget,
            position=(rx_out + (s_bw - tools_ico_s) * 0.5, tools_y + (s_bh - tools_ico_s) * 0.5),
            size=(tools_ico_s, tools_ico_s),
            texture=bui.gettexture('usersButton'),
            color=(1.0, 1.0, 1.0),
            draw_controller=tools_btn)

        tr_b = bui.buttonwidget(
            parent=self._root_widget, position=(rx_out, _ry(2)), size=(s_bw, s_bh),
            button_type='square', label='🌐', text_scale=0.58 * k,
            color=(0.18, 0.58, 0.34) if t_on else btn_tint,
            textcolor=(0.85, 1.0, 0.88) if t_on else (0.85, 0.90, 0.96),
            autoselect=False, extra_touch_border_scale=0.30,
            on_activate_call=self._toggle_whole_chat_translate)
        cp_b = bui.buttonwidget(
            parent=self._root_widget, position=(rx_out, _ry(1)), size=(s_bw, s_bh),
            button_type='square', label='Copy', text_scale=0.44 * k,
            color=btn_tint, textcolor=(0.90, 0.96, 1.0),
            autoselect=False, extra_touch_border_scale=0.30,
            on_activate_call=self._copy_selected_chat_msg)
        rp_b = bui.buttonwidget(
            parent=self._root_widget, position=(rx_out, _ry(0)), size=(s_bw, s_bh),
            button_type='square', label='Reply', text_scale=0.44 * k,
            color=(0.20, 0.50, 0.32), textcolor=(0.90, 1.0, 0.92),
            autoselect=False, extra_touch_border_scale=0.30,
            on_activate_call=self._reply_selected_chat_msg)

        self._full_scroll_bottom = INP_Y + BTN_H + 8
        self._chat_nav_scroll_bottom = self._full_scroll_bottom
        self._scroll_top = top_y - 6

        # History button outside right border & Rejoin button shifted downward on left border
        hist_y = self._scroll_top - s_bh - round(12 * k)
        hist_b = bui.buttonwidget(
            parent=self._root_widget, position=(rx_out, hist_y), size=(s_bw, s_bh),
            button_type='square', label='🕒', text_scale=0.60 * k,
            color=(0.24, 0.30, 0.48), textcolor=(0.92, 0.96, 1.0),
            autoselect=False, extra_touch_border_scale=0.35,
            on_activate_call=self._open_server_history_window)
        lx_out = -round(28 * k)
        rejoin_y = hist_y - round(48 * k)
        rejoin_b = bui.buttonwidget(
            parent=self._root_widget, position=(lx_out, rejoin_y), size=(s_bw, s_bh),
            button_type='square', label='Rejoin', text_scale=0.40 * k,
            color=(0.18, 0.34, 0.48), textcolor=(0.90, 0.98, 1.0),
            autoselect=False, extra_touch_border_scale=0.35,
            on_activate_call=self._rejoin_current_server)

        self._chat_auto_trans_clay_btn = tr_b
        self._clay_side_buttons.extend([srv_btn, self._clay_nav_chunk, up_b, dn_b, rejoin_b, hist_b, tools_btn, tools_ico, tr_b, cp_b, rp_b])

        self._scroll_bg = None
        self._scroll_borders = []
        self._bg_image = None
        self._bg_footer = None

        self._scrollwidget = bui.scrollwidget(
            parent=self._root_widget,
            size=(self._scroll_width, max(80, self._scroll_top - self._chat_nav_scroll_bottom)),
            position=(self._left_x, self._chat_nav_scroll_bottom),
            color=self._bg_color,
            border_opacity=0.65)
        self._columnwidget = bui.columnwidget(parent=self._scrollwidget, border=2, margin=0)

        bui.textwidget(edit=self._text_field, on_submit_call=self._send_chat_message)
        bui.containerwidget(edit=self._root_widget, selected_child=self._text_field)
        self._build_scroll_notif_widgets(k, is_clay=True)

    def _build_glass_ui(self, origin: Sequence[float] = (0, 0)) -> None:
        uiscale = bui.app.ui_v1.uiscale
        k = self._ui_k = _apw_get_ui_element_scale()
        _W, _H, win_scale, win_offset = _apw_get_window_geometry(uiscale)
        self._width = _W
        self._height = _H
        _hw = _W * 0.5
        _hh = _H * 0.5

        bui.Window.__init__(self, root_widget=bui.containerwidget(
            size=(0.0, 0.0),
            transition='in_scale',
            background=False,
            color=self._bg_color,
            parent=bui.get_special_widget('overlay_stack'),
            on_outside_click_call=self.close_with_sound,
            scale_origin_stack_offset=origin,
            scale=win_scale,
            stack_offset=win_offset))

        _r, _g, _b = self._bg_color
        _OL = self._outline_color
        _OA = 0.78

        self._bg_image = _draw_panel_bg(
            parent=self._root_widget,
            x=-_hw, y=-_hh, w=_W, h=_H,
            color=(_r * 0.14 + 0.03, _g * 0.14 + 0.04, _b * 0.14 + 0.06),
            opacity=0.88)
        self._bg_footer = self._bg_image

        self._window_borders = _draw_border(
            parent=self._root_widget,
            x=-_hw, y=-_hh, w=_W, h=_H,
            color=_OL, opacity=_OA, thickness=2)

        PAD = 10
        self._content_w = CONTENT_W = _W - PAD * 2
        self._left_x = LEFT_X = -_hw + PAD
        self._right_x = RIGHT_X = _hw - PAD

        BTN_H_TOP = round(34 * k)
        HEADER_Y = _hh - round(12 + BTN_H_TOP)
        CLOSE_W = round(36 * k)
        GEAR_W = round(36 * k)
        SORRY_W = round(54 * k)
        SRV_W = round(34 * k)
        HGAP = round(6 * k)

        self._header_track = _draw_panel_bg(
            parent=self._root_widget,
            x=LEFT_X, y=HEADER_Y - 4, w=CONTENT_W, h=BTN_H_TOP + 8,
            color=(0.03, 0.05, 0.09), opacity=0.55)

        self._header_borders = _draw_border(
            parent=self._root_widget,
            x=LEFT_X, y=HEADER_Y - 4,
            w=CONTENT_W, h=BTN_H_TOP + 8,
            color=_OL, opacity=0.60, thickness=1.5)

        gear_x = RIGHT_X - 4 - GEAR_W
        sorry_x = gear_x - HGAP - SORRY_W
        srv_x = sorry_x - HGAP - SRV_W

        self._header_dividers = [
            bui.imagewidget(
                parent=self._root_widget,
                size=(1.5, BTN_H_TOP),
                position=(LEFT_X + CLOSE_W + 10, HEADER_Y),
                texture=bui.gettexture('white'),
                opacity=0.40,
                color=_OL),
            bui.imagewidget(
                parent=self._root_widget,
                size=(1.5, BTN_H_TOP),
                position=(srv_x - 6, HEADER_Y),
                texture=bui.gettexture('white'),
                opacity=0.40,
                color=_OL),
        ]

        self._close_button_gb = GlassButton(
            parent=self._root_widget,
            position=(LEFT_X + 4, HEADER_Y),
            size=(CLOSE_W, BTN_H_TOP),
            label='✕', text_scale=0.82 * k,
            bg_color=(0.18, 0.08, 0.09),
            opacity=0.35,
            text_color=(1.0, 0.55, 0.55),
            border=True,
            border_color=(1.0, 0.40, 0.45),
            border_opacity=0.85,
            border_thickness=1.5,
            touch_border_scale=0.65,
            on_activate_call=self.close)
        self._close_button = self._close_button_gb.widget

        self._cancel_button = bui.buttonwidget(
            parent=self._root_widget,
            position=(-9000, -9000),
            size=(1, 1),
            label='',
            on_activate_call=self.close)
        bui.containerwidget(edit=self._root_widget, cancel_button=self._cancel_button)

        self._srv_button_gb = GlassButton(
            parent=self._root_widget,
            position=(srv_x, HEADER_Y),
            size=(SRV_W, BTN_H_TOP),
            label='★', text_scale=0.82 * k,
            bg_color=(0.24, 0.18, 0.06),
            opacity=0.48,
            text_color=(1.0, 0.92, 0.35),
            border=True,
            border_color=(1.0, 0.85, 0.30),
            border_opacity=0.80,
            border_thickness=1.4,
            touch_border_scale=0.5,
            on_activate_call=self._open_saved_servers_window)

        self._sorry_button_gb = GlassButton(
            parent=self._root_widget,
            position=(sorry_x, HEADER_Y),
            size=(SORRY_W, BTN_H_TOP),
            label='Sorry!', text_scale=0.56 * k,
            bg_color=(0.24, 0.16, 0.10),
            opacity=0.38,
            text_color=(1.0, 0.88, 0.60),
            border=True,
            border_color=_OL,
            border_opacity=0.75,
            border_thickness=1.5,
            touch_border_scale=0.5,
            on_activate_call=self._on_sorry_press)

        self._menu_button_gb = GlassButton(
            parent=self._root_widget,
            position=(gear_x, HEADER_Y),
            size=(GEAR_W, BTN_H_TOP),
            label='⚙', text_scale=0.82 * k,
            bg_color=(0.10, 0.13, 0.18),
            opacity=0.35,
            text_color=(0.85, 0.95, 0.90),
            border=True,
            border_color=_OL,
            border_opacity=0.85,
            border_thickness=1.5,
            touch_border_scale=0.65,
            on_activate_call=self._on_menu_button_press)
        self._menu_button = self._menu_button_gb.widget

        info = bs.get_connection_to_host_info_2()
        title = info.get("name", "Party") if isinstance(info, dict) else (getattr(info, "name", "Party") if info else "Party")

        self._header_y = HEADER_Y - 6
        self._base_tab_y = HEADER_Y - 6
        self._header_max_w = max(120, (srv_x - 10) - (LEFT_X + CLOSE_W + 14))
        self._title_text = bui.textwidget(
            parent=self._root_widget,
            scale=0.92 * k,
            color=(0.98, 1.0, 0.65),
            text=title,
            size=(0, 0),
            position=((LEFT_X + CLOSE_W + 12 + srv_x - 8) * 0.5, HEADER_Y + BTN_H_TOP * 0.5),
            selectable=False,
            maxwidth=self._header_max_w,
            h_align='center', v_align='center')

        self._tab_track = None
        self._tab_track_borders = []
        self._tab_chat = None
        self._tab_players = None
        self._tab_servers = None

        INP_Y = -_hh + 10
        BTN_H = round(30 * k)
        self._inp_y = float(INP_Y)
        self._inp_h = float(BTN_H)
        QUICK_W = round(54 * k)
        ICON_BTN_W = round(36 * k)
        SEND_W = round(56 * k)
        GAP = round(6 * k)

        self._bottom_dock = _draw_panel_bg(
            parent=self._root_widget,
            x=LEFT_X, y=INP_Y - 3, w=CONTENT_W, h=BTN_H + 6,
            color=(0.01, 0.02, 0.04), opacity=0.55)

        self._bottom_borders = _draw_border(
            parent=self._root_widget,
            x=LEFT_X, y=INP_Y - 3, w=CONTENT_W, h=BTN_H + 6,
            color=_OL, opacity=0.55, thickness=1.5)

        self._quick_button = GlassButton(
            parent=self._root_widget,
            position=(LEFT_X + 2, INP_Y),
            size=(QUICK_W, BTN_H),
            label='Quick', text_scale=0.62 * k,
            bg_color=(0.12, 0.18, 0.26),
            opacity=0.38,
            text_color=(0.88, 0.94, 1.0),
            border=True,
            border_color=_OL,
            border_opacity=0.80,
            border_thickness=1.4,
            touch_border_scale=0.45,
            on_activate_call=self._on_quick_button_click)

        _q_icon_cfg = babase.app.config.get('APW_Quick_Emojis')
        _q_icon = _q_icon_cfg[0] if (isinstance(_q_icon_cfg, list) and _q_icon_cfg) else '\ue048'
        self._emoji_popup_btn = GlassButton(
            parent=self._root_widget,
            position=(LEFT_X + 2 + QUICK_W + GAP, INP_Y),
            size=(ICON_BTN_W, BTN_H),
            label=_q_icon, text_scale=get_emoji_scale(_q_icon) * 0.94 * k,
            text_y_offset=get_emoji_y_offset(_q_icon),
            bg_color=(0.12, 0.18, 0.28),
            opacity=0.40,
            text_color=(1.0, 0.92, 0.55),
            border=True,
            border_color=_OL,
            border_opacity=0.80,
            border_thickness=1.4,
            touch_border_scale=0.45,
            on_activate_call=self._open_emoji_insert_popup)

        field_x = LEFT_X + 2 + QUICK_W + GAP + ICON_BTN_W + GAP
        send_x = RIGHT_X - SEND_W - 2
        field_box_w = send_x - GAP - field_x

        self._text_bg = _draw_panel_bg(
            parent=self._root_widget,
            x=field_x, y=INP_Y, w=field_box_w, h=BTN_H,
            color=(0.02, 0.04, 0.07), opacity=0.65)

        tf_cs = k
        self._text_field = bui.textwidget(
            parent=self._root_widget,
            editable=True,
            size=((field_box_w - 4) / tf_cs, BTN_H / tf_cs),
            position=(field_x + 2, INP_Y),
            text=draft_chat_text,
            maxwidth=(field_box_w - 10) / tf_cs,
            shadow=0.3,
            flatness=1.0,
            description=babase.Lstr(resource=self._r + '.chatMessageText'),
            autoselect=True,
            v_align='center',
            corner_scale=tf_cs)

        self._empty_ping_hint = bui.textwidget(
            parent=self._root_widget,
            size=(0, 0),
            position=(field_x + field_box_w * 0.5, INP_Y + BTN_H * 0.5),
            h_align='center', v_align='center',
            scale=0.52 * k,
            selectable=False,
            flatness=1.0,
            shadow=0.2,
            color=(0.55, 0.90, 0.72),
            maxwidth=field_box_w - 20,
            text=f"{current_ping:.2f}ms" if not draft_chat_text else "")

        self._text_borders = _draw_border(
            parent=self._root_widget,
            x=field_x, y=INP_Y,
            w=field_box_w, h=BTN_H,
            color=_OL, opacity=0.70, thickness=1.4)

        self._send_button = GlassButton(
            parent=self._root_widget,
            position=(send_x, INP_Y),
            size=(SEND_W, BTN_H),
            label='Send', text_scale=0.62 * k,
            bg_color=(0.10, 0.30, 0.20),
            opacity=0.45,
            text_color=(0.85, 1.0, 0.88),
            border=True,
            border_color=_OL,
            border_opacity=0.85,
            border_thickness=1.4,
            touch_border_scale=0.55,
            on_activate_call=self._send_chat_message)

        self._emoji_buttons: List[GlassButton] = []
        self._emoji_borders = []

        self._full_scroll_bottom = INP_Y + BTN_H + 6
        self._chat_nav_scroll_bottom = self._full_scroll_bottom + 2
        self._scroll_top = HEADER_Y - 12
        self._scroll_width = CONTENT_W

        _scroll_h = self._scroll_top - self._full_scroll_bottom

        self._scroll_bg = _draw_panel_bg(
            parent=self._root_widget,
            x=LEFT_X, y=self._full_scroll_bottom, w=CONTENT_W, h=_scroll_h,
            color=(_r * 0.08 + 0.02, _g * 0.08 + 0.03, _b * 0.08 + 0.05),
            opacity=0.68)

        self._scroll_borders = _draw_border(
            parent=self._root_widget,
            x=LEFT_X, y=self._full_scroll_bottom, w=CONTENT_W, h=_scroll_h,
            color=_OL, opacity=0.65, thickness=1.5)
        self._scrollwidget = bui.scrollwidget(
            parent=self._root_widget,
            size=(self._scroll_width, max(60, self._scroll_top - self._chat_nav_scroll_bottom)),
            position=(LEFT_X, self._chat_nav_scroll_bottom),
            color=(0.04, 0.05, 0.08))

        self._columnwidget = bui.columnwidget(parent=self._scrollwidget, border=2, margin=0)

        bui.textwidget(edit=self._text_field, on_submit_call=self._send_chat_message)
        bui.containerwidget(edit=self._root_widget, selected_child=self._text_field)

        self._build_chat_nav_bar()
        self._build_scroll_notif_widgets(k, is_clay=False)

    def _destroy_chat_nav_bar(self) -> None:
        self._anim_timer = None
        for item in getattr(self, '_chat_nav_widgets', []):
            try:
                item.delete()
            except Exception:
                pass
        for item in getattr(self, '_anim_widgets', []):
            try:
                item.delete()
            except Exception:
                pass
        self._chat_nav_widgets = []
        self._anim_widgets = []
        self._anim_bars = []
        self._anim_track_borders = []
        self._chat_nav_label = None

    def _step_chat_anim(self) -> None:
        pass

    def _build_chat_nav_bar(self) -> None:
        self._destroy_chat_nav_bar()
        if getattr(self, '_ui_style', 'glass') == 'clay' or self.active_tab != "chat":
            return
        k = getattr(self, '_ui_k', _apw_get_ui_element_scale())
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        t_on = _apw_get_translate_cfg()["enabled"]
        _hw = self._width * 0.5
        _hh = self._height * 0.5
        inp_y = -_hh + 10

        nav_s = round(30 * k)
        nav_x = -_hw - (nav_s + 2)
        nav_gap = round(5 * k)
        # Bigger square ▲ / ▼ buttons attached outside left border next to Quick
        up_gb = GlassButton(
            parent=self._root_widget, position=(nav_x, inp_y + nav_s + nav_gap - 4), size=(nav_s, nav_s),
            label='▲', text_scale=0.54 * k, bg_color=(0.08, 0.12, 0.18), opacity=0.82,
            text_color=(0.75, 0.94, 1.0), border=True, border_color=ol, border_opacity=0.72, border_thickness=1.1,
            touch_border_scale=0.35, on_activate_call=babase.CallPartial(self._nav_chat_msg, -1))
        dn_gb = GlassButton(
            parent=self._root_widget, position=(nav_x, inp_y - 4), size=(nav_s, nav_s),
            label='▼', text_scale=0.54 * k, bg_color=(0.08, 0.12, 0.18), opacity=0.82,
            text_color=(0.75, 0.94, 1.0), border=True, border_color=ol, border_opacity=0.72, border_thickness=1.1,
            touch_border_scale=0.35, on_activate_call=babase.CallPartial(self._nav_chat_msg, 1))

        # Attached right-border buttons matching Clay UI (History near top-right corner of chat; 👥/🌐/Copy/Reply at bottom-right)
        rx_out = _hw + 2
        sb_w = round(38 * k)
        sb_h = round(28 * k)
        sb_gap = round(6 * k)
        s_y0 = self._full_scroll_bottom + round(4 * k)

        hist_y = self._scroll_top - sb_h - round(8 * k)
        hist_gb = GlassButton(
            parent=self._root_widget, position=(rx_out, hist_y), size=(sb_w, sb_h),
            label='🕒', text_scale=0.60 * k, bg_color=(0.12, 0.16, 0.28), opacity=0.84,
            text_color=(0.92, 0.96, 1.0), border=True, border_color=(0.55, 0.80, 1.0), border_opacity=0.78, border_thickness=1.1,
            touch_border_scale=0.40, on_activate_call=self._open_server_history_window)
        rejoin_y = hist_y - round(48 * k)
        rejoin_gb = GlassButton(
            parent=self._root_widget, position=(-_hw - sb_w - 2, rejoin_y), size=(sb_w, sb_h),
            label='Rejoin', text_scale=0.40 * k, bg_color=(0.10, 0.22, 0.34), opacity=0.84,
            text_color=(0.88, 0.96, 1.0), border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.78, border_thickness=1.1,
            touch_border_scale=0.35, on_activate_call=self._rejoin_current_server)

        tools_y = s_y0 + 3 * (sb_h + sb_gap)
        tools_gb = GlassButton(
            parent=self._root_widget, position=(rx_out, tools_y), size=(sb_w, sb_h),
            label='', bg_color=(0.08, 0.12, 0.18), opacity=0.84,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1,
            touch_border_scale=0.35, on_activate_call=babase.CallPartial(self._open_player_lists_window, "online"))
        tools_ico_s = round(20 * k)
        tools_ico = bui.imagewidget(
            parent=self._root_widget,
            position=(rx_out + (sb_w - tools_ico_s) * 0.5, tools_y + (sb_h - tools_ico_s) * 0.5),
            size=(tools_ico_s, tools_ico_s),
            texture=bui.gettexture('usersButton'),
            color=(1.0, 1.0, 1.0),
            draw_controller=tools_gb.widget)

        tr_gb = GlassButton(
            parent=self._root_widget, position=(rx_out, s_y0 + 2 * (sb_h + sb_gap)), size=(sb_w, sb_h),
            label='🌐', text_scale=0.58 * k,
            bg_color=(0.12, 0.38, 0.24) if t_on else (0.08, 0.12, 0.18),
            opacity=0.86 if t_on else 0.80,
            text_color=(0.70, 1.0, 0.80) if t_on else (0.78, 0.88, 0.96),
            border=True, border_color=ol if t_on else (0.45, 0.65, 0.85),
            border_opacity=0.88 if t_on else 0.65, border_thickness=1.1,
            touch_border_scale=0.35,
            on_activate_call=self._toggle_whole_chat_translate)
        cp_gb = GlassButton(
            parent=self._root_widget, position=(rx_out, s_y0 + (sb_h + sb_gap)), size=(sb_w, sb_h),
            label='Copy', text_scale=0.46 * k, bg_color=(0.10, 0.20, 0.30), opacity=0.84,
            text_color=(0.88, 0.96, 1.0), border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.75, border_thickness=1.1,
            touch_border_scale=0.35,
            on_activate_call=self._copy_selected_chat_msg)
        rp_gb = GlassButton(
            parent=self._root_widget, position=(rx_out, s_y0), size=(sb_w, sb_h),
            label='Reply', text_scale=0.46 * k, bg_color=(0.10, 0.28, 0.18), opacity=0.84,
            text_color=(0.88, 1.0, 0.90), border=True, border_color=ol, border_opacity=0.80, border_thickness=1.1,
            touch_border_scale=0.35,
            on_activate_call=self._reply_selected_chat_msg)

        self._chat_nav_widgets.extend([up_gb, dn_gb, rejoin_gb, hist_gb, tools_gb, tools_ico, tr_gb, cp_gb, rp_gb])
        self._chat_auto_trans_gb = tr_gb
        self._chat_nav_label = None

    def _set_scroll_bottom(self, bottom_y: float) -> None:
        try:
            lx = getattr(self, '_left_x', 16)
            h = max(60, self._scroll_top - bottom_y)
            bui.scrollwidget(edit=self._scrollwidget, position=(lx, bottom_y), size=(self._scroll_width, h))
        except Exception:
            pass

    def _update_chat_nav_label(self) -> None:
        pass

    def _refresh_item_hl_spans(self, it: dict, disp: str) -> None:
        for w in it.get("hl_widgets", []):
            try:
                w.delete()
            except Exception:
                pass
        it["hl_widgets"] = []
        row = it.get("row")
        if not row:
            return
        hl_cfg = _apw_get_highlight_cfg()
        if not hl_cfg.get("enabled", True):
            return
        spans = _apw_find_highlight_spans(disp, hl_cfg)
        if not spans:
            return
        row_h = it.get("row_h", 20)
        it["hl_widgets"] = _apw_build_span_glow_widgets(
            parent=row,
            disp=disp,
            spans=spans,
            base_x=it.get("base_x", 4),
            center_y=row_h * 0.5,
            row_h=row_h,
            t_scale=it.get("t_scale", 0.58),
            max_w=it.get("max_w", 200),
            hl_col=hl_cfg["color"],
            hl_int=hl_cfg["intensity"],
            draw_controller=it.get("hit"),
        )

    def _apply_chat_row_text(self, idx: int) -> None:
        if not (0 <= idx < len(self._chat_items)):
            return
        it = self._chat_items[idx]
        disp = it.get("translated") or it["msg"]
        if idx == self._selected_chat_idx:
            disp = f">> {disp}"
            col = (0.45, 1.0, 0.75)
        elif it.get("translated"):
            col = (0.60, 0.95, 1.0) if not _apw_is_colorful_chat() else it["base_color"]
        else:
            col = it["base_color"]
        try:
            bui.textwidget(edit=it["widget"], text=babase.Lstr(value=disp), color=col)
        except Exception:
            pass
        try:
            self._refresh_item_hl_spans(it, disp)
        except Exception:
            pass

    def _translate_item_async(self, item_ref: Dict[str, Any]) -> None:
        raw_msg = item_ref.get("msg", "")
        if not raw_msg:
            return
        if ':' in raw_msg:
            sender_p, body_p = raw_msg.split(':', 1)
            prefix = f"{sender_p}: "
            body = body_p.strip()
        else:
            prefix = ""
            body = raw_msg.strip()
        if not body:
            return
        w_self = weakref.ref(self)

        def _on_done(tr_body: str):
            inst = w_self()
            if inst is None or item_ref not in inst._chat_items:
                return
            if tr_body and tr_body.strip():
                item_ref["translated"] = f"{prefix}{tr_body}"
                try:
                    idx = inst._chat_items.index(item_ref)
                    inst._apply_chat_row_text(idx)
                except Exception:
                    pass

        _apw_translate_async(body, _on_done)

    def _toggle_whole_chat_translate(self) -> None:
        cur = _apw_get_translate_cfg()["enabled"]
        nxt = not cur
        babase.app.config['APW_AutoTranslate_Chat'] = nxt
        babase.app.config.commit()
        tr_gb = getattr(self, '_chat_auto_trans_gb', None)
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        if tr_gb is not None:
            tr_gb.set_color(
                bg_color=(0.12, 0.38, 0.24) if nxt else (0.10, 0.14, 0.20),
                opacity=0.72 if nxt else 0.48,
                text_color=(0.70, 1.0, 0.80) if nxt else (0.72, 0.82, 0.92))
            tr_gb.set_border_color(color=ol if nxt else (0.45, 0.65, 0.85), opacity=0.85 if nxt else 0.50)
        tr_cb = getattr(self, '_chat_auto_trans_clay_btn', None)
        if tr_cb is not None:
            try:
                r, g, b = self._bg_color
                base_tint = (max(0.15, r * 0.85), max(0.18, g * 0.85), max(0.18, b * 0.85))
                bui.buttonwidget(
                    edit=tr_cb,
                    color=(0.18, 0.58, 0.34) if nxt else base_tint,
                    textcolor=(0.85, 1.0, 0.88) if nxt else (0.85, 0.90, 0.96))
            except Exception:
                pass
        bui.screenmessage(
            f"Auto-Translate Whole Chat: {'ON' if nxt else 'OFF'}",
            color=(0.45, 1.0, 0.70) if nxt else (0.85, 0.85, 0.90))
        self._refresh_all_chat_translations()

    def _refresh_all_chat_translations(self) -> None:
        t_on = _apw_get_translate_cfg()["enabled"]
        for idx, it in enumerate(self._chat_items):
            if t_on:
                self._translate_item_async(it)
            else:
                it["translated"] = None
                self._apply_chat_row_text(idx)

    def _translate_selected_chat_msg(self) -> None:
        idx = self._selected_chat_idx
        if not (0 <= idx < len(self._chat_items)):
            return
        it = self._chat_items[idx]
        if it.get("translated"):
            it["translated"] = None
            self._apply_chat_row_text(idx)
            bui.screenmessage("Restored original message", color=(0.80, 0.88, 0.96))
        else:
            bui.screenmessage("Translating message...", color=(0.55, 0.92, 1.0))
            self._translate_item_async(it)

    def _recolor_chat_items(self) -> None:
        colorful = _apw_is_colorful_chat()
        try:
            my_name = babase.app.plus.get_v1_account_display_string() if babase.app.plus else ''
        except Exception:
            my_name = ''
        for idx, it in enumerate(self._chat_items):
            msg = it["msg"]
            is_hl, _ = _apw_match_highlight(msg)
            it["highlighted"] = is_hl
            is_mention = bool(my_name and f"@{my_name}".lower() in msg.lower())
            if is_mention:
                col = (1.0, 0.82, 0.35)
            elif colorful:
                col = _apw_get_chat_sender_color(msg)
            else:
                col = (0.90, 0.95, 1.00)
            it["base_color"] = col
            self._apply_chat_row_text(idx)

    def _select_chat_index(self, new_idx: int) -> None:
        items = self._chat_items
        if not items:
            self._selected_chat_idx = -1
            return
        old_idx = self._selected_chat_idx
        self._selected_chat_idx = -1
        if 0 <= old_idx < len(items):
            self._apply_chat_row_text(old_idx)

        if new_idx < 0 or new_idx >= len(items):
            self._selected_chat_idx = -1
            self.msg_user_selected = ""
            return

        self._selected_chat_idx = new_idx
        it = items[new_idx]
        self.msg_user_selected = it["msg"]
        self._apply_chat_row_text(new_idx)
        try:
            bui.containerwidget(edit=self._columnwidget, visible_child=it.get("row", it["widget"]))
        except Exception:
            pass
        if new_idx < len(items) - 1 and len(items) > 4:
            self._user_scrolled_up = True
            self._nav_scroll_hold_until = time.monotonic() + 0.45
        elif new_idx >= len(items) - 1:
            self._user_scrolled_up = False
            self._nav_scroll_hold_until = 0.0
            self._unread_msg_count = 0
            self._unread_hl_count = 0
            self._unread_hl_target = None
            self._hl_pop_epoch += 1
        self._refresh_scroll_notif_ui()

    def _nav_chat_msg(self, delta: int) -> None:
        items = self._chat_items
        if not items:
            bui.screenmessage("No chat messages yet!", color=(1.0, 0.75, 0.35))
            return
        idx = self._selected_chat_idx
        if idx < 0 or idx >= len(items):
            target = len(items) - 1 if delta < 0 else 0
        else:
            target = max(0, min(len(items) - 1, idx + delta))
        self._select_chat_index(target)

    def _copy_selected_chat_msg(self) -> None:
        if not (0 <= self._selected_chat_idx < len(self._chat_items)):
            if not self._chat_items:
                bui.screenmessage("No chat message to copy!", color=(1.0, 0.55, 0.35))
                return
            self._select_chat_index(len(self._chat_items) - 1)
        msg = self._chat_items[self._selected_chat_idx]["msg"]
        if bui.clipboard_is_supported():
            bui.clipboard_set_text(msg)
            bui.screenmessage("Copied message!", color=(0.3, 1.0, 0.5))

    def _rejoin_current_server(self) -> None:
        info = bs.get_connection_to_host_info_2()
        addr = ''
        port = 43210
        if isinstance(info, dict):
            addr = str(info.get('address') or '').strip()
            try:
                port = int(info.get('port') or 43210)
            except Exception:
                port = 43210
        elif info is not None:
            addr = str(getattr(info, 'address', '') or '').strip()
            try:
                port = int(getattr(info, 'port', 43210) or 43210)
            except Exception:
                port = 43210
        if not addr and ((ip_add and ip_add != "127.0.0.1") or info is not None):
            addr = str(ip_add or '').strip()
            try:
                port = int(p_port or 43210)
            except Exception:
                port = 43210
        if not addr:
            bui.screenmessage("Not connected to a remote server!", color=(1.0, 0.45, 0.35))
            return
        try:
            self.close()
        except Exception:
            pass
        try:
            if bs.get_connection_to_host_info_2():
                bs.disconnect_from_host()
        except Exception:
            pass

        def _do_reconnect():
            try:
                bs.connect_to_party(addr, port=port, print_progress=True)
            except Exception as e:
                bui.screenmessage(f"Rejoin failed: {e}", color=(1.0, 0.35, 0.35))

        babase.apptimer(0.18, _do_reconnect)

    def _reply_selected_chat_msg(self) -> None:
        if not (0 <= self._selected_chat_idx < len(self._chat_items)):
            if not self._chat_items:
                bui.screenmessage("No chat message to reply to!", color=(1.0, 0.55, 0.35))
                return
            self._select_chat_index(len(self._chat_items) - 1)
        msg = self._chat_items[self._selected_chat_idx]["msg"]
        rep_txt = _apw_format_reply_prefix(msg)
        if rep_txt:
            bui.textwidget(edit=self._text_field, text=rep_txt)
            self._refresh_input_ping_hint()

    def _sync_missing_chats(self, play_alert: bool = False, live: bool = False) -> None:
        if self.active_tab != "chat" or not getattr(self, '_root_widget', None):
            return
        try:
            _apw_sync_session_history()
            prev_tot = getattr(self, '_synced_chat_total', _apw_session_total_count)
            diff = _apw_session_total_count - prev_tot
            if diff <= 0:
                return
            take = min(diff, len(_apw_session_chat_history), 50)
            new_msgs = _apw_session_chat_history[-take:]
            self._synced_chat_total = _apw_session_total_count
            for m in new_msgs:
                if not self._is_msg_muted(m):
                    self._add_msg(m, ignore_mute=True, play_alert=play_alert, live=live)
        except Exception:
            pass

    def on_chat_message(self, msg: str) -> None:
        """Called by BombSquad when a new chat message arrives."""
        _apw_sync_session_history(extra_msg=msg)
        diff = _apw_session_total_count - getattr(self, '_synced_chat_total', _apw_session_total_count)
        if diff > 0:
            self._sync_missing_chats(play_alert=True, live=True)
        else:
            if not self._is_msg_muted(msg):
                self._add_msg(msg, play_alert=True, live=True)

    def _rebuild_chat_after_unmute(self) -> None:
        """Re-populate visible chat chronologically so previously muted player chats appear on unmute."""
        if self.active_tab != "chat":
            return
        try:
            for child in self._columnwidget.get_children():
                child.delete()
            self._chat_texts.clear()
            self._chat_texts_haxx.clear()
            self._chat_items.clear()
            self._selected_chat_idx = -1
            self._chat_empty_holder = None
            self._user_scrolled_up = False
            self._unread_msg_count = 0
            self._unread_hl_count = 0
            self._unread_hl_target = None
            self._hl_pop_epoch += 1
            msgs = _apw_sync_session_history()
            self._synced_chat_total = _apw_session_total_count
            visible_msgs = [m for m in msgs if not self._is_msg_muted(m)]
            if visible_msgs:
                for msg in visible_msgs[-50:]:
                    self._add_msg(msg, ignore_mute=True)
            else:
                self._render_empty_chat_banner()
            self._scroll_to_bottom()
            self._refresh_scroll_notif_ui()
            babase.apptimer(0.05, babase.WeakCallStrict(self._scroll_to_bottom))
            babase.apptimer(0.15, babase.WeakCallStrict(self._scroll_to_bottom))
        except Exception:
            pass

    def _render_empty_chat_banner(self) -> None:
        if self.active_tab != "chat":
            return
        try:
            if getattr(self, '_chat_empty_holder', None) is not None:
                return
            k = getattr(self, '_ui_k', _apw_get_ui_element_scale())
            ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
            box_w = self._scroll_width - 28
            box_h = round(120 * k)
            holder = bui.containerwidget(parent=self._columnwidget, size=(box_w, box_h), background=False)
            if getattr(self, '_ui_style', 'glass') != 'clay':
                bui.imagewidget(
                    parent=holder, size=(box_w - 24, box_h - round(36 * k)), position=(12, round(18 * k)),
                    texture=bui.gettexture('softRect'), opacity=0.22,
                    color=(0.08, 0.14, 0.22))
                _draw_border(holder, 12, round(18 * k), box_w - 24, box_h - round(36 * k), color=ol, opacity=0.35, thickness=1.0)
            bui.textwidget(
                parent=holder, position=(box_w * 0.5, box_h * 0.60), size=(0, 0),
                h_align='center', v_align='center',
                text='💬 Party Chat Ready',
                scale=0.78 * k, color=(0.88, 0.96, 1.0))
            bui.textwidget(
                parent=holder, position=(box_w * 0.5, box_h * 0.37), size=(0, 0),
                h_align='center', v_align='center',
                text='Type a message below or tap Quick / Icons next to it',
                scale=0.50 * k, color=(0.72, 0.84, 0.94))
            self._chat_empty_holder = holder
        except Exception:
            pass

    def _switch_tab(self, tab: str):
        # Unified single-chat layout for both Clay and Glass UI modes
        self.active_tab = "chat"
        for child in self._columnwidget.get_children():
            child.delete()
        self._chat_texts.clear()
        self._chat_texts_haxx.clear()
        self._chat_items.clear()
        self._selected_chat_idx = -1
        self._chat_empty_holder = None
        self._chat_bottom_spacer = None
        self._roster_widgets.clear()

        if getattr(self, '_ui_style', 'glass') == 'clay':
            self._set_scroll_bottom(self._full_scroll_bottom)
        else:
            self._set_scroll_bottom(self._full_scroll_bottom + 2)
            self._build_chat_nav_bar()
        msgs = _apw_sync_session_history()
        self._synced_chat_total = _apw_session_total_count
        visible_msgs = [m for m in msgs if not self._is_msg_muted(m)]
        if visible_msgs:
            for msg in visible_msgs[-50:]:
                self._add_msg(msg, ignore_mute=True)
        else:
            self._render_empty_chat_banner()
        self._scroll_to_bottom()
        babase.apptimer(0.05, babase.WeakCallStrict(self._scroll_to_bottom))
        babase.apptimer(0.15, babase.WeakCallStrict(self._scroll_to_bottom))
        babase.apptimer(0.35, babase.WeakCallStrict(self._scroll_to_bottom))

    def _insert_emoji(self, code: str):
        curr = bui.textwidget(query=self._text_field)
        bui.textwidget(edit=self._text_field, text=curr + code + " ")
        self._refresh_input_ping_hint()

    def _refresh_emoji_popup_btn(self) -> None:
        cfg = babase.app.config.get('APW_Quick_Emojis')
        ic = cfg[0] if (isinstance(cfg, list) and cfg) else '\ue048'
        btn = getattr(self, '_emoji_popup_btn', None)
        if btn is not None:
            try:
                btn.text_y_offset = get_emoji_y_offset(ic)
                ax, ay = btn.position
                w, h = btn.size
                bui.textwidget(
                    edit=btn.label_widget,
                    text=ic,
                    scale=get_emoji_scale(ic) * 1.1,
                    position=(ax + w * 0.5, ay + h * 0.5 + btn.text_y_offset))
            except Exception:
                pass
        cbtn = getattr(self, '_emoji_popup_clay_btn', None)
        if cbtn is not None:
            try:
                bui.buttonwidget(edit=cbtn, label=ic, text_scale=get_emoji_scale(ic) * 1.15)
            except Exception:
                pass

    def _open_emoji_insert_popup(self) -> None:
        """Compact Cyber-Glass Quick Icons Popup with Favourites block first, then Emblems, Others & All."""
        c_width, c_height = 500, 415
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        weak_self = weakref.ref(self)

        is_clay = (_apw_get_ui_style() == 'clay')
        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.46 if uiscale is babase.UIScale.SMALL else
                   1.16 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.96)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.84, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 19), size=(0, 0),
            h_align='center', v_align='center',
            text='Quick Icons & Favourites', scale=0.80, color=(1.0, 0.88, 0.35))

        default_favs = ['\ue048', '\ue043', '\ue046', '\ue04f', '\ue044', '\ue047', '\ue04d', '\ue02a']
        cfg_favs = babase.app.config.get('APW_Quick_Emojis')
        fav_icons = list(cfg_favs) if (isinstance(cfg_favs, list) and len(cfg_favs) == 8) else list(default_favs)
        pin_state = {"editing": False, "slot": 0}

        bui.textwidget(
            parent=cnt, position=(14, c_height - 43), size=(0, 0),
            h_align='left', v_align='center',
            text='⭐ Favourites:', scale=0.52, color=(1.0, 0.88, 0.38))

        pin_btn = GlassButton(
            parent=cnt, position=(c_width - 178, c_height - 54), size=(94, 22),
            label='Pin Fav: OFF', text_scale=0.42,
            bg_color=(0.12, 0.16, 0.24), opacity=0.45,
            border=True, border_color=ol, border_opacity=0.55, border_thickness=1.0)
        reset_fav_btn = GlassButton(
            parent=cnt, position=(c_width - 78, c_height - 54), size=(64, 22),
            label='Reset', text_scale=0.42,
            bg_color=(0.24, 0.14, 0.16), opacity=0.45,
            border=True, border_color=(1.0, 0.45, 0.48), border_opacity=0.60, border_thickness=1.0)

        fav_w, fav_h, fav_gap = 55, 34, 5
        fav_start_x = (c_width - (8 * fav_w + 7 * fav_gap)) * 0.5
        fav_y = c_height - 94
        fav_bgs: List[bui.Widget] = []
        fav_borders: List[List[bui.Widget]] = []
        fav_texts: List[bui.Widget] = []

        def _refresh_favs_ui():
            ed = pin_state["editing"]
            pin_btn.set_text('Pin Fav: ON' if ed else 'Pin Fav: OFF')
            pin_btn.set_color(
                bg_color=(0.16, 0.40, 0.24) if ed else (0.12, 0.16, 0.24),
                opacity=0.65 if ed else 0.45)
            for idx in range(8):
                is_sel = ed and (idx == pin_state["slot"])
                bui.imagewidget(
                    edit=fav_bgs[idx],
                    color=(0.18, 0.45, 0.62) if is_sel else (0.09, 0.13, 0.20),
                    opacity=0.68 if is_sel else 0.38)
                for line in fav_borders[idx]:
                    bui.imagewidget(
                        edit=line,
                        color=(0.45, 1.0, 0.80) if is_sel else ol,
                        opacity=0.95 if is_sel else 0.42)
                code = fav_icons[idx]
                fx_i = fav_start_x + idx * (fav_w + fav_gap)
                bui.textwidget(
                    edit=fav_texts[idx],
                    text=code,
                    position=(fx_i, fav_y + get_emoji_y_offset(code)),
                    scale=get_emoji_scale(code))

        def _toggle_pin():
            pin_state["editing"] = not pin_state["editing"]
            _refresh_favs_ui()

        def _reset_favs():
            fav_icons[:] = list(default_favs)
            babase.app.config['APW_Quick_Emojis'] = list(fav_icons)
            babase._appconfig.commit_app_config()
            _refresh_favs_ui()
            inst = weak_self()
            if inst is not None:
                inst._refresh_emoji_popup_btn()

        pin_btn.set_on_activate(_toggle_pin)
        reset_fav_btn.set_on_activate(_reset_favs)

        def _on_fav_tap(slot_idx: int):
            if pin_state["editing"]:
                pin_state["slot"] = slot_idx
                _refresh_favs_ui()
            else:
                inst = weak_self()
                if inst is not None:
                    inst._insert_emoji(fav_icons[slot_idx])
                try:
                    bui.getsound('click01').play()
                except Exception:
                    pass

        for idx in range(8):
            fx = fav_start_x + idx * (fav_w + fav_gap)
            f_bg = _draw_panel_bg(cnt, fx, fav_y, fav_w, fav_h, color=(0.09, 0.13, 0.20), opacity=0.38)
            fav_bgs.append(f_bg)
            fav_borders.append(_draw_border(cnt, fx, fav_y, fav_w, fav_h, color=ol, opacity=0.42, thickness=1.1))
            f_txt = bui.textwidget(
                parent=cnt, size=(fav_w, fav_h),
                position=(fx, fav_y + get_emoji_y_offset(fav_icons[idx])),
                text=fav_icons[idx], scale=get_emoji_scale(fav_icons[idx]),
                h_align='center', v_align='center',
                selectable=True, click_activate=True,
                on_activate_call=babase.CallPartial(_on_fav_tap, idx))
            fav_texts.append(f_txt)

        cats = _get_categorized_special_chars()
        emblems_list = list(cats.get('Emblems', []))
        emblem_codes = {it[0] for it in emblems_list}
        others_list = [it for it in cats.get('All', []) if it[0] not in emblem_codes]
        all_list = list(cats.get('All', []))
        tab_data = {
            'Emblems': emblems_list,
            'Others': others_list,
            'All': all_list,
        }
        cat_keys = [
            ('Emblems', f"Emblems ({len(emblems_list)})"),
            ('Others', f"Others ({len(others_list)})"),
            ('All', f"All ({len(all_list)})"),
        ]

        cat_y = fav_y - 34
        cat_h = 26
        cat_gap = 6
        cat_w = (c_width - 16 - cat_gap * 2) / 3
        cat_btns: Dict[str, GlassButton] = {}

        scroll_x, scroll_y, scroll_w, scroll_h = 8, 52, c_width - 16, cat_y - 58
        _draw_panel_bg(cnt, scroll_x, scroll_y, scroll_w, scroll_h, color=(0.02, 0.04, 0.07), opacity=0.72)
        _draw_border(cnt, scroll_x, scroll_y, scroll_w, scroll_h, color=ol, opacity=0.50, thickness=1.2)
        p_scroll = bui.scrollwidget(
            parent=cnt, size=(scroll_w - 4, scroll_h - 4), position=(scroll_x + 2, scroll_y + 2),
            color=_apw_clay_panel_color() if is_clay else (0.04, 0.06, 0.10),
            highlight=False, border_opacity=0.5 if is_clay else 0.0)
        p_col = bui.columnwidget(parent=p_scroll, border=0, margin=0)

        def _insert_one(icon_code: str):
            if pin_state["editing"]:
                s_idx = pin_state["slot"]
                fav_icons[s_idx] = icon_code
                pin_state["slot"] = (s_idx + 1) % 8
                babase.app.config['APW_Quick_Emojis'] = list(fav_icons)
                babase._appconfig.commit_app_config()
                _refresh_favs_ui()
                inst = weak_self()
                if inst is not None:
                    inst._refresh_emoji_popup_btn()
                try:
                    bui.getsound('click01').play()
                except Exception:
                    pass
                return
            inst = weak_self()
            if inst is not None:
                inst._insert_emoji(icon_code)
            try:
                bui.getsound('click01').play()
            except Exception:
                pass

        def _populate_category(cat_key: str):
            for k, gbtn in cat_btns.items():
                is_act = (k == cat_key)
                gbtn.set_color(
                    bg_color=(0.14, 0.36, 0.28) if is_act else (0.08, 0.11, 0.16),
                    opacity=0.55 if is_act else 0.28,
                    text_color=(1, 1, 1) if is_act else (0.72, 0.82, 0.92))
                gbtn.set_border_color(color=ol, opacity=0.90 if is_act else 0.30)

            for child in p_col.get_children():
                child.delete()

            items = tab_data.get(cat_key, [])
            if not items:
                bui.textwidget(
                    parent=p_col, size=(scroll_w - 16, 60),
                    h_align='center', v_align='center',
                    text='No icons available', color=(0.6, 0.6, 0.6), scale=0.65)
                return

            p_cols = 9
            cell_w, cell_h, cell_gap = 48, 36, 4
            row_pad_x = max(4, (scroll_w - 18 - (p_cols * cell_w + (p_cols - 1) * cell_gap)) * 0.5)

            for r_start in range(0, len(items), p_cols):
                row_items = items[r_start:r_start + p_cols]
                row_cnt = bui.containerwidget(parent=p_col, size=(scroll_w - 18, cell_h + 4), background=False)
                for c_idx, (icon_code, _lbl, _name) in enumerate(row_items):
                    px = row_pad_x + c_idx * (cell_w + cell_gap)
                    py = 2
                    bui.imagewidget(
                        parent=row_cnt, size=(cell_w, cell_h), position=(px, py),
                        texture=bui.gettexture('softRect'), opacity=0.28, color=(0.10, 0.15, 0.22))
                    _draw_border(row_cnt, px, py, cell_w, cell_h, color=ol, opacity=0.24, thickness=1.0)
                    bui.textwidget(
                        parent=row_cnt, size=(cell_w, cell_h),
                        position=(px, py + get_emoji_y_offset(icon_code)),
                        text=icon_code, scale=get_emoji_scale(icon_code),
                        h_align='center', v_align='center',
                        selectable=True, click_activate=True,
                        on_activate_call=babase.CallPartial(_insert_one, icon_code))

        for c_i, (ck, clabel) in enumerate(cat_keys):
            cx = 8 + c_i * (cat_w + cat_gap)
            cat_btns[ck] = GlassButton(
                parent=cnt, position=(cx, cat_y), size=(cat_w, cat_h),
                label=clabel, text_scale=0.52,
                bg_color=(0.14, 0.36, 0.28) if ck == 'Emblems' else (0.08, 0.11, 0.16),
                opacity=0.55 if ck == 'Emblems' else 0.28,
                text_color=(1, 1, 1) if ck == 'Emblems' else (0.72, 0.82, 0.92),
                border=True, border_color=ol, border_opacity=0.90 if ck == 'Emblems' else 0.30, border_thickness=1.2,
                on_activate_call=babase.CallPartial(_populate_category, ck))

        _refresh_favs_ui()
        _populate_category('Emblems')

        def _close():
            try:
                bui.getsound('swish').play()
            except Exception:
                pass
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        GlassButton(
            parent=cnt, position=(c_width - 36, c_height - 34), size=(26, 26),
            label='✕', text_scale=0.8, bg_color=(0.18, 0.08, 0.09), opacity=0.35,
            text_color=(0.95, 0.50, 0.50), border=True, border_color=(1.0, 0.40, 0.45),
            border_opacity=0.75, border_thickness=1.2, on_activate_call=_close)
        GlassButton(
            parent=cnt, position=(c_width - 134, 10), size=(122, 34),
            label='Done', text_scale=0.66,
            bg_color=(0.14, 0.34, 0.24), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    def close_with_sound(self) -> None:
        if not self._root_widget or getattr(self._root_widget, 'transitioning_out', False):
            return
        bui.getsound('swish').play()
        self.close()

    def close(self) -> None:
        global draft_chat_text
        if self._text_field:
            try:
                draft_chat_text = bui.textwidget(query=self._text_field)
            except Exception:
                pass
        self._update_timer = None
        self._ping_hint_timer = None
        self._anim_timer = None
        self._nb_anim_timer = None
        self._tag_anim_timer = None
        if not self._root_widget or getattr(self._root_widget, 'transitioning_out', False):
            return
        try:
            bui.containerwidget(edit=self._root_widget, transition='out_scale')
        except Exception:
            pass

    def _refresh_input_ping_hint(self) -> None:
        hint = getattr(self, '_empty_ping_hint', None)
        tf = getattr(self, '_text_field', None)
        if not hint or not tf:
            return
        try:
            txt = bui.textwidget(query=tf) or ""
            if txt:
                bui.textwidget(edit=hint, text="")
            else:
                if current_ping <= 70:
                    col = (0.50, 0.95, 0.68)
                elif current_ping <= 150:
                    col = (1.0, 0.88, 0.42)
                else:
                    col = (1.0, 0.48, 0.48)
                bui.textwidget(edit=hint, text=f"{current_ping:.2f}ms", color=col)
        except Exception:
            pass
        try:
            self._poll_scroll_state()
        except Exception:
            pass

    def _dismiss_update_banner(self) -> None:
        _apw_update_state["dismissed_this_boot"] = True
        self._refresh_header_players(force=True)

    def _start_manual_update_install(self) -> None:
        bui.screenmessage("Downloading update from GitHub...", color=(0.55, 0.92, 1.0))
        _apw_install_update_async()

    def _open_github_repo(self) -> None:
        try:
            bui.open_url(APW_REPO_URL)
        except Exception:
            bui.screenmessage(APW_REPO_URL, color=(0.65, 0.90, 1.0))

    def _notif_disc_color(self) -> tuple:
        raw = babase.app.config.get("PartyWindow_Main_Color", getattr(self, '_bg_color', (0.25, 0.45, 0.35)))
        if not isinstance(raw, (list, tuple)) or len(raw) != 3:
            raw = getattr(self, '_bg_color', (0.25, 0.45, 0.35))
        try:
            r, g, b = [max(0.0, min(1.0, float(v))) for v in raw[:3]]
        except Exception:
            r, g, b = (0.25, 0.45, 0.35)
        self._bg_color = (r, g, b)
        # Lift very dark themes slightly so the button reads clearly over the dark chat box
        return (
            min(0.84, max(0.16, r * 1.15 + 0.06)),
            min(0.84, max(0.16, g * 1.15 + 0.06)),
            min(0.84, max(0.16, b * 1.15 + 0.06)),
        )

    def _build_scroll_notif_widgets(self, k: float, is_clay: bool) -> None:
        """Build centered compact adaptive circle down button (10:30 count + 1:30 HL dot) & 2.8s HL Pop."""
        self._nb_anim_timer = None
        for old_w in list(getattr(self, '_scroll_notif_widgets', {}).values()):
            try:
                if old_w is not None:
                    old_w.delete()
            except Exception:
                pass
        self._scroll_notif_widgets = {}
        root = getattr(self, '_root_widget', None)
        if not root:
            return
        nb_s = round(26 * k)
        nb_cx = round(self._left_x + self._scroll_width * 0.5)
        nb_cy = round(self._full_scroll_bottom + round(7 * k) + nb_s * 0.5)
        nb_x = nb_cx - nb_s * 0.5
        nb_y = nb_cy - nb_s * 0.5
        dot_s = round(12 * k)
        hl_s = round(9 * k)
        pop_w = min(round(196 * k), max(round(124 * k), self._scroll_width - round(44 * k)))
        pop_h = round(22 * k)
        pop_x = self._left_x + (self._scroll_width - pop_w) * 0.5
        pop_y = nb_y + nb_s + round(8 * k)

        self._notif_layout = {
            'k': k, 'is_clay': is_clay,
            'nb_cx': nb_cx, 'nb_cy': nb_cy, 'nb_s': nb_s,
            'nb': (nb_x, nb_y),
            'dot_s': dot_s, 'hl_s': hl_s,
            'pop': (pop_x, pop_y), 'pop_glow': (pop_x - 2, pop_y - 2),
            'pop_w': pop_w, 'pop_h': pop_h,
        }

        try:
            circle_tex = bui.gettexture('circle')
        except Exception:
            circle_tex = bui.gettexture('softRect')
        try:
            bar_tex = bui.gettexture('white')
        except Exception:
            bar_tex = bui.gettexture('softRect')

        disc_col = self._notif_disc_color()
        nb_btn = bui.buttonwidget(
            parent=root, position=(-9000, -9000), size=(nb_s, nb_s),
            texture=bui.gettexture('empty'), label='', color=(1, 1, 1),
            autoselect=False, extra_touch_border_scale=0.55,
            on_activate_call=self._jump_to_bottom_and_clear)
        nb_shadow = bui.imagewidget(
            parent=root, position=(-9000, -9000), size=(nb_s + 3, nb_s + 3),
            texture=circle_tex, color=(0.0, 0.0, 0.0), opacity=0.0)
        nb_disc = bui.imagewidget(
            parent=root, position=(-9000, -9000), size=(nb_s, nb_s),
            texture=circle_tex, color=disc_col, opacity=0.0,
            draw_controller=nb_btn)
        arr_stem = bui.imagewidget(
            parent=root, position=(-9000, -9000), size=(max(1.5, 1.65 * k), max(4.0, 12.2 * k)),
            texture=bar_tex, color=(0.96, 0.98, 1.0), opacity=0.0,
            draw_controller=nb_btn)
        arr_left = bui.imagewidget(
            parent=root, position=(-9000, -9000), size=(max(3.5, 8.8 * k), max(1.5, 1.65 * k)),
            texture=bar_tex, color=(0.96, 0.98, 1.0), opacity=0.0, rotate=-45.0,
            draw_controller=nb_btn)
        arr_right = bui.imagewidget(
            parent=root, position=(-9000, -9000), size=(max(3.5, 8.8 * k), max(1.5, 1.65 * k)),
            texture=bar_tex, color=(0.96, 0.98, 1.0), opacity=0.0, rotate=45.0,
            draw_controller=nb_btn)
        cnt_bg = bui.imagewidget(
            parent=root, position=(-9000, -9000), size=(dot_s, dot_s),
            texture=circle_tex, color=(0.14, 0.56, 0.98),
            opacity=0.0, draw_controller=nb_btn)
        cnt_txt = bui.textwidget(
            parent=root, position=(-9000, -9000), size=(0, 0),
            h_align='center', v_align='center',
            text='1', scale=0.33 * k, color=(1.0, 1.0, 1.0, 0.0),
            shadow=0.4, flatness=1.0, draw_controller=nb_btn)
        hl_bg = bui.imagewidget(
            parent=root, position=(-9000, -9000), size=(hl_s, hl_s),
            texture=circle_tex, color=(1.0, 0.80, 0.24),
            opacity=0.0, draw_controller=nb_btn)
        hl_core = bui.imagewidget(
            parent=root, position=(-9000, -9000), size=(max(3, hl_s - 3), max(3, hl_s - 3)),
            texture=circle_tex, color=(1.0, 0.96, 0.86),
            opacity=0.0, draw_controller=nb_btn)
        pop_glow = bui.imagewidget(
            parent=root, position=(-9000, -9000), size=(pop_w + 4, pop_h + 4),
            texture=bui.gettexture('softRect'), color=(1.0, 0.80, 0.24), opacity=0.45)
        pop_btn = bui.buttonwidget(
            parent=root, position=(-9000, -9000), size=(pop_w, pop_h),
            texture=bui.gettexture('softRect'), label='✨ Highlight ↗', text_scale=0.41 * k,
            color=(0.16, 0.20, 0.30) if is_clay else (0.10, 0.14, 0.24),
            textcolor=(1.0, 0.95, 0.72), autoselect=False,
            extra_touch_border_scale=0.30,
            on_activate_call=self._jump_to_unread_highlight)

        self._nb_anim_prog = 0.0
        self._nb_anim_target = 0.0
        self._scroll_notif_widgets = {
            'nb_btn': nb_btn, 'nb_shadow': nb_shadow, 'nb_disc': nb_disc,
            'arr_stem': arr_stem, 'arr_left': arr_left, 'arr_right': arr_right,
            'cnt_bg': cnt_bg, 'cnt_txt': cnt_txt,
            'hl_bg': hl_bg, 'hl_core': hl_core,
            'pop_glow': pop_glow, 'pop_btn': pop_btn,
        }
        self._refresh_scroll_notif_ui()

    def _is_chat_at_bottom(self) -> bool:
        if getattr(self, 'active_tab', 'chat') != "chat":
            return True
        items = getattr(self, '_chat_items', None)
        if not items:
            return True
        sw = getattr(self, '_scrollwidget', None)
        tf = getattr(self, '_text_field', None)
        if not sw or not tf:
            return True
        target_w = getattr(self, '_chat_bottom_spacer', None) or items[-1].get("row")
        if not target_w:
            return True
        try:
            sc_y = float(sw.get_screen_space_center()[1])
            tf_y = float(tf.get_screen_space_center()[1])
            sc_local_cy = (float(self._scroll_top) + float(self._full_scroll_bottom)) * 0.5
            tf_local_cy = float(getattr(self, '_inp_y', 26.0)) + float(getattr(self, '_inp_h', 28.0)) * 0.5
            denom = sc_local_cy - tf_local_cy
            if denom <= 1.0:
                return not bool(getattr(self, '_user_scrolled_up', False))
            screen_scale = (sc_y - tf_y) / denom
            if screen_scale <= 0.01:
                return not bool(getattr(self, '_user_scrolled_up', False))
            scroll_bot_screen = sc_y - ((float(self._scroll_top) - float(self._full_scroll_bottom)) * 0.5) * screen_scale
            last_y = float(target_w.get_screen_space_center()[1])
            if len(items) > 1 and items[0].get("row") is not None:
                first_y = float(items[0]["row"].get_screen_space_center()[1])
                if abs(first_y - last_y) < 1.0:
                    return not bool(getattr(self, '_user_scrolled_up', False))
            row_h = float(items[-1].get("row_h", 20))
            tol = max(14.0, row_h * 1.45) * screen_scale
            return last_y >= (scroll_bot_screen - tol)
        except Exception:
            return not bool(getattr(self, '_user_scrolled_up', False))

    def _poll_scroll_state(self) -> None:
        if getattr(self, 'active_tab', 'chat') != "chat" or not getattr(self, '_opened_scrolled', False):
            return
        if time.monotonic() < float(getattr(self, '_nav_scroll_hold_until', 0.0)):
            return
        at_bot = self._is_chat_at_bottom()
        if at_bot:
            if getattr(self, '_user_scrolled_up', False) or getattr(self, '_unread_msg_count', 0) > 0 or getattr(self, '_unread_hl_count', 0) > 0 or self._nb_anim_target > 0.5:
                self._user_scrolled_up = False
                self._unread_msg_count = 0
                self._unread_hl_count = 0
                self._unread_hl_target = None
                self._hl_pop_epoch += 1
                self._refresh_scroll_notif_ui(show_pop_label="")
        else:
            if not getattr(self, '_user_scrolled_up', False) or self._nb_anim_target < 0.5:
                self._user_scrolled_up = True
                self._refresh_scroll_notif_ui()

    def _apply_notif_frame(self) -> None:
        ws = getattr(self, '_scroll_notif_widgets', None)
        lay = getattr(self, '_notif_layout', None)
        if not ws or not lay:
            return
        p = max(0.0, min(1.0, float(getattr(self, '_nb_anim_prog', 0.0))))
        e = 1.0 - ((1.0 - p) ** 3)
        k = lay['k']
        nb_s = lay['nb_s']
        dot_s = lay['dot_s']
        hl_s = lay['hl_s']
        unread_n = int(getattr(self, '_unread_msg_count', 0))
        hl_n = int(getattr(self, '_unread_hl_count', 0))
        hl_col = _apw_get_highlight_cfg()["color"]
        try:
            if e <= 0.02:
                bui.buttonwidget(edit=ws['nb_btn'], position=(-9000, -9000))
                bui.imagewidget(edit=ws['nb_shadow'], position=(-9000, -9000), opacity=0.0)
                bui.imagewidget(edit=ws['nb_disc'], position=(-9000, -9000), opacity=0.0)
                bui.imagewidget(edit=ws['arr_stem'], position=(-9000, -9000), opacity=0.0)
                bui.imagewidget(edit=ws['arr_left'], position=(-9000, -9000), opacity=0.0)
                bui.imagewidget(edit=ws['arr_right'], position=(-9000, -9000), opacity=0.0)
                bui.imagewidget(edit=ws['cnt_bg'], position=(-9000, -9000), opacity=0.0)
                bui.textwidget(edit=ws['cnt_txt'], position=(-9000, -9000), color=(1.0, 1.0, 1.0, 0.0))
                bui.imagewidget(edit=ws['hl_bg'], position=(-9000, -9000), opacity=0.0)
                bui.imagewidget(edit=ws['hl_core'], position=(-9000, -9000), opacity=0.0)
                return

            sc = 0.50 + 0.50 * e
            y_off = -round(14 * k) * (1.0 - e)
            cx = lay['nb_cx']
            cy = lay['nb_cy'] + y_off
            cur_s = nb_s * sc

            disc_col = self._notif_disc_color()
            srgb_lum = (
                0.2126 * (max(0.0, disc_col[0]) ** 0.4545)
                + 0.7152 * (max(0.0, disc_col[1]) ** 0.4545)
                + 0.0722 * (max(0.0, disc_col[2]) ** 0.4545)
            )
            arrow_rgb = (0.06, 0.08, 0.12) if srgb_lum > 0.56 else (0.96, 0.98, 1.0)
            bui.buttonwidget(edit=ws['nb_btn'], position=(cx - nb_s * 0.5, cy - nb_s * 0.5))
            bui.imagewidget(
                edit=ws['nb_shadow'],
                position=(cx - (cur_s + 3) * 0.5, cy - (cur_s + 3) * 0.5 - 1),
                size=(cur_s + 3, cur_s + 3),
                opacity=0.45 * e)
            bui.imagewidget(
                edit=ws['nb_disc'],
                position=(cx - cur_s * 0.5, cy - cur_s * 0.5),
                size=(cur_s, cur_s),
                color=disc_col,
                opacity=0.95 * e)
            st_w = max(1.5, 1.65 * k * sc)
            st_h = max(4.0, 12.0 * k * sc)
            w_th = st_w
            w_len = max(3.5, 8.2 * k * sc)
            s45 = 0.70710678
            l_ext = w_len + w_th * 0.5
            y_tip = cy - 5.1 * k * sc
            apex_y = y_tip - w_th * s45
            bui.imagewidget(
                edit=ws['arr_stem'],
                position=(cx - st_w * 0.5, y_tip - 0.15 * k * sc),
                size=(st_w, st_h),
                color=arrow_rgb,
                opacity=e)
            bui.imagewidget(
                edit=ws['arr_left'],
                position=(cx - l_ext * s45, apex_y + l_ext * s45),
                size=(l_ext, w_th),
                color=arrow_rgb,
                opacity=e)
            bui.imagewidget(
                edit=ws['arr_right'],
                position=(cx, apex_y),
                size=(l_ext, w_th),
                color=arrow_rgb,
                opacity=e)

            if unread_n > 0:
                badge_lbl = str(unread_n) if unread_n <= 9 else '9+'
                dx = cx - cur_s * 0.38
                dy = cy + cur_s * 0.38
                cs = dot_s * sc
                bui.imagewidget(edit=ws['cnt_bg'], position=(dx - cs * 0.5, dy - cs * 0.5), size=(cs, cs), opacity=0.98 * e)
                bui.textwidget(edit=ws['cnt_txt'], position=(dx, dy + 0.5), text=badge_lbl, scale=0.33 * k * sc, color=(1.0, 1.0, 1.0, e))
            else:
                bui.imagewidget(edit=ws['cnt_bg'], position=(-9000, -9000), opacity=0.0)
                bui.textwidget(edit=ws['cnt_txt'], position=(-9000, -9000), color=(1.0, 1.0, 1.0, 0.0))

            if hl_n > 0:
                hx = cx + cur_s * 0.38
                hy = cy + cur_s * 0.38
                hs = hl_s * sc
                hc_s = max(3.0, (hl_s - 3) * sc)
                bui.imagewidget(edit=ws['hl_bg'], position=(hx - hs * 0.5, hy - hs * 0.5), size=(hs, hs), color=hl_col, opacity=0.98 * e)
                bui.imagewidget(edit=ws['hl_core'], position=(hx - hc_s * 0.5, hy - hc_s * 0.5), size=(hc_s, hc_s), opacity=0.65 * e)
            else:
                bui.imagewidget(edit=ws['hl_bg'], position=(-9000, -9000), opacity=0.0)
                bui.imagewidget(edit=ws['hl_core'], position=(-9000, -9000), opacity=0.0)
        except Exception:
            pass

    def _step_notif_anim(self) -> None:
        p = float(getattr(self, '_nb_anim_prog', 0.0))
        tgt = float(getattr(self, '_nb_anim_target', 0.0))
        step = 0.11
        if abs(tgt - p) <= step:
            self._nb_anim_prog = tgt
            self._nb_anim_timer = None
            self._apply_notif_frame()
            return
        self._nb_anim_prog = p + (step if tgt > p else -step)
        self._apply_notif_frame()

    def _refresh_scroll_notif_ui(self, show_pop_label: Optional[str] = None) -> None:
        ws = getattr(self, '_scroll_notif_widgets', None)
        lay = getattr(self, '_notif_layout', None)
        if not ws or not lay:
            return
        unread_n = int(getattr(self, '_unread_msg_count', 0))
        scrolled_up = bool(getattr(self, '_user_scrolled_up', False))
        new_target = 1.0 if (scrolled_up or unread_n > 0) else 0.0
        self._nb_anim_target = new_target
        if abs(self._nb_anim_prog - new_target) > 0.01:
            if getattr(self, '_nb_anim_timer', None) is None:
                self._nb_anim_timer = babase.AppTimer(0.016, babase.WeakCallStrict(self._step_notif_anim), repeat=True)
        self._apply_notif_frame()

        hl_col = _apw_get_highlight_cfg()["color"]
        if show_pop_label is not None:
            try:
                if show_pop_label:
                    bui.imagewidget(edit=ws['pop_glow'], position=lay['pop_glow'], color=hl_col)
                    bui.buttonwidget(edit=ws['pop_btn'], position=lay['pop'], label=show_pop_label)
                else:
                    bui.imagewidget(edit=ws['pop_glow'], position=(-9000, -9000))
                    bui.buttonwidget(edit=ws['pop_btn'], position=(-9000, -9000))
            except Exception:
                pass

    def _show_hl_pop(self, item_obj: dict, matched_term: str) -> None:
        self._hl_pop_epoch += 1
        ep = self._hl_pop_epoch
        raw = str(item_obj.get("msg") or "")
        body = raw.split(":", 1)[1].strip() if ":" in raw else raw.strip()
        preview = body if len(body) <= 20 else (body[:18] + "..")
        lbl = f"✨ {matched_term}: {preview} ↗" if matched_term else f"✨ {preview} ↗"
        self._refresh_scroll_notif_ui(show_pop_label=lbl)
        babase.apptimer(2.8, babase.WeakCallStrict(self._expire_hl_pop, ep))

    def _expire_hl_pop(self, ep: int) -> None:
        if getattr(self, '_hl_pop_epoch', 0) != ep:
            return
        self._refresh_scroll_notif_ui(show_pop_label="")

    def _jump_to_bottom_and_clear(self) -> None:
        self._user_scrolled_up = False
        self._unread_msg_count = 0
        self._unread_hl_count = 0
        self._unread_hl_target = None
        self._hl_pop_epoch += 1
        self._scroll_to_bottom()
        self._refresh_scroll_notif_ui(show_pop_label="")

    def _jump_to_unread_highlight(self) -> None:
        target = getattr(self, '_unread_hl_target', None)
        items = getattr(self, '_chat_items', [])
        idx = -1
        if target is not None:
            for i, it in enumerate(items):
                if it is target:
                    idx = i
                    break
        self._hl_pop_epoch += 1
        self._unread_hl_count = 0
        self._unread_hl_target = None
        if 0 <= idx < len(items):
            self._select_chat_index(idx)
            self._refresh_scroll_notif_ui(show_pop_label="")
        else:
            self._jump_to_bottom_and_clear()

    def _scroll_to_bottom(self) -> None:
        if getattr(self, 'active_tab', 'chat') != "chat":
            return
        cw = getattr(self, '_columnwidget', None)
        if cw is None:
            return
        msgs = getattr(self, '_chat_texts_haxx', None)
        sp = getattr(self, '_chat_bottom_spacer', None)
        try:
            if msgs:
                bui.containerwidget(edit=cw, visible_child=msgs[-1])
            elif sp is not None:
                bui.containerwidget(edit=cw, visible_child=sp)
        except Exception:
            pass

    def _tick_tag_anim(self) -> None:
        targets = getattr(self, '_tag_anim_targets', None)
        if not targets or not getattr(self, '_root_widget', None):
            self._tag_anim_timer = None
            return
        now = time.monotonic()
        alive = []
        for halo_w, bparts, sid, idx in targets:
            try:
                col, op = _apw_eval_anim_rim(sid, now, offset=float(idx))
                bui.imagewidget(edit=halo_w, color=col, opacity=min(0.42, op * 0.38))
                for bp in bparts:
                    bui.imagewidget(edit=bp, color=col, opacity=op)
                alive.append((halo_w, bparts, sid, idx))
            except Exception:
                pass
        if alive:
            self._tag_anim_targets = alive
        else:
            self._tag_anim_targets = []
            self._tag_anim_timer = None

    def _toggle_header_name_mode(self) -> None:
        curr = getattr(self, '_header_name_mode', babase.app.config.get('APW_Header_Name_Mode', 'profile'))
        modes = ['profile', 'account', 'nickname']
        idx = (modes.index(curr) + 1) % len(modes) if curr in modes else 0
        nxt = modes[idx]
        self._header_name_mode = nxt
        babase.app.config['APW_Header_Name_Mode'] = nxt
        babase.app.config.commit()
        self._refresh_header_players(force=True)

    def _refresh_header_players(self, force: bool = False) -> None:
        hy = getattr(self, '_header_y', None)
        base_tab_y = getattr(self, '_base_tab_y', None)
        if hy is None or base_tab_y is None:
            return
        try:
            is_clay = (getattr(self, '_ui_style', 'glass') == 'clay')
            show_p = True
            show_upd = _apw_should_show_update_banner()
            roster = bs.get_game_roster() or []
            _apw_cache_roster_profiles(roster)
            header_name_mode = getattr(self, '_header_name_mode', babase.app.config.get('APW_Header_Name_Mode', 'profile'))
            nicks_cfg = babase.app.config.get('players nick', {})
            nicks_sig = tuple(sorted((str(k), str(v)) for k, v in nicks_cfg.items())) if isinstance(nicks_cfg, dict) else ()
            tag_style = _apw_get_tag_style()
            p_col, n_col = _apw_get_roster_colors()
            sig = (
                is_clay,
                show_p,
                show_upd,
                tag_style,
                tuple(p_col),
                tuple(n_col),
                _apw_update_state.get("remote_version", ""),
                header_name_mode,
                nicks_sig,
                tuple(
                    (
                        e.get('client_id'),
                        e.get('display_string'),
                        tuple((p.get('name_full') or p.get('name') or '') for p in (e.get('players') or [])),
                    )
                    for e in roster
                ),
            )
            if not force and getattr(self, '_header_players_sig', None) == sig:
                return
            self._header_players_sig = sig
            self._tag_anim_targets = []
            self._tag_anim_timer = None

            for w in getattr(self, '_header_players_widgets', []):
                try:
                    w.delete()
                except Exception:
                    pass
            self._header_players_widgets = []
            if getattr(self, '_header_refresh_gb', None) is not None:
                try:
                    self._header_refresh_gb.widget.delete()
                except Exception:
                    pass
                self._header_refresh_gb = None
            for w in getattr(self, '_header_players_box_borders', []):
                try:
                    w.delete()
                except Exception:
                    pass
            self._header_players_box_borders = []
            if getattr(self, '_header_players_box_bg', None) is not None:
                try:
                    self._header_players_box_bg.delete()
                except Exception:
                    pass
                self._header_players_box_bg = None
            for w in getattr(self, '_update_banner_widgets', []):
                try:
                    w.delete()
                except Exception:
                    pass
            self._update_banner_widgets = []
            self._update_banner_borders = []

            ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
            lx = self._left_x
            cw = self._scroll_width if is_clay else self._content_w
            p_col, _ = _apw_get_roster_colors()
            extra_h = 0

            k = getattr(self, '_ui_k', _apw_get_ui_element_scale())
            if show_p:
                n = len(roster)
                cols = 1 if n <= 1 else (2 if n == 2 else 3)
                rows = max(1, math.ceil(n / cols)) if n > 0 else 1
                row_h = round(21 * k)
                row_gap = round(5 * k)
                row_step = row_h + row_gap
                box_h = rows * row_h + max(0, rows - 1) * row_gap + round(6 * k)
                top_y = hy - 2
                box_y = top_y - box_h
                extra_h = box_h + round(6 * k)

                if not is_clay:
                    self._header_players_box_bg = _draw_panel_bg(
                        parent=self._root_widget,
                        x=lx, y=box_y, w=cw, h=box_h,
                        color=(0.01, 0.02, 0.05), opacity=0.52)
                    self._header_players_box_borders = _draw_border(
                        parent=self._root_widget,
                        x=lx, y=box_y, w=cw, h=box_h,
                        color=ol, opacity=0.45, thickness=1.2)

                    btn_w = round(24 * k)
                    btn_h = round(24 * k)
                    btn_x = lx + 4
                    btn_y = box_y + (box_h - btn_h) * 0.5
                    self._header_refresh_gb = GlassButton(
                        parent=self._root_widget,
                        position=(btn_x, btn_y),
                        size=(btn_w, btn_h),
                        label='',
                        bg_color=(0.10, 0.16, 0.24), opacity=0.58,
                        text_color=(0.80, 0.95, 1.0),
                        border=True, border_color=ol, border_opacity=0.75, border_thickness=1.0,
                        touch_border_scale=0.6,
                        on_activate_call=self._toggle_header_name_mode)
                    ref_ico_s = round(15 * k)
                    ref_ico = bui.imagewidget(
                        parent=self._root_widget,
                        position=(btn_x + (btn_w - ref_ico_s) * 0.5, btn_y + (btn_h - ref_ico_s) * 0.5),
                        size=(ref_ico_s, ref_ico_s),
                        texture=bui.gettexture('replayIcon'),
                        color=(0.86, 0.96, 1.0),
                        draw_controller=self._header_refresh_gb.widget)
                    self._header_players_widgets.extend([self._header_refresh_gb.widget, ref_ico])
                    left_pad = btn_w + 10
                    right_pad = 4
                else:
                    # Refresh button on the LEFT side of player pills (1:1 square icon)
                    btn_w = round(24 * k)
                    btn_h = round(24 * k)
                    btn_x = lx + 2
                    btn_y = box_y + (box_h - btn_h) * 0.5
                    r_v, g_v, b_v = self._bg_color
                    ref_clay_col = (max(0.16, r_v * 0.85), max(0.20, g_v * 0.85), max(0.20, b_v * 0.85))
                    ref_bw = bui.buttonwidget(
                        parent=self._root_widget,
                        position=(btn_x, btn_y),
                        size=(btn_w, btn_h),
                        button_type='square',
                        label='',
                        color=ref_clay_col,
                        autoselect=False,
                        extra_touch_border_scale=0.5,
                        on_activate_call=self._toggle_header_name_mode)
                    ref_ico_s = round(15 * k)
                    ref_ico = bui.imagewidget(
                        parent=self._root_widget,
                        position=(btn_x + (btn_w - ref_ico_s) * 0.5, btn_y + (btn_h - ref_ico_s) * 0.5),
                        size=(ref_ico_s, ref_ico_s),
                        texture=bui.gettexture('replayIcon'),
                        color=(0.90, 0.96, 1.0),
                        draw_controller=ref_bw)
                    self._header_players_widgets.extend([ref_bw, ref_ico])
                    left_pad = btn_w + 8
                    right_pad = 4

                if n == 0:
                    nw = bui.textwidget(
                        parent=self._root_widget,
                        position=(lx + left_pad + (cw - left_pad - right_pad) * 0.5, box_y + box_h * 0.5), size=(0, 0),
                        h_align='center', v_align='center',
                        text='No players connected', scale=0.50 * k,
                        color=(0.78, 0.86, 0.92) if is_clay else (0.62, 0.72, 0.84))
                    self._header_players_widgets.append(nw)
                else:
                    cell_w = (cw - left_pad - right_pad) / cols
                    for idx, entry in enumerate(roster):
                        cid = entry.get('client_id', -1)
                        v2_id = entry.get('display_string', 'Unknown')
                        ps = entry.get('players') or []
                        pn = ""
                        if ps:
                            pn = ", ".join(str(p.get('name') or p.get('name_full') or '').strip() for p in ps if (p.get('name') or p.get('name_full')))
                        if not pn:
                            acc_c = _apw_clean_name(v2_id)
                            aid_c = str(entry.get('account_id') or '').strip()
                            pn = (
                                _apw_profile_cache.get(f"cid:{cid}")
                                or (aid_c and _apw_profile_cache.get(f"aid:{aid_c}"))
                                or (acc_c and _apw_profile_cache.get(f"acc:{acc_c.lower()}"))
                                or ""
                            )

                        nick = nicks_cfg.get(v2_id) if isinstance(nicks_cfg, dict) and v2_id in nicks_cfg else ""

                        if header_name_mode == 'nickname':
                            pname = nick if nick else 'No Nick'
                        elif header_name_mode == 'account':
                            pname = v2_id if v2_id else (pn or 'Unknown')
                        else:  # 'profile'
                            pname = pn if pn else (v2_id or 'Unknown')

                        is_host = (cid == -1)
                        r_i = idx // cols
                        c_i = idx % cols
                        bx = lx + left_pad + c_i * cell_w + 2
                        by = (top_y - 3) - row_h - r_i * row_step
                        disp = f"\ue027 {pname}" if is_host else pname
                        hit = bui.buttonwidget(
                            parent=self._root_widget,
                            position=(bx, by), size=(cell_w - 4, row_h),
                            texture=bui.gettexture('empty'), label='', color=(1, 1, 1),
                            autoselect=True, extra_touch_border_scale=0.35)
                        pill_widgets, _ = _apw_draw_player_pill(
                            parent=self._root_widget,
                            bx=bx, by=by, cell_w=cell_w, row_h=row_h,
                            disp=disp, style_id=tag_style, is_host=is_host,
                            t_scale=0.52 * k, draw_controller=hit,
                            anim_list=self._tag_anim_targets, anim_idx=idx,
                            text_color=(n_col if header_name_mode == 'nickname' else p_col))
                        bui.buttonwidget(
                            edit=hit,
                            on_activate_call=babase.CallPartial(self._on_header_player_press, cid, is_host, hit))
                        self._header_players_widgets.append(hit)
                        self._header_players_widgets.extend(pill_widgets)
                    if self._tag_anim_targets:
                        self._tag_anim_timer = babase.AppTimer(0.06, babase.WeakCallStrict(self._tick_tag_anim), repeat=True)

            if is_clay:
                cur_top = hy - extra_h
                upd_extra = 0
                if show_upd:
                    upd_h = round(30 * k)
                    upd_y = cur_top - upd_h - 2
                    upd_extra = upd_h + 6
                    u_cw = round(30 * k)
                    u_gw = round(64 * k)
                    u_uw = round(70 * k)
                    rver = _apw_update_state.get("remote_version") or "New"
                    utxt = bui.textwidget(
                        parent=self._root_widget,
                        position=(lx + 6, upd_y + upd_h * 0.5), size=(0, 0),
                        h_align='left', v_align='center',
                        text=f"🔔 Update v{rver} available!",
                        scale=0.52 * k, color=(1.0, 0.92, 0.42), maxwidth=cw - (u_cw + u_gw + u_uw + 26))
                    u_cls = bui.buttonwidget(
                        parent=self._root_widget, position=(lx + cw - u_cw - 2, upd_y + 2), size=(u_cw, upd_h - 4),
                        button_type='square', label='✕', text_scale=0.65 * k,
                        color=(0.65, 0.22, 0.22), textcolor=(1, 0.9, 0.9),
                        extra_touch_border_scale=0.4,
                        on_activate_call=self._dismiss_update_banner)
                    u_gh = bui.buttonwidget(
                        parent=self._root_widget, position=(lx + cw - u_cw - u_gw - 8, upd_y + 2), size=(u_gw, upd_h - 4),
                        button_type='square', label='GitHub', text_scale=0.55 * k,
                        color=(0.24, 0.42, 0.65), textcolor=(0.90, 0.96, 1.0),
                        extra_touch_border_scale=0.4,
                        on_activate_call=self._open_github_repo)
                    u_up = bui.buttonwidget(
                        parent=self._root_widget, position=(lx + cw - u_cw - u_gw - u_uw - 14, upd_y + 2), size=(u_uw, upd_h - 4),
                        button_type='square', label='Update', text_scale=0.58 * k,
                        color=(0.20, 0.56, 0.30), textcolor=(0.90, 1.0, 0.92),
                        extra_touch_border_scale=0.4,
                        on_activate_call=self._start_manual_update_install)
                    self._update_banner_widgets.extend([utxt, u_cls, u_gh, u_up])

                self._scroll_top = cur_top - upd_extra - 2
                sb = self._full_scroll_bottom
                bui.scrollwidget(
                    edit=self._scrollwidget,
                    position=(lx, sb),
                    size=(self._scroll_width, max(60, self._scroll_top - sb)))
                if not getattr(self, '_user_scrolled_up', False) and self._is_chat_at_bottom():
                    self._scroll_to_bottom()
                    babase.apptimer(0.05, babase.WeakCallStrict(self._maybe_scroll_to_bottom))
                    babase.apptimer(0.15, babase.WeakCallStrict(self._maybe_scroll_to_bottom))
                return

            cur_top = hy - extra_h
            upd_extra = 0
            if show_upd:
                upd_h = round(28 * k)
                upd_y = cur_top - upd_h - 2
                upd_extra = upd_h + 4
                ubg = _draw_panel_bg(
                    parent=self._root_widget,
                    x=lx, y=upd_y, w=cw, h=upd_h,
                    color=(0.06, 0.14, 0.22), opacity=0.88)
                ubdrs = _draw_border(
                    parent=self._root_widget,
                    x=lx, y=upd_y, w=cw, h=upd_h,
                    color=(0.35, 0.92, 1.0), opacity=0.78, thickness=1.2)
                self._update_banner_widgets.append(ubg)
                self._update_banner_widgets.extend(ubdrs)
                self._update_banner_borders = list(ubdrs)

                u_cw = round(24 * k)
                u_gw = round(60 * k)
                u_uw = round(64 * k)
                rver = _apw_update_state.get("remote_version") or "New"
                utxt = bui.textwidget(
                    parent=self._root_widget,
                    position=(lx + 10, upd_y + upd_h * 0.5), size=(0, 0),
                    h_align='left', v_align='center',
                    text=f"🔔 Update v{rver} available!",
                    scale=0.50 * k, color=(1.0, 0.90, 0.42), maxwidth=cw - (u_cw + u_gw + u_uw + 28))
                u_cls = GlassButton(
                    parent=self._root_widget, position=(lx + cw - u_cw - 4, upd_y + 3), size=(u_cw, upd_h - 6),
                    label='✕', text_scale=0.55 * k,
                    bg_color=(0.24, 0.10, 0.12), opacity=0.60,
                    text_color=(1.0, 0.55, 0.55),
                    border=True, border_color=(1.0, 0.42, 0.45), border_opacity=0.80, border_thickness=1.0,
                    on_activate_call=self._dismiss_update_banner)
                u_gh = GlassButton(
                    parent=self._root_widget, position=(lx + cw - u_cw - u_gw - 8, upd_y + 3), size=(u_gw, upd_h - 6),
                    label='GitHub', text_scale=0.45 * k,
                    bg_color=(0.12, 0.24, 0.40), opacity=0.62,
                    text_color=(0.82, 0.94, 1.0),
                    border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.78, border_thickness=1.0,
                    on_activate_call=self._open_github_repo)
                u_up = GlassButton(
                    parent=self._root_widget, position=(lx + cw - u_cw - u_gw - u_uw - 12, upd_y + 3), size=(u_uw, upd_h - 6),
                    label='Update', text_scale=0.46 * k,
                    bg_color=(0.12, 0.38, 0.22), opacity=0.68,
                    text_color=(0.86, 1.0, 0.88),
                    border=True, border_color=ol, border_opacity=0.88, border_thickness=1.0,
                    on_activate_call=self._start_manual_update_install)
                self._update_banner_widgets.extend([utxt, u_cls, u_gh, u_up])

            t = 1.5
            self._scroll_top = cur_top - 4 - upd_extra
            sb = self._full_scroll_bottom + 2
            scroll_h = max(60, self._scroll_top - sb)

            bui.imagewidget(edit=self._scroll_bg, position=(lx, sb), size=(cw, scroll_h))
            scb = getattr(self, '_scroll_borders', [])
            if len(scb) == 4:
                bui.imagewidget(edit=scb[0], position=(lx, sb + scroll_h - t), size=(cw, t))
                bui.imagewidget(edit=scb[1], position=(lx, sb), size=(cw, t))
                bui.imagewidget(edit=scb[2], position=(lx, sb), size=(t, scroll_h))
                bui.imagewidget(edit=scb[3], position=(lx + cw - t, sb), size=(t, scroll_h))
            bui.scrollwidget(
                edit=self._scrollwidget,
                position=(lx, sb),
                size=(self._scroll_width, scroll_h))
            if not getattr(self, '_user_scrolled_up', False) and self._is_chat_at_bottom():
                self._scroll_to_bottom()
                babase.apptimer(0.05, babase.WeakCallStrict(self._maybe_scroll_to_bottom))
                babase.apptimer(0.15, babase.WeakCallStrict(self._maybe_scroll_to_bottom))
        except Exception:
            pass

    def _maybe_scroll_to_bottom_init(self) -> None:
        if not getattr(self, '_user_scrolled_up', False) and time.monotonic() >= float(getattr(self, '_nav_scroll_hold_until', 0.0)):
            self._scroll_to_bottom()

    def _maybe_scroll_to_bottom(self) -> None:
        if not getattr(self, '_user_scrolled_up', False) and time.monotonic() >= float(getattr(self, '_nav_scroll_hold_until', 0.0)) and self._is_chat_at_bottom():
            self._scroll_to_bottom()

    def _update(self) -> None:
        self._refresh_input_ping_hint()
        can_alert = bool(getattr(self, '_opened_scrolled', False))
        self._sync_missing_chats(play_alert=can_alert, live=can_alert)
        if not can_alert:
            self._opened_scrolled = True
            self._scroll_to_bottom()
        new_roster = bs.get_game_roster()
        _apw_cache_roster_profiles(new_roster)
        if new_roster != self._roster:
            self._roster = new_roster
            self._refresh_header_players()
        else:
            self._refresh_header_players()

    def _render_players_tab(self):
        for child in self._columnwidget.get_children():
            child.delete()
        self._roster_widgets.clear()

        roster = bs.get_game_roster() or []
        self._tab_players.set_text(f"👥 Roster ({len(roster)})")
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))

        if not roster:
            bui.textwidget(
                parent=self._columnwidget, size=(self._scroll_width, 60),
                h_align='center', v_align='center',
                text='No players connected', color=(0.6, 0.6, 0.6), scale=0.75)
            return

        for entry in roster:
            cid = entry.get('client_id', -1)
            v2_id = entry.get('display_string', 'Unknown')
            players = entry.get('players', [])
            if players:
                p_names = [str(p.get('name_full') or p.get('name') or '').strip() for p in players]
                p_names = [x for x in p_names if x]
                name = ", ".join(p_names) if p_names else v2_id
            else:
                name = v2_id
            is_host = (cid == -1)

            nick = self._get_nick(v2_id)
            display_title = f"{name} ({nick})" if nick != "add nick" else name

            row_h = 54
            row_w = self._scroll_width - 8
            row = bui.containerwidget(parent=self._columnwidget, size=(row_w, row_h), background=False)

            bui.imagewidget(
                parent=row, size=(row_w, row_h - 4), position=(0, 2),
                texture=bui.gettexture('softRect'), opacity=0.28 if is_host else 0.22,
                color=(0.10, 0.45, 0.28) if is_host else (0.14, 0.22, 0.34))
            _draw_border(
                row, 0, 2, row_w, row_h - 4,
                color=(0.45, 1.0, 0.55) if is_host else ol,
                opacity=0.45 if is_host else 0.22, thickness=1.0)

            prefix = '\ue027 ' if is_host else ''
            player_col, nick_col = _apw_get_roster_colors()
            name_str = f"{prefix}{name}"
            has_nick = bool(nick and nick != "add nick")
            avail_w = row_w - 186

            if has_nick:
                name_max_w = max(80, avail_w - 75)
                nw = bui.textwidget(
                    parent=row, position=(12, 34), size=(0, 0),
                    h_align='left', v_align='center',
                    text=babase.Lstr(value=name_str),
                    color=(1.0, 0.9, 0.4) if is_host else player_col,
                    scale=0.68, maxwidth=name_max_w,
                    selectable=True, click_activate=True)
                bui.textwidget(
                    edit=nw,
                    on_activate_call=babase.CallPartial(self._on_player_name_press, cid, is_host, nw))
                try:
                    raw_w = float(bui.get_string_width(name_str, suppress_warning=True)) * 0.68
                except Exception:
                    raw_w = len(name_str) * 8.5
                drawn_name_w = min(float(name_max_w), raw_w)
                nick_x = 12 + drawn_name_w + 6
                nick_max_w = max(32, avail_w - drawn_name_w - 6)
                bui.textwidget(
                    parent=row, position=(nick_x, 34), size=(0, 0),
                    h_align='left', v_align='center',
                    text=babase.Lstr(value=f"({nick})"),
                    color=nick_col,
                    scale=0.62, maxwidth=nick_max_w)
            else:
                nw = bui.textwidget(
                    parent=row, position=(12, 34), size=(0, 0),
                    h_align='left', v_align='center',
                    text=babase.Lstr(value=name_str),
                    color=(1.0, 0.9, 0.4) if is_host else player_col,
                    scale=0.68, maxwidth=avail_w,
                    selectable=True, click_activate=True)
                bui.textwidget(
                    edit=nw,
                    on_activate_call=babase.CallPartial(self._on_player_name_press, cid, is_host, nw))

            cid_tag = "HOST" if is_host else f"CID: {cid}"
            bui.textwidget(
                parent=row, position=(12, 15), size=(0, 0),
                h_align='left', v_align='center',
                text=f"ID: {v2_id} • {cid_tag}", color=(0.62, 0.78, 0.94),
                scale=0.46, maxwidth=row_w - 186)

            GlassButton(
                parent=row, position=(row_w - 174, (row_h - 28) // 2),
                size=(34, 28), label='🛠️', text_scale=0.58,
                bg_color=(0.18, 0.24, 0.36), opacity=0.45,
                text_color=(1.0, 0.90, 0.55),
                border=True, border_color=(0.85, 0.75, 0.35), border_opacity=0.70, border_thickness=1.1,
                on_activate_call=babase.CallPartial(self._on_party_member_commands_press, cid, is_host, row))

            info_gb = GlassButton(
                parent=row, position=(row_w - 134, (row_h - 28) // 2),
                size=(50, 28), label='Info', text_scale=0.58,
                bg_color=(0.10, 0.32, 0.46), opacity=0.42,
                text_color=(0.75, 0.96, 1.0),
                border=True, border_color=(0.35, 0.85, 1.0), border_opacity=0.75, border_thickness=1.2)
            info_gb.set_on_activate(
                babase.CallPartial(self._on_player_info_press, cid, info_gb.widget))

            GlassButton(
                parent=row, position=(row_w - 78, (row_h - 28) // 2),
                size=(70, 28), label='Actions', text_scale=0.58,
                bg_color=(0.18, 0.32, 0.48), opacity=0.42,
                text_color=(0.90, 0.95, 1.0),
                border=True, border_color=ol, border_opacity=0.70, border_thickness=1.2,
                on_activate_call=babase.CallPartial(self._on_party_member_press, cid, is_host, row))

    def _resolve_player_names(self, client_id: int) -> Tuple[str, str, str]:
        """Return (profile_name, account_tag_with_icon, nickname) for a client_id."""
        roster = bs.get_game_roster() or []
        _apw_cache_roster_profiles(roster)
        acc_raw = ""
        acc_clean = ""
        acc_icon = ""
        aid = ""
        prof_name = ""
        nick = ""
        spec_s = ""
        for entry in roster:
            if entry.get("client_id") == client_id:
                acc_raw = str(entry.get("display_string") or "").strip()
                acc_clean = _apw_clean_name(acc_raw)
                acc_icon = _apw_extract_depiction_icon(entry)
                aid = str(entry.get("account_id") or "").strip()
                spec_s = str(entry.get("spec_string") or "")
                ps = entry.get("players") or []
                if ps:
                    p_names = [str(p.get("name") or p.get("name_full") or "").strip() for p in ps]
                    p_names = [_apw_clean_name(x) or x for x in p_names if x]
                    prof_name = ", ".join(x for x in p_names if x)
                break

        if not prof_name:
            prof_name = (
                _apw_profile_cache.get(f"cid:{client_id}", "")
                or (aid and _apw_profile_cache.get(f"aid:{aid}", ""))
                or (acc_clean and _apw_profile_cache.get(f"acc:{acc_clean.lower()}", ""))
                or ""
            )
        if not prof_name and spec_s:
            try:
                sp = json.loads(spec_s)
                if isinstance(sp, dict):
                    cand = _apw_clean_name(sp.get("sn") or "")
                    if cand and cand.lower() != acc_clean.lower():
                        prof_name = cand
            except Exception:
                pass

        nicks = babase.app.config.get('players nick', {})
        if isinstance(nicks, dict):
            for k_try in (acc_raw, f"\ue048{acc_clean}" if acc_clean else "", acc_clean):
                if not k_try:
                    continue
                raw_nick = nicks.get(k_try)
                if raw_nick and raw_nick != "add nick":
                    nick = str(raw_nick).strip()
                    break

        final_acc = f"{acc_icon}{acc_clean}" if (acc_icon and acc_clean) else (acc_raw or acc_clean or "Player")
        final_prof = prof_name
        final_nick = nick
        return final_prof, final_acc, final_nick

    def _open_player_mention_picker(self, client_id: int, origin_widget: Optional[bui.Widget] = None) -> None:
        """Open 3-way Mention picker showing Profile Name, V2 Tag (with V2 icon), and Nickname."""
        prof, acc, nick = self._resolve_player_names(client_id)
        self._popup_party_member_client_id = client_id
        self._popup_type = "partyMemberMentionSelect"
        origin = origin_widget if origin_widget is not None else self._root_widget
        AlphaPopupMenu(
            position=origin.get_screen_space_center(),
            choices=["mention_profile", "mention_account", "mention_nick"],
            choices_display=[
                babase.Lstr(value=prof if prof else "No Profile"),
                babase.Lstr(value=acc),
                babase.Lstr(value=nick if nick else "No Nick"),
            ],
            current_choice="mention_profile" if prof else "mention_account",
            delegate=self)

    def _open_player_quick_menu(self, client_id: int, is_host: bool, widget: Optional[bui.Widget] = None) -> None:
        """Open full player actions menu on player name tap (Mention first, Kick Vote last)."""
        origin = widget if widget is not None else self._root_widget
        self._popup_party_member_client_id = client_id
        self._popup_party_member_is_host = is_host
        self._popup_type = "partyMemberNamePress"

        account = self._getObjectByID("account", client_id) or ""
        is_chat_muted = any(
            m == account or _apw_clean_name(m) == _apw_clean_name(account)
            for m in muted_chat_names
        ) if account else False

        try:
            aid = str(_apw_resolve_aid(client_id=client_id, v2_id=account, is_self=is_host) or "")
        except Exception:
            aid = ""
        ag_map = _apw_get_autogreet_players()
        in_ag = _apw_find_autogreet_key(aid, account, ag_map) is not None

        kick_cid_label = f"Kick ({client_id})" if (client_id is not None and client_id >= 0) else "Kick (Host)"

        choices = [
            "kick_vote",
            "mention_menu",
            "kick_cmd",
            "commands",
            "mute_chat",
            "toggle_autogreet",
            "complaint",
            "info",
        ]
        choices_display = [
            babase.Lstr(value="Vote to Kick"),
            babase.Lstr(value="Mention"),
            babase.Lstr(value=kick_cid_label),
            babase.Lstr(value="Custom Cmd"),
            babase.Lstr(value="Unmute Chat" if is_chat_muted else "Mute Chat"),
            babase.Lstr(value="Remove Auto Greet" if in_ag else "Add Auto Greet"),
            _getTransText("complaint", isBaLstr=True),
            babase.Lstr(value="Player Info"),
        ]

        AlphaPopupMenu(
            position=origin.get_screen_space_center(),
            choices=choices,
            choices_display=choices_display,
            current_choice="kick_vote", delegate=self)

    def _on_player_name_press(self, client_id: int, is_host: bool, widget: Optional[bui.Widget] = None) -> None:
        """Triggered when tapping a player's name in Roster."""
        self._open_player_quick_menu(client_id, is_host, widget)

    def _execute_kick_action(self, client_id: int, is_host: bool) -> None:
        """Execute kick vote or direct host kick matching native BombSquad logic."""
        if is_host or client_id == -1:
            try:
                bui.getsound('error').play()
            except Exception:
                pass
            bui.screenmessage("Cannot kick host.", color=(1.0, 0.35, 0.35))
            return

        try:
            classic = bui.app.classic
            kick_request = classic.host_ui.get_kick_request(client_id) if (classic and hasattr(classic, 'host_ui')) else None
            if kick_request is not None:
                from bauiv1lib.hostdocui import show_host_docui_window
                import bacommon.hostui as hui
                import bacommon.docui.v2 as dui2
                from bacommon.langstr import LangStrSpecValue
                self.close()
                show_host_docui_window(
                    hui.Button(
                        label=LangStrSpecValue.literal(''),
                        placement=hui.ButtonPlacement.PARTY_MENU,
                        request=kick_request,
                        layout=dui2.WindowLayout.WIDE,
                    )
                )
                return
        except Exception:
            pass

        try:
            result = bs.disconnect_client(client_id, ban_time=5 * 60)
            if not result:
                try:
                    bui.getsound('error').play()
                except Exception:
                    pass
                bui.screenmessage("Kick vote not available.", color=(1.0, 0.40, 0.40))
        except Exception:
            babase.print_exception("[APW] Kick vote execution error")

    def _on_header_player_press(self, client_id: int, is_host: bool, widget: Optional[bui.Widget] = None) -> None:
        """Click handler for member tags under Party Name: Mention first, all tools, Kick Vote last."""
        self._open_player_quick_menu(client_id, is_host, widget)

    def _on_player_info_press(self, client_id: int, widget: Optional[bui.Widget] = None) -> None:
        """Open BombSquad 1.8+ Host DocUI Player Page directly; fall back cleanly on older hosts."""
        origin = widget if widget is not None else self._root_widget

        try:
            classic = bui.app.classic
            if classic is not None and hasattr(classic, 'host_ui'):
                browse = classic.host_ui.get_client_page_browse(client_id)
                if browse is None and hasattr(classic.host_ui, 'get_client_page'):
                    browse = classic.host_ui.get_client_page(client_id)
                if browse is not None:
                    from bauiv1lib.hostdocui import show_host_docui_page
                    show_host_docui_page(browse, origin_widget=origin)
                    self.close()
                    return
        except Exception:
            babase.print_exception("[APW] Host DocUI open failed")

        entry = None
        for r in (bs.get_game_roster() or []):
            if r.get('client_id') == client_id:
                entry = r
                break
        if entry is None:
            bui.screenmessage('Player no longer in party.', color=(1, 0.5, 0.3))
            return
        self._open_alpha_player_info_modal(entry)

    def _open_alpha_player_info_modal(self, entry: Dict[str, Any]) -> None:
        """Sleek Cyber-Glass Player Info Inspector with live BombSquad account lookup."""
        cid = entry.get('client_id', -1)
        v2_id = entry.get('display_string', 'Unknown')
        players = entry.get('players', [])
        name = players[0].get('name_full', v2_id) if players else v2_id
        is_host = (cid == -1)
        nick = self._get_nick(v2_id)

        account_id = _apw_resolve_aid(client_id=cid, v2_id=v2_id, is_self=is_host)

        mutual_count = 0
        try:
            if os.path.isfile(MutualServerFile):
                with open(MutualServerFile, 'r', encoding='utf-8') as f:
                    mdata = json.loads(f.read() or '{}')
                if v2_id in mdata and isinstance(mdata[v2_id], list):
                    mutual_count = len(mdata[v2_id])
        except Exception:
            pass

        c_width, c_height = 420, 355
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.6 if uiscale is babase.UIScale.SMALL else
                   1.25 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.95)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.85, thickness=1.5)

        def _close():
            try:
                bui.getsound('swish').play()
            except Exception:
                pass
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(
            parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        role_txt = "👑 HOST" if is_host else f"👤 CLIENT #{cid}"
        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 20), size=(0, 0),
            h_align='center', v_align='center',
            text=f"ℹ️ Player Info • {name}", scale=0.80, maxwidth=c_width - 80,
            color=(0.98, 1.0, 0.65))

        GlassButton(
            parent=cnt, position=(c_width - 34, c_height - 34), size=(26, 26),
            label='✕', text_scale=0.8, bg_color=(0.18, 0.08, 0.09), opacity=0.35,
            text_color=(1.0, 0.50, 0.50), border=True, border_color=(1.0, 0.40, 0.45),
            border_opacity=0.80, border_thickness=1.2, on_activate_call=_close)

        card_x, card_y, card_w, card_h = 8, c_height - 138, c_width - 16, 94
        _draw_panel_bg(cnt, card_x, card_y, card_w, card_h, color=(0.08, 0.12, 0.18), opacity=0.55)
        _draw_border(cnt, card_x, card_y, card_w, card_h, color=ol, opacity=0.45, thickness=1.0)

        nick_disp = nick if nick != "add nick" else "None set"
        info_lines = [
            (f"Role: {role_txt}   |   Mutual Servers: {mutual_count}", (0.45, 0.95, 0.65)),
            (f"Display / V2 Tag: {v2_id}", (0.85, 0.94, 1.0)),
            (f"Account ID: {account_id or 'Local / Unavailable'}", (0.68, 0.82, 0.98)),
            (f"Custom Nickname: {nick_disp}", (1.0, 0.85, 0.45)),
        ]
        for idx_l, (ltxt, lcol) in enumerate(info_lines):
            bui.textwidget(
                parent=cnt, position=(card_x + 10, card_y + card_h - 16 - idx_l * 21),
                size=(0, 0), h_align='left', v_align='center',
                text=ltxt, scale=0.54, color=lcol, maxwidth=card_w - 20)

        stats_x, stats_y, stats_w, stats_h = 8, 50, c_width - 16, card_y - 56
        _draw_panel_bg(cnt, stats_x, stats_y, stats_w, stats_h, color=(0.04, 0.06, 0.10), opacity=0.55)
        _draw_border(cnt, stats_x, stats_y, stats_w, stats_h, color=ol, opacity=0.40, thickness=1.0)

        fallback_txt = (
            "Host DocUI page not offered by this server (1.7 / custom protocol)."
            if not account_id else
            f"Resolved Account ID: {account_id}\nHost DocUI page not offered by this server."
        )
        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, stats_y + stats_h * 0.5),
            size=(0, 0), h_align='center', v_align='center',
            text=fallback_txt,
            scale=0.50, color=(0.68, 0.80, 0.92), maxwidth=stats_w - 20)

        btn_y = 8
        btn_h = 34
        bw = (c_width - 28) / 3
        weak_self = weakref.ref(self)

        def _copy_id():
            target_copy = str(account_id or v2_id)
            if bui.clipboard_is_supported():
                bui.clipboard_set_text(target_copy)
                bui.screenmessage(f'Copied ID: {target_copy}', color=(0.4, 1.0, 0.4))

        def _mention():
            inst = weak_self()
            _close()
            if inst is not None:
                inst._open_player_mention_picker(cid, inst._root_widget)

        def _open_official():
            inst = weak_self()
            try:
                _close()
                if bui.app.classic is not None and hasattr(bui.app.classic, 'host_ui'):
                    browse = bui.app.classic.host_ui.get_client_page_browse(cid)
                    if browse is not None:
                        from bauiv1lib.hostdocui import show_host_docui_page
                        show_host_docui_page(browse)
                        if inst is not None:
                            inst.close()
                        return
                from bauiv1lib.account.viewer import AccountViewerWindow
                if account_id and account_id.startswith('pb-'):
                    AccountViewerWindow(account_id=account_id)
                else:
                    bui.screenmessage('Original Host DocUI is unavailable on this 1.7 server.', color=(1, 0.65, 0.35))
            except Exception as e:
                bui.screenmessage(f'Unavailable: {e}', color=(1, 0.4, 0.4))

        GlassButton(
            parent=cnt, position=(8, btn_y), size=(bw, btn_h),
            label='📋 Copy ID', text_scale=0.58,
            bg_color=(0.12, 0.22, 0.34), opacity=0.45,
            border=True, border_color=ol, border_opacity=0.70, border_thickness=1.2,
            on_activate_call=_copy_id)

        GlassButton(
            parent=cnt, position=(14 + bw, btn_y), size=(bw, btn_h),
            label='@ Mention', text_scale=0.58,
            bg_color=(0.12, 0.32, 0.22), opacity=0.45,
            border=True, border_color=ol, border_opacity=0.70, border_thickness=1.2,
            on_activate_call=_mention)

        GlassButton(
            parent=cnt, position=(20 + bw * 2, btn_y), size=(bw, btn_h),
            label='🌐 Full Profile', text_scale=0.58,
            bg_color=(0.18, 0.22, 0.42), opacity=0.45,
            border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.75, border_thickness=1.2,
            on_activate_call=_open_official)

    def _render_servers_tab(self):
        for child in self._columnwidget.get_children():
            child.delete()

        servers = self._get_saved_servers()
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))

        top_row = bui.containerwidget(parent=self._columnwidget, size=(self._scroll_width - 8, 38), background=False)
        btn_w3 = (self._scroll_width - 28) // 3
        GlassButton(
            parent=top_row, position=(4, 3),
            size=(btn_w3, 32),
            label='⭐ Save Server', text_scale=0.58,
            bg_color=(0.14, 0.42, 0.25), opacity=0.48,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.2,
            on_activate_call=self._save_current_server_direct)

        GlassButton(
            parent=top_row,
            position=(10 + btn_w3, 3),
            size=(btn_w3, 32),
            label='➕ Add Server', text_scale=0.58,
            bg_color=(0.14, 0.32, 0.52), opacity=0.45,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.2,
            on_activate_call=self._open_add_server_window)

        GlassButton(
            parent=top_row,
            position=(16 + btn_w3 * 2, 3),
            size=(btn_w3, 32),
            label='🕒 History', text_scale=0.58,
            bg_color=(0.24, 0.24, 0.44), opacity=0.48,
            border=True, border_color=(0.55, 0.80, 1.0), border_opacity=0.75, border_thickness=1.2,
            on_activate_call=self._open_server_history_window)

        if not servers:
            bui.textwidget(
                parent=self._columnwidget, size=(self._scroll_width, 80),
                h_align='center', v_align='center',
                text='No saved servers yet.\nClick above to bookmark your current game!',
                color=(0.6, 0.6, 0.6), scale=0.7)
            return

        ordered_servers = sorted(enumerate(servers), key=lambda pr: (0 if pr[1].get('pinned') else 1, pr[0]))
        for orig_idx, srv in ordered_servers:
            srv_name = srv.get('name', 'Server')
            srv_addr = srv.get('addr', '?')
            srv_port = srv.get('port', 43210)
            is_pinned = bool(srv.get('pinned', False))

            s_row = bui.containerwidget(parent=self._columnwidget, size=(self._scroll_width - 8, 50), background=False)
            bui.imagewidget(
                parent=s_row, size=(self._scroll_width - 8, 46), position=(0, 2),
                texture=bui.gettexture('softRect'), opacity=0.28 if is_pinned else 0.22,
                color=(0.18, 0.14, 0.06) if is_pinned else (0.10, 0.16, 0.24))
            _draw_border(s_row, 0, 2, self._scroll_width - 8, 46,
                         color=(1.0, 0.85, 0.35) if is_pinned else ol,
                         opacity=0.45 if is_pinned else 0.25, thickness=1.0)

            bui.textwidget(
                parent=s_row, position=(12, 33), size=(0, 0),
                h_align='left', v_align='center',
                text=f"📌 {srv_name}" if is_pinned else srv_name,
                color=(1, 0.96, 0.65) if is_pinned else (1, 1, 0.8),
                scale=0.72, maxwidth=self._scroll_width - 204)

            bui.textwidget(
                parent=s_row, position=(12, 15), size=(0, 0),
                h_align='left', v_align='center',
                text=f"{srv_addr}:{srv_port}", color=(0.6, 0.78, 0.94), scale=0.52)

            GlassButton(
                parent=s_row, position=(self._scroll_width - 188, 11),
                size=(56, 28), label='Join', text_scale=0.58,
                bg_color=(0.14, 0.45, 0.25), opacity=0.48,
                border=True, border_color=(0.35, 1.0, 0.55), border_opacity=0.75, border_thickness=1.2,
                on_activate_call=babase.CallPartial(self._direct_connect, srv_addr, srv_port))

            GlassButton(
                parent=s_row, position=(self._scroll_width - 126, 11),
                size=(42, 28), label='📌', text_scale=0.58,
                bg_color=(0.48, 0.38, 0.12) if is_pinned else (0.16, 0.22, 0.32), opacity=0.58,
                border=True, border_color=(1.0, 0.85, 0.35) if is_pinned else ol, border_opacity=0.75, border_thickness=1.2,
                on_activate_call=babase.CallPartial(self._toggle_saved_server_pin, orig_idx))

            GlassButton(
                parent=s_row, position=(self._scroll_width - 78, 11),
                size=(60, 28), label='Delete', text_scale=0.58,
                bg_color=(0.45, 0.14, 0.16), opacity=0.48,
                border=True, border_color=(1.0, 0.40, 0.45), border_opacity=0.75, border_thickness=1.2,
                on_activate_call=babase.CallPartial(self._delete_saved_server, orig_idx))

    def _open_saved_servers_window(self) -> None:
        """Modal Saved Servers manager (used by Clay outside ★ button)."""
        uiscale = bui.app.ui_v1.uiscale
        is_clay = (_apw_get_ui_style() == 'clay')
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        c_width, c_height = 528, 400
        r, g, b = self._bg_color
        clay_bg = (max(0.18, r * 0.78), max(0.22, g * 0.78), max(0.20, b * 0.78))
        weak_self = weakref.ref(self)

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.46 if uiscale is babase.UIScale.SMALL else
                   1.18 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=clay_bg if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        if not is_clay:
            _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.96)
            _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.85, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 24), size=(0, 0),
            h_align='center', v_align='center',
            text='★ Saved Servers', scale=0.90, color=(1.0, 0.90, 0.35))

        top_y = c_height - 78
        half_w = (c_width - 48) // 2

        def _save_curr():
            inst = weak_self()
            if inst is not None:
                inst._save_current_server_direct()

        def _add_srv():
            inst = weak_self()
            if inst is not None:
                inst._open_add_server_window()

        if is_clay:
            bui.buttonwidget(
                parent=cnt, position=(18, top_y), size=(half_w, 38),
                button_type='square', label='★ Save This Server', text_scale=0.68,
                color=(0.20, 0.52, 0.30), textcolor=(0.92, 1.0, 0.92),
                extra_touch_border_scale=0.35, on_activate_call=_save_curr)
            bui.buttonwidget(
                parent=cnt, position=(30 + half_w, top_y), size=(half_w, 38),
                button_type='square', label='+ Add Server', text_scale=0.68,
                color=(0.22, 0.38, 0.62), textcolor=(0.90, 0.96, 1.0),
                extra_touch_border_scale=0.35, on_activate_call=_add_srv)
        else:
            GlassButton(
                parent=cnt, position=(18, top_y), size=(half_w, 38),
                label='★ Save This Server', text_scale=0.62,
                bg_color=(0.14, 0.42, 0.25), opacity=0.52,
                border=True, border_color=ol, border_opacity=0.75, border_thickness=1.2,
                on_activate_call=_save_curr)
            GlassButton(
                parent=cnt, position=(30 + half_w, top_y), size=(half_w, 38),
                label='+ Add Server', text_scale=0.62,
                bg_color=(0.14, 0.32, 0.52), opacity=0.52,
                border=True, border_color=ol, border_opacity=0.75, border_thickness=1.2,
                on_activate_call=_add_srv)

        lx, ly, lw, lh = 14, 64, c_width - 28, c_height - 150
        if not is_clay:
            _draw_panel_bg(cnt, lx, ly, lw, lh, color=(0.03, 0.05, 0.08), opacity=0.78)
            _draw_border(cnt, lx, ly, lw, lh, color=ol, opacity=0.45, thickness=1.1)

        scroll = bui.scrollwidget(
            parent=cnt, position=(lx + 4, ly + 4), size=(lw - 8, lh - 8),
            color=clay_bg if is_clay else (0.04, 0.05, 0.08),
            highlight=False, border_opacity=0.5 if is_clay else 0.0)
        col = bui.columnwidget(parent=scroll, border=0, margin=4)

        ping_epoch = [0]
        pub_counts: Dict[Tuple[str, int], Tuple[int, int]] = {}
        row_states: list = []

        def _apply_row_status(rs: dict):
            if not cnt or ping_epoch[0] != rs['ep']:
                return
            st_w = rs['st_w']
            ms_val = rs['ms']
            a_str = str(rs['addr'] or '').strip()
            p_int = int(rs['port'])
            res_ip = str(rs.get('res_ip') or '').strip()
            try:
                if not rs['done']:
                    return
                if ms_val is None:
                    bui.textwidget(edit=st_w, text='● Closed', color=(1.0, 0.38, 0.40))
                    return
                cnt_pair = pub_counts.get((a_str, p_int))
                if cnt_pair is None and res_ip:
                    cnt_pair = pub_counts.get((res_ip, p_int))
                cur_n = max_n = None
                if cnt_pair is not None:
                    cur_n, max_n = cnt_pair
                else:
                    try:
                        if ip_add and int(p_port) == p_int and str(ip_add) in (a_str, res_ip):
                            cur_n = len(bs.get_game_roster() or [])
                    except Exception:
                        pass
                col_p = (
                    (0.36, 1.0, 0.56) if ms_val <= 80.0 else
                    (1.0, 0.88, 0.38) if ms_val <= 160.0 else
                    (1.0, 0.55, 0.30)
                )
                if cur_n is not None and max_n is not None:
                    st_txt = f"● {cur_n}/{max_n} • {ms_val:.0f}ms"
                elif cur_n is not None:
                    st_txt = f"● {cur_n}p • {ms_val:.0f}ms"
                else:
                    st_txt = f"● {ms_val:.0f}ms"
                bui.textwidget(edit=st_w, text=st_txt, color=col_p)
            except Exception:
                pass

        def _populate():
            ping_epoch[0] += 1
            cur_epoch = ping_epoch[0]
            pub_counts.clear()
            row_states.clear()
            for ch in col.get_children():
                ch.delete()
            inst = weak_self()
            if inst is None:
                return
            svrs = inst._get_saved_servers()
            rw = lw - 30
            if not svrs:
                bui.textwidget(
                    parent=col, size=(rw, 100),
                    h_align='center', v_align='center',
                    text='No saved servers yet.\nTap Save This Server or + Add Server above!',
                    color=(0.75, 0.84, 0.92), scale=0.68)
                return

            def _on_pub(cmap, ep=cur_epoch):
                if not cnt or ping_epoch[0] != ep:
                    return
                if isinstance(cmap, dict):
                    pub_counts.update(cmap)
                for rs in list(row_states):
                    if rs.get('done') and rs.get('ms') is not None:
                        _apply_row_status(rs)

            _apw_query_public_party_counts(_on_pub)

            ordered = sorted(enumerate(svrs), key=lambda pr: (0 if pr[1].get('pinned') else 1, pr[0]))
            for orig_idx, srv in ordered:
                s_name = srv.get('name', 'Server')
                s_addr = srv.get('addr', '?')
                s_port = srv.get('port', 43210)
                is_pinned = bool(srv.get('pinned', False))
                row_c = bui.containerwidget(parent=col, size=(rw, 56), background=False)
                if not is_clay:
                    _draw_panel_bg(
                        row_c, 0, 2, rw, 52,
                        color=(0.16, 0.14, 0.06) if is_pinned else (0.10, 0.14, 0.22),
                        opacity=0.68 if is_pinned else 0.60)
                    _draw_border(
                        row_c, 0, 2, rw, 52,
                        color=(1.0, 0.85, 0.35) if is_pinned else ol,
                        opacity=0.58 if is_pinned else 0.30, thickness=1.0)
                else:
                    bui.imagewidget(
                        parent=row_c, position=(0, 2), size=(rw, 52),
                        texture=bui.gettexture('softRect'),
                        opacity=0.38 if is_pinned else 0.28,
                        color=(0.20, 0.16, 0.08) if is_pinned else (0.08, 0.12, 0.16))

                bui.textwidget(
                    parent=row_c, position=(12, 39), size=(0, 0),
                    h_align='left', v_align='center',
                    text=f"📌 {s_name}" if is_pinned else s_name,
                    color=(1.0, 0.94, 0.58) if is_pinned else (1.0, 0.96, 0.70),
                    scale=0.64, maxwidth=rw - 244)
                bui.textwidget(
                    parent=row_c, position=(12, 18), size=(0, 0),
                    h_align='left', v_align='center',
                    text=f"{s_addr}:{s_port}", color=(0.68, 0.84, 0.96), scale=0.45, maxwidth=112)
                status_txt = bui.textwidget(
                    parent=row_c, position=(rw - 234, 18), size=(0, 0),
                    h_align='right', v_align='center',
                    text='... Checking', color=(0.62, 0.74, 0.88), scale=0.45, maxwidth=110)

                rs_obj = {'st_w': status_txt, 'ep': cur_epoch, 'addr': s_addr, 'port': s_port,
                          'ms': None, 'res_ip': '', 'done': False}
                row_states.append(rs_obj)

                def _probe_worker(a=s_addr, p=s_port, rs=rs_obj):
                    res_ip = ''
                    try:
                        res_ip = socket.gethostbyname(str(a or '').strip())
                    except Exception:
                        res_ip = ''
                    ms_val = _apw_probe_server_ping(a, p)

                    def _apply():
                        rs['ms'] = ms_val
                        rs['res_ip'] = res_ip
                        rs['done'] = True
                        _apply_row_status(rs)

                    try:
                        _babase.pushcall(_apply, from_other_thread=True)
                    except Exception:
                        pass

                start_new_thread(_probe_worker, ())

                def _join(a=s_addr, p=s_port):
                    bui.containerwidget(edit=cnt, transition='out_scale')
                    i2 = weak_self()
                    if i2 is not None:
                        i2._direct_connect(a, p)

                def _pin(pi=orig_idx):
                    i2 = weak_self()
                    if i2 is not None:
                        i2._toggle_saved_server_pin(pi)

                def _edit(ei=orig_idx):
                    i2 = weak_self()
                    if i2 is not None:
                        i2._open_add_server_window(edit_index=ei)

                def _del(di=orig_idx):
                    i2 = weak_self()
                    if i2 is not None:
                        i2._delete_saved_server(di)

                if is_clay:
                    bui.buttonwidget(
                        parent=row_c, position=(rw - 226, 8), size=(56, 40),
                        button_type='square', label='Join', text_scale=0.64,
                        color=(0.20, 0.56, 0.30), textcolor=(0.92, 1.0, 0.92),
                        extra_touch_border_scale=0.28, on_activate_call=_join)
                    bui.buttonwidget(
                        parent=row_c, position=(rw - 166, 8), size=(40, 40),
                        button_type='square', label='📌', text_scale=0.62,
                        color=(0.64, 0.48, 0.14) if is_pinned else (0.24, 0.28, 0.38),
                        textcolor=(1.0, 0.96, 0.72) if is_pinned else (0.82, 0.88, 0.96),
                        extra_touch_border_scale=0.28, on_activate_call=_pin)
                    bui.buttonwidget(
                        parent=row_c, position=(rw - 122, 8), size=(56, 40),
                        button_type='square', label='Edit', text_scale=0.64,
                        color=(0.24, 0.38, 0.58), textcolor=(0.90, 0.96, 1.0),
                        extra_touch_border_scale=0.28, on_activate_call=_edit)
                    bui.buttonwidget(
                        parent=row_c, position=(rw - 62, 8), size=(58, 40),
                        button_type='square', label='Del', text_scale=0.64,
                        color=(0.65, 0.22, 0.22), textcolor=(1.0, 0.92, 0.92),
                        extra_touch_border_scale=0.28, on_activate_call=_del)
                else:
                    GlassButton(
                        parent=row_c, position=(rw - 226, 8), size=(56, 40),
                        label='Join', text_scale=0.58,
                        bg_color=(0.14, 0.45, 0.25), opacity=0.52,
                        border=True, border_color=(0.35, 1.0, 0.55), border_opacity=0.75, border_thickness=1.2,
                        on_activate_call=_join)
                    GlassButton(
                        parent=row_c, position=(rw - 166, 8), size=(40, 40),
                        label='📌', text_scale=0.58,
                        bg_color=(0.48, 0.38, 0.12) if is_pinned else (0.14, 0.18, 0.26), opacity=0.62 if is_pinned else 0.48,
                        border=True, border_color=(1.0, 0.85, 0.35) if is_pinned else ol,
                        border_opacity=0.85 if is_pinned else 0.55, border_thickness=1.2,
                        on_activate_call=_pin)
                    GlassButton(
                        parent=row_c, position=(rw - 122, 8), size=(56, 40),
                        label='Edit', text_scale=0.58,
                        bg_color=(0.16, 0.28, 0.48), opacity=0.52,
                        border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.75, border_thickness=1.2,
                        on_activate_call=_edit)
                    GlassButton(
                        parent=row_c, position=(rw - 62, 8), size=(58, 40),
                        label='Del', text_scale=0.58,
                        bg_color=(0.45, 0.14, 0.16), opacity=0.52,
                        border=True, border_color=(1.0, 0.40, 0.45), border_opacity=0.75, border_thickness=1.2,
                        on_activate_call=_del)

        self._saved_servers_refresh_fn = _populate
        _populate()

        def _close():
            ping_epoch[0] += 1
            self._saved_servers_refresh_fn = None
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel, on_outside_click_call=_close)

        if is_clay:
            bui.buttonwidget(
                parent=cnt, position=(18, 12), size=(162, 42),
                button_type='square', label='🔄 Refresh Ping', text_scale=0.62,
                color=(0.20, 0.36, 0.50), textcolor=(0.90, 0.98, 1.0),
                extra_touch_border_scale=0.40, on_activate_call=_populate)
            bui.buttonwidget(
                parent=cnt, position=(c_width - 158, 12), size=(140, 42),
                button_type='square', label='Done', text_scale=0.78,
                color=(0.24, 0.40, 0.55), textcolor=(1, 1, 1),
                extra_touch_border_scale=0.45, on_activate_call=_close)
        else:
            GlassButton(
                parent=cnt, position=(18, 12), size=(162, 42),
                label='🔄 Refresh Ping', text_scale=0.58,
                bg_color=(0.12, 0.24, 0.38), opacity=0.55,
                border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.80, border_thickness=1.2,
                on_activate_call=_populate)
            GlassButton(
                parent=cnt, position=(c_width - 158, 12), size=(140, 42),
                label='Done', text_scale=0.68,
                bg_color=(0.16, 0.24, 0.34), opacity=0.55,
                border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
                on_activate_call=_close)

    def _direct_connect(self, addr, port):
        self.close()
        newconnect_to_party(addr, int(port))

    def _toggle_saved_server_pin(self, idx: int) -> None:
        svrs = self._get_saved_servers()
        if 0 <= idx < len(svrs):
            new_pin = not bool(svrs[idx].get('pinned', False))
            svrs[idx]['pinned'] = new_pin
            self._write_saved_servers(svrs)
            try:
                bui.getsound('click01').play()
            except Exception:
                pass
            if getattr(self, '_ui_style', 'glass') != 'clay' and self.active_tab == "servers":
                self._render_servers_tab()
            rfn = getattr(self, '_saved_servers_refresh_fn', None)
            if callable(rfn):
                try:
                    rfn()
                except Exception:
                    pass

    def _delete_saved_server(self, idx):
        svrs = self._get_saved_servers()
        if 0 <= idx < len(svrs):
            svrs.pop(idx)
            self._write_saved_servers(svrs)
            if getattr(self, '_ui_style', 'glass') != 'clay' and self.active_tab == "servers":
                self._render_servers_tab()
            rfn = getattr(self, '_saved_servers_refresh_fn', None)
            if callable(rfn):
                try:
                    rfn()
                except Exception:
                    pass

    def _save_current_server_direct(self):
        info = bs.get_connection_to_host_info_2()
        if not info:
            bui.screenmessage('Not connected to any server!', color=(1, 0.3, 0.3))
            return
        srv_name = info.get('name', 'Server') if isinstance(info, dict) else getattr(info, 'name', 'Server')
        svrs = self._get_saved_servers()
        for s in svrs:
            if s.get('addr') == ip_add and s.get('port') == p_port:
                bui.screenmessage('Server already saved!', color=(1, 0.8, 0.2))
                return
        svrs.append({'name': srv_name, 'addr': ip_add, 'port': int(p_port)})
        self._write_saved_servers(svrs)
        bui.getsound('gunCocking').play()
        bui.screenmessage(f"Saved '{srv_name}'!", color=(0.2, 1, 0.4))
        if getattr(self, '_ui_style', 'glass') != 'clay' and self.active_tab == "servers":
            self._render_servers_tab()
        rfn = getattr(self, '_saved_servers_refresh_fn', None)
        if callable(rfn):
            try:
                rfn()
            except Exception:
                pass

    def _is_msg_muted(self, msg: str) -> bool:
        if not muted_chat_names:
            return False
        sender = msg.split(':', 1)[0].strip()
        sender_clean = re.sub(r'[\ue000-\uf8ff]', '', sender).strip().strip("'")
        for muted in muted_chat_names:
            if sender_clean == re.sub(r'[\ue000-\uf8ff]', '', muted).strip().strip("'"):
                return True
        return False

    def _add_msg(self, msg: str, ignore_mute: bool = False, play_alert: bool = False, live: bool = False) -> None:
        if self.active_tab != "chat":
            return
        if not ignore_mute and self._is_msg_muted(msg):
            return
        try:
            was_at_bottom = (not live) or ((not getattr(self, '_user_scrolled_up', False)) and self._is_chat_at_bottom())
            if getattr(self, '_chat_empty_holder', None) is not None:
                try:
                    self._chat_empty_holder.delete()
                except Exception:
                    pass
                self._chat_empty_holder = None

            my_name = babase.app.plus.get_v1_account_display_string() if babase.app.plus else ''
            is_mention = (my_name and f"@{my_name}".lower() in msg.lower())
            is_hl, hl_term = _apw_match_highlight(msg)
            is_self_msg = _apw_is_self_chat_msg(msg)
            hl_cfg = _apw_get_highlight_cfg()
            if is_mention:
                base_col = (1.0, 0.82, 0.35)
            elif _apw_is_colorful_chat():
                base_col = _apw_get_chat_sender_color(msg)
            else:
                base_col = (0.90, 0.95, 1.00)

            is_clay = (getattr(self, '_ui_style', 'glass') == 'clay')
            k = getattr(self, '_ui_k', _apw_get_ui_element_scale())
            is_compact_gap = (_apw_get_chat_gap_mode() == 'compact')
            base_row_h = (16 if is_clay else 19) if is_compact_gap else (20 if is_clay else 24)
            row_h = max(14, round(base_row_h * k))
            row_w = max(120, self._scroll_width - 28)
            row = bui.containerwidget(parent=self._columnwidget, size=(row_w, row_h), background=False)
            hit = bui.buttonwidget(
                parent=row, position=(0, 0), size=(row_w, row_h),
                texture=bui.gettexture('empty'), label='', color=(1, 1, 1),
                autoselect=True, extra_touch_border_scale=0.1)
            base_x = 1
            t_scale = (0.55 if is_clay else 0.62) * k
            max_w = row_w - 6
            txt = bui.textwidget(
                parent=row,
                text=babase.Lstr(value=msg),
                position=(base_x, row_h * 0.5),
                h_align='left', v_align='center',
                size=(0, 0),
                scale=t_scale,
                color=base_col,
                maxwidth=max_w,
                shadow=0.3, flatness=1.0,
                draw_controller=hit)

            bui.buttonwidget(edit=hit, on_activate_call=babase.CallPartial(self._on_chat_press, msg, row))
            item_obj = {
                "row": row, "hit": hit, "widget": txt, "msg": msg, "base_color": base_col,
                "translated": None, "highlighted": is_hl, "hl_widgets": [],
                "row_h": row_h, "base_x": base_x, "t_scale": t_scale, "max_w": max_w,
            }
            self._refresh_item_hl_spans(item_obj, msg)
            self._chat_items.append(item_obj)
            if play_alert and is_hl and hl_cfg.get("sound", True) and not is_self_msg:
                _apw_play_highlight_sound()
            if _apw_get_translate_cfg()["enabled"]:
                self._translate_item_async(item_obj)
            self._chat_texts_haxx.append(row)
            if len(self._chat_texts_haxx) > 50:
                first = self._chat_texts_haxx.pop(0)
                if self._chat_items and self._chat_items[0].get("row") == first:
                    self._chat_items.pop(0)
                    if self._selected_chat_idx > 0:
                        self._selected_chat_idx -= 1
                    elif self._selected_chat_idx == 0:
                        self._selected_chat_idx = -1
                try:
                    first.delete()
                except Exception:
                    pass
            sp = getattr(self, '_chat_bottom_spacer', None)
            if sp is not None:
                try:
                    sp.delete()
                except Exception:
                    pass
            self._chat_bottom_spacer = bui.textwidget(
                parent=self._columnwidget, size=(row_w, 4), text='', selectable=False)
            if (not live) or was_at_bottom or is_self_msg:
                self._user_scrolled_up = False
                self._unread_msg_count = 0
                self._unread_hl_count = 0
                self._unread_hl_target = None
                bui.containerwidget(edit=self._columnwidget, visible_child=row)
                self._refresh_scroll_notif_ui()
            else:
                self._user_scrolled_up = True
                self._unread_msg_count += 1
                if is_hl:
                    self._unread_hl_count += 1
                    self._unread_hl_target = item_obj
                    self._show_hl_pop(item_obj, hl_term)
                else:
                    self._refresh_scroll_notif_ui()
        except Exception:
            pass

    def _on_chat_press(self, msg, widget):
        clicked_idx = -1
        for i, it in enumerate(self._chat_items):
            if it.get("row") == widget or it["widget"] == widget:
                clicked_idx = i
                break
        if clicked_idx != -1:
            if clicked_idx == self._selected_chat_idx:
                self._select_chat_index(-1)
                return
            self._select_chat_index(clicked_idx)
            is_translated = bool(self._chat_items[clicked_idx].get("translated"))
        else:
            self.msg_user_selected = msg
            is_translated = False
        self._popup_type = "chatmessagepress"
        tr_label = '🔄 Revert Translation' if is_translated else '🌐 Translate Msg'
        AlphaPopupMenu(
            position=widget.get_screen_space_center(),
            choices=['translate', 'copy', 'reply'],
            choices_display=[tr_label, '📋 Copy Message', '↩ Reply'],
            current_choice='translate', delegate=self)

    def _on_quick_button_click(self):
        replies = self._get_quick_responds()
        choices = ["__manage_quick__"] + list(replies)
        choices_display = ["➕ Add / Manage Quick Replies..."] + list(replies)
        self._popup_type = "QuickMessageSelect"
        origin_w = getattr(self, '_quick_button_clay', None)
        if origin_w is None:
            gb = getattr(self, '_quick_button', None)
            origin_w = gb.widget if gb is not None else self._root_widget
        AlphaPopupMenu(
            position=origin_w.get_screen_space_center(),
            choices=choices, choices_display=choices_display,
            current_choice=replies[0] if replies else "__manage_quick__", delegate=self)

    def _send_chat_message(self) -> None:
        global draft_chat_text
        try:
            raw_val = bui.textwidget(query=self._text_field)
        except Exception:
            raw_val = ""
        text = str(raw_val or "").replace("\r", " ").replace("\n", " ").strip()
        if not text:
            return

        def _clear_input():
            global draft_chat_text
            try:
                bui.textwidget(edit=self._text_field, text="")
            except Exception:
                pass
            draft_chat_text = ''
            self._refresh_input_ping_hint()

        if text == ".ip":
            bs.chatmessage(f"IP {ip_add} PORT {p_port}")
            _clear_input()
            babase.apptimer(0.25, babase.WeakCallStrict(self._sync_missing_chats))
            return
        elif text == ".info":
            info = bs.get_connection_to_host_info_2()
            s_build = info.get('build_number', 0) if isinstance(info, dict) else (getattr(info, 'build_number', 0) if info else 0)
            bs.chatmessage(f"Script version: {version_str} - build: {s_build}")
            _clear_input()
            babase.apptimer(0.25, babase.WeakCallStrict(self._sync_missing_chats))
            return
        elif text == ".ping":
            bs.chatmessage(f"My ping: {current_ping} ms")
            _clear_input()
            babase.apptimer(0.25, babase.WeakCallStrict(self._sync_missing_chats))
            return
        elif text == ".save":
            self._save_current_server_direct()
            _clear_input()
            return

        replacements = {
            '\\d': '\ue048', '\\c': '\ue043', '\\h': '\ue049',
            '\\s': '\ue046', '\\n': '\ue04b', '\\f': '\ue04f',
            '\\g': '\ue027', '\\i': '\ue03a', '\\m': '\ue04d',
            '\\t': '\ue01f', '\\bs': '\ue01e', '\\j': '\ue010',
            '\\e': '\ue045', '\\l': '\ue047', '\\a': '\ue020',
            '\\b': '\ue00c'
        }
        for rk, rv in replacements.items():
            text = text.replace(rk, rv)

        words = text.split(" ")
        try:
            if len(words) > 12:
                mid = len(words) // 2
                part1 = " ".join(words[:mid]).strip()
                part2 = " ".join(words[mid:]).strip()
                if part1:
                    bs.chatmessage(part1)
                if part2:
                    babase.apptimer(0.15, babase.CallPartial(bs.chatmessage, part2))
            else:
                bs.chatmessage(text)
        except Exception:
            babase.print_exception("[APW] Failed to send chat message")

        _clear_input()
        self._jump_to_bottom_and_clear()
        babase.apptimer(0.25, babase.WeakCallStrict(self._sync_missing_chats))
        babase.apptimer(0.65, babase.WeakCallStrict(self._sync_missing_chats))

    def _on_party_member_commands_press(self, client_id: int, is_host: bool, widget: bui.Widget) -> None:
        self._popup_party_member_client_id = client_id
        self._popup_party_member_is_host = is_host
        self._popup_type = "partyMemberCommands"

        choices = []
        choices_display = []
        for idx, cmd_entry in enumerate(self._get_custom_commands()):
            lbl = (cmd_entry.get("label") or cmd_entry.get("cmd") or f"Cmd {idx + 1}").strip()
            choices.append(f"cmd:{idx}")
            choices_display.append(babase.Lstr(value=lbl))

        choices.append("open_cmd_maker")
        choices_display.append(babase.Lstr(value="Command Maker..."))

        AlphaPopupMenu(
            position=widget.get_screen_space_center(),
            choices=choices, choices_display=choices_display,
            current_choice=choices[0] if choices else "open_cmd_maker", delegate=self)

    def _on_party_member_press(self, client_id: int, is_host: bool, widget: bui.Widget) -> None:
        self._popup_party_member_client_id = client_id
        self._popup_party_member_is_host = is_host
        self._popup_type = "partyMemberPress"

        account = self._getObjectByID("account", client_id) or ""
        _is_chat_muted = any(
            m == account or _apw_clean_name(m) == _apw_clean_name(account)
            for m in muted_chat_names
        ) if account else False

        aid = ""
        try:
            aid = str(_apw_resolve_aid(client_id=client_id, v2_id=account, is_self=is_host) or "")
        except Exception:
            aid = ""
        ag_map = _apw_get_autogreet_players()
        in_ag = _apw_find_autogreet_key(aid, account, ag_map) is not None

        is_fg_host = (bs.get_foreground_host_session() is not None)
        kick_label = "Kick Player" if is_fg_host else "Kick Vote"

        choices = ["kick_vote", "@ this guy", "mute_chat", "set_nick", "toggle_autogreet", "complaint"]
        choices_display = [
            babase.Lstr(value=kick_label),
            _getTransText("Mention_this_guy", isBaLstr=True),
            babase.Lstr(value="🔊 Unmute Chat" if _is_chat_muted else "🔇 Mute Chat"),
            babase.Lstr(value="🏷️ Set Nick"),
            babase.Lstr(value="👋 Remove Auto Greet" if in_ag else "👋 Add Auto Greet"),
            _getTransText("complaint", isBaLstr=True),
        ]

        AlphaPopupMenu(
            position=widget.get_screen_space_center(),
            choices=choices, choices_display=choices_display,
            current_choice="@ this guy", delegate=self)

    def _open_complaint_window(self, preselected_client_id=None) -> None:
        roster = bs.get_game_roster() or []
        player_list = []
        for entry in roster:
            cid = entry.get('client_id', -1)
            v2_id = entry.get('display_string', 'Unknown')
            players = entry.get('players', [])
            current_name = players[0].get('name_full', v2_id) if players else v2_id
            player_list.append({'client_id': cid, 'v2_id': v2_id, 'current_name': current_name})

        if preselected_client_id is not None:
            match = next((p for p in player_list if p['client_id'] == preselected_client_id), None)
            if match:
                self._show_complaint_form(match)
                return

        uiscale = bui.app.ui_v1.uiscale
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        c_width = 410
        list_h = max(60, min(len(player_list) * 44, 280))
        c_height = list_h + 96

        is_clay = (_apw_get_ui_style() == 'clay')
        cnt = bui.containerwidget(
            scale=(1.8 if uiscale is babase.UIScale.SMALL else 1.35 if uiscale is babase.UIScale.MEDIUM else 1.0),
            size=(c_width, c_height), transition='in_scale',
            background=is_clay, color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.95)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.85, thickness=1.5)

        bui.textwidget(parent=cnt, position=(c_width * 0.5, c_height - 22), size=(0, 0),
                       h_align='center', v_align='center',
                       text=_getTransText("complaint_select_offender", same_fb=True),
                       color=(1, 1, 0), scale=0.82)

        _draw_panel_bg(cnt, 8, 50, c_width - 16, list_h, color=(0.02, 0.04, 0.07), opacity=0.65)
        _draw_border(cnt, 8, 50, c_width - 16, list_h, color=ol, opacity=0.45, thickness=1.0)
        scroll = bui.scrollwidget(
            parent=cnt, size=(c_width - 16, list_h), position=(8, 50),
            color=_apw_clay_panel_color() if is_clay else (0.04, 0.06, 0.10),
            highlight=False, border_opacity=0.5 if is_clay else 0.0)
        col = bui.columnwidget(parent=scroll, border=2, margin=0)

        for p in player_list:
            btn_label = f"{p['current_name']}  ({p['v2_id']})"
            def _on_select(player=p, c=cnt):
                bui.containerwidget(edit=c, transition='out_scale')
                self._show_complaint_form(player)

            GlassButton(parent=col, position=(0, 0), size=(c_width - 28, 38),
                        label=btn_label, text_scale=0.66, bg_color=(0.12, 0.18, 0.28),
                        opacity=0.38, border=True, border_color=ol, border_opacity=0.45, border_thickness=1.0,
                        on_activate_call=_on_select)

        GlassButton(
            parent=cnt, size=(120, 34), position=(c_width * 0.5 - 60, 8),
            label=babase.Lstr(resource='backText', fallback_value='Back'),
            bg_color=(0.35, 0.14, 0.16), opacity=0.45,
            border=True, border_color=(1.0, 0.45, 0.48), border_opacity=0.75, border_thickness=1.2,
            on_activate_call=babase.CallStrict(lambda: bui.containerwidget(edit=cnt, transition='out_scale')))
        ghost_cancel = bui.buttonwidget(
            parent=cnt, position=(-9000, -9000), size=(1, 1), label='',
            on_activate_call=babase.CallStrict(lambda: bui.containerwidget(edit=cnt, transition='out_scale')))
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

    def _show_complaint_form(self, offender_info: dict) -> None:
        uiscale = bui.app.ui_v1.uiscale
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        host_info = bs.get_connection_to_host_info_2()
        server_name = (host_info.get('name', 'Unknown Server') if isinstance(host_info, dict) else getattr(host_info, 'name', 'Unknown Server')) if host_info else 'Unknown Server'

        try:
            my_v2_id = babase.app.plus.get_v1_account_display_string() if babase.app.plus else 'Unknown'
        except Exception:
            my_v2_id = 'Unknown'
        my_current_name = my_v2_id
        my_cid = None
        for entry in (bs.get_game_roster() or []):
            if entry.get('display_string') == my_v2_id:
                my_cid = entry.get('client_id')
                ps = entry.get('players', [])
                if ps:
                    my_current_name = ps[0].get('name_full', my_v2_id)
                break

        off_cid = offender_info.get('client_id')
        off_v2_id = offender_info.get('v2_id', 'Unknown')
        off_current_name = offender_info.get('current_name', 'Unknown')

        my_aid = _apw_resolve_aid(client_id=my_cid, v2_id=my_v2_id, is_self=True)
        off_aid = _apw_resolve_aid(client_id=off_cid, v2_id=off_v2_id, is_self=(off_cid == -1))

        my_bracket = f"{my_v2_id}, {my_aid}" if (my_aid and my_aid != my_v2_id) else my_v2_id
        off_bracket = f"{off_v2_id}, {off_aid}" if (off_aid and off_aid != off_v2_id) else off_v2_id

        c_width = 430
        c_height = 334
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            scale=(1.45 if uiscale is babase.UIScale.SMALL else 1.15 if uiscale is babase.UIScale.MEDIUM else 1.0),
            size=(c_width, c_height), transition='in_scale',
            background=is_clay, color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.95)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.85, thickness=1.5)

        bui.textwidget(parent=cnt, position=(c_width * 0.5, c_height - 20), size=(0, 0),
                       h_align='center', v_align='center', text=_getTransText("complaint_window_title", same_fb=True),
                       color=(1, 0.9, 0.2), scale=0.85)

        card_x, card_y, card_w, card_h = 10, c_height - 114, c_width - 20, 74
        _draw_panel_bg(cnt, card_x, card_y, card_w, card_h, color=(0.08, 0.11, 0.17), opacity=0.55)
        _draw_border(cnt, card_x, card_y, card_w, card_h, color=ol, opacity=0.40, thickness=1.0)

        lbls = [
            ("Server Name:", server_name),
            ("Complainer:", f"{my_current_name} ({my_bracket})"),
            ("Offender:", f"{off_current_name} ({off_bracket})")
        ]
        y = card_y + card_h - 14
        for l, v in lbls:
            bui.textwidget(parent=cnt, position=(card_x + 10, y), size=(0, 0), h_align='left', v_align='center',
                           text=l, color=(0.7, 0.85, 1.0), scale=0.56)
            bui.textwidget(parent=cnt, position=(card_x + 108, y), size=(0, 0), h_align='left', v_align='center',
                           text=v, color=(1, 1, 1), scale=0.55, maxwidth=card_w - 118)
            y -= 22

        bui.textwidget(parent=cnt, position=(12, card_y - 14), size=(0, 0), h_align='left', v_align='center',
                       text="Reason:", color=(0.7, 0.85, 1.0), scale=0.56)
        y = card_y - 54

        TAG_ROW1 = ['Abuse', 'Rejoin', 'Betraying']
        TAG_ROW2 = ['Parental Abuse', 'Spamming']
        desc_ref = [None]

        def _make_tag_cb(t):
            def _cb():
                if desc_ref[0] is not None:
                    curr = bui.textwidget(query=desc_ref[0]) or ''
                    sep = ', ' if curr.strip() else ''
                    bui.textwidget(edit=desc_ref[0], text=f"{curr}{sep}{t}")
            return _cb

        btn_w = (c_width - 20 - 12) // 3
        for i, tag in enumerate(TAG_ROW1):
            GlassButton(parent=cnt, size=(btn_w, 26), position=(10 + i * (btn_w + 6), y),
                        label=tag, text_scale=0.54, bg_color=(0.14, 0.24, 0.38), opacity=0.45,
                        border=True, border_color=ol, border_opacity=0.55, border_thickness=1.0,
                        on_activate_call=_make_tag_cb(tag))
        y -= 32
        btn_w2 = (c_width - 20 - 6) // 2
        for i, tag in enumerate(TAG_ROW2):
            GlassButton(parent=cnt, size=(btn_w2, 26), position=(10 + i * (btn_w2 + 6), y),
                        label=tag, text_scale=0.54, bg_color=(0.14, 0.24, 0.38), opacity=0.45,
                        border=True, border_color=ol, border_opacity=0.55, border_thickness=1.0,
                        on_activate_call=_make_tag_cb(tag))

        bui.textwidget(parent=cnt, position=(12, y - 14), size=(0, 0), h_align='left', v_align='center',
                       text="Details:", color=(0.7, 0.85, 1.0), scale=0.54)
        desc_y = 58
        desc_field = _draw_glass_textbox(
            cnt, 10, desc_y, c_width - 20, 42, ol=ol,
            max_chars=300, opacity=0.70, border_opacity=0.65, border_thickness=1.2,
            description=_getTransText("complaint_description_hint", same_fb=True))
        desc_ref[0] = desc_field

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        def _copy():
            desc = bui.textwidget(query=desc_field)
            txt = (f"--- Complaint ---\nServer: {server_name}\nComplainer: {my_current_name} ({my_bracket})\n"
                   f"Offender: {off_current_name} ({off_bracket})\nDescription: {desc if desc else '(None)'}\n-----------------")
            if bui.clipboard_is_supported():
                bui.clipboard_set_text(txt)
                bui.screenmessage(_getTransText("complaint_copied", same_fb=True), color=(0, 1, 0))

        GlassButton(parent=cnt, size=(160, 34), position=(10, 12), label='Back',
                    bg_color=(0.35, 0.16, 0.18), opacity=0.45,
                    border=True, border_color=(1.0, 0.45, 0.48), border_opacity=0.75, border_thickness=1.2,
                    on_activate_call=_close)
        GlassButton(parent=cnt, size=(160, 34), position=(c_width - 170, 12), label='Copy Complaint',
                    bg_color=(0.14, 0.42, 0.24), opacity=0.50,
                    border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
                    on_activate_call=_copy)

    def _get_saved_servers(self) -> list:
        servers = babase.app.config.get('APW_Saved_Servers', [])
        return servers if isinstance(servers, list) else []

    def _write_saved_servers(self, servers: list) -> None:
        babase.app.config['APW_Saved_Servers'] = servers
        babase.app.config.commit()

    def _open_add_server_window(self, edit_index: Optional[int] = None) -> None:
        uiscale = bui.app.ui_v1.uiscale
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        svrs_cur = self._get_saved_servers()
        is_edit = (edit_index is not None and 0 <= edit_index < len(svrs_cur))
        cur_srv = svrs_cur[edit_index] if is_edit else {}
        init_name = str(cur_srv.get('name', '') or '') if is_edit else ''
        init_addr = str(cur_srv.get('addr', '') or '') if is_edit else ''
        init_port = str(cur_srv.get('port', 43210) or 43210) if is_edit else '43210'

        c_width, c_height = 400, 264
        is_clay = (_apw_get_ui_style() == 'clay')
        cnt = bui.containerwidget(
            scale=(1.7 if uiscale is babase.UIScale.SMALL else 1.25 if uiscale is babase.UIScale.MEDIUM else 1.0),
            size=(c_width, c_height), transition='in_scale',
            background=is_clay, color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.95)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.85, thickness=1.5)

        bui.textwidget(parent=cnt, position=(c_width * 0.5, c_height - 20), size=(0, 0),
                       h_align='center', v_align='center',
                       text='Edit Saved Server' if is_edit else 'Add Saved Server',
                       color=(1, 0.85, 0.2), scale=0.82)

        bui.textwidget(parent=cnt, position=(12, 220), size=(0, 0), h_align='left', v_align='center',
                       text='Server Name:', color=(0.7, 0.85, 1.0), scale=0.58)
        n_field = _draw_glass_textbox(cnt, 12, 174, c_width - 24, 30, ol=ol, text=init_name, max_chars=40, opacity=0.70, border_opacity=0.55, border_thickness=1.0)

        bui.textwidget(parent=cnt, position=(12, 154), size=(0, 0), h_align='left', v_align='center',
                       text='IP Address:', color=(0.7, 0.85, 1.0), scale=0.58)
        ip_f = _draw_glass_textbox(cnt, 12, 108, c_width - 24, 30, ol=ol, text=init_addr, max_chars=64, opacity=0.70, border_opacity=0.55, border_thickness=1.0)

        bui.textwidget(parent=cnt, position=(12, 76), size=(0, 0), h_align='left', v_align='center',
                       text='Port:', color=(0.7, 0.85, 1.0), scale=0.58)
        p_f = _draw_glass_textbox(cnt, 70, 61, 124, 30, ol=ol, text=init_port, max_chars=6, opacity=0.70, border_opacity=0.55, border_thickness=1.0)

        weak_self = weakref.ref(self)

        def _save():
            s_name = (bui.textwidget(query=n_field) or '').strip()
            s_ip = (bui.textwidget(query=ip_f) or '').strip()
            s_p = (bui.textwidget(query=p_f) or '').strip()
            if not s_ip:
                bui.screenmessage('IP cannot be empty!', color=(1, 0.3, 0.3))
                return
            try:
                port = int(s_p)
            except Exception:
                port = 43210
            inst = weak_self()
            if inst is not None:
                svrs = inst._get_saved_servers()
                entry_obj = {'name': s_name or f"{s_ip}:{port}", 'addr': s_ip, 'port': port}
                if is_edit and 0 <= edit_index < len(svrs):
                    entry_obj['pinned'] = bool(svrs[edit_index].get('pinned', False))
                    svrs[edit_index] = entry_obj
                    bui.screenmessage('Updated saved server!', color=(0.4, 1.0, 0.5))
                else:
                    svrs.append(entry_obj)
                inst._write_saved_servers(svrs)
                if getattr(inst, '_ui_style', 'glass') != 'clay' and inst.active_tab == "servers":
                    inst._render_servers_tab()
                rfn = getattr(inst, '_saved_servers_refresh_fn', None)
                if callable(rfn):
                    try:
                        rfn()
                    except Exception:
                        pass
            bui.containerwidget(edit=cnt, transition='out_scale')

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        GlassButton(parent=cnt, size=(120, 34), position=(12, 10), label='Cancel',
                    bg_color=(0.35, 0.16, 0.18), opacity=0.45,
                    border=True, border_color=(1.0, 0.45, 0.48), border_opacity=0.75, border_thickness=1.2,
                    on_activate_call=_close)
        GlassButton(parent=cnt, size=(120, 34), position=(c_width - 132, 10), label='Save',
                    bg_color=(0.14, 0.42, 0.24), opacity=0.50,
                    border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
                    on_activate_call=_save)

    def _get_nick(self, acc_id: str) -> str:
        nicks = babase.app.config.get('players nick', {})
        return nicks.get(acc_id, "add nick") if isinstance(nicks, dict) else "add nick"

    def _open_set_nick_window(self, account_id: str) -> None:
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        c_width, c_height = 380, 152
        is_clay = (_apw_get_ui_style() == 'clay')
        cnt = bui.containerwidget(
            size=(c_width, c_height), transition='in_scale',
            background=is_clay, color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))
        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.95)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.85, thickness=1.5)
        bui.textwidget(parent=cnt, position=(c_width * 0.5, c_height - 22), size=(0, 0), h_align='center', v_align='center',
                       text=f'Set Nickname for {account_id}', scale=0.72, color=(1, 0.9, 0.3), maxwidth=c_width - 24)

        curr = self._get_nick(account_id)
        field = _draw_glass_textbox(
            cnt, 12, c_height - 84, c_width - 24, 34, ol=ol,
            text='' if curr == 'add nick' else curr, max_chars=30,
            opacity=0.70, border_opacity=0.60, border_thickness=1.2)

        weak_self = weakref.ref(self)

        def _save():
            new_n = bui.textwidget(query=field).strip()
            cfg = babase.app.config
            if not isinstance(cfg.get('players nick'), dict):
                cfg['players nick'] = {}
            if new_n:
                cfg['players nick'][account_id] = new_n
            else:
                cfg['players nick'].pop(account_id, None)
            cfg.commit()
            bui.containerwidget(edit=cnt, transition='out_scale')
            inst = weak_self()
            if inst is not None:
                inst._refresh_header_players(force=True)
                if getattr(inst, '_ui_style', 'glass') != 'clay' and inst.active_tab == "players":
                    inst._render_players_tab()

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        GlassButton(parent=cnt, size=(120, 34), position=(12, 10), label='Cancel',
                    bg_color=(0.35, 0.16, 0.18), opacity=0.45,
                    border=True, border_color=(1.0, 0.45, 0.48), border_opacity=0.75, border_thickness=1.2,
                    on_activate_call=_close)
        GlassButton(parent=cnt, size=(120, 34), position=(c_width - 132, 10), label='Save',
                    bg_color=(0.14, 0.42, 0.24), opacity=0.50,
                    border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
                    on_activate_call=_save)

    def _getCustomSets(self):
        try:
            filePath = os.path.join(RecordFilesDir, "Settings.json")
            if os.path.isfile(filePath):
                with open(filePath, "r", encoding="utf-8") as Reader:
                    return json.loads(Reader.read()).get("Custom_PartyWindow_Sets", {})
        except Exception:
            pass
        return {}

    def _getObjectByID(self, obj_type="account", client_id=None):
        for roster in (bs.get_game_roster() or []):
            if roster.get("client_id") == client_id:
                if obj_type.lower() in ("account", "displaystring"):
                    return roster.get("display_string")
                elif obj_type.lower() in ("players", "playernamefull"):
                    return roster.get("players", [])
        return None

    def _get_quick_responds(self):
        filePath = os.path.join(RecordFilesDir, "Quickmessage.txt")
        if not os.path.isfile(filePath):
            return ["GG!", "Nice shot!", "Watch out!", "That was awesome!"]
        try:
            with open(filePath, "r", encoding="utf-8") as r:
                raw = r.read().replace("\\n", "\n")
                return [line.strip() for line in raw.splitlines() if line.strip()]
        except Exception:
            return ["GG!", "Nice shot!"]

    def _write_quick_responds(self, data):
        try:
            os.makedirs(RecordFilesDir, exist_ok=True)
            with open(os.path.join(RecordFilesDir, "Quickmessage.txt"), "w", encoding="utf-8") as writer:
                writer.write("\n".join(str(x).strip() for x in data if str(x).strip()))
        except Exception:
            pass

    def _open_quick_replies_window(self, prefill: str = "") -> None:
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        c_width, c_height = 460, 365
        uiscale = bui.app.ui_v1.uiscale
        weak_self = weakref.ref(self)

        is_clay = (_apw_get_ui_style() == 'clay')
        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.45 if uiscale is babase.UIScale.SMALL else
                   1.16 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.96)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.85, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 20), size=(0, 0),
            h_align='center', v_align='center',
            text='⚡ Quick Replies Manager', scale=0.80, color=(1.0, 0.88, 0.35))

        list_x, list_y, list_w, list_h = 12, 98, c_width - 24, c_height - 144
        _draw_panel_bg(cnt, list_x, list_y, list_w, list_h, color=(0.02, 0.04, 0.07), opacity=0.76)
        _draw_border(cnt, list_x, list_y, list_w, list_h, color=ol, opacity=0.48, thickness=1.1)
        scroll = bui.scrollwidget(
            parent=cnt, position=(list_x + 4, list_y + 4), size=(list_w - 8, list_h - 8),
            color=_apw_clay_panel_color() if is_clay else (0.04, 0.06, 0.10),
            highlight=False, border_opacity=0.5 if is_clay else 0.0)
        list_col = bui.columnwidget(parent=scroll, border=0, margin=3)

        replies = list(self._get_quick_responds())

        def _persist():
            inst = weak_self()
            if inst is not None:
                inst._write_quick_responds(replies)
            else:
                try:
                    os.makedirs(RecordFilesDir, exist_ok=True)
                    with open(os.path.join(RecordFilesDir, "Quickmessage.txt"), "w", encoding="utf-8") as w:
                        w.write("\n".join(replies))
                except Exception:
                    pass

        def _populate():
            for ch in list_col.get_children():
                ch.delete()
            row_w = list_w - 24
            if not replies:
                bui.textwidget(
                    parent=list_col, size=(row_w, 80),
                    h_align='center', v_align='center',
                    text='No quick replies saved. Add one below!',
                    scale=0.55, color=(0.65, 0.72, 0.82))
                return
            for idx, msg_s in enumerate(replies):
                rc = bui.containerwidget(parent=list_col, size=(row_w, 34), background=False)
                _draw_panel_bg(rc, 0, 2, row_w, 30, color=(0.09, 0.13, 0.20), opacity=0.62)
                _draw_border(rc, 0, 2, row_w, 30, color=ol, opacity=0.30, thickness=1.0)
                bui.textwidget(
                    parent=rc, position=(10, 17), size=(0, 0),
                    h_align='left', v_align='center',
                    text=babase.Lstr(value=msg_s), scale=0.54, color=(0.90, 0.96, 1.0),
                    maxwidth=row_w - 58)

                def _del_at(del_i=idx):
                    if 0 <= del_i < len(replies):
                        replies.pop(del_i)
                        _persist()
                        _populate()

                GlassButton(
                    parent=rc, position=(row_w - 34, 4), size=(28, 26),
                    label='✕', text_scale=0.52,
                    bg_color=(0.35, 0.14, 0.16), opacity=0.55,
                    text_color=(1.0, 0.65, 0.65),
                    border=True, border_color=(1.0, 0.42, 0.45), border_opacity=0.70, border_thickness=1.0,
                    on_activate_call=_del_at)

        _populate()

        add_field = _draw_glass_textbox(
            cnt, 12, 54, c_width - 114, 32, ol=ol,
            text=prefill, max_chars=120, opacity=0.78, border_opacity=0.65, border_thickness=1.1,
            description='New quick reply text...')

        def _add_reply():
            val = (bui.textwidget(query=add_field) or "").strip()
            if not val:
                bui.screenmessage("Enter a quick reply first!", color=(1.0, 0.45, 0.35))
                return
            if val not in replies:
                replies.append(val)
                _persist()
                _populate()
            bui.textwidget(edit=add_field, text="")
            bui.screenmessage("Quick reply added!", color=(0.4, 1.0, 0.5))

        def _reset_replies():
            replies[:] = ["GG!", "Nice shot!", "Watch out!", "That was awesome!"]
            _persist()
            _populate()
            bui.screenmessage("Restored default quick replies", color=(1.0, 0.85, 0.35))

        GlassButton(
            parent=cnt, position=(c_width - 88, 54), size=(76, 32),
            label='Add', text_scale=0.56,
            bg_color=(0.14, 0.38, 0.24), opacity=0.60,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.1,
            on_activate_call=_add_reply)

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        GlassButton(
            parent=cnt, position=(12, 12), size=(136, 32),
            label='Reset Defaults', text_scale=0.50,
            bg_color=(0.30, 0.20, 0.12), opacity=0.50,
            border=True, border_color=(1.0, 0.75, 0.30), border_opacity=0.70, border_thickness=1.1,
            on_activate_call=_reset_replies)
        GlassButton(
            parent=cnt, position=(c_width - 132, 12), size=(120, 32),
            label='Done', text_scale=0.60,
            bg_color=(0.16, 0.24, 0.34), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    _DEFAULT_CUSTOM_COMMANDS = [
        {"label": "Kick", "cmd": "/kick {cid} {reason}", "direct": True, "confirm": True},
        {"label": "Ban",  "cmd": "/ban {cid} {dur} {reason}", "direct": True, "confirm": True},
        {"label": "Mute", "cmd": "/mute {cid} {dur} {reason}", "direct": True, "confirm": True},
    ]

    def _get_custom_commands(self) -> list:
        cfg = babase.app.config
        if not cfg.get('APW_Cmd_Defaults_v3', False):
            cfg['APW_Custom_Commands'] = [dict(item) for item in self._DEFAULT_CUSTOM_COMMANDS]
            cfg['APW_Cmd_Defaults_v3'] = True
            cfg.commit()
            return [dict(item) for item in self._DEFAULT_CUSTOM_COMMANDS]
        raw = cfg.get('APW_Custom_Commands', None)
        if not isinstance(raw, list):
            return [dict(item) for item in self._DEFAULT_CUSTOM_COMMANDS]
        cleaned = []
        for item in raw:
            if isinstance(item, dict):
                cmd_s = str(item.get("cmd", "")).strip()
                lbl_s = str(item.get("label", "")).strip() or cmd_s
                if cmd_s:
                    cleaned.append({
                        "label": lbl_s[:28],
                        "cmd": cmd_s,
                        "direct": bool(item.get("direct", True)),
                        "confirm": bool(item.get("confirm", False)),
                    })
        return cleaned

    @staticmethod
    def _save_custom_commands(cmds: list) -> None:
        cfg = babase.app.config
        cfg['APW_Cmd_Defaults_v3'] = True
        cfg['APW_Custom_Commands'] = [
            {
                "label": str(c.get("label", "")).strip()[:28],
                "cmd": str(c.get("cmd", "")).strip(),
                "direct": bool(c.get("direct", True)),
                "confirm": bool(c.get("confirm", False)),
            }
            for c in cmds if str(c.get("cmd", "")).strip()
        ]
        cfg.commit()

    def _resolve_command_template(self, template: str, client_id: int, duration: Optional[str] = None, reason: Optional[str] = None) -> str:
        acc = str(self._getObjectByID("account", client_id) or "").strip()
        players = self._getObjectByID("players", client_id) or []
        p_name = ""
        if players and isinstance(players, list):
            p_name = str(players[0].get("name_full") or players[0].get("name") or "").strip()
        if not p_name:
            p_name = acc or f"Client {client_id}"
        nick = self._get_nick(acc) if acc else "add nick"
        if not nick or nick == "add nick":
            nick = p_name
        try:
            aid = str(_apw_resolve_aid(client_id=client_id) or acc or "").strip()
        except Exception:
            aid = acc
        try:
            me = str(babase.app.plus.get_v1_account_display_string() or "Host").strip()
        except Exception:
            me = "Host"
        dur_str = str(duration if duration is not None else "1").strip()
        rsn_str = str(reason if reason is not None else "").strip()

        replacements = {
            "{cid}": str(client_id),
            "{acc}": acc or str(client_id),
            "{name}": p_name,
            "{nick}": nick,
            "{aid}": aid or str(client_id),
            "{me}": me,
            "{dur}": dur_str,
            "{duration}": dur_str,
            "{reason}": rsn_str,
            "$cid": str(client_id),
            "$acc": acc or str(client_id),
            "$name": p_name,
            "$nick": nick,
            "$aid": aid or str(client_id),
            "$me": me,
            "$dur": dur_str,
            "$duration": dur_str,
            "$reason": rsn_str,
        }
        out = template
        for k, v in replacements.items():
            out = out.replace(k, v)
        return re.sub(r' +', ' ', out).strip()

    def _execute_custom_command(self, cmd_entry: dict, client_id: int, duration: Optional[str] = None, reason: Optional[str] = None) -> None:
        raw_cmd = str(cmd_entry.get("cmd", "") or "").strip()
        if not raw_cmd:
            return
        needs_dur = (duration is None) and any(tok in raw_cmd for tok in ("{dur}", "$dur", "{duration}", "$duration"))
        needs_rsn = (reason is None) and any(tok in raw_cmd for tok in ("{reason}", "$reason"))
        if needs_dur or needs_rsn:
            target = str(self._getObjectByID("account", client_id) or f"CID {client_id}")
            self._open_duration_picker_modal(
                dict(cmd_entry), client_id, target,
                ask_duration=needs_dur, ask_reason=needs_rsn)
            return

        resolved = self._resolve_command_template(raw_cmd, client_id, duration=duration, reason=reason).strip()
        if not resolved:
            return
        if not cmd_entry.get("direct", True):
            try:
                bui.textwidget(edit=self._text_field, text=resolved + " ")
            except Exception:
                bui.textwidget(edit=self._text_field, text=resolved)
            bui.screenmessage(f"Drafted: {resolved}", color=(0.45, 0.85, 1.0))
            return
        if cmd_entry.get("confirm", False):
            target = str(self._getObjectByID("account", client_id) or f"CID {client_id}")
            self._open_confirm_command_modal(
                title_lbl=cmd_entry.get("label", "Run Command"),
                resolved_cmd=resolved,
                target_label=target,
            )
            return
        bs.chatmessage(resolved)
        bui.screenmessage(f"Sent: {resolved}", color=(0.4, 1.0, 0.5))

    def _open_duration_picker_modal(self, cmd_entry: dict, client_id: int, target_label: str,
                                    ask_duration: bool = True, ask_reason: bool = False) -> None:
        """Select duration and/or reason (with complaint quick-tags) for custom commands."""
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        weak_self = weakref.ref(self)
        c_width = 430
        c_height = (368 if (ask_duration and ask_reason) else (262 if ask_duration else 238))
        uiscale = bui.app.ui_v1.uiscale
        is_clay = (_apw_get_ui_style() == 'clay')
        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.44 if uiscale is babase.UIScale.SMALL else
                   1.16 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))
        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.96)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.85, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 22), size=(0, 0),
            h_align='center', v_align='center',
            text=f"Command: {cmd_entry.get('label', 'Command')}", scale=0.78, color=(1.0, 0.85, 0.35), maxwidth=c_width - 36)
        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 42), size=(0, 0),
            h_align='center', v_align='center',
            text=f"Target: {target_label}", scale=0.52, color=(0.72, 0.84, 0.96), maxwidth=c_width - 36)

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        custom_dur_ref = [None]
        reason_ref = [None]

        def _submit(dur_override=None):
            dur_val = dur_override
            if dur_val is None:
                if ask_duration and custom_dur_ref[0] is not None:
                    dur_val = (bui.textwidget(query=custom_dur_ref[0]) or '').strip()
                    if not dur_val:
                        bui.screenmessage("Enter duration value!", color=(1.0, 0.35, 0.35))
                        return
                else:
                    dur_val = "1"
            rsn_val = ""
            if ask_reason and reason_ref[0] is not None:
                rsn_val = (bui.textwidget(query=reason_ref[0]) or '').strip()
            _close()
            inst = weak_self()
            if inst is not None:
                inst._execute_custom_command(cmd_entry, client_id, duration=str(dur_val), reason=rsn_val)

        cur_y = c_height - 64

        if ask_duration:
            bui.textwidget(
                parent=cnt, position=(16, cur_y), size=(0, 0),
                h_align='left', v_align='center',
                text='Duration (days):', scale=0.50, color=(0.72, 0.86, 0.98))
            cur_y -= 36
            presets_r1 = [("1 Day", "1"), ("3 Days", "3"), ("7 Days", "7")]
            bw1 = (c_width - 44) / 3
            for idx, (lbl, sec) in enumerate(presets_r1):
                def _on_dur_btn(v=sec):
                    if not ask_reason:
                        _submit(dur_override=v)
                    elif custom_dur_ref[0] is not None:
                        bui.textwidget(edit=custom_dur_ref[0], text=v)
                GlassButton(
                    parent=cnt, position=(16 + idx * (bw1 + 6), cur_y), size=(bw1, 28),
                    label=lbl, text_scale=0.52,
                    bg_color=(0.12, 0.24, 0.36), opacity=0.50,
                    border=True, border_color=ol, border_opacity=0.65, border_thickness=1.1,
                    on_activate_call=_on_dur_btn)
            cur_y -= 34
            presets_r2 = [("14 Days", "14"), ("30 Days", "30"), ("Permanent (0)", "0")]
            for idx, (lbl, sec) in enumerate(presets_r2):
                def _on_dur_btn2(v=sec):
                    if not ask_reason:
                        _submit(dur_override=v)
                    elif custom_dur_ref[0] is not None:
                        bui.textwidget(edit=custom_dur_ref[0], text=v)
                GlassButton(
                    parent=cnt, position=(16 + idx * (bw1 + 6), cur_y), size=(bw1, 28),
                    label=lbl, text_scale=0.50,
                    bg_color=(0.18, 0.20, 0.32), opacity=0.50,
                    border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.65, border_thickness=1.1,
                    on_activate_call=_on_dur_btn2)
            cur_y -= 36
            bui.textwidget(
                parent=cnt, position=(16, cur_y + 14), size=(0, 0),
                h_align='left', v_align='center',
                text='Days:', scale=0.52, color=(0.75, 0.85, 0.96))
            custom_dur_ref[0] = _draw_glass_textbox(
                cnt, 74, cur_y, c_width - 92, 28, ol=ol,
                text='1', max_chars=12, opacity=0.78, border_opacity=0.55, border_thickness=1.1,
                description='Duration in days')
            cur_y -= 20

        if ask_reason:
            bui.textwidget(
                parent=cnt, position=(16, cur_y), size=(0, 0),
                h_align='left', v_align='center',
                text='Reason (tap tags or type):', scale=0.50, color=(0.72, 0.86, 0.98))
            cur_y -= 34

            def _append_tag(tag_s: str):
                if reason_ref[0] is not None:
                    curr = bui.textwidget(query=reason_ref[0]) or ''
                    sep = ', ' if curr.strip() else ''
                    bui.textwidget(edit=reason_ref[0], text=f"{curr.strip()}{sep}{tag_s}")

            r_tags_1 = ['Abuse', 'Rejoin', 'Betraying']
            r_tags_2 = ['Parental Abuse', 'Spamming', 'Cheating']
            tbw = (c_width - 44) / 3
            for ti, tg in enumerate(r_tags_1):
                GlassButton(
                    parent=cnt, position=(16 + ti * (tbw + 6), cur_y), size=(tbw, 25),
                    label=tg, text_scale=0.48,
                    bg_color=(0.14, 0.24, 0.38), opacity=0.48,
                    border=True, border_color=ol, border_opacity=0.55, border_thickness=1.0,
                    on_activate_call=babase.CallPartial(_append_tag, tg))
            cur_y -= 31
            for ti, tg in enumerate(r_tags_2):
                GlassButton(
                    parent=cnt, position=(16 + ti * (tbw + 6), cur_y), size=(tbw, 25),
                    label=tg, text_scale=0.46,
                    bg_color=(0.14, 0.24, 0.38), opacity=0.48,
                    border=True, border_color=ol, border_opacity=0.55, border_thickness=1.0,
                    on_activate_call=babase.CallPartial(_append_tag, tg))
            cur_y -= 38
            reason_ref[0] = _draw_glass_textbox(
                cnt, 16, cur_y, c_width - 32, 30, ol=ol,
                text='', max_chars=90, opacity=0.78, border_opacity=0.60, border_thickness=1.1,
                description='Reason (optional)')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        GlassButton(
            parent=cnt, size=(126, 32), position=(16, 14), label='Cancel',
            bg_color=(0.35, 0.16, 0.18), opacity=0.45,
            border=True, border_color=(1.0, 0.45, 0.48), border_opacity=0.75, border_thickness=1.2,
            on_activate_call=_close)
        GlassButton(
            parent=cnt, size=(146, 32), position=(c_width - 162, 14),
            label='Continue', text_scale=0.58,
            bg_color=(0.14, 0.42, 0.24), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_submit)

    def _open_confirm_command_modal(self, title_lbl: str, resolved_cmd: str, target_label: str) -> None:
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        c_width, c_height = 420, 185
        uiscale = bui.app.ui_v1.uiscale
        is_clay = (_apw_get_ui_style() == 'clay')
        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.50 if uiscale is babase.UIScale.SMALL else
                   1.20 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))
        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.96)
        _draw_border(cnt, 0, 0, c_width, c_height, color=(1.0, 0.65, 0.25), opacity=0.85, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 24), size=(0, 0),
            h_align='center', v_align='center',
            text=f"Confirm: {title_lbl}", scale=0.78, color=(1.0, 0.85, 0.35), maxwidth=c_width - 28)
        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 52), size=(0, 0),
            h_align='center', v_align='center',
            text=f"Target: {target_label}", scale=0.58, color=(0.75, 0.85, 0.96), maxwidth=c_width - 28)

        _draw_panel_bg(cnt, 16, c_height - 122, c_width - 32, 46, color=(0.02, 0.04, 0.07), opacity=0.80)
        _draw_border(cnt, 16, c_height - 122, c_width - 32, 46, color=ol, opacity=0.50, thickness=1.0)
        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 99), size=(0, 0),
            h_align='center', v_align='center',
            text=babase.Lstr(value=resolved_cmd), scale=0.68, color=(0.55, 1.0, 0.72), maxwidth=c_width - 48)

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        def _send_now():
            bs.chatmessage(resolved_cmd)
            bui.screenmessage(f"Sent: {resolved_cmd}", color=(0.4, 1.0, 0.5))
            _close()

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        GlassButton(
            parent=cnt, size=(120, 34), position=(16, 12), label='Cancel',
            bg_color=(0.35, 0.16, 0.18), opacity=0.45,
            border=True, border_color=(1.0, 0.45, 0.48), border_opacity=0.75, border_thickness=1.2,
            on_activate_call=_close)
        GlassButton(
            parent=cnt, size=(145, 34), position=(c_width - 161, 12), label='Send Now',
            bg_color=(0.14, 0.42, 0.24), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.90, border_thickness=1.3,
            on_activate_call=_send_now)

    def _open_cmd_vars_help_modal(self, ol=(0.4, 1.0, 0.5)) -> None:
        """Shows what every Command Maker placeholder variable does with examples."""
        c_width, c_height = 520, 392
        uiscale = bui.app.ui_v1.uiscale
        is_clay = (_apw_get_ui_style() == 'clay')
        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.35 if uiscale is babase.UIScale.SMALL else
                   1.12 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.97)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.88, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 22), size=(0, 0),
            h_align='center', v_align='center',
            text='Command Variables & Examples', scale=0.78, color=(1.0, 0.88, 0.35))
        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 42), size=(0, 0),
            h_align='center', v_align='center',
            text='Tap any {var} chip in Command Maker to insert it automatically',
            scale=0.47, color=(0.68, 0.78, 0.90))

        entries = [
            ("{cid}  / $cid", "Target player's Client ID number", "/kick {cid}  ->  /kick 4"),
            ("{acc}  / $acc", "Target account display string", "/give {acc} 100  ->  /give Normiii 100"),
            ("{name} / $name", "Current in-game character profile name", "Hi {name}!  ->  Hi Spaz!"),
            ("{nick} / $nick", "Saved local nickname (or falls back to name)", "/pm {nick} gg  ->  /pm Bro gg"),
            ("{aid}  / $aid", "Resolved Ballistica V2 Account ID", "/info {aid}  ->  /info a-1A2B3C..."),
            ("{me}   / $me", "Your own BombSquad account name", "/msg {cid} from {me}"),
            ("{dur}  / $dur", "Prompts duration picker in days", "/ban {cid} {dur}  ->  /ban 4 7"),
        ]

        y = c_height - 62
        row_h = 37
        for var_lbl, desc, ex in entries:
            _draw_panel_bg(cnt, 12, y - row_h, c_width - 24, row_h, color=(0.07, 0.10, 0.16), opacity=0.72)
            _draw_border(cnt, 12, y - row_h, c_width - 24, row_h, color=ol, opacity=0.35, thickness=1.0)
            bui.textwidget(
                parent=cnt, position=(20, y - 12), size=(0, 0),
                h_align='left', v_align='center',
                text=babase.Lstr(value=var_lbl), scale=0.52, color=(0.50, 0.95, 1.0), maxwidth=125)
            bui.textwidget(
                parent=cnt, position=(145, y - 12), size=(0, 0),
                h_align='left', v_align='center',
                text=desc, scale=0.48, color=(0.92, 0.96, 1.0), maxwidth=c_width - 165)
            bui.textwidget(
                parent=cnt, position=(145, y - 27), size=(0, 0),
                h_align='left', v_align='center',
                text=babase.Lstr(value=f"Ex: {ex}"), scale=0.44, color=(0.55, 0.90, 0.70), maxwidth=c_width - 165)
            y -= (row_h + 4)

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        GlassButton(
            parent=cnt, position=(c_width - 132, 10), size=(120, 34),
            label='Got It', text_scale=0.66,
            bg_color=(0.14, 0.36, 0.28), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    def _open_command_maker_window(self, on_back=None) -> None:
        """Cyber-Glass Custom Command Maker: build, edit, reorder & configure commands."""
        c_width, c_height = 560, 476
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.40 if uiscale is babase.UIScale.SMALL else
                   1.14 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.96)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.82, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 22), size=(0, 0),
            h_align='center', v_align='center',
            text='Custom Command Maker', scale=0.80, color=(1.0, 0.88, 0.35), maxwidth=c_width - 110)
        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 40), size=(0, 0),
            h_align='center', v_align='center',
            text='Use via Player Name tap -> Custom Cmd (or 👥 -> Online -> 🛠️)',
            scale=0.48, color=(0.68, 0.78, 0.90), maxwidth=c_width - 110)

        GlassButton(
            parent=cnt, position=(c_width - 48, c_height - 44), size=(28, 28),
            label='ⓘ', text_scale=0.68,
            bg_color=(0.12, 0.24, 0.38), opacity=0.55,
            text_color=(0.60, 0.92, 1.0),
            border=True, border_color=(0.40, 0.82, 1.0), border_opacity=0.80, border_thickness=1.2,
            on_activate_call=babase.CallPartial(self._open_cmd_vars_help_modal, ol))

        cmds = self._get_custom_commands()
        state = {"edit_idx": None, "direct": True, "confirm": True}

        list_x, list_y, list_w, list_h = 20, 238, c_width - 40, 180
        _draw_panel_bg(cnt, list_x, list_y, list_w, list_h, color=(0.03, 0.05, 0.08), opacity=0.78)
        _draw_border(cnt, list_x, list_y, list_w, list_h, color=ol, opacity=0.45, thickness=1.0)
        scroll = bui.scrollwidget(
            parent=cnt, position=(list_x + 4, list_y + 4), size=(list_w - 8, list_h - 8),
            color=_apw_clay_panel_color() if is_clay else (0.04, 0.06, 0.10),
            highlight=False, border_opacity=0.5 if is_clay else 0.0)
        list_col = bui.columnwidget(parent=scroll, border=0, margin=3)

        ed_x, ed_y, ed_w, ed_h = 20, 58, c_width - 40, 170
        _draw_panel_bg(cnt, ed_x, ed_y, ed_w, ed_h, color=(0.06, 0.09, 0.14), opacity=0.88)
        _draw_border(cnt, ed_x, ed_y, ed_w, ed_h, color=ol, opacity=0.58, thickness=1.2)

        mode_hdr = bui.textwidget(
            parent=cnt, position=(26, 214), size=(0, 0),
            h_align='left', v_align='center',
            text='Create New Command', scale=0.54, color=(0.55, 0.92, 1.0))

        bui.textwidget(
            parent=cnt, position=(26, 188), size=(0, 0),
            h_align='left', v_align='center',
            text='Label:', scale=0.52, color=(0.78, 0.85, 0.95))
        label_field = _draw_glass_textbox(
            cnt, 82, 174, 112, 28, ol=ol,
            max_chars=28, opacity=0.78, border_opacity=0.55, border_thickness=1.1,
            description='Command label')

        bui.textwidget(
            parent=cnt, position=(206, 188), size=(0, 0),
            h_align='left', v_align='center',
            text='Cmd:', scale=0.52, color=(0.78, 0.85, 0.95))
        cmd_field = _draw_glass_textbox(
            cnt, 252, 174, 282, 28, ol=ol,
            max_chars=140, opacity=0.78, border_opacity=0.55, border_thickness=1.1,
            description='Command template, e.g. /ban {cid} {dur}')

        bui.textwidget(
            parent=cnt, position=(26, 148), size=(0, 0),
            h_align='left', v_align='center',
            text='Vars:', scale=0.48, color=(0.68, 0.78, 0.90))

        def _insert_var(tok: str) -> None:
            cur = bui.textwidget(query=cmd_field) or ""
            sep = "" if (not cur or cur.endswith((" ", "/", ":"))) else " "
            bui.textwidget(edit=cmd_field, text=cur + sep + tok)

        var_tokens = ["{cid}", "{acc}", "{name}", "{nick}", "{aid}", "{dur}", "{reason}"]
        for v_i, v_tok in enumerate(var_tokens):
            vx = 68 + v_i * 67
            GlassButton(
                parent=cnt, position=(vx, 134), size=(60, 25),
                label=v_tok, text_scale=0.44,
                bg_color=(0.10, 0.16, 0.26), opacity=0.45,
                text_color=(0.55, 0.92, 1.0),
                border=True, border_color=(0.35, 0.78, 1.0), border_opacity=0.55, border_thickness=1.0,
                on_activate_call=babase.CallPartial(_insert_var, v_tok))

        mode_btn = GlassButton(
            parent=cnt, position=(26, 98), size=(246, 26),
            label='Mode: Instant Send', text_scale=0.50,
            bg_color=(0.12, 0.30, 0.20), opacity=0.50,
            border=True, border_color=ol, border_opacity=0.70, border_thickness=1.1)

        confirm_btn = GlassButton(
            parent=cnt, position=(286, 98), size=(248, 26),
            label='Guard: Ask Confirm', text_scale=0.50,
            bg_color=(0.28, 0.22, 0.10), opacity=0.50,
            border=True, border_color=(1.0, 0.75, 0.30), border_opacity=0.70, border_thickness=1.1)

        save_btn = GlassButton(
            parent=cnt, position=(26, 64), size=(214, 26),
            label='Add Command', text_scale=0.56,
            bg_color=(0.14, 0.42, 0.24), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2)

        def _sync_editor_controls():
            is_ed = (state["edit_idx"] is not None)
            if is_ed:
                bui.textwidget(edit=mode_hdr, text=f"Editing Command #{state['edit_idx'] + 1}", color=(1.0, 0.85, 0.35))
                save_btn.set_text('Update Command')
            else:
                bui.textwidget(edit=mode_hdr, text='Create New Command', color=(0.55, 0.92, 1.0))
                save_btn.set_text('Add Command')

            if state["direct"]:
                mode_btn.set_text('Mode: Instant Send')
                mode_btn.set_color(bg_color=(0.12, 0.30, 0.20), opacity=0.50, text_color=(0.85, 1.0, 0.88))
                mode_btn.set_border_color(color=ol, opacity=0.75)
                if state["confirm"]:
                    confirm_btn.set_text('Guard: Ask Confirm')
                    confirm_btn.set_color(bg_color=(0.28, 0.22, 0.10), opacity=0.52, text_color=(1.0, 0.90, 0.65))
                    confirm_btn.set_border_color(color=(1.0, 0.75, 0.30), opacity=0.75)
                else:
                    confirm_btn.set_text('Guard: Direct Send')
                    confirm_btn.set_color(bg_color=(0.30, 0.12, 0.14), opacity=0.52, text_color=(1.0, 0.72, 0.72))
                    confirm_btn.set_border_color(color=(1.0, 0.42, 0.45), opacity=0.75)
            else:
                mode_btn.set_text('Mode: Fill Chat Draft')
                mode_btn.set_color(bg_color=(0.12, 0.22, 0.36), opacity=0.52, text_color=(0.70, 0.90, 1.0))
                mode_btn.set_border_color(color=(0.40, 0.78, 1.0), opacity=0.75)
                confirm_btn.set_text('Draft (Edit Before Send)')
                confirm_btn.set_color(bg_color=(0.10, 0.13, 0.18), opacity=0.35, text_color=(0.65, 0.72, 0.82))
                confirm_btn.set_border_color(color=(0.45, 0.55, 0.68), opacity=0.40)

        def _toggle_mode():
            state["direct"] = not state["direct"]
            _sync_editor_controls()

        def _toggle_confirm():
            if not state["direct"]:
                bui.screenmessage("Draft mode always opens in chat box first!", color=(0.55, 0.85, 1.0))
                return
            state["confirm"] = not state["confirm"]
            _sync_editor_controls()

        mode_btn.set_on_activate(_toggle_mode)
        confirm_btn.set_on_activate(_toggle_confirm)

        def _clear_editor():
            state["edit_idx"] = None
            state["direct"] = True
            state["confirm"] = True
            bui.textwidget(edit=label_field, text='')
            bui.textwidget(edit=cmd_field, text='')
            _sync_editor_controls()
            _rebuild_list()

        def _load_for_edit(idx: int):
            if 0 <= idx < len(cmds):
                item = cmds[idx]
                state["edit_idx"] = idx
                state["direct"] = bool(item.get("direct", True))
                state["confirm"] = bool(item.get("confirm", False))
                bui.textwidget(edit=label_field, text=item.get("label", ""))
                bui.textwidget(edit=cmd_field, text=item.get("cmd", ""))
                _sync_editor_controls()
                _rebuild_list()

        def _move_cmd(idx: int, delta: int):
            ni = idx + delta
            if 0 <= idx < len(cmds) and 0 <= ni < len(cmds):
                cmds[idx], cmds[ni] = cmds[ni], cmds[idx]
                if state["edit_idx"] == idx:
                    state["edit_idx"] = ni
                elif state["edit_idx"] == ni:
                    state["edit_idx"] = idx
                AlphaPartyWindow._save_custom_commands(cmds)
                _sync_editor_controls()
                _rebuild_list()

        def _delete_cmd(idx: int):
            if 0 <= idx < len(cmds):
                cmds.pop(idx)
                if state["edit_idx"] == idx:
                    state["edit_idx"] = None
                    bui.textwidget(edit=label_field, text='')
                    bui.textwidget(edit=cmd_field, text='')
                elif state["edit_idx"] is not None and state["edit_idx"] > idx:
                    state["edit_idx"] -= 1
                AlphaPartyWindow._save_custom_commands(cmds)
                _sync_editor_controls()
                _rebuild_list()

        def _save_or_add():
            new_cmd = (bui.textwidget(query=cmd_field) or "").strip()
            new_lbl = (bui.textwidget(query=label_field) or "").strip() or new_cmd[:24]
            if not new_cmd:
                bui.screenmessage("Command template cannot be empty!", color=(1.0, 0.35, 0.35))
                return
            entry = {
                "label": new_lbl[:28],
                "cmd": new_cmd,
                "direct": bool(state["direct"]),
                "confirm": bool(state["confirm"]) if state["direct"] else False,
            }
            if state["edit_idx"] is not None and 0 <= state["edit_idx"] < len(cmds):
                cmds[state["edit_idx"]] = entry
                bui.screenmessage(f"Updated '{entry['label']}'", color=(0.4, 1.0, 0.5))
            else:
                cmds.append(entry)
                bui.screenmessage(f"Added '{entry['label']}'", color=(0.4, 1.0, 0.5))
            AlphaPartyWindow._save_custom_commands(cmds)
            _clear_editor()

        def _reset_defaults():
            cmds[:] = [dict(x) for x in AlphaPartyWindow._DEFAULT_CUSTOM_COMMANDS]
            AlphaPartyWindow._save_custom_commands(cmds)
            bui.screenmessage("Restored default commands", color=(1.0, 0.85, 0.35))
            _clear_editor()

        save_btn.set_on_activate(_save_or_add)

        GlassButton(
            parent=cnt, position=(252, 64), size=(126, 26),
            label='New / Clear', text_scale=0.52,
            bg_color=(0.14, 0.18, 0.26), opacity=0.45,
            border=True, border_color=(0.55, 0.72, 0.90), border_opacity=0.60, border_thickness=1.1,
            on_activate_call=_clear_editor)
        GlassButton(
            parent=cnt, position=(390, 64), size=(144, 26),
            label='Reset Defaults', text_scale=0.50,
            bg_color=(0.30, 0.22, 0.12), opacity=0.45,
            border=True, border_color=(1.0, 0.75, 0.30), border_opacity=0.65, border_thickness=1.1,
            on_activate_call=_reset_defaults)

        def _rebuild_list():
            for child in list_col.get_children():
                child.delete()
            row_w = list_w - 28
            row_h = 44
            if not cmds:
                bui.textwidget(
                    parent=list_col, size=(row_w, 90),
                    h_align='center', v_align='center',
                    text='No custom commands yet — build one below!',
                    scale=0.62, color=(0.65, 0.72, 0.82))
                return

            for idx, entry in enumerate(cmds):
                is_sel = (state["edit_idx"] == idx)
                rc = bui.containerwidget(parent=list_col, size=(row_w, row_h), background=False)
                _draw_panel_bg(
                    rc, 0, 0, row_w, row_h,
                    color=(0.14, 0.26, 0.36) if is_sel else (0.09, 0.12, 0.18),
                    opacity=0.65 if is_sel else 0.48)
                _draw_border(
                    rc, 0, 0, row_w, row_h,
                    color=(0.45, 0.92, 1.0) if is_sel else ol,
                    opacity=0.88 if is_sel else 0.32, thickness=1.1)

                badge = "[Draft]" if not entry.get("direct", True) else ("[Confirm]" if entry.get("confirm", False) else "[Direct]")
                bui.textwidget(
                    parent=rc, position=(10, 30), size=(0, 0),
                    h_align='left', v_align='center',
                    text=f"{entry.get('label', '')}  {badge}",
                    scale=0.56, color=(1.0, 0.92, 0.55) if is_sel else (0.94, 0.96, 1.0),
                    maxwidth=row_w - 190)
                bui.textwidget(
                    parent=rc, position=(10, 12), size=(0, 0),
                    h_align='left', v_align='center',
                    text=babase.Lstr(value=entry.get('cmd', '')),
                    scale=0.49, color=(0.55, 0.90, 0.78),
                    maxwidth=row_w - 190)

                bx = row_w - 172
                GlassButton(
                    parent=rc, position=(bx, 8), size=(40, 26),
                    label='Edit', text_scale=0.48,
                    bg_color=(0.12, 0.24, 0.38), opacity=0.50,
                    border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.65, border_thickness=1.0,
                    on_activate_call=babase.CallPartial(_load_for_edit, idx))
                GlassButton(
                    parent=rc, position=(bx + 48, 8), size=(30, 26),
                    label='Up', text_scale=0.43,
                    bg_color=(0.12, 0.16, 0.22), opacity=0.45,
                    border=True, border_color=ol, border_opacity=0.45, border_thickness=1.0,
                    on_activate_call=babase.CallPartial(_move_cmd, idx, -1))
                GlassButton(
                    parent=rc, position=(bx + 86, 8), size=(30, 26),
                    label='Dn', text_scale=0.43,
                    bg_color=(0.12, 0.16, 0.22), opacity=0.45,
                    border=True, border_color=ol, border_opacity=0.45, border_thickness=1.0,
                    on_activate_call=babase.CallPartial(_move_cmd, idx, 1))
                GlassButton(
                    parent=rc, position=(bx + 124, 8), size=(38, 26),
                    label='Del', text_scale=0.46,
                    bg_color=(0.38, 0.14, 0.16), opacity=0.55,
                    border=True, border_color=(1.0, 0.42, 0.45), border_opacity=0.70, border_thickness=1.0,
                    on_activate_call=babase.CallPartial(_delete_cmd, idx))

        _sync_editor_controls()
        _rebuild_list()

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        def _go_back():
            _close()
            if callable(on_back):
                try:
                    on_back()
                except Exception:
                    pass

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        if callable(on_back):
            GlassButton(
                parent=cnt, position=(18, 18), size=(94, 32),
                label='← Back', text_scale=0.56,
                bg_color=(0.18, 0.22, 0.30), opacity=0.55,
                border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1,
                on_activate_call=_go_back)

        bui.textwidget(
            parent=cnt, position=(122 if callable(on_back) else 22, 32), size=(0, 0),
            h_align='left', v_align='center',
            text='Placeholders also accept $cid / $acc / $name / $nick / $aid / $dur',
            scale=0.44, color=(0.55, 0.65, 0.78),
            maxwidth=c_width - (280 if callable(on_back) else 180))

        GlassButton(
            parent=cnt, position=(c_width - 146, 18), size=(122, 32),
            label='Done', text_scale=0.64,
            bg_color=(0.16, 0.24, 0.34), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    def popup_menu_selected_choice(self, popup_window, choice: str) -> None:
        if self._popup_type == "QuickMessageSelect":
            if choice == "__manage_quick__":
                try:
                    cur_txt = (bui.textwidget(query=self._text_field) or "").strip()
                except Exception:
                    cur_txt = ""
                self._open_quick_replies_window(prefill=cur_txt)
            else:
                bui.textwidget(edit=self._text_field, text=choice)
                self._refresh_input_ping_hint()
        elif self._popup_type == "chatmessagepress":
            if choice == "translate":
                self._translate_selected_chat_msg()
            elif choice == "copy":
                if bui.clipboard_is_supported():
                    bui.clipboard_set_text(self.msg_user_selected)
                    bui.screenmessage("Copied message!", color=(0, 1, 0))
            elif choice == "reply":
                rep_txt = _apw_format_reply_prefix(self.msg_user_selected)
                if rep_txt:
                    bui.textwidget(edit=self._text_field, text=rep_txt)
                    self._refresh_input_ping_hint()
        elif self._popup_type == "partyMemberCommands":
            cid = self._popup_party_member_client_id
            if choice.startswith("cmd:"):
                try:
                    c_idx = int(choice.split(":", 1)[1])
                    cmds = self._get_custom_commands()
                    if 0 <= c_idx < len(cmds):
                        self._execute_custom_command(cmds[c_idx], cid)
                except Exception:
                    pass
            elif choice == "open_cmd_maker":
                self._open_command_maker_window()
        elif self._popup_type in ("partyMemberNamePress", "partyMemberMentionSelect"):
            cid = self._popup_party_member_client_id
            is_host = getattr(self, '_popup_party_member_is_host', False)
            prof, acc, nick = self._resolve_player_names(cid)

            if choice == "mention_menu":
                origin = popup_window.root_widget if popup_window else self._root_widget
                self._open_player_mention_picker(cid, origin)
            elif choice == "kick_vote":
                self._execute_kick_action(cid, is_host)
            elif choice == "kick_cmd":
                if is_host or cid == -1 or cid is None:
                    try:
                        bui.getsound('error').play()
                    except Exception:
                        pass
                    bui.screenmessage("Cannot kick host.", color=(1.0, 0.35, 0.35))
                else:
                    bs.chatmessage(f"/kick {cid}")
                    bui.screenmessage(f"Sent /kick {cid}", color=(1.0, 0.80, 0.35))
            elif choice == "info":
                self._on_player_info_press(cid, widget=popup_window.root_widget)
            elif choice == "set_nick":
                if acc:
                    self._open_set_nick_window(acc)
            elif choice == "mute_chat":
                if acc:
                    is_m = any(m == acc or _apw_clean_name(m) == _apw_clean_name(acc) for m in muted_chat_names)
                    if is_m:
                        _apw_set_chat_muted(acc, False, client_id=cid)
                        bs.broadcastmessage(f"Unmuted {acc}", color=(0.4, 1, 0.4))
                        self._rebuild_chat_after_unmute()
                    else:
                        _apw_set_chat_muted(acc, True, client_id=cid)
                        bs.broadcastmessage(f"Muted {acc}", color=(1, 0.7, 0.3))
            elif choice == "toggle_autogreet":
                if acc:
                    aid = ""
                    try:
                        aid = str(_apw_resolve_aid(client_id=cid, v2_id=acc, is_self=(cid == -1)) or "").strip()
                    except Exception:
                        aid = ""
                    ag_map = _apw_get_autogreet_players()
                    existing_key = _apw_find_autogreet_key(aid, acc, ag_map)
                    if existing_key is not None:
                        ag_map.pop(existing_key, None)
                        _apw_save_autogreet_players(ag_map)
                        bui.screenmessage(f"Removed {acc} from Auto Greet", color=(1.0, 0.75, 0.35))
                    else:
                        store_key = aid or acc
                        ag_map[store_key] = {"v2": acc, "aid": aid or acc}
                        _apw_save_autogreet_players(ag_map)
                        bui.screenmessage(f"Added {acc} to Auto Greet", color=(0.4, 1.0, 0.5))
            elif choice == "commands":
                self._on_party_member_commands_press(cid, is_host, popup_window.root_widget)
            elif choice == "complaint":
                self._open_complaint_window(cid)
            elif choice in ("mention_profile", "mention_account", "mention_nick", "@ this guy"):
                if choice == "mention_profile":
                    target_name = prof
                    if not target_name:
                        bui.screenmessage("No profile name yet (player hasn't spawned)", color=(1.0, 0.78, 0.35))
                        return
                elif choice == "mention_account":
                    target_name = acc
                elif choice == "mention_nick":
                    target_name = nick
                    if not target_name:
                        bui.screenmessage("No nickname set for this player", color=(1.0, 0.78, 0.35))
                        return
                else:
                    target_name = prof or acc

                if target_name:
                    if getattr(self, '_ui_style', 'glass') != 'clay' and self.active_tab != "chat":
                        self._switch_tab("chat")
                    curr_tf = bui.textwidget(query=self._text_field) or ""
                    sep = "" if (not curr_tf or curr_tf.endswith(" ")) else " "
                    bui.textwidget(edit=self._text_field, text=f"{curr_tf}{sep}{target_name} ")
                    self._refresh_input_ping_hint()
                    bui.containerwidget(edit=self._root_widget, selected_child=self._text_field)
            elif choice == "actions":
                self._on_party_member_press(cid, is_host, popup_window.root_widget)
        elif self._popup_type == "partyMemberPress":
            cid = self._popup_party_member_client_id
            is_host = getattr(self, '_popup_party_member_is_host', False)
            if choice == "kick_vote":
                self._execute_kick_action(cid, is_host)
            elif choice == "info":
                self._on_player_info_press(cid, widget=popup_window.root_widget)
            elif choice == "@ this guy":
                origin = popup_window.root_widget if popup_window else self._root_widget
                self._open_player_mention_picker(cid, origin)
            elif choice == "set_nick":
                acc = self._getObjectByID("account", cid)
                if acc:
                    self._open_set_nick_window(acc)
            elif choice == "mute_chat":
                acc = self._getObjectByID("account", cid)
                if acc:
                    is_m = any(m == acc or _apw_clean_name(m) == _apw_clean_name(acc) for m in muted_chat_names)
                    if is_m:
                        _apw_set_chat_muted(acc, False, client_id=cid)
                        bs.broadcastmessage(f"Unmuted {acc}", color=(0.4, 1, 0.4))
                        self._rebuild_chat_after_unmute()
                    else:
                        _apw_set_chat_muted(acc, True, client_id=cid)
                        bs.broadcastmessage(f"Muted {acc}", color=(1, 0.7, 0.3))
            elif choice == "toggle_autogreet":
                acc = self._getObjectByID("account", cid) or ""
                if acc:
                    aid = ""
                    try:
                        aid = str(_apw_resolve_aid(client_id=cid, v2_id=acc, is_self=(cid == -1)) or "").strip()
                    except Exception:
                        aid = ""
                    ag_map = _apw_get_autogreet_players()
                    existing_key = _apw_find_autogreet_key(aid, acc, ag_map)
                    if existing_key is not None:
                        ag_map.pop(existing_key, None)
                        _apw_save_autogreet_players(ag_map)
                        bui.screenmessage(f"Removed {acc} from Auto Greet", color=(1.0, 0.75, 0.35))
                    else:
                        store_key = aid or acc
                        ag_map[store_key] = {"v2": acc, "aid": aid or acc}
                        _apw_save_autogreet_players(ag_map)
                        bui.screenmessage(f"Added {acc} to Auto Greet", color=(0.4, 1.0, 0.5))
            elif choice == "complaint":
                self._open_complaint_window(cid)
        elif self._popup_type == "menu":
            is_muted = babase.app.config.resolve('Chat Muted')
            global screenmsg
            if choice == "mute":
                cfg = babase.app.config
                cfg['Chat Muted'] = not is_muted
                cfg.apply_and_commit()
            elif choice == "color":
                self._open_colors_window()
            elif choice == "customize" or choice == "customize_hub":
                self._open_customization_window()
            elif choice == "tools_hub":
                self._open_tools_hub_window()
            elif choice == "info_hub":
                self._open_info_hub_window()
            elif choice == "highlights":
                self._open_highlight_settings_window()
            elif choice == "tag_style":
                self._open_tag_style_window()
            elif choice == "server_history":
                self._open_server_history_window()
            elif choice == "chat_logs":
                self._open_chat_logs_window()
            elif choice == "translate":
                self._open_translate_settings_window()
            elif choice == "screenmsg":
                screenmsg = not screenmsg
                if screenmsg:
                    self.restore_screen_msg()
                else:
                    self.hide_screen_msg()
            elif choice == "cmd_maker":
                self._open_command_maker_window()
            elif choice == "autogreet":
                self._open_autogreet_window()
            elif choice == "player_lists":
                self._open_player_lists_window("muted")
            elif choice == "toggle_ui_style":
                self._toggle_ui_style()
            elif choice == "header_players":
                cur = _apw_show_header_players()
                babase.app.config['APW_Show_Header_Players'] = not cur
                babase.app.config.commit()
                self._refresh_header_players(force=True)
                if getattr(self, '_ui_style', 'glass') != 'clay' and self.active_tab == "players":
                    self._render_players_tab()
                bui.screenmessage(
                    f"Players Under Party Name: {'ON' if not cur else 'OFF'}",
                    color=(0.4, 1.0, 0.5))
            elif choice == "updates":
                self._open_updates_window()
            elif choice == "help":
                self._open_help_window()
            elif choice == "credits":
                self._open_credits_window()

    def _on_sorry_press(self) -> None:
        global _apw_sorry_ready_at
        now = time.monotonic()
        rem = _apw_sorry_ready_at - now
        if rem > 0.05:
            bui.screenmessage(f"Too fast! Wait {rem:.1f}s", color=(1.0, 0.78, 0.35))
            return
        _apw_sorry_ready_at = now + _APW_SORRY_DELAY
        bs.chatmessage(_apw_random_sorry())
        self._refresh_sorry_btn()

    def _refresh_sorry_btn(self) -> None:
        gb = getattr(self, '_sorry_button_gb', None)
        cb = getattr(self, '_sorry_button_clay', None)
        if (gb is None and cb is None) or not getattr(self, '_root_widget', None):
            return
        try:
            rem = _apw_sorry_ready_at - time.monotonic()
            if rem > 0.05:
                if gb is not None:
                    gb.set_text(f"{rem:.1f}s")
                    gb.set_color(bg_color=(0.14, 0.12, 0.10), opacity=0.35, text_color=(0.75, 0.75, 0.78))
                if cb is not None:
                    bui.buttonwidget(edit=cb, label=f"{rem:.1f}s", color=(0.35, 0.30, 0.25), textcolor=(0.82, 0.82, 0.85))
                babase.apptimer(0.2, babase.WeakCallStrict(self._refresh_sorry_btn))
            else:
                if gb is not None:
                    gb.set_text('Sorry!')
                    gb.set_color(bg_color=(0.24, 0.16, 0.10), opacity=0.38, text_color=(1.0, 0.88, 0.60))
                if cb is not None:
                    bui.buttonwidget(edit=cb, label='Sorry!', color=(0.55, 0.38, 0.20), textcolor=(1.0, 0.92, 0.72))
        except Exception:
            pass

    def _open_autogreet_window(self, on_back=None) -> None:
        """Simple, clear Cyber-Glass Auto Greet Setup modal."""
        c_width, c_height = 430, 304
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        weak_self = weakref.ref(self)
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.48 if uiscale is babase.UIScale.SMALL else
                   1.18 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.96)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.84, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 20), size=(0, 0),
            h_align='center', v_align='center',
            text='👋 Auto Greet Setup', scale=0.82, color=(1.0, 0.88, 0.35))
        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 39), size=(0, 0),
            h_align='center', v_align='center',
            text='Automatically greet friends on join or reply when greeted',
            scale=0.47, color=(0.68, 0.78, 0.90), maxwidth=c_width - 28)

        st = _apw_get_autogreet_cfg()

        en_btn = GlassButton(
            parent=cnt, position=(14, c_height - 88), size=(c_width - 28, 30),
            label='', text_scale=0.58,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.2)
        jm_btn = GlassButton(
            parent=cnt, position=(14, c_height - 124), size=(c_width - 28, 30),
            label='', text_scale=0.55,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.2)
        cr_btn = GlassButton(
            parent=cnt, position=(14, c_height - 160), size=(c_width - 28, 30),
            label='', text_scale=0.55,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.2)

        bui.textwidget(
            parent=cnt, position=(16, c_height - 180), size=(0, 0),
            h_align='left', v_align='center',
            text='Greet Message ({name} = player, {acc} = V2 tag):',
            scale=0.47, color=(0.72, 0.84, 0.96), maxwidth=c_width - 32)
        join_msg_field = _draw_glass_textbox(
            cnt, 14, c_height - 232, c_width - 28, 32, ol=ol,
            text=st["join_msg"], max_chars=120,
            opacity=0.78, border_opacity=0.60, border_thickness=1.1,
            description='Custom greeting message')

        def _sync():
            if st["enabled"]:
                en_btn.set_text('Auto Greet: ON')
                en_btn.set_color(bg_color=(0.12, 0.34, 0.22), opacity=0.55, text_color=(0.85, 1.0, 0.88))
                en_btn.set_border_color(color=ol, opacity=0.85)
            else:
                en_btn.set_text('Auto Greet: OFF')
                en_btn.set_color(bg_color=(0.24, 0.14, 0.16), opacity=0.45, text_color=(1.0, 0.78, 0.78))
                en_btn.set_border_color(color=(1.0, 0.45, 0.48), opacity=0.75)

            jm_labels = {
                'list': f"On Join: Saved List ({len(_apw_get_autogreet_players())})",
                'all': 'On Join: Everyone',
                'off': 'On Join: Off',
            }
            jm_btn.set_text(jm_labels.get(st["join_mode"], jm_labels['list']))
            jm_active = st["join_mode"] != 'off'
            jm_btn.set_color(
                bg_color=(0.12, 0.24, 0.36) if jm_active else (0.12, 0.14, 0.18),
                opacity=0.50 if jm_active else 0.35,
                text_color=(0.85, 0.95, 1.0) if jm_active else (0.68, 0.74, 0.82))

            if st["chat_reply"]:
                cr_btn.set_text('Reply When Greeted ("Hi"): ON')
                cr_btn.set_color(bg_color=(0.12, 0.28, 0.30), opacity=0.50, text_color=(0.85, 0.98, 0.95))
            else:
                cr_btn.set_text('Reply When Greeted ("Hi"): OFF')
                cr_btn.set_color(bg_color=(0.12, 0.14, 0.18), opacity=0.35, text_color=(0.68, 0.74, 0.82))

        def _toggle_en():
            st["enabled"] = not st["enabled"]
            _sync()

        def _cycle_jm():
            order = ['list', 'all', 'off']
            cur = st["join_mode"] if st["join_mode"] in order else 'list'
            st["join_mode"] = order[(order.index(cur) + 1) % len(order)]
            _sync()

        def _toggle_cr():
            st["chat_reply"] = not st["chat_reply"]
            _sync()

        en_btn.set_on_activate(_toggle_en)
        jm_btn.set_on_activate(_cycle_jm)
        cr_btn.set_on_activate(_toggle_cr)
        _sync()

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        def _open_list():
            _close()
            inst = weak_self()
            if inst is not None:
                inst._open_player_lists_window("autogreet")

        def _save():
            msg_val = (bui.textwidget(query=join_msg_field) or '').strip() or 'Hey {name}, welcome!'
            cfg = babase.app.config
            cfg['APW_AutoGreet_Enabled'] = bool(st["enabled"])
            cfg['APW_AutoGreet_JoinMode'] = st["join_mode"]
            cfg['APW_AutoGreet_Chat'] = bool(st["chat_reply"])
            cfg['APW_AutoGreet_Message'] = msg_val
            cfg['APW_AutoGreet_Reply'] = msg_val
            cfg.commit()
            bui.screenmessage(
                f"Auto Greet {'Enabled' if st['enabled'] else 'Disabled'}",
                color=(0.4, 1.0, 0.5) if st["enabled"] else (1.0, 0.75, 0.35))
            _close()

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        def _go_back():
            _close()
            if callable(on_back):
                try:
                    on_back()
                except Exception:
                    pass

        GlassButton(
            parent=cnt, size=(96, 34), position=(14, 12),
            label='← Back' if callable(on_back) else 'Cancel',
            bg_color=(0.20, 0.22, 0.30) if callable(on_back) else (0.35, 0.16, 0.18),
            opacity=0.52 if callable(on_back) else 0.45,
            border=True, border_color=ol if callable(on_back) else (1.0, 0.45, 0.48),
            border_opacity=0.75, border_thickness=1.2,
            on_activate_call=_go_back if callable(on_back) else _close)
        GlassButton(
            parent=cnt, size=(176, 34), position=(c_width * 0.5 - 88, 12), label='📋 Greet List (V2/AID)', text_scale=0.52,
            bg_color=(0.12, 0.24, 0.38), opacity=0.52,
            border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.75, border_thickness=1.2,
            on_activate_call=_open_list)
        GlassButton(
            parent=cnt, size=(96, 34), position=(c_width - 110, 12), label='Save',
            bg_color=(0.14, 0.42, 0.24), opacity=0.52,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_save)

    def _open_player_lists_window(self, initial_tab: str = "muted") -> None:
        """Unified Cyber-Glass Registry Page: Chat Muted, Settled Nicks & Auto Greet (V2 + AID)."""
        c_width, c_height = 530, 440
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        weak_self = weakref.ref(self)
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.42 if uiscale is babase.UIScale.SMALL else
                   1.14 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.96)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.84, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 20), size=(0, 0),
            h_align='center', v_align='center',
            text='Player Lists Registry', scale=0.82, color=(1.0, 0.88, 0.35))
        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 39), size=(0, 0),
            h_align='center', v_align='center',
            text='Manage Chat Muted, Settled Nicks & Auto Greet AID players',
            scale=0.47, color=(0.68, 0.78, 0.90), maxwidth=c_width - 28)

        active_tab = [initial_tab if initial_tab in ("online", "muted", "nicks", "autogreet") else "online"]

        tab_y = c_height - 80
        tab_w = (c_width - 42) / 4
        tab_btns: Dict[str, GlassButton] = {}

        list_x, list_y, list_w, list_h = 12, 54, c_width - 24, c_height - 144
        _draw_panel_bg(cnt, list_x, list_y, list_w, list_h, color=(0.03, 0.05, 0.08), opacity=0.78)
        _draw_border(cnt, list_x, list_y, list_w, list_h, color=ol, opacity=0.48, thickness=1.1)
        scroll = bui.scrollwidget(
            parent=cnt, position=(list_x + 4, list_y + 4), size=(list_w - 8, list_h - 8),
            color=_apw_clay_panel_color() if is_clay else (0.04, 0.06, 0.10),
            highlight=False, border_opacity=0.5 if is_clay else 0.0)
        list_col = bui.columnwidget(parent=scroll, border=0, margin=3)

        def _populate():
            cur = active_tab[0]
            for tk, tb in tab_btns.items():
                is_act = (tk == cur)
                tb.set_color(
                    bg_color=(0.14, 0.34, 0.25) if is_act else (0.08, 0.11, 0.16),
                    opacity=0.55 if is_act else 0.32,
                    text_color=(1, 1, 1) if is_act else (0.70, 0.80, 0.90))
                tb.set_border_color(color=ol, opacity=0.90 if is_act else 0.35)

            for ch in list_col.get_children():
                ch.delete()

            row_w = list_w - 28
            row_h = 46

            if cur == "online":
                roster = bs.get_game_roster() or []
                if not roster:
                    bui.textwidget(
                        parent=list_col, size=(row_w, 120),
                        h_align='center', v_align='center',
                        text='No players connected in lobby.',
                        scale=0.60, color=(0.62, 0.70, 0.80))
                    return
                for entry in roster:
                    cid = entry.get('client_id', -1)
                    v2_id = entry.get('display_string', 'Unknown')
                    ps = entry.get('players') or []
                    p_names = [str(p.get('name_full') or p.get('name') or '').strip() for p in ps]
                    p_names = [x for x in p_names if x]
                    pname = ", ".join(p_names) if p_names else v2_id
                    is_host = (cid == -1)
                    inst_ref = weak_self()
                    nick = inst_ref._get_nick(v2_id) if inst_ref else "add nick"
                    p_col, n_col = _apw_get_roster_colors()
                    has_nk = bool(nick and nick != "add nick")
                    p_txt = f"{'👑 ' if is_host else ''}{pname}"

                    rc = bui.containerwidget(parent=list_col, size=(row_w, 50), background=False)
                    _draw_panel_bg(rc, 0, 0, row_w, 48, color=(0.10, 0.14, 0.22), opacity=0.58)
                    _draw_border(rc, 0, 0, row_w, 48, color=(0.45, 1.0, 0.55) if is_host else ol, opacity=0.35, thickness=1.0)
                    avail_nw = row_w - 190
                    if has_nk:
                        p_maxw = max(70, avail_nw - 70)
                        bui.textwidget(
                            parent=rc, position=(10, 32), size=(0, 0),
                            h_align='left', v_align='center',
                            text=babase.Lstr(value=p_txt), scale=0.58,
                            color=p_col,
                            maxwidth=p_maxw)
                        try:
                            raw_pw = float(bui.get_string_width(p_txt, suppress_warning=True)) * 0.58
                        except Exception:
                            raw_pw = len(p_txt) * 7.5
                        drawn_pw = min(float(p_maxw), raw_pw)
                        bui.textwidget(
                            parent=rc, position=(10 + drawn_pw + 6, 32), size=(0, 0),
                            h_align='left', v_align='center',
                            text=babase.Lstr(value=f"({nick})"), scale=0.54,
                            color=n_col,
                            maxwidth=max(32, avail_nw - drawn_pw - 6))
                    else:
                        bui.textwidget(
                            parent=rc, position=(10, 32), size=(0, 0),
                            h_align='left', v_align='center',
                            text=babase.Lstr(value=p_txt), scale=0.58,
                            color=p_col,
                            maxwidth=avail_nw)
                    bui.textwidget(
                        parent=rc, position=(10, 14), size=(0, 0),
                        h_align='left', v_align='center',
                        text=f"V2: {v2_id} • {'HOST' if is_host else f'CID {cid}'}",
                        scale=0.45, color=(0.62, 0.80, 0.96), maxwidth=row_w - 190)

                    def _do_cmds(c=cid, h=is_host, r_w=rc):
                        i2 = weak_self()
                        if i2 is not None:
                            i2._on_party_member_commands_press(c, h, r_w)

                    def _do_info(c=cid, r_w=rc):
                        bui.containerwidget(edit=cnt, transition='out_scale')
                        i2 = weak_self()
                        if i2 is not None:
                            i2._on_player_info_press(c, r_w)

                    def _do_act(c=cid, h=is_host, r_w=rc):
                        i2 = weak_self()
                        if i2 is not None:
                            i2._on_party_member_press(c, h, r_w)

                    GlassButton(
                        parent=rc, position=(row_w - 176, 9), size=(36, 30),
                        label='🛠️', text_scale=0.54,
                        bg_color=(0.18, 0.24, 0.36), opacity=0.50,
                        border=True, border_color=(0.85, 0.75, 0.35), border_opacity=0.70, border_thickness=1.0,
                        on_activate_call=_do_cmds)
                    GlassButton(
                        parent=rc, position=(row_w - 134, 9), size=(52, 30),
                        label='Info', text_scale=0.52,
                        bg_color=(0.10, 0.32, 0.46), opacity=0.48,
                        border=True, border_color=(0.35, 0.85, 1.0), border_opacity=0.75, border_thickness=1.0,
                        on_activate_call=_do_info)
                    GlassButton(
                        parent=rc, position=(row_w - 76, 9), size=(70, 30),
                        label='Actions', text_scale=0.52,
                        bg_color=(0.18, 0.32, 0.48), opacity=0.48,
                        border=True, border_color=ol, border_opacity=0.72, border_thickness=1.0,
                        on_activate_call=_do_act)

            elif cur == "muted":
                reg = _apw_get_muted_registry()
                for m in list(muted_chat_names):
                    mk = _apw_clean_name(m) or m
                    if mk not in reg:
                        reg[mk] = {"v2": m, "aid": ""}
                if not reg:
                    bui.textwidget(
                        parent=list_col, size=(row_w, 120),
                        h_align='center', v_align='center',
                        text='No players muted from Party Window yet.',
                        scale=0.60, color=(0.62, 0.70, 0.80))
                    return
                for mk, info in list(reg.items()):
                    v2_disp = info.get("v2") or mk
                    aid_disp = info.get("aid") or "Unknown AID"
                    rc = bui.containerwidget(parent=list_col, size=(row_w, row_h), background=False)
                    _draw_panel_bg(rc, 0, 0, row_w, row_h, color=(0.10, 0.13, 0.19), opacity=0.55)
                    _draw_border(rc, 0, 0, row_w, row_h, color=ol, opacity=0.30, thickness=1.0)
                    bui.textwidget(
                        parent=rc, position=(10, 31), size=(0, 0),
                        h_align='left', v_align='center',
                        text=f"V2: {v2_disp}", scale=0.58, color=(1.0, 0.92, 0.72), maxwidth=row_w - 110)
                    bui.textwidget(
                        parent=rc, position=(10, 13), size=(0, 0),
                        h_align='left', v_align='center',
                        text=f"AID: {aid_disp}", scale=0.45, color=(0.60, 0.78, 0.95), maxwidth=row_w - 110)

                    def _unmute(target_v2=v2_disp):
                        _apw_set_chat_muted(target_v2, False)
                        bui.screenmessage(f"Unmuted {target_v2}", color=(0.4, 1.0, 0.5))
                        _populate()
                        inst = _apw_active_window_ref() if _apw_active_window_ref is not None else None
                        if inst is not None:
                            inst._rebuild_chat_after_unmute()

                    GlassButton(
                        parent=rc, position=(row_w - 94, 9), size=(86, 28),
                        label='Unmute', text_scale=0.52,
                        bg_color=(0.14, 0.36, 0.24), opacity=0.52,
                        border=True, border_color=ol, border_opacity=0.75, border_thickness=1.0,
                        on_activate_call=_unmute)

            elif cur == "nicks":
                nicks = babase.app.config.get('players nick', {})
                nicks = nicks if isinstance(nicks, dict) else {}
                nick_candidates = []
                for r in (bs.get_game_roster() or []):
                    r_acc = str(r.get("display_string") or "").strip()
                    if r_acc and r_acc not in nicks:
                        nick_candidates.append(r_acc)
                if nick_candidates:
                    hdr_n = bui.containerwidget(parent=list_col, size=(row_w, 34), background=False)
                    bui.textwidget(
                        parent=hdr_n, position=(6, 17), size=(0, 0),
                        h_align='left', v_align='center',
                        text='Set for lobby:', scale=0.48, color=(0.65, 0.85, 1.0))
                    px = 104
                    shown_n = nick_candidates[:3]
                    bw_n = min(124, max(64, (row_w - 110) // len(shown_n) - 4))
                    for c_acc in shown_n:
                        def _pick_nk(ak=c_acc):
                            bui.containerwidget(edit=cnt, transition='out_scale')
                            inst = weak_self()
                            if inst is not None:
                                inst._open_set_nick_window(ak)
                        GlassButton(
                            parent=hdr_n, position=(px, 4), size=(bw_n, 26),
                            label=f"+ {c_acc[:12]}", text_scale=0.45,
                            bg_color=(0.14, 0.30, 0.38), opacity=0.52,
                            border=True, border_color=ol, border_opacity=0.65, border_thickness=1.0,
                            on_activate_call=_pick_nk)
                        px += bw_n + 4

                if not nicks:
                    bui.textwidget(
                        parent=list_col, size=(row_w, 100),
                        h_align='center', v_align='center',
                        text='No custom nicknames settled yet.\nTap a player name -> Set Nickname or pick above.',
                        scale=0.56, color=(0.62, 0.70, 0.80))
                    return
                _, n_col = _apw_get_roster_colors()
                for acc_k, nick_val in list(nicks.items()):
                    rc = bui.containerwidget(parent=list_col, size=(row_w, row_h), background=False)
                    _draw_panel_bg(rc, 0, 0, row_w, row_h, color=(0.10, 0.13, 0.19), opacity=0.55)
                    _draw_border(rc, 0, 0, row_w, row_h, color=ol, opacity=0.30, thickness=1.0)
                    bui.textwidget(
                        parent=rc, position=(10, 31), size=(0, 0),
                        h_align='left', v_align='center',
                        text=f"Nick: {nick_val}", scale=0.58, color=n_col, maxwidth=row_w - 135)
                    bui.textwidget(
                        parent=rc, position=(10, 13), size=(0, 0),
                        h_align='left', v_align='center',
                        text=f"V2 Tag: {acc_k}", scale=0.45, color=(0.72, 0.84, 0.96), maxwidth=row_w - 135)

                    def _edit_n(ak=acc_k):
                        bui.containerwidget(edit=cnt, transition='out_scale')
                        inst = weak_self()
                        if inst is not None:
                            inst._open_set_nick_window(ak)

                    def _del_n(ak=acc_k):
                        cfg = babase.app.config
                        if isinstance(cfg.get('players nick'), dict):
                            cfg['players nick'].pop(ak, None)
                            cfg.commit()
                        inst = weak_self()
                        if inst is not None:
                            inst._refresh_header_players(force=True)
                            if getattr(inst, '_ui_style', 'glass') != 'clay' and inst.active_tab == "players":
                                inst._render_players_tab()
                        _populate()

                    GlassButton(
                        parent=rc, position=(row_w - 122, 9), size=(54, 28),
                        label='Edit', text_scale=0.50,
                        bg_color=(0.12, 0.24, 0.38), opacity=0.50,
                        border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.65, border_thickness=1.0,
                        on_activate_call=_edit_n)
                    GlassButton(
                        parent=rc, position=(row_w - 64, 9), size=(56, 28),
                        label='Del', text_scale=0.50,
                        bg_color=(0.38, 0.14, 0.16), opacity=0.55,
                        border=True, border_color=(1.0, 0.42, 0.45), border_opacity=0.70, border_thickness=1.0,
                        on_activate_call=_del_n)

            elif cur == "autogreet":
                ag_map = _apw_get_autogreet_players()
                my_acc = _apw_get_my_account()
                online_candidates = []
                for r in (bs.get_game_roster() or []):
                    r_acc = str(r.get("display_string") or "").strip()
                    r_cid = r.get("client_id", -1)
                    if not r_acc or r_acc == my_acc:
                        continue
                    try:
                        r_aid = str(_apw_resolve_aid(client_id=r_cid, v2_id=r_acc, is_self=(r_cid == -1)) or "").strip()
                    except Exception:
                        r_aid = ""
                    if _apw_find_autogreet_key(r_aid, r_acc, ag_map) is None:
                        online_candidates.append((r_acc, r_aid or r_acc))

                if online_candidates:
                    per_row = 3
                    chunks = [online_candidates[i:i + per_row] for i in range(0, len(online_candidates), per_row)]
                    for row_idx, chunk in enumerate(chunks):
                        hdr_c = bui.containerwidget(parent=list_col, size=(row_w, 34), background=False)
                        if row_idx == 0:
                            bui.textwidget(
                                parent=hdr_c, position=(6, 17), size=(0, 0),
                                h_align='left', v_align='center',
                                text='Add from lobby:', scale=0.48, color=(0.65, 0.85, 1.0))
                        px = 110
                        bw = min(122, max(64, (row_w - 115) // len(chunk) - 4))
                        for c_acc, c_aid in chunk:
                            def _add_onl(va=c_acc, vd=c_aid):
                                m2 = _apw_get_autogreet_players()
                                m2[vd] = {"v2": va, "aid": vd}
                                _apw_save_autogreet_players(m2)
                                bui.screenmessage(f"Added {va} to Auto Greet", color=(0.4, 1.0, 0.5))
                                _populate()
                            GlassButton(
                                parent=hdr_c, position=(px, 4), size=(bw, 26),
                                label=f"+ {c_acc[:12]}", text_scale=0.45,
                                bg_color=(0.14, 0.34, 0.24), opacity=0.52,
                                border=True, border_color=ol, border_opacity=0.65, border_thickness=1.0,
                                on_activate_call=_add_onl)
                            px += bw + 4

                if not ag_map:
                    bui.textwidget(
                        parent=list_col, size=(row_w, 100),
                        h_align='center', v_align='center',
                        text='No Auto Greet players saved yet.\nTap a player name -> Add Auto Greet or click above.',
                        scale=0.56, color=(0.62, 0.70, 0.80))
                    return

                for ag_key, info in list(ag_map.items()):
                    v2_tag = info.get("v2") or ag_key
                    aid_str = info.get("aid") or ag_key
                    rc = bui.containerwidget(parent=list_col, size=(row_w, row_h), background=False)
                    _draw_panel_bg(rc, 0, 0, row_w, row_h, color=(0.10, 0.14, 0.20), opacity=0.55)
                    _draw_border(rc, 0, 0, row_w, row_h, color=ol, opacity=0.35, thickness=1.0)
                    bui.textwidget(
                        parent=rc, position=(10, 31), size=(0, 0),
                        h_align='left', v_align='center',
                        text=f"V2 Tag: {v2_tag}", scale=0.58, color=(0.55, 1.0, 0.78), maxwidth=row_w - 102)
                    bui.textwidget(
                        parent=rc, position=(10, 13), size=(0, 0),
                        h_align='left', v_align='center',
                        text=f"AID: {aid_str}", scale=0.45, color=(0.65, 0.80, 0.96), maxwidth=row_w - 102)

                    def _rem_ag(gk=ag_key):
                        m2 = _apw_get_autogreet_players()
                        m2.pop(gk, None)
                        _apw_save_autogreet_players(m2)
                        _populate()

                    GlassButton(
                        parent=rc, position=(row_w - 86, 9), size=(78, 28),
                        label='Remove', text_scale=0.50,
                        bg_color=(0.38, 0.14, 0.16), opacity=0.55,
                        border=True, border_color=(1.0, 0.42, 0.45), border_opacity=0.70, border_thickness=1.0,
                        on_activate_call=_rem_ag)

        def _switch(tk: str):
            active_tab[0] = tk
            _populate()

        for idx, (tk, tlbl) in enumerate([("online", "Online"), ("muted", "Muted"), ("nicks", "Nicks"), ("autogreet", "Auto Greet")]):
            tx = 12 + idx * (tab_w + 6)
            tab_btns[tk] = GlassButton(
                parent=cnt, position=(tx, tab_y), size=(tab_w, 30),
                label=tlbl, text_scale=0.55,
                bg_color=(0.08, 0.11, 0.16), opacity=0.32,
                border=True, border_color=ol, border_opacity=0.40, border_thickness=1.1,
                on_activate_call=babase.CallPartial(_switch, tk))

        _populate()

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        GlassButton(
            parent=cnt, position=(c_width * 0.5 - 65, 10), size=(130, 34),
            label='Done', text_scale=0.66,
            bg_color=(0.16, 0.24, 0.34), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    def _open_cyber_color_picker(self, tag_name: str, initial_color: tuple, title: str = "🎨 Custom Color Picker") -> None:
        """Pure Cyber-Glass RGB/Hex/Swatch color picker (replaces BombSquad clay ColorPickerExact)."""
        c_width, c_height = 440, 355
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        weak_self = weakref.ref(self)

        try:
            r0, g0, b0 = [max(0.0, min(1.0, float(v))) for v in initial_color[:3]]
        except Exception:
            r0, g0, b0 = (0.25, 0.45, 0.35)
        rgb = [r0, g0, b0]
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.45 if uiscale is babase.UIScale.SMALL else
                   1.16 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.97)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.88, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 20), size=(0, 0),
            h_align='center', v_align='center',
            text=title, scale=0.80, color=(1.0, 0.88, 0.35))

        is_text_preview = tag_name in ('roster_player', 'roster_nick')
        prev_bg = _draw_panel_bg(
            cnt, 14, c_height - 82, 118, 42,
            color=(0.08, 0.11, 0.17) if is_text_preview else tuple(rgb),
            opacity=0.95)
        _draw_border(cnt, 14, c_height - 82, 118, 42, color=ol, opacity=0.80, thickness=1.2)
        prev_txt_w = None
        if is_text_preview:
            prev_sample = 'PlayerName' if tag_name == 'roster_player' else '(Nickname)'
            prev_txt_w = bui.textwidget(
                parent=cnt, position=(73, c_height - 61), size=(0, 0),
                h_align='center', v_align='center',
                text=prev_sample, scale=0.60, color=tuple(rgb), maxwidth=108)
        rgb_txt = bui.textwidget(
            parent=cnt, position=(144, c_height - 46), size=(0, 0),
            h_align='left', v_align='center',
            text='', scale=0.48, color=(0.80, 0.90, 1.0))

        def _rgb_to_hex(col_vals):
            return "#{:02X}{:02X}{:02X}".format(
                int(round(col_vals[0] * 255)),
                int(round(col_vals[1] * 255)),
                int(round(col_vals[2] * 255)))

        hex_field = _draw_glass_textbox(
            cnt, 144, c_height - 88, 154, 28, ol=ol,
            text=_rgb_to_hex(rgb), max_chars=9,
            opacity=0.78, border_opacity=0.60, border_thickness=1.1,
            description='#RRGGBB')

        bar_fills: List[bui.Widget] = []
        bar_labels: List[bui.Widget] = []
        bar_w = 152

        def _sync_ui(update_hex: bool = True):
            cur_t = tuple(rgb)
            if prev_txt_w is not None:
                bui.textwidget(edit=prev_txt_w, color=cur_t)
            else:
                bui.imagewidget(edit=prev_bg, color=cur_t)
            bui.textwidget(
                edit=rgb_txt,
                text=f"RGB: ({int(rgb[0]*255)}, {int(rgb[1]*255)}, {int(rgb[2]*255)})")
            if update_hex:
                bui.textwidget(edit=hex_field, text=_rgb_to_hex(rgb))
            for ch_i in range(3):
                val = rgb[ch_i]
                bui.imagewidget(edit=bar_fills[ch_i], size=(max(2, bar_w * val), 14))
                bui.textwidget(edit=bar_labels[ch_i], text=f"{int(round(val * 100))}%")
            inst = weak_self()
            if inst is not None:
                inst.color_picker_selected_color(None, cur_t, tag_override=tag_name)

        def _apply_hex():
            raw = (bui.textwidget(query=hex_field) or "").strip().lstrip('#')
            if len(raw) == 6:
                try:
                    rgb[0] = max(0.0, min(1.0, int(raw[0:2], 16) / 255.0))
                    rgb[1] = max(0.0, min(1.0, int(raw[2:4], 16) / 255.0))
                    rgb[2] = max(0.0, min(1.0, int(raw[4:6], 16) / 255.0))
                    _sync_ui(update_hex=False)
                    return
                except Exception:
                    pass
            bui.screenmessage("Enter valid 6-digit hex like #2E8B57", color=(1.0, 0.55, 0.35))

        GlassButton(
            parent=cnt, position=(308, c_height - 88), size=(118, 28),
            label='Apply Hex', text_scale=0.50,
            bg_color=(0.14, 0.34, 0.24), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.80, border_thickness=1.1,
            on_activate_call=_apply_hex)

        swatches = [
            (0.25, 0.55, 0.40), (0.15, 0.50, 0.68), (0.18, 0.34, 0.72), (0.44, 0.22, 0.68),
            (0.66, 0.18, 0.28), (0.72, 0.46, 0.14), (0.18, 0.24, 0.32), (0.95, 0.97, 1.00),
            (0.40, 1.00, 0.85), (1.00, 0.88, 0.36),
        ]
        sw_s = 36
        for idx_s, scol in enumerate(swatches):
            def _pick_sw(c=scol):
                rgb[0], rgb[1], rgb[2] = c
                _sync_ui()

            GlassButton(
                parent=cnt, position=(14 + idx_s * (sw_s + 5), c_height - 126), size=(sw_s, 26),
                label='', bg_color=scol, opacity=0.92,
                border=True, border_color=(1, 1, 1), border_opacity=0.65, border_thickness=1.0,
                on_activate_call=_pick_sw)

        ch_specs = [
            ("R", (1.0, 0.38, 0.42)),
            ("G", (0.38, 1.0, 0.52)),
            ("B", (0.42, 0.72, 1.0)),
        ]

        def _nudge(ci: int, delta: float):
            rgb[ci] = max(0.0, min(1.0, round(rgb[ci] + delta, 3)))
            _sync_ui()

        for ci, (cname, ccol) in enumerate(ch_specs):
            ry = c_height - 172 - ci * 44
            bui.textwidget(
                parent=cnt, position=(18, ry + 13), size=(0, 0),
                h_align='left', v_align='center', text=cname, scale=0.60, color=ccol)
            _draw_panel_bg(cnt, 42, ry + 6, bar_w, 14, color=(0.02, 0.04, 0.07), opacity=0.85)
            _draw_border(cnt, 42, ry + 6, bar_w, 14, color=ccol, opacity=0.45, thickness=1.0)
            fill = bui.imagewidget(
                parent=cnt, position=(42, ry + 6), size=(max(2, bar_w * rgb[ci]), 14),
                texture=bui.gettexture('white'), color=ccol, opacity=0.85)
            bar_fills.append(fill)
            pct = bui.textwidget(
                parent=cnt, position=(42 + bar_w + 22, ry + 13), size=(0, 0),
                h_align='center', v_align='center', text=f"{int(round(rgb[ci]*100))}%",
                scale=0.45, color=(0.88, 0.94, 1.0))
            bar_labels.append(pct)

            steps = [("-10", -0.10), ("-2", -0.02), ("+2", 0.02), ("+10", 0.10)]
            for si, (slbl, sdelta) in enumerate(steps):
                GlassButton(
                    parent=cnt, position=(238 + si * 48, ry), size=(44, 26),
                    label=slbl, text_scale=0.45,
                    bg_color=(0.10, 0.16, 0.24), opacity=0.52,
                    border=True, border_color=ccol, border_opacity=0.60, border_thickness=1.0,
                    on_activate_call=babase.CallPartial(_nudge, ci, sdelta))

        _sync_ui()

        def _done():
            inst = weak_self()
            if inst is not None:
                inst.color_picker_selected_color(None, tuple(rgb), tag_override=tag_name)
            babase._appconfig.commit_app_config()
            bui.containerwidget(edit=cnt, transition='out_scale')

        def _cancel():
            inst = weak_self()
            if inst is not None:
                inst.color_picker_selected_color(None, (r0, g0, b0), tag_override=tag_name)
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_cancel)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        GlassButton(
            parent=cnt, position=(14, 12), size=(120, 32),
            label='Cancel', text_scale=0.58,
            bg_color=(0.35, 0.16, 0.18), opacity=0.48,
            border=True, border_color=(1.0, 0.45, 0.48), border_opacity=0.75, border_thickness=1.1,
            on_activate_call=_cancel)
        GlassButton(
            parent=cnt, position=(c_width - 144, 12), size=(130, 32),
            label='Apply Color', text_scale=0.58,
            bg_color=(0.14, 0.38, 0.24), opacity=0.58,
            border=True, border_color=ol, border_opacity=0.88, border_thickness=1.2,
            on_activate_call=_done)

    def _open_colors_window(self, on_back=None) -> None:
        """Compact Cyber-Glass Color Manager with Live Preview for Window, Roster & Nickname Colors."""
        c_width, c_height = 490, 384
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        weak_self = weakref.ref(self)
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.40 if uiscale is babase.UIScale.SMALL else
                   1.14 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.96)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.85, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 20), size=(0, 0),
            h_align='center', v_align='center',
            text='🎨 Colors & Theme', scale=0.80, color=(1.0, 0.88, 0.35))

        swatches = [
            ("White", (0.95, 0.97, 1.00)),
            ("Cyan",  (0.40, 1.00, 0.85)),
            ("Sky",   (0.48, 0.82, 1.00)),
            ("Gold",  (1.00, 0.88, 0.36)),
            ("Lime",  (0.55, 1.00, 0.45)),
            ("Pink",  (1.00, 0.60, 0.88)),
        ]
        if is_clay:
            win_presets = [
                ("Obsidian",  (0.12, 0.14, 0.19)),
                ("Crimson",   (0.58, 0.14, 0.18)),
                ("LightPink", (0.76, 0.42, 0.56)),
                ("DeepTeal",  (0.13, 0.36, 0.40)),
                ("Midnight",  (0.16, 0.20, 0.44)),
                ("Plum",      (0.36, 0.16, 0.46)),
            ]
        else:
            win_presets = [
                ("Emerald",  (0.25, 0.45, 0.35)),
                ("Cyan",     (0.14, 0.48, 0.66)),
                ("Cobalt",   (0.18, 0.32, 0.68)),
                ("Violet",   (0.42, 0.22, 0.66)),
                ("Crimson",  (0.62, 0.16, 0.24)),
                ("Obsidian", (0.16, 0.20, 0.26)),
            ]

        p_col, n_col = _apw_get_roster_colors()
        cur_win_col = getattr(self, '_bg_color', (0.25, 0.45, 0.35))
        live_state = [cur_win_col, ol, p_col, n_col]

        prev_y, prev_h = 276, 66
        prev_win_bg = bui.imagewidget(
            parent=cnt,
            position=(18, prev_y), size=(c_width - 36, prev_h),
            texture=bui.gettexture('softRect' if is_clay else 'white'),
            color=cur_win_col, opacity=0.88 if is_clay else 0.78)
        prev_win_borders = _draw_border(cnt, 18, prev_y, c_width - 36, prev_h, color=ol, opacity=0.72, thickness=1.2)
        bui.textwidget(
            parent=cnt, position=(26, prev_y + 54), size=(0, 0),
            h_align='left', v_align='center',
            text='Live Preview:', scale=0.44, color=(0.90, 0.95, 1.0))

        card_x, card_y, card_w, card_h = 26, prev_y + 6, c_width - 52, 38
        bui.imagewidget(
            parent=cnt,
            position=(card_x, card_y), size=(card_w, card_h),
            texture=bui.gettexture('softRect' if is_clay else 'white'),
            color=(0.05, 0.07, 0.12), opacity=0.92 if is_clay else 0.88)
        prev_card_borders = _draw_border(cnt, card_x, card_y, card_w, card_h, color=ol, opacity=0.38, thickness=1.0)

        prev_name_str = 'Normiii'
        prev_player_txt = bui.textwidget(
            parent=cnt, position=(card_x + 10, card_y + 25), size=(0, 0),
            h_align='left', v_align='center',
            text=prev_name_str, scale=0.60, color=p_col, maxwidth=160)
        try:
            _prev_nw = min(160.0, float(bui.get_string_width(prev_name_str, suppress_warning=True)) * 0.60)
        except Exception:
            _prev_nw = 66.0
        prev_nick_txt = bui.textwidget(
            parent=cnt, position=(card_x + 10 + _prev_nw + 7, card_y + 25), size=(0, 0),
            h_align='left', v_align='center',
            text='(Bestie)', scale=0.55, color=n_col, maxwidth=140)
        bui.textwidget(
            parent=cnt, position=(card_x + 10, card_y + 10), size=(0, 0),
            h_align='left', v_align='center',
            text='ID: V2Tag123 • CID: 2', scale=0.42, color=(0.62, 0.78, 0.94))
        bui.textwidget(
            parent=cnt, position=(card_x + card_w - 10, card_y + 19), size=(0, 0),
            h_align='right', v_align='center',
            text='Roster & Nick Preview', scale=0.42, color=(0.68, 0.80, 0.92))

        def _sync_preview():
            w_c, o_c, p_c, n_c = live_state
            try:
                bui.imagewidget(edit=prev_win_bg, color=w_c)
                for b_w in prev_win_borders:
                    bui.imagewidget(edit=b_w, color=o_c)
                for b_w in prev_card_borders:
                    bui.imagewidget(edit=b_w, color=o_c)
                bui.textwidget(edit=prev_player_txt, color=p_c)
                bui.textwidget(edit=prev_nick_txt, color=n_c)
            except Exception:
                pass

        def _set_roster_color(cfg_key: str, col: tuple, label_name: str):
            babase.app.config[cfg_key] = tuple(col)
            babase.app.config.commit()
            if cfg_key == 'APW_Roster_PlayerColor':
                live_state[2] = tuple(col)
            else:
                live_state[3] = tuple(col)
            _sync_preview()
            inst = weak_self()
            if inst is not None:
                inst._refresh_header_players(force=True)
                if getattr(inst, '_ui_style', 'glass') != 'clay' and inst.active_tab == "players":
                    inst._render_players_tab()
            bui.screenmessage(f"{label_name} color updated!", color=col)

        def _set_window_preset(col: tuple, label_name: str):
            inst = weak_self()
            if inst is not None:
                inst.color_picker_selected_color(None, col, tag_override='')
                babase._appconfig.commit_app_config()
                live_state[0] = getattr(inst, '_bg_color', tuple(col))
                live_state[1] = getattr(inst, '_outline_color', ol)
                _sync_preview()
            bui.screenmessage(f"Window theme: {label_name}", color=col)

        def _open_picker(tag_name: str, init_col: tuple, p_title: str = "🎨 Custom Color Picker"):
            bui.containerwidget(edit=cnt, transition='out_scale')
            inst = weak_self()
            if inst is not None:
                inst._open_cyber_color_picker(tag_name, init_col, title=p_title)

        bui.textwidget(
            parent=cnt, position=(20, 258), size=(0, 0),
            h_align='left', v_align='center',
            text='Window Color Suggestions:', scale=0.52, color=(0.80, 0.88, 0.98))
        sw_w = 50
        sw_gap = 6
        for i, (wname, wcol) in enumerate(win_presets):
            GlassButton(
                parent=cnt, position=(20 + i * (sw_w + sw_gap), 218), size=(sw_w, 28),
                label=wname, text_scale=0.38,
                bg_color=wcol if is_clay else (wcol[0] * 0.60, wcol[1] * 0.60, wcol[2] * 0.60),
                opacity=0.82,
                text_color=(0.95, 0.98, 1.0),
                border=True, border_color=(min(1.0, wcol[0] * 0.4 + 0.35), min(1.0, wcol[1] * 0.4 + 0.70), min(1.0, wcol[2] * 0.4 + 0.45)),
                border_opacity=0.85, border_thickness=1.1,
                on_activate_call=babase.CallPartial(_set_window_preset, wcol, wname))
        GlassButton(
            parent=cnt, position=(c_width - 114, 218), size=(94, 28),
            label='Custom...', text_scale=0.46,
            bg_color=(0.14, 0.22, 0.34), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1,
            on_activate_call=lambda: _open_picker('', live_state[0], '🎨 Custom Window Color'))

        bui.textwidget(
            parent=cnt, position=(20, 202), size=(0, 0),
            h_align='left', v_align='center',
            text='Roster Player Names Color:', scale=0.52, color=(0.80, 0.88, 0.98))
        for i, (sname, scol) in enumerate(swatches):
            GlassButton(
                parent=cnt, position=(20 + i * (sw_w + sw_gap), 162), size=(sw_w, 28),
                label=sname, text_scale=0.44,
                bg_color=(scol[0] * 0.30, scol[1] * 0.30, scol[2] * 0.30), opacity=0.65,
                text_color=scol,
                border=True, border_color=scol, border_opacity=0.80, border_thickness=1.1,
                on_activate_call=babase.CallPartial(_set_roster_color, 'APW_Roster_PlayerColor', scol, 'Player Name'))
        GlassButton(
            parent=cnt, position=(c_width - 114, 162), size=(94, 28),
            label='Custom...', text_scale=0.46,
            bg_color=(0.14, 0.22, 0.34), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.70, border_thickness=1.1,
            on_activate_call=lambda: _open_picker('roster_player', live_state[2], '🎨 Player Name Color'))

        bui.textwidget(
            parent=cnt, position=(20, 146), size=(0, 0),
            h_align='left', v_align='center',
            text='Roster Nicknames Color:', scale=0.52, color=(0.80, 0.88, 0.98))
        for i, (sname, scol) in enumerate(swatches):
            GlassButton(
                parent=cnt, position=(20 + i * (sw_w + sw_gap), 106), size=(sw_w, 28),
                label=sname, text_scale=0.44,
                bg_color=(scol[0] * 0.30, scol[1] * 0.30, scol[2] * 0.30), opacity=0.65,
                text_color=scol,
                border=True, border_color=scol, border_opacity=0.80, border_thickness=1.1,
                on_activate_call=babase.CallPartial(_set_roster_color, 'APW_Roster_NickColor', scol, 'Nickname'))
        GlassButton(
            parent=cnt, position=(c_width - 114, 106), size=(94, 28),
            label='Custom...', text_scale=0.46,
            bg_color=(0.14, 0.22, 0.34), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.70, border_thickness=1.1,
            on_activate_call=lambda: _open_picker('roster_nick', live_state[3], '🎨 Nickname Color'))

        cc_btn = GlassButton(
            parent=cnt, position=(20, 60), size=(214, 32),
            label=f"✨ Colorful Chat: {'ON' if _apw_is_colorful_chat() else 'OFF'}", text_scale=0.50,
            bg_color=(0.14, 0.32, 0.26) if _apw_is_colorful_chat() else (0.14, 0.16, 0.22), opacity=0.52,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1)

        def _toggle_cc():
            cur = _apw_is_colorful_chat()
            babase.app.config['APW_Colorful_Chat'] = not cur
            babase.app.config.commit()
            cc_btn.set_text(f"✨ Colorful Chat: {'ON' if not cur else 'OFF'}")
            cc_btn.set_color(
                bg_color=(0.14, 0.32, 0.26) if not cur else (0.14, 0.16, 0.22),
                opacity=0.52)
            inst = weak_self()
            if inst is not None:
                inst._recolor_chat_items()

        def _rand_cc():
            babase.app.config['APW_Colorful_Chat'] = True
            babase.app.config['APW_Chat_Color_Seed'] = random.randint(1, 999999)
            babase.app.config.commit()
            cc_btn.set_text("✨ Colorful Chat: ON")
            cc_btn.set_color(bg_color=(0.14, 0.32, 0.26), opacity=0.52)
            inst = weak_self()
            if inst is not None:
                inst._recolor_chat_items()
            bui.screenmessage("Randomized chat colors!", color=(0.55, 0.95, 1.0))

        cc_btn.set_on_activate(_toggle_cc)

        GlassButton(
            parent=cnt, position=(242, 60), size=(228, 32),
            label='🎲 Randomize Chat Colors', text_scale=0.50,
            bg_color=(0.18, 0.22, 0.38), opacity=0.52,
            border=True, border_color=(0.55, 0.85, 1.0), border_opacity=0.75, border_thickness=1.1,
            on_activate_call=_rand_cc)

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        if not is_clay:
            sync_ol_on = bool(babase.app.config.get('APW_Sync_Outline', True))
            sync_x = 138 if callable(on_back) else 20
            sync_w = 216 if callable(on_back) else 240
            sync_ol_btn = GlassButton(
                parent=cnt, position=(sync_x, 14), size=(sync_w, 32),
                label=f"Sync Outlines: {'ON' if sync_ol_on else 'OFF'}",
                text_scale=0.46,
                bg_color=(0.12, 0.34, 0.24) if sync_ol_on else (0.14, 0.16, 0.22),
                opacity=0.55 if sync_ol_on else 0.45,
                border=True, border_color=ol, border_opacity=0.80, border_thickness=1.1)

            def _toggle_sync_outline():
                cur = bool(babase.app.config.get('APW_Sync_Outline', True))
                nxt = not cur
                babase.app.config['APW_Sync_Outline'] = nxt
                babase.app.config.commit()
                sync_ol_btn.set_text(f"Sync Outlines: {'ON' if nxt else 'OFF'}")
                sync_ol_btn.set_color(
                    bg_color=(0.12, 0.34, 0.24) if nxt else (0.14, 0.16, 0.22),
                    opacity=0.55 if nxt else 0.45)
                inst = weak_self()
                if inst is not None:
                    cur_c = getattr(inst, '_bg_color', (0.25, 0.45, 0.35))
                    inst.color_picker_selected_color(None, cur_c, tag_override='')
                    babase._appconfig.commit_app_config()
                    new_ol = getattr(inst, '_outline_color', ol)
                    sync_ol_btn.set_border_color(color=new_ol, opacity=0.85)
                    live_state[1] = new_ol
                    _sync_preview()
                bui.screenmessage(
                    f"Sync Outlines with Window Color: {'ON' if nxt else 'OFF'}",
                    color=(0.55, 0.95, 1.0))

            sync_ol_btn.set_on_activate(_toggle_sync_outline)

            def _go_back_colors():
                _close()
                if callable(on_back):
                    try:
                        on_back()
                    except Exception:
                        pass

            if callable(on_back):
                GlassButton(
                    parent=cnt, position=(20, 14), size=(108, 32),
                    label='← Back', text_scale=0.54,
                    bg_color=(0.18, 0.22, 0.30), opacity=0.55,
                    border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1,
                    on_activate_call=_go_back_colors)
                GlassButton(
                    parent=cnt, position=(364, 14), size=(106, 32),
                    label='Done', text_scale=0.58,
                    bg_color=(0.16, 0.24, 0.34), opacity=0.55,
                    border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
                    on_activate_call=_close)
            else:
                GlassButton(
                    parent=cnt, position=(270, 14), size=(200, 32),
                    label='Done', text_scale=0.58,
                    bg_color=(0.16, 0.24, 0.34), opacity=0.55,
                    border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
                    on_activate_call=_close)
        else:
            def _go_back_colors():
                _close()
                if callable(on_back):
                    try:
                        on_back()
                    except Exception:
                        pass

            if callable(on_back):
                GlassButton(
                    parent=cnt, position=(20, 14), size=(140, 32),
                    label='← Back', text_scale=0.56,
                    bg_color=(0.18, 0.22, 0.30), opacity=0.55,
                    border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1,
                    on_activate_call=_go_back_colors)
                GlassButton(
                    parent=cnt, position=(310, 14), size=(160, 32),
                    label='Done', text_scale=0.58,
                    bg_color=(0.16, 0.24, 0.34), opacity=0.55,
                    border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
                    on_activate_call=_close)
            else:
                GlassButton(
                    parent=cnt, position=(292, 14), size=(178, 32),
                    label='Done', text_scale=0.58,
                    bg_color=(0.16, 0.24, 0.34), opacity=0.55,
                    border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
                    on_activate_call=_close)

    def _open_tag_style_window(self, on_back=None) -> None:
        """Select player tag sticker styles (static & animated) with real-time live preview."""
        c_width, c_height = 490, 442
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        weak_self = weakref.ref(self)
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.42 if uiscale is babase.UIScale.SMALL else
                   1.15 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))
        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.97)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.86, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 22), size=(0, 0),
            h_align='center', v_align='center',
            text='🏷️ Player Tag Stickers & Preview', scale=0.78, color=(1.0, 0.88, 0.35))

        prev_y = c_height - 104
        _draw_panel_bg(cnt, 18, prev_y, c_width - 36, 62, color=(0.08, 0.11, 0.17), opacity=0.75)
        _draw_border(cnt, 18, prev_y, c_width - 36, 62, color=ol, opacity=0.45, thickness=1.1)
        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, prev_y + 50), size=(0, 0),
            h_align='center', v_align='center',
            text='Live Preview:', scale=0.46, color=(0.68, 0.82, 0.96))

        prev_holder = bui.containerwidget(
            parent=cnt, position=(22, prev_y + 4), size=(c_width - 44, 38), background=False)
        prev_anim = []
        selected_sid = [_apw_get_tag_style()]
        selected_mode = [_apw_get_tag_anim_mode()]
        style_btns = {}
        mode_btns = {}

        def _render_preview():
            for ch in prev_holder.get_children():
                ch.delete()
            prev_anim.clear()
            sid = selected_sid[0]
            pw = (c_width - 56) / 3.0
            for idx_p, (p_txt, p_host) in enumerate((
                ('\ue027 Host', True),
                ('Normiii', False),
                ('Ryukkk', False),
            )):
                _apw_draw_player_pill(
                    parent=prev_holder, bx=4 + idx_p * pw, by=6, cell_w=pw, row_h=26,
                    disp=p_txt, style_id=sid, is_host=p_host,
                    t_scale=0.52, anim_list=prev_anim, anim_idx=idx_p)

        def _sync_btns():
            cur = selected_sid[0]
            for sid_k, gb in style_btns.items():
                is_s = (sid_k == cur)
                spec = _APW_TAG_STYLE_MAP.get(sid_k, {})
                rim = spec.get("glow", (0.20, 0.90, 0.40))
                gb.set_color(
                    bg_color=(max(0.14, rim[0] * 0.42), max(0.16, rim[1] * 0.42), max(0.18, rim[2] * 0.42)) if is_s else (0.10, 0.14, 0.22),
                    text_color=(1.0, 0.96, 0.48) if is_s else (0.90, 0.95, 1.0),
                    opacity=0.68 if is_s else 0.42)
                gb.set_border_color(color=rim if is_s else ol, opacity=0.90 if is_s else 0.35)
            cur_m = selected_mode[0]
            for mk, mgb in mode_btns.items():
                is_ms = (mk == cur_m)
                mgb.set_color(
                    bg_color=(0.18, 0.28, 0.44) if is_ms else (0.10, 0.14, 0.22),
                    text_color=(1.0, 0.96, 0.48) if is_ms else (0.85, 0.92, 0.98),
                    opacity=0.72 if is_ms else 0.42)
                mgb.set_border_color(color=(0.55, 0.85, 1.0) if is_ms else ol, opacity=0.92 if is_ms else 0.35)

        scroll_y = 100
        scroll_h = prev_y - 108
        _draw_panel_bg(cnt, 18, scroll_y, c_width - 36, scroll_h, color=(0.03, 0.05, 0.08), opacity=0.72)
        _draw_border(cnt, 18, scroll_y, c_width - 36, scroll_h, color=ol, opacity=0.45, thickness=1.0)
        scroll = bui.scrollwidget(
            parent=cnt, position=(22, scroll_y + 4), size=(c_width - 44, scroll_h - 8),
            color=_apw_clay_panel_color() if is_clay else (0.04, 0.06, 0.10),
            highlight=False, border_opacity=0.5 if is_clay else 0.0)
        col = bui.columnwidget(parent=scroll, border=0, margin=4)

        row_w = c_width - 68
        col_btn_w = (row_w - 10) // 2
        for i in range(0, len(_APW_TAG_STYLES), 2):
            rc = bui.containerwidget(parent=col, size=(row_w, 38), background=False)
            for j in range(2):
                if i + j >= len(_APW_TAG_STYLES):
                    break
                sp = _APW_TAG_STYLES[i + j]
                sid_k = sp["id"]

                def _pick_st(s_pick=sid_k):
                    selected_sid[0] = s_pick
                    _apw_set_tag_style(s_pick)
                    _sync_btns()
                    _render_preview()
                    inst = weak_self()
                    if inst is not None:
                        inst._refresh_header_players(force=True)

                gb = GlassButton(
                    parent=rc,
                    position=(2 + j * (col_btn_w + 8), 3),
                    size=(col_btn_w, 32),
                    label=sp["name"], text_scale=0.52,
                    bg_color=(0.10, 0.14, 0.22), opacity=0.45,
                    border=True, border_color=sp["glow"] if sp["glow"] != (0, 0, 0) else ol,
                    border_opacity=0.50, border_thickness=1.1,
                    on_activate_call=_pick_st)
                style_btns[sid_k] = gb

        def _pick_anim_mode(m_pick: str):
            selected_mode[0] = m_pick
            _apw_set_tag_anim_mode(m_pick)
            _sync_btns()
            _tick_modal_anim()
            inst = weak_self()
            if inst is not None:
                inst._refresh_header_players(force=True)

        bui.textwidget(
            parent=cnt, position=(20, 76), size=(0, 0),
            h_align='left', v_align='center',
            text='Anim:', scale=0.52, color=(0.76, 0.86, 0.98))
        mode_btns['sync'] = GlassButton(
            parent=cnt, position=(80, 60), size=(188, 32),
            label='Sync All', text_scale=0.52,
            bg_color=(0.10, 0.14, 0.22), opacity=0.45,
            border=True, border_color=ol, border_opacity=0.45, border_thickness=1.1,
            on_activate_call=lambda: _pick_anim_mode('sync'))
        mode_btns['wave'] = GlassButton(
            parent=cnt, position=(280, 60), size=(190, 32),
            label='Wave', text_scale=0.52,
            bg_color=(0.10, 0.14, 0.22), opacity=0.45,
            border=True, border_color=ol, border_opacity=0.45, border_thickness=1.1,
            on_activate_call=lambda: _pick_anim_mode('wave'))

        _sync_btns()
        _render_preview()

        anim_alive = [True]

        def _tick_modal_anim():
            if not anim_alive[0] or not cnt:
                return
            now = time.monotonic()
            for halo_w, bparts, s_id, idx in list(prev_anim):
                try:
                    c, op = _apw_eval_anim_rim(s_id, now, offset=float(idx), anim_mode=selected_mode[0])
                    bui.imagewidget(edit=halo_w, color=c, opacity=min(0.42, op * 0.38))
                    for bp in bparts:
                        bui.imagewidget(edit=bp, color=c, opacity=op)
                except Exception:
                    pass

        modal_timer = [babase.AppTimer(0.06, _tick_modal_anim, repeat=True)]

        def _close():
            anim_alive[0] = False
            modal_timer[0] = None
            bui.containerwidget(edit=cnt, transition='out_scale')

        def _go_back_tag():
            _close()
            if callable(on_back):
                try:
                    on_back()
                except Exception:
                    pass

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel, on_outside_click_call=_close)

        if callable(on_back):
            GlassButton(
                parent=cnt, position=(20, 14), size=(114, 34),
                label='← Back', text_scale=0.56,
                bg_color=(0.18, 0.22, 0.30), opacity=0.55,
                border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1,
                on_activate_call=_go_back_tag)

        GlassButton(
            parent=cnt, position=(c_width - 144, 14), size=(124, 34),
            label='Done', text_scale=0.64,
            bg_color=(0.16, 0.34, 0.24), opacity=0.58,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    def _open_server_history_window(self) -> None:
        """Show every visited server, join timestamp, and time stayed."""
        c_width, c_height = 530, 430
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        weak_self = weakref.ref(self)
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.40 if uiscale is babase.UIScale.SMALL else
                   1.14 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))
        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.96)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.85, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 22), size=(0, 0),
            h_align='center', v_align='center',
            text='🕒 Server Visit History', scale=0.82, color=(1.0, 0.88, 0.35))
        sub_lbl = bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 40), size=(0, 0),
            h_align='center', v_align='center',
            text='Recent servers visited, join time & total stay duration',
            scale=0.47, color=(0.68, 0.80, 0.94))

        list_x, list_y, list_w, list_h = 18, 58, c_width - 36, c_height - 110
        _draw_panel_bg(cnt, list_x, list_y, list_w, list_h, color=(0.03, 0.05, 0.08), opacity=0.76)
        _draw_border(cnt, list_x, list_y, list_w, list_h, color=ol, opacity=0.45, thickness=1.1)
        scroll = bui.scrollwidget(
            parent=cnt, position=(list_x + 4, list_y + 4), size=(list_w - 8, list_h - 8),
            color=_apw_clay_panel_color() if is_clay else (0.04, 0.06, 0.10),
            highlight=False, border_opacity=0.5 if is_clay else 0.0)
        col = bui.columnwidget(parent=scroll, border=0, margin=4)

        def _populate():
            for ch in col.get_children():
                ch.delete()
            _apw_server_history_tick()
            items = _apw_load_server_history()
            bui.textwidget(edit=sub_lbl, text=f"{len(items)} visited server session(s) recorded")
            row_w = list_w - 30
            if not items:
                bui.textwidget(
                    parent=col, size=(row_w, 120),
                    h_align='center', v_align='center',
                    text='No server visits recorded yet.\nJoin any server or party and your visits will appear here!',
                    scale=0.56, color=(0.65, 0.75, 0.86))
                return

            now_m = time.monotonic()
            for idx, it in enumerate(items):
                sname = str(it.get("name") or "Server")
                sip = str(it.get("ip") or "").strip()
                sport = int(it.get("port") or 43210)
                joined = str(it.get("joined_at") or "Unknown time")
                is_act = bool(it.get("active") and _apw_history_active["entry_id"] == it.get("id"))
                dur_s = int(max(0, now_m - _apw_history_active["started_mono"])) if is_act else int(it.get("duration_sec") or 0)
                dur_txt = _apw_fmt_duration(dur_s)

                rc = bui.containerwidget(parent=col, size=(row_w, 54), background=False)
                _draw_panel_bg(rc, 0, 2, row_w, 50, color=(0.10, 0.18, 0.22) if is_act else (0.09, 0.13, 0.20), opacity=0.62)
                _draw_border(rc, 0, 2, row_w, 50, color=(0.35, 1.0, 0.55) if is_act else ol, opacity=0.45 if is_act else 0.30, thickness=1.0)

                bui.textwidget(
                    parent=rc, position=(10, 36), size=(0, 0),
                    h_align='left', v_align='center',
                    text=babase.Lstr(value=sname), scale=0.58,
                    color=(0.48, 1.0, 0.65) if is_act else (1.0, 0.94, 0.65),
                    maxwidth=row_w - 196)
                meta_txt = f"{'Active • ' if is_act else 'Stayed: '}{dur_txt}   |   {joined}"
                if sip:
                    meta_txt += f"   |   {sip}:{sport}"
                bui.textwidget(
                    parent=rc, position=(10, 16), size=(0, 0),
                    h_align='left', v_align='center',
                    text=meta_txt, scale=0.42, color=(0.72, 0.86, 0.98),
                    maxwidth=row_w - 196)

                bx = row_w - 178
                has_addr = bool(sip and sip != "127.0.0.1")
                if has_addr:
                    def _do_join(a=sip, p=sport):
                        bui.containerwidget(edit=cnt, transition='out_scale')
                        inst = weak_self()
                        if inst is not None:
                            inst._direct_connect(a, p)

                    def _do_save(n=sname, a=sip, p=sport):
                        inst = weak_self()
                        if inst is None:
                            return
                        svrs = inst._get_saved_servers()
                        if any(s.get('addr') == a and int(s.get('port', 43210)) == int(p) for s in svrs):
                            bui.screenmessage('Already in Saved Servers!', color=(1.0, 0.8, 0.3))
                            return
                        svrs.append({'name': n, 'addr': a, 'port': int(p)})
                        inst._write_saved_servers(svrs)
                        bui.screenmessage(f'Saved {n}!', color=(0.4, 1.0, 0.5))

                    GlassButton(
                        parent=rc, position=(bx, 11), size=(54, 30),
                        label='Join', text_scale=0.50,
                        bg_color=(0.14, 0.42, 0.24), opacity=0.55,
                        border=True, border_color=ol, border_opacity=0.75, border_thickness=1.0,
                        on_activate_call=_do_join)
                    GlassButton(
                        parent=rc, position=(bx + 60, 11), size=(56, 30),
                        label='★Save', text_scale=0.46,
                        bg_color=(0.24, 0.28, 0.14), opacity=0.52,
                        border=True, border_color=(1.0, 0.85, 0.35), border_opacity=0.75, border_thickness=1.0,
                        on_activate_call=_do_save)

                def _do_del(eid=it.get("id")):
                    lst = [x for x in _apw_load_server_history() if x.get("id") != eid]
                    _apw_save_server_history(lst)
                    _populate()

                GlassButton(
                    parent=rc, position=(bx + 122, 11), size=(48, 30),
                    label='Del', text_scale=0.48,
                    bg_color=(0.38, 0.14, 0.16), opacity=0.55,
                    border=True, border_color=(1.0, 0.42, 0.45), border_opacity=0.75, border_thickness=1.0,
                    on_activate_call=_do_del)

        _populate()

        def _clear_all():
            _apw_save_server_history([])
            _apw_history_active["key"] = ""
            _apw_history_active["entry_id"] = ""
            _populate()
            bui.screenmessage("Cleared server history!", color=(1.0, 0.78, 0.35))

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel, on_outside_click_call=_close)

        GlassButton(
            parent=cnt, position=(18, 14), size=(136, 34),
            label='Clear History', text_scale=0.54,
            bg_color=(0.38, 0.14, 0.16), opacity=0.52,
            border=True, border_color=(1.0, 0.45, 0.48), border_opacity=0.75, border_thickness=1.2,
            on_activate_call=_clear_all)
        GlassButton(
            parent=cnt, position=(c_width - 144, 14), size=(126, 34),
            label='Done', text_scale=0.62,
            bg_color=(0.16, 0.24, 0.34), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    def _open_translate_settings_window(self, on_back=None) -> None:
        """Universal Cyber-Glass Translate Settings: All World Languages, Romanized Mode & Custom Code."""
        c_width, c_height = 520, 445
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        weak_self = weakref.ref(self)
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.40 if uiscale is babase.UIScale.SMALL else
                   1.14 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.96)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.85, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 20), size=(0, 0),
            h_align='center', v_align='center',
            text='🌐 Universal Translate Settings', scale=0.80, color=(1.0, 0.88, 0.35))

        tcfg = _apw_get_translate_cfg()
        active_tab = ["target"]

        rom_btn = GlassButton(
            parent=cnt, position=(12, c_height - 68), size=(c_width - 24, 28),
            label='', text_scale=0.49,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1)

        tab_y = c_height - 104
        tab_w = (c_width - 30) / 2
        tab_source_gb = GlassButton(
            parent=cnt, position=(12, tab_y), size=(tab_w, 28),
            label='', text_scale=0.48,
            border=True, border_color=ol, border_opacity=0.60, border_thickness=1.1)
        tab_target_gb = GlassButton(
            parent=cnt, position=(18 + tab_w, tab_y), size=(tab_w, 28),
            label='', text_scale=0.48,
            border=True, border_color=ol, border_opacity=0.60, border_thickness=1.1)

        bui.textwidget(
            parent=cnt, position=(14, c_height - 127), size=(0, 0),
            h_align='left', v_align='center',
            text='Search / ISO:', scale=0.48, color=(0.72, 0.84, 0.96), maxwidth=122)
        query_field = _draw_glass_textbox(
            cnt, 144, c_height - 142, 214, 30, ol=ol,
            text='', max_chars=24, opacity=0.78, border_opacity=0.60, border_thickness=1.1,
            description='Filter languages or enter ISO code')

        filter_btn = GlassButton(
            parent=cnt, position=(366, c_height - 142), size=(64, 30),
            label='Filter', text_scale=0.50,
            bg_color=(0.12, 0.24, 0.38), opacity=0.52,
            border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.70, border_thickness=1.0)
        set_code_btn = GlassButton(
            parent=cnt, position=(436, c_height - 142), size=(72, 30),
            label='Set Code', text_scale=0.48,
            bg_color=(0.14, 0.38, 0.24), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.80, border_thickness=1.0)

        list_x, list_y, list_w, list_h = 12, 54, c_width - 24, c_height - 204
        _draw_panel_bg(cnt, list_x, list_y, list_w, list_h, color=(0.03, 0.05, 0.08), opacity=0.78)
        _draw_border(cnt, list_x, list_y, list_w, list_h, color=ol, opacity=0.48, thickness=1.1)
        scroll = bui.scrollwidget(
            parent=cnt, position=(list_x + 4, list_y + 4), size=(list_w - 8, list_h - 8),
            color=_apw_clay_panel_color() if is_clay else (0.04, 0.06, 0.10),
            highlight=False, border_opacity=0.5 if is_clay else 0.0)
        list_col = bui.columnwidget(parent=scroll, border=0, margin=3)

        def _apply_selection(code_val: str):
            code = code_val.strip()
            if not code:
                return
            if active_tab[0] == "target":
                if code.lower() == "auto":
                    bui.screenmessage("Target must be a specific language code!", color=(1.0, 0.5, 0.3))
                    return
                tcfg["tl"] = code
                babase.app.config['APW_Translate_Lang'] = code
            else:
                tcfg["sl"] = code
                babase.app.config['APW_Translate_Source'] = code
            babase.app.config.commit()
            _sync_header()
            _populate_langs()
            inst = weak_self()
            if inst is not None and _apw_get_translate_cfg()["enabled"]:
                inst._refresh_all_chat_translations()

        def _sync_header():
            r_on = tcfg["romanized"]
            rom_btn.set_text(f"🗣️ Romanized Text Mode (Hinglish, Arabizi, RU Translit, etc.): {'ON' if r_on else 'OFF'}")
            rom_btn.set_color(
                bg_color=(0.12, 0.34, 0.24) if r_on else (0.24, 0.14, 0.16),
                opacity=0.55 if r_on else 0.45,
                text_color=(0.85, 1.0, 0.88) if r_on else (1.0, 0.78, 0.78))

            is_tgt = (active_tab[0] == "target")
            tab_target_gb.set_text(f"Into: {_apw_get_lang_label(tcfg['tl'])}")
            tab_target_gb.set_color(
                bg_color=(0.14, 0.34, 0.25) if is_tgt else (0.08, 0.11, 0.16),
                opacity=0.58 if is_tgt else 0.35,
                text_color=(1, 1, 1) if is_tgt else (0.70, 0.80, 0.90))
            tab_target_gb.set_border_color(color=ol, opacity=0.90 if is_tgt else 0.35)

            tab_source_gb.set_text(f"From: {_apw_get_lang_label(tcfg['sl'])}")
            tab_source_gb.set_color(
                bg_color=(0.14, 0.34, 0.25) if not is_tgt else (0.08, 0.11, 0.16),
                opacity=0.58 if not is_tgt else 0.35,
                text_color=(1, 1, 1) if not is_tgt else (0.70, 0.80, 0.90))
            tab_source_gb.set_border_color(color=ol, opacity=0.90 if not is_tgt else 0.35)

        def _populate_langs():
            for ch in list_col.get_children():
                ch.delete()
            q = (bui.textwidget(query=query_field) or '').strip().lower()
            items = []
            if active_tab[0] == "source":
                items.append(("Auto-Detect (All + Romanized)", "auto"))
            items.extend(_APW_TRANSLATE_LANGS)
            if q:
                items = [(n, c) for n, c in items if q in n.lower() or q in c.lower()]

            cur_code = tcfg["tl"] if active_tab[0] == "target" else tcfg["sl"]
            row_w = list_w - 28
            if not items:
                bui.textwidget(
                    parent=list_col, size=(row_w, 80),
                    h_align='center', v_align='center',
                    text="No preset match — press 'Set Code' to use your custom ISO code!",
                    scale=0.52, color=(0.68, 0.78, 0.88))
                return

            cols = 2
            cw = (row_w - 6) / cols
            for i in range(0, len(items), cols):
                rc = bui.containerwidget(parent=list_col, size=(row_w, 34), background=False)
                for j in range(cols):
                    if i + j >= len(items):
                        break
                    lname, lcode = items[i + j]
                    is_sel = (lcode.lower() == cur_code.lower())
                    GlassButton(
                        parent=rc, position=(j * (cw + 6), 2), size=(cw, 30),
                        label=f"{lname} [{lcode}]", text_scale=0.46,
                        bg_color=(0.14, 0.38, 0.26) if is_sel else (0.10, 0.14, 0.20),
                        opacity=0.62 if is_sel else 0.42,
                        text_color=(1.0, 0.95, 0.55) if is_sel else (0.88, 0.94, 1.0),
                        border=True, border_color=ol, border_opacity=0.90 if is_sel else 0.38, border_thickness=1.0,
                        on_activate_call=babase.CallPartial(_apply_selection, lcode))

        def _toggle_rom():
            tcfg["romanized"] = not tcfg["romanized"]
            babase.app.config['APW_Translate_Romanized'] = tcfg["romanized"]
            babase.app.config.commit()
            _sync_header()
            inst = weak_self()
            if inst is not None and _apw_get_translate_cfg()["enabled"]:
                inst._refresh_all_chat_translations()

        def _switch_tab(tab_name: str):
            active_tab[0] = tab_name
            _sync_header()
            _populate_langs()

        def _apply_custom_code():
            raw_c = (bui.textwidget(query=query_field) or '').strip()
            if not raw_c:
                bui.screenmessage("Type any ISO code (e.g. ja, ko, ar, ru, es, auto)", color=(1.0, 0.78, 0.35))
                return
            _apply_selection(raw_c)
            bui.screenmessage(f"Language set to: {raw_c}", color=(0.45, 1.0, 0.65))

        rom_btn.set_on_activate(_toggle_rom)
        tab_target_gb.set_on_activate(babase.CallPartial(_switch_tab, "target"))
        tab_source_gb.set_on_activate(babase.CallPartial(_switch_tab, "source"))
        filter_btn.set_on_activate(_populate_langs)
        set_code_btn.set_on_activate(_apply_custom_code)

        _sync_header()
        _populate_langs()

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        def _go_back_tr():
            _close()
            if callable(on_back):
                try:
                    on_back()
                except Exception:
                    pass

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        if callable(on_back):
            GlassButton(
                parent=cnt, position=(12, 10), size=(110, 34),
                label='← Back', text_scale=0.58,
                bg_color=(0.18, 0.22, 0.30), opacity=0.55,
                border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1,
                on_activate_call=_go_back_tr)

        GlassButton(
            parent=cnt, position=(c_width - 134, 10), size=(122, 34),
            label='Done', text_scale=0.66,
            bg_color=(0.16, 0.24, 0.34), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    def _open_chat_logs_window(self, on_back=None) -> None:
        """Cyber-Glass Chat Logs Manager: Logger ON/OFF + Dated Session Logs (View / Rename / Delete)."""
        c_width, c_height = 530, 440
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.40 if uiscale is babase.UIScale.SMALL else
                   1.14 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.96)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.85, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 20), size=(0, 0),
            h_align='center', v_align='center',
            text='📜 Saved Chat Logs', scale=0.82, color=(1.0, 0.88, 0.35))

        log_btn = GlassButton(
            parent=cnt, position=(12, c_height - 66), size=(c_width - 24, 30),
            label='', text_scale=0.56,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.2)

        def _sync_log_btn():
            on = _apw_is_chatlogger_enabled()
            log_btn.set_text(f"📝 Session Chat Logger: {'ON (Auto-Saving)' if on else 'OFF'}")
            log_btn.set_color(
                bg_color=(0.12, 0.34, 0.22) if on else (0.24, 0.14, 0.16),
                opacity=0.55 if on else 0.45,
                text_color=(0.85, 1.0, 0.88) if on else (1.0, 0.78, 0.78))
            log_btn.set_border_color(color=ol if on else (1.0, 0.45, 0.48), opacity=0.85)

        def _toggle_logger():
            nxt = not _apw_is_chatlogger_enabled()
            _apw_set_chatlogger_enabled(nxt)
            _sync_log_btn()
            if nxt:
                _apw_chatlog_tick()
                _populate_logs()

        log_btn.set_on_activate(_toggle_logger)
        _sync_log_btn()

        list_x, list_y, list_w, list_h = 12, 54, c_width - 24, c_height - 130
        _draw_panel_bg(cnt, list_x, list_y, list_w, list_h, color=(0.03, 0.05, 0.08), opacity=0.78)
        _draw_border(cnt, list_x, list_y, list_w, list_h, color=ol, opacity=0.48, thickness=1.1)
        scroll = bui.scrollwidget(
            parent=cnt, position=(list_x + 4, list_y + 4), size=(list_w - 8, list_h - 8),
            color=_apw_clay_panel_color() if is_clay else (0.04, 0.06, 0.10),
            highlight=False, border_opacity=0.5 if is_clay else 0.0)
        list_col = bui.columnwidget(parent=scroll, border=0, margin=3)

        def _open_viewer(log_data: Dict[str, Any]):
            vw, vh = 500, 410
            vcnt = bui.containerwidget(
                size=(vw, vh),
                scale=(1.42 if uiscale is babase.UIScale.SMALL else
                       1.14 if uiscale is babase.UIScale.MEDIUM else 1.0),
                transition='in_scale',
                background=is_clay,
                color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
                parent=bui.get_special_widget('overlay_stack'))
            _draw_panel_bg(vcnt, 0, 0, vw, vh, color=(0.05, 0.07, 0.11), opacity=0.97)
            _draw_border(vcnt, 0, 0, vw, vh, color=ol, opacity=0.88, thickness=1.5)
            bui.textwidget(
                parent=vcnt, position=(vw * 0.5, vh - 20), size=(0, 0),
                h_align='center', v_align='center',
                text=babase.Lstr(value=str(log_data.get("title", "Chat Log"))),
                scale=0.74, color=(1.0, 0.88, 0.35), maxwidth=vw - 32)
            bui.textwidget(
                parent=vcnt, position=(vw * 0.5, vh - 38), size=(0, 0),
                h_align='center', v_align='center',
                text=f"{log_data.get('date', '')} • {log_data.get('addr', '')}",
                scale=0.46, color=(0.68, 0.78, 0.90), maxwidth=vw - 32)

            sx, sy, sw, sh = 12, 54, vw - 24, vh - 104
            _draw_panel_bg(vcnt, sx, sy, sw, sh, color=(0.02, 0.04, 0.07), opacity=0.80)
            _draw_border(vcnt, sx, sy, sw, sh, color=ol, opacity=0.45, thickness=1.0)
            vscroll = bui.scrollwidget(
                parent=vcnt, position=(sx + 4, sy + 4), size=(sw - 8, sh - 8),
                color=_apw_clay_panel_color() if is_clay else (0.04, 0.06, 0.10),
                highlight=False, border_opacity=0.5 if is_clay else 0.0)
            vcol = bui.columnwidget(parent=vscroll, border=0, margin=1)
            lines = log_data.get("messages", [])
            if not lines:
                bui.textwidget(parent=vcol, size=(sw - 20, 80), h_align='center', v_align='center',
                               text='(Empty log)', scale=0.60, color=(0.65, 0.72, 0.82))
            else:
                for line in lines:
                    lrow = bui.containerwidget(parent=vcol, size=(sw - 20, 20), background=False)
                    bui.textwidget(
                        parent=lrow, position=(6, 10), size=(0, 0),
                        h_align='left', v_align='center',
                        text=babase.Lstr(value=str(line)), scale=0.54,
                        color=(0.90, 0.95, 1.0), maxwidth=sw - 32)

            def _vclose():
                bui.containerwidget(edit=vcnt, transition='out_scale')

            def _copy_all():
                if bui.clipboard_is_supported():
                    bui.clipboard_set_text('\n'.join(str(x) for x in lines))
                    bui.screenmessage("Copied chat log!", color=(0.4, 1.0, 0.5))

            gc = bui.buttonwidget(parent=vcnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_vclose)
            bui.containerwidget(edit=vcnt, cancel_button=gc)
            GlassButton(parent=vcnt, position=(12, 10), size=(140, 34), label='Copy All', text_scale=0.58,
                        bg_color=(0.12, 0.24, 0.36), opacity=0.52,
                        border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.75, border_thickness=1.2,
                        on_activate_call=_copy_all)
            GlassButton(parent=vcnt, position=(vw - 134, 10), size=(122, 34), label='Back', text_scale=0.62,
                        bg_color=(0.35, 0.16, 0.18), opacity=0.48,
                        border=True, border_color=(1.0, 0.45, 0.48), border_opacity=0.75, border_thickness=1.2,
                        on_activate_call=_vclose)

        def _open_rename(log_data: Dict[str, Any]):
            rw, rh = 390, 154
            rcnt = bui.containerwidget(
                size=(rw, rh),
                scale=(1.45 if uiscale is babase.UIScale.SMALL else
                       1.18 if uiscale is babase.UIScale.MEDIUM else 1.0),
                transition='in_scale',
                background=is_clay,
                color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
                parent=bui.get_special_widget('overlay_stack'))
            _draw_panel_bg(rcnt, 0, 0, rw, rh, color=(0.05, 0.07, 0.11), opacity=0.97)
            _draw_border(rcnt, 0, 0, rw, rh, color=ol, opacity=0.88, thickness=1.5)
            bui.textwidget(
                parent=rcnt, position=(rw * 0.5, rh - 22), size=(0, 0),
                h_align='center', v_align='center',
                text='Rename Chat Log', scale=0.74, color=(1.0, 0.88, 0.35))
            tf = _draw_glass_textbox(
                rcnt, 14, rh - 86, rw - 28, 34, ol=ol,
                text=str(log_data.get("title", "")), max_chars=60,
                opacity=0.78, border_opacity=0.65, border_thickness=1.1,
                description='New log title')

            def _rclose():
                bui.containerwidget(edit=rcnt, transition='out_scale')

            def _rsave():
                new_t = (bui.textwidget(query=tf) or "").strip()
                if not new_t:
                    bui.screenmessage("Title cannot be empty!", color=(1.0, 0.35, 0.35))
                    return
                if _apw_rename_chatlog(log_data.get("_path", ""), new_t):
                    bui.screenmessage("Renamed chat log!", color=(0.4, 1.0, 0.5))
                _rclose()
                _populate_logs()

            gc = bui.buttonwidget(parent=rcnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_rclose)
            bui.containerwidget(edit=rcnt, cancel_button=gc)
            GlassButton(parent=rcnt, position=(14, 12), size=(120, 34), label='Cancel',
                        bg_color=(0.35, 0.16, 0.18), opacity=0.45,
                        border=True, border_color=(1.0, 0.45, 0.48), border_opacity=0.75, border_thickness=1.2,
                        on_activate_call=_rclose)
            GlassButton(parent=rcnt, position=(rw - 134, 12), size=(120, 34), label='Save',
                        bg_color=(0.14, 0.42, 0.24), opacity=0.52,
                        border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
                        on_activate_call=_rsave)

        def _populate_logs():
            for ch in list_col.get_children():
                ch.delete()
            logs = _apw_list_chatlogs()
            row_w = list_w - 28
            row_h = 48
            if not logs:
                bui.textwidget(
                    parent=list_col, size=(row_w, 120),
                    h_align='center', v_align='center',
                    text='No saved chat logs yet.\nTurn on Chat Logger above to record server sessions.',
                    scale=0.58, color=(0.62, 0.70, 0.80))
                return

            for ld in logs:
                rc = bui.containerwidget(parent=list_col, size=(row_w, row_h), background=False)
                _draw_panel_bg(rc, 0, 0, row_w, row_h, color=(0.10, 0.13, 0.19), opacity=0.55)
                _draw_border(rc, 0, 0, row_w, row_h, color=ol, opacity=0.32, thickness=1.0)
                bui.textwidget(
                    parent=rc, position=(10, 32), size=(0, 0),
                    h_align='left', v_align='center',
                    text=babase.Lstr(value=str(ld.get("title", "Log"))),
                    scale=0.56, color=(1.0, 0.92, 0.65), maxwidth=row_w - 178)
                sub = f"{ld.get('date', '')[:16]}  •  {len(ld.get('messages', []))} msgs"
                bui.textwidget(
                    parent=rc, position=(10, 14), size=(0, 0),
                    h_align='left', v_align='center',
                    text=sub, scale=0.44, color=(0.65, 0.80, 0.96), maxwidth=row_w - 178)

                bx = row_w - 164
                GlassButton(
                    parent=rc, position=(bx, 10), size=(50, 28),
                    label='View', text_scale=0.50,
                    bg_color=(0.12, 0.30, 0.24), opacity=0.52,
                    border=True, border_color=ol, border_opacity=0.70, border_thickness=1.0,
                    on_activate_call=babase.CallPartial(_open_viewer, ld))
                GlassButton(
                    parent=rc, position=(bx + 54, 10), size=(60, 28),
                    label='Rename', text_scale=0.46,
                    bg_color=(0.12, 0.24, 0.38), opacity=0.50,
                    border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.65, border_thickness=1.0,
                    on_activate_call=babase.CallPartial(_open_rename, ld))

                def _del_log(fp=ld.get("_path", "")):
                    _apw_delete_chatlog(fp)
                    _populate_logs()

                GlassButton(
                    parent=rc, position=(bx + 118, 10), size=(40, 28),
                    label='Del', text_scale=0.48,
                    bg_color=(0.38, 0.14, 0.16), opacity=0.55,
                    border=True, border_color=(1.0, 0.42, 0.45), border_opacity=0.70, border_thickness=1.0,
                    on_activate_call=_del_log)

        _populate_logs()

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        def _go_back_logs():
            _close()
            if callable(on_back):
                try:
                    on_back()
                except Exception:
                    pass

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        if callable(on_back):
            GlassButton(
                parent=cnt, position=(12, 10), size=(110, 34),
                label='← Back', text_scale=0.58,
                bg_color=(0.18, 0.22, 0.30), opacity=0.55,
                border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1,
                on_activate_call=_go_back_logs)

        GlassButton(
            parent=cnt, position=(c_width - 134, 10), size=(122, 34),
            label='Done', text_scale=0.66,
            bg_color=(0.16, 0.24, 0.34), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    def _open_customization_window(self) -> None:
        """Unified Customization & Style Hub: Window Size, Chat Gap, Reply, Colors, Tags & Highlights."""
        c_width, c_height = 480, 422
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        weak_self = weakref.ref(self)
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.34 if uiscale is babase.UIScale.SMALL else
                   1.10 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))
        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.97)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.86, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 22), size=(0, 0),
            h_align='center', v_align='center',
            text='🎛️ Customization & Style', scale=0.78, color=(1.0, 0.88, 0.35))

        bui.textwidget(
            parent=cnt, position=(20, 368), size=(0, 0),
            h_align='left', v_align='center',
            text='Party Window Size:', scale=0.53, color=(0.82, 0.90, 1.0))

        cur_sz = [_apw_get_window_size_mode()]
        sz_btns = {}
        sz_specs = [
            ('small', 'Small'),
            ('medium', 'Medium'),
            ('large', 'Large'),
        ]
        btn_gap = 10
        btn_w = (c_width - 40 - btn_gap * 2) // 3

        def _sync_sz_btns():
            sel = cur_sz[0]
            for sk, gb in sz_btns.items():
                is_s = (sk == sel)
                gb.set_color(
                    bg_color=(0.14, 0.38, 0.26) if is_s else (0.10, 0.14, 0.22),
                    text_color=(1.0, 0.96, 0.48) if is_s else (0.88, 0.94, 1.0),
                    opacity=0.75 if is_s else 0.45)
                gb.set_border_color(color=ol if is_s else (0.45, 0.60, 0.80), opacity=0.90 if is_s else 0.35)

        def _pick_size(sk: str, label_name: str):
            cur_sz[0] = sk
            babase.app.config['APW_Window_Size'] = sk
            babase.app.config.commit()
            _sync_sz_btns()
            bui.containerwidget(edit=cnt, transition='out_scale')
            inst = weak_self()
            if inst is not None:
                inst._reopen_window()
            bui.screenmessage(f"Party Window Size: {label_name}", color=(0.45, 1.0, 0.70))

        for idx_s, (sk, slbl) in enumerate(sz_specs):
            sz_btns[sk] = GlassButton(
                parent=cnt,
                position=(20 + idx_s * (btn_w + btn_gap), 324),
                size=(btn_w, 34),
                label=slbl, text_scale=0.56,
                bg_color=(0.10, 0.14, 0.22), opacity=0.45,
                border=True, border_color=ol, border_opacity=0.50, border_thickness=1.1,
                on_activate_call=babase.CallPartial(_pick_size, sk, slbl))
        _sync_sz_btns()

        bui.textwidget(
            parent=cnt, position=(20, 308), size=(0, 0),
            h_align='left', v_align='center',
            text='Small is compact default; Medium & Large scale window & UI',
            scale=0.40, color=(0.62, 0.74, 0.88), maxwidth=c_width - 40)

        bui.textwidget(
            parent=cnt, position=(20, 284), size=(0, 0),
            h_align='left', v_align='center',
            text='Chat Line Gap:', scale=0.53, color=(0.82, 0.90, 1.0))

        cur_gap = [_apw_get_chat_gap_mode()]
        gap_btns = {}
        gap_specs = [
            ('normal', 'Normal (Max)'),
            ('compact', 'Compact (-1 Level)'),
        ]
        g_bw = (c_width - 40 - 10) // 2

        def _sync_gap_btns():
            sel = cur_gap[0]
            for gk, gb in gap_btns.items():
                is_s = (gk == sel)
                gb.set_color(
                    bg_color=(0.14, 0.38, 0.26) if is_s else (0.10, 0.14, 0.22),
                    text_color=(1.0, 0.96, 0.48) if is_s else (0.88, 0.94, 1.0),
                    opacity=0.75 if is_s else 0.45)
                gb.set_border_color(color=ol if is_s else (0.45, 0.60, 0.80), opacity=0.90 if is_s else 0.35)

        def _pick_gap(gk: str, label_name: str):
            cur_gap[0] = gk
            babase.app.config['APW_Chat_Gap'] = gk
            babase.app.config.commit()
            _sync_gap_btns()
            inst = weak_self()
            if inst is not None:
                inst._rebuild_chat_after_unmute()
            bui.screenmessage(f"Chat Line Gap: {label_name}", color=(0.45, 1.0, 0.70))

        for idx_g, (gk, glbl) in enumerate(gap_specs):
            gap_btns[gk] = GlassButton(
                parent=cnt,
                position=(20 + idx_g * (g_bw + 10), 240),
                size=(g_bw, 34),
                label=glbl, text_scale=0.52,
                bg_color=(0.10, 0.14, 0.22), opacity=0.45,
                border=True, border_color=ol, border_opacity=0.50, border_thickness=1.1,
                on_activate_call=babase.CallPartial(_pick_gap, gk, glbl))
        _sync_gap_btns()

        bui.textwidget(
            parent=cnt, position=(20, 218), size=(0, 0),
            h_align='left', v_align='center',
            text='Reply Format:', scale=0.53, color=(0.82, 0.90, 1.0))

        rep_on = [_apw_reply_include_name()]
        rep_btn = GlassButton(
            parent=cnt, position=(20, 176), size=(c_width - 40, 32),
            label='', text_scale=0.52,
            bg_color=(0.14, 0.34, 0.24), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1)

        prev_card = bui.imagewidget(
            parent=cnt, position=(20, 136), size=(c_width - 40, 32),
            texture=bui.gettexture('softRect' if is_clay else 'white'),
            color=(0.05, 0.08, 0.13), opacity=0.90 if is_clay else 0.82)
        _draw_border(cnt, 20, 136, c_width - 40, 32, color=ol, opacity=0.35, thickness=1.0)
        rep_prev_txt = bui.textwidget(
            parent=cnt, position=(30, 152), size=(0, 0),
            h_align='left', v_align='center',
            text='', scale=0.46, color=(0.78, 0.95, 1.0), maxwidth=c_width - 60)

        def _sync_reply_ui():
            en = rep_on[0]
            rep_btn.set_text(f"Mention Name in Reply: {'ON' if en else 'OFF'}")
            rep_btn.set_color(
                bg_color=(0.14, 0.34, 0.24) if en else (0.16, 0.18, 0.24),
                opacity=0.60 if en else 0.45)
            rep_btn.set_border_color(color=ol if en else (0.45, 0.58, 0.74), opacity=0.82 if en else 0.45)
            sample = "Normiii: hello how are....." if en else "hello how are....."
            bui.textwidget(edit=rep_prev_txt, text=f"Preview: {sample}")

        def _toggle_reply_name():
            nxt = not rep_on[0]
            rep_on[0] = nxt
            babase.app.config['APW_Reply_Include_Name'] = nxt
            babase.app.config.commit()
            _sync_reply_ui()
            bui.screenmessage(
                f"Mention Name in Reply: {'ON' if nxt else 'OFF'}",
                color=(0.45, 1.0, 0.70) if nxt else (1.0, 0.80, 0.40))

        rep_btn.set_on_activate(_toggle_reply_name)
        _sync_reply_ui()

        bui.textwidget(
            parent=cnt, position=(20, 116), size=(0, 0),
            h_align='left', v_align='center',
            text='Visual & Theme Pages:', scale=0.52, color=(0.82, 0.90, 1.0))

        def _nav_sub(fn_name: str):
            bui.containerwidget(edit=cnt, transition='out_scale')
            inst = weak_self()
            if inst is not None:
                getattr(inst, fn_name)(on_back=inst._open_customization_window)

        sub_w = (c_width - 40 - 16) // 3
        sub_specs = [
            ('🎨 Colors & Chat', '_open_colors_window', (0.14, 0.28, 0.44), (0.45, 0.82, 1.0)),
            ('🏷️ Tag Stickers', '_open_tag_style_window', (0.16, 0.34, 0.28), ol),
            ('✨ Highlights', '_open_highlight_settings_window', (0.30, 0.22, 0.40), (1.0, 0.84, 0.35)),
        ]
        for si, (slbl, sfn, sbg, sbr) in enumerate(sub_specs):
            GlassButton(
                parent=cnt, position=(20 + si * (sub_w + 8), 64), size=(sub_w, 38),
                label=slbl, text_scale=0.50,
                bg_color=sbg, opacity=0.58,
                border=True, border_color=sbr, border_opacity=0.80, border_thickness=1.1,
                on_activate_call=babase.CallPartial(_nav_sub, sfn))

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel, on_outside_click_call=_close)

        GlassButton(
            parent=cnt, position=(c_width - 134, 14), size=(114, 34),
            label='Done', text_scale=0.58,
            bg_color=(0.16, 0.24, 0.34), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    def _open_tools_hub_window(self) -> None:
        """Unified Tools & Automation Hub: quick toggles + navigation to Translate, Logs, Auto Greet & Commands."""
        c_width, c_height = 470, 336
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        weak_self = weakref.ref(self)
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.38 if uiscale is babase.UIScale.SMALL else
                   1.12 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))
        _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.97)
        _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.86, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 22), size=(0, 0),
            h_align='center', v_align='center',
            text='🛠️ Tools & Automation', scale=0.80, color=(1.0, 0.88, 0.35))

        bui.textwidget(
            parent=cnt, position=(20, 288), size=(0, 0),
            h_align='left', v_align='center',
            text='Quick Automation Toggles:', scale=0.50, color=(0.82, 0.90, 1.0))

        ag_on = [bool(babase.app.config.get('APW_AutoGreet_Enabled', True))]
        log_on = [_apw_is_chatlogger_enabled()]
        half_w = (c_width - 40 - 10) // 2

        ag_btn = GlassButton(
            parent=cnt, position=(20, 246), size=(half_w, 34),
            label='', text_scale=0.52,
            bg_color=(0.14, 0.34, 0.24), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1)
        log_btn = GlassButton(
            parent=cnt, position=(30 + half_w, 246), size=(half_w, 34),
            label='', text_scale=0.52,
            bg_color=(0.14, 0.34, 0.24), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1)

        def _sync_toggles():
            a_v = ag_on[0]
            l_v = log_on[0]
            ag_btn.set_text(f"👋 Auto Greet: {'ON' if a_v else 'OFF'}")
            ag_btn.set_color(bg_color=(0.14, 0.36, 0.24) if a_v else (0.16, 0.18, 0.24), opacity=0.62 if a_v else 0.44)
            ag_btn.set_border_color(color=ol if a_v else (0.45, 0.58, 0.72), opacity=0.82 if a_v else 0.42)
            log_btn.set_text(f"📝 Chat Logger: {'ON' if l_v else 'OFF'}")
            log_btn.set_color(bg_color=(0.14, 0.36, 0.24) if l_v else (0.16, 0.18, 0.24), opacity=0.62 if l_v else 0.44)
            log_btn.set_border_color(color=ol if l_v else (0.45, 0.58, 0.72), opacity=0.82 if l_v else 0.42)

        def _toggle_ag():
            ag_on[0] = not ag_on[0]
            babase.app.config['APW_AutoGreet_Enabled'] = ag_on[0]
            babase.app.config.commit()
            _sync_toggles()

        def _toggle_log():
            log_on[0] = not log_on[0]
            _apw_set_chatlogger_enabled(log_on[0])
            if log_on[0]:
                _apw_chatlog_tick()
            _sync_toggles()

        ag_btn.set_on_activate(_toggle_ag)
        log_btn.set_on_activate(_toggle_log)
        _sync_toggles()

        bui.textwidget(
            parent=cnt, position=(20, 224), size=(0, 0),
            h_align='left', v_align='center',
            text='Open Setup & Managers:', scale=0.50, color=(0.82, 0.90, 1.0))

        def _nav_tool(fn_name: str):
            bui.containerwidget(edit=cnt, transition='out_scale')
            inst = weak_self()
            if inst is not None:
                getattr(inst, fn_name)(on_back=inst._open_tools_hub_window)

        tool_cards = [
            ('🌐 Translate Settings', '_open_translate_settings_window', (0.14, 0.28, 0.46), (0.45, 0.85, 1.0)),
            ('📜 Chat Logs & Viewer', '_open_chat_logs_window', (0.18, 0.26, 0.40), ol),
            ('👋 Auto Greet Setup', '_open_autogreet_window', (0.16, 0.34, 0.26), (0.45, 1.0, 0.65)),
            ('🛠️ Custom Commands', '_open_command_maker_window', (0.30, 0.22, 0.38), (1.0, 0.84, 0.38)),
        ]
        for idx_t, (tlbl, tfn, tbg, tbr) in enumerate(tool_cards):
            col_i = idx_t % 2
            row_i = idx_t // 2
            bx = 20 + col_i * (half_w + 10)
            by = 148 if row_i == 0 else 74
            GlassButton(
                parent=cnt, position=(bx, by), size=(half_w, 60),
                label=tlbl, text_scale=0.54,
                bg_color=tbg, opacity=0.58,
                border=True, border_color=tbr, border_opacity=0.82, border_thickness=1.2,
                on_activate_call=babase.CallPartial(_nav_tool, tfn))

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel, on_outside_click_call=_close)

        GlassButton(
            parent=cnt, position=(c_width - 134, 14), size=(114, 34),
            label='Done', text_scale=0.58,
            bg_color=(0.16, 0.24, 0.34), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    def _open_highlight_settings_window(self, on_back=None) -> None:
        """Configure Chat Highlight Keywords, Auto Own-Name Alerts, and Letter-Only Glow."""
        c_width, c_height = 500, 462
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        uiscale = bui.app.ui_v1.uiscale
        weak_self = weakref.ref(self)
        is_clay = (_apw_get_ui_style() == 'clay')

        cnt = bui.containerwidget(
            size=(c_width, c_height),
            scale=(1.30 if uiscale is babase.UIScale.SMALL else
                   1.08 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))
        if not is_clay:
            _draw_panel_bg(cnt, 0, 0, c_width, c_height, color=(0.05, 0.07, 0.11), opacity=0.97)
            _draw_border(cnt, 0, 0, c_width, c_height, color=ol, opacity=0.86, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_width * 0.5, c_height - 22), size=(0, 0),
            h_align='center', v_align='center',
            text='✨ Chat Highlights & Glow', scale=0.80, color=(1.0, 0.88, 0.35))

        cfg_state = _apw_get_highlight_cfg()

        def _commit_and_recolor():
            _apw_save_highlight_cfg(cfg_state)
            inst = weak_self()
            if inst is not None:
                inst._recolor_chat_items()

        # Live Preview Box (Only the matched keyword letters glow)
        px, py, pw, ph = 18, 360, c_width - 36, 60
        bui.imagewidget(
            parent=cnt, position=(px, py), size=(pw, ph),
            texture=bui.gettexture('softRect' if is_clay else 'white'),
            color=(0.04, 0.06, 0.10), opacity=0.88 if is_clay else 0.78)
        _draw_border(cnt, px, py, pw, ph, color=ol, opacity=0.40, thickness=1.0)
        bui.textwidget(
            parent=cnt, position=(px + 10, py + 44), size=(0, 0),
            h_align='left', v_align='center',
            text='Player1: anyone ready for next round?', scale=0.48,
            color=(0.74, 0.82, 0.92), maxwidth=pw - 20)
        local_list = _apw_get_local_names()
        sample_term = (cfg_state['keywords'][0] if cfg_state['keywords'] else (local_list[0] if local_list else 'Normiii'))
        prev_hl_txt = bui.textwidget(
            parent=cnt, position=(px + 10, py + 18), size=(0, 0),
            h_align='left', v_align='center',
            text=f"Friend: hey {sample_term} join scrim!", scale=0.50,
            color=(0.82, 0.90, 0.98), maxwidth=pw - 20)
        prev_span_widgets: list = []

        # Row 1: 3 Toggles
        t_bw = (c_width - 36 - 16) // 3
        tgl_btns = {}

        def _toggle_flag(key: str):
            cfg_state[key] = not bool(cfg_state.get(key, True))
            _commit_and_recolor()
            _sync_all()

        for ti, (tk, t_lbl_fn) in enumerate((
            ('enabled', lambda v: f"Highlight: {'ON' if v else 'OFF'}"),
            ('auto_name', lambda v: f"Own Name: {'ON' if v else 'OFF'}"),
            ('sound', lambda v: f"Alert Sound: {'ON' if v else 'OFF'}"),
        )):
            tgl_btns[tk] = GlassButton(
                parent=cnt, position=(18 + ti * (t_bw + 8), 318), size=(t_bw, 32),
                label=t_lbl_fn(cfg_state[tk]), text_scale=0.50,
                bg_color=(0.14, 0.34, 0.24), opacity=0.55,
                border=True, border_color=ol, border_opacity=0.70, border_thickness=1.1,
                on_activate_call=babase.CallPartial(_toggle_flag, tk))

        # Row 2: Glow Intensity + 6 Color Swatches (clean spacing + ✓ marker, zero white bleed)
        bui.textwidget(
            parent=cnt, position=(18, 291), size=(0, 0),
            h_align='left', v_align='center',
            text='Glow:', scale=0.50, color=(0.82, 0.90, 1.0))
        int_btns = {}

        def _set_intensity(lv: str):
            cfg_state['intensity'] = lv
            _commit_and_recolor()
            _sync_all()

        for ii, (ik, ilbl) in enumerate((('low', 'Low'), ('medium', 'Med'), ('high', 'High'))):
            int_btns[ik] = GlassButton(
                parent=cnt, position=(64 + ii * 50, 275), size=(46, 30),
                label=ilbl, text_scale=0.48,
                bg_color=(0.10, 0.14, 0.22), opacity=0.48,
                border=True, border_color=ol, border_opacity=0.45, border_thickness=1.1,
                on_activate_call=babase.CallPartial(_set_intensity, ik))

        bui.textwidget(
            parent=cnt, position=(224, 291), size=(0, 0),
            h_align='left', v_align='center',
            text='Color:', scale=0.50, color=(0.82, 0.90, 1.0))
        sw_btns = []

        def _set_color(rgb_col):
            cfg_state['color'] = tuple(rgb_col)
            _commit_and_recolor()
            _sync_all()

        for ci, (_cname, crgb) in enumerate(_APW_HL_COLORS):
            sx = 274 + ci * 35
            sy = 277
            sw_b = bui.buttonwidget(
                parent=cnt, position=(sx, sy), size=(26, 26),
                button_type='square', label='',
                color=crgb, textcolor=(1.0, 1.0, 1.0), text_scale=0.78,
                extra_touch_border_scale=0.25,
                on_activate_call=babase.CallPartial(_set_color, crgb))
            sw_btns.append((sw_b, crgb))

        # Watch Words + Quick Suggestions
        bui.textwidget(
            parent=cnt, position=(18, 255), size=(0, 0),
            h_align='left', v_align='center',
            text='Watch Words (tap keyword to remove):', scale=0.49, color=(0.82, 0.90, 1.0))

        sugg_words = ['admin', 'mod', 'scrim', 'help', '1v1', 'gg']
        bui.textwidget(
            parent=cnt, position=(18, 231), size=(0, 0),
            h_align='left', v_align='center',
            text='Quick:', scale=0.45, color=(0.65, 0.78, 0.92))

        sx_cur = 68
        for sw in sugg_words:
            def _add_sugg(word=sw):
                kws = cfg_state.setdefault('keywords', [])
                if any(w.lower() == word.lower() for w in kws):
                    bui.screenmessage(f"'{word}' already added!", color=(1.0, 0.85, 0.35))
                    return
                kws.append(word)
                _commit_and_recolor()
                _sync_all()
            GlassButton(
                parent=cnt, position=(sx_cur, 218), size=(64, 24),
                label=f"+{sw}", text_scale=0.44,
                bg_color=(0.14, 0.24, 0.36), opacity=0.52,
                border=True, border_color=ol, border_opacity=0.45, border_thickness=1.0,
                on_activate_call=_add_sugg)
            sx_cur += 68

        kx, ky, kw_box, kh_box = 18, 122, c_width - 36, 88
        if not is_clay:
            _draw_panel_bg(cnt, kx, ky, kw_box, kh_box, color=(0.03, 0.05, 0.08), opacity=0.78)
            _draw_border(cnt, kx, ky, kw_box, kh_box, color=ol, opacity=0.40, thickness=1.0)
        kw_scroll = bui.scrollwidget(
            parent=cnt, position=(kx + 4, ky + 4), size=(kw_box - 8, kh_box - 8),
            color=_apw_clay_panel_color() if is_clay else (0.04, 0.05, 0.08),
            highlight=False, border_opacity=0.45 if is_clay else 0.0)
        kw_col = bui.columnwidget(parent=kw_scroll, border=0, margin=4)

        bui.textwidget(
            parent=cnt, position=(18, 102), size=(0, 0),
            h_align='left', v_align='center',
            text='Add Watch Word:', scale=0.49, color=(0.82, 0.90, 1.0))
        add_field = _draw_glass_textbox(
            cnt, 18, 62, c_width - 134, 32, ol=ol, text='', max_chars=28,
            opacity=0.72, border_opacity=0.55, border_thickness=1.0,
            description='Type watch word (e.g. scrim)')

        def _add_custom_kw():
            raw_w = (bui.textwidget(query=add_field) or '').strip()
            if not raw_w:
                bui.screenmessage('Enter a keyword first!', color=(1.0, 0.4, 0.4))
                return
            kws = cfg_state.setdefault('keywords', [])
            if any(w.lower() == raw_w.lower() for w in kws):
                bui.screenmessage(f"'{raw_w}' is already in Watch Words!", color=(1.0, 0.85, 0.35))
                return
            kws.append(raw_w[:28])
            try:
                bui.textwidget(edit=add_field, text='')
            except Exception:
                pass
            _commit_and_recolor()
            _sync_all()

        GlassButton(
            parent=cnt, position=(c_width - 108, 62), size=(90, 32),
            label='+ Add', text_scale=0.52,
            bg_color=(0.14, 0.42, 0.26), opacity=0.60,
            border=True, border_color=(0.35, 1.0, 0.55), border_opacity=0.80, border_thickness=1.1,
            on_activate_call=_add_custom_kw)

        def _clear_kws():
            cfg_state['keywords'] = []
            _commit_and_recolor()
            _sync_all()

        def _sync_all():
            for ch in kw_col.get_children():
                ch.delete()
            en = bool(cfg_state.get('enabled', True))
            au = bool(cfg_state.get('auto_name', True))
            sd = bool(cfg_state.get('sound', True))
            tgl_btns['enabled'].set_text(f"Highlight: {'ON' if en else 'OFF'}")
            tgl_btns['auto_name'].set_text(f"Own Name: {'ON' if au else 'OFF'}")
            tgl_btns['sound'].set_text(f"Alert Sound: {'ON' if sd else 'OFF'}")
            for tk, v in (('enabled', en), ('auto_name', au), ('sound', sd)):
                tgl_btns[tk].set_color(
                    bg_color=(0.14, 0.36, 0.24) if v else (0.16, 0.18, 0.24),
                    opacity=0.62 if v else 0.44)
                tgl_btns[tk].set_border_color(color=ol if v else (0.45, 0.58, 0.72), opacity=0.82 if v else 0.40)

            cur_i = cfg_state.get('intensity', 'medium')
            for ik, gb in int_btns.items():
                is_s = (ik == cur_i)
                gb.set_color(
                    bg_color=(0.18, 0.38, 0.28) if is_s else (0.10, 0.14, 0.22),
                    text_color=(1.0, 0.96, 0.48) if is_s else (0.85, 0.92, 1.0),
                    opacity=0.72 if is_s else 0.44)
                gb.set_border_color(color=ol if is_s else (0.45, 0.58, 0.72), opacity=0.88 if is_s else 0.35)

            hc = cfg_state.get('color', (1.0, 0.80, 0.24))
            for sw_b, crgb in sw_btns:
                dist = abs(hc[0] - crgb[0]) + abs(hc[1] - crgb[1]) + abs(hc[2] - crgb[2])
                try:
                    bui.buttonwidget(edit=sw_b, label='✓' if dist < 0.06 else '')
                except Exception:
                    pass

            # Update Live Preview Row (glow ONLY on the matched keyword letters)
            for pwgt in prev_span_widgets:
                try:
                    pwgt.delete()
                except Exception:
                    pass
            prev_span_widgets.clear()
            s_term = (cfg_state['keywords'][0] if cfg_state.get('keywords') else (local_list[0] if local_list else 'Normiii'))
            prev_msg = f"Friend: hey {s_term} join scrim!"
            bui.textwidget(edit=prev_hl_txt, text=prev_msg, color=(0.82, 0.90, 0.98))
            if en:
                p_spans = _apw_find_highlight_spans(prev_msg, cfg_state, force_terms=[s_term])
                prev_span_widgets.extend(_apw_build_span_glow_widgets(
                    parent=cnt, disp=prev_msg, spans=p_spans,
                    base_x=px + 10, center_y=py + 18, row_h=22,
                    t_scale=0.50, max_w=pw - 20, hl_col=hc, hl_int=cur_i))

            kws = cfg_state.get('keywords', [])
            row_w = kw_box - 24
            if not kws:
                bui.textwidget(
                    parent=kw_col, size=(row_w, 60),
                    h_align='center', v_align='center',
                    text=('No custom words added.\n' +
                          ('Own-Name alerts are active! Tap +admin or type a word below.' if au
                           else 'Tap +admin above or add a watch word below.')),
                    color=(0.66, 0.78, 0.90), scale=0.46)
                return
            cols = 3
            chip_gap = 6
            chip_w = (row_w - chip_gap * (cols - 1)) // cols
            for r_start in range(0, len(kws), cols):
                r_c = bui.containerwidget(parent=kw_col, size=(row_w, 30), background=False)
                for ci_k, word in enumerate(kws[r_start:r_start + cols]):
                    real_idx = r_start + ci_k

                    def _rem(idx_rem=real_idx):
                        kl = cfg_state.get('keywords', [])
                        if 0 <= idx_rem < len(kl):
                            kl.pop(idx_rem)
                            _commit_and_recolor()
                            _sync_all()

                    GlassButton(
                        parent=r_c, position=(ci_k * (chip_w + chip_gap), 2), size=(chip_w, 26),
                        label=f"{word}  ✕", text_scale=0.45,
                        bg_color=(0.24, 0.22, 0.34), opacity=0.58,
                        border=True, border_color=hc, border_opacity=0.65, border_thickness=1.0,
                        on_activate_call=_rem)

        _sync_all()

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        def _go_back_hl():
            _close()
            if callable(on_back):
                try:
                    on_back()
                except Exception:
                    pass

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel, on_outside_click_call=_close)

        if callable(on_back):
            GlassButton(
                parent=cnt, position=(18, 14), size=(94, 32),
                label='← Back', text_scale=0.52,
                bg_color=(0.18, 0.22, 0.30), opacity=0.55,
                border=True, border_color=ol, border_opacity=0.75, border_thickness=1.1,
                on_activate_call=_go_back_hl)
            GlassButton(
                parent=cnt, position=(122, 14), size=(114, 32),
                label='Clear Words', text_scale=0.48,
                bg_color=(0.40, 0.16, 0.18), opacity=0.52,
                border=True, border_color=(1.0, 0.45, 0.45), border_opacity=0.70, border_thickness=1.0,
                on_activate_call=_clear_kws)
        else:
            GlassButton(
                parent=cnt, position=(18, 14), size=(112, 32),
                label='Clear Words', text_scale=0.48,
                bg_color=(0.40, 0.16, 0.18), opacity=0.52,
                border=True, border_color=(1.0, 0.45, 0.45), border_opacity=0.70, border_thickness=1.0,
                on_activate_call=_clear_kws)

        GlassButton(
            parent=cnt, position=(c_width - 126, 14), size=(108, 32),
            label='Done', text_scale=0.58,
            bg_color=(0.16, 0.24, 0.34), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    def _on_menu_button_press(self):
        global screenmsg
        is_muted = babase.app.config.resolve('Chat Muted')
        is_clay = (getattr(self, '_ui_style', 'glass') == 'clay')
        ui_lbl = "🎨 Switch to Glass UI" if is_clay else "🧱 Switch to Clay UI"
        upd_avail = bool(_apw_update_state.get("available"))
        upd_tag = f"🔔 Updates (v{_apw_update_state.get('remote_version', 'New')})" if upd_avail else "🚀 Updates"
        choices = [
            "toggle_ui_style",
            "mute",
            "screenmsg",
            "customize_hub",
            "tools_hub",
            "updates",
            "info_hub",
        ]
        choices_display = [
            ui_lbl,
            "🔊 Unmute Chat" if is_muted else "🔇 Mute Chat",
            f"👁️ Screen Msgs: {'ON' if screenmsg else 'OFF'}",
            "🎛️ Customization & Style",
            "🛠️ Tools & Automation",
            upd_tag,
            "ℹ️ Help & Credits",
        ]
        self._popup_type = "menu"
        AlphaPopupMenu(
            position=self._menu_button.get_screen_space_center(),
            choices=choices, choices_display=choices_display,
            current_choice="toggle_ui_style", delegate=self)

    def color_picker_selected_color(self, picker, color, tag_override: Optional[str] = None) -> None:
        tag = tag_override if tag_override is not None else ''
        if not tag and picker is not None:
            try:
                if hasattr(picker, 'get_tag'):
                    tag = picker.get_tag() or ''
            except Exception:
                tag = ''
        if tag == 'roster_player':
            babase.app.config['APW_Roster_PlayerColor'] = tuple(color)
            babase.app.config.commit()
            if getattr(self, '_ui_style', 'glass') != 'clay' and self.active_tab == "players":
                self._render_players_tab()
            self._refresh_header_players(force=True)
            return
        if tag == 'roster_nick':
            babase.app.config['APW_Roster_NickColor'] = tuple(color)
            babase.app.config.commit()
            if getattr(self, '_ui_style', 'glass') != 'clay' and self.active_tab == "players":
                self._render_players_tab()
            self._refresh_header_players(force=True)
            return

        self._bg_color = color
        babase.app.config["PartyWindow_Main_Color"] = color
        r, g, b = color
        if getattr(self, '_ui_style', 'glass') == 'clay':
            try:
                bui.containerwidget(edit=self._root_widget, color=color)
            except Exception:
                pass
            if getattr(self, '_clay_nav_chunk', None) is not None:
                try:
                    bui.containerwidget(edit=self._clay_nav_chunk, color=color)
                except Exception:
                    pass
            try:
                bui.scrollwidget(edit=self._scrollwidget, color=color)
            except Exception:
                pass
        try:
            if self._bg_image is not None:
                bui.imagewidget(edit=self._bg_image, color=(r * 0.14 + 0.03, g * 0.14 + 0.04, b * 0.14 + 0.06))
        except Exception:
            pass
        try:
            if self._scroll_bg is not None:
                bui.imagewidget(edit=self._scroll_bg, color=(r * 0.08 + 0.02, g * 0.08 + 0.03, b * 0.08 + 0.05))
        except Exception:
            pass

        ol = _apw_compute_outline_color(color)
        self._outline_color = ol

        for blist in (getattr(self, '_window_borders', []),
                      getattr(self, '_header_borders', []),
                      getattr(self, '_header_dividers', []),
                      getattr(self, '_header_players_box_borders', []),
                      getattr(self, '_tab_track_borders', []),
                      getattr(self, '_scroll_borders', []),
                      getattr(self, '_anim_track_borders', []),
                      getattr(self, '_emoji_borders', []),
                      getattr(self, '_bottom_borders', []),
                      getattr(self, '_text_borders', [])):
            for line in blist:
                try:
                    bui.imagewidget(edit=line, color=ol)
                except Exception:
                    pass

        for btn in (getattr(self, '_menu_button_gb', None),
                    getattr(self, '_sorry_button_gb', None),
                    getattr(self, '_srv_button_gb', None),
                    getattr(self, '_quick_button', None),
                    getattr(self, '_emoji_popup_btn', None),
                    getattr(self, '_send_button', None)):
            if btn is not None:
                btn.set_border_color(color=ol)

    def color_picker_closing(self, picker) -> None:
        babase._appconfig.commit_app_config()

    def hide_screen_msg(self):
        try:
            with open('ba_data/data/languages/english.json', encoding='utf-8') as file:
                eng = json.loads(file.read())
            keys = ['playerJoinedPartyText', 'playerLeftPartyText', 'chatBlockedText',
                    'kickVoteStartedText', 'kickWithChatText', 'kickOccurredText',
                    'kickVoteFailedText', 'votesNeededText', 'playerDelayedJoinText', 'playerLeftText']
            for k in keys:
                if k in eng:
                    eng[k] = ''
                if 'internal' in eng and k in eng['internal']:
                    eng['internal'][k] = ''
            with open('ba_data/data/languages/english.json', 'w', encoding='utf-8') as file:
                json.dump(eng, file)
        except Exception:
            pass
        bui.apptimer(0.5, lambda: bs.app.lang.setlanguage(babase.app.config.get('Lang', 'English') or 'English'))

    def restore_screen_msg(self):
        try:
            with open('ba_data/data/languages/english.json', encoding='utf-8') as file:
                eng = json.loads(file.read())
            eng['internal']['playerJoinedPartyText'] = "${NAME} joined the pawri!"
            eng['internal']['playerLeftPartyText'] = "${NAME} left the pawri."
            with open('ba_data/data/languages/english.json', 'w', encoding='utf-8') as file:
                json.dump(eng, file)
        except Exception:
            pass
        bui.apptimer(0.5, lambda: bs.app.lang.setlanguage(babase.app.config.get('Lang', 'English') or 'English'))

    def _open_updates_window(self) -> None:
        """Updates Center showing version status, changelog details, GitHub link & manual Update button."""
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        c_w, c_h = 490, 380
        uiscale = bui.app.ui_v1.uiscale
        is_clay = (_apw_get_ui_style() == 'clay')
        cnt = bui.containerwidget(
            size=(c_w, c_h),
            scale=(1.42 if uiscale is babase.UIScale.SMALL else
                   1.15 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_w, c_h, color=(0.05, 0.07, 0.11), opacity=0.97)
        _draw_border(cnt, 0, 0, c_w, c_h, color=ol, opacity=0.86, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_w * 0.5, c_h - 20), size=(0, 0),
            h_align='center', v_align='center',
            text='🚀 Plugin Updates', scale=0.82, color=(1.0, 0.88, 0.35))

        status_card_y = c_h - 94
        _draw_panel_bg(cnt, 12, status_card_y, c_w - 24, 54, color=(0.08, 0.12, 0.18), opacity=0.72)
        _draw_border(cnt, 12, status_card_y, c_w - 24, 54, color=ol, opacity=0.45, thickness=1.1)

        cur_lbl = bui.textwidget(
            parent=cnt, position=(22, status_card_y + 38), size=(0, 0),
            h_align='left', v_align='center',
            text=f"Installed Version: v{version_str}", scale=0.52, color=(0.82, 0.92, 1.0))
        remote_lbl = bui.textwidget(
            parent=cnt, position=(22, status_card_y + 16), size=(0, 0),
            h_align='left', v_align='center',
            text="", scale=0.50, color=(0.65, 0.95, 0.72), maxwidth=c_w - 150)

        scroll_x, scroll_y, scroll_w, scroll_h = 12, 56, c_w - 24, status_card_y - 64
        _draw_panel_bg(cnt, scroll_x, scroll_y, scroll_w, scroll_h, color=(0.02, 0.04, 0.07), opacity=0.76)
        _draw_border(cnt, scroll_x, scroll_y, scroll_w, scroll_h, color=ol, opacity=0.48, thickness=1.1)
        scroll = bui.scrollwidget(
            parent=cnt, position=(scroll_x + 4, scroll_y + 4), size=(scroll_w - 8, scroll_h - 8),
            color=_apw_clay_panel_color() if is_clay else (0.04, 0.06, 0.10),
            highlight=False, border_opacity=0.5 if is_clay else 0.0)
        cl_col = bui.columnwidget(parent=scroll, border=0, margin=4)

        upd_btn = GlassButton(
            parent=cnt, position=(c_w - 142, 12), size=(130, 34),
            label='Update Now', text_scale=0.56,
            bg_color=(0.14, 0.40, 0.24), opacity=0.60,
            border=True, border_color=ol, border_opacity=0.88, border_thickness=1.2)

        def _render_state():
            try:
                if not cnt:
                    return
            except Exception:
                return
            st = _apw_update_state
            if st.get("installed_pending_restart"):
                st_txt = f"Updated to v{st.get('remote_version', '?')} — Restart BombSquad to apply!"
                st_col = (0.42, 1.0, 0.55)
            elif st.get("checking"):
                st_txt = "Checking GitHub version.json..."
                st_col = (0.65, 0.88, 1.0)
            elif st.get("error"):
                st_txt = f"Check failed: {st['error'][:48]}"
                st_col = (1.0, 0.55, 0.45)
            elif st.get("checked") and not st.get("api_compatible", True):
                req_api = st.get("min_api", "?")
                st_txt = f"Update v{st.get('remote_version', '?')} requires API {req_api} (current: {_apw_current_api_version()})"
                st_col = (1.0, 0.55, 0.45)
            elif st.get("available"):
                st_txt = f"New Update Ready: v{st.get('remote_version')}  (Press Update Now to install)"
                st_col = (1.0, 0.88, 0.35)
            elif st.get("checked"):
                rv = st.get("remote_version") or version_str
                st_txt = f"Latest on GitHub: v{rv}  (You are up to date)"
                st_col = (0.55, 0.95, 0.72)
            else:
                st_txt = "Press Check to query GitHub for updates."
                st_col = (0.72, 0.82, 0.92)
            bui.textwidget(edit=remote_lbl, text=st_txt, color=st_col)

            if st.get("installing"):
                upd_btn.set_text("Installing...")
                upd_btn.set_color(bg_color=(0.18, 0.28, 0.36), opacity=0.45)
            elif st.get("installed_pending_restart"):
                upd_btn.set_text("Restart Game")
                upd_btn.set_color(bg_color=(0.18, 0.38, 0.26), opacity=0.55)
            elif st.get("checked") and not st.get("api_compatible", True):
                upd_btn.set_text("Incompatible")
                upd_btn.set_color(bg_color=(0.35, 0.18, 0.20), opacity=0.48)
            elif st.get("available"):
                upd_btn.set_text("Update Now")
                upd_btn.set_color(bg_color=(0.14, 0.44, 0.24), opacity=0.68)
            else:
                upd_btn.set_text("Reinstall")
                upd_btn.set_color(bg_color=(0.14, 0.22, 0.32), opacity=0.48)

            for ch in cl_col.get_children():
                ch.delete()

            blocks = []
            added_list = st.get("added") or []
            changed_list = st.get("changed") or []
            cl_str = (st.get("changelog") or "").strip()
            if added_list:
                blocks.append(("✨ Added", [str(x) for x in added_list if str(x).strip()], (0.52, 1.0, 0.68)))
            if changed_list:
                blocks.append(("🔧 Changed / Fixed", [str(x) for x in changed_list if str(x).strip()], (0.55, 0.90, 1.0)))
            if cl_str:
                blocks.append(("📝 Release Notes", [ln.strip() for ln in cl_str.splitlines() if ln.strip()], (0.92, 0.95, 1.0)))
            if not blocks:
                blocks.append(("📋 Update Info", [
                    f"Repository: {APW_REPO_URL}",
                    "Updates are strictly manual — files are downloaded only when you press Update.",
                ], (0.78, 0.86, 0.96)))

            row_w = scroll_w - 26
            wrap_max_w = max(180, row_w - 42)
            wrap_chars = max(36, int(wrap_max_w / 7.2))
            for hdr_t, lines_l, hcol in blocks:
                wrapped_rows = []
                for raw_idx, raw_line in enumerate(lines_l):
                    clean_line = str(raw_line or '').strip()
                    if not clean_line:
                        continue
                    while clean_line.startswith('• ') or clean_line.startswith('- '):
                        clean_line = clean_line[2:].strip()
                    chunks = textwrap.wrap(
                        clean_line,
                        width=wrap_chars,
                        break_long_words=True,
                        break_on_hyphens=False,
                    ) or [clean_line]
                    for ci, ch in enumerate(chunks):
                        pref = '• ' if ci == 0 else '  '
                        wrapped_rows.append((pref + ch, ci == 0 and raw_idx > 0))
                gap_px = sum(4 for _, add_gap in wrapped_rows if add_gap)
                bh = 34 + len(wrapped_rows) * 15 + gap_px
                rc = bui.containerwidget(parent=cl_col, size=(row_w, bh), background=False)
                _draw_panel_bg(rc, 0, 2, row_w, bh - 4, color=(0.08, 0.12, 0.18), opacity=0.65)
                _draw_border(rc, 0, 2, row_w, bh - 4, color=ol, opacity=0.32, thickness=1.0)
                bui.textwidget(
                    parent=rc, position=(10, bh - 14), size=(0, 0),
                    h_align='left', v_align='center',
                    text=hdr_t, scale=0.54, color=hcol, maxwidth=row_w - 24)
                yl = bh - 31
                for line_t, add_gap in wrapped_rows:
                    if add_gap:
                        yl -= 4
                    bui.textwidget(
                        parent=rc, position=(14, yl), size=(0, 0),
                        h_align='left', v_align='center',
                        text=line_t, scale=0.44, color=(0.86, 0.92, 0.98), maxwidth=wrap_max_w)
                    yl -= 15

        def _recheck():
            _apw_update_state["checking"] = True
            _render_state()
            start_new_thread(_apw_check_and_update, (_render_state,))

        def _do_update():
            if _apw_update_state.get("installed_pending_restart"):
                bui.screenmessage("Please restart BombSquad to apply the installed update.", color=(0.4, 1.0, 0.55))
                return
            _apw_install_update_async(lambda _ok: _render_state())
            _render_state()

        upd_btn.set_on_activate(_do_update)

        GlassButton(
            parent=cnt, position=(c_w - 114, status_card_y + 13), size=(90, 28),
            label='↻ Check', text_scale=0.48,
            bg_color=(0.14, 0.24, 0.38), opacity=0.58,
            border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.75, border_thickness=1.0,
            on_activate_call=_recheck)

        def _close():
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel)

        GlassButton(
            parent=cnt, position=(c_w - 34, c_h - 34), size=(26, 26),
            label='✕', text_scale=0.8, bg_color=(0.18, 0.08, 0.09), opacity=0.35,
            text_color=(0.95, 0.50, 0.50), border=True, border_color=(1.0, 0.40, 0.45),
            border_opacity=0.80, border_thickness=1.2, on_activate_call=_close)
        GlassButton(
            parent=cnt, position=(12, 12), size=(110, 34),
            label='Close', text_scale=0.58,
            bg_color=(0.32, 0.16, 0.18), opacity=0.48,
            border=True, border_color=(1.0, 0.45, 0.48), border_opacity=0.75, border_thickness=1.1,
            on_activate_call=_close)
        GlassButton(
            parent=cnt, position=(130, 12), size=(134, 34),
            label='View GitHub', text_scale=0.56,
            bg_color=(0.12, 0.24, 0.40), opacity=0.58,
            border=True, border_color=(0.45, 0.80, 1.0), border_opacity=0.80, border_thickness=1.1,
            on_activate_call=lambda: bui.open_url(APW_REPO_URL))

        _render_state()
        if not _apw_update_state.get("checked") and not _apw_update_state.get("checking"):
            _recheck()

    def _open_info_hub_window(self, initial_tab: str = "guide") -> None:
        """Unified Info Hub combining the scrollable Feature Guide and Credits & Repo tab."""
        ol = getattr(self, '_outline_color', (0.4, 1.0, 0.5))
        c_w, c_h = 510, 442
        uiscale = bui.app.ui_v1.uiscale
        is_clay = (_apw_get_ui_style() == 'clay')
        cnt = bui.containerwidget(
            size=(c_w, c_h),
            scale=(1.36 if uiscale is babase.UIScale.SMALL else
                   1.12 if uiscale is babase.UIScale.MEDIUM else 1.0),
            transition='in_scale',
            background=is_clay,
            color=_apw_clay_panel_color() if is_clay else (0, 0, 0),
            parent=bui.get_special_widget('overlay_stack'))

        _draw_panel_bg(cnt, 0, 0, c_w, c_h, color=(0.05, 0.07, 0.11), opacity=0.97)
        _draw_border(cnt, 0, 0, c_w, c_h, color=ol, opacity=0.86, thickness=1.5)

        bui.textwidget(
            parent=cnt, position=(c_w * 0.5, c_h - 20), size=(0, 0),
            h_align='center', v_align='center',
            text='ℹ️ Help, Guide & Credits', scale=0.80, color=(1.0, 0.88, 0.35))

        cur_tab = [initial_tab if initial_tab in ("guide", "credits") else "guide"]
        half_t = (c_w - 30) // 2
        tab_guide = GlassButton(
            parent=cnt, position=(12, c_h - 64), size=(half_t, 30),
            label='📖 Feature Guide', text_scale=0.52,
            bg_color=(0.14, 0.34, 0.26), opacity=0.58,
            border=True, border_color=ol, border_opacity=0.80, border_thickness=1.1)
        tab_cred = GlassButton(
            parent=cnt, position=(18 + half_t, c_h - 64), size=(half_t, 30),
            label='✨ Credits & Version', text_scale=0.52,
            bg_color=(0.10, 0.14, 0.22), opacity=0.48,
            border=True, border_color=ol, border_opacity=0.45, border_thickness=1.1)

        scroll_x, scroll_y, scroll_w, scroll_h = 10, 52, c_w - 20, c_h - 126
        _draw_panel_bg(cnt, scroll_x, scroll_y, scroll_w, scroll_h, color=(0.02, 0.04, 0.07), opacity=0.72)
        _draw_border(cnt, scroll_x, scroll_y, scroll_w, scroll_h, color=ol, opacity=0.48, thickness=1.1)
        scroll = bui.scrollwidget(
            parent=cnt, position=(scroll_x + 4, scroll_y + 4), size=(scroll_w - 8, scroll_h - 8),
            color=_apw_clay_panel_color() if is_clay else (0.04, 0.06, 0.10),
            highlight=False, border_opacity=0.5 if is_clay else 0.0)
        col = bui.columnwidget(parent=scroll, border=0, margin=4)

        sections = [
            ("🧱 Clay vs Glass UI & Window Size",
             "Switch anytime between Classic Clay and Modern Glass UI via ⚙ Menu -> Switch UI Mode.\n"
             "Use ⚙ -> Customization & Style for Small / Medium / Large size, Chat Gap, and Reply Name toggle."),
            ("✨ Keyword Highlights & Letter Glow",
             "Open ⚙ -> Customization & Style -> Highlights to watch keywords & your own V2/profile/nick.\n"
             "Only matched letters glow cleanly with your chosen color, intensity & alert chime."),
            ("💬 Chat, Selection & Navigation",
             "Tap any message to Translate / Revert, Copy, or Reply (use ▲ / ▼ and right dock buttons).\n"
             "Left dock has ↺ Rejoin to reconnect fast; top bar has ★ Saved Servers & 🕒 Visit History."),
            ("⚡ Quick Replies, Icons & ⭐ Favourites",
             "Tap Quick for phrases or Manage Quick Replies to add, delete & reset replies.\n"
             "Tap the Icon button beside Quick for ⭐ Favourites (Slot #1 sets the button icon)."),
            ("🌐 Universal & Romanized Translate",
             "Tap 🌐 on the right dock to toggle whole-chat translation, or translate one chat via tap.\n"
             "Open ⚙ -> Tools & Automation -> Translate Settings to pick From/Into languages & Romanized mode."),
            ("👥 Player Pills, Mention & Sticker Styles",
             "Tap any player pill under the Party Name for Kick Vote, Mention, Kick, Commands, Mute, Auto Greet, Complaint & Info.\n"
             "Customize Colors & Tag Stickers (animated pills + Sync All / Wave) inside ⚙ -> Customization & Style."),
            ("🛠️ Tools, Commands, Saved Servers & Dot Cmds",
             "Tap ★ for live player counts (cur/max), UDP ping / Closed detection, 📌 Pin & Edit.\n"
             "Tools & Automation has Auto Greet, Chat Logs & Custom Commands. Shortcuts: .ip • .ping • .info • .save"),
        ]

        def _populate_tab():
            for ch in col.get_children():
                ch.delete()
            is_g = (cur_tab[0] == "guide")
            tab_guide.set_color(bg_color=(0.14, 0.34, 0.26) if is_g else (0.10, 0.14, 0.22), opacity=0.68 if is_g else 0.45)
            tab_guide.set_border_color(color=ol if is_g else (0.45, 0.58, 0.72), opacity=0.88 if is_g else 0.40)
            tab_cred.set_color(bg_color=(0.14, 0.34, 0.26) if not is_g else (0.10, 0.14, 0.22), opacity=0.68 if not is_g else 0.45)
            tab_cred.set_border_color(color=ol if not is_g else (0.45, 0.58, 0.72), opacity=0.88 if not is_g else 0.40)

            card_w = scroll_w - 24
            if is_g:
                for title_s, body_s in sections:
                    lines = body_s.split('\n')
                    card_h = 30 + len(lines) * 16
                    rc = bui.containerwidget(parent=col, size=(card_w, card_h), background=False)
                    _draw_panel_bg(rc, 0, 2, card_w, card_h - 4, color=(0.08, 0.12, 0.18), opacity=0.68)
                    _draw_border(rc, 0, 2, card_w, card_h - 4, color=ol, opacity=0.35, thickness=1.0)
                    bui.textwidget(
                        parent=rc, position=(10, card_h - 14), size=(0, 0),
                        h_align='left', v_align='center',
                        text=title_s, scale=0.54, color=(0.55, 0.96, 1.0), maxwidth=card_w - 20)
                    y_ln = card_h - 32
                    for ln in lines:
                        bui.textwidget(
                            parent=rc, position=(12, y_ln), size=(0, 0),
                            h_align='left', v_align='center',
                            text=ln, scale=0.44, color=(0.86, 0.92, 0.98), maxwidth=card_w - 24)
                        y_ln -= 15
            else:
                cr = bui.containerwidget(parent=col, size=(card_w, 250), background=False)
                _draw_panel_bg(cr, 0, 4, card_w, 242, color=(0.08, 0.11, 0.16), opacity=0.60)
                _draw_border(cr, 0, 4, card_w, 242, color=ol, opacity=0.35, thickness=1.0)
                bui.textwidget(
                    parent=cr, position=(card_w * 0.5, 212), size=(0, 0),
                    h_align='center', v_align='center',
                    text=f'⚡ Alpha Party Window v{version_str}', scale=0.84, color=(1.0, 0.88, 0.32))
                bui.textwidget(
                    parent=cr, position=(card_w * 0.5, 180), size=(0, 0),
                    h_align='center', v_align='center',
                    text='Created by @chrosticey', scale=0.62, color=(0.70, 0.92, 1.0))
                bui.textwidget(
                    parent=cr, position=(card_w * 0.5, 134), size=(0, 0),
                    h_align='center', v_align='center',
                    text='Made for late-night lobbies, clean chats,\nand smooth vibes between friends.',
                    scale=0.50, color=(0.76, 0.82, 0.90), maxwidth=card_w - 40)
                bui.textwidget(
                    parent=cr, position=(card_w * 0.5, 84), size=(0, 0),
                    h_align='center', v_align='center',
                    text='Huge inspiration from Fluffy Party Window & Advanced Party Window',
                    scale=0.45, color=(0.58, 0.78, 0.92), maxwidth=card_w - 30)
                bui.textwidget(
                    parent=cr, position=(card_w * 0.5, 42), size=(0, 0),
                    h_align='center', v_align='center',
                    text='github.com/chrosticey/Alpha-party-window', scale=0.44, color=(0.48, 0.88, 0.65))

        def _set_tab(tname: str):
            cur_tab[0] = tname
            _populate_tab()

        tab_guide.set_on_activate(babase.CallPartial(_set_tab, "guide"))
        tab_cred.set_on_activate(babase.CallPartial(_set_tab, "credits"))
        _populate_tab()

        def _close():
            try:
                bui.getsound('swish').play()
            except Exception:
                pass
            bui.containerwidget(edit=cnt, transition='out_scale')

        ghost_cancel = bui.buttonwidget(parent=cnt, position=(-9000, -9000), size=(1, 1), label='', on_activate_call=_close)
        bui.containerwidget(edit=cnt, cancel_button=ghost_cancel, on_outside_click_call=_close)

        GlassButton(
            parent=cnt, position=(c_w - 34, c_h - 34), size=(26, 26),
            label='✕', text_scale=0.8, bg_color=(0.18, 0.08, 0.09), opacity=0.35,
            text_color=(0.95, 0.50, 0.50), border=True, border_color=(1.0, 0.40, 0.45),
            border_opacity=0.80, border_thickness=1.2, on_activate_call=_close)
        GlassButton(
            parent=cnt, position=(c_w * 0.5 - 65, 10), size=(130, 34),
            label='Done', text_scale=0.64,
            bg_color=(0.14, 0.36, 0.28), opacity=0.55,
            border=True, border_color=ol, border_opacity=0.85, border_thickness=1.2,
            on_activate_call=_close)

    def _open_help_window(self) -> None:
        self._open_info_hub_window("guide")

    def _open_credits_window(self):
        self._open_info_hub_window("credits")

        GlassButton(
            parent=cnt,
            size=(140, 34),
            position=(c_w * 0.5 - 70, 12),
            label='Back',
            text_scale=0.68,
            bg_color=(0.35, 0.16, 0.18),
            opacity=0.45,
            text_color=(1.0, 0.72, 0.72),
            border=True,
            border_color=(1.0, 0.45, 0.48),
            border_opacity=0.75,
            border_thickness=1.2,
            on_activate_call=_close)


# ba_meta export babase.Plugin
class AlphaPartyWindowPlugin(babase.Plugin):
    def __init__(self):
        try:
            bs.connect_to_party = newconnect_to_party
            bascenev1lib_party.PartyWindow = AlphaPartyWindow
            _install_docui_and_account_theme()
            _apw_sync_muted_set_from_cfg()
            _apw_sync_chatlogger_cfg()
            self._autogreet_timer = babase.AppTimer(2.0, _apw_bg_daemon_tick, repeat=True)
            babase.apptimer(8.0, self._start_update_check)
        except Exception:
            babase.print_exception("[APW] Failed to initialize Alpha Party Window")
            self._self_repair()

    def _start_update_check(self):
        start_new_thread(_apw_check_and_update, ())

    def _self_repair(self):
        if _apw_restore_backup():
            try:
                babase.screenmessage("Alpha Party Window: crash detected, restored backup.", color=(1, 0.8, 0.2))
            except Exception:
                pass
            return

        def _repair_thread():
            ok = _apw_download_update("crash-repair")
            def _notify():
                try:
                    if ok:
                        babase.screenmessage("Alpha Party Window: repaired from GitHub. Restart to apply.", color=(0.2, 1, 0.4))
                    else:
                        babase.screenmessage("Alpha Party Window: repair failed. Check console.", color=(1, 0.3, 0.3))
                except Exception:
                    pass
            try:
                _babase.pushcall(_notify, from_other_thread=True)
            except Exception:
                pass

        def _prompt_repair(attempt: int = 0):
            try:
                parent_w = bui.get_special_widget('overlay_stack')
                if not parent_w:
                    raise RuntimeError("overlay_stack not ready")
                w, h = 380, 175
                cnt = bui.containerwidget(
                    size=(w, h), transition='in_scale', background=True,
                    color=_apw_clay_panel_color(), parent=parent_w)
                bui.textwidget(
                    parent=cnt, position=(w * 0.5, h - 26), size=(0, 0),
                    h_align='center', v_align='center',
                    text="Alpha Party Window Repair", scale=0.72, color=(1.0, 0.84, 0.32))
                bui.textwidget(
                    parent=cnt, position=(w * 0.5, h - 78), size=(0, 0),
                    h_align='center', v_align='center', maxwidth=w - 36,
                    text="Plugin failed to start and no backup was found.\nDownload a verified repair copy from GitHub?",
                    scale=0.50, color=(0.90, 0.94, 0.98))

                def _cancel():
                    try:
                        bui.containerwidget(edit=cnt, transition='out_scale')
                    except Exception:
                        pass

                def _confirm():
                    _cancel()
                    start_new_thread(_repair_thread, ())

                cancel_b = bui.buttonwidget(
                    parent=cnt, position=(22, 18), size=(140, 36),
                    label="Cancel", color=(0.35, 0.18, 0.20), textcolor=(1, 1, 1),
                    on_activate_call=_cancel)
                bui.buttonwidget(
                    parent=cnt, position=(w - 178, 18), size=(156, 36),
                    label="Download Repair", color=(0.18, 0.44, 0.26), textcolor=(1, 1, 1),
                    on_activate_call=_confirm)
                bui.containerwidget(edit=cnt, cancel_button=cancel_b)
            except Exception:
                if attempt < 6:
                    try:
                        babase.apptimer(2.0, lambda: _prompt_repair(attempt + 1))
                        return
                    except Exception:
                        pass
                try:
                    babase.screenmessage(
                        "Alpha Party Window failed to start. Reinstall manually from GitHub Releases.",
                        color=(1.0, 0.45, 0.35))
                except Exception:
                    pass

        try:
            babase.apptimer(2.5, _prompt_repair)
        except Exception:
            pass
