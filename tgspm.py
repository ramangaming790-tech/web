# ==============================================================================
#  IG HYPER-BURST 512MB RAM VPS PANEL (v12 - HTTP WEB PANEL + TELEGRAM BOT)
#  512MB RAM Optimizations:
#    1. 128KB Thread Stack Size (Reduces thread RAM usage by 98% on Linux VPS)
#    2. Built-in Lightweight Async HTTP Web Control Panel on Port 8080
#    3. Capped Connection Pools (16/client), 24 Workers & 4MB SQLite Cache
#    4. Auto RAM Garbage Collector every 45s to prevent 512MB OOM kills
#    5. All 5 Giant Paragraphs, 3-Stage Login, Checkpoint Solver & GC Namer
#  Architected for: @miserablechild (Yash)
# ==============================================================================

import os
import re
import gc
import glob
import html
import json
import time
import base64
import struct
import random
import sqlite3
import asyncio
import logging
import threading
import requests
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import unquote, quote_plus, parse_qs
from requests.adapters import HTTPAdapter

from Cryptodome.Cipher import AES, PKCS1_v1_5
from Cryptodome.PublicKey import RSA
from Cryptodome.Random import get_random_bytes

# ==============================================================================
# 512MB RAM CRITICAL TUNING (128KB THREAD STACK + AGGRESSIVE GC)
# ==============================================================================
try:
    # Default Linux thread stack is 8MB; 128KB saves hundreds of MBs on 512MB VPS
    threading.stack_size(128 * 1024)
except Exception:
    pass

try:
    import resource
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    target_limit = min(8192, hard)
    if soft < target_limit:
        resource.setrlimit(resource.RLIMIT_NOFILE, (target_limit, hard))
except Exception:
    pass

gc.set_threshold(400, 5, 5)

from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

from instagrapi import Client
from instagrapi.exceptions import (
    PleaseWaitFewMinutes,
    FeedbackRequired,
    LoginRequired,
    TwoFactorRequired,
    ChallengeRequired,
)

# ==============================================================================
# CONFIGURATION (512MB RAM + HTTP WEB PANEL EDITION)
# ==============================================================================
BOT_TOKEN = "8154994241:AAFR_3-6iUv0HRvVWvmzJXxPD5iVXl3_L4Q"
ADMIN_IDS = [8611546668]  # Put your Telegram User ID here (Auto-Admin also active!)

HTTP_PANEL_HOST = "0.0.0.0"
HTTP_PANEL_PORT = int(os.environ.get("PORT", 8080))  # Open http://VPS_IP:8080

MAX_WORKERS = 24            # Strictly tuned for 512MB RAM VPS
HTTP_POOL_SIZE = 16         # Lightweight Keep-Alive Pool for 512MB RAM
DAILY_GC_NAME_LIMIT = 500
SMART_24H_INTERVAL = 86400.0 / DAILY_GC_NAME_LIMIT

SESSIONS_DIR = "./ig_sessions"
DB_FILE = "./ig_panel.db"
os.makedirs(SESSIONS_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(message)s"
)

# Latest Instagram Android 14 Galaxy S24 Ultra Fingerprint
MODERN_IG_DEVICE = {
    "app_version": "356.0.0.42.98",
    "android_version": 34,
    "android_release": "14",
    "dpi": "480dpi",
    "resolution": "1080x2340",
    "manufacturer": "samsung",
    "device": "e3q",
    "model": "SM-S928B",
    "cpu": "s5e9945",
    "version_code": "658943210",
}
MODERN_IG_USER_AGENT = (
    "Instagram 356.0.0.42.98 Android "
    "(34/14; 480dpi; 1080x2340; samsung; SM-S928B; e3q; s5e9945; en_US; 658943210)"
)

EMOJI_POOL = [
    "👞", "👟", "👠", "🥾", "🥿", "🩴", "🛼", "⛸️", "👢", "🥽",
    "🍥", "🔥", "⚡", "💀", "👑", "💣", "🩸", "⛓️", "⚰️", "🗿",
    "🐉", "🕷️", "🦂", "🐍", "🦈", "🦅", "🦊", "🐺", "🦁", "🐯",
    "🎃", "👻", "👽", "👾", "🤖", "😈", "👿", "👹", "👺", "🤡",
    "💥", "💫", "💦", "🌪️", "☄️", "🌩️", "❄️", "☢️", "☣️", "🔱",
    "⚔️", "🗡️", "🛡️", "🧨", "🪓", "🧿", "🔮", "💎", "💍", "🚀",
    "🛸", "🎭", "🃏", "🀄", "🎯", "🎱", "🎮", "🎰", "🎲", "🏆",
    "🌶️", "🍄", "🍭", "🍬", "🍿", "🍩", "🥂", "🍾", "🍷", "🥃",
    "🧊", "🥀", "🖤", "💢", "💤", "🌀", "🏴‍☠️", "🚩", "🎴"
]

def normalize_proxy(raw_proxy: str) -> str:
    if not raw_proxy:
        return ""
    s = raw_proxy.strip()

    m_url = re.search(
        r"((?:https?|socks[45]):\/\/[^\s\"'@]+:[^\s\"'@]+@(?:\d{1,3}\.){3}\d{1,3}:\d{2,5})",
        s
    )
    if m_url:
        return m_url.group(1)

    m_url_noauth = re.search(
        r"((?:https?|socks[45]):\/\/(?:\d{1,3}\.){3}\d{1,3}:\d{2,5})",
        s
    )
    if m_url_noauth:
        return m_url_noauth.group(1)

    m_ws = re.search(
        r"((?:\d{1,3}\.){3}\d{1,3}):(\d{2,5}):([^\s\"':@]+):([^\s\"':@]+)",
        s
    )
    if m_ws:
        ip, port, user, pwd = m_ws.groups()
        return f"http://{user}:{pwd}@{ip}:{port}"

    m_at = re.search(
        r"([^\s\"':@]+:[^\s\"':@]+@(?:\d{1,3}\.){3}\d{1,3}:\d{2,5})",
        s
    )
    if m_at:
        return f"http://{m_at.group(1)}"

    m_ip = re.search(r"((?:\d{1,3}\.){3}\d{1,3}:\d{2,5})", s)
    if m_ip:
        return f"http://{m_ip.group(1)}"

    return ""

def clean_raw_sessionid(raw_sid: str) -> str:
    if not raw_sid:
        return ""
    s = unquote(raw_sid.strip()).strip().strip('"').strip("'")
    m = re.search(r"sessionid=([^;\s\"']+)", s)
    if m:
        s = unquote(m.group(1).strip())
    return s

def sanitize_all_session_files():
    for fpath in glob.glob(os.path.join(SESSIONS_DIR, "*.json")):
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "authorization" in data:
                data.pop("authorization", None)
                with open(fpath, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
        except Exception:
            try:
                os.remove(fpath)
            except Exception:
                pass

def safe_dump_settings(cl: Client, session_file: str):
    try:
        cl.settings.pop("authorization", None)
        cl.dump_settings(session_file)
        with open(session_file, "r", encoding="utf-8") as f:
            d = json.load(f)
        if "authorization" in d:
            d.pop("authorization", None)
            with open(session_file, "w", encoding="utf-8") as f:
                json.dump(d, f, indent=2)
    except Exception:
        pass

def extract_clean_thread_id(raw_input: str) -> str:
    s = raw_input.strip()
    m = re.search(r"/direct/t/(\d+)", s)
    if m:
        return m.group(1)
    s_no_query = s.split("?")[0].strip().rstrip("/")
    if s_no_query.isdigit() and len(s_no_query) >= 6:
        return s_no_query
    m_digits = re.search(r"\b(\d{6,45})\b", s_no_query)
    if m_digits:
        return m_digits.group(1)
    return ""

def format_dynamic_text(template: str, count: int, username: str = "", target_val: str = "") -> str:
    if not target_val:
        target_val = (CACHED_CONFIG.get("target_name") or "").strip() or "HATER"
    text = (
        template.replace("{target}", target_val)
        .replace("{TARGET}", target_val)
        .replace("< HATER >", f"< {target_val} >")
        .replace("{count}", str(count))
        .replace("{rnd}", str(random.randint(100, 999)))
        .replace("{user}", username)
    )
    while "{emoji}" in text:
        text = text.replace("{emoji}", random.choice(EMOJI_POOL), 1)
    return text

# ==============================================================================
# 5 FULL-SIZE UNTRUNCATED GIANT PARAGRAPH PRESETS (~900 CHARS PER MESSAGE)
# ==============================================================================
P1_HATER_WALL_A = "\n\n".join([
    "< HATER > 𝙍𝘼𝙉𝘿𝙄𝙆𝙀 𝙂𝙐𝙇𝘼𝙈𝙊 𝙄𝙉𝙏𝙀 𝘽𝘿𝙀 𝙃𝙊𝙂𝙔𝙀 𝙆𝙄 𝘼𝙋𝙉𝙀 𝘽𝘼𝘼𝙋 𝘹𝘠𝘢𝘴𝘩 𝙋𝙍 SPAM 𝘾𝙃𝘼𝙇𝘼𝙊𝙂𝙀 ??{emoji}",
    "< HATER > 𝙂𝙐𝙇𝘼𝙈 𝙎𝘼𝙇𝙀 𝘼𝙋𝙉𝙀 𝘽𝘼𝘼𝙋 𝘹𝘠𝘢𝘴𝘩 𝙆𝙀 𝘼𝙂𝘼𝙆𝙃 𝙆𝘼𝙄𝙎𝙀 𝘽𝙊𝙇 𝙍𝙃𝙀 𝙃𝙊 ??{emoji}",
    "< HATER > 𝘼𝙐𝙆𝘼𝘼𝙏 𝙈𝙀 𝙍𝙀𝙃 𝙆𝙐𝙏𝙏𝙀 𝙆𝙀 𝘽𝘼𝘾𝙃𝙀 𝙏𝙀𝙍𝘼 𝘽𝘼𝘼𝙋 𝘹𝘠𝘢𝘴𝘩 𝙔𝘼𝙃𝘼 𝘽𝘼𝙄𝙏𝙃𝘼 𝙃𝘼𝙄 !!{emoji}",
    "< HATER > 𝙂𝙐𝙇𝘼𝙈𝙄 𝙆𝘼𝙍 𝙍𝘼𝙉𝘿𝙄𝙆𝙀 𝘽𝘼𝘾𝙃𝙀 𝘼𝙋𝙉𝙀 𝘽𝘼𝘼𝙋 𝘹𝘠𝘢𝘴𝘩 𝙎𝙀 𝙏𝘼𝙆𝙆𝘼𝙍 𝙇𝙀𝙂𝘼 𝙆𝙔𝘼 ??{emoji}",
    "< HATER > 𝙍𝘼𝙉𝘿𝙄𝙆𝙀 𝙂𝙐𝙇𝘼𝙈𝙊 𝙄𝙉𝙏𝙀 𝘽𝘿𝙀 𝙃𝙊𝙂𝙔𝙀 𝙆𝙄 𝘼𝙋𝙉𝙀 𝘽𝘼𝘼𝙋 𝘹𝘠𝘢𝘴𝘩 𝙋𝙍 SPAM 𝘾𝙃𝘼𝙇𝘼𝙊𝙂𝙀 ??{emoji}",
    "< HATER > 𝙂𝙐𝙇𝘼𝙈 𝙎𝘼𝙇𝙀 𝘼𝙋𝙉𝙀 𝘽𝘼𝘼𝙋 𝘹𝘠𝘢𝘴𝘩 𝙆𝙀 𝘼𝙂𝘼𝙆𝙃 𝙆𝘼𝙄𝙎𝙀 𝘽𝙊𝙇 𝙍𝙃𝙀 𝙃𝙊 ??{emoji}",
    "< HATER > 𝘼𝙐𝙆𝘼𝘼𝙏 𝙈𝙀 𝙍𝙀𝙃 𝙆𝙐𝙏𝙏𝙀 𝙆𝙀 𝘽𝘼𝘾𝙃𝙀 𝙏𝙀𝙍𝘼 𝘽𝘼𝘼𝙋 𝘹𝘠𝘢𝘴𝘩 𝙔𝘼𝙃𝘼 𝘽𝘼𝙄𝙏𝙃𝘼 𝙃𝘼𝙄 !!{emoji}",
    "< HATER > 𝙂𝙐𝙇𝘼𝙈𝙄 𝙆𝘼𝙍 𝙍𝘼𝙉𝘿𝙄𝙆𝙀 𝘽𝘼𝘾𝙃𝙀 𝘼𝙋𝙉𝙀 𝘽𝘼𝘼𝙋 𝘹𝘠𝘢𝘴𝘩 𝙎𝙀 𝙏𝘼𝙆𝙆𝘼𝙍 𝙇𝙀𝙂𝘼 𝙆𝙔𝘼 ??{emoji}"
])

P2_SHOE_PARA_A = "\n\n".join([
    ("🔥 【 {target} 】 𝙏𝙀𝙍𝙄 𝙈𝘼𝙆𝘼 𝘽𝙃𝙊𝙎𝘿𝘼 𝙈𝘼𝙍𝙀 𝘹𝘠𝘢𝘴𝘩 𝘽𝘼𝘼𝙋 ‹{emoji}› " * 3).strip(),
    ("⚡ 【 {target} 】 𝙆𝙄 𝙈𝘼𝘼 𝙆𝙊 𝘾𝙃𝙊𝘿𝙀 𝘹𝙔𝘢𝘴𝘩 𝘽𝘼𝘼𝙋 𝙉𝙊𝙉-𝙎𝙏𝙊𝙋 ‹{emoji}› " * 3).strip(),
    ("👑 【 {target} 】 𝙍𝘼𝙉𝘿𝙄 𝙆𝙀 𝙋𝙄𝙇𝙇𝙀 𝙅𝙃𝙐𝙆 𝙆𝙀 𝙍𝙀𝙃 𝘹𝘠𝘢𝘴𝘩 𝘽𝘼𝘼𝙋 𝙆𝙀 𝘼𝘼𝙂𝙀 ‹{emoji}› " * 3).strip(),
    ("💀 【 {target} 】 𝙏𝙀𝙍𝙄 𝙈𝘼𝙆𝘼 𝘽𝙃𝙊𝙎𝘿𝘼 𝙈𝘼𝙍𝙀 𝘹𝙔𝘢𝘴𝘩 𝘽𝘼𝘼𝙋 ‹{emoji}› " * 3).strip()
])

P3_BELT_PARA_A = "\n\n".join([
    "⛓️ ⟦ {target} ⟧ 𝙏𝙀𝙍𝙄 𝙈𝘼𝘼 𝙆𝙄 𝘾𝙃𝙐𝙏 𝙈𝙀 𝘹𝘠𝘢𝘴𝘩 𝘽𝘼𝘼𝙋 𝙆𝘼 𝙅𝙊𝙊𝙏𝘼 ‹{emoji}› 🩸 ⟦ {target} ⟧ 𝘽𝙃𝘼𝙂 𝙈𝘼𝙏 𝙍𝘼𝙉𝘿𝙄 𝙆𝙀 𝘽𝘼𝘾𝙃𝙀",
    "💣 ⟦ {target} ⟧ 𝙏𝙀𝙍𝘼 𝙋𝙊𝙊𝙍𝘼 𝙆𝙃𝘼𝙉𝘿𝘼𝘼𝙉 𝘾𝙃𝙊𝘿 𝘿𝙄𝙔𝘼 𝘹𝘠𝘢𝘴𝘩 𝙉𝙀 ‹{emoji}› 🔥 ⟦ {target} ⟧ 𝙋𝘼𝙏𝙏𝙀 𝙋𝙀 𝙉𝘼𝘾𝙃 𝙆𝙐𝙏𝙏𝙀",
    "⛓️ ⟦ {target} ⟧ 𝙏𝙀𝙍𝙄 𝙈𝘼𝘼 𝙆𝙄 𝘾𝙃𝙐𝙏 𝙈𝙀 𝘹𝘠𝘢𝘴𝘩 𝘽𝘼𝘼𝙋 𝙆𝘼 𝙅𝙊𝙊𝙏𝘼 ‹{emoji}› 🩸 ⟦ {target} ⟧ 𝘽𝙃𝘼𝙂 𝙈𝘼𝙏 𝙍𝘼𝙉𝘿𝙄 𝙆𝙀 𝘽𝘼𝘾𝙃𝙀",
    "💣 ⟦ {target} ⟧ 𝙏𝙀𝙍𝘼 𝙋𝙊𝙊𝙍𝘼 𝙆𝙃𝘼𝙉𝘿𝘼𝘼𝙉 𝘾𝙃𝙊𝘿 𝘿𝙄𝙔𝘼 𝘹𝘠𝘢𝘴𝘩 𝙉𝙀 ‹{emoji}› 🔥 ⟦ {target} ⟧ 𝙋𝘼𝙏𝙏𝙀 𝙋𝙀 𝙉𝘼𝘾𝙃 𝙆𝙐𝙏𝙏𝙀",
    "⛓️ ⟦ {target} ⟧ 𝙏𝙀𝙍𝙄 𝙈𝘼𝘼 𝙆𝙄 𝘾𝙃𝙐𝙏 𝙈𝙀 𝘹𝘠𝘢𝘴𝘩 𝘽𝘼𝘼𝙋 𝙆𝘼 𝙅𝙊𝙊𝙏𝘼 ‹{emoji}› 🩸 ⟦ {target} ⟧ 𝘽𝙃𝘼𝙂 𝙈𝘼𝙏 𝙍𝘼𝙉𝘿𝙄 𝙆𝙀 𝘽𝘼𝘾𝙃𝙀"
])

P4_TOWER_A = "\n\n".join([
    "╔════════════════════════════╗",
    *[f"║ {'{emoji}'} 【 {'{target}'} 】 𝘾𝙃𝙐𝘿𝘼 𝘽𝙔 𝘹𝙔𝘢𝘴𝘩 {'{emoji}'} ║" for _ in range(9)],
    "╚════════════════════════════╝"
])

P5_MEGA_PARA = "\n\n".join([
    "🍥 【 {target} 】 𝘾𝙃𝙐𝘿 𝙍𝙃𝘼 𝙃𝘼𝙄 𝙉𝙊𝙉-𝙎𝙏𝙊𝙋 𝘽𝙔 𝘹𝘠𝘢𝘴𝘩 𝘽𝘼𝘼𝙋 ‹{emoji}› 💀 【 {target} 】 𝙁𝘼𝙍𝘼𝙍 𝙃𝙊 𝙂𝙔𝘼 𝘿𝘼𝙍 𝙆𝙀 ‹{emoji}›",
    "< HATER > 𝙍𝘼𝙉𝘿𝙄𝙆𝙀 𝙂𝙐𝙇𝘼𝙈𝙊 𝙄𝙉𝙏𝙀 𝘽𝘿𝙀 𝙃𝙊𝙂𝙔𝙀 𝙆𝙄 𝘼𝙋𝙉𝙀 𝘽𝘼𝘼𝙋 𝘹𝘠𝘢𝘴𝘩 𝙋𝙍 SPAM 𝘾𝙃𝘼𝙇𝘼𝙊𝙂𝙀 ??{emoji}",
    "🔥 【 {target} 】 𝙏𝙀𝙍𝙄 𝙈𝘼𝙆𝘼 𝘽𝙃𝙊𝙎𝘿𝘼 𝙈𝘼𝙍𝙀 𝘹𝘠𝘢𝘴𝘩 𝘽𝘼𝘼𝙋 ‹{emoji}› ⚡ 【 {target} 】 𝙍𝙊 𝙍𝙃𝘼 𝙃𝘼𝙄 𝙆𝙊𝙉𝙀 𝙈𝙀 ‹{emoji}›",
    "< HATER > 𝙂𝙐𝙇𝘼𝙈 𝙎𝘼𝙇𝙀 𝘼𝙋𝙉𝙀 𝘽𝘼𝘼𝙋 {target} 𝙆𝙀 𝘼𝙂𝘼𝙆𝙃 𝙆𝘼𝙄𝙎𝙀 𝘽𝙊𝙇 𝙍𝙃𝙀 𝙃𝙊 ??{emoji}",
    "👑 【 {target} 】 𝙍𝘼𝙉𝘿𝙄 𝙆𝙀 𝙋𝙄𝙇𝙇𝙀 𝙅𝙃𝙐𝙆 𝙆𝙀 𝙍𝙀𝙃 𝘹𝘠𝘢𝘴𝘩 𝘽𝘼𝘼𝙋 𝙆𝙀 𝘼𝘼𝙂𝙀 ‹{emoji}› 💣 【 {target} 】 𝘾𝙃𝙐𝘿 ‹{emoji}›"
])

DEFAULT_TEXT_PRESETS = {
    "type_1": [P1_HATER_WALL_A],
    "type_2": [P2_SHOE_PARA_A],
    "type_3": [P3_BELT_PARA_A],
    "type_4": [P4_TOWER_A],
    "type_5": [P5_MEGA_PARA, P1_HATER_WALL_A, P2_SHOE_PARA_A]
}

PRESET_LABELS = {
    "type_1": "🔥 Type 1: Classic [HATER] Full Wall",
    "type_2": "👞 Type 2: Giant Shoe Raid Paragraph",
    "type_3": "⛓️ Type 3: Giant Patta & Belt Paragraph",
    "type_4": "💀 Type 4: Giant Screen-Freeze Tower",
    "type_5": "🍥 Type 5: Mega Combo Paragraph",
    "mix_all": "🌐 Mix All 5 Giant Paragraphs"
}

# ==============================================================================
# LIGHTWEIGHT RAM-BACKED STATE CACHE + 512MB TUNED SQLITE PERSISTENCE
# ==============================================================================
DB_LOCK = threading.Lock()
CACHED_CONFIG: Dict[str, str] = {}
CACHED_GCS: List[str] = []
CACHED_MESSAGES: List[str] = [P1_HATER_WALL_A]
RAM_ACCOUNTS: Dict[str, Dict] = {}
RAM_PROXIES: Dict[str, str] = {}

def get_db_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_FILE, timeout=30.0, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA cache_size=-4000;")  # Capped at 4MB max for 512MB RAM VPS
    conn.execute("PRAGMA mmap_size=0;")       # Disable mmap to save resident RAM
    return conn

def rebuild_derived_ram_cache():
    global CACHED_GCS, CACHED_MESSAGES
    try:
        raw_list = json.loads(CACHED_CONFIG.get("target_gcs", "[]"))
        cleaned = []
        for x in raw_list:
            cid = extract_clean_thread_id(str(x))
            if cid and cid not in cleaned:
                cleaned.append(cid)
        CACHED_GCS = cleaned
    except Exception:
        CACHED_GCS = []

    try:
        presets = json.loads(CACHED_CONFIG.get("text_presets", "")) or DEFAULT_TEXT_PRESETS
    except Exception:
        presets = DEFAULT_TEXT_PRESETS

    active_key = CACHED_CONFIG.get("active_preset") or "type_1"
    if active_key == "mix_all":
        combined = []
        for k in ["type_1", "type_2", "type_3", "type_4", "type_5"]:
            combined.extend(presets.get(k, []))
        CACHED_MESSAGES = combined if combined else [P1_HATER_WALL_A]
    else:
        CACHED_MESSAGES = presets.get(active_key) or [P1_HATER_WALL_A]

def init_db():
    global CACHED_CONFIG, RAM_ACCOUNTS, RAM_PROXIES
    sanitize_all_session_files()

    with DB_LOCK:
        conn = get_db_conn()
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS accounts (
                username TEXT PRIMARY KEY,
                password TEXT,
                session_id TEXT,
                proxy TEXT DEFAULT ''
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS proxies (
                proxy TEXT PRIMARY KEY,
                status TEXT DEFAULT 'UNUSED'
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS config (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        defaults = {
            "target_gcs": "[]",
            "gc_titles_map": "{}",
            "multi_gc_mode": "broadcast",
            "delay_min": "0.02",
            "delay_max": "0.05",
            "burst_lanes": "4",
            "active_preset": "mix_all",
            "loop_order": "random",
            "target_name": "",
            "text_presets": json.dumps(DEFAULT_TEXT_PRESETS),
            "gc_names": json.dumps([f"{{target}} CHUD {em}" for em in EMOJI_POOL]),
            "gc_name_mode": "smart_24h",
            "gc_turbo_delay": "10.0"
        }
        for k, v in defaults.items():
            c.execute("INSERT OR IGNORE INTO config (key, value) VALUES (?, ?)", (k, v))
        conn.commit()

        c.execute("SELECT proxy, status FROM proxies")
        raw_proxies = c.fetchall()
        c.execute("DELETE FROM proxies")
        RAM_PROXIES = {}
        for raw_p, st in raw_proxies:
            clean_p = normalize_proxy(raw_p)
            if clean_p:
                RAM_PROXIES[clean_p] = st
                c.execute("INSERT OR IGNORE INTO proxies (proxy, status) VALUES (?, ?)", (clean_p, st))

        c.execute("SELECT username, password, session_id, proxy FROM accounts")
        raw_accs = c.fetchall()
        RAM_ACCOUNTS = {}
        for u, pwd, sid, raw_p in raw_accs:
            clean_p = normalize_proxy(raw_p)
            clean_sid = clean_raw_sessionid(sid)
            if clean_p != raw_p or clean_sid != sid:
                c.execute("UPDATE accounts SET session_id = ?, proxy = ? WHERE username = ?", (clean_sid, clean_p, u))
            RAM_ACCOUNTS[u] = {"username": u, "password": pwd, "session_id": clean_sid, "proxy": clean_p}

        c.execute("SELECT key, value FROM config")
        CACHED_CONFIG = {r[0]: r[1] for r in c.fetchall()}
        conn.commit()
        conn.close()

    rebuild_derived_ram_cache()
    set_config("target_gcs", json.dumps(CACHED_GCS))

def get_config(key: str) -> str:
    return CACHED_CONFIG.get(key, "")

def set_config(key: str, value: str):
    CACHED_CONFIG[key] = value
    rebuild_derived_ram_cache()
    with DB_LOCK:
        conn = get_db_conn()
        conn.execute("REPLACE INTO config (key, value) VALUES (?, ?)", (key, value))
        conn.commit()
        conn.close()

def get_target_gcs() -> List[str]:
    return list(CACHED_GCS)

def set_target_gcs(gc_list: List[str]):
    unique_list = []
    for g in gc_list:
        g_clean = extract_clean_thread_id(str(g))
        if g_clean and g_clean not in unique_list:
            unique_list.append(g_clean)
    set_config("target_gcs", json.dumps(unique_list))

def add_target_gc(thread_id: str, title: str = "") -> List[str]:
    gcs = get_target_gcs()
    tid = extract_clean_thread_id(str(thread_id))
    if tid and tid not in gcs:
        gcs.append(tid)
        set_target_gcs(gcs)
    if tid and title:
        tmap = get_gc_titles_map()
        tmap[tid] = title
        set_config("gc_titles_map", json.dumps(tmap))
    return gcs

def remove_target_gc(thread_id: str) -> List[str]:
    gcs = [g for g in get_target_gcs() if g != str(thread_id).strip()]
    set_target_gcs(gcs)
    return gcs

def get_gc_titles_map() -> Dict[str, str]:
    raw = get_config("gc_titles_map")
    try:
        return json.loads(raw) if raw else {}
    except Exception:
        return {}

def get_active_messages_list() -> List[str]:
    return CACHED_MESSAGES if CACHED_MESSAGES else [P1_HATER_WALL_A]

def get_accounts() -> List[Dict]:
    return [dict(v) for v in RAM_ACCOUNTS.values()]

def get_account(username: str) -> Optional[Dict]:
    acc = RAM_ACCOUNTS.get(username)
    return dict(acc) if acc else None

# ==============================================================================
# SMART PROXY POOL FUNCTIONS
# ==============================================================================
def add_proxies_to_pool(proxy_list: List[str]) -> int:
    added = 0
    with DB_LOCK:
        conn = get_db_conn()
        c = conn.cursor()
        for p in proxy_list:
            norm = normalize_proxy(p)
            if norm and norm not in RAM_PROXIES:
                RAM_PROXIES[norm] = "UNUSED"
                c.execute("INSERT OR IGNORE INTO proxies (proxy, status) VALUES (?, 'UNUSED')", (norm,))
                added += 1
        conn.commit()
        conn.close()
    assign_unused_proxies_to_unproxied_accounts()
    return added

def get_proxy_counts() -> Dict[str, int]:
    res = {"UNUSED": 0, "USED": 0, "DEAD": 0}
    for st in RAM_PROXIES.values():
        res[st] = res.get(st, 0) + 1
    return res

def get_unused_proxy() -> str:
    with DB_LOCK:
        for p, st in RAM_PROXIES.items():
            if st == "UNUSED":
                RAM_PROXIES[p] = "USED"
                conn = get_db_conn()
                conn.execute("UPDATE proxies SET status = 'USED' WHERE proxy = ?", (p,))
                conn.commit()
                conn.close()
                return p
    return ""

def assign_unused_proxies_to_unproxied_accounts() -> int:
    assigned = 0
    with DB_LOCK:
        conn = get_db_conn()
        c = conn.cursor()
        for uname, acc in RAM_ACCOUNTS.items():
            if not acc.get("proxy"):
                chosen = ""
                for p, st in RAM_PROXIES.items():
                    if st == "UNUSED":
                        chosen = p
                        break
                if not chosen:
                    break
                RAM_PROXIES[chosen] = "USED"
                acc["proxy"] = chosen
                c.execute("UPDATE proxies SET status = 'USED' WHERE proxy = ?", (chosen,))
                c.execute("UPDATE accounts SET proxy = ? WHERE username = ?", (chosen, uname))
                assigned += 1
        conn.commit()
        conn.close()
    return assigned

def rotate_dead_proxy_for_account(username: str) -> str:
    with DB_LOCK:
        acc = RAM_ACCOUNTS.get(username)
        if not acc:
            return ""
        old_p = acc.get("proxy", "")
        conn = get_db_conn()
        c = conn.cursor()
        if old_p:
            RAM_PROXIES[old_p] = "DEAD"
            c.execute("UPDATE proxies SET status = 'DEAD' WHERE proxy = ?", (old_p,))

        new_proxy = ""
        for p, st in RAM_PROXIES.items():
            if st == "UNUSED":
                new_proxy = p
                break

        if new_proxy:
            RAM_PROXIES[new_proxy] = "USED"
            c.execute("UPDATE proxies SET status = 'USED' WHERE proxy = ?", (new_proxy,))

        acc["proxy"] = new_proxy
        c.execute("UPDATE accounts SET proxy = ? WHERE username = ?", (new_proxy, username))
        conn.commit()
        conn.close()
        return new_proxy

def get_dead_proxies() -> List[str]:
    return [p for p, st in RAM_PROXIES.items() if st == "DEAD"]

def delete_dead_proxies() -> int:
    with DB_LOCK:
        dead = [p for p, st in RAM_PROXIES.items() if st == "DEAD"]
        for p in dead:
            RAM_PROXIES.pop(p, None)
        conn = get_db_conn()
        conn.execute("DELETE FROM proxies WHERE status = 'DEAD'")
        conn.commit()
        conn.close()
        return len(dead)

def clear_all_proxies_from_pool() -> int:
    with DB_LOCK:
        cnt = len(RAM_PROXIES)
        RAM_PROXIES.clear()
        for acc in RAM_ACCOUNTS.values():
            acc["proxy"] = ""
        conn = get_db_conn()
        conn.execute("DELETE FROM proxies")
        conn.execute("UPDATE accounts SET proxy = ''")
        conn.commit()
        conn.close()
        return cnt

def save_account(username: str, password: str, session_id: str, proxy: str = ""):
    clean_p = normalize_proxy(proxy)
    clean_sid = clean_raw_sessionid(session_id)
    with DB_LOCK:
        RAM_ACCOUNTS[username] = {
            "username": username,
            "password": password,
            "session_id": clean_sid,
            "proxy": clean_p
        }
        conn = get_db_conn()
        conn.execute(
            "REPLACE INTO accounts (username, password, session_id, proxy) VALUES (?, ?, ?, ?)",
            (username, password, clean_sid, clean_p)
        )
        conn.commit()
        conn.close()

def delete_account(username: str):
    with DB_LOCK:
        acc = RAM_ACCOUNTS.pop(username, None)
        conn = get_db_conn()
        c = conn.cursor()
        if acc and acc.get("proxy"):
            p = acc["proxy"]
            if RAM_PROXIES.get(p) == "USED":
                RAM_PROXIES[p] = "UNUSED"
                c.execute("UPDATE proxies SET status = 'UNUSED' WHERE proxy = ?", (p,))
        c.execute("DELETE FROM accounts WHERE username = ?", (username,))
        conn.commit()
        conn.close()
    session_path = os.path.join(SESSIONS_DIR, f"{username}.json")
    if os.path.exists(session_path):
        os.remove(session_path)

# ==============================================================================
# RUNTIME TELEMETRY & TASK TRACKERS
# ==============================================================================
STATS: Dict[str, Dict] = {}
NAMER_STAT: Dict = {
    "running": False,
    "per_gc_counts": {},
    "window_start": time.time(),
    "last_title": "None",
    "status": "Idle"
}
ACTIVE_TASKS: Dict[str, asyncio.Task] = {}
NAMER_TASK: Optional[asyncio.Task] = None
CLIENT_CACHE: Dict[str, Client] = {}
WEB_SESSION_CACHE: Dict[str, requests.Session] = {}
PROXY_LOCKS: Dict[str, asyncio.Lock] = {}

MAIN_LOOP: Optional[asyncio.AbstractEventLoop] = None
BOT_INSTANCE: Optional[Bot] = None
PENDING_OTP_FUTURES: Dict[int, tuple] = {}

def update_stat(username: str, **kwargs):
    cur = STATS.setdefault(username, {"sent": 0, "errors": 0, "status": "Idle", "running": False})
    for k, v in kwargs.items():
        if k == "inc_sent":
            cur["sent"] += v
        elif k == "inc_errors":
            cur["errors"] += v
        else:
            cur[k] = v

def update_namer_stat(**kwargs):
    if time.time() - NAMER_STAT.get("window_start", 0) >= 86400.0:
        NAMER_STAT["per_gc_counts"] = {}
        NAMER_STAT["window_start"] = time.time()
    for k, v in kwargs.items():
        if k == "inc_gc":
            NAMER_STAT["per_gc_counts"][v] = NAMER_STAT["per_gc_counts"].get(v, 0) + 1
        else:
            NAMER_STAT[k] = v

# ==============================================================================
# v12 PURE HTTP + 3-STAGE LOGIN ENGINE + INTERACTIVE CHECKPOINT SOLVER
# ==============================================================================
async def _ask_otp_coro(chat_id: int, username: str, auth_type: str) -> str:
    loop = asyncio.get_running_loop()
    fut = loop.create_future()
    PENDING_OTP_FUTURES[chat_id] = (username, fut)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⏭ Skip Account", callback_data=f"skip_otp:{chat_id}")]])
    msg = await BOT_INSTANCE.send_message(
        chat_id=chat_id,
        text=(
            f"🔐 <b>VERIFICATION REQUIRED ({html.escape(auth_type)})</b>\n"
            f"👤 Account: <code>{html.escape(username)}</code>\n\n"
            f"1️⃣ <b>If you got an Email/SMS code:</b> Send the 6-digit code here.\n"
            f"2️⃣ <b>If you got 'This Was Me' on Instagram App:</b> Tap <b>Approve / This Was Me</b> on your phone, then send <code>ok</code> here!"
        ),
        reply_markup=kb,
        parse_mode="HTML"
    )
    try:
        return (await asyncio.wait_for(fut, timeout=180.0)).strip()
    except Exception:
        return ""
    finally:
        PENDING_OTP_FUTURES.pop(chat_id, None)
        try:
            await msg.delete()
        except Exception:
            pass

def request_otp_sync(chat_id: int, username: str, auth_type: str) -> str:
    if not MAIN_LOOP or not BOT_INSTANCE or not chat_id:
        return ""
    fut = asyncio.run_coroutine_threadsafe(_ask_otp_coro(chat_id, username, auth_type), MAIN_LOOP)
    return fut.result(timeout=185.0)

def optimize_client_for_hyper_speed(cl: Client):
    cl.delay_range = [0, 0]
    try:
        cl.set_device(MODERN_IG_DEVICE)
        cl.set_user_agent(MODERN_IG_USER_AGENT)
    except Exception:
        pass
    adapter = HTTPAdapter(pool_connections=HTTP_POOL_SIZE, pool_maxsize=HTTP_POOL_SIZE, max_retries=1)
    cl.private.mount("https://", adapter)
    cl.private.mount("http://", adapter)
    cl.private.headers.update({
        "Connection": "keep-alive",
        "User-Agent": MODERN_IG_USER_AGENT,
        "X-IG-App-ID": "936619743392459",
        "X-IG-Capabilities": "3brTv10=",
        "X-IG-Connection-Type": "WIFI",
    })

def is_proxy_or_network_error(err_str: str) -> bool:
    keywords = (
        "proxy", "connection", "timeout", "timed out", "max retries",
        "407", "502", "503", "504", "tunnel", "remotedisconnected",
        "connectionreset", "newconnectionerror", "socks", "eof", "ssl", "invalid character"
    )
    return any(k in err_str.lower() for k in keywords)

def fetch_ig_encryption_keys(cl: Client) -> Tuple[Optional[int], Optional[str], str]:
    headers = {
        "User-Agent": MODERN_IG_USER_AGENT,
        "X-IG-App-ID": "936619743392459",
        "X-IG-Capabilities": "3brTv10=",
        "X-IG-Connection-Type": "WIFI",
        "Accept-Language": "en-US",
    }
    for url in (
        f"https://i.instagram.com/api/v1/si/fetch_headers/?challenge_type=signup&guid={cl.uuid.replace('-', '')}",
        "https://i.instagram.com/api/v1/qe/sync/",
        "https://www.instagram.com/api/v1/web/data/shared_data/",
    ):
        try:
            r = cl.private.get(url, headers=headers, timeout=10)
            kid = r.headers.get("ig-set-password-encryption-pub-key-id") or r.headers.get("ig-set-password-encryption-web-pub-key-id")
            kpub = r.headers.get("ig-set-password-encryption-pub-key") or r.headers.get("ig-set-password-encryption-web-pub-key")
            csrf = r.cookies.get("csrftoken") or cl.token or "missing"
            if kid and kpub:
                return int(kid), kpub, csrf
            if "shared_data" in url:
                j = r.json()
                enc = j.get("encryption") or {}
                if enc.get("key_id") and enc.get("public_key"):
                    return int(enc["key_id"]), enc["public_key"], (j.get("config", {}).get("csrf_token") or csrf)
        except Exception:
            continue

    return None, None, (cl.token or "missing")

def custom_encrypt_password(cl: Client, password: str) -> Tuple[str, str]:
    timestamp = str(int(time.time()))
    pub_key_id, pub_key_b64, csrf = fetch_ig_encryption_keys(cl)
    if pub_key_id is not None and pub_key_b64:
        try:
            session_key = get_random_bytes(32)
            iv = get_random_bytes(12)
            decoded_pub = base64.b64decode(pub_key_b64.encode("utf-8"))
            recipient_key = RSA.import_key(decoded_pub)
            cipher_rsa = PKCS1_v1_5.new(recipient_key)
            rsa_encrypted = cipher_rsa.encrypt(session_key)
            cipher_aes = AES.new(session_key, AES.MODE_GCM, iv)
            cipher_aes.update(timestamp.encode("utf-8"))
            aes_encrypted, tag = cipher_aes.encrypt_and_digest(password.encode("utf-8"))
            size_buffer = struct.pack("<h", len(rsa_encrypted))
            payload = base64.b64encode(
                b"\x01"
                + struct.pack("<B", int(pub_key_id))
                + iv
                + size_buffer
                + rsa_encrypted
                + tag
                + aes_encrypted
            ).decode("utf-8")
            return f"#PWD_INSTAGRAM:4:{timestamp}:{payload}", csrf
        except Exception:
            pass

    try:
        return cl.password_encrypt(password), csrf
    except Exception:
        return f"#PWD_INSTAGRAM:0:{timestamp}:{password}", csrf

def setup_sessionid_auth(cl: Client, session_id: str):
    clean_sid = clean_raw_sessionid(session_id)
    uid = clean_sid.split(":")[0] if ":" in clean_sid and clean_sid.split(":")[0].isdigit() else ""

    auth_dict = {"ds_user_id": str(uid), "sessionid": clean_sid}
    b64_token = base64.b64encode(json.dumps(auth_dict).encode("utf-8")).decode("utf-8")
    igt_bearer = f"Bearer IGT:2:{b64_token}"

    cl.settings.pop("authorization", None)
    cl.settings["authorization_data"] = auth_dict
    cl.settings.setdefault("cookies", {})["sessionid"] = clean_sid
    if uid:
        cl.settings["cookies"]["ds_user_id"] = str(uid)

    cl.init()
    optimize_client_for_hyper_speed(cl)

    cl.authorization_data = auth_dict
    cl.private.headers.update({"Authorization": igt_bearer})
    cl.private.cookies.set("sessionid", clean_sid)
    if uid:
        cl.private.cookies.set("ds_user_id", str(uid))

def get_web_session_for_client(cl: Client) -> requests.Session:
    sid = clean_raw_sessionid(
        (cl.authorization_data or {}).get("sessionid", "")
        or cl.cookie_dict.get("sessionid", "")
        or cl.settings.get("cookies", {}).get("sessionid", "")
    )
    uid = sid.split(":")[0] if ":" in sid else ""

    # Prevent unbounded dictionary growth on 512MB RAM
    if len(WEB_SESSION_CACHE) > 40 and sid not in WEB_SESSION_CACHE:
        WEB_SESSION_CACHE.clear()

    s = WEB_SESSION_CACHE.get(sid)
    if s is None:
        s = requests.Session()
        adapter = HTTPAdapter(pool_connections=HTTP_POOL_SIZE, pool_maxsize=HTTP_POOL_SIZE, max_retries=1)
        s.mount("https://", adapter)
        s.mount("http://", adapter)
        csrf = cl.cookie_dict.get("csrftoken") or "missing"
        s.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Linux; Android 14; SM-S928B) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/128.0.0.0 Mobile Safari/537.36"
            ),
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Origin": "https://www.instagram.com",
            "Referer": "https://www.instagram.com/direct/inbox/",
            "X-IG-App-ID": "936619743392459",
            "X-ASBD-ID": "129477",
            "X-CSRFToken": csrf,
            "X-Requested-With": "XMLHttpRequest",
            "Connection": "keep-alive",
        })
        s.cookies.set("sessionid", sid, domain=".instagram.com")
        s.cookies.set("csrftoken", csrf, domain=".instagram.com")
        if uid:
            s.cookies.set("ds_user_id", uid, domain=".instagram.com")
        WEB_SESSION_CACHE[sid] = s
    s.proxies = dict(cl.private.proxies) if cl.private.proxies else {}
    return s

def login_web_ajax_with_checkpoint(
    cl: Client,
    username: str,
    password: str,
    notify_chat_id: Optional[int] = None
) -> str:
    s = requests.Session()
    if cl.private.proxies:
        s.proxies = dict(cl.private.proxies)

    s.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 14; SM-S928B) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/128.0.0.0 Mobile Safari/537.36"
        ),
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Origin": "https://www.instagram.com",
        "Referer": "https://www.instagram.com/accounts/login/",
        "X-Requested-With": "XMLHttpRequest",
        "X-IG-App-ID": "936619743392459",
        "X-ASBD-ID": "129477",
    })

    def _attempt_ajax_post() -> Tuple[requests.Response, dict]:
        try:
            s.get("https://www.instagram.com/accounts/login/", timeout=10)
        except Exception:
            pass
        csrf = s.cookies.get("csrftoken") or ""
        if not csrf:
            try:
                r_sh = s.get("https://www.instagram.com/api/v1/web/data/shared_data/", timeout=10)
                csrf = s.cookies.get("csrftoken") or r_sh.json().get("config", {}).get("csrf_token", "missing")
            except Exception:
                csrf = "missing"
        s.headers["X-CSRFToken"] = csrf
        enc_pwd, _ = custom_encrypt_password(cl, password)
        resp = s.post(
            "https://www.instagram.com/api/v1/web/accounts/login/ajax/",
            data={
                "enc_password": enc_pwd,
                "username": username,
                "queryParams": "{}",
                "optIntoOneTap": "false",
                "trustedDeviceRecords": "{}",
            },
            timeout=15
        )
        try:
            return resp, resp.json()
        except Exception:
            return resp, {}

    r, j = _attempt_ajax_post()
    sid = s.cookies.get("sessionid") or r.cookies.get("sessionid") or ""
    if sid:
        return clean_raw_sessionid(sid)

    if j.get("two_factor_required") and notify_chat_id:
        tf_id = j.get("two_factor_info", {}).get("two_factor_identifier", "")
        code = request_otp_sync(notify_chat_id, username, "2FA CODE")
        if code and tf_id:
            r2 = s.post(
                "https://www.instagram.com/api/v1/web/accounts/login/ajax/two_factor/",
                data={
                    "username": username,
                    "verificationCode": code,
                    "identifier": tf_id,
                    "queryParams": "{}"
                },
                timeout=15
            )
            sid2 = s.cookies.get("sessionid") or r2.cookies.get("sessionid") or ""
            if sid2:
                return clean_raw_sessionid(sid2)

    if (j.get("message") in ("checkpoint_required", "challenge_required") or "checkpoint_url" in j) and notify_chat_id:
        chk_path = j.get("checkpoint_url") or j.get("challenge", {}).get("url") or ""
        web_chk_url = chk_path if chk_path.startswith("http") else f"https://www.instagram.com{chk_path}"
        api_chk_url = (
            chk_path if chk_path.startswith("http")
            else f"https://www.instagram.com/api/v1{chk_path}"
        )

        try:
            s.get(web_chk_url, timeout=10)
            if s.cookies.get("csrftoken"):
                s.headers["X-CSRFToken"] = s.cookies.get("csrftoken")
            r_ch = s.post(web_chk_url, data={"choice": "1"}, timeout=10)
            if r_ch.status_code != 200:
                s.post(web_chk_url, data={"choice": "0"}, timeout=10)
            s.post(api_chk_url, data={"choice": "1"}, timeout=10)
        except Exception:
            pass

        user_reply = request_otp_sync(notify_chat_id, username, "CHECKPOINT (Email/SMS Code OR 'ok')")
        if not user_reply:
            raise RuntimeError("Checkpoint verification timed out or skipped.")

        if user_reply.lower() in ("ok", "yes", "done", "approve", "1"):
            r_retry, j_retry = _attempt_ajax_post()
            sid_retry = s.cookies.get("sessionid") or r_retry.cookies.get("sessionid") or ""
            if sid_retry:
                return clean_raw_sessionid(sid_retry)

        for target_url in (web_chk_url, api_chk_url):
            try:
                if s.cookies.get("csrftoken"):
                    s.headers["X-CSRFToken"] = s.cookies.get("csrftoken")
                r_ver = s.post(target_url, data={"security_code": user_reply}, timeout=12)
                sid_ver = s.cookies.get("sessionid") or r_ver.cookies.get("sessionid") or ""
                if sid_ver:
                    return clean_raw_sessionid(sid_ver)
            except Exception:
                pass

        r_after, _ = _attempt_ajax_post()
        sid_after = s.cookies.get("sessionid") or r_after.cookies.get("sessionid") or ""
        if sid_after:
            return clean_raw_sessionid(sid_after)

    if j.get("authenticated") is False and j.get("user") is True:
        raise ValueError(f"Incorrect password for '{username}'!")
    if j.get("authenticated") is False and j.get("user") is False:
        raise ValueError(f"Username '{username}' not found!")

    msg = j.get("message") or f"Web AJAX HTTP {r.status_code}"
    raise RuntimeError(f"Web AJAX: {msg}")

def login_mobile_v356_rsa(cl: Client, username: str, password: str, notify_chat_id: Optional[int] = None) -> str:
    enc_pwd, csrf = custom_encrypt_password(cl, password)
    payload = {
        "jazoest": "22452",
        "country_codes": '[{"country_code":"1","source":["default"]}]',
        "phone_id": cl.phone_id,
        "enc_password": enc_pwd,
        "_csrftoken": csrf,
        "username": username,
        "adid": cl.advertising_id,
        "guid": cl.uuid,
        "device_id": cl.android_device_id,
        "google_tokens": "[]",
        "login_attempt_count": "0",
    }

    headers = {
        "User-Agent": MODERN_IG_USER_AGENT,
        "X-IG-App-ID": "936619743392459",
        "X-IG-Capabilities": "3brTv10=",
        "X-IG-Connection-Type": "WIFI",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    }
    signed_data = f"signed_body=SIGNATURE.{quote_plus(json.dumps(payload))}"

    r = cl.private.post(
        "https://i.instagram.com/api/v1/accounts/login/",
        data=signed_data,
        headers=headers,
        timeout=15
    )

    try:
        j = r.json()
    except Exception:
        j = {}

    if j.get("two_factor_required") and notify_chat_id:
        tf_id = j.get("two_factor_info", {}).get("two_factor_identifier", "")
        code = request_otp_sync(notify_chat_id, username, "2FA CODE")
        if not code:
            raise RuntimeError("2FA cancelled.")
        tf_payload = {
            "verification_code": code,
            "phone_id": cl.phone_id,
            "_csrftoken": csrf,
            "two_factor_identifier": tf_id,
            "username": username,
            "trust_this_device": "1",
            "guid": cl.uuid,
            "device_id": cl.android_device_id,
            "waterfall_id": str(cl.generate_uuid()),
            "verification_method": "3",
        }
        r = cl.private.post(
            "https://i.instagram.com/api/v1/accounts/two_factor_login/",
            data=f"signed_body=SIGNATURE.{quote_plus(json.dumps(tf_payload))}",
            headers=headers,
            timeout=15
        )
        try:
            j = r.json()
        except Exception:
            j = {}

    auth_header = r.headers.get("ig-set-authorization", "")
    if auth_header and "IGT:2:" in auth_header:
        parsed = cl.parse_authorization(auth_header) or {}
        if parsed.get("sessionid"):
            return clean_raw_sessionid(parsed["sessionid"])

    sid = r.cookies.get("sessionid") or cl.private.cookies.get("sessionid") or ""
    if sid:
        return clean_raw_sessionid(sid)

    msg = j.get("message") or f"HTTP {r.status_code}"
    raise RuntimeError(f"Mobile v356: {msg}")

def login_stage3_native_instagrapi(cl: Client, username: str, password: str, notify_chat_id: Optional[int] = None) -> str:
    if notify_chat_id:
        cl.challenge_code_handler = lambda uname, choice: request_otp_sync(
            notify_chat_id, uname, f"IG CHALLENGE ({choice})"
        )
    try:
        cl.login(username, password)
    except TwoFactorRequired:
        if not notify_chat_id:
            raise
        code = request_otp_sync(notify_chat_id, username, "2FA CODE")
        if not code:
            raise RuntimeError("2FA code not provided.")
        cl.login(username, password, verification_code=code)

    sid = (
        (cl.authorization_data or {}).get("sessionid")
        or cl.cookie_dict.get("sessionid")
        or cl.settings.get("cookies", {}).get("sessionid")
        or ""
    )
    if sid:
        return clean_raw_sessionid(sid)
    raise RuntimeError("Native login did not return sessionid")

def sync_init_instagrapi(acc: Dict, notify_chat_id: Optional[int] = None, force_relogin: bool = False) -> Client:
    username = acc["username"]
    password = acc["password"]
    session_id = clean_raw_sessionid(acc.get("session_id", "")) if not force_relogin else ""
    proxy = normalize_proxy(acc.get("proxy", ""))
    session_file = os.path.join(SESSIONS_DIR, f"{username}.json")

    cl = Client()
    optimize_client_for_hyper_speed(cl)
    if proxy:
        try:
            cl.set_proxy(proxy)
        except Exception:
            proxy = ""
            cl.set_proxy("")

    if not force_relogin and os.path.exists(session_file):
        try:
            with open(session_file, "r", encoding="utf-8") as f:
                sdata = json.load(f)
            if isinstance(sdata, dict) and "authorization" in sdata:
                sdata.pop("authorization", None)
                with open(session_file, "w", encoding="utf-8") as f:
                    json.dump(sdata, f, indent=2)
            cl.load_settings(session_file)
            optimize_client_for_hyper_speed(cl)
            existing_sid = (
                (cl.authorization_data or {}).get("sessionid")
                or cl.cookie_dict.get("sessionid")
                or cl.settings.get("cookies", {}).get("sessionid")
            )
            if existing_sid and not session_id:
                session_id = clean_raw_sessionid(existing_sid)
        except Exception:
            try:
                os.remove(session_file)
            except Exception:
                pass

    if session_id:
        setup_sessionid_auth(cl, session_id)
        safe_dump_settings(cl, session_file)
        save_account(username, password, session_id, proxy)
        return cl

    if password:
        errors_log = []
        for attempt in range(2):
            if attempt == 1 and proxy:
                new_p = rotate_dead_proxy_for_account(username)
                proxy = normalize_proxy(new_p)
                cl.set_proxy(proxy if proxy else "")

            try:
                logging.info(f"[{username}] Stage-1 Web AJAX HTTP Login (Attempt {attempt + 1})...")
                web_sid = login_web_ajax_with_checkpoint(cl, username, password, notify_chat_id)
                if web_sid:
                    setup_sessionid_auth(cl, web_sid)
                    safe_dump_settings(cl, session_file)
                    save_account(username, password, web_sid, proxy)
                    return cl
            except ValueError as ve:
                raise RuntimeError(str(ve))
            except Exception as e1:
                errors_log.append(str(e1))

            try:
                logging.info(f"[{username}] Stage-2 Mobile v356 HTTP Login (Attempt {attempt + 1})...")
                mob_sid = login_mobile_v356_rsa(cl, username, password, notify_chat_id)
                if mob_sid:
                    setup_sessionid_auth(cl, mob_sid)
                    safe_dump_settings(cl, session_file)
                    save_account(username, password, mob_sid, proxy)
                    return cl
            except Exception as e2:
                errors_log.append(str(e2))

            try:
                logging.info(f"[{username}] Stage-3 Native Login (Attempt {attempt + 1})...")
                nat_sid = login_stage3_native_instagrapi(cl, username, password, notify_chat_id)
                if nat_sid:
                    setup_sessionid_auth(cl, nat_sid)
                    safe_dump_settings(cl, session_file)
                    save_account(username, password, nat_sid, proxy)
                    return cl
            except Exception as e3:
                errors_log.append(str(e3))

        raise RuntimeError(
            f"{' | '.join(errors_log[-2:])} -> Tip: Add Proxies or use '{username}|sessionid'!"
        )

    raise ValueError("Missing credentials. Provide username:password or username|sessionid.")

def get_client_own_pk(cl: Client) -> Optional[int]:
    try:
        if cl.user_id:
            return int(cl.user_id)
    except Exception:
        pass
    sid = clean_raw_sessionid(
        (cl.authorization_data or {}).get("sessionid", "")
        or cl.cookie_dict.get("sessionid", "")
        or cl.settings.get("cookies", {}).get("sessionid", "")
    )
    if ":" in sid and sid.split(":")[0].isdigit():
        return int(sid.split(":")[0])
    try:
        return int(cl.account_info().pk)
    except Exception:
        return None

def sync_resolve_user_pk(cl: Client, username: str, all_active_clients: Optional[Dict[str, Client]] = None) -> int:
    clean_u = username.replace("@", "").strip().lower()
    if all_active_clients and clean_u in all_active_clients:
        own_pk = get_client_own_pk(all_active_clients[clean_u])
        if own_pk:
            return own_pk
    try:
        return int(cl.user_info_by_username_v1(clean_u).pk)
    except Exception:
        pass
    try:
        results = cl.search_users_v1(clean_u)
        for u in results:
            if u.username.lower() == clean_u:
                return int(u.pk)
        if results:
            return int(results[0].pk)
    except Exception:
        pass
    try:
        s = get_web_session_for_client(cl)
        r = s.get(f"https://www.instagram.com/api/v1/users/web_profile_info/?username={clean_u}", timeout=10)
        pk = r.json().get("data", {}).get("user", {}).get("id")
        if pk:
            return int(pk)
    except Exception:
        pass
    return int(cl.user_id_from_username(clean_u))

def sync_follow_user(cl: Client, target_pk: int) -> bool:
    try:
        res = cl.private_request(f"friendships/create/{int(target_pk)}/", cl.with_default_data({"user_id": str(target_pk)}))
        if res.get("status") == "ok":
            return True
    except Exception:
        pass
    try:
        s = get_web_session_for_client(cl)
        r = s.post(f"https://www.instagram.com/api/v1/web/friendships/{int(target_pk)}/follow/", timeout=10)
        if r.status_code == 200 and r.json().get("status") == "ok":
            return True
    except Exception:
        pass
    try:
        return bool(cl.user_follow(int(target_pk)))
    except Exception:
        return False

def sync_accept_all_pending_requests(cl: Client) -> Dict[str, int]:
    accepted_follows, accepted_chats = 0, 0
    try:
        res = cl.private_request("friendships/pending/")
        for u in res.get("users", []):
            pk = u.get("pk") or u.get("id")
            if pk:
                try:
                    cl.private_request(f"friendships/approve/{pk}/", cl.with_default_data({"user_id": str(pk)}))
                    accepted_follows += 1
                except Exception:
                    pass
    except Exception:
        pass

    try:
        inbox = cl.private_request("direct_v2/pending_inbox/")
        for t in inbox.get("inbox", {}).get("threads", []):
            tid = t.get("thread_id")
            if tid:
                try:
                    cl.private_request(f"direct_v2/threads/{tid}/approve/", {"_uuid": cl.uuid})
                    accepted_chats += 1
                except Exception:
                    pass
    except Exception:
        pass
    return {"follows": accepted_follows, "chats": accepted_chats}

def sync_approve_gc_if_pending(cl: Client, thread_id: str):
    try:
        cl.private_request(f"direct_v2/threads/{thread_id}/approve/", {"_uuid": cl.uuid})
    except Exception:
        pass

def sync_add_users_to_gc_robust(cl: Client, thread_id: str, user_pks_map: Dict[str, int]) -> Dict[str, str]:
    results = {}
    tid_str = str(thread_id).strip()
    for uname, pk in user_pks_map.items():
        try:
            sync_follow_user(cl, int(pk))
            res = cl.private_request(
                f"direct_v2/threads/{tid_str}/add_user/",
                {"user_ids": json.dumps([int(pk)]), "_uuid": cl.uuid},
                with_signature=False
            )
            if res.get("status") == "ok":
                results[uname] = "✅ Added to GC"
            else:
                results[uname] = f"⚠️ {res.get('message', 'Invite Sent')}"
        except Exception:
            try:
                s = get_web_session_for_client(cl)
                r = s.post(
                    f"https://www.instagram.com/api/v1/direct_v2/threads/{tid_str}/add_user/",
                    data={"user_ids": json.dumps([int(pk)])},
                    timeout=12
                )
                if r.status_code == 200 and r.json().get("status") == "ok":
                    results[uname] = "✅ Added to GC (Web)"
                else:
                    results[uname] = f"⚠️ {r.json().get('message', 'Failed')[:25]}"
            except Exception as e2:
                results[uname] = f"❌ {str(e2)[:28]}"
    return results

def sync_fetch_threads_dual(cl: Client, username: str = "") -> Dict[str, str]:
    for attempt in range(2):
        tmap = {}
        try:
            res = cl.private_request("direct_v2/inbox/", params={"limit": "15", "thread_message_limit": "1"})
            for t in res.get("inbox", {}).get("threads", []):
                tid = str(t.get("thread_id") or "")
                if tid:
                    title = t.get("thread_title") or ", ".join([u.get("username", "") for u in t.get("users", [])[:3]]) or "Unnamed Chat"
                    tmap[tid] = title
            if tmap:
                return tmap
        except Exception as e_mob:
            if is_proxy_or_network_error(str(e_mob)) and attempt == 0:
                if username:
                    new_p = rotate_dead_proxy_for_account(username)
                    cl.set_proxy(normalize_proxy(new_p) if new_p else "")
                else:
                    cl.set_proxy("")
                continue

        try:
            s = get_web_session_for_client(cl)
            r = s.get(
                "https://www.instagram.com/api/v1/direct_v2/inbox/?persistentBadging=true&folder=&limit=15&thread_message_limit=1",
                timeout=12
            )
            data = r.json()
            for t in data.get("inbox", {}).get("threads", []):
                tid = str(t.get("thread_id") or "")
                if tid:
                    title = t.get("thread_title") or ", ".join([u.get("username", "") for u in t.get("users", [])[:3]]) or "Unnamed Chat"
                    tmap[tid] = title
            if tmap:
                return tmap
        except Exception as e_web:
            if is_proxy_or_network_error(str(e_web)) and attempt == 0:
                if username:
                    new_p = rotate_dead_proxy_for_account(username)
                    cl.set_proxy(normalize_proxy(new_p) if new_p else "")
                else:
                    cl.set_proxy("")
                continue

    return {}

# ==============================================================================
# PURE DIRECT HTTP FAST-PATH BROADCAST ENGINE (ZERO-OVERHEAD KEEP-ALIVE)
# ==============================================================================
def sync_send_direct_text_reliable(cl: Client, thread_id: str, text: str):
    tid_clean = extract_clean_thread_id(str(thread_id)) or str(thread_id).strip()
    if not cl.private.headers.get("Authorization") and cl.authorization:
        cl.private.headers["Authorization"] = cl.authorization

    token = f"68{random.randint(10000000000000000, 99999999999999999)}"
    data = {
        "action": "send_item",
        "is_shh_mode": "0",
        "send_attribution": "direct_thread",
        "client_context": token,
        "text": text,
        "device_id": cl.android_device_id,
        "mutation_token": token,
        "_uuid": cl.uuid,
        "offline_threading_id": token,
        "thread_ids": f"[{tid_clean}]" if tid_clean.isdigit() else json.dumps([tid_clean])
    }

    mob_err_ref = None
    try:
        r_mob = cl.private.post(
            "https://i.instagram.com/api/v1/direct_v2/threads/broadcast/text/",
            data=data,
            timeout=10
        )
        if r_mob.status_code == 200:
            return
        body_mob = r_mob.text.lower()
        if "feedback_required" in body_mob or "spam" in body_mob:
            raise FeedbackRequired("Action Blocked (feedback_required)")
        if r_mob.status_code == 429 or "please wait" in body_mob:
            raise PleaseWaitFewMinutes("Rate limited (HTTP 429)")
        if r_mob.status_code in (401, 403) or "login_required" in body_mob:
            mob_err_ref = LoginRequired("login_required")
        elif "challenge_required" in body_mob or "checkpoint_required" in body_mob:
            mob_err_ref = ChallengeRequired("checkpoint_required")
        else:
            mob_err_ref = RuntimeError(f"Mobile HTTP {r_mob.status_code}")
    except (FeedbackRequired, PleaseWaitFewMinutes) as rate_or_block_err:
        raise rate_or_block_err
    except Exception as e_mob:
        if is_proxy_or_network_error(str(e_mob)):
            raise e_mob
        mob_err_ref = e_mob

    s = get_web_session_for_client(cl)
    if s.headers.get("X-CSRFToken") == "missing":
        try:
            s.get("https://www.instagram.com/direct/inbox/", timeout=8)
            csrf = s.cookies.get("csrftoken") or "missing"
            s.headers["X-CSRFToken"] = csrf
        except Exception:
            pass

    web_data = {
        "action": "send_item",
        "client_context": token,
        "mutation_token": token,
        "offline_threading_id": token,
        "text": text,
        "thread_ids": f"[{tid_clean}]" if tid_clean.isdigit() else json.dumps([tid_clean]),
    }
    r = s.post(
        "https://www.instagram.com/api/v1/direct_v2/threads/broadcast/text/",
        data=web_data,
        timeout=10
    )
    if r.status_code == 200:
        try:
            if r.json().get("status") == "ok":
                return
        except Exception:
            pass

    body_lower = r.text.lower()
    if r.status_code in (401, 403) or "login_required" in body_lower:
        raise LoginRequired("login_required")
    if "checkpoint_required" in body_lower or "challenge_required" in body_lower:
        raise ChallengeRequired("checkpoint_required")
    if "feedback_required" in body_lower or "spam" in body_lower:
        raise FeedbackRequired("Action Blocked (feedback_required)")
    if r.status_code == 429 or "please wait" in body_lower:
        raise PleaseWaitFewMinutes("Rate limited (HTTP 429)")

    if mob_err_ref:
        raise mob_err_ref
    raise RuntimeError(f"HTTP {r.status_code}: {r.text[:80]}")

def sync_change_gc_title(cl: Client, thread_id: str, new_title: str) -> bool:
    tid_clean = extract_clean_thread_id(str(thread_id)) or str(thread_id).strip()
    try:
        res = cl.private_request(
            f"direct_v2/threads/{tid_clean}/update_title/",
            {"title": new_title, "_uuid": cl.uuid},
            with_signature=False
        )
        if res.get("status") == "ok":
            return True
    except Exception:
        pass

    s = get_web_session_for_client(cl)
    r = s.post(
        f"https://www.instagram.com/api/v1/direct_v2/threads/{tid_clean}/update_title/",
        data={"title": new_title},
        timeout=10
    )
    return r.status_code == 200 and r.json().get("status") == "ok"

# ==============================================================================
# HYPER-BURST WORKER WITH SAFE CIRCUIT-BREAKER & AUTO RE-AUTH
# ==============================================================================
def pick_next_message(step_idx: int, sent_count: int, username: str) -> str:
    order_mode = CACHED_CONFIG.get("loop_order") or "random"
    msgs = get_active_messages_list()
    raw_template = msgs[step_idx % len(msgs)] if order_mode == "sequential" else random.choice(msgs)
    return format_dynamic_text(raw_template, sent_count + 1, username)

async def fire_worker_api(acc: Dict):
    username = acc["username"]
    if not acc.get("proxy"):
        new_p = get_unused_proxy()
        if new_p:
            acc["proxy"] = new_p
            await asyncio.to_thread(save_account, username, acc["password"], acc["session_id"], new_p)

    breaker_lock = PROXY_LOCKS.setdefault(username, asyncio.Lock())
    update_stat(username, status="Connecting HTTP Engine...", running=True)

    try:
        if username not in CLIENT_CACHE:
            cl = await asyncio.to_thread(sync_init_instagrapi, acc, ADMIN_IDS[0] if ADMIN_IDS else None)
            CLIENT_CACHE[username] = cl
        else:
            cl = CLIENT_CACHE[username]
            sid = acc.get("session_id") or (cl.authorization_data or {}).get("sessionid") or cl.cookie_dict.get("sessionid")
            if sid:
                await asyncio.to_thread(setup_sessionid_auth, cl, sid)
            else:
                optimize_client_for_hyper_speed(cl)

        approved_threads: Set[str] = set()
        cooldown_event = asyncio.Event()
        cooldown_event.set()
        fatal_stop = [False]
        consecutive_fails = [0]
        step_counter = [0]

        async def _single_burst_lane(lane_id: int):
            nonlocal cl
            gc_rr_idx = lane_id
            while not fatal_stop[0]:
                await cooldown_event.wait()
                if fatal_stop[0]:
                    return

                target_gcs = get_target_gcs()
                if not target_gcs:
                    if lane_id == 0:
                        update_stat(username, status="⚠️ No Valid Numeric GC Locked!")
                    await asyncio.sleep(1.5)
                    continue

                d_min = float(CACHED_CONFIG.get("delay_min") or 0.02)
                d_max = float(CACHED_CONFIG.get("delay_max") or 0.05)
                multi_mode = CACHED_CONFIG.get("multi_gc_mode") or "broadcast"
                lanes_cnt = int(CACHED_CONFIG.get("burst_lanes") or 4)

                active_targets = [target_gcs[gc_rr_idx % len(target_gcs)]] if multi_mode == "round_robin" else target_gcs
                if multi_mode == "round_robin":
                    gc_rr_idx += 1

                for tid in active_targets:
                    await cooldown_event.wait()
                    if fatal_stop[0]:
                        return

                    if tid not in approved_threads:
                        approved_threads.add(tid)
                        await asyncio.to_thread(sync_approve_gc_if_pending, cl, tid)

                    step_counter[0] += 1
                    cur_sent = STATS.get(username, {}).get("sent", 0)
                    msg = pick_next_message(step_counter[0], cur_sent, username)

                    try:
                        await asyncio.to_thread(sync_send_direct_text_reliable, cl, tid, msg)
                        consecutive_fails[0] = 0
                        update_stat(
                            username,
                            inc_sent=1,
                            status=f"⚡ HTTP Firing ({lanes_cnt}x Lanes)"
                        )
                    except (LoginRequired, ChallengeRequired) as auth_err:
                        if not breaker_lock.locked():
                            async with breaker_lock:
                                cooldown_event.clear()
                                if acc.get("password"):
                                    update_stat(username, inc_errors=1, status="🔄 Session Expired! Auto Re-Logging...")
                                    try:
                                        cl = await asyncio.to_thread(
                                            sync_init_instagrapi,
                                            acc,
                                            ADMIN_IDS[0] if ADMIN_IDS else None,
                                            True
                                        )
                                        CLIENT_CACHE[username] = cl
                                        update_stat(username, status="✅ Re-Authed! Resuming...")
                                        cooldown_event.set()
                                        break
                                    except Exception as re_err:
                                        fatal_stop[0] = True
                                        CLIENT_CACHE.pop(username, None)
                                        update_stat(
                                            username,
                                            status=f"🔐 Auth Dead ({str(re_err)[:20]})",
                                            running=False
                                        )
                                        cooldown_event.set()
                                        return
                                else:
                                    fatal_stop[0] = True
                                    CLIENT_CACHE.pop(username, None)
                                    update_stat(
                                        username,
                                        inc_errors=1,
                                        status=f"🔐 Session Expired ({str(auth_err)[:16]})",
                                        running=False
                                    )
                                    cooldown_event.set()
                                    return
                        break
                    except FeedbackRequired:
                        if not breaker_lock.locked():
                            async with breaker_lock:
                                cooldown_event.clear()
                                consecutive_fails[0] += 1
                                new_p = await asyncio.to_thread(rotate_dead_proxy_for_account, username)
                                if new_p:
                                    acc["proxy"] = new_p
                                    cl.set_proxy(normalize_proxy(new_p))
                                    optimize_client_for_hyper_speed(cl)
                                if consecutive_fails[0] >= 3:
                                    fatal_stop[0] = True
                                    update_stat(
                                        username,
                                        inc_errors=1,
                                        status="🚫 IG Action Blocked (2.6k Cap Hit)",
                                        running=False
                                    )
                                    cooldown_event.set()
                                    return
                                for rem in range(45, 0, -5):
                                    update_stat(username, status=f"🚫 Action Block Cool {rem}s...")
                                    await asyncio.sleep(5.0)
                                update_stat(username, inc_errors=1, status="⚡ Retrying after Action Block...")
                                cooldown_event.set()
                        break
                    except Exception as e:
                        if not breaker_lock.locked():
                            async with breaker_lock:
                                cooldown_event.clear()
                                consecutive_fails[0] += 1
                                err_raw = str(e)
                                err_str = err_raw.lower()
                                short_err = err_raw[:24]
                                await asyncio.sleep(0.3)

                                new_p = await asyncio.to_thread(rotate_dead_proxy_for_account, username)
                                if new_p:
                                    acc["proxy"] = new_p
                                    cl.set_proxy(normalize_proxy(new_p))
                                    optimize_client_for_hyper_speed(cl)
                                    update_stat(username, inc_errors=1, status=f"🔄 Proxy Rotated [{short_err}]")
                                    await asyncio.sleep(2.0)
                                elif is_proxy_or_network_error(err_str):
                                    acc["proxy"] = ""
                                    cl.set_proxy("")
                                    optimize_client_for_hyper_speed(cl)
                                    update_stat(username, inc_errors=1, status="⚡ Switched to Direct (No Proxy)")
                                    await asyncio.sleep(1.5)
                                else:
                                    if consecutive_fails[0] >= 8:
                                        fatal_stop[0] = True
                                        update_stat(
                                            username,
                                            inc_errors=1,
                                            status=f"🛑 Stopped (8x Fail: {short_err})",
                                            running=False
                                        )
                                        cooldown_event.set()
                                        return
                                    wait_secs = 25 if isinstance(e, PleaseWaitFewMinutes) else 15
                                    optimize_client_for_hyper_speed(cl)
                                    for rem in range(wait_secs, 0, -5):
                                        update_stat(username, status=f"⏳ Wait {rem}s [{short_err}]")
                                        await asyncio.sleep(5.0)
                                    update_stat(username, inc_errors=1, status=f"⚡ Retry #{consecutive_fails[0]} [{short_err}]")

                                cooldown_event.set()
                        break

                await asyncio.sleep(random.uniform(d_min, d_max))

        # Capped at max 16 lanes per account on 512MB RAM VPS
        lanes_count = max(1, min(16, int(CACHED_CONFIG.get("burst_lanes") or 4)))
        lane_tasks = []
        for i in range(lanes_count):
            lane_tasks.append(asyncio.create_task(_single_burst_lane(i)))
            await asyncio.sleep(0.025)
        await asyncio.gather(*lane_tasks)

    except asyncio.CancelledError:
        update_stat(username, status="🛑 Stopped", running=False)
    except Exception as e:
        update_stat(username, inc_errors=1, status=f"❌ Err: {str(e)[:22]}", running=False)

async def gc_name_changer_worker():
    update_namer_stat(running=True, status="🔥 Active (Multi-GC Namer)")
    acc_idx = 0
    title_idx = 0
    try:
        while True:
            target_gcs = get_target_gcs()
            accounts = get_accounts()
            if not accounts or not target_gcs:
                update_namer_stat(status="⚠️ Waiting for Accs/GCs")
                await asyncio.sleep(5.0)
                continue

            per_gc_counts = NAMER_STAT.get("per_gc_counts", {})
            eligible_gcs = [tid for tid in target_gcs if per_gc_counts.get(tid, 0) < DAILY_GC_NAME_LIMIT]
            if not eligible_gcs:
                await asyncio.sleep(60)
                continue

            for tid in eligible_gcs:
                acc = accounts[acc_idx % len(accounts)]
                acc_idx += 1
                username = acc["username"]

                cur_gc_count = NAMER_STAT.get("per_gc_counts", {}).get(tid, 0)
                raw_names = json.loads(CACHED_CONFIG.get("gc_names") or '["{target} CHUD {emoji}"]')
                raw_title = raw_names[title_idx % len(raw_names)]
                title_idx += 1
                new_title = format_dynamic_text(raw_title, cur_gc_count + 1, username)[:75]

                try:
                    cl = CLIENT_CACHE.get(username) or await asyncio.to_thread(sync_init_instagrapi, acc, ADMIN_IDS[0] if ADMIN_IDS else None)
                    CLIENT_CACHE[username] = cl
                    await asyncio.to_thread(sync_change_gc_title, cl, tid, new_title)
                    update_namer_stat(inc_gc=tid, last_title=new_title, status=f"🔥 {username} -> ({cur_gc_count + 1}/500)")
                except Exception:
                    pass
                await asyncio.sleep(1.5)

            mode = CACHED_CONFIG.get("gc_name_mode") or "smart_24h"
            if mode == "smart_24h":
                sleep_time = random.uniform(SMART_24H_INTERVAL - 8.0, SMART_24H_INTERVAL + 8.0)
            else:
                turbo_d = max(0.5, float(CACHED_CONFIG.get("gc_turbo_delay") or 10.0))
                sleep_time = random.uniform(turbo_d, turbo_d + 1.5)
            await asyncio.sleep(sleep_time)
    except asyncio.CancelledError:
        update_namer_stat(running=False, status="🛑 Stopped")

def dispatch_start_account(username: str) -> bool:
    if username in ACTIVE_TASKS and not ACTIVE_TASKS[username].done():
        return False
    acc = get_account(username)
    if not acc:
        return False
    ACTIVE_TASKS[username] = asyncio.create_task(fire_worker_api(acc))
    return True

def dispatch_stop_account(username: str):
    t = ACTIVE_TASKS.get(username)
    if t and not t.done():
        t.cancel()

def dispatch_start_namer():
    global NAMER_TASK
    if NAMER_TASK and not NAMER_TASK.done():
        return
    NAMER_TASK = asyncio.create_task(gc_name_changer_worker())

def dispatch_stop_namer():
    global NAMER_TASK
    if NAMER_TASK and not NAMER_TASK.done():
        NAMER_TASK.cancel()

# ==============================================================================
# BUILT-IN 512MB RAM HTTP WEB CONTROL PANEL (http://VPS_IP:8080)
# ==============================================================================
def render_http_web_dashboard() -> str:
    accounts = get_accounts()
    target_gcs = get_target_gcs()
    p_counts = get_proxy_counts()
    t_name = html.escape(get_config("target_name") or "Not Set")
    lanes = html.escape(get_config("burst_lanes") or "4")
    d_min = html.escape(get_config("delay_min") or "0.02")
    d_max = html.escape(get_config("delay_max") or "0.05")
    active_preset = get_config("active_preset") or "mix_all"

    total_sent = sum(STATS.get(a["username"], {}).get("sent", 0) for a in accounts)
    total_err = sum(STATS.get(a["username"], {}).get("errors", 0) for a in accounts)
    active_count = sum(1 for a in accounts if STATS.get(a["username"], {}).get("running", False))

    acc_rows = ""
    for a in accounts:
        u = html.escape(a["username"])
        p_short = html.escape(a["proxy"].split("@")[-1]) if a["proxy"] else "Direct"
        st = STATS.get(a["username"], {"sent": 0, "errors": 0, "status": "Idle", "running": False})
        badge = "🟢 RUNNING" if st.get("running") else "⚪ IDLE"
        acc_rows += f"""
        <tr>
            <td><b>{u}</b></td>
            <td><code>{p_short}</code></td>
            <td>{badge} — <code>{html.escape(str(st.get('status')))}</code></td>
            <td><b>{st['sent']}</b></td>
            <td>{st['errors']}</td>
            <td>
                <form method="POST" action="/api/toggle_acc" style="display:inline;">
                    <input type="hidden" name="username" value="{u}">
                    <button class="btn-sm" type="submit">{'🛑 Stop' if st.get('running') else '🔥 Fire'}</button>
                </form>
                <form method="POST" action="/api/del_acc" style="display:inline;">
                    <input type="hidden" name="username" value="{u}">
                    <button class="btn-sm btn-danger" type="submit">🗑</button>
                </form>
            </td>
        </tr>
        """

    gc_badges = " ".join([f"<span class='tag'>{html.escape(g)}</span>" for g in target_gcs]) or "<i>None Locked</i>"

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>⚡ IG 512MB RAM HTTP PANEL - @miserablechild (Yash)</title>
    <meta http-equiv="refresh" content="5">
    <style>
        body {{ background:#0b0e14; color:#e6edf3; font-family:monospace; margin:0; padding:16px; }}
        .container {{ max-width:1150px; margin:auto; }}
        .card {{ background:#161b22; border:1px solid #30363d; border-radius:8px; padding:14px; margin-bottom:14px; }}
        h1, h2, h3 {{ margin-top:0; color:#58a6ff; }}
        .grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(250px, 1fr)); gap:12px; }}
        .stat {{ font-size:19px; font-weight:bold; color:#3fb950; }}
        button {{ background:#238636; color:#fff; border:none; padding:9px 14px; border-radius:6px; cursor:pointer; font-weight:bold; }}
        button:hover {{ opacity:0.9; }}
        .btn-danger {{ background:#da3633; }}
        .btn-warn {{ background:#9e6a03; }}
        .btn-sm {{ padding:5px 10px; font-size:12px; }}
        input, textarea, select {{ background:#0d1117; color:#fff; border:1px solid #30363d; padding:8px; border-radius:4px; width:100%; box-sizing:border-box; margin-bottom:8px; }}
        table {{ width:100%; border-collapse:collapse; }}
        th, td {{ border-bottom:1px solid #30363d; padding:8px; text-align:left; }}
        .tag {{ background:#1f6feb; padding:3px 8px; border-radius:4px; margin-right:5px; display:inline-block; }}
    </style>
</head>
<body>
<div class="container">
    <div class="card">
        <h1>⚡ IG HYPER-BURST 512MB RAM HTTP WEB PANEL (v12) ⚡</h1>
        <p>Engineered for <b>@miserablechild (Yash)</b> | 512MB RAM Guard Active (128KB Stack + Auto-GC) | Pure HTTP Engine</p>
        <div class="grid">
            <div>🚀 Active Workers: <span class="stat">{active_count} / {len(accounts)}</span></div>
            <div>📨 Total Sent: <span class="stat">{total_sent}</span></div>
            <div>⚠️ Total Errors: <span class="stat" style="color:#f85149;">{total_err}</span></div>
            <div>🌐 Proxies: 🟢 {p_counts['UNUSED']} | 🔵 {p_counts['USED']} | 🔴 {p_counts['DEAD']}</div>
        </div>
        <hr style="border-color:#30363d; margin:12px 0;">
        <form method="POST" action="/api/fire_all" style="display:inline;"><button type="submit">🔥 FIRE ALL ACCOUNTS</button></form>
        <form method="POST" action="/api/stop_all" style="display:inline;"><button class="btn-danger" type="submit">🛑 STOP ALL</button></form>
        <form method="POST" action="/api/reset_stats" style="display:inline;"><button class="btn-warn" type="submit">🧹 RESET COUNTERS</button></form>
        <form method="POST" action="/api/toggle_namer" style="display:inline;"><button type="submit">🏷 Toggle GC Namer ({'ON' if NAMER_STAT.get('running') else 'OFF'})</button></form>
    </div>

    <div class="grid">
        <div class="card">
            <h3>🎯 Target & GC Configuration</h3>
            <p>Current Target: <b>{t_name}</b></p>
            <form method="POST" action="/api/set_target">
                <input type="text" name="target_name" placeholder="Victim / Target Name (e.g. HATER)" value="{t_name}">
                <button type="submit">Save Target Name</button>
            </form>
            <hr style="border-color:#30363d;">
            <p>Locked GCs: {gc_badges}</p>
            <form method="POST" action="/api/add_gc">
                <input type="text" name="gc_id" placeholder="Numeric GC Thread ID or /direct/t/... URL">
                <button type="submit">Lock GC ID</button>
            </form>
            <form method="POST" action="/api/clear_gcs" style="margin-top:6px;">
                <button class="btn-danger btn-sm" type="submit">Clear All Locked GCs</button>
            </form>
        </div>

        <div class="card">
            <h3>⚡ 512MB Safe Burst Speed & Preset</h3>
            <form method="POST" action="/api/set_speed">
                <label>Burst Lanes (1x to 16x for 512MB RAM):</label>
                <input type="number" name="lanes" value="{lanes}" min="1" max="16">
                <label>Min / Max Delay (seconds):</label>
                <input type="text" name="delays" value="{d_min} {d_max}">
                <label>Text Preset:</label>
                <select name="preset">
                    <option value="mix_all" {'selected' if active_preset=='mix_all' else ''}>🌐 Mix All 5 Giant Paragraphs</option>
                    <option value="type_1" {'selected' if active_preset=='type_1' else ''}>🔥 Type 1: Classic HATER Wall</option>
                    <option value="type_2" {'selected' if active_preset=='type_2' else ''}>👞 Type 2: Giant Shoe Raid</option>
                    <option value="type_3" {'selected' if active_preset=='type_3' else ''}>⛓️ Type 3: Giant Patta & Belt</option>
                    <option value="type_4" {'selected' if active_preset=='type_4' else ''}>💀 Type 4: Screen-Freeze Tower</option>
                    <option value="type_5" {'selected' if active_preset=='type_5' else ''}>🍥 Type 5: Mega Combo</option>
                </select>
                <button type="submit">Update Burst Config</button>
            </form>
        </div>

        <div class="card">
            <h3>➕ Add Accounts & Proxies</h3>
            <form method="POST" action="/api/add_acc">
                <textarea name="accounts" rows="3" placeholder="username|sessionid OR username:password (1 per line)"></textarea>
                <button type="submit">Import Accounts</button>
            </form>
            <hr style="border-color:#30363d;">
            <form method="POST" action="/api/add_proxies">
                <textarea name="proxies" rows="2" placeholder="ip:port:user:pass (1 per line)"></textarea>
                <button type="submit">Add Proxies to Pool</button>
            </form>
        </div>
    </div>

    <div class="card">
        <h3>👥 Hosted Accounts Live Telemetry ({len(accounts)} Total)</h3>
        <table>
            <thead>
                <tr><th>Account</th><th>Proxy</th><th>Status</th><th>Sent</th><th>Err</th><th>Actions</th></tr>
            </thead>
            <tbody>
                {acc_rows or '<tr><td colspan="6">No accounts added yet.</td></tr>'}
            </tbody>
        </table>
    </div>
</div>
</body>
</html>"""

async def handle_http_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    try:
        req_data = await asyncio.wait_for(reader.read(32768), timeout=5.0)
        if not req_data:
            writer.close()
            return
        text = req_data.decode("utf-8", errors="ignore")
        header_part, _, body_part = text.partition("\r\n\r\n")
        first_line = header_part.splitlines()[0] if header_part else "GET / HTTP/1.1"
        parts = first_line.split(" ")
        method = parts[0] if len(parts) > 0 else "GET"
        path = parts[1] if len(parts) > 1 else "/"

        if method == "POST":
            form = {k: v[0] for k, v in parse_qs(body_part).items()}
            if path == "/api/fire_all":
                await asyncio.to_thread(assign_unused_proxies_to_unproxied_accounts)
                for acc in get_accounts():
                    dispatch_start_account(acc["username"])
            elif path == "/api/stop_all":
                for u in list(ACTIVE_TASKS.keys()):
                    dispatch_stop_account(u)
                dispatch_stop_namer()
            elif path == "/api/reset_stats":
                for u in STATS:
                    STATS[u]["sent"] = 0
                    STATS[u]["errors"] = 0
            elif path == "/api/toggle_namer":
                if NAMER_STAT.get("running"):
                    dispatch_stop_namer()
                else:
                    dispatch_start_namer()
            elif path == "/api/set_target":
                val = form.get("target_name", "").strip()
                if val:
                    await asyncio.to_thread(set_config, "target_name", val)
            elif path == "/api/add_gc":
                tid = extract_clean_thread_id(form.get("gc_id", ""))
                if tid:
                    await asyncio.to_thread(add_target_gc, tid)
            elif path == "/api/clear_gcs":
                await asyncio.to_thread(set_target_gcs, [])
            elif path == "/api/set_speed":
                lanes = str(max(1, min(16, int(form.get("lanes", "4")))))
                await asyncio.to_thread(set_config, "burst_lanes", lanes)
                d_parts = form.get("delays", "0.02 0.05").split()
                if d_parts:
                    d_min = max(0.005, float(d_parts[0]))
                    d_max = max(d_min, float(d_parts[1]) if len(d_parts) > 1 else d_min + 0.02)
                    await asyncio.to_thread(set_config, "delay_min", str(d_min))
                    await asyncio.to_thread(set_config, "delay_max", str(d_max))
                preset = form.get("preset", "mix_all")
                await asyncio.to_thread(set_config, "active_preset", preset)
            elif path == "/api/add_proxies":
                lines = [l.strip() for l in form.get("proxies", "").splitlines() if l.strip()]
                if lines:
                    await asyncio.to_thread(add_proxies_to_pool, lines)
            elif path == "/api/add_acc":
                lines = [l.strip() for l in form.get("accounts", "").splitlines() if l.strip()]
                if lines:
                    asyncio.create_task(_background_account_importer(ADMIN_IDS[0] if ADMIN_IDS else 0, lines))
            elif path == "/api/toggle_acc":
                uname = form.get("username", "").strip()
                if uname:
                    if STATS.get(uname, {}).get("running"):
                        dispatch_stop_account(uname)
                    else:
                        dispatch_start_account(uname)
            elif path == "/api/del_acc":
                uname = form.get("username", "").strip()
                if uname:
                    dispatch_stop_account(uname)
                    CLIENT_CACHE.pop(uname, None)
                    await asyncio.to_thread(delete_account, uname)
                    STATS.pop(uname, None)

            resp = "HTTP/1.1 303 See Other\r\nLocation: /\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
            writer.write(resp.encode("utf-8"))
            await writer.drain()
            writer.close()
            return

        html_body = render_http_web_dashboard().encode("utf-8")
        headers = (
            "HTTP/1.1 200 OK\r\n"
            "Content-Type: text/html; charset=utf-8\r\n"
            f"Content-Length: {len(html_body)}\r\n"
            "Connection: close\r\n\r\n"
        ).encode("utf-8")
        writer.write(headers + html_body)
        await writer.drain()
    except Exception:
        pass
    finally:
        try:
            writer.close()
        except Exception:
            pass

# ==============================================================================
# TELEGRAM BOT UI (FULL ORIGINAL CONTROLS + 512MB RAM GUARD)
# ==============================================================================
class PanelStates(StatesGroup):
    waiting_for_account = State()
    waiting_for_gcs = State()
    waiting_for_preset_texts = State()
    waiting_for_delays = State()
    waiting_for_proxies = State()
    waiting_for_gc_names = State()
    waiting_for_gc_turbo_delay = State()
    waiting_for_target_name = State()
    waiting_for_add_users = State()
    waiting_for_follow_users = State()

router = Router()

def is_admin(user_id: int) -> bool:
    if user_id in ADMIN_IDS:
        return True
    if ADMIN_IDS == [123456789] or not ADMIN_IDS:
        ADMIN_IDS.clear()
        ADMIN_IDS.append(user_id)
        logging.info(f"✅ Auto-registered Telegram Admin ID: {user_id}")
        return True
    return False

async def safe_edit_or_send(message_obj: Message, text: str, reply_markup: InlineKeyboardMarkup):
    try:
        await message_obj.edit_text(text, reply_markup=reply_markup, parse_mode="HTML")
    except Exception as e:
        if "message is not modified" not in str(e).lower():
            try:
                await message_obj.answer(text, reply_markup=reply_markup, parse_mode="HTML")
            except Exception:
                pass

def main_menu_kb() -> InlineKeyboardMarkup:
    accounts = get_accounts()
    running = sum(1 for a in accounts if STATS.get(a["username"], {}).get("running", False))
    target_gcs = get_target_gcs()
    p_counts = get_proxy_counts()
    namer_running = NAMER_STAT.get("running", False)
    total_renames = sum(NAMER_STAT.get("per_gc_counts", {}).values())

    active_preset = get_config("active_preset") or "mix_all"
    preset_short = PRESET_LABELS.get(active_preset, active_preset).split(":")[0]
    lanes = get_config("burst_lanes") or "4"
    d_min = get_config("delay_min") or "0.02"
    d_max = get_config("delay_max") or "0.05"
    t_name = get_config("target_name").strip() or "⚠️ Not Set"

    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text=f"🔥 FIRE ALL ({len(accounts)} Accs)", callback_data="fire_all"),
            InlineKeyboardButton(text=f"🛑 STOP ALL ({running} Active)", callback_data="stop_all")
        ],
        [
            InlineKeyboardButton(text=f"🎯 Target GCs ({len(target_gcs)} Locked)", callback_data="manage_gcs_menu"),
            InlineKeyboardButton(text=f"🎯 Target: {t_name[:14]}", callback_data="set_target_name")
        ],
        [
            InlineKeyboardButton(text="👥 Add Users to GC", callback_data="prompt_add_users"),
            InlineKeyboardButton(text="🤝 Follow & Accept Manager", callback_data="follow_manager_menu")
        ],
        [
            InlineKeyboardButton(
                text=f"🌐 Proxies (🟢{p_counts['UNUSED']} 🔵{p_counts['USED']} 🔴{p_counts['DEAD']})",
                callback_data="proxy_manager_menu"
            ),
            InlineKeyboardButton(
                text=f"🏷 Namer: {'🟢 ON' if namer_running else '🔴 OFF'} ({total_renames})",
                callback_data="gc_namer_menu"
            )
        ],
        [
            InlineKeyboardButton(text=f"📚 Texts: {preset_short}", callback_data="text_types_menu"),
            InlineKeyboardButton(text=f"⚡ Burst: {lanes}x | {d_min}-{d_max}s", callback_data="speed_menu")
        ],
        [
            InlineKeyboardButton(text="➕ Add IG Accs (512MB HTTP)", callback_data="add_acc"),
            InlineKeyboardButton(text=f"👥 Manage Accs ({len(accounts)})", callback_data="list_accs:0")
        ],
        [
            InlineKeyboardButton(text="📊 Refresh Dashboard", callback_data="dashboard"),
            InlineKeyboardButton(text="🧹 Reset Counters", callback_data="reset_stats")
        ]
    ])

def get_dashboard_text() -> str:
    accounts = get_accounts()
    target_gcs = get_target_gcs()
    tmap = get_gc_titles_map()
    raw_t_name = get_config("target_name").strip()
    t_name = f"<code>{html.escape(raw_t_name)}</code>" if raw_t_name else "<i>⚠️ Not Set</i>"
    p_counts = get_proxy_counts()

    active_preset = get_config("active_preset") or "mix_all"
    preset_name = html.escape(PRESET_LABELS.get(active_preset, active_preset))
    lanes = get_config("burst_lanes") or "4"

    total_sent = sum(STATS.get(a["username"], {}).get("sent", 0) for a in accounts)
    total_err = sum(STATS.get(a["username"], {}).get("errors", 0) for a in accounts)
    active_count = sum(1 for a in accounts if STATS.get(a["username"], {}).get("running", False))

    if not target_gcs:
        gc_summary = "<i>None Set ⚠️ (Click Target GCs -> Fetch GCs)</i>"
    else:
        gc_badges = [f"<code>{html.escape(tmap.get(g, g[-6:]))}</code>" for g in target_gcs[:3]]
        gc_summary = f"<b>{len(target_gcs)} GCs</b> ({', '.join(gc_badges)})"

    lines = [
        "⚡ <b>IG 512MB RAM HTTP WEB + TG VPS PANEL (v12)</b> ⚡",
        f"<i>Engineered for @miserablechild (Yash) | {lanes}x HTTP Burst | Web Panel :{HTTP_PANEL_PORT}</i>\n",
        f"🎯 <b>Target Name:</b> {t_name}",
        f"🎯 <b>Locked GCs:</b> {gc_summary}",
        f"📚 <b>Text Preset:</b> <code>{preset_name}</code>",
        f"🌐 <b>Proxy Pool:</b> 🟢 Unused: <b>{p_counts['UNUSED']}</b> | 🔵 In-Use: <b>{p_counts['USED']}</b> | 🔴 Dead: <b>{p_counts['DEAD']}</b>",
        f"🚀 <b>Workers:</b> <b>{active_count}/{len(accounts)}</b> | 📨 <b>Sent:</b> <b>{total_sent}</b> | ⚠️ <b>Err:</b> <b>{total_err}</b>",
        "━━━━━━━━━━━━━━━━━━━━━━"
    ]
    if not accounts:
        lines.append("<i>No accounts hosted yet. Click 'Add IG Accs' below.</i>")
    else:
        for acc in accounts[:15]:
            u = html.escape(acc["username"])
            p_short = html.escape(acc["proxy"].split("@")[-1]) if acc["proxy"] else "Direct"
            st = STATS.get(acc["username"], {"sent": 0, "errors": 0, "status": "Idle"})
            st_text = html.escape(str(st.get("status", "Idle")))
            lines.append(
                f"• <b>{u}</b> [🌐 <code>{p_short}</code>]\n"
                f"  └ <code>{st_text}</code> | Sent: <b>{st['sent']}</b> | Err: <b>{st['errors']}</b>"
            )
    return "\n".join(lines)

@router.callback_query(F.data == "noop")
async def cb_noop(call: CallbackQuery):
    await call.answer()

@router.callback_query(F.data.startswith("skip_otp:"))
async def cb_skip_otp(call: CallbackQuery):
    chat_id = int(call.data.split(":", 1)[1])
    pending = PENDING_OTP_FUTURES.get(chat_id)
    if pending and not pending[1].done():
        pending[1].set_result("")
    await call.answer("Skipped OTP")

@router.message(lambda msg: msg.chat.id in PENDING_OTP_FUTURES)
async def handle_otp_reply(message: Message):
    pending = PENDING_OTP_FUTURES.get(message.chat.id)
    if not pending:
        return
    username, fut = pending
    code = message.text.strip().replace(" ", "")
    if not fut.done():
        fut.set_result(code)
        await message.reply(f"✅ Input <code>{html.escape(code)}</code> submitted for <b>{html.escape(username)}</b>...", parse_mode="HTML")

@router.message(Command("start", "panel"))
async def cmd_start(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    await message.answer(get_dashboard_text(), reply_markup=main_menu_kb(), parse_mode="HTML")

@router.callback_query(F.data == "dashboard")
async def cb_dashboard(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    await state.clear()
    await safe_edit_or_send(call.message, get_dashboard_text(), main_menu_kb())
    await call.answer("Refreshed ⚡")

@router.callback_query(F.data == "reset_stats")
async def cb_reset_stats(call: CallbackQuery):
    if not is_admin(call.from_user.id):
        return
    for u in STATS:
        STATS[u]["sent"] = 0
        STATS[u]["errors"] = 0
    await safe_edit_or_send(call.message, get_dashboard_text(), main_menu_kb())
    await call.answer("🧹 Sent & Error counters reset to 0!")

@router.callback_query(F.data == "set_target_name")
async def cb_set_target_name(call: CallbackQuery, state: FSMContext):
    await state.set_state(PanelStates.waiting_for_target_name)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Cancel", callback_data="dashboard")]])
    await safe_edit_or_send(call.message, "🎯 <b>Enter Target Victim Name:</b>", kb)
    await call.answer()

@router.message(PanelStates.waiting_for_target_name)
async def process_set_target_name(message: Message, state: FSMContext):
    val = message.text.strip()
    if val:
        await asyncio.to_thread(set_config, "target_name", val)
    await state.clear()
    await message.answer(f"✅ Target Locked: <b>{html.escape(val)}</b>\n\n" + get_dashboard_text(), reply_markup=main_menu_kb(), parse_mode="HTML")

# ==============================================================================
# 📚 GIANT FULL-PARAGRAPH TEXT MANAGER
# ==============================================================================
def text_types_kb() -> InlineKeyboardMarkup:
    active = get_config("active_preset") or "mix_all"
    order = get_config("loop_order") or "random"
    try:
        presets = json.loads(get_config("text_presets") or "{}")
    except Exception:
        presets = DEFAULT_TEXT_PRESETS

    rows = []
    for k, label in PRESET_LABELS.items():
        check = "✅ " if active == k else ""
        cnt = len(presets.get(k, [])) if k != "mix_all" else sum(len(v) for v in presets.values())
        btn_row = [InlineKeyboardButton(text=f"{check}{label} ({cnt})", callback_data=f"select_preset:{k}")]
        if k != "mix_all":
            btn_row.append(InlineKeyboardButton(text="✏️ Edit", callback_data=f"edit_preset:{k}"))
        rows.append(btn_row)
    rows.append([
        InlineKeyboardButton(text=f"🔄 Order: {order.upper()}", callback_data="toggle_loop_order"),
        InlineKeyboardButton(text="🔄 Reload Giant Presets", callback_data="reload_default_presets")
    ])
    rows.append([InlineKeyboardButton(text="🔙 Back to Main Panel", callback_data="dashboard")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def get_text_types_summary() -> str:
    active = get_config("active_preset") or "mix_all"
    active_list = get_active_messages_list()
    raw_sample = format_dynamic_text(active_list[0], 1, "demo")
    safe_sample = html.escape(raw_sample[:550])
    safe_label = html.escape(PRESET_LABELS.get(active, active))
    return (
        f"📚 <b>FULL-PARAGRAPH GIANT TEXT MANAGER</b>\n\n"
        f"✅ Active Preset: <b>{safe_label}</b>\n"
        f"📏 Paragraph Size: <b>{len(raw_sample)} chars (Full Untruncated Block)</b>\n\n"
        f"<b>Live Message Preview:</b>\n<pre>{safe_sample}</pre>"
    )

@router.callback_query(F.data == "text_types_menu")
async def cb_text_types_menu(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_edit_or_send(call.message, get_text_types_summary(), text_types_kb())
    await call.answer()

@router.callback_query(F.data == "reload_default_presets")
async def cb_reload_default_presets(call: CallbackQuery, state: FSMContext):
    await asyncio.to_thread(set_config, "text_presets", json.dumps(DEFAULT_TEXT_PRESETS))
    await safe_edit_or_send(call.message, get_text_types_summary(), text_types_kb())
    await call.answer("✅ Reloaded all 5 Giant Full-Paragraph Presets!", show_alert=True)

@router.callback_query(F.data.startswith("select_preset:"))
async def cb_select_preset(call: CallbackQuery, state: FSMContext):
    preset_key = call.data.split(":", 1)[1]
    await asyncio.to_thread(set_config, "active_preset", preset_key)
    await safe_edit_or_send(call.message, get_text_types_summary(), text_types_kb())
    await call.answer(f"✅ Selected: {PRESET_LABELS.get(preset_key, preset_key)}")

@router.callback_query(F.data == "toggle_loop_order")
async def cb_toggle_loop_order(call: CallbackQuery, state: FSMContext):
    new_o = "sequential" if (get_config("loop_order") or "random") == "random" else "random"
    await asyncio.to_thread(set_config, "loop_order", new_o)
    await safe_edit_or_send(call.message, get_text_types_summary(), text_types_kb())
    await call.answer(f"Loop Order: {new_o.upper()}")

@router.callback_query(F.data.startswith("edit_preset:"))
async def cb_edit_preset(call: CallbackQuery, state: FSMContext):
    preset_key = call.data.split(":", 1)[1]
    await state.set_state(PanelStates.waiting_for_preset_texts)
    await state.update_data(editing_preset=preset_key)
    safe_label = html.escape(PRESET_LABELS.get(preset_key, preset_key))
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Cancel", callback_data="text_types_menu")]])
    await safe_edit_or_send(
        call.message,
        f"✏️ <b>EDIT {safe_label}</b>\n\n"
        "Send your new full paragraph text:\n"
        "• Every line will automatically have double-line spacing (<code>\\n\\n</code>).\n"
        "• Use <code>{target}</code> for victim name and <code>{emoji}</code> for random emojis.\n"
        "• Use <code>===</code> to separate multiple paragraphs.",
        kb
    )
    await call.answer()

@router.message(PanelStates.waiting_for_preset_texts)
async def process_edit_preset_texts(message: Message, state: FSMContext):
    data = await state.get_data()
    preset_key = data.get("editing_preset", "type_1")
    raw_text = message.text.strip()
    raw_blocks = [b.strip() for b in raw_text.split("===") if b.strip()] if "===" in raw_text else ([raw_text] if raw_text else [])

    spaced_blocks = []
    for blk in raw_blocks:
        lines = [line.strip() for line in blk.splitlines() if line.strip()]
        joined = "\n\n".join(lines)[:950]
        spaced_blocks.append(joined)

    if spaced_blocks:
        presets = json.loads(get_config("text_presets") or "{}")
        presets[preset_key] = spaced_blocks
        await asyncio.to_thread(set_config, "text_presets", json.dumps(presets))
        await asyncio.to_thread(set_config, "active_preset", preset_key)
    await state.clear()
    await message.answer(get_text_types_summary(), reply_markup=text_types_kb(), parse_mode="HTML")

# ==============================================================================
# 🌐 SMART PROXY POOL MANAGER
# ==============================================================================
def proxy_manager_kb() -> InlineKeyboardMarkup:
    p_counts = get_proxy_counts()
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Bulk Add Proxies (Webshare / HTTP)", callback_data="prompt_add_proxies")],
        [InlineKeyboardButton(text="🔄 Assign Unused Proxies to Accs", callback_data="assign_proxies_now")],
        [
            InlineKeyboardButton(text=f"🗑 Delete Dead ({p_counts['DEAD']})", callback_data="delete_dead_proxies_action"),
            InlineKeyboardButton(text="🧹 Clear All Proxies", callback_data="clear_all_proxies_action")
        ],
        [InlineKeyboardButton(text="🔙 Back to Main Panel", callback_data="dashboard")]
    ])

def get_proxy_manager_text() -> str:
    p_counts = get_proxy_counts()
    dead_list = get_dead_proxies()[:8]
    dead_preview = "\n".join([f"  • <code>{html.escape(p)}</code>" for p in dead_list]) if dead_list else "  <i>None</i>"
    return (
        "🌐 <b>SMART PROXY POOL MANAGER (1 ID = 1 PROXY)</b>\n\n"
        f"🟢 <b>Unused Proxies (Ready):</b> <code>{p_counts['UNUSED']}</code>\n"
        f"🔵 <b>Active Assigned Proxies:</b> <code>{p_counts['USED']}</code>\n"
        f"🔴 <b>Dead Proxies:</b> <code>{p_counts['DEAD']}</code>\n\n"
        "<b>Recent Dead Proxies:</b>\n" + dead_preview
    )

@router.callback_query(F.data == "proxy_manager_menu")
async def cb_proxy_manager_menu(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_edit_or_send(call.message, get_proxy_manager_text(), proxy_manager_kb())
    await call.answer()

@router.callback_query(F.data == "prompt_add_proxies")
async def cb_prompt_add_proxies(call: CallbackQuery, state: FSMContext):
    await state.set_state(PanelStates.waiting_for_proxies)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Cancel", callback_data="proxy_manager_menu")]])
    await safe_edit_or_send(
        call.message,
        "➕ <b>BULK ADD PROXIES (WEBSHARE / HTTP / SOCKS)</b>\n\n"
        "Paste your proxies (one per line). All formats are auto-extracted:\n"
        "• <code>ip:port:username:password</code> (Webshare Default)\n"
        "• <code>http://user:pass@ip:port</code>\n"
        "• <code>ip:port</code>",
        kb
    )
    await call.answer()

@router.message(PanelStates.waiting_for_proxies)
async def process_add_proxies(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    lines = [l.strip() for l in message.text.splitlines() if l.strip()]
    await state.clear()
    added = await asyncio.to_thread(add_proxies_to_pool, lines)
    await message.answer(
        f"✅ Added <b>{added}</b> valid proxies & auto-assigned to unproxied accounts!\n\n" + get_proxy_manager_text(),
        reply_markup=proxy_manager_kb(),
        parse_mode="HTML"
    )

@router.callback_query(F.data == "assign_proxies_now")
async def cb_assign_proxies_now(call: CallbackQuery, state: FSMContext):
    assigned = await asyncio.to_thread(assign_unused_proxies_to_unproxied_accounts)
    await safe_edit_or_send(call.message, get_proxy_manager_text(), proxy_manager_kb())
    await call.answer(f"✅ Assigned {assigned} unused proxies to accounts!", show_alert=True)

@router.callback_query(F.data == "delete_dead_proxies_action")
async def cb_delete_dead_proxies(call: CallbackQuery, state: FSMContext):
    deleted = await asyncio.to_thread(delete_dead_proxies)
    await safe_edit_or_send(call.message, get_proxy_manager_text(), proxy_manager_kb())
    await call.answer(f"🗑 Deleted {deleted} dead proxies!", show_alert=True)

@router.callback_query(F.data == "clear_all_proxies_action")
async def cb_clear_all_proxies(call: CallbackQuery, state: FSMContext):
    cleared = await asyncio.to_thread(clear_all_proxies_from_pool)
    for cl in CLIENT_CACHE.values():
        try:
            cl.set_proxy("")
        except Exception:
            pass
    await safe_edit_or_send(call.message, get_proxy_manager_text(), proxy_manager_kb())
    await call.answer(f"🧹 Cleared {cleared} proxies! All accounts set to Direct.", show_alert=True)

# ==============================================================================
# ⚡ 512MB RAM SPEED CONTROLLER & 🏷 GC NAMER MENU
# ==============================================================================
def speed_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="⚡ 2x Lanes (Ultra-Lite)", callback_data="set_lanes:2"),
            InlineKeyboardButton(text="🔥 4x Lanes (512MB Best)", callback_data="set_lanes:4")
        ],
        [
            InlineKeyboardButton(text="🚀 8x Lanes (Fast)", callback_data="set_lanes:8"),
            InlineKeyboardButton(text="💥 12x Lanes (Max 512MB)", callback_data="set_lanes:12")
        ],
        [InlineKeyboardButton(text="⏱ Set Custom Delay (e.g. 0.02 0.05)", callback_data="set_delay")],
        [InlineKeyboardButton(text="🔙 Back to Main Panel", callback_data="dashboard")]
    ])

def get_speed_menu_text() -> str:
    d_min = get_config("delay_min") or "0.02"
    d_max = get_config("delay_max") or "0.05"
    lanes = get_config("burst_lanes") or "4"
    return (
        f"⚡ <b>512MB RAM HYPER-BURST SPEED CONTROLLER</b>\n\n"
        f"• <b>Parallel HTTP Burst Lanes:</b> <code>{lanes}x</code>\n"
        f"• <b>Delay Range:</b> <code>{d_min}s - {d_max}s</code>\n"
        f"• <b>RAM Protection:</b> <code>128KB Thread Stack + 45s Auto-GC</code>\n"
        f"• <b>2.6K Burst Auto-Recovery:</b> <code>Active (Smart Action-Block Handler)</code>"
    )

@router.callback_query(F.data == "speed_menu")
async def cb_speed_menu(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_edit_or_send(call.message, get_speed_menu_text(), speed_menu_kb())
    await call.answer()

@router.callback_query(F.data.startswith("set_lanes:"))
async def cb_set_lanes(call: CallbackQuery, state: FSMContext):
    lanes = call.data.split(":", 1)[1]
    await asyncio.to_thread(set_config, "burst_lanes", lanes)
    await safe_edit_or_send(call.message, get_speed_menu_text(), speed_menu_kb())
    await call.answer(f"⚡ HTTP Burst Lanes set to {lanes}x!", show_alert=True)

@router.callback_query(F.data == "set_delay")
async def cb_set_delay(call: CallbackQuery, state: FSMContext):
    await state.set_state(PanelStates.waiting_for_delays)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Cancel", callback_data="speed_menu")]])
    await safe_edit_or_send(call.message, "⏱ Send min and max delay in seconds (e.g. <code>0.02 0.05</code>):", kb)
    await call.answer()

@router.message(PanelStates.waiting_for_delays)
async def process_set_delay(message: Message, state: FSMContext):
    parts = message.text.replace("-", " ").split()
    try:
        d_min = max(0.005, float(parts[0]))
        d_max = max(d_min, float(parts[1]) if len(parts) > 1 else d_min + 0.02)
        await asyncio.to_thread(set_config, "delay_min", str(d_min))
        await asyncio.to_thread(set_config, "delay_max", str(d_max))
    except Exception:
        pass
    await state.clear()
    await message.answer(get_dashboard_text(), reply_markup=main_menu_kb(), parse_mode="HTML")

def gc_namer_kb() -> InlineKeyboardMarkup:
    is_running = NAMER_STAT.get("running", False)
    mode = get_config("gc_name_mode") or "smart_24h"
    turbo_d = get_config("gc_turbo_delay") or "10.0"
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛑 Stop GC Namer" if is_running else "🔥 Start GC Namer", callback_data="toggle_gc_namer")],
        [InlineKeyboardButton(text=f"⚙️ Mode: {'⏳ Smart 24h' if mode == 'smart_24h' else f'⚡ Turbo ({turbo_d}s)'}", callback_data="toggle_gc_name_mode")],
        [InlineKeyboardButton(text="⏱ Set Turbo Delay", callback_data="set_gc_turbo_delay"), InlineKeyboardButton(text="🔄 Reset 500 Cap", callback_data="reset_gc_counter")],
        [InlineKeyboardButton(text="🔙 Back to Main Panel", callback_data="dashboard")]
    ])

def get_gc_namer_text() -> str:
    return (
        f"🏷 <b>MULTI-GC NAME CHANGER</b>\n\n"
        f"Status: <code>{html.escape(str(NAMER_STAT.get('status')))}</code>\n"
        f"Last Title: <code>{html.escape(str(NAMER_STAT.get('last_title')))}</code>"
    )

@router.callback_query(F.data == "gc_namer_menu")
async def cb_gc_namer_menu(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_edit_or_send(call.message, get_gc_namer_text(), gc_namer_kb())
    await call.answer()

@router.callback_query(F.data == "toggle_gc_namer")
async def cb_toggle_gc_namer(call: CallbackQuery, state: FSMContext):
    if NAMER_STAT.get("running", False):
        dispatch_stop_namer()
    else:
        dispatch_start_namer()
    await asyncio.sleep(0.15)
    await safe_edit_or_send(call.message, get_gc_namer_text(), gc_namer_kb())
    await call.answer("Updated GC Namer!")

@router.callback_query(F.data == "toggle_gc_name_mode")
async def cb_toggle_gc_name_mode(call: CallbackQuery, state: FSMContext):
    new_m = "turbo" if (get_config("gc_name_mode") or "smart_24h") == "smart_24h" else "smart_24h"
    await asyncio.to_thread(set_config, "gc_name_mode", new_m)
    await safe_edit_or_send(call.message, get_gc_namer_text(), gc_namer_kb())
    await call.answer(f"Mode: {new_m.upper()}")

@router.callback_query(F.data == "reset_gc_counter")
async def cb_reset_gc_counter(call: CallbackQuery, state: FSMContext):
    update_namer_stat(per_gc_counts={}, window_start=time.time())
    await safe_edit_or_send(call.message, get_gc_namer_text(), gc_namer_kb())
    await call.answer("Reset 500 Cap!")

@router.callback_query(F.data == "set_gc_turbo_delay")
async def cb_set_gc_turbo_delay(call: CallbackQuery, state: FSMContext):
    await state.set_state(PanelStates.waiting_for_gc_turbo_delay)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Cancel", callback_data="gc_namer_menu")]])
    await safe_edit_or_send(call.message, "⏱ Send Turbo Delay in seconds (e.g. <code>5</code>):", kb)
    await call.answer()

@router.message(PanelStates.waiting_for_gc_turbo_delay)
async def process_gc_turbo_delay(message: Message, state: FSMContext):
    try:
        await asyncio.to_thread(set_config, "gc_turbo_delay", str(max(0.5, float(message.text.strip()))))
    except Exception:
        pass
    await state.clear()
    await message.answer(get_gc_namer_text(), reply_markup=gc_namer_kb(), parse_mode="HTML")

# ==============================================================================
# 🤝 FOLLOW & ACCEPT MANAGER + 👥 ADD USERS TO GC
# ==============================================================================
def follow_manager_kb() -> InlineKeyboardMarkup:
    accounts = get_accounts()
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"🔗 Mutual Follow All ({len(accounts)} Accs) + Accept", callback_data="mesh_follow_all")],
        [InlineKeyboardButton(text="➕ Follow Target @username(s)", callback_data="prompt_follow_target")],
        [InlineKeyboardButton(text="✅ Accept All Pending Follow & GC Requests", callback_data="accept_all_pending")],
        [InlineKeyboardButton(text="🔙 Back to Main Panel", callback_data="dashboard")]
    ])

@router.callback_query(F.data == "follow_manager_menu")
async def cb_follow_manager_menu(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_edit_or_send(call.message, "🤝 <b>FOLLOW & ACCEPT MANAGER</b>", follow_manager_kb())
    await call.answer()

@router.callback_query(F.data == "accept_all_pending")
async def cb_accept_all_pending(call: CallbackQuery):
    accounts = get_accounts()
    await call.answer("Approving pending requests...")
    status_msg = await call.message.edit_text("⏳ <i>Approving all pending requests...</i>", parse_mode="HTML")
    async def _job():
        lines = []
        for acc in accounts:
            u = acc["username"]
            try:
                cl = CLIENT_CACHE.get(u) or await asyncio.to_thread(sync_init_instagrapi, acc, call.message.chat.id)
                CLIENT_CACHE[u] = cl
                res = await asyncio.to_thread(sync_accept_all_pending_requests, cl)
                lines.append(f"• <b>{html.escape(u)}</b>: ✅ {res['follows']} Follows | 💬 {res['chats']} GC")
            except Exception as e:
                lines.append(f"• <b>{html.escape(u)}</b>: ❌ <code>{html.escape(str(e)[:20])}</code>")
        await safe_edit_or_send(status_msg, "✅ <b>Done:</b>\n\n" + "\n".join(lines), follow_manager_kb())
    asyncio.create_task(_job())

@router.callback_query(F.data == "mesh_follow_all")
async def cb_mesh_follow_all(call: CallbackQuery):
    accounts = get_accounts()
    if len(accounts) < 2:
        return await call.answer("⚠️ Need at least 2 accounts!", show_alert=True)
    await call.answer("Starting Mutual Follow...")
    status_msg = await call.message.edit_text("⏳ <i>Running mutual follow + auto-accept...</i>", parse_mode="HTML")
    async def _mesh_job():
        active_map, pk_map = {}, {}
        for acc in accounts:
            u = acc["username"]
            try:
                cl = CLIENT_CACHE.get(u) or await asyncio.to_thread(sync_init_instagrapi, acc, call.message.chat.id)
                CLIENT_CACHE[u] = cl
                active_map[u] = cl
                pk = await asyncio.to_thread(sync_resolve_user_pk, cl, u, active_map)
                if pk:
                    pk_map[u] = pk
            except Exception:
                pass
        f_cnt = 0
        for u_src, cl_src in active_map.items():
            for u_dst, pk_dst in pk_map.items():
                if u_src != u_dst and await asyncio.to_thread(sync_follow_user, cl_src, pk_dst):
                    f_cnt += 1
        for cl_src in active_map.values():
            await asyncio.to_thread(sync_accept_all_pending_requests, cl_src)
        await safe_edit_or_send(status_msg, f"✅ <b>Mutual Follow Complete!</b> ({f_cnt} follows)", follow_manager_kb())
    asyncio.create_task(_mesh_job())

@router.callback_query(F.data == "prompt_follow_target")
async def cb_prompt_follow_target(call: CallbackQuery, state: FSMContext):
    await state.set_state(PanelStates.waiting_for_follow_users)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Cancel", callback_data="follow_manager_menu")]])
    await safe_edit_or_send(call.message, "➕ Send <code>@usernames</code> to follow:", kb)
    await call.answer()

@router.message(PanelStates.waiting_for_follow_users)
async def process_follow_target_users(message: Message, state: FSMContext):
    targets = [u.replace("@", "").strip() for u in message.text.replace(",", "\n").split() if u.strip()]
    await state.clear()
    status_msg = await message.answer("⏳ <i>Following targets...</i>", parse_mode="HTML")
    async def _f_job():
        accounts = get_accounts()
        active_map = {}
        for acc in accounts:
            try:
                cl = CLIENT_CACHE.get(acc["username"]) or await asyncio.to_thread(sync_init_instagrapi, acc, message.chat.id)
                CLIENT_CACHE[acc["username"]] = cl
                active_map[acc["username"]] = cl
            except Exception:
                pass
        if not active_map:
            return
        first_cl = next(iter(active_map.values()))
        for t in targets:
            try:
                pk = await asyncio.to_thread(sync_resolve_user_pk, first_cl, t, active_map)
                for cl in active_map.values():
                    await asyncio.to_thread(sync_follow_user, cl, pk)
            except Exception:
                pass
        await safe_edit_or_send(status_msg, "✅ Follow completed!", follow_manager_kb())
    asyncio.create_task(_f_job())

async def _execute_gc_member_addition(chat_id: int, status_msg: Message, usernames: List[str]):
    target_gcs = get_target_gcs()
    accounts = get_accounts()
    active_map = {}
    for acc in accounts:
        u = acc["username"]
        try:
            cl = CLIENT_CACHE.get(u) or await asyncio.to_thread(sync_init_instagrapi, acc, chat_id)
            CLIENT_CACHE[u] = cl
            active_map[u.lower()] = cl
        except Exception:
            pass

    if not active_map:
        return await safe_edit_or_send(status_msg, "❌ No active accounts!", main_menu_kb())

    primary_cl = next(iter(active_map.values()))
    user_pks_map, failed_resolve = {}, {}
    for u in usernames:
        clean_u = u.replace("@", "").strip().lower()
        if clean_u:
            try:
                user_pks_map[clean_u] = await asyncio.to_thread(sync_resolve_user_pk, primary_cl, clean_u, active_map)
            except Exception as e:
                failed_resolve[clean_u] = f"❌ Lookup Failed ({html.escape(str(e)[:18])})"

    report_lines = []
    for tid in target_gcs:
        report_lines.append(f"🎯 <b>GC ..{tid[-6:]}:</b>")
        for u, err_txt in failed_resolve.items():
            report_lines.append(f"  • @{html.escape(u)} -> <code>{err_txt}</code>")
        if user_pks_map:
            for adder_uname, cl_adder in active_map.items():
                filtered_map = {k: v for k, v in user_pks_map.items() if k.lower() != adder_uname.lower()}
                if filtered_map:
                    gc_res = await asyncio.to_thread(sync_add_users_to_gc_robust, cl_adder, tid, filtered_map)
                    for u, st in gc_res.items():
                        report_lines.append(f"  • @{html.escape(u)} -> <code>{html.escape(st)}</code>")
                    break
            for added_u in user_pks_map.keys():
                if added_u in active_map:
                    await asyncio.to_thread(sync_approve_gc_if_pending, active_map[added_u], tid)

    await safe_edit_or_send(status_msg, "✅ <b>Addition Report:</b>\n\n" + "\n".join(report_lines) + "\n\n" + get_dashboard_text(), main_menu_kb())

@router.callback_query(F.data == "prompt_add_users")
async def cb_prompt_add_users(call: CallbackQuery, state: FSMContext):
    if not get_target_gcs():
        return await call.answer("⚠️ Lock a Target GC first!", show_alert=True)
    await state.set_state(PanelStates.waiting_for_add_users)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🤖 Auto-Add All Panel Accounts", callback_data="auto_add_panel_accs")],
        [InlineKeyboardButton(text="🔙 Cancel", callback_data="dashboard")]
    ])
    await safe_edit_or_send(call.message, "👥 Send <code>@usernames</code> to add to GC:", kb)
    await call.answer()

@router.callback_query(F.data == "auto_add_panel_accs")
async def cb_auto_add_panel_accs(call: CallbackQuery, state: FSMContext):
    await state.clear()
    accounts = get_accounts()
    all_usernames = [a["username"] for a in accounts]
    await call.answer("Adding panel accounts...")
    status_msg = await call.message.edit_text("⏳ <i>Adding panel accounts...</i>", parse_mode="HTML")
    asyncio.create_task(_execute_gc_member_addition(call.message.chat.id, status_msg, all_usernames))

@router.message(PanelStates.waiting_for_add_users)
async def process_add_users_to_gc(message: Message, state: FSMContext):
    usernames = [u.strip() for u in message.text.replace(",", "\n").split() if u.strip()]
    await state.clear()
    status_msg = await message.answer("⏳ <i>Adding users...</i>", parse_mode="HTML")
    asyncio.create_task(_execute_gc_member_addition(message.chat.id, status_msg, usernames))

# ==============================================================================
# ACCOUNT IMPORT & MANAGEMENT
# ==============================================================================
@router.callback_query(F.data == "add_acc")
async def cb_add_acc(call: CallbackQuery, state: FSMContext):
    await state.set_state(PanelStates.waiting_for_account)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Cancel", callback_data="dashboard")]])
    await safe_edit_or_send(
        call.message,
        "➕ <b>ADD INSTAGRAM ACCOUNTS (512MB HTTP + 3-STAGE ENGINE)</b>\n\n"
        "• <code>username:password</code> (Solves Checkpoint via OTP or 'This Was Me')\n"
        "• <code>username|sessionid</code> (Instant 0-Request Cookie Injection)",
        kb
    )
    await call.answer()

async def _background_account_importer(chat_id: int, lines: List[str]):
    status_msg = None
    if chat_id and BOT_INSTANCE:
        try:
            status_msg = await BOT_INSTANCE.send_message(chat_id=chat_id, text="⏳ <i>Importing accounts (512MB HTTP Engine)...</i>", parse_mode="HTML")
        except Exception:
            pass
    added, failed = 0, 0
    for idx, line in enumerate(lines, start=1):
        proxy = ""
        if "|http://" in line or "|https://" in line or "|socks" in line:
            creds_part, proxy = line.rsplit("|", 1)
        else:
            creds_part = line

        if "|" in creds_part:
            uname, sid = creds_part.split("|", 1)
            pwd = ""
        elif ":" in creds_part:
            uname, pwd = creds_part.split(":", 1)
            sid = ""
        else:
            failed += 1
            continue

        uname = uname.strip()
        assigned_proxy = normalize_proxy(proxy) if proxy.strip() else get_unused_proxy()
        acc_data = {
            "username": uname,
            "password": pwd.strip(),
            "session_id": clean_raw_sessionid(sid),
            "proxy": assigned_proxy
        }
        try:
            cl = await asyncio.to_thread(sync_init_instagrapi, acc_data, chat_id, True if pwd else False)
            CLIENT_CACHE[uname] = cl
            update_stat(uname, status="✅ Ready", running=False)
            added += 1
        except Exception as e:
            failed += 1
            if chat_id and BOT_INSTANCE:
                try:
                    await BOT_INSTANCE.send_message(chat_id=chat_id, text=f"⚠️ Failed <code>{html.escape(uname)}</code>: <code>{html.escape(str(e)[:160])}</code>", parse_mode="HTML")
                except Exception:
                    pass

        gc.collect()
        if pwd and idx < len(lines):
            await asyncio.sleep(1.5)

    if status_msg:
        await safe_edit_or_send(status_msg, f"✅ Added: <b>{added}</b> | Failed: <b>{failed}</b>\n\n" + get_dashboard_text(), main_menu_kb())

@router.message(PanelStates.waiting_for_account)
async def process_add_account(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    lines = [l.strip() for l in message.text.splitlines() if l.strip()]
    await state.clear()
    asyncio.create_task(_background_account_importer(message.chat.id, lines))

async def render_accounts_list(message_obj: Message, page: int = 0):
    accounts = get_accounts()
    if not accounts:
        return await safe_edit_or_send(message_obj, get_dashboard_text(), main_menu_kb())
    kb_rows = []
    for a in accounts[:18]:
        u = a["username"]
        is_run = STATS.get(u, {}).get("running", False)
        kb_rows.append([
            InlineKeyboardButton(text=f"{'🛑' if is_run else '🔥'} {u}", callback_data=f"toggle_fire:{u}:{page}"),
            InlineKeyboardButton(text="🔐 OTP", callback_data=f"reauth_acc:{u}:{page}"),
            InlineKeyboardButton(text="🗑", callback_data=f"del_acc:{u}:{page}")
        ])
    kb_rows.append([InlineKeyboardButton(text="🔙 Back to Main Panel", callback_data="dashboard")])
    await safe_edit_or_send(message_obj, "👥 <b>ACCOUNTS MANAGER</b>", InlineKeyboardMarkup(inline_keyboard=kb_rows))

@router.callback_query(F.data.startswith("list_accs"))
async def cb_list_accs(call: CallbackQuery):
    accounts = get_accounts()
    if not accounts:
        return await call.answer("No accounts hosted yet!", show_alert=True)
    parts = call.data.split(":")
    page = int(parts[1]) if len(parts) > 1 else 0
    await render_accounts_list(call.message, page)
    await call.answer()

@router.callback_query(F.data.startswith("toggle_fire:"))
async def cb_toggle_fire(call: CallbackQuery):
    _, username, page = call.data.split(":")
    if STATS.get(username, {}).get("running", False):
        dispatch_stop_account(username)
        await call.answer(f"🛑 Stopped {username}")
    else:
        dispatch_start_account(username)
        await call.answer(f"🔥 Firing {username}")
    await asyncio.sleep(0.15)
    await render_accounts_list(call.message, int(page))

@router.callback_query(F.data.startswith("reauth_acc:"))
async def cb_reauth_acc(call: CallbackQuery):
    _, username, page = call.data.split(":")
    acc = get_account(username)
    if not acc:
        return await call.answer("Account not found!")
    dispatch_stop_account(username)
    CLIENT_CACHE.pop(username, None)
    await call.answer("Re-authenticating...")
    async def _job():
        try:
            cl = await asyncio.to_thread(sync_init_instagrapi, acc, call.message.chat.id, True)
            CLIENT_CACHE[username] = cl
            update_stat(username, status="✅ Re-Authed", running=False)
            await BOT_INSTANCE.send_message(call.message.chat.id, f"✅ <b>{html.escape(username)}</b> re-authenticated!", parse_mode="HTML")
        except Exception as e:
            await BOT_INSTANCE.send_message(call.message.chat.id, f"❌ Failed: <code>{html.escape(str(e)[:140])}</code>", parse_mode="HTML")
    asyncio.create_task(_job())

@router.callback_query(F.data.startswith("del_acc:"))
async def cb_del_acc(call: CallbackQuery):
    _, username, page = call.data.split(":")
    dispatch_stop_account(username)
    CLIENT_CACHE.pop(username, None)
    await asyncio.to_thread(delete_account, username)
    STATS.pop(username, None)
    gc.collect()
    await call.answer(f"🗑 Deleted {username}")
    await render_accounts_list(call.message, int(page))

@router.callback_query(F.data == "fire_all")
async def cb_fire_all(call: CallbackQuery):
    if not get_target_gcs():
        return await call.answer("⚠️ Lock a valid numeric Target GC first! (Use Fetch & Select GCs)", show_alert=True)
    if not get_config("target_name").strip():
        return await call.answer("⚠️ Set Target Name first!", show_alert=True)
    await asyncio.to_thread(assign_unused_proxies_to_unproxied_accounts)
    accounts = get_accounts()
    dispatched = sum(1 for acc in accounts if dispatch_start_account(acc["username"]))
    await call.answer(f"🔥 Dispatched {dispatched} accounts!", show_alert=True)
    await asyncio.sleep(0.15)
    await safe_edit_or_send(call.message, get_dashboard_text(), main_menu_kb())

@router.callback_query(F.data == "stop_all")
async def cb_stop_all(call: CallbackQuery):
    for u in list(ACTIVE_TASKS.keys()):
        dispatch_stop_account(u)
    dispatch_stop_namer()
    gc.collect()
    await call.answer("🛑 Stopped all workers!", show_alert=True)
    await asyncio.sleep(0.15)
    await safe_edit_or_send(call.message, get_dashboard_text(), main_menu_kb())

# ==============================================================================
# TARGET GCS MANAGER
# ==============================================================================
def manage_gcs_kb() -> InlineKeyboardMarkup:
    target_gcs = get_target_gcs()
    tmap = get_gc_titles_map()
    rows = [
        [
            InlineKeyboardButton(text="➕ Add GC ID / URL", callback_data="add_gcs_manual"),
            InlineKeyboardButton(text="🔍 Fetch & Select GCs", callback_data="fetch_gcs")
        ]
    ]
    for tid in target_gcs[:15]:
        label = tmap.get(tid, f"GC ..{tid[-6:]}")
        rows.append([
            InlineKeyboardButton(text=f"🎯 {label[:22]} ({tid[-6:]})", callback_data="noop"),
            InlineKeyboardButton(text="🗑", callback_data=f"del_gc:{tid}")
        ])
    rows.append([InlineKeyboardButton(text="🔙 Back to Main Panel", callback_data="dashboard")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

@router.callback_query(F.data == "manage_gcs_menu")
async def cb_manage_gcs_menu(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await safe_edit_or_send(
        call.message,
        "🎯 <b>TARGET GCS MANAGER</b>\n\n"
        "👉 Click <b>🔍 Fetch & Select GCs</b> to pick your group chats directly, OR send a <code>/direct/t/123456...</code> link.",
        manage_gcs_kb()
    )
    await call.answer()

@router.callback_query(F.data.startswith("del_gc:"))
async def cb_del_gc(call: CallbackQuery, state: FSMContext):
    tid = call.data.split(":", 1)[1]
    await asyncio.to_thread(remove_target_gc, tid)
    await safe_edit_or_send(call.message, "🎯 <b>TARGET GCS MANAGER</b>", manage_gcs_kb())
    await call.answer("Removed GC!")

@router.callback_query(F.data == "add_gcs_manual")
async def cb_add_gcs_manual(call: CallbackQuery, state: FSMContext):
    await state.set_state(PanelStates.waiting_for_gcs)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Cancel", callback_data="manage_gcs_menu")]])
    await safe_edit_or_send(
        call.message,
        "➕ <b>SEND GC THREAD ID OR DIRECT URL:</b>\n\n"
        "Example: <code>https://www.instagram.com/direct/t/34028236684171030094912812345/</code>\n"
        "<i>(Note: If you only have an ig.me/j/ invite link, join the GC on your account first and use <b>🔍 Fetch & Select GCs</b>!)</i>",
        kb
    )
    await call.answer()

@router.message(PanelStates.waiting_for_gcs)
async def process_add_gcs_manual(message: Message, state: FSMContext):
    added_cnt = 0
    for item in message.text.replace(",", "\n").split():
        tid = extract_clean_thread_id(item)
        if tid:
            await asyncio.to_thread(add_target_gc, tid)
            added_cnt += 1
    await state.clear()
    if added_cnt > 0:
        await message.answer(f"✅ Locked <b>{added_cnt}</b> valid numeric GC Thread ID(s)!", reply_markup=manage_gcs_kb(), parse_mode="HTML")
    else:
        await message.answer(
            "⚠️ <b>Invalid GC Link!</b>\n"
            "<code>ig.me/j/...</code> invite links do not contain the numeric Thread ID.\n\n"
            "👉 Please click <b>🔍 Fetch & Select GCs</b> below to select the GC directly from your account!",
            reply_markup=manage_gcs_kb(),
            parse_mode="HTML"
        )

@router.callback_query(F.data == "fetch_gcs")
async def cb_fetch_gcs(call: CallbackQuery):
    accounts = get_accounts()
    if not accounts:
        return await call.answer("Add an account first!", show_alert=True)
    await call.answer("Fetching chats (Mobile + Web)...")
    acc = accounts[0]
    try:
        cl = CLIENT_CACHE.get(acc["username"]) or await asyncio.to_thread(sync_init_instagrapi, acc, call.message.chat.id)
        CLIENT_CACHE[acc["username"]] = cl
        await asyncio.to_thread(sync_accept_all_pending_requests, cl)
        fetched_map = await asyncio.to_thread(sync_fetch_threads_dual, cl, acc["username"])
        if not fetched_map:
            return await call.message.answer("⚠️ No Direct Group Chats found on this account yet!")
        tmap = get_gc_titles_map()
        tmap.update(fetched_map)
        await asyncio.to_thread(set_config, "gc_titles_map", json.dumps(tmap))
        locked = set(get_target_gcs())
        kb_rows = [
            [InlineKeyboardButton(text=f"{'✅' if tid in locked else '➕'} {title[:24]}", callback_data=f"toggle_pick_gc:{tid}")]
            for tid, title in list(fetched_map.items())[:15]
        ]
        kb_rows.append([InlineKeyboardButton(text="🔙 Done", callback_data="manage_gcs_menu")])
        await safe_edit_or_send(call.message, "🔍 <b>SELECT TARGET GCS:</b>", InlineKeyboardMarkup(inline_keyboard=kb_rows))
    except Exception as e:
        await call.message.answer(f"❌ Error: <code>{html.escape(str(e))}</code>", parse_mode="HTML")

@router.callback_query(F.data.startswith("toggle_pick_gc:"))
async def cb_toggle_pick_gc(call: CallbackQuery, state: FSMContext):
    tid = call.data.split(":", 1)[1]
    if tid in get_target_gcs():
        await asyncio.to_thread(remove_target_gc, tid)
    else:
        await asyncio.to_thread(add_target_gc, tid)
    await safe_edit_or_send(call.message, "🎯 <b>TARGET GCS MANAGER</b>", manage_gcs_kb())
    await call.answer("Updated Target GC!")

# ==============================================================================
# 512MB RAM AUTO-CLEANER & ENTRYPOINT (WEB PANEL :8080 + TELEGRAM BOT)
# ==============================================================================
async def periodic_512mb_ram_guard():
    while True:
        await asyncio.sleep(45)
        # Drop idle cached clients to keep 512MB RAM free
        for uname in list(CLIENT_CACHE.keys()):
            if not STATS.get(uname, {}).get("running", False):
                CLIENT_CACHE.pop(uname, None)
        if len(WEB_SESSION_CACHE) > 25:
            WEB_SESSION_CACHE.clear()
        gc.collect()

async def main():
    global MAIN_LOOP, BOT_INSTANCE
    init_db()
    set_config("text_presets", json.dumps(DEFAULT_TEXT_PRESETS))
    assign_unused_proxies_to_unproxied_accounts()

    MAIN_LOOP = asyncio.get_running_loop()
    MAIN_LOOP.set_default_executor(ThreadPoolExecutor(max_workers=MAX_WORKERS))

    for acc in get_accounts():
        update_stat(acc["username"], sent=0, errors=0, status="Idle", running=False)

    asyncio.create_task(periodic_512mb_ram_guard())

    # Start Built-in HTTP Web Panel on 0.0.0.0:8080
    http_server = await asyncio.start_server(handle_http_client, HTTP_PANEL_HOST, HTTP_PANEL_PORT)
    logging.info(f"🌐 512MB RAM HTTP Web Panel Live at -> http://{HTTP_PANEL_HOST}:{HTTP_PANEL_PORT}")

    BOT_INSTANCE = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    logging.info("🚀 v12 512MB RAM Panel (HTTP Web Panel :8080 + Telegram Bot) Online!")
    async with http_server:
        await dp.start_polling(BOT_INSTANCE, drop_pending_updates=True)

if __name__ == "__main__":
    try:
        import uvloop
        uvloop.install()
    except ImportError:
        pass
    asyncio.run(main())