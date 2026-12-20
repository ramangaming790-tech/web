import requests
import json
import os
import time
import random
import threading
import websocket
import re
import zlib
from datetime import datetime, timedelta
import pytz

print("\033[96m" + "~" * 52)
print("         TURBO V16 — YOUR MOM'S FAV SCRIPTER")
print("~" * 52 + "\033[0m")

_owner_in = "1231812641799012425"
OWNER_ID = _owner_in if _owner_in.isdigit() else "1231812641799012425"

print("\033[93m[?] ENTER BOT TOKEN ONE PER LINE ")
print("   PRESS ENTER WHEN ITS DONE.\033[0m")

BOT_TOKENS = [os.getenv("TOKEN1")]

if not BOT_TOKENS:
    print("\033[91m[!] NO TOKENS ENTERED \033[0m")
    exit(1)

print(f"\033[92m[+] OWNER: {OWNER_ID}  |  TOKENS: {len(BOT_TOKENS)}\033[0m")

BOT_SETTINGS = {}

SAVED_PIC_PATH = "turbo_pfp.jpg"
MENU_VIDEO_PATH = "help.mp4"
SUDO_FILE = "sudo_users.json"
GC_FILE = "tracked_gcs.json"
GCMAKER_FILE = "gcmaker_tokens.json"
PREFIX = "-"
CURRENT_PREFIX = ["-"]

GC_COOLDOWN = 8
GC_RATELIMIT_WAIT = 300
GC_MAX_PER_RUN = 1000
_gc_lock = threading.Lock()
_gc_last = [0.0]
GC_ABORT = threading.Event()

GCMAKER_TOKENS = []
_gcmaker_idx = [0]
_gcmaker_lock = threading.Lock()

_ping_state = {"value": random.randint(1, 10), "cooldown_until": 0.0}
_ping_lock = threading.Lock()

_decompressors = {}
_decomp_buffers = {}
_decomp_lock = threading.Lock()

TURBO_EMOJIS = ["🔥", "💀", "👑", "⚡", "🌀", "🩸", "💎", "🌌", "☠️", "🖤", "👹", "🔱"]
ZEN_EMOJIS = ["🧘", "🌿", "☯️", "🌸", "❄️", "🌙", "✨", "🌀", "🌊", "🕊️", "🌌", "🪷"]

class BotState:
    def __init__(self):
        self.ACTIVE_NC_CHANNELS = {}
        self.ACTIVE_SPAM_CHANNELS = {}
        self.ACTIVE_PIC_CHANNELS = {}
        self.ACTIVE_RAID_CHANNELS = {}
        self.ACTIVE_TIMESPAM_CHANNELS = {}
        self.ACTIVE_CUSTOM_SPAM_CHANNELS = {}
        self.ACTIVE_TRYHARD_CHANNELS = {}
        self.ACTIVE_PIN_CHANNELS = {}
        self.ACTIVE_DELETE_CHANNELS = {}
        self.ACTIVE_TURBO_SPAM_CHANNELS = {}
        self.ACTIVE_ZENSPAM_CHANNELS = {}
        self.AUTOREACT_EMOJI = {}
        self.TARGET_USER_ID = None
        self.START_TIME = time.time()
        self.GLOBAL_DELAY = 0.1
        self.PIC_DELAY = 1.0
        self.NC_DELAY = 1.5
        self.SUDO_USERS = []
        self.OWNER_ID = OWNER_ID
        self.TRACKED_GCS = []
        self.MULTINC_ACTIVE = False

BOT_STATES = {}

NC_POOLS = {
    "base": ["💤", "🎀", "💋", "💗"], "lightning": ["⚡", "💫", "✨", "🌟"],
    "heart": ["🩵", "💙", "🤍", "💜"], "keng": ["👑", "🔱", "⚜️", "〽️"],
    "time": ["🕐", "🕑", "🕒", "🕓", "⏱️"], "animal": ["🦁", "🦅", "🐺", "🦂", "🐍", "🐆", "🦈"],
    "gothic": ["⛓️‍💥", "🖤", "☠️", "⚔️", "🥀", "🕯️", "🎭"], "cosmic": ["🌌", "🪐", "🌟", "☄️", "🛸", "🔮", "🌀"],
    "viper": ["🧪", "☣️", "💚", "🔋", "🩻", "🦠", "🧬"], "demon": ["👹", "🔥", "🏮", "👁️‍🗨️", "🩸", "🏛️", "🔱"],
    "ocean": ["🌊", "🦈", "🐙", "⚓", "🐬", "🐳", "💧"], "frost": ["❄️", "🥶", "🧊", "🏔️", "💎", "🌨️", "🔮"],
    "cyber": ["🤖", "💻", "💾", "📡", "👾", "⚙️", "🔋"], "toxic": ["🤢", "☣️", "☢️", "⚠️", "🛑", "🗑️", "🤮"],
    "royal": ["👑", "🏰", "⚜️", "💎", "💰", "🧝", "🦁"], "voodoo": ["🔮", "🧿", "🪄", "🧙", "🕯️", "🎴", "🃏"],
    "undead": ["💀", "👻", "🧟", "⚰️", "🥀", "🖤", "🪦"], "ninja": ["🥷", "🗡️", "⚔️", "🏮", "⛩️", "🉐", "💨"],
    "samurai": ["👺", "⚔️", "🛡️", "💮", "🗻", "🏯", "🩸"], "arcade": ["🕹️", "🎰", "👾", "🎲", "🎟️", "💥", "🏁"],
    "shadow": ["🥷", "🌑", "🕷️", "🕸️"], "hazard": ["☣️", "⚠️", "🛑", "⚡"],
    "matrix": ["🟢", "📟", "🔋", "💻"], "phantom": ["👻", "🌫️", "🔮", "⛓️"],
    "galaxy": ["🌌", "🚀", "🪐", "🌠"], "valiant": ["🛡️", "⚔️", "🦅", "🎖️"],
    "glitch": ["🎛️", "🎚️", "🔌", "📡"], "inferno": ["🔥", "🌋", "💥", "☄️"],
    "dynasty": ["🏮", "⛩️", "🉐", "👑"], "rebel": ["🏴‍☠️", "💣", "⚔️", "💥"]
}

CUSTOM_NC_PHRASES = ["𝘎𝘈𝘠𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺 𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺", "𝙉𝙄𝙂𝙂𝘼𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺 𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺", "𝙁𝘼𝙏𝙃𝙀𝙍𝙇𝙀𝙎𝙎𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺 𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺", "Bɪᴛᴄʜ𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺 𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺", "᭙ꫀꪖ𝘬𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺 𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺", "𝘴ꪶàꪜꫀ𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺 𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺", "𝑫𝑰𝑪𝑲 𝑬𝑨𝑻𝑬𝑹𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺 𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺", "𝖲𝖫𝖴𝖳𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺 𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺𓂃𓊝𓄹𓂃𓊝𓄹𓄺"]

RAID_PHRASES = [
    '𝐊ɪ 𝐌ᴀᴀ 𝐌ᴀʀʀ 𝐆ᴀʏɪ ??ᴀᴀʀ - 𝐉ᴀɪ-#𝗥𝗠𝗡! 🌙',
    'acha beta 😂🔥👊🏻 ? coi na me toh HATER codunga 😹💔🔥😆👊🏻💥',
    'chudke bhaga kaise 😂💥🤣🤘🏻',
    'ne toh-#𝗥𝗠𝗡ka lun muh me lelia 😂🙏🏻😂🙏🏻',
    'try maa सूर्य☀ nikalte hi pel du 😹🔥💔',
    'mkl lun te vaj 😂✊🏻💦',
    '𝗧ᴍᴋ𝗕 pe-#𝗥𝗠𝗡ka hamla 😂⚔🔥💥',
    '𝐂ʜʟ 𝐇ᴀʀᴍᴢᴀᴅ𝐈 𝐊ᴇ लड़के 💛🤍🩵',
    'oi 𝐓ᴇʀɪ 𝐌‌ᴀᴀ गुलाम ₰🖤',
    'chl rndyce chud ke dikha 😂💥🤣🔥',
    '𝐊ɪ 𝐌ᴀᴀ 𝐌ᴀʀʀ 𝐆ᴀʏɪ naacho 💃🏻💃🏻🕺🏻🎶😂😆💞🔥 !',
    'tera baap bass-#𝗥𝗠𝗡hai 😂🎀',
    ' try maa hagte hue paad mari -#😹🔥🥀',
    '  𝐓ᴇʀɪ 𝐌ᴜᴍᴍʏ 𝐂ʜᴏᴅ 𝐃ɪ-#𝗥𝗠𝗡𝐍ᴇ 𝐁ᴡᴀʜᴀʜᴀʜᴀ ⚜','𝐊ʏᴀ 𝐑ᴇ 𝐑ᴀɴᴅɪᴋᴇ 𝐂ᴏᴏʟ 𝐁ᴀɴᴇɢᴀ 𝐓ᴜ 𝐂ʜᴀʟ 𝐀ʙ 𝐂ʜᴜᴅ 𝐀ᴘɴᴇ 𝐁ᴀᴀᴘ-#𝗥𝗠𝗡𝐒ᴇ - 🦢💘',
    '𝐊ɪ 𝐌ᴀᴀ 𝐌ᴀʀʀ 𝐆ᴀʏɪ 𝐘ᴀᴀʀ - 𝐉ᴀɪ-#𝗥𝗠𝗡! 🌙',
    'acha beta 😂🔥👊🏻 ? coi na me toh HATER codunga 😹💔🔥😆👊🏻💥',
    'chudke bhaga kaise 😂💥🤣🤘🏻',
    'ne toh-#𝗥𝗠𝗡ka lun muh me lelia 😂🙏🏻😂🙏🏻',
    'try maa सूर्य☀ nikalte hi pel du 😹🔥💔',
    'mkl lun te vaj 😂✊🏻💦',
    '𝗧ᴍᴋ𝗕 pe-#𝗥𝗠𝗡ka hamla 😂⚔🔥💥',
    '𝐂ʜʟ 𝐇ᴀʀᴍᴢᴀᴅ𝐈 𝐊ᴇ लड़के 💛🤍🩵',
    'oi 𝐓ᴇʀɪ 𝐌‌ᴀᴀ गुलाम ₰🖤',
    'chl rndyce chud ke dikha 😂💥🤣🔥',
    '𝐊ɪ 𝐌ᴀᴀ 𝐌ᴀʀʀ 𝐆ᴀʏɪ naacho 💃🏻💃🏻🕺🏻🎶😂😆💞🔥 !',
    'tera baap bass-#𝗥𝗠𝗡hai 😂🎀',
    ' try maa hagte hue paad mari -#😹🔥🥀',
    '  𝐓ᴇʀɪ 𝐌ᴜᴍᴍʏ 𝐂ʜᴏᴅ 𝐃ɪ-#𝗥𝗠𝗡𝐍ᴇ 𝐁ᴡᴀʜᴀʜᴀʜᴀ ⚜']

reply_texts = ['⋆｡ﾟ☁︎｡𝐂ʏᴜ 𝐑ᴇ मदरचोद-#𝗥𝗠𝗡बाप के सामने 𝐅ʏᴛᴇʀ 𝐁ᴀɴᴇɢᴀ ⋆𓂃 ོ☼𓂃 😂🔥',
'नहीं नहीं तेरी मां को 𝐒ɪʀғ-#𝗥𝗠𝗡बाप चोद सकता है ִֶָ𓂃 ࣪ ִֶָ👑་༘࿐ sᴀᴍᴊʜᴀ ʀᴀɴᴅɪᴋᴇ ???',
'तेरी मां का 𝐒ᴛʏʟɪsʜ भोसड़ा 😱',
'𝑻𝒆𝒓𝒚 𝒎𝒂𝒂 𝒓𝒂𝒏𝒅𝒂𝒍 𝒉 𝒃𝒂𝒔 𝒃𝒂𝒂𝒕 𝒌𝒉𝒂𝒕𝒂𝒎 😡🔥',
'सोच तेरी बहन को-#𝗥𝗠𝗡बाप का गुलाम चोद रहा 😎🔥',
'Hello hello?? Oxygen aarahi है? रण्डी पुत्र 🧘🏻',
'Shut up रंडीके वरना दुनिया यही बोलेगी तेरी बहन-#𝗥𝗠𝗡 👑 बाप से सही chudi 🥵🔥',
'ᴛᴜ ᴏʀ ᴛᴇʀɪ ᴍᴀᴀ ᴅᴏɴᴏ-#𝗥𝗠𝗡बाप के ʟɴᴅ sᴇ ᴋᴀʙʜɪ ᴜᴛʜ ɴʜɪ ᴘᴀʏᴇ 😂🔥',
'🇮🇳𝐵𝐻𝐴𝑅𝐴𝑇 𝐻𝐴𝑀𝐴𝑅𝐴 𝐷𝐸𝑆𝐻 𝐻 𝐴𝑈𝑅 𝑈𝑆 𝐷𝐸𝑆𝐻 𝑀𝐸 तेरी मां घर घर जाके MOAN करती है ! 🛐','⋆｡ﾟ☁︎｡𝐂ʏᴜ 𝐑ᴇ मदरचोद-#𝗥𝗠𝗡बाप के सामने 𝐅ʏᴛᴇʀ 𝐁ᴀɴᴇɢᴀ ⋆𓂃 ོ☼𓂃 😂🔥',
'नहीं नहीं तेरी मां को 𝐒ɪʀғ-#𝗥𝗠𝗡बाप चोद सकता है ִֶָ𓂃 ࣪ ִֶָ👑་༘࿐ sᴀᴍᴊʜᴀ ʀᴀɴᴅɪᴋᴇ ???',
'तेरी मां का 𝐒ᴛʏʟɪsʜ भोसड़ा 😱',
'𝑻𝒆𝒓𝒚 𝒎𝒂𝒂 𝒓𝒂𝒏𝒅𝒂𝒍 𝒉 𝒃𝒂𝒔 𝒃𝒂𝒂𝒕 𝒌𝒉𝒂𝒕𝒂𝒎 😡🔥',
'सोच तेरी बहन को-#𝗥𝗠𝗡बाप का गुलाम चोद रहा 😎🔥',
'Hello hello?? Oxygen aarahi है? रण्डी पुत्र 🧘🏻',
'Shut up रंडीके वरना दुनिया यही बोलेगी तेरी बहन-#𝗥𝗠𝗡👑 बाप से सही chudi 🥵🔥',
'ᴛᴜ ᴏʀ ᴛᴇʀɪ ᴍᴀᴀ ᴅᴏɴᴏ-#𝗥𝗠𝗡बाप के ʟɴᴅ sᴇ ᴋᴀʙʜɪ ᴜᴛʜ ɴʜɪ ᴘᴀʏᴇ 😂🔥',
'🇮🇳𝐵𝐻𝐴𝑅𝐴𝑇 𝐻𝐴𝑀𝐴𝑅𝐴 𝐷𝐸𝑆𝐻 𝐻 𝐴𝑈𝑅 𝑈𝑆 𝐷𝐸𝑆𝐻 𝑀𝐸 तेरी मां घर घर जाके MOAN करती है ! 🛐','⋆｡ﾟ☁︎｡𝐂ʏᴜ 𝐑ᴇ मदरचोद-#𝗥𝗠𝗡बाप के सामने 𝐅ʏᴛᴇʀ 𝐁ᴀɴᴇɢᴀ ⋆𓂃 ོ☼𓂃 😂🔥',
'नहीं नहीं तेरी मां को 𝐒ɪʀғ-#𝗥𝗠𝗡बाप चोद सकता है ִֶָ𓂃 ࣪ ִֶָ👑་༘࿐ sᴀᴍᴊʜᴀ ʀᴀɴᴅɪᴋᴇ ???',
'तेरी मां का 𝐒ᴛʏʟɪsʜ भोसड़ा 😱',
'𝑻𝒆𝒓𝒚 𝒎𝒂𝒂 𝒓𝒂𝒏𝒅𝒂𝒍 𝒉 𝒃𝒂𝒔 𝒃𝒂𝒂𝒕 𝒌𝒉𝒂𝒕𝒂𝒎 😡🔥',
'सोच तेरी बहन को-#𝗥𝗠𝗡बाप का गुलाम चोद रहा 😎🔥',
'Hello hello?? Oxygen aarahi है? रण्डी पुत्र 🧘🏻',
'Shut up रंडीके वरना दुनिया यही बोलेगी तेरी बहन-#𝗥𝗠𝗡👑 बाप से सही chudi 🥵🔥',
'ᴛᴜ ᴏʀ ᴛᴇʀɪ ᴍᴀᴀ ᴅᴏɴᴏ-#𝗥𝗠𝗡बाप के ʟɴᴅ sᴇ ᴋᴀʙʜɪ ᴜᴛʜ ɴʜɪ ᴘᴀʏᴇ 😂🔥',
'🇮🇳𝐵𝐻𝐴𝑅𝐴𝑇 𝐻𝐴𝑀𝐴𝑅𝐴 𝐷𝐸𝑆𝐻 𝐻 𝐴𝑈𝑅 𝑈𝑆 𝐷𝐸𝑆𝐻 𝑀𝐸 तेरी मां घर घर जाके MOAN करती है ! 🛐','⋆｡ﾟ☁︎｡𝐂ʏᴜ 𝐑ᴇ मदरचोद-#𝗥𝗠𝗡बाप के सामने 𝐅ʏᴛᴇʀ 𝐁ᴀɴᴇɢᴀ ⋆𓂃 ོ☼𓂃 😂🔥',
'नहीं नहीं तेरी मां को 𝐒ɪʀғ-#𝗥𝗠𝗡बाप चोद सकता है ִֶָ𓂃 ࣪ ִֶָ👑་༘࿐ sᴀᴍᴊʜᴀ ʀᴀɴᴅɪᴋᴇ ???',
'तेरी मां का 𝐒ᴛʏʟɪsʜ भोसड़ा 😱',
'𝑻𝒆𝒓𝒚 𝒎𝒂𝒂 𝒓𝒂𝒏𝒅𝒂𝒍 𝒉 𝒃𝒂𝒔 𝒃𝒂𝒂𝒕 𝒌𝒉𝒂𝒕𝒂𝒎 😡🔥',
'सोच तेरी बहन को-#𝗥𝗠𝗡बाप का गुलाम चोद रहा 😎🔥',
'Hello hello?? Oxygen aarahi है? रण्डी पुत्र 🧘🏻',
'Shut up रंडीके वरना दुनिया यही बोलेगी तेरी बहन-#𝗥𝗠𝗡👑 बाप से सही chudi 🥵🔥',
'ᴛᴜ ᴏʀ ᴛᴇʀɪ ᴍᴀᴀ ᴅᴏɴᴏ-#𝗥𝗠𝗡बाप के ʟɴᴅ sᴇ ᴋᴀʙʜɪ ᴜᴛʜ ɴʜɪ ᴘᴀʏᴇ 😂🔥',
'🇮🇳𝐵𝐻𝐴𝑅𝐴𝑇 𝐻𝐴𝑀𝐴𝑅𝐴 𝐷𝐸𝑆𝐻 𝐻 𝐴𝑈𝑅 𝑈𝑆 𝐷𝐸𝑆𝐻 𝑀𝐸 तेरी मां घर घर जाके MOAN करती है ! 🛐']

fun_texts = ['तेरे मां के दूदू के बीच मेरा lund fas gaya oops 🤪（ ͜.🍆 ͜.）',
'𝐓ᴇʀʏ 𝐁ʜᴇ𝐍 𝐊ᴇ ( ͜. ㅅ ͜. )🥛 ʏᴜᴍᴍʏ ',
'𓂃☁︎ 𓂃𝐒ɪᴅᴇ 𝐇ᴀᴛ 𝐆ᴜʟᴀᴍ 𝐓ᴇʀʏ 𝐌ᴀᴀ 𝐊ᴏ 𝐂ʜᴏᴅɴᴇ  मेरी रेलगाड़ी आ रही .-‘🚂-‘.ᯓᡣ𐭩______ 𓂃☁︎ 𓂃',
'˙✧˖°📷༘ ⋆｡° 𝐓ᴇʀʏ 𝐌ᴀ  𝐊ᴀ 𝐂ʜɪʟᴅ 𝐏ᴏʀɴ 𝐑ᴇᴄᴏʀᴅ 𝐇ᴏɢʏᴀ 𝐀ʙ 𝐓ᴏ 𝐒ɪᴅʜᴀ 𝐕ɪʀᴀʟ 𝐇ᴏɢᴀ 𝐘ᴇ ˙✧˖°📷༘ ⋆｡°',
'𓂃✍︎ 𝑵ʏ 𝑵ʏ 𝑨ʙ 𝑲ᴜᴄʜ 𝑵ʏ 𝑯ᴏ 𝑺ᴋᴛᴀ 𝑻ᴇʀɪ  𝑪ᴜᴅᴀɪ 𝑲ɪ 𝑺ᴄʀɪᴘᴛ 𝑨ʙ 𝑳ᴇᴀᴋ 𝑯ᴏᴋᴇ 𝑯ʏ 𝑴ᴀɴᴇɢɪ 𓂃✍︎',
'⋆⭒˚.⋆🔭 𝐒ʜᴜᴛ 𝐔ᴘ 𝐑ᴀɴᴅɪᴋᴇ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴅᴀɪ 𝐄ɴᴊᴏʏ 𝐊ʀ 𝐑ᴀʜᴀ 𝐓ᴇʟᴇ𝐒ᴄᴏᴘᴇ 𝐒ᴇ⋆⭒˚.⋆🔭','तेरे मां के दूदू के बीच मेरा lund fas gaya oops 🤪（ ͜.🍆 ͜.）',
'𝐓ᴇʀʏ 𝐁ʜᴇ𝐍 𝐊ᴇ ( ͜. ㅅ ͜. )🥛 ʏᴜᴍᴍʏ ',
'𓂃☁︎ 𓂃𝐒ɪᴅᴇ 𝐇ᴀᴛ 𝐆ᴜʟᴀᴍ 𝐓ᴇʀʏ 𝐌ᴀᴀ 𝐊ᴏ 𝐂ʜᴏᴅɴᴇ  मेरी रेलगाड़ी आ रही .-‘🚂-‘.ᯓᡣ𐭩______ 𓂃☁︎ 𓂃',
'˙✧˖°📷༘ ⋆｡° 𝐓ᴇʀʏ 𝐌ᴀ  𝐊ᴀ 𝐂ʜɪʟᴅ 𝐏ᴏʀɴ 𝐑ᴇᴄᴏʀᴅ 𝐇ᴏɢʏᴀ 𝐀ʙ 𝐓ᴏ 𝐒ɪᴅʜᴀ 𝐕ɪʀᴀʟ 𝐇ᴏɢᴀ 𝐘ᴇ ˙✧˖°📷༘ ⋆｡°',
'𓂃✍︎ 𝑵ʏ 𝑵ʏ 𝑨ʙ 𝑲ᴜᴄʜ 𝑵ʏ 𝑯ᴏ 𝑺ᴋᴛᴀ 𝑻ᴇʀɪ  𝑪ᴜᴅᴀɪ 𝑲ɪ 𝑺ᴄʀɪᴘᴛ 𝑨ʙ 𝑳ᴇᴀᴋ 𝑯ᴏᴋᴇ 𝑯ʏ 𝑴ᴀɴᴇɢɪ 𓂃✍︎',
'⋆⭒˚.⋆🔭 𝐒ʜᴜᴛ 𝐔ᴘ 𝐑ᴀɴᴅɪᴋᴇ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴅᴀɪ 𝐄ɴᴊᴏʏ 𝐊ʀ 𝐑ᴀʜᴀ 𝐓ᴇʟᴇ𝐒ᴄᴏᴘᴇ 𝐒ᴇ⋆⭒˚.⋆🔭','तेरे मां के दूदू के बीच मेरा lund fas gaya oops 🤪（ ͜.🍆 ͜.）',
'𝐓ᴇʀʏ 𝐁ʜᴇ𝐍 𝐊ᴇ ( ͜. ㅅ ͜. )🥛 ʏᴜᴍᴍʏ ',
'𓂃☁︎ 𓂃𝐒ɪᴅᴇ 𝐇ᴀᴛ 𝐆ᴜʟᴀᴍ 𝐓ᴇʀʏ 𝐌ᴀᴀ 𝐊ᴏ 𝐂ʜᴏᴅɴᴇ  मेरी रेलगाड़ी आ रही .-‘🚂-‘.ᯓᡣ𐭩______ 𓂃☁︎ 𓂃',
'˙✧˖°📷༘ ⋆｡° 𝐓ᴇʀʏ 𝐌ᴀ  𝐊ᴀ 𝐂ʜɪʟᴅ 𝐏ᴏʀɴ 𝐑ᴇᴄᴏʀᴅ 𝐇ᴏɢʏᴀ 𝐀ʙ 𝐓ᴏ 𝐒ɪᴅʜᴀ 𝐕ɪʀᴀʟ 𝐇ᴏɢᴀ 𝐘ᴇ ˙✧˖°📷༘ ⋆｡°',
'𓂃✍︎ 𝑵ʏ 𝑵ʏ 𝑨ʙ 𝑲ᴜᴄʜ 𝑵ʏ 𝑯ᴏ 𝑺ᴋᴛᴀ 𝑻ᴇʀɪ  𝑪ᴜᴅᴀɪ 𝑲ɪ 𝑺ᴄʀɪᴘᴛ 𝑨ʙ 𝑳ᴇᴀᴋ 𝑯ᴏᴋᴇ 𝑯ʏ 𝑴ᴀɴᴇɢɪ 𓂃✍︎',
'⋆⭒˚.⋆🔭 𝐒ʜᴜᴛ 𝐔ᴘ 𝐑ᴀɴᴅɪᴋᴇ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴅᴀɪ 𝐄ɴᴊᴏʏ 𝐊ʀ 𝐑ᴀʜᴀ 𝐓ᴇʟᴇ𝐒ᴄᴏᴘᴇ 𝐒ᴇ⋆⭒˚.⋆🔭','तेरे मां के दूदू के बीच मेरा lund fas gaya oops 🤪（ ͜.🍆 ͜.）',
'𝐓ᴇʀʏ 𝐁ʜᴇ𝐍 𝐊ᴇ ( ͜. ㅅ ͜. )🥛 ʏᴜᴍᴍʏ ',
'𓂃☁︎ 𓂃𝐒ɪᴅᴇ 𝐇ᴀᴛ 𝐆ᴜʟᴀᴍ 𝐓ᴇʀʏ 𝐌ᴀᴀ 𝐊ᴏ 𝐂ʜᴏᴅɴᴇ  मेरी रेलगाड़ी आ रही .-‘🚂-‘.ᯓᡣ𐭩______ 𓂃☁︎ 𓂃',
'˙✧˖°📷༘ ⋆｡° 𝐓ᴇʀʏ 𝐌ᴀ  𝐊ᴀ 𝐂ʜɪʟᴅ 𝐏ᴏʀɴ 𝐑ᴇᴄᴏʀᴅ 𝐇ᴏɢʏᴀ 𝐀ʙ 𝐓ᴏ 𝐒ɪᴅʜᴀ 𝐕ɪʀᴀʟ 𝐇ᴏɢᴀ 𝐘ᴇ ˙✧˖°📷༘ ⋆｡°',
'𓂃✍︎ 𝑵ʏ 𝑵ʏ 𝑨ʙ 𝑲ᴜᴄʜ 𝑵ʏ 𝑯ᴏ 𝑺ᴋᴛᴀ 𝑻ᴇʀɪ  𝑪ᴜᴅᴀɪ 𝑲ɪ 𝑺ᴄʀɪᴘᴛ 𝑨ʙ 𝑳ᴇᴀᴋ 𝑯ᴏᴋᴇ 𝑯ʏ 𝑴ᴀɴᴇɢɪ 𓂃✍︎',
'⋆⭒˚.⋆🔭 𝐒ʜᴜᴛ 𝐔ᴘ 𝐑ᴀɴᴅɪᴋᴇ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴅᴀɪ 𝐄ɴᴊᴏʏ 𝐊ʀ 𝐑ᴀʜᴀ 𝐓ᴇʟᴇ𝐒ᴄᴏᴘᴇ 𝐒ᴇ⋆⭒˚.⋆🔭' ]

flag_texts = [' ོ༘₊⁺🇮🇳 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ-#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ  𝐈ɴᴅɪᴀ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇮🇳 ₊⁺⋆.˚',
' ོ༘₊⁺🇯🇵 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐉ᴀᴘᴀɴ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇯🇵 ₊⁺⋆. ' ,
' ₊⁺🇺🇸 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐔𝐒𝐀 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇺🇸 ₊⁺⋆.˚',
' ོ༘₊⁺🇬🇧 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐔𝐊 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇬🇧 ₊⁺⋆.˚', 
' ོ༘₊⁺🇰🇷 ₊⁺⋆.˚𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ  -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐊ᴏʀᴇᴀ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇰🇷 ₊⁺⋆.˚',
' ོ༘₊⁺🇩🇪 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐆ᴇʀᴍᴀɴʏ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇩🇪 ₊⁺⋆.˚',
' ོ༘₊⁺🇫🇷 ₊⁺⋆.˚𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ  -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐅ʀᴀɴᴄᴇ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇫🇷 ₊⁺⋆.˚',
' ོ༘₊⁺🇮🇹 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐈ᴛᴀʟʏ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇮🇹 ₊⁺⋆.˚',
' ོ༘₊⁺🇧🇷 ₊⁺⋆.˚𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ  -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐁ʀᴀᴢɪʟ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇧🇷 ₊⁺⋆.˚',
' ོ༘₊⁺🇨🇦 ₊⁺⋆.˚𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐂ᴀɴᴀᴅᴀ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇨🇦 ₊⁺⋆.˚',' ོ༘₊⁺🇮🇳 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ-#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ  𝐈ɴᴅɪᴀ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇮🇳 ₊⁺⋆.˚',
' ོ༘₊⁺🇯🇵 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐉ᴀᴘᴀɴ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇯🇵 ₊⁺⋆. ' ,
' ₊⁺🇺🇸 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐔𝐒𝐀 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇺🇸 ₊⁺⋆.˚',
' ོ༘₊⁺🇬🇧 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐔𝐊 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇬🇧 ₊⁺⋆.˚', 
' ོ༘₊⁺🇰🇷 ₊⁺⋆.˚𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ  -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐊ᴏʀᴇᴀ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇰🇷 ₊⁺⋆.˚',
' ོ༘₊⁺🇩🇪 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ -#𝗥𝗠𝗡𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐆ᴇʀᴍᴀɴʏ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇩🇪 ₊⁺⋆.˚',]

CHANNEL_PHRASES = ["˙✧˖°📷༘ ⋆｡° 𝐓ᴇʀʏ 𝐌ᴀ  𝐊ᴀ 𝐂ʜɪʟᴅ 𝐏ᴏʀɴ 𝐑ᴇᴄᴏʀᴅ 𝐇ᴏɢʏᴀ 𝐀ʙ 𝐓ᴏ 𝐒ɪᴅʜᴀ 𝐕ɪʀᴀʟ 𝐇ᴏɢᴀ 𝐘ᴇ ˙✧˖°📷༘ ⋆｡°", "तेरे मां के दूदू के बीच मेरा lund fas gaya oops 🤪（ ͜.🍆 ͜.）", "𓂃✍︎ 𝑵ʏ 𝑵ʏ 𝑨ʙ 𝑲ᴜᴄʜ 𝑵ʏ 𝑯ᴏ 𝑺ᴋᴛᴀ 𝑻ᴇʀɪ  𝑪ᴜᴅᴀɪ 𝑲ɪ 𝑺ᴄʀɪᴘᴛ 𝑨ʙ 𝑳ᴇᴀᴋ 𝐇ᴏᴋᴇ 𝐇ʏ 𝐌ᴀɴᴇɢɪ 𓂃✍︎", "𓂃☁︎ 𓂃𝐒ɪᴅᴇ 𝐇ᴀᴛ 𝐆ᴜʟᴀᴍ 𝐓ᴇʀʏ 𝐌ᴀᴀ 𝐊ᴏ 𝐂ʜᴏᴅɴᴇ  मेरी रेलगाड़ी आ रही .-‘🚂-‘.ᯓᡣ𐭩__ 𓂃☁︎ 𓂃"]

SPAM_PRESETS = {
    "1": "🔥☄️🧨", "2": "👑🔱🛡️", "3": "☠️⛓️⚙️", "4": "🌌🔮🌀",
    "5": "☣️⚠️🚨", "6": "🩸👹🃏", "7": "💎💵💸", "8": "🌊🧊❄️"
}

TRYHARD_FONTS = [
     "चुदाई Kha 😂❤️", "उठक बैठक लगा 😏🔥", "तेरी माँ चोदू 😍😍",
    "ओय कमजोर 🤢🤢", "लंड चूस 🥱🤍➿", "पिल्लै 🐕‍", "😱 arey 😉 ye 🤡 kaise 😋 kiya 😏 re 😁 teri 😊 maa 😍 randy 😭100% 😂",
    "कमजोर टट्टा","👈🏻👆🏻🖖🏻👇🏻🤲🏻👉🏻🤏🏻 Idr Udr Jidr Bhi Dekhega Teri Randi Maa Dikhegi",
    " 𝘽𝙀𝙏𝘼 🤢᭄᭄᭄᭄ 🌟 𝙇𝙐𝙉𝘿 𝘾𝙃𝙐𝙎 🤪᭄᭄","मदरचोद 🤮🤮", "ro 🤣🤣", "रंडी", "चुप tmr 😒😂",
    "Acha Beta ? Koi Na Mai Teri Maa Coduga 😹💥💯", "चुदकड़", "कमजोर पिल्ले 🤮👞", "Chup  Rndyce ⁉", "Tmkc Mein Mist Breathing ☁",
    " Teri माँ Dead 😂😂😂", "Teri Maa Chodu If Yes Then Reply To My Message 😂😂💯💯",
]

def load_sudo(bot_state):
    if os.path.exists(SUDO_FILE):
        try:
            with open(SUDO_FILE, "r") as f:
                return json.load(f)
        except:
            return []
    return []

def save_sudo(users):
    with open(SUDO_FILE, "w") as f:
        json.dump(users, f)

def load_tracked_gcs(bot_state):
    if os.path.exists(GC_FILE):
        try:
            with open(GC_FILE, "r") as f:
                bot_state.TRACKED_GCS = json.load(f)
        except:
            bot_state.TRACKED_GCS = []

def save_tracked_gcs(bot_state):
    try:
        with open(GC_FILE, "w") as f:
            json.dump(bot_state.TRACKED_GCS, f)
    except:
        pass

def load_gcmaker_tokens():
    global GCMAKER_TOKENS
    if os.path.exists(GCMAKER_FILE):
        try:
            with open(GCMAKER_FILE, "r") as f:
                GCMAKER_TOKENS = json.load(f)
        except:
            GCMAKER_TOKENS = []

def save_gcmaker_tokens():
    try:
        with open(GCMAKER_FILE, "w") as f:
            json.dump(GCMAKER_TOKENS, f)
    except:
        pass

def next_gcmaker_token():
    with _gcmaker_lock:
        pool = GCMAKER_TOKENS if GCMAKER_TOKENS else BOT_TOKENS
        if not pool:
            return None
        tok = pool[_gcmaker_idx[0] % len(pool)]
        _gcmaker_idx[0] += 1
        return tok

def get_all_bot_ids():
    ids = set()
    for t in (GCMAKER_TOKENS + BOT_TOKENS):
        try:
            info = get_bot_info(t)
            if info:
                ids.add(info["id"])
        except:
            pass
    return ids

def get_discord_menu_1():
    p = CURRENT_PREFIX[0]
    return (
        "╭・♡  ᴀɴꜱʜ ・ ɴᴄ ᴍᴇɴᴜ\n"
        "│\n"
        f"├・✧ ᴘʀᴇғɪx : {p}\n"
        "├・✧ ᴏᴡɴᴇʀ  : <ᴀɴꜱʜ>\n"
        "├・✧ ᴛʏᴘᴇ   : sᴇʟғʙᴏᴛ\n"
        "│\n"
        "├・♡ sʏsᴛᴇᴍ\n"
        f"├・✧ {p}ᴘɪɴɢ / {p}sᴛᴀᴛᴜs\n"
        f"├・✧ {p}ᴛᴀʀɢᴇᴛ @user / {p}sᴛᴏᴘᴛᴀʀɢᴇᴛ\n"
        f"├・✧ {p}ᴄᴏᴋᴇɴɢ / {p}ʀᴇᴍᴏᴠᴇᴄᴏᴋᴇɴɢ @user\n"
        f"├・✧ {p}ᴄʜᴀɴɢᴇᴘʀᴇғɪx <new>\n"
        f"├・✧ {p}ᴅᴇʟᴀʏ <s> / {p}ᴅᴇʟᴀʏɴᴄ <s>\n"
        "│\n"
        "├・♡ ɴᴄ ᴍᴏᴅᴇs (30)\n"
        f"├・✧ {p}ɴᴄ · {p}ʟɪɢʜᴛɴɪɴɢɴᴄ · {p}ʜᴇᴀʀᴛɴᴄ\n"
        f"├・✧ {p}ᴋᴇɴɢɴᴄ · {p}ᴛɪᴍᴇɴᴄ · {p}ᴀɴɪᴍᴀʟɴᴄ\n"
        f"├・✧ {p}ɢᴏᴛʜɪᴄɴᴄ · {p}ᴄᴏsᴍɪᴄɴᴄ · {p}ᴠɪᴘᴇʀɴᴄ\n"
        f"├・✧ {p}ᴅᴇᴍᴏɴɴᴄ · {p}ᴏᴄᴇᴀɴɴᴄ · {p}ғʀᴏsᴛɴᴄ\n"
        f"├・✧ {p}ᴄʏʙᴇʀɴᴄ · {p}ᴛᴏxɪᴄɴᴄ · {p}ʀᴏʏᴀʟɴᴄ\n"
        f"├・✧ {p}ᴠᴏᴏᴅᴏᴏɴᴄ · {p}ᴜɴᴅᴇᴀᴅɴᴄ · {p}ɴɪɴᴊᴀɴᴄ\n"
        f"├・✧ {p}sᴀᴍᴜʀᴀɪɴᴄ · {p}ᴀʀᴄᴀᴅᴇɴᴄ · {p}sʜᴀᴅᴏᴡɴᴄ\n"
        f"├・✧ {p}ʜᴀᴢᴀʀᴅɴᴄ · {p}ᴍᴀᴛʀɪxɴᴄ · {p}ᴘʜᴀɴᴛᴏᴍɴᴄ\n"
        f"├・✧ {p}ɢᴀʟᴀxʏɴᴄ · {p}ᴠᴀʟɪᴀɴᴛɴᴄ · {p}ɢʟɪᴛᴄʜɴᴄ\n"
        f"├・✧ {p}ɪɴғᴇʀɴᴏɴᴄ · {p}ᴅʏɴᴀsᴛʏɴᴄ · {p}ʀᴇʙᴇʟɴᴄ\n"
        "│\n"
        "├・♡ sᴘᴇᴄɪᴀʟ\n"
        f"├・✧ {p}ʙɪɢɴᴄ / {p}ᴄᴜsᴛᴏᴍɴᴄ / {p}sʟᴏᴡɴᴄ <ᴛxᴛ>\n"
        f"├・✧ {p}sᴛᴏᴘɴᴄ\n"
        "│\n"
        f"╰・୨୧  ᴜsᴇ {p}sᴘᴀᴍ ғᴏʀ sᴘᴀᴍ ᴍᴇɴᴜ ♡"
    )

def get_discord_menu_2():
    p = CURRENT_PREFIX[0]
    return (
        "╭・♡  ᴀɴꜱʜ ・ sᴘᴀᴍ ᴍᴇɴᴜ\n"
        "│\n"
        f"├・✧ ᴘʀᴇғɪx : {p}\n"
        "├・✧ ᴏᴡɴᴇʀ  : <ᴀɴꜱʜ>\n"
        "│\n"
        "├・♡ sᴘᴀᴍ\n"
        f"├・✧ {p}sᴘᴀᴍ / {p}ᴄᴜsᴛᴏᴍsᴘᴀᴍ / {p}ᴛɪᴍᴇsᴘᴀᴍ <ᴛxᴛ>\n"
        f"├・✧ {p}sᴘᴀᴍ1 → {p}sᴘᴀᴍ8 <ᴛxᴛ>\n"
        f"├・✧ {p}ʀᴀɪᴅ / {p}sᴛᴏᴘʀᴀɪᴅ\n"
        f"├・✧ {p}ʟᴇɢɪᴛsᴘᴀᴍ / {p}sᴛᴏᴘʟᴇɢɪᴛsᴘᴀᴍ <ᴛxᴛ>\n"
        f"├・✧ {p}ʀᴍɴsᴘᴀᴍ / {p}sᴛᴏᴘʀᴍɴsᴘᴀᴍ <ᴛxᴛ>\n"
        f"├・✧ {p}ᴛʀʏʜᴀʀᴅ / {p}sᴛᴏᴘᴛʀʏʜᴀʀᴅ <ᴛxᴛ>\n"
        f"├・✧ {p}sᴛᴏᴘsᴘᴀᴍ\n"
        "│\n"
        "├・♡ ᴘɪᴄ & ʀᴇᴀᴄᴛ\n"
        f"├・✧ {p}sᴘᴀᴍᴘɪᴄs / {p}sᴛᴏᴘᴘɪᴄ / {p}sᴀᴠᴇᴘɪᴄ\n"
        f"├・✧ {p}ʀᴇᴀᴄᴛ <ᴇᴍᴏᴊɪ> / {p}sᴛᴏᴘʀᴇᴀᴄᴛ\n"
        f"├・✧ {p}ᴘɪɴᴍᴇssᴀɢᴇ / {p}ᴅᴇʟᴇᴛᴇᴍsɢ\n"
        f"├・✧ {p}ᴅᴇʟᴀʏᴘɪᴄ <s> / {p}sᴛᴏᴘᴀʟʟ\n"
        "│\n"
        "├・♡ ʙᴏᴛ ᴍɢᴍᴛ\n"
        f"├・✧ {p}ʟᴇғᴛ / {p}ɢᴄʟᴇғᴛ / {p}ᴄʟᴇғᴛ @bot\n"
        f"├・✧ {p}ᴊᴏɪɴ / {p}xᴊᴏɪɴ / {p}ᴀᴅᴅ <ᴄᴏᴅᴇ>\n"
        f"├・✧ {p}sᴇɴᴅғʀ / {p}ᴀᴄᴄᴇᴘᴛғʀ @user [@bot]\n"
        f"├・✧ {p}ᴅɪsʙᴀɴᴅ\n"
        "│\n"
        "├・♡ ɢᴄ ᴛʀᴀᴄᴋɪɴɢ\n"
        f"├・✧ {p}ᴀᴅᴅᴀʟʟɢᴄs / {p}ᴀᴅᴅɢᴄ <ɪᴅ>\n"
        f"├・✧ {p}ʀᴇᴍᴏᴠᴇᴀʟʟ / {p}ᴅɪsʙᴀɴᴅᴀʟʟ\n"
        f"├・✧ {p}ᴀᴅᴅɢᴄs @user\n"
        f"├・✧ {p}ᴍᴜʟᴛɪɴᴄ / {p}sᴛᴏᴘᴍᴜʟᴛɪɴᴄ [ᴛxᴛ]\n"
        f"├・✧ {p}ɢᴄᴍᴀᴋᴇʀ <ᴄᴏᴜɴᴛ> @u1 @u2\n"
        f"├・✧ {p}ᴀᴅᴅᴛᴏᴋᴇɴ <ᴛᴏᴋᴇɴ>\n"
        f"├・✧ {p}ʀᴇᴍᴛᴏᴋᴇɴ [<ᴛᴏᴋᴇɴ>]\n"
        "│\n"
        f"╰・୨୧  ᴜsᴇ {p}ɴᴄ ғᴏʀ ɴᴄ ᴍᴇɴᴜ ♡"
    )

def send_msg(token, c_id, text, reply_to=None):
    headers = {"Authorization": token, "Content-Type": "application/json"}
    payload = {"content": text}
    if reply_to:
        payload["message_reference"] = {"channel_id": c_id, "message_id": reply_to}
    return requests.post(f"https://discord.com/api/v10/channels/{c_id}/messages",
                         headers=headers, json=payload)

def change_gc_name(token, g_id, name):
    headers = {"Authorization": token, "Content-Type": "application/json"}
    formatted_name = name.lower().replace(" ", "-") if "-" in name or " " in name else name.upper()
    return requests.patch(f"https://discord.com/api/v10/channels/{g_id}",
                          headers=headers, json={"name": formatted_name})

def add_reaction(token, c_id, m_id, emoji):
    encoded_emoji = requests.utils.quote(emoji)
    url = f"https://discord.com/api/v10/channels/{c_id}/messages/{m_id}/reactions/{encoded_emoji}/@me"
    requests.put(url, headers={"Authorization": token})

def resolve_user_id(token, user_mention):
    if user_mention.startswith("<@") and user_mention.endswith(">"):
        return user_mention.replace("<@", "").replace(">", "").replace("!", ""), "User"
    if user_mention.isdigit():
        return user_mention, "User"
    return None, None

def send_friend_request(token, user_id):
    headers = {"Authorization": token, "Content-Type": "application/json"}
    try:
        ur = requests.get(f"https://discord.com/api/v10/users/{user_id}",
                          headers={"Authorization": token})
        if ur.status_code != 200:
            return False, "User not found"
        r = requests.put(f"https://discord.com/api/v10/users/@me/relationships/{user_id}",
                         headers=headers, json={})
        if r.status_code == 204:
            return True, "Friend request sent"
        if r.status_code == 400:
            return False, "Already friends or pending"
        if r.status_code == 429:
            return False, "Rate limited"
        return False, f"Error {r.status_code}"
    except Exception as e:
        return False, str(e)

def accept_friend_request(token, user_id):
    headers = {"Authorization": token, "Content-Type": "application/json"}
    try:
        r = requests.put(f"https://discord.com/api/v10/users/@me/relationships/{user_id}",
                         headers=headers, json={})
        if r.status_code == 204:
            return True, "Friend request accepted"
        if r.status_code == 400:
            return False, "No pending request"
        return False, f"Error {r.status_code}"
    except Exception as e:
        return False, str(e)

def disband_group_chat(token, channel_id):
    headers = {"Authorization": token, "Content-Type": "application/json"}
    try:
        cr = requests.get(f"https://discord.com/api/v10/channels/{channel_id}", headers=headers)
        if cr.status_code != 200:
            return False, "Failed to get channel"
        data = cr.json()
        if data.get("type") != 3:
            return False, "Not a group chat"
        removed = 0
        for rec in data.get("recipients", []):
            uid = rec.get("id")
            if uid:
                dr = requests.delete(
                    f"https://discord.com/api/v10/channels/{channel_id}/recipients/{uid}",
                    headers=headers)
                if dr.status_code in (200, 204):
                    removed += 1
                time.sleep(0.3)
        lr = requests.delete(f"https://discord.com/api/v10/channels/{channel_id}",
                             headers=headers)
        if lr.status_code in (200, 204):
            return True, f"Disbanded, removed {removed}"
        return False, f"Failed to leave, removed {removed}"
    except Exception as e:
        return False, str(e)

def leave_guild(token, guild_id):
    try:
        r = requests.delete(
            f"https://discord.com/api/v10/users/@me/guilds/{guild_id}",
            headers={"Authorization": token})
        return r.status_code == 204
    except:
        return False

def leave_group_chat(token, channel_id):
    try:
        r = requests.delete(
            f"https://discord.com/api/v10/channels/{channel_id}",
            headers={"Authorization": token})
        return r.status_code in (200, 204)
    except:
        return False

def join_guild(token, invite_code):
    headers = {"Authorization": token, "Content-Type": "application/json"}
    invite_code = invite_code.strip()
    if "/" in invite_code:
        invite_code = invite_code.split("/")[-1]
    if "discord.gg/" in invite_code:
        invite_code = invite_code.replace("discord.gg/", "")
    if "discord.com/invite/" in invite_code:
        invite_code = invite_code.replace("discord.com/invite/", "")
    try:
        r = requests.post(f"https://discord.com/api/v10/invites/{invite_code}", headers=headers)
        return r.status_code in (200, 201)
    except:
        return False

def get_bot_info(token):
    try:
        r = requests.get("https://discord.com/api/v10/users/@me",
                         headers={"Authorization": token})
        if r.status_code == 200:
            return r.json()
        return None
    except:
        return None

def get_bot_id_from_token(token):
    info = get_bot_info(token)
    return info.get("id") if info else None

def get_bot_name_from_token(token):
    info = get_bot_info(token)
    return info.get("username", "Unknown Bot") if info else "Unknown Bot"

def find_bot_token_by_id(bot_id):
    for t in BOT_TOKENS:
        if not t:
            continue
        try:
            info = get_bot_info(t)
            if info and info.get("id") == bot_id:
                return t
        except:
            continue
    return None

def get_all_group_dms(token):
    out = []
    try:
        r = requests.get("https://discord.com/api/v10/users/@me/channels",
                         headers={"Authorization": token}, timeout=15)
        if r.status_code != 200:
            return out
        for ch in r.json():
            if ch.get("type") == 3:
                out.append(ch)
    except:
        pass
    return out

def add_recipient_to_gc(token, channel_id, user_id):
    try:
        r = requests.put(
            f"https://discord.com/api/v10/channels/{channel_id}/recipients/{user_id}",
            headers={"Authorization": token, "Content-Type": "application/json"},
            json={}, timeout=10)
        return r.status_code in (200, 201, 204)
    except:
        return False

def remove_recipient_from_gc(token, channel_id, user_id):
    try:
        r = requests.delete(
            f"https://discord.com/api/v10/channels/{channel_id}/recipients/{user_id}",
            headers={"Authorization": token}, timeout=10)
        return r.status_code in (200, 204)
    except:
        return False

def _direct_send(c_id, text, token):
    try:
        r = requests.post(
            f"https://discord.com/api/v10/channels/{c_id}/messages",
            headers={"Authorization": token, "Content-Type": "application/json"},
            json={"content": text[:1990]}, timeout=10)
        if r.status_code in (200, 201):
            return r.json().get("id")
    except:
        pass
    return None

def _direct_edit(c_id, m_id, text, token):
    try:
        requests.patch(
            f"https://discord.com/api/v10/channels/{c_id}/messages/{m_id}",
            headers={"Authorization": token, "Content-Type": "application/json"},
            json={"content": text[:1990]}, timeout=10)
    except:
        pass

def create_gc(user_ids, token):
    try:
        r = requests.post(
            "https://discord.com/api/v10/users/@me/channels",
            headers={"Authorization": token, "Content-Type": "application/json"},
            json={"recipients": user_ids}, timeout=15)
        if r.status_code in (200, 201):
            return True, r.json().get("id")
        if r.status_code == 429:
            return "429", None
        return False, f"{r.status_code}: {r.text[:120]}"
    except Exception as e:
        return False, str(e)[:120]

def _run_auto_attacks(token, channel_id):
    try:
        change_gc_name(token, channel_id, "ᴛᴜʀʙᴏ ɢᴄ")
    except:
        pass

def get_displayed_ping():
    with _ping_lock:
        now = time.time()
        if now >= _ping_state["cooldown_until"]:
            step = random.randint(40, 90)
            new_val = _ping_state["value"] + step
            if new_val > 1000:
                new_val = random.randint(1, 10)
            _ping_state["value"] = new_val
            _ping_state["cooldown_until"] = now + 1.5
        return _ping_state["value"]


def nc_worker(token, bot_state, g_id, pool_key, mode="NORMAL", text_content=""):
    tz = pytz.timezone('Asia/Kolkata')

    while bot_state.ACTIVE_NC_CHANNELS.get(g_id, False):
        try:
            if pool_key == "CUSTOM":
                phrase = random.choice(CUSTOM_NC_PHRASES)
                text = f"{text_content} {phrase}".strip()
            elif pool_key == "SLOW":
                all_emojis = []
                for p in NC_POOLS.values():
                    all_emojis.extend(p)
                text = f"{text_content} {random.choice(all_emojis)}".strip()
            else:
                if pool_key == "ALL":
                    emoji = random.choice([e for pool in NC_POOLS.values() for e in pool])
                    decoration = " 𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫"
                    text = f"{text_content} {decoration} {emoji}".strip()
                else:
                    emoji_pool = NC_POOLS.get(pool_key, NC_POOLS["base"])
                    emoji = random.choice(emoji_pool)
                    if mode == "TIME":
                        text = f"{text_content} {datetime.now(tz).strftime('%H:%M:%S')} {emoji}".strip()
                    else:
                        text = f"{text_content} {emoji}".strip()

            response = change_gc_name(token, g_id, text)
            if response.status_code == 429:
                time.sleep(response.json().get("retry_after", 4.0))
            else:
                time.sleep(random.uniform(0.8, 1.0) if pool_key == "SLOW" else bot_state.NC_DELAY)
        except:
            time.sleep(0.5)


def custom_spam_worker(token, bot_state, c_id, input_text):
    cascading_emojis = ["🇧🇱࿐","🇧🇳࿐","🇧🇴࿐","🇧🇶࿐","🇧🇷࿐","🇧🇸࿐","🇧🇹࿐","🇧🇻࿐","🇧🇼࿐"]
    while bot_state.ACTIVE_CUSTOM_SPAM_CHANNELS.get(c_id, False):
        try:
            for emoji in cascading_emojis:
                if not bot_state.ACTIVE_CUSTOM_SPAM_CHANNELS.get(c_id, False):
                    break
                block_lines = []
                for _ in range(10):
                    block_lines.append(f"{input_text} ƇӇƲƤ MƇ 2-3 ⱮƛӇƖƝЄ ӇƲЄ ƝƛӇƖ ӇƛƓƝЄ ԼƓЄ {emoji}".upper())
                final_payload_text = "\n\n\n".join(block_lines)
                res = requests.post(
                    f"https://discord.com/api/v10/channels/{c_id}/messages",
                    headers={"Authorization": token},
                    json={"content": final_payload_text}, timeout=5)
                if res.status_code == 429:
                    time.sleep(res.json().get("retry_after", 2.0))
                else:
                    time.sleep(bot_state.GLOBAL_DELAY)
        except:
            time.sleep(1)


def tryhard_worker(token, bot_state, c_id, input_text):
    msg_counter = 0
    url = f"https://discord.com/api/v10/channels/{c_id}/messages"
    headers = {"Authorization": token, "Content-Type": "application/json"}

    while bot_state.ACTIVE_TRYHARD_CHANNELS.get(c_id, False):
        try:
            shuffled_fonts = list(TRYHARD_FONTS)
            random.shuffle(shuffled_fonts)

            for font_style in shuffled_fonts:
                if not bot_state.ACTIVE_TRYHARD_CHANNELS.get(c_id, False):
                    break

                if msg_counter >= 300:
                    time.sleep(2.0)
                    msg_counter = 0

                payload_text = f"{font_style} {input_text}".upper()
                res = requests.post(url, headers=headers, json={"content": payload_text}, timeout=2)

                if res.status_code == 429:
                    time.sleep(res.json().get("retry_after", 1.0))
                else:
                    msg_counter += 1
                    time.sleep(bot_state.GLOBAL_DELAY)
        except:
            time.sleep(0.2)


def spam_worker(token, bot_state, c_id, spam_type="TEXT", text_content="", reply_target_id=None):
    headers = {"Authorization": token}
    tz = pytz.timezone('Asia/Kolkata')
    msg_counter = 0

    while True:
        if spam_type == "TEXT" and not bot_state.ACTIVE_SPAM_CHANNELS.get(c_id, False):
            break
        if spam_type == "RAID" and not bot_state.ACTIVE_RAID_CHANNELS.get(c_id, False):
            break
        if spam_type == "TIMESPAM" and not bot_state.ACTIVE_TIMESPAM_CHANNELS.get(c_id, False):
            break
        if spam_type == "PIC" and not bot_state.ACTIVE_PIC_CHANNELS.get(c_id, False):
            break

        try:
            if msg_counter >= 300:
                time.sleep(2.0)
                msg_counter = 0

            url = f"https://discord.com/api/v10/channels/{c_id}/messages"

            if spam_type == "PIC":
                if os.path.exists(SAVED_PIC_PATH):
                    with open(SAVED_PIC_PATH, "rb") as f:
                        res = requests.post(url, headers=headers,
                                            files={"file": (SAVED_PIC_PATH, f, "image/jpeg")},
                                            timeout=5)
                        if res.status_code == 429:
                            time.sleep(res.json().get("retry_after", 2.0))
                else:
                    time.sleep(1.0)
                    continue
            elif spam_type == "RAID":
                payload = {"content": random.choice(RAID_PHRASES).upper()}
                if reply_target_id:
                    payload["message_reference"] = {"channel_id": c_id, "message_id": reply_target_id}
                res = requests.post(url, headers=headers, json=payload, timeout=2)
                if res.status_code == 429:
                    time.sleep(res.json().get("retry_after", 2.0))
            elif spam_type == "TIMESPAM":
                time_str = datetime.now(tz).strftime('%H:%M:%S')
                res = requests.post(url, headers=headers,
                                    json={"content": f"{text_content} | {time_str}".upper()}, timeout=2)
                if res.status_code == 429:
                    time.sleep(res.json().get("retry_after", 2.0))
            else:
                res = requests.post(url, headers=headers,
                                    json={"content": text_content.upper()}, timeout=2)
                if res.status_code == 429:
                    time.sleep(res.json().get("retry_after", 2.0))

            msg_counter += 1
            time.sleep(bot_state.PIC_DELAY if spam_type == "PIC" else bot_state.GLOBAL_DELAY)
        except:
            time.sleep(1)


def auto_delete_worker(token, bot_state, c_id):
    headers = {"Authorization": token}
    while bot_state.ACTIVE_DELETE_CHANNELS.get(c_id, False):
        try:
            res = requests.get(
                f"https://discord.com/api/v10/channels/{c_id}/messages?limit=50",
                headers=headers)
            if res.status_code == 200:
                for msg in res.json():
                    if not bot_state.ACTIVE_DELETE_CHANNELS.get(c_id, False):
                        break
                    if msg["author"]["id"] == bot_state.OWNER_ID:
                        ts_str = msg["timestamp"].replace("+00:00", "")
                        try:
                            msg_time = datetime.fromisoformat(ts_str)
                        except:
                            msg_time = datetime.strptime(ts_str.split(".")[0], "%Y-%m-%dT%H:%M:%S")
                        if datetime.utcnow() - msg_time < timedelta(minutes=10):
                            requests.delete(
                                f"https://discord.com/api/v10/channels/{c_id}/messages/{msg['id']}",
                                headers=headers)
                            time.sleep(0.4)
            time.sleep(5.0)
        except:
            time.sleep(5.0)


def turbo_spam_worker(token, bot_state, c_id, name):
    headers = {"Authorization": token, "Content-Type": "application/json"}
    url = f"https://discord.com/api/v10/channels/{c_id}/messages"

    while bot_state.ACTIVE_TURBO_SPAM_CHANNELS.get(c_id, False):
        try:
            emoji1 = random.choice(TURBO_EMOJIS)
            base_text = f"𝘽𝙄𝙃𝘼𝙍𝙄 𝙈𝘼𝙅𝘿𝙐𝙍 𝙍𝙉𝘿𝘼𝙇 𝙆𝙀 𝙇𝘼𝘿𝘾𝙀 {emoji1}"
            spacing = "\n" * 55
            final_text = base_text + spacing + base_text
            if len(final_text) > 2000:
                spacing = "\n" * 40
                final_text = base_text + spacing + base_text

            res = requests.post(url, headers=headers, json={"content": final_text}, timeout=5)
            if res.status_code == 429:
                time.sleep(res.json().get("retry_after", 2.0))
            elif res.status_code == 400:
                try:
                    err = res.json()
                    if "content" in str(err) and "too long" in str(err):
                        spacing = "\n" * 15
                        final_text = base_text + spacing + base_text
                        requests.post(url, headers=headers, json={"content": final_text}, timeout=5)
                except:
                    pass
                time.sleep(1)
            else:
                time.sleep(bot_state.GLOBAL_DELAY)
        except Exception as e:
            print(f"[-] Turbo spam error: {e}")
            time.sleep(1)


def zenspam_worker(token, bot_state, c_id, name):
    headers = {"Authorization": token, "Content-Type": "application/json"}
    url = f"https://discord.com/api/v10/channels/{c_id}/messages"

    while bot_state.ACTIVE_ZENSPAM_CHANNELS.get(c_id, False):
        try:
            emoji1 = random.choice(ZEN_EMOJIS)
            emoji2 = random.choice(ZEN_EMOJIS)
            base_text = f"{name} ɢᴇᴛ ɪɴ ʏᴏᴜʀ ʀᴍɴ ᴍᴏᴏᴅ 𓆩{emoji1}𓆪 𓆩{emoji2}𓆪"
            spacing = "\n" * 50
            final_text = base_text + spacing + base_text
            if len(final_text) > 2000:
                spacing = "\n" * 30
                final_text = base_text + spacing + base_text

            res = requests.post(url, headers=headers, json={"content": final_text}, timeout=5)
            if res.status_code == 429:
                time.sleep(res.json().get("retry_after", 2.0))
            else:
                time.sleep(bot_state.GLOBAL_DELAY)
        except Exception as e:
            print(f"[-] Zen spam error: {e}")
            time.sleep(1)


def multinc_worker(token, bot_state, g_id, content_base):
    while bot_state.MULTINC_ACTIVE and bot_state.ACTIVE_NC_CHANNELS.get(g_id, True):
        try:
            emoji = random.choice([e for pool in NC_POOLS.values() for e in pool])
            decoration = ("𝘔𝘈𝘋𝘈𝘙𝘊𝘏⭕𝘋 𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷"
                          "𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷𒐫𒐫𒐫🩷")
            text = f"{content_base} {decoration} {emoji}".strip()
            r = change_gc_name(token, g_id, text)
            if r.status_code == 429:
                time.sleep(r.json().get("retry_after", 4.0))
            else:
                time.sleep(bot_state.NC_DELAY)
        except:
            time.sleep(0.5)


def _inflate_gateway_frame(token, raw):
    with _decomp_lock:
        if token not in _decompressors:
            _decompressors[token] = zlib.decompressobj()
            _decomp_buffers[token] = bytearray()
        _decomp_buffers[token].extend(raw)
        if len(raw) < 4 or raw[-4:] != b"\x00\x00\xff\xff":
            return None
        try:
            data = _decompressors[token].decompress(bytes(_decomp_buffers[token]))
            _decomp_buffers[token] = bytearray()
            return data.decode("utf-8")
        except Exception:
            _decompressors.pop(token, None)
            _decomp_buffers.pop(token, None)
            return None


def on_message(ws, message, token, bot_state):
    if isinstance(message, (bytes, bytearray)):
        decoded = _inflate_gateway_frame(token, bytes(message))
        if decoded is None:
            return
        message = decoded

    data = json.loads(message)

    if data.get("op") == 10:
        hb_interval = data["d"]["heartbeat_interval"] / 1000

        def heartbeat():
            while True:
                time.sleep(hb_interval)
                try:
                    ws.send(json.dumps({"op": 1, "d": None}))
                except:
                    break

        threading.Thread(target=heartbeat, daemon=True).start()
        ws.send(json.dumps({
            "op": 2,
            "d": {
                "token": token,
                "properties": {"$os": "windows", "$browser": "chrome", "$device": "pc"},
            },
        }))
        return

    if data.get("t") != "MESSAGE_CREATE":
        return

    msg = data["d"]
    auth_id = msg["author"]["id"]
    content = msg["content"].strip()
    c_id = msg["channel_id"]
    m_id = msg["id"]

    if c_id in bot_state.AUTOREACT_EMOJI:
        threading.Thread(
            target=add_reaction,
            args=(token, c_id, m_id, bot_state.AUTOREACT_EMOJI[c_id]),
            daemon=True,
        ).start()

    if bot_state.TARGET_USER_ID and auth_id == bot_state.TARGET_USER_ID:
        try:
            send_msg(token, c_id, random.choice(CHANNEL_PHRASES).upper(), reply_to=m_id)
        except:
            pass

    pfx = CURRENT_PREFIX[0]

    if bot_state.ACTIVE_PIN_CHANNELS.get(c_id, False) and auth_id == bot_state.OWNER_ID:
        if not content.startswith(pfx + "pinmessage") and not content.startswith(pfx + "stopall"):
            requests.put(
                f"https://discord.com/api/v10/channels/{c_id}/pins/{m_id}",
                headers={"Authorization": token},
            )

    if not content.startswith(pfx):
        return

    is_auth = (auth_id == bot_state.OWNER_ID or auth_id in bot_state.SUDO_USERS)
    if not is_auth:
        send_msg(token, c_id, "-#𝙍𝙉𝘿𝙔𝙎𝙊𝙉  𝙂𝙐𝙇𝘼𝙈𝙄 𝙆𝙍 𝙁𝙄𝙍 𝘼𝙋𝙉𝙀 𝗥𝗠𝗡 𝘽𝘼𝘼𝙋 𝙎𝙀 𝙎𝙐𝘿𝙊 𝙆𝙄 𝘽𝙃𝙀𝙀𝙆 𝙈𝘼𝙉𝙂 😜💕", reply_to=m_id)
        return

    cmd_part = content[len(pfx):].strip()
    cmd_lower = cmd_part.lower()

    if cmd_lower == "help":
        headers = {"Authorization": token}
        if os.path.exists(MENU_VIDEO_PATH):
            with open(MENU_VIDEO_PATH, "rb") as f:
                requests.post(
                    f"https://discord.com/api/v10/channels/{c_id}/messages",
                    headers=headers,
                    data={"content": (None, get_discord_menu_1())},
                )
                f.seek(0)
                requests.post(
                    f"https://discord.com/api/v10/channels/{c_id}/messages",
                    headers=headers,
                    data={"content": (None, get_discord_menu_2())},
                    files={"file": (os.path.basename(MENU_VIDEO_PATH), f, "video/mp4")},
                )
        else:
            send_msg(token, c_id, get_discord_menu_1())
            send_msg(token, c_id, get_discord_menu_2() + "\n\n⚠️ [VIDEO NOT FOUND]")

    elif cmd_lower == "nc":
        send_msg(token, c_id, get_discord_menu_1())
    elif cmd_lower == "spam":
        send_msg(token, c_id, get_discord_menu_2())
    elif cmd_lower == "menu":
        send_msg(token, c_id, get_discord_menu_1())
        send_msg(token, c_id, get_discord_menu_2())

    elif cmd_lower == "ping":
        fake = get_displayed_ping()
        send_msg(token, c_id, f"💤 **PING:** {fake}MS")

    elif cmd_lower == "status":
        uptime = round(time.time() - bot_state.START_TIME, 1)
        send_msg(token, c_id,
            "```\n"
            "╔═════════ ANSH V16 STATUS ═════════╗\n"
            f" UPTIME         : {uptime}s\n"
            f" GLOBAL DELAY   : {bot_state.GLOBAL_DELAY}s\n"
            f" PIC DELAY      : {bot_state.PIC_DELAY}s\n"
            f" NC DELAY       : {bot_state.NC_DELAY}s\n"
            f" PREFIX         : {CURRENT_PREFIX[0]}\n"
            f" TARGET ID      : {bot_state.TARGET_USER_ID}\n"
            f" TRACKED GCS    : {len(bot_state.TRACKED_GCS)}\n"
            f" MULTINC ACTIVE : {bot_state.MULTINC_ACTIVE}\n"
            f" GCMAKER TOKENS : {len(GCMAKER_TOKENS)}\n"
            "╚════════════════════════════════════╝\n"
            "```")

    elif cmd_lower.startswith("target "):
        try:
            bot_state.TARGET_USER_ID = cmd_part.split("@")[1].replace(">", "").strip()
            send_msg(token, c_id, f"TARGET LOCKED: {bot_state.TARGET_USER_ID}")
        except:
            send_msg(token, c_id, f"USE: {pfx}target @user")

    elif cmd_lower == "stoptarget":
        bot_state.TARGET_USER_ID = None
        send_msg(token, c_id, "TARGET STOPPED")

    elif cmd_lower.startswith("cokeng "):
        try:
            sid = cmd_part.split("@")[1].replace(">", "").strip()
            if sid not in bot_state.SUDO_USERS:
                bot_state.SUDO_USERS.append(sid)
                save_sudo(bot_state.SUDO_USERS)
                send_msg(token, c_id, "CO KENG ADDED")
        except:
            pass

    elif cmd_lower.startswith("removecokeng "):
        try:
            sid = cmd_part.split("@")[1].replace(">", "").strip()
            if sid in bot_state.SUDO_USERS:
                bot_state.SUDO_USERS.remove(sid)
                save_sudo(bot_state.SUDO_USERS)
                send_msg(token, c_id, "CO KENG REMOVED")
        except:
            pass

    elif cmd_lower.startswith("changeprefix"):
        parts = cmd_part.split(None, 1)
        if len(parts) < 2 or not parts[1].strip():
            send_msg(token, c_id, f"> ❌ Usage: `{pfx}changeprefix <new_prefix>`", reply_to=m_id)
        else:
            new_p = parts[1].strip()
            if len(new_p) > 3 or " " in new_p:
                send_msg(token, c_id, "> ❌ Prefix must be 1–3 chars, no spaces.", reply_to=m_id)
            else:
                old_p = CURRENT_PREFIX[0]
                CURRENT_PREFIX[0] = new_p
                send_msg(token, c_id, f"> ✅ Prefix changed: `{old_p}` → `{new_p}`", reply_to=m_id)

    elif cmd_lower.startswith("addtoken"):
        raw = cmd_part[len("addtoken"):].strip()
        if not raw:
            send_msg(token, c_id,
                     f"> ❌ Usage:\n"
                     f"• `{pfx}addtoken <token>`\n"
                     f"• `{pfx}addtoken <token1> <token2> ...`",
                     reply_to=m_id)
        else:
            added = 0
            for t in raw.split():
                t = t.strip()
                if len(t) > 20 and t not in GCMAKER_TOKENS:
                    GCMAKER_TOKENS.append(t)
                    added += 1
            save_gcmaker_tokens()
            send_msg(token, c_id,
                     f"> ✅ Added **{added}** GC-maker token(s).\n"
                     f"> Total: **{len(GCMAKER_TOKENS)}**",
                     reply_to=m_id)

    elif cmd_lower.startswith("remtoken"):
        raw = cmd_part[len("remtoken"):].strip()
        if not raw:
            total = len(GCMAKER_TOKENS)
            GCMAKER_TOKENS.clear()
            save_gcmaker_tokens()
            send_msg(token, c_id,
                     f"> 🗑️ Removed **{total}** GC-maker token(s).\n"
                     f"> GC Maker will now use main bot tokens.",
                     reply_to=m_id)
        else:
            removed = 0
            for t in raw.split():
                t = t.strip()
                if t in GCMAKER_TOKENS:
                    GCMAKER_TOKENS.remove(t)
                    removed += 1
            save_gcmaker_tokens()
            send_msg(token, c_id,
                     f"> 🗑️ Removed **{removed}** GC-maker token(s).\n"
                     f"> Remaining: **{len(GCMAKER_TOKENS)}**",
                     reply_to=m_id)

    elif cmd_lower == "addallgcs":
        send_msg(token, c_id, "> 🔄 Scanning all group DMs...", reply_to=m_id)

        def _scan_all():
            gcs = get_all_group_dms(token)
            added = 0
            for ch in gcs:
                chid = ch.get("id")
                if chid and chid not in bot_state.TRACKED_GCS:
                    bot_state.TRACKED_GCS.append(chid)
                    added += 1
            save_tracked_gcs(bot_state)
            send_msg(token, c_id,
                f"> ✅ **Scan complete**\n"
                f"• Found: **{len(gcs)}** group chats\n"
                f"• Newly tracked: **{added}**\n"
                f"• Total tracked: **{len(bot_state.TRACKED_GCS)}**",
                reply_to=m_id)

        threading.Thread(target=_scan_all, daemon=True).start()

    elif cmd_lower.startswith("addgc"):
        parts = cmd_part.split(None, 1)
        target_id = None
        if len(parts) > 1:
            m = re.search(r"(\d{15,20})", parts[1])
            if m:
                target_id = m.group(1)
        if not target_id:
            try:
                r = requests.get(f"https://discord.com/api/v10/channels/{c_id}",
                                 headers={"Authorization": token}, timeout=10)
                if r.status_code == 200 and r.json().get("type") == 3:
                    target_id = c_id
            except:
                pass

        if not target_id:
            send_msg(token, c_id, f"> ❌ Usage: `{pfx}addgc <channel_id>` inside a GC", reply_to=m_id)
        elif target_id in bot_state.TRACKED_GCS:
            send_msg(token, c_id, f"> ⚠️ `{target_id}` already tracked.", reply_to=m_id)
        else:
            try:
                r = requests.get(f"https://discord.com/api/v10/channels/{target_id}",
                                 headers={"Authorization": token}, timeout=10)
                if r.status_code != 200 or r.json().get("type") != 3:
                    send_msg(token, c_id, f"❌ `{target_id}` is not a group DM.", reply_to=m_id)
                else:
                    bot_state.TRACKED_GCS.append(target_id)
                    save_tracked_gcs(bot_state)
                    send_msg(token, c_id,
                             f"> ✅ Tracked `{target_id}`. Total: **{len(bot_state.TRACKED_GCS)}**",
                             reply_to=m_id)
            except Exception as e:
                send_msg(token, c_id, f"❌ Error: {e}", reply_to=m_id)

    elif cmd_lower == "removeall":
        count = len(bot_state.TRACKED_GCS)
        bot_state.TRACKED_GCS = []
        bot_state.MULTINC_ACTIVE = False
        save_tracked_gcs(bot_state)
        send_msg(token, c_id, f"> 🗑️ Cleared **{count}** tracked GC(s).", reply_to=m_id)

    elif cmd_lower == "disbandall":
        total = len(bot_state.TRACKED_GCS)
        if total == 0:
            send_msg(token, c_id, "> ⚠️ No tracked GCs.", reply_to=m_id)
        else:
            send_msg(token, c_id, f"> 💣 Disbanding **{total}** tracked GC(s)...", reply_to=m_id)

            def _disband_all():
                ok = 0
                for chid in list(bot_state.TRACKED_GCS):
                    try:
                        r = requests.get(f"https://discord.com/api/v10/channels/{chid}",
                                         headers={"Authorization": token}, timeout=10)
                        if r.status_code == 200:
                            for rec in r.json().get("recipients", []):
                                remove_recipient_from_gc(token, chid, rec["id"])
                                time.sleep(0.25)
                        d = requests.delete(f"https://discord.com/api/v10/channels/{chid}",
                                            headers={"Authorization": token}, timeout=10)
                        if d.status_code in (200, 204):
                            ok += 1
                    except:
                        pass
                bot_state.TRACKED_GCS = []
                save_tracked_gcs(bot_state)
                send_msg(token, c_id, f"> ✅ Disbanded **{ok}/{total}** GC(s).", reply_to=m_id)

            threading.Thread(target=_disband_all, daemon=True).start()

    elif cmd_lower.startswith("addgcs"):
        parts = cmd_part.split(None, 1)
        if len(parts) < 2:
            send_msg(token, c_id, f"> ❌ Usage: `{pfx}addgcs @user`", reply_to=m_id)
            return
        m = re.search(r"(\d{15,20})", parts[1])
        if not m:
            send_msg(token, c_id, "> ❌ No valid user ID.", reply_to=m_id)
            return
        uid = m.group(1)
        if not bot_state.TRACKED_GCS:
            send_msg(token, c_id, f"> ⚠️ No tracked GCs. Use `{pfx}addallgcs` first.", reply_to=m_id)
            return

        send_msg(token, c_id, f"> 🔄 Adding <@{uid}> to **{len(bot_state.TRACKED_GCS)}** GC(s)...", reply_to=m_id)

        def _add_user():
            ok = 0
            total = len(bot_state.TRACKED_GCS)
            for chid in list(bot_state.TRACKED_GCS):
                try:
                    if add_recipient_to_gc(token, chid, uid):
                        ok += 1
                    time.sleep(0.6)
                except:
                    time.sleep(0.6)
            send_msg(token, c_id, f"> ✅ Added <@{uid}> to **{ok}/{total}** GC(s).", reply_to=m_id)

        threading.Thread(target=_add_user, daemon=True).start()

    elif cmd_lower.startswith("multinc"):
        txt = cmd_part[len("multinc"):].strip()
        if not bot_state.TRACKED_GCS:
            send_msg(token, c_id, f"> ⚠️ No tracked GCs. Use `{pfx}addallgcs` first.", reply_to=m_id)
            return
        bot_state.MULTINC_ACTIVE = True
        for chid in list(bot_state.TRACKED_GCS):
            bot_state.ACTIVE_NC_CHANNELS[chid] = True
            threading.Thread(
                target=multinc_worker,
                args=(token, bot_state, chid, txt),
                daemon=True,
            ).start()
        send_msg(token, c_id, f"> 🔥 MULTINC activated on **{len(bot_state.TRACKED_GCS)}** GC(s).", reply_to=m_id)

    elif cmd_lower == "stopmultinc":
        bot_state.MULTINC_ACTIVE = False
        for chid in list(bot_state.TRACKED_GCS):
            bot_state.ACTIVE_NC_CHANNELS[chid] = False
        send_msg(token, c_id, "> 🛑 MULTINC stopped.", reply_to=m_id)

    elif cmd_lower.startswith("gcmaker"):
        parts = cmd_part.split()
        if len(parts) < 3:
            send_msg(token, c_id, f"> ❌ Usage: `{pfx}gcmaker <count> @u1 @u2 ...`", reply_to=m_id)
            return
        try:
            count = int(parts[1])
            if count <= 0:
                raise ValueError
        except:
            send_msg(token, c_id, "> ❌ Invalid count.", reply_to=m_id)
            return
        if count > GC_MAX_PER_RUN:
            count = GC_MAX_PER_RUN

        user_ids = re.findall(r"\d{15,20}", " ".join(parts[2:]))
        if not user_ids:
            send_msg(token, c_id, "❌ No valid user IDs found.", reply_to=m_id)
            return
        if len(user_ids) > 9:
            user_ids = user_ids[:9]
            send_msg(token, c_id, "> ⚠️ Discord caps Group DMs at 9 recipients — using first 9.", reply_to=m_id)

        all_bot_ids = get_all_bot_ids()
        seen, cleaned = set(), []
        for uid in user_ids:
            if uid not in all_bot_ids and uid not in seen:
                seen.add(uid)
                cleaned.append(uid)
        user_ids = cleaned
        if not user_ids:
            send_msg(token, c_id, "> ❌ No valid recipients.", reply_to=m_id)
            return

        def _gcmaker_worker():
            results = []

            def render(status_line):
                filled = int((len(results) / count) * 16) if count else 0
                bar = "█" * filled + "░" * (16 - filled)
                lines = [
                    f"**🧸 GC MAKER · TURBO V16** `[ {bar} ]` **{len(results)}/{count}**",
                    f"```{status_line}```",
                ]
                show = results[-6:]
                if len(results) > 6:
                    lines.insert(1, f"_... +{len(results)-6} earlier_")
                for ok, m_ in show:
                    lines.append(("✅ " if ok is True else "⚠️ " if ok == "429" else "❌ ") + m_)
                return "\n".join(lines)[:1990]

            pid = _direct_send(c_id,
                render(f"starting · {count} gc(s) · {len(user_ids)} user(s) · {GC_COOLDOWN}s cooldown"),
                token)

            i = 0
            while i < count:
                while True:
                    with _gc_lock:
                        elapsed = time.time() - _gc_last[0]
                        if elapsed >= GC_COOLDOWN:
                            break
                    remain = GC_COOLDOWN - elapsed
                    if pid:
                        _direct_edit(c_id, pid, render(f"cooldown · {remain:.1f}s remaining"), token)
                    time.sleep(0.5)

                if pid:
                    _direct_edit(c_id, pid, render(f"creating gc {i+1}/{count}..."), token)

                gc_token = next_gcmaker_token() or token
                ok, res = create_gc(user_ids, gc_token)
                with _gc_lock:
                    _gc_last[0] = time.time()

                if ok == "429":
                    if pid:
                        _direct_edit(c_id, pid,
                            render(f"429 rate-limit · pause {GC_RATELIMIT_WAIT//60}m (resume from #{i+1})"),
                            token)
                    time.sleep(GC_RATELIMIT_WAIT)
                    continue

                if ok is True:
                    results.append((True, f"`#{i+1}` https://discord.com/channels/@me/{res}"))
                    try:
                        _run_auto_attacks(gc_token, res)
                    except:
                        pass
                else:
                    results.append((False, f"`#{i+1}` failed · {res}"))

                i += 1
                if pid:
                    _direct_edit(c_id, pid, render(f"progress {i}/{count}"), token)

            done = sum(1 for ok, _ in results if ok is True)
            if pid:
                _direct_edit(c_id, pid, render(f"done · {done}/{count} created ✓"), token)
            else:
                send_msg(token, c_id, f"> ✅ GC MAKER complete: **{done}/{count}**")

        threading.Thread(target=_gcmaker_worker, daemon=True).start()

    elif cmd_lower.startswith("sendfr "):
        try:
            parts = cmd_part.split()
            if len(parts) < 2:
                send_msg(token, c_id, f"> ❌ Usage: {pfx}sendfr @user [@bot]", reply_to=m_id)
                return
            target_user_id, username = resolve_user_id(token, parts[1])
            if not target_user_id:
                send_msg(token, c_id, f"> ❌ User not found: {parts[1]}", reply_to=m_id)
                return

            target_token, bot_name = token, get_bot_name_from_token(token)
            if len(parts) > 2:
                m = re.search(r"(\d{15,20})", parts[2])
                if m:
                    target_token = find_bot_token_by_id(m.group(1))
                    if not target_token:
                        send_msg(token, c_id, f"❌ Bot <@{m.group(1)}> not in token list!", reply_to=m_id)
                        return
                    bot_name = get_bot_name_from_token(target_token)

            ok, message = send_friend_request(target_token, target_user_id)
            send_msg(token, c_id, f"> {'✅' if ok else '❌'} {message} (from {bot_name})", reply_to=m_id)
        except Exception as e:
            send_msg(token, c_id, f"> ❌ Error: {e}", reply_to=m_id)

    elif cmd_lower.startswith("acceptfr "):
        try:
            parts = cmd_part.split()
            if len(parts) < 2:
                send_msg(token, c_id, f"> ❌ Usage: {pfx}acceptfr @user [@bot]", reply_to=m_id)
                return
            target_user_id, username = resolve_user_id(token, parts[1])
            if not target_user_id:
                send_msg(token, c_id, "> ❌ User not found", reply_to=m_id)
                return

            target_token, bot_name = token, get_bot_name_from_token(token)
            if len(parts) > 2:
                m = re.search(r"(\d{15,20})", parts[2])
                if m:
                    target_token = find_bot_token_by_id(m.group(1))
                    if not target_token:
                        send_msg(token, c_id, "> ❌ Bot not found!", reply_to=m_id)
                        return
                    bot_name = get_bot_name_from_token(target_token)

            ok, message = accept_friend_request(target_token, target_user_id)
            send_msg(token, c_id, f"> {'✅' if ok else '❌'} {message} (for {bot_name})", reply_to=m_id)
        except Exception as e:
            send_msg(token, c_id, f"> ❌ Error: {e}", reply_to=m_id)

    elif cmd_lower == "disband":
        try:
            r = requests.get(f"https://discord.com/api/v10/channels/{c_id}",
                             headers={"Authorization": token})
            if r.status_code != 200 or r.json().get("type") != 3:
                send_msg(token, c_id, "> ❌ Only usable in a group chat.", reply_to=m_id)
                return
            send_msg(token, c_id, "> 💣 DISBANDING...", reply_to=m_id)
            time.sleep(1)
            ok, message = disband_group_chat(token, c_id)
            send_msg(token, c_id, f"> {'✅' if ok else '❌'} {message}", reply_to=m_id)
        except Exception as e:
            send_msg(token, c_id, f"> ❌ Error: {e}", reply_to=m_id)

    elif cmd_lower in ("left", "gcleft"):
        guild_id = msg.get("guild_id")
        if not guild_id:
            send_msg(token, c_id, "> ❌ This command only works in a server.", reply_to=m_id)
            return

        send_msg(token, c_id, "> 🔄 Making all bots leave...", reply_to=m_id)

        def _leave_all():
            ok = fail = 0
            for t in BOT_TOKENS:
                if not t:
                    continue
                if leave_guild(t, guild_id):
                    ok += 1
                else:
                    fail += 1
                time.sleep(0.5)
            send_msg(token, c_id, f"> ✅ **{ok}** bots left.\n❌ **{fail}** failed.", reply_to=m_id)

        threading.Thread(target=_leave_all, daemon=True).start()

    elif cmd_lower.startswith("cleft "):
        parts = cmd_part.split()
        if len(parts) < 2:
            send_msg(token, c_id, f"> ❌ Usage: {pfx}cleft @bot", reply_to=m_id)
            return
        guild_id = msg.get("guild_id")
        if not guild_id:
            send_msg(token, c_id, "> ❌ Only usable in servers.", reply_to=m_id)
            return
        m = re.search(r"(\d{15,20})", parts[1])
        if not m:
            send_msg(token, c_id, "> ❌ Invalid bot mention.", reply_to=m_id)
            return
        target_token = find_bot_token_by_id(m.group(1))
        if not target_token:
            send_msg(token, c_id, "> ❌ Bot not in token list!", reply_to=m_id)
            return
        name = get_bot_name_from_token(target_token)
        if leave_guild(target_token, guild_id):
            send_msg(token, c_id, f"> ✅ {name} left.", reply_to=m_id)
        else:
            send_msg(token, c_id, f"> ❌ {name} failed to leave.", reply_to=m_id)

    elif cmd_lower.startswith("join ") or cmd_lower.startswith("xjoin "):
        parts = cmd_part.split()
        if len(parts) < 2:
            send_msg(token, c_id, f"> ❌ Usage: `{pfx}{parts[0]} <invite_code>`", reply_to=m_id)
            return
        code = parts[1]
        send_msg(token, c_id, "> 🔄 Making all bots join...", reply_to=m_id)

        def _join_all():
            ok = fail = 0
            for t in BOT_TOKENS:
                if not t:
                    continue
                if join_guild(t, code):
                    ok += 1
                else:
                    fail += 1
                time.sleep(1)
            send_msg(token, c_id, f"> ✅ **{ok}** joined.\n❌ **{fail}** failed.", reply_to=m_id)

        threading.Thread(target=_join_all, daemon=True).start()

    elif cmd_lower.startswith("add "):
        parts = cmd_part.split()
        if len(parts) < 3:
            send_msg(token, c_id, f"> ❌ Usage: {pfx}add @bot invite_code", reply_to=m_id)
            return
        m = re.search(r"(\d{15,20})", parts[1])
        if not m:
            send_msg(token, c_id, "> ❌ Invalid bot mention.", reply_to=m_id)
            return
        target_token = find_bot_token_by_id(m.group(1))
        if not target_token:
            send_msg(token, c_id, "> ❌ Bot not in token list!", reply_to=m_id)
            return
        name = get_bot_name_from_token(target_token)
        if join_guild(target_token, parts[2]):
            send_msg(token, c_id, f"> ✅ {name} joined.", reply_to=m_id)
        else:
            send_msg(token, c_id, f"> ❌ {name} failed.", reply_to=m_id)

    else:
        nc_mappings = {
            "nc ": ("base", "NORMAL"), "lightningnc ": ("lightning", "NORMAL"),
            "heartnc ": ("heart", "NORMAL"), "kengnc ": ("keng", "NORMAL"),
            "timenc ": ("time", "TIME"), "animalnc ": ("animal", "NORMAL"),
            "gothicnc ": ("gothic", "NORMAL"), "cosmicnc ": ("cosmic", "NORMAL"),
            "vipernc ": ("viper", "NORMAL"), "demonnc ": ("demon", "NORMAL"),
            "oceannc ": ("ocean", "NORMAL"), "frostnc ": ("frost", "NORMAL"),
            "cybernc ": ("cyber", "NORMAL"), "toxicnc ": ("toxic", "NORMAL"),
            "royalnc ": ("royal", "NORMAL"), "voodoonc ": ("voodoo", "NORMAL"),
            "undeadnc ": ("undead", "NORMAL"), "ninjanc ": ("ninja", "NORMAL"),
            "samurainc ": ("samurai", "NORMAL"), "arcadenc ": ("arcade", "NORMAL"),
            "shadownc ": ("shadow", "NORMAL"), "hazardnc ": ("hazard", "NORMAL"),
            "matrixnc ": ("matrix", "NORMAL"), "phantomnc ": ("phantom", "NORMAL"),
            "galaxync ": ("galaxy", "NORMAL"), "valiantnc ": ("valiant", "NORMAL"),
            "glitchnc ": ("glitch", "NORMAL"), "infernonc ": ("inferno", "NORMAL"),
            "dynastync ": ("dynasty", "NORMAL"), "rebelnc ": ("rebel", "NORMAL"),
            "bignc ": ("ALL", "NORMAL"),
            "customnc ": ("CUSTOM", "NORMAL"),
            "slownc ": ("SLOW", "NORMAL"),
        }
        for prefix_key, (pool_key, mode) in nc_mappings.items():
            if cmd_lower.startswith(prefix_key):
                bot_state.ACTIVE_NC_CHANNELS[c_id] = True
                txt = cmd_part[len(prefix_key):]
                threading.Thread(
                    target=nc_worker,
                    args=(token, bot_state, c_id, pool_key, mode, txt),
                    daemon=True,
                ).start()
                return

        if cmd_lower == "stopnc":
            bot_state.ACTIVE_NC_CHANNELS[c_id] = False
            send_msg(token, c_id, "> NC STOPPED")
            return

        if cmd_lower.startswith("spam "):
            bot_state.ACTIVE_SPAM_CHANNELS[c_id] = True
            threading.Thread(
                target=spam_worker,
                args=(token, bot_state, c_id, "TEXT", cmd_part[5:]),
                daemon=True,
            ).start()
            return

        if cmd_lower.startswith("customspam "):
            bot_state.ACTIVE_CUSTOM_SPAM_CHANNELS[c_id] = True
            threading.Thread(
                target=custom_spam_worker,
                args=(token, bot_state, c_id, cmd_part[11:]),
                daemon=True,
            ).start()
            return

        if cmd_lower.startswith("timespam "):
            bot_state.ACTIVE_TIMESPAM_CHANNELS[c_id] = True
            threading.Thread(
                target=spam_worker,
                args=(token, bot_state, c_id, "TIMESPAM", cmd_part[9:]),
                daemon=True,
            ).start()
            return

        if cmd_lower == "raid":
            target_msg_id = msg["message_reference"]["message_id"] if "message_reference" in msg else m_id
            send_msg(token, c_id, f"> RAIDING ON {auth_id}")
            bot_state.ACTIVE_RAID_CHANNELS[c_id] = True
            threading.Thread(
                target=spam_worker,
                args=(token, bot_state, c_id, "RAID", "", target_msg_id),
                daemon=True,
            ).start()
            return

        if cmd_lower == "stopraid":
            bot_state.ACTIVE_RAID_CHANNELS[c_id] = False
            send_msg(token, c_id, "> RAID STOPPED")
            return

        if cmd_lower.startswith("tryhard "):
            send_msg(token, c_id, "> TRYHARD ACTIVATED")
            bot_state.ACTIVE_TRYHARD_CHANNELS[c_id] = True
            threading.Thread(
                target=tryhard_worker,
                args=(token, bot_state, c_id, cmd_part[8:]),
                daemon=True,
            ).start()
            return

        if cmd_lower == "stoptryhard":
            bot_state.ACTIVE_TRYHARD_CHANNELS[c_id] = False
            send_msg(token, c_id, "> TRYHARD STOPPED")
            return

        if cmd_lower.startswith("legitspam "):
            name = cmd_part[10:].strip()
            if not name:
                send_msg(token, c_id, f"> ❌ Usage: {pfx}legitspam [name]", reply_to=m_id)
                return
            bot_state.ACTIVE_TURBO_SPAM_CHANNELS[c_id] = True
            send_msg(token, c_id, f"> 🔥 LEGIT SPAM ACTIVATED: **{name}**")
            threading.Thread(
                target=turbo_spam_worker,
                args=(token, bot_state, c_id, name),
                daemon=True,
            ).start()
            return

        if cmd_lower == "stoplegitspam":
            bot_state.ACTIVE_TURBO_SPAM_CHANNELS[c_id] = False
            send_msg(token, c_id, "> 🛑 LEGIT SPAM STOPPED")
            return

        if cmd_lower.startswith("zenspam "):
            name = cmd_part[8:].strip()
            if not name:
                send_msg(token, c_id, f"> ❌ Usage: {pfx}zenspam [name]", reply_to=m_id)
                return
            bot_state.ACTIVE_ZENSPAM_CHANNELS[c_id] = True
            send_msg(token, c_id, f">  ZEN SPAM ACTIVATED: **{name}**")
            threading.Thread(
                target=zenspam_worker,
                args=(token, bot_state, c_id, name),
                daemon=True,
            ).start()
            return

        if cmd_lower == "stopzenspam":
            bot_state.ACTIVE_ZENSPAM_CHANNELS[c_id] = False
            send_msg(token, c_id, "> 🛑 ZEN SPAM STOPPED")
            return

        for i in range(1, 9):
            key = f"spam{i} "
            if cmd_lower.startswith(key):
                bot_state.ACTIVE_SPAM_CHANNELS[c_id] = True
                tail = SPAM_PRESETS[str(i)]
                text = f"{cmd_part[len(key):]} {tail}"
                threading.Thread(
                    target=spam_worker,
                    args=(token, bot_state, c_id, "TEXT", text),
                    daemon=True,
                ).start()
                return

        if cmd_lower in ("stopextspam", "stopspam"):
            bot_state.ACTIVE_SPAM_CHANNELS[c_id] = False
            bot_state.ACTIVE_CUSTOM_SPAM_CHANNELS[c_id] = False
            bot_state.ACTIVE_TIMESPAM_CHANNELS[c_id] = False
            send_msg(token, c_id, "ALL SPAM STOPPED")
            return

        if cmd_lower == "pinmessage":
            bot_state.ACTIVE_PIN_CHANNELS[c_id] = True
            send_msg(token, c_id, "> 📌 AUTO-PIN ON")
            return

        if cmd_lower == "deletemsg":
            bot_state.ACTIVE_DELETE_CHANNELS[c_id] = True
            send_msg(token, c_id, "> 🗑️ AUTO-DELETE ON")
            threading.Thread(target=auto_delete_worker,
                             args=(token, bot_state, c_id), daemon=True).start()
            return

        if cmd_lower == "spampics":
            bot_state.ACTIVE_PIC_CHANNELS[c_id] = True
            threading.Thread(
                target=spam_worker,
                args=(token, bot_state, c_id, "PIC", ""),
                daemon=True,
            ).start()
            return

        if cmd_lower == "stoppic":
            bot_state.ACTIVE_PIC_CHANNELS[c_id] = False
            send_msg(token, c_id, "PIC SPAM STOPPED")
            return

        if cmd_lower == "savepic":
            if "message_reference" in msg:
                ref_c = msg["message_reference"]["channel_id"]
                ref_m = msg["message_reference"]["message_id"]
                r = requests.get(f"https://discord.com/api/v10/channels/{ref_c}/messages/{ref_m}",
                                 headers={"Authorization": token})
                if r.status_code == 200:
                    d = r.json()
                    img = None
                    if d.get("attachments"):
                        img = d["attachments"][0]["url"]
                    elif d.get("embeds"):
                        for e in d["embeds"]:
                            if "image" in e:
                                img = e["image"]["url"]
                                break
                            if e.get("type") == "image" and "url" in e:
                                img = e["url"]
                                break
                    if img:
                        try:
                            ir = requests.get(img, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
                            if ir.status_code == 200:
                                with open(SAVED_PIC_PATH, "wb") as f:
                                    f.write(ir.content)
                                send_msg(token, c_id, "✅ IMAGE SAVED")
                            else:
                                send_msg(token, c_id, f"⚠️ HTTP {ir.status_code}")
                        except Exception as e:
                            send_msg(token, c_id, f"⚠️ {e}")
                    else:
                        send_msg(token, c_id, "⚠️ No image found")
                else:
                    send_msg(token, c_id, "⚠️ Could not fetch message")
            else:
                send_msg(token, c_id, "⚠️ Reply to a picture with savepic")
            return

        if cmd_lower.startswith("react "):
            try:
                emoji = cmd_part.split()[1].strip()
                bot_state.AUTOREACT_EMOJI[c_id] = emoji
                send_msg(token, c_id, f"AUTOREACT ON {emoji}")
            except:
                pass
            return

        if cmd_lower == "stopreact":
            if c_id in bot_state.AUTOREACT_EMOJI:
                del bot_state.AUTOREACT_EMOJI[c_id]
            send_msg(token, c_id, "AUTOREACT STOPPED")
            return

        if cmd_lower.startswith("delaync "):
            try:
                val = float(cmd_part.split()[1])
                if 0.0 <= val <= 5.0:
                    bot_state.NC_DELAY = val
            except:
                pass
            return

        if cmd_lower.startswith("delay "):
            try:
                bot_state.GLOBAL_DELAY = float(cmd_part.split()[1])
                send_msg(token, c_id, f"⚡ GLOBAL DELAY = {bot_state.GLOBAL_DELAY}s")
            except:
                pass
            return

        if cmd_lower.startswith("delaypic "):
            try:
                val = float(cmd_part.split()[1])
                if 1.0 <= val <= 10.0:
                    bot_state.PIC_DELAY = val
                    send_msg(token, c_id, f"📸 PIC DELAY = {bot_state.PIC_DELAY}s")
                else:
                    send_msg(token, c_id, "⚠️ 1–10s only")
            except:
                pass
            return

        if cmd_lower == "stopall":
            bot_state.ACTIVE_NC_CHANNELS[c_id] = False
            bot_state.ACTIVE_SPAM_CHANNELS[c_id] = False
            bot_state.ACTIVE_CUSTOM_SPAM_CHANNELS[c_id] = False
            bot_state.ACTIVE_PIC_CHANNELS[c_id] = False
            bot_state.ACTIVE_RAID_CHANNELS[c_id] = False
            bot_state.ACTIVE_TIMESPAM_CHANNELS[c_id] = False
            bot_state.ACTIVE_TRYHARD_CHANNELS[c_id] = False
            bot_state.ACTIVE_PIN_CHANNELS[c_id] = False
            bot_state.ACTIVE_DELETE_CHANNELS[c_id] = False
            bot_state.ACTIVE_TURBO_SPAM_CHANNELS[c_id] = False
            bot_state.ACTIVE_ZENSPAM_CHANNELS[c_id] = False
            bot_state.TARGET_USER_ID = None
            bot_state.MULTINC_ACTIVE = False
            for chid in list(bot_state.TRACKED_GCS):
                bot_state.ACTIVE_NC_CHANNELS[chid] = False
            if c_id in bot_state.AUTOREACT_EMOJI:
                del bot_state.AUTOREACT_EMOJI[c_id]
            GC_ABORT.set()
            time.sleep(0.1)
            GC_ABORT.clear()
            send_msg(token, c_id, "ALL COMMANDS STOPPED")
            return


def run_bot(token):
    bot_state = BotState()
    bot_state.SUDO_USERS = load_sudo(bot_state)
    load_tracked_gcs(bot_state)
    load_gcmaker_tokens()

    bot_id = get_bot_id_from_token(token)
    if not bot_id:
        print(f"\033[91m[ERROR] Invalid token: {token[:20]}...\033[0m")
        return

    BOT_STATES[token] = bot_state
    print(f"\033[92m[+] Bot started ID: {bot_id}\033[0m")

    def on_msg_wrapper(ws, message):
        on_message(ws, message, token, bot_state)

    while True:
        try:
            ws = websocket.WebSocketApp(
                "wss://gateway.discord.gg/?v=10&encoding=json&compress=zlib-stream",
                on_message=on_msg_wrapper,
            )
            ws.run_forever()
        except Exception as e:
            print(f"\033[91m[!] Bot {token[:20]}... disconnected: {e}\033[0m")
            time.sleep(5)


if __name__ == "__main__":
    print("\033[91m" + "=" * 50)
    print("      TURBO V16 KENGS CHOICE  ")
    print("=" * 50 + "\033[0m")
    print(f"\033[93m[+] OWNER ID : {OWNER_ID}\033[0m")
    print(f"\033[93m[+] BOTS TO START: {len(BOT_TOKENS)}\033[0m")

    threads = []
    for i, t in enumerate(BOT_TOKENS):
        if t and t.strip():
            th = threading.Thread(target=run_bot, args=(t,), name=f"Bot-{i+1}")
            th.daemon = True
            th.start()
            threads.append(th)
            time.sleep(2)

    print(f"\033[92m[+] All {len(threads)} CHUDAI STARTIING...\033[0m")

    try:
        for th in threads:
            th.join()
    except KeyboardInterrupt:
        print("\n\033[91m[!] SHUTTING DOWN...\033[0m")
