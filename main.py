import discord
from discord.ext import commands
import asyncio
import json
import os
import re
import aiohttp
from datetime import datetime, timedelta
from collections import defaultdict
from pathlib import Path
TOKEN = os.getenv("DISCORD_BOT_TOKEN", "TU_TOKEN_AQUI")
PREFIX = ","
MAIN_OWNER = 1310357536087740450
DATA_FILE = "data.json"
LOG_FILE = "logs.txt"
PERMS_BACKUP_FILE = "perms_backup.json"
ROLES_BACKUP_FILE = "roles_backup.json"
VFY_FILE = "vfy.json"
pending_leave = set()
def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {"guilds": {}}
def save_data():
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({"guilds": guilds_data}, f, indent=4)
    except Exception as e:
        print(f"Error guardando data: {e}")
def get_guild_data(gid):
    gid = str(gid)
    if gid not in guilds_data:
        guilds_data[gid] = {"whitelist_pings": [], "whitelist_roles": [], "owners": [], "welcome": None, "goodbye": None}
    return guilds_data[gid]
def get_wl_pings(gid):
    return set(get_guild_data(gid).get("whitelist_pings", []))
def get_wl_roles(gid):
    return set(get_guild_data(gid).get("whitelist_roles", []))
def get_owners(gid):
    return set(get_guild_data(gid).get("owners", []))
def load_vfy():
    try:
        with open(VFY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}
def save_vfy():
    try:
        with open(VFY_FILE, "w", encoding="utf-8") as f:
            json.dump(vfy_data, f, indent=4)
    except:
        pass
vfy_data = load_vfy()
ROLE_NUM = {}
SPECIAL_ROLE_IDS = []
TOP10_IDS = []
ROLES_1_TO_7 = []
ROLES_1_TO_2 = []
ROLES_1_TO_5 = []
ROLE_1 = ROLE_2 = ROLE_3 = ROLE_4 = ROLE_5 = ROLE_6 = ROLE_7 = 0
ATZ_ROLE_ID = 0
PIC_ROLE_ID = 0
GIF_ROLE_ID = 0
def get_top10_roles(guild):
    candidatos = []
    for r in guild.roles:
        if r.is_default():
            continue
        if r.managed:
            continue
        if r in guild.me.roles:
            continue
        candidatos.append(r)
    candidatos.sort(key=lambda x: x.position, reverse=True)
    return candidatos[:10]
def get_backup_roles(guild):
    candidatos = []
    for r in guild.roles:
        if r.is_default():
            continue
        if r.managed:
            continue
        candidatos.append(r)
    candidatos.sort(key=lambda x: x.position, reverse=True)
    return candidatos[:10]
def refresh_role_ids(guild):
    global ROLE_1, ROLE_2, ROLE_3, ROLE_4, ROLE_5, ROLE_6, ROLE_7
    global ROLES_1_TO_7, ROLES_1_TO_2, ROLES_1_TO_5, ROLE_NUM, SPECIAL_ROLE_IDS, TOP10_IDS
    global ATZ_ROLE_ID, PIC_ROLE_ID, GIF_ROLE_ID
    top10 = get_top10_roles(guild)
    TOP10_IDS = [r.id for r in top10]
    ROLE_NUM = {r.id: i+1 for i, r in enumerate(top10[:7])}
    ATZ_ROLE_ID = top10[7].id if len(top10) > 7 else 0
    PIC_ROLE_ID = top10[8].id if len(top10) > 8 else 0
    GIF_ROLE_ID = top10[9].id if len(top10) > 9 else 0
    SPECIAL_ROLE_IDS = [ATZ_ROLE_ID] if ATZ_ROLE_ID else []
    roles_1_7 = top10[:7]
    ROLE_1 = roles_1_7[0].id if len(roles_1_7) > 0 else 0
    ROLE_2 = roles_1_7[1].id if len(roles_1_7) > 1 else 0
    ROLE_3 = roles_1_7[2].id if len(roles_1_7) > 2 else 0
    ROLE_4 = roles_1_7[3].id if len(roles_1_7) > 3 else 0
    ROLE_5 = roles_1_7[4].id if len(roles_1_7) > 4 else 0
    ROLE_6 = roles_1_7[5].id if len(roles_1_7) > 5 else 0
    ROLE_7 = roles_1_7[6].id if len(roles_1_7) > 6 else 0
    ROLES_1_TO_7 = [r.id for r in roles_1_7]
    ROLES_1_TO_2 = [r.id for r in roles_1_7[:2]]
    ROLES_1_TO_5 = [r.id for r in roles_1_7[:5]]
    return ROLE_NUM
ANTINUKE_ENABLED = True
ANTINUKE_LIMIT = 3
ANTINUKE_TIME = 10
ANTINUKE_BAN_REASON = "Anti-Nuke: Accion masiva detectada"
intents = discord.Intents.all()
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None, case_insensitive=True, strip_after_prefix=True)
EMOJI_LOCK = "<a:18:1366617205927575694>"
EMOJI_UNLOCK = "<a:605837pinkflameflicker:1571910199760130089>"
EMOJI_GHOST = "<a:2214_fire_blue_persec:1571910199676117164>"
EMOJI_REVEAL = "<a:4743_pink_flame:1571907155026509895>"
EMOJI_CLAIM = "<a:16:1366617203306266634>"
EMOJI_DISCONNECT = "<a:7384greenfire:1158081834811400282>"
EMOJI_ACTIVITY = "<a:17:1571907154158424208>"
EMOJI_VIEW = "<a:22:1571907152833155082>"
EMOJI_INCREASE = "<a:6548redflames:1158081828301840494>"
EMOJI_DECREASE = "<a:19:1366617207421010000>"
def log_to_file(text):
    try:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{now}] {text}\n")
    except:
        pass
def load_perms_backup():
    if os.path.exists(PERMS_BACKUP_FILE):
        try:
            with open(PERMS_BACKUP_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return {}
def save_perms_backup(data):
    try:
        with open(PERMS_BACKUP_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
    except:
        pass
_saved = load_data()
guilds_data = _saved.get("guilds", {})
welcome_channel = {}
goodbye_channel = {}
for _gid, _d in guilds_data.items():
    try:
        _gid_int = int(_gid)
        if _d.get("welcome"):
            welcome_channel[_gid_int] = _d["welcome"]
        if _d.get("goodbye"):
            goodbye_channel[_gid_int] = _d["goodbye"]
    except:
        pass
welcome_setter = {}
goodbye_setter = {}
vm_category = {}
vm_join_channel = {}
vm_panel_channel = {}
vm_temp_channels = {}
vm_owners = {}
action_log = defaultdict(list)
perms_backup = load_perms_backup()
vfy_sessions = {}
def embed_base(title, desc="", author=None):
    return discord.Embed(title=title, description=desc, color=0x111111)
def embed_with_footer(title, desc="", author=None):
    e = discord.Embed(title=title, description=desc, color=0x111111)
    if author is not None:
        try:
            if author.display_avatar:
                e.set_footer(text=f"requested • @{author.name}", icon_url=author.display_avatar.url)
            else:
                e.set_footer(text=f"requested • @{author.name}")
        except:
            pass
    return e
def embed_action(title, desc, target):
    e = discord.Embed(title=title, description="", color=0x111111)
    if target is not None:
        try:
            tag = target.name
            if target.display_avatar:
                e.set_footer(text=f"@{tag} {desc}", icon_url=target.display_avatar.url)
            else:
                e.set_footer(text=f"@{tag} {desc}")
        except:
            pass
    return e
def embed_target(title, desc, user):
    return embed_action(title, desc, user)
def embed_r(title, desc, user):
    return embed_action(title, desc, user)
def with_target(text, user):
    return text
def embed_success(title, desc="", author=None):
    return embed_base(title, desc, author)
def embed_error(desc, author=None):
    return embed_base("Error", desc, author)
def usage_embed(usage, author=None):
    return embed_with_footer("Uso", f"`{usage}`", author)
def no_perm_embed(author=None):
    return embed_base("Error", "Sin permiso", author)
def is_owner(ctx_or_user):
    if hasattr(ctx_or_user, "author"):
        uid = ctx_or_user.author.id
        gid = ctx_or_user.guild.id if ctx_or_user.guild else None
    else:
        uid = ctx_or_user.id
        gid = None
    if uid == MAIN_OWNER:
        return True
    if gid is not None:
        return uid in get_owners(gid)
    return False
def is_main(ctx_or_user):
    if hasattr(ctx_or_user, "author"):
        uid = ctx_or_user.author.id
        gid = ctx_or_user.guild.id if ctx_or_user.guild else None
    else:
        uid = ctx_or_user.id
        gid = getattr(ctx_or_user, "guild_id", None)
    if uid == MAIN_OWNER:
        return True
    if gid is not None and uid in get_owners(gid):
        return True
    return False
def has_roles(ctx, roles):
    if is_owner(ctx):
        return True
    return any(r.id in roles for r in ctx.author.roles)
async def check_roles(ctx, roles):
    if not has_roles(ctx, roles):
        await ctx.send(embed=no_perm_embed(ctx.author))
        return False
    return True
async def check_owner(ctx):
    if not is_owner(ctx):
        await ctx.send(embed=no_perm_embed(ctx.author))
        return False
    return True
async def check_main(ctx):
    if not is_main(ctx):
        await ctx.send(embed=no_perm_embed(ctx.author))
        return False
    return True
def parse_time(tiempo: str):
    tiempo = tiempo.lower().strip()
    if not tiempo:
        return 600
    num_str = "".join(filter(str.isdigit, tiempo))
    unit_str = "".join(filter(str.isalpha, tiempo))
    try:
        num = int(num_str) if num_str else 10
    except:
        num = 10
    mult = {"s": 1, "sec": 1, "seg": 1, "m": 60, "min": 60, "mins": 60, "h": 3600, "hora": 3600, "horas": 3600, "d": 86400, "dia": 86400, "dias": 86400}.get(unit_str, 60)
    return num * mult
def format_time(seconds):
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m"
    if seconds < 86400:
        return f"{seconds // 3600}h"
    return f"{seconds // 86400}d"
def get_highest_role_num(member):
    nums = [ROLE_NUM[r.id] for r in member.roles if r.id in ROLE_NUM]
    return min(nums) if nums else None
def has_atz_role(member):
    for r in member.roles:
        if r.name.lower() == "atz":
            return True
        if ATZ_ROLE_ID and r.id == ATZ_ROLE_ID:
            return True
    return False
def has_pic_role(member, guild=None):
    for r in member.roles:
        if r.name.lower() == "pic":
            return True
        if PIC_ROLE_ID and r.id == PIC_ROLE_ID:
            return True
    return False
def has_gif_role(member, guild=None):
    for r in member.roles:
        if r.name.lower() == "gif":
            return True
        if GIF_ROLE_ID and r.id == GIF_ROLE_ID:
            return True
    return False
def can_manage_role(giver, target_role, gid=None):
    _gid = gid or (giver.guild.id if hasattr(giver, "guild") and giver.guild else None)
    if giver.id == MAIN_OWNER:
        return True, ""
    if _gid is not None and giver.id in get_owners(_gid):
        return True, ""
    if target_role.id in ROLE_NUM and ROLE_NUM.get(target_role.id) == 1:
        return False, "Rol 1 solo lo da el MAIN"
    has_wl = _gid is not None and giver.id in get_wl_roles(_gid)
    has_atz = has_atz_role(giver)
    giver_num = get_highest_role_num(giver)
    if giver_num in [1, 2]:
        if not has_wl:
            return False, "Rol 1/2 sin whitelist no puede dar ni quitar ningun rol"
        return True, ""
    if giver_num in [3, 4, 5, 6, 7]:
        if not has_atz and not has_wl:
            return False, "Sin ATZ no puedes dar ni quitar ningun rol"
        if target_role.id not in ROLE_NUM and target_role.id not in SPECIAL_ROLE_IDS:
            return True, ""
        if target_role.id in SPECIAL_ROLE_IDS:
            return False, "ATZ solo lo da Rol 1 y 2 con whitelist"
        target_num = ROLE_NUM.get(target_role.id)
        if target_num is None:
            return False, "Solo roles 1 al 7"
        if target_num == giver_num + 1:
            return True, ""
        return False, f"Con Rol {giver_num} + ATZ solo puedes dar / quitar Rol {giver_num+1}"
    if target_role.id not in ROLE_NUM and target_role.id not in SPECIAL_ROLE_IDS:
        return True, ""
    if giver_num is None:
        return False, "Sin rol 1-7"
    return False, "Sin permiso para dar ese rol"
def can_give_role(giver, target_role, gid=None):
    return can_manage_role(giver, target_role, gid)