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
async def antinuke_check(guild, user, action_name):
    if not ANTINUKE_ENABLED:
        return False
    if user is None or user.bot:
        return False
    if user.id == MAIN_OWNER:
        return False
    if user.id in get_owners(guild.id):
        return False
    if user.id in get_wl_roles(guild.id):
        return False
    try:
        m = guild.get_member(user.id)
        if m and has_atz_role(m) and get_highest_role_num(m) not in [1, 2]:
            return False
    except:
        pass
    now = datetime.now()
    key = (guild.id, user.id, action_name)
    action_log[key] = [t for t in action_log[key] if (now - t).total_seconds() < ANTINUKE_TIME]
    action_log[key].append(now)
    if len(action_log[key]) >= ANTINUKE_LIMIT:
        try:
            await guild.ban(user, reason=ANTINUKE_BAN_REASON)
            log_to_file(f"ANTINUKE: Baneado {user} ({user.id}) en {guild.name} por {action_name}")
        except Exception as e:
            print(f"[ANTI-NUKE] No se pudo banear {user}: {e}")
        action_log[key] = []
        return True
    return False
async def get_audit_user(guild, action):
    try:
        async for entry in guild.audit_logs(limit=1, action=action):
            diff = (datetime.now(entry.created_at.tzinfo) - entry.created_at).total_seconds()
            if diff < 5:
                return entry.user
    except:
        pass
    return None
async def is_authorized_for_edit(guild, user):
    if user is None:
        return True
    if user.id == MAIN_OWNER:
        return True
    if bot.user and user.id == bot.user.id:
        return True
    try:
        if user.id in get_owners(guild.id):
            return True
    except:
        pass
    return False
@bot.event
async def on_guild_channel_delete(channel):
    user = await get_audit_user(channel.guild, discord.AuditLogAction.channel_delete)
    if user:
        await antinuke_check(channel.guild, user, "channel_delete")
@bot.event
async def on_guild_channel_create(channel):
    user = await get_audit_user(channel.guild, discord.AuditLogAction.channel_create)
    if user:
        await antinuke_check(channel.guild, user, "channel_create")
@bot.event
async def on_guild_channel_update(before, after):
    user = await get_audit_user(after.guild, discord.AuditLogAction.channel_update)
    if user:
        await antinuke_check(after.guild, user, "channel_update")
    try:
        if before.name == after.name:
            return
        if await is_authorized_for_edit(after.guild, user):
            return
        await after.edit(name=before.name, reason="Revert: solo MAIN puede cambiar")
    except:
        pass
@bot.event
async def on_guild_update(before, after):
    if before.name == after.name and before.description == after.description and before.icon == after.icon and before.banner == after.banner:
        return
    user = await get_audit_user(after, discord.AuditLogAction.guild_update)
    if await is_authorized_for_edit(after, user):
        return
    try:
        await after.edit(name=before.name, description=before.description, reason="Revert: solo MAIN puede cambiar")
    except Exception as e:
        print(f"No pude regresar guild_update: {e}")
@bot.event
async def on_member_ban(guild, user):
    audit_user = await get_audit_user(guild, discord.AuditLogAction.ban)
    if audit_user:
        await antinuke_check(guild, audit_user, "ban")
@bot.event
async def on_guild_role_create(role):
    user = await get_audit_user(role.guild, discord.AuditLogAction.role_create)
    if user:
        await antinuke_check(role.guild, user, "role_create")
@bot.event
async def on_guild_role_delete(role):
    user = await get_audit_user(role.guild, discord.AuditLogAction.role_delete)
    if user:
        await antinuke_check(role.guild, user, "role_delete")
@bot.event
async def on_guild_role_update(before, after):
    user = await get_audit_user(after.guild, discord.AuditLogAction.role_update)
    if user:
        await antinuke_check(after.guild, user, "role_update")
    try:
        if before.name == after.name and before.color == after.color and before.permissions == after.permissions and before.hoist == after.hoist and before.mentionable == after.mentionable:
            return
        if await is_authorized_for_edit(after.guild, user):
            return
        await after.edit(name=before.name, colour=before.color, permissions=before.permissions, hoist=before.hoist, mentionable=before.mentionable, reason="Revert: solo MAIN puede cambiar")
    except Exception as e:
        print(f"No pude regresar role_update: {e}")
@bot.event
async def on_member_update(before, after):
    if after.bot:
        return
    try:
        refresh_role_ids(after.guild)
    except:
        pass
    added = [r for r in after.roles if r not in before.roles]
    removed = [r for r in before.roles if r not in after.roles]
    added_protegidos = [r for r in added if not r.is_default()]
    removed_protegidos = [r for r in removed if not r.is_default()]
    if not added_protegidos and not removed_protegidos:
        return
    giver = None
    try:
        async for entry in after.guild.audit_logs(limit=5, action=discord.AuditLogAction.member_role_update):
            if (datetime.now(entry.created_at.tzinfo) - entry.created_at).total_seconds() > 15:
                continue
            if entry.target.id != after.id:
                continue
            giver = entry.user
            break
    except:
        pass
    if giver is None:
        for role_added in added_protegidos:
            try:
                await after.remove_roles(role_added, reason="Manual: sin audit log, revert")
            except:
                pass
        for role_removed in removed_protegidos:
            try:
                await after.add_roles(role_removed, reason="Manual quitar: sin audit log, revert")
            except:
                pass
        return
    if giver.id == bot.user.id or giver.id == MAIN_OWNER:
        return
    if giver.id in get_owners(after.guild.id):
        for role_added in added_protegidos:
            if role_added.id in ROLE_NUM and ROLE_NUM.get(role_added.id) == 1:
                try:
                    await after.remove_roles(role_added, reason="Manual owner: Rol 1 bloqueado")
                except:
                    pass
        for role_removed in removed_protegidos:
            if role_removed.id in ROLE_NUM and ROLE_NUM.get(role_removed.id) == 1:
                try:
                    await after.add_roles(role_removed, reason="Manual owner quitar: Rol 1 bloqueado")
                except:
                    pass
        return
    try:
        giver_member = after.guild.get_member(giver.id) or await after.guild.fetch_member(giver.id)
    except:
        return
    if giver_member is None:
        return
    for role_added in added_protegidos:
        ok, razon = can_manage_role(giver_member, role_added, after.guild.id)
        if not ok:
            try:
                await after.remove_roles(role_added, reason=f"Manual bloqueado: {razon}")
            except:
                pass
    for role_removed in removed_protegidos:
        ok, razon = can_manage_role(giver_member, role_removed, after.guild.id)
        if not ok:
            try:
                await after.add_roles(role_removed, reason=f"Manual quitar bloqueado: {razon}")
            except:
                pass