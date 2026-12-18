import discord
from discord.ext import commands
import json
import os
import asyncio
import re
import aiohttp

TOKEN = "TU_TOKEN_AQUI"
PREFIX = ","
MAIN_OWNER = 0 # TU ID

intents = discord.Intents.all()
bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)

DATA_FILE = "data.json"
PERMS_FILE = "perms_backup.json"
ROLES_BACKUP_FILE = "roles_backup.json"
VFY_FILE = "vfy.json"
ANTINUKE_ENABLED = True

EMOJI_LOCK = "🔒"
EMOJI_UNLOCK = "🔓"
EMOJI_GHOST = "👻"
EMOJI_REVEAL = "👁️"
EMOJI_CLAIM = "👑"
EMOJI_DISCONNECT = "🔌"
EMOJI_ACTIVITY = "🎮"
EMOJI_VIEW = "ℹ️"
EMOJI_INCREASE = "➕"
EMOJI_DECREASE = "➖"

data = {"guilds": {}}
perms_backup = {}
vfy_data = {}
welcome_channel = {}
goodbye_channel = {}
welcome_setter = {}
goodbye_setter = {}
vm_category = {}
vm_join_channel = {}
vm_panel_channel = {}
vm_temp_channels = {}
vm_owners = {}
vfy_sessions = {}
pending_leave = set()
ROLE_PIC_ID = 0
ROLE_GIF_ID = 0
ROLE_ATZ_ID = 0
ROLE_IDS = {}

def load_data():
    global data, perms_backup, vfy_data
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except:
            data = {"guilds": {}}
    if "guilds" not in data:
        data["guilds"] = {}
    if os.path.exists(PERMS_FILE):
        try:
            with open(PERMS_FILE, "r", encoding="utf-8") as f:
                perms_backup = json.load(f)
        except:
            pass
    if os.path.exists(VFY_FILE):
        try:
            with open(VFY_FILE, "r", encoding="utf-8") as f:
                vfy_data = json.load(f)
        except:
            pass
    for gid, gd in data.get("guilds", {}).items():
        try:
            gid_int = int(gid)
            if gd.get("welcome"):
                welcome_channel[gid_int] = gd["welcome"]
            if gd.get("goodbye"):
                goodbye_channel[gid_int] = gd["goodbye"]
        except:
            pass

def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def save_perms_backup(d):
    with open(PERMS_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=4)

def save_vfy():
    with open(VFY_FILE, "w", encoding="utf-8") as f:
        json.dump(vfy_data, f, indent=4)

def log_to_file(msg):
    try:
        with open("bot.log", "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except:
        pass

load_data()

def get_guild_data(gid):
    gid = str(gid)
    if gid not in data["guilds"]:
        data["guilds"][gid] = {"owners": [], "whitelist_pings": [], "whitelist_roles": [], "welcome": None, "goodbye": None}
    return data["guilds"][gid]

def get_owners(gid):
    return get_guild_data(gid).get("owners", [])

def get_wl_pings(gid):
    return get_guild_data(gid).get("whitelist_pings", [])

def get_wl_roles(gid):
    return get_guild_data(gid).get("whitelist_roles", [])

def is_main(ctx):
    return ctx.author.id == MAIN_OWNER

def get_top10_roles(guild):
    roles = [r for r in guild.roles if not r.is_default() and not r.managed]
    roles.sort(key=lambda x: x.position, reverse=True)
    return roles[:10]

def get_backup_roles(guild):
    return get_top10_roles(guild)

def refresh_role_ids(guild):
    global ROLE_PIC_ID, ROLE_GIF_ID, ROLE_ATZ_ID, ROLE_IDS
    ROLE_IDS = {}
    for r in guild.roles:
        ln = r.name.lower()
        ROLE_IDS[ln] = r.id
        if ln == "pic":
            ROLE_PIC_ID = r.id
        if ln == "gif":
            ROLE_GIF_ID = r.id
        if ln == "atz":
            ROLE_ATZ_ID = r.id

def has_pic_role(member):
    return any(r.id == ROLE_PIC_ID for r in member.roles) if ROLE_PIC_ID else any(r.name.lower() == "pic" for r in member.roles)

def has_gif_role(member):
    return any(r.id == ROLE_GIF_ID for r in member.roles) if ROLE_GIF_ID else any(r.name.lower() == "gif" for r in member.roles)

def has_atz_role(member):
    return any(r.id == ROLE_ATZ_ID for r in member.roles) if ROLE_ATZ_ID else any(r.name.lower() == "atz" for r in member.roles)

ROLES_1_TO_7 = ["1", "2", "3", "4", "5", "6", "7"]
ROLES_1_TO_2 = ["1", "2"]
ROLES_1_TO_5 = ["1", "2", "3", "4", "5"]

def embed_base(title, desc, author):
    e = discord.Embed(title=title, description=desc, color=0x111111)
    if author:
        e.set_footer(text=f"requested • @{author.name}", icon_url=author.display_avatar.url if author.display_avatar else None)
    return e

def embed_with_footer(title, desc, author):
    return embed_base(title, desc, author)

def embed_success(title, desc, author):
    return embed_base(title, desc, author)

def embed_error(msg, author):
    return embed_base("Error", msg, author)

def embed_action(title, desc, member):
    e = discord.Embed(title=title, description=desc, color=0x111111)
    if member:
        e.set_footer(text=f"requested • @{member.name}", icon_url=member.display_avatar.url if member.display_avatar else None)
    return e

def usage_embed(usage, author):
    return embed_base("Uso", f"`{usage}`", author)

def no_perm_embed(author):
    return embed_base("Sin permisos", "No tienes permiso para usar esto.", author)

async def check_main(ctx):
    if ctx.author.id != MAIN_OWNER:
        await ctx.send(embed=no_perm_embed(ctx.author))
        return False
    return True

async def check_owner(ctx):
    if ctx.author.id != MAIN_OWNER and ctx.author.id not in get_owners(ctx.guild.id):
        await ctx.send(embed=no_perm_embed(ctx.author))
        return False
    return True

async def check_roles(ctx, allowed):
    if ctx.author.id == MAIN_OWNER or ctx.author.id in get_owners(ctx.guild.id):
        return True
    for r in ctx.author.roles:
        if r.name in allowed or r.name.lower() in [a.lower() for a in allowed]:
            return True
        if r.name.split()[0] in allowed:
            return True
    await ctx.send(embed=no_perm_embed(ctx.author))
    return False

# ARREGLO 1 POR 1: compara por posicion, no por nombre
def can_manage_role(author, role, gid):
    if author.id == MAIN_OWNER or author.id in get_owners(gid):
        return True, ""
    author_top = max([r.position for r in author.roles if not r.is_default()], default=0)
    if role.position >= author_top:
        return False, "No puedes dar/quitar un rol igual o mas alto que el tuyo"
    return True, ""

async def get_audit_user(guild, action):
    try:
        async for entry in guild.audit_logs(limit=5, action=action):
            return entry.user
    except:
        pass
    return None

async def antinuke_check(guild, user, accion):
    if not ANTINUKE_ENABLED:
        return
    if user is None or user.id == bot.user.id:
        return
    if user.id == MAIN_OWNER or user.id in get_owners(guild.id):
        return
@bot.event
async def on_member_update(before, after):
    if before.roles == after.roles:
        return
    added = [r for r in after.roles if r not in before.roles]
    if not added:
        return
    try:
        async for entry in after.guild.audit_logs(limit=3, action=discord.AuditLogAction.member_role_update):
            if entry.target.id != after.id:
                continue
            giver = entry.user
            if giver is None or giver.id == bot.user.id:
                return
            if giver.id == MAIN_OWNER or giver.id in get_owners(after.guild.id):
                return
            try:
                giver_member = await after.guild.fetch_member(giver.id)
            except:
                giver_member = giver
            giver_top = 0
            if hasattr(giver_member, "roles"):
                giver_top = max([r.position for r in giver_member.roles if not r.is_default()], default=0)
            has_atz = any(r.name.lower() == "atz" for r in giver_member.roles)
            to_remove = []
            for rol in added:
                if rol.position >= giver_top:
                    if rol not in to_remove:
                        to_remove.append(rol)
                if rol.name.lower() in ["atz", "pic", "gif"] and not has_atz:
                    if rol not in to_remove:
                        to_remove.append(rol)
            if not to_remove:
                return
            # ARREGLO: quita 1 POR 1, 2 SEGUNDOS POR ROL, con fetch fresco
            for rol in to_remove:
                try:
                    fresh = await after.guild.fetch_member(after.id)
                    if rol in fresh.roles:
                        await fresh.remove_roles(rol, reason=f"Rol dado a mano sin permiso por {giver}")
                except Exception as e:
                    print(f"No pude quitar {rol.name}: {e}")
                await asyncio.sleep(2)
            return
    except Exception as e:
        print(f"Error on_member_update: {e}")

LINK_WORDS = ["http://", "https://", "www.", "discord.gg", "discord.com/invite", ".com", ".gg"]
@bot.event
async def on_message(message):
    if message.author.bot:
        await bot.process_commands(message)
        return
    if message.guild is None:
        await bot.process_commands(message)
        return
    try:
        refresh_role_ids(message.guild)
    except:
        pass
    gid = message.guild.id
    is_main_or_owner = message.author.id == MAIN_OWNER or message.author.id in get_owners(gid)
    if not is_main_or_owner:
        content_lower = message.content.lower()
        has_pic = has_pic_role(message.author)
        has_gif = has_gif_role(message.author)
        is_photo_attach = False
        is_gif_attach = False
        for att in message.attachments:
            fname = att.filename.lower()
            ctype = (att.content_type or "").lower()
            if fname.endswith(".gif") or "gif" in ctype:
                is_gif_attach = True
            elif fname.endswith((".png", ".jpg", ".jpeg", ".webp")) or ctype.startswith("image/"):
                is_photo_attach = True
        is_photo_link = bool(re.search(r"https?://\S+\.(png|jpg|jpeg|webp)(\?\S*)?", content_lower))
        is_gif_link = bool(re.search(r"https?://\S+\.gif(\?\S*)?", content_lower)) or "tenor.com" in content_lower or "giphy.com" in content_lower or "media.tenor" in content_lower or "tenor.gif" in content_lower
        if (is_photo_attach or is_photo_link) and not has_pic:
            try:
                await message.delete()
            except:
                pass
            return
        if (is_gif_attach or is_gif_link) and not has_gif:
            try:
                await message.delete()
            except:
                pass
            return
        for st in getattr(message, "stickers", []):
            try:
                if st.format and str(st.format).lower().find("gif") != -1 and not has_gif:
                    await message.delete()
                    return
            except:
                pass
    if message.author.id == MAIN_OWNER or message.author.id in get_owners(gid) or message.author.id in get_wl_pings(gid):
        await bot.process_commands(message)
        return
    is_ping = "@everyone" in message.content or "@here" in message.content or message.mention_everyone or len(message.role_mentions) > 0
    is_link = any(w in message.content.lower() for w in LINK_WORDS)
    if is_ping or is_link:
        try:
            await message.delete()
        except:
            pass
        if message.content.startswith(PREFIX):
            return
        return
    await bot.process_commands(message)

def find_role(guild, query):
    if not query:
        return None
    if query.isdigit():
        r = guild.get_role(int(query))
        if r:
            return r
    if query.startswith("<@&") and query.endswith(">"):
        try:
            rid = int(query[3:-1])
            r = guild.get_role(rid)
            if r:
                return r
        except:
            pass
    r = discord.utils.get(guild.roles, name=query)
    if r:
        return r
    for role in guild.roles:
        if role.name.lower() == query.lower():
            return role
    for role in guild.roles:
        if query.lower() in role.name.lower():
            return role
    return None

def find_member(guild, query):
    if not query:
        return None
    if query.isdigit():
        m = guild.get_member(int(query))
        if m:
            return m
    if query.startswith("<@") and query.endswith(">"):
        try:
            uid = int(query.replace("<@", "").replace("!", "").replace(">", ""))
            m = guild.get_member(uid)
            if m:
                return m
        except:
            pass
    m = discord.utils.get(guild.members, name=query)
    if m:
        return m
    for mem in guild.members:
        if mem.display_name.lower() == query.lower() or mem.name.lower() == query.lower():
            return mem
    return None
@bot.command(name=".")
async def guardar_roles_cmd(ctx):
    if not await check_main(ctx):
        return
    if os.path.exists(ROLES_BACKUP_FILE):
        await ctx.send(embed=embed_error("Ya guardaste una vez. Borra el archivo para volver a guardar.", ctx.author))
        return
    guild = ctx.guild
    top10 = get_backup_roles(guild)
    roles_guardados = []
    for idx, rol in enumerate(top10):
        roles_guardados.append({"nombre": rol.name, "color": rol.color.value, "permisos": rol.permissions.value, "mostrar_separado": rol.hoist, "mencionable": rol.mentionable, "orden": idx, "posicion": rol.position})
    with open(ROLES_BACKUP_FILE, "w", encoding="utf-8") as f:
        json.dump(roles_guardados, f, indent=4, ensure_ascii=False)
    lista = "\n".join([f"{i+1}. {r['nombre']}" for i, r in enumerate(roles_guardados)])
    await ctx.send(embed=embed_success("Guardados", f"`{len(roles_guardados)}` roles por jerarquia:\n{lista}\n\nYa puedes poner `,CNF` en el otro server", ctx.author))

@bot.command(name="CNF")
async def cnf_cmd(ctx):
    if not await check_main(ctx):
        return
    if not os.path.exists(ROLES_BACKUP_FILE):
        await ctx.send(embed=embed_error("No hay nada guardado. Primero pon `,.` en tu server principal.", ctx.author))
        return
    with open(ROLES_BACKUP_FILE, "r", encoding="utf-8") as f:
        roles_guardados = json.load(f)
    roles_guardados = sorted(roles_guardados, key=lambda x: x.get("orden", 0))
    guild = ctx.guild
    creados = []
    ya_existian = []
    creados_objs = {}
    for datos in reversed(roles_guardados):
        existente = discord.utils.get(guild.roles, name=datos["nombre"])
        if existente:
            ya_existian.append(datos["nombre"])
            creados_objs[datos["nombre"]] = existente
            continue
        try:
            nuevo = await guild.create_role(name=datos["nombre"], colour=discord.Colour(datos["color"]), permissions=discord.Permissions(datos["permisos"]), hoist=datos["mostrar_separado"], mentionable=datos["mencionable"], reason=f"Creado con ,CNF por {ctx.author}")
            creados.append(datos["nombre"])
            creados_objs[datos["nombre"]] = nuevo
            await asyncio.sleep(0.7)
        except Exception as e:
            await ctx.send(embed=embed_error(f"No pude crear {datos['nombre']}: {e}", ctx.author))

@bot.command(name="r")
async def r_cmd(ctx, action=None, user_arg=None, *, role_name=None):
    if not await check_roles(ctx, ROLES_1_TO_7):
        return
    try:
        if action is None or action.lower() not in ["add", "remove"]:
            await ctx.send(embed=usage_embed(",r add (mencion) nombre rol", ctx.author))
            return
        action = action.lower()
        target = None
        if user_arg and "<@" in user_arg:
            m = re.search(r"\d+", user_arg)
            if m:
                try:
                    # FETCH FRESCO para que no se buguee con cache viejo
                    target = await ctx.guild.fetch_member(int(m.group(0)))
                except:
                    target = ctx.guild.get_member(int(m.group(0)))
        if target is None:
            await ctx.send(embed=usage_embed(",r add (mencion) nombre rol", ctx.author))
            return
        if not role_name:
            await ctx.send(embed=usage_embed(",r add (mencion) nombre rol", ctx.author))
            return
        role = find_role(ctx.guild, role_name)
        if not role:
            await ctx.send(embed=embed_error("Rol no encontrado", ctx.author))
            return
        try:
            author_fresh = await ctx.guild.fetch_member(ctx.author.id)
        except:
            author_fresh = ctx.author
        # refrescar target otra vez antes de checar si ya lo tiene
        try:
            target = await ctx.guild.fetch_member(target.id)
        except:
            pass
        if action == "add":
            if role in target.roles:
                await ctx.send(embed=embed_error("Ya tiene el rol", ctx.author))
                return
            ok, razon = can_manage_role(author_fresh, role, ctx.guild.id)
            if not ok:
                await ctx.send(embed=embed_base("Bloqueado", razon, ctx.author))
                return
            await target.add_roles(role, reason=f"Rol agregado por {ctx.author}")
            await asyncio.sleep(2)
            await ctx.send(embed=embed_action("Rol agregado", f"added {role.name}", target))
        else:
            if role not in target.roles:
                await ctx.send(embed=embed_error("No tiene el rol", ctx.author))
                return
            ok, razon = can_manage_role(author_fresh, role, ctx.guild.id)
            if not ok:
                await ctx.send(embed=embed_base("Bloqueado", razon, ctx.author))
                return
            await target.remove_roles(role, reason=f"Rol quitado por {ctx.author}")
            await asyncio.sleep(2)
            await ctx.send(embed=embed_action("Rol quitado", f"removed {role.name}", target))
    except discord.Forbidden:
        await ctx.send(embed=embed_error("Sin permisos - El rol del bot tiene que estar ARRIBA del Rol 1 y 2", ctx.author))
    except Exception as e:
        await ctx.send(embed=embed_error("Error", ctx.author))

class RolesView(discord.ui.View):
    def __init__(self, author, pages):
        super().__init__(timeout=120)
        self.author = author
        self.pages = pages
        self.current = 0
        self.update_buttons()
    def update_buttons(self):
        self.prev_btn.disabled = self.current == 0
        self.next_btn.disabled = self.current >= len(self.pages) - 1
    def make_embed(self):
        e = discord.Embed(title=f"Roles [{sum(len(p) for p in self.pages)}]", description="\n".join(self.pages[self.current]), color=0x111111)
        e.set_footer(text=f"Pagina {self.current + 1}/{len(self.pages)} • requested • @{self.author.name}", icon_url=self.author.display_avatar.url if self.author.display_avatar else None)
        return e
    @discord.ui.button(emoji="⬅️", style=discord.ButtonStyle.secondary)
    async def prev_btn(self, interaction, button):
        if interaction.user.id != self.author.id:
            await interaction.response.send_message(embed=embed_error("Solo quien lo pidio", interaction.user), ephemeral=True)
            return
        if self.current > 0:
            self.current -= 1
            self.update_buttons()
            await interaction.response.edit_message(embed=self.make_embed(), view=self)
    @discord.ui.button(emoji="➡️", style=discord.ButtonStyle.secondary)
    async def next_btn(self, interaction, button):
        if interaction.user.id != self.author.id:
            await interaction.response.send_message(embed=embed_error("Solo quien lo pidio", interaction.user), ephemeral=True)
            return
        if self.current < len(self.pages) - 1:
            self.current += 1
            self.update_buttons()
            await interaction.response.edit_message(embed=self.make_embed(), view=self)
@bot.command(name="roles")
async def roles_cmd(ctx, member: discord.Member = None):
    if not await check_roles(ctx, ROLES_1_TO_7):
        return
    if member is not None:
        roles = [r.mention for r in member.roles[1:]]
        desc = "\n".join(roles) if roles else "Sin roles"
        await ctx.send(embed=embed_with_footer(f"Roles de {member.display_name}", desc, ctx.author))
        return
    all_roles = [r for r in reversed(ctx.guild.roles) if not r.is_default()]
    if not all_roles:
        await ctx.send(embed=embed_with_footer("Roles", "Sin roles", ctx.author))
        return
    lines = []
    for i, r in enumerate(all_roles, start=1):
        lines.append(f"`{i}.` {r.mention} • `{len(r.members)}`")
    per_page = 15
    pages = [lines[i:i+per_page] for i in range(0, len(lines), per_page)]
    view = RolesView(ctx.author, pages)
    await ctx.send(embed=view.make_embed(), view=view)

@bot.command(name="roleinfo")
async def roleinfo_cmd(ctx, *, role_name=None):
    if not await check_roles(ctx, ROLES_1_TO_7):
        return
    if not role_name:
        await ctx.send(embed=usage_embed(",roleinfo (nombre del rol)", ctx.author))
        return
    role = find_role(ctx.guild, role_name)
    if not role:
        await ctx.send(embed=embed_error(f"Rol no encontrado", ctx.author))
        return
    e = embed_base(f"{role.name}", "", ctx.author)
    e.add_field(name="ID", value=f"`{role.id}`", inline=True)
    e.add_field(name="Miembros", value=f"`{len(role.members)}`", inline=True)
    e.add_field(name="Color", value=f"`{str(role.color)}`", inline=True)
    e.add_field(name="Creado", value=f"<t:{int(role.created_at.timestamp())}:F>", inline=False)
    await ctx.send(embed=e)

@bot.command(name="own")
async def own_cmd(ctx, action=None, member: discord.Member = None):
    if not is_main(ctx):
        await ctx.send(embed=no_perm_embed(ctx.author))
        return
    gid = ctx.guild.id
    gd = get_guild_data(gid)
    if action == "list":
        lst = [f"<@{i}>" for i in gd.get("owners", [])] or ["Vacio"]
        lst.append(f"<@{MAIN_OWNER}> (MAIN en todos)")
        await ctx.send(embed=embed_base(f"Owners de {ctx.guild.name}", "\n".join(lst), ctx.author))
        return
    if action == "clear":
        gd["owners"] = []
        save_data()
        await ctx.send(embed=embed_success("Owners limpiados (solo este server)", "", ctx.author))
        return
    if action in ["add", "remove"] and member:
        if action == "add":
            if member.id not in gd["owners"] and member.id != MAIN_OWNER:
                gd["owners"].append(member.id)
                save_data()
            await ctx.send(embed=embed_action("Owner agregado", "owner added", member))
        else:
            if member.id == MAIN_OWNER:
                await ctx.send(embed=embed_error("No puedes quitar al MAIN", ctx.author))
                return
            if member.id in gd["owners"]:
                gd["owners"].remove(member.id)
                save_data()
            await ctx.send(embed=embed_action("Owner quitado", "owner removed", member))
        return
    await ctx.send(embed=usage_embed(",own add (mencion) | ,own remove (mencion) | ,own list | ,own clear", ctx.author))

@bot.command(name="perms")
async def perms_cmd(ctx, action=None):
    if not await check_main(ctx):
        return
    if action is None or action.lower() not in ["off", "on"]:
        await ctx.send(embed=usage_embed(",perms off | ,perms on", ctx.author))
        return
    action = action.lower()
    guild = ctx.guild
    if action == "off":
        guild_backup = {}
        for role in guild.roles:
            guild_backup[str(role.id)] = role.permissions.value
        perms_backup[str(guild.id)] = guild_backup
        save_perms_backup(perms_backup)
        bot_top = guild.me.top_role if guild.me else None
        count = 0
        for role in guild.roles:
            if role.is_default():
                continue
            if bot_top and role.id == bot_top.id:
                continue
            if role.managed:
                continue
            if role.permissions.value == 0:
                continue
            try:
                await role.edit(permissions=discord.Permissions(0), reason=f"Perms off por {ctx.author}")
                count += 1
                await asyncio.sleep(0.5)
            except:
                pass
        await ctx.send(embed=embed_success("Permisos apagados", f"`{count}` roles", ctx.author))
        return
    if action == "on":
        guild_backup = perms_backup.get(str(guild.id))
        if not guild_backup:
            await ctx.send(embed=embed_error("Sin respaldo", ctx.author))
            return
        count = 0
        for role in guild.roles:
            val = guild_backup.get(str(role.id))
            if val is None:
                continue
            try:
                await role.edit(permissions=discord.Permissions(int(val)), reason=f"Perms on por {ctx.author}")
                count += 1
                await asyncio.sleep(0.5)
            except:
                pass
        await ctx.send(embed=embed_success("Permisos restaurados", f"`{count}` roles", ctx.author))
        return
@bot.command(name="wl")
async def wl_cmd(ctx):
    if not await check_owner(ctx):
        return
    gid = ctx.guild.id
    gd = get_guild_data(gid)
    parts = ctx.message.content.split()
    if len(parts) == 2 and parts[1].lower() == "list":
        p_list = [f"<@{uid}>" for uid in gd.get("whitelist_pings", [])] or ["Vacia"]
        r_list = [f"<@{uid}>" for uid in gd.get("whitelist_roles", [])] or ["Vacia"]
        desc = f"**PINGS - {ctx.guild.name}**\n" + "\n".join(p_list)
        desc += f"\n\n**ROLES - {ctx.guild.name}**\n" + "\n".join(r_list)
        await ctx.send(embed=embed_base("Whitelist", desc, ctx.author))
        return
    if len(parts) == 2 and parts[1].lower() == "clear":
        gd["whitelist_pings"] = []
        gd["whitelist_roles"] = []
        save_data()
        await ctx.send(embed=embed_success("Whitelist limpiada (solo este server)", "", ctx.author))
        return
    if len(parts) < 4:
        await ctx.send(embed=usage_embed(",wl p add (mencion) | ,wl r add (mencion) | ,wl list | ,wl clear", ctx.author))
        return
    tipo = parts[1].lower()
    sub = parts[2].lower()
    if tipo not in ["p", "r"] or sub not in ["add", "remove"]:
        await ctx.send(embed=usage_embed(",wl p add (mencion) | ,wl r add (mencion)", ctx.author))
        return
    try:
        target = await commands.MemberConverter().convert(ctx, parts[3])
    except:
        await ctx.send(embed=usage_embed(",wl p add (mencion) | ,wl r add (mencion)", ctx.author))
        return
    key = "whitelist_pings" if tipo == "p" else "whitelist_roles"
    nombre = "PINGS" if tipo == "p" else "ROLES"
    if sub == "add":
        if target.id in gd[key]:
            await ctx.send(embed=embed_error(f"Ya esta en whitelist", ctx.author))
            return
        gd[key].append(target.id)
        save_data()
        await ctx.send(embed=embed_action("Whitelist agregado", f"whitelist {nombre} added", target))
    else:
        if target.id not in gd[key]:
            await ctx.send(embed=embed_error(f"No esta en whitelist", ctx.author))
            return
        gd[key].remove(target.id)
        save_data()
        await ctx.send(embed=embed_action("Whitelist quitado", f"whitelist {nombre} removed", target))

@bot.command(name="massban")
async def massban_cmd(ctx, *members: discord.Member):
    if not await check_main(ctx):
        return
    if not members:
        await ctx.send(embed=usage_embed(",massban @user @user @user", ctx.author))
        return
    count = 0
    for m in members:
        try:
            if m.id == MAIN_OWNER or m.id in get_owners(ctx.guild.id):
                continue
            await m.ban(reason=f"Massban por {ctx.author}")
            count += 1
            await ctx.send(embed=embed_action("Baneado", "banned", m))
            await asyncio.sleep(2)
        except:
            pass
    await ctx.send(embed=embed_success("Massban", f"`{count}` baneados", ctx.author))

@bot.command(name="unban")
async def unban_cmd(ctx, user_id: int = None):
    if not await check_owner(ctx):
        return
    if not user_id:
        await ctx.send(embed=usage_embed(",unban (ID)", ctx.author))
        return
    try:
        user = await bot.fetch_user(user_id)
        await ctx.guild.unban(user, reason=f"Unban por {ctx.author}")
        await ctx.send(embed=embed_action("Desbaneado", "unbanned", user))
    except discord.NotFound:
        await ctx.send(embed=embed_error("No esta baneado", ctx.author))
    except Exception as e:
        await ctx.send(embed=embed_error(f"Error", ctx.author))

@bot.command(name="unbanmass")
async def unbanmass_cmd(ctx, *, ids_text=None):
    if not await check_main(ctx):
        return
    if not ids_text:
        await ctx.send(embed=usage_embed(",unbanmass + lista de IDs abajo", ctx.author))
        return
    count = 0
    for part in ids_text.replace(",", " ").replace("\n", " ").split():
        try:
            uid = int(part)
            user = await bot.fetch_user(uid)
            await ctx.guild.unban(user, reason=f"Unbanmass por {ctx.author}")
            count += 1
            await asyncio.sleep(2)
        except:
            pass
    await ctx.send(embed=embed_success("Desbaneados", f"`{count}`", ctx.author))

@bot.command(name="banlist")
async def banlist_cmd(ctx):
    if not await check_owner(ctx):
        return
    try:
        bans = []
        async for entry in ctx.guild.bans(limit=100):
            bans.append(f"`{entry.user.name}` - `{entry.user.id}`")
        if not bans:
            await ctx.send(embed=embed_base("Banlist", "Nadie baneado", ctx.author))
            return
        desc = "\n".join(bans[:20])
        if len(bans) > 20:
            desc += f"\n... y {len(bans)-20} mas"
        await ctx.send(embed=embed_base(f"Banlist [{len(bans)}]", desc, ctx.author))
    except Exception as e:
        await ctx.send(embed=embed_error(f"Error", ctx.author))

@bot.command(name="ban")
async def ban_cmd(ctx, member: discord.Member = None, *, reason="Sin razon"):
    if not await check_roles(ctx, ROLES_1_TO_2):
        return
    if not member:
        await ctx.send(embed=usage_embed(",ban (mencion) (razon)", ctx.author))
        return
    if member.id == MAIN_OWNER or member.id in get_owners(ctx.guild.id):
        await ctx.send(embed=embed_error("No puedes banear a un Owner", ctx.author))
        return
    try:
        await member.ban(reason=reason)
        await ctx.send(embed=embed_action("Baneado", "banned", member))
    except Exception as e:
        await ctx.send(embed=embed_error(f"Error", ctx.author))

@bot.command(name="kick")
async def kick_cmd(ctx, member: discord.Member = None, *, reason="Sin razon"):
    if not await check_roles(ctx, ROLES_1_TO_2):
        return
    if not member:
        await ctx.send(embed=usage_embed(",kick (mencion) (razon)", ctx.author))
        return
    if member.id == MAIN_OWNER or member.id in get_owners(ctx.guild.id):
        await ctx.send(embed=embed_error("No puedes kickear a un Owner", ctx.author))
        return
    try:
        await member.kick(reason=reason)
        await ctx.send(embed=embed_action("Expulsado", "kicked", member))
    except Exception as e:
        await ctx.send(embed=embed_error(f"Error", ctx.author))

@bot.command(name="nick")
async def nick_cmd(ctx, member: discord.Member = None, *, new_nick=None):
    if not await check_roles(ctx, ROLES_1_TO_2):
        return
    if not member or not new_nick:
        await ctx.send(embed=usage_embed(",nick (mencion) (nuevo nick)", ctx.author))
        return
    try:
        await member.edit(nick=new_nick, reason=f"Nick por {ctx.author}")
        await ctx.send(embed=embed_action("Apodo cambiado", f"nick -> {new_nick}", member))
    except Exception as e:
        await ctx.send(embed=embed_error(f"Error", ctx.author))

@bot.command(name="lock")
async def lock_cmd(ctx):
    if not await check_roles(ctx, ROLES_1_TO_2):
        return
    try:
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
        await ctx.send(embed=embed_success("Canal bloqueado", "", ctx.author))
    except Exception as e:
        await ctx.send(embed=embed_error(f"Error", ctx.author))

@bot.command(name="unlock")
async def unlock_cmd(ctx):
    if not await check_roles(ctx, ROLES_1_TO_2):
        return
    try:
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=True)
        await ctx.send(embed=embed_success("Canal desbloqueado", "", ctx.author))
    except Exception as e:
        await ctx.send(embed=embed_error(f"Error", ctx.author))

@bot.command(name="clear")
async def clear_cmd(ctx, cantidad: int = None):
    if not await check_roles(ctx, ROLES_1_TO_5):
        return
    if not cantidad:
        await ctx.send(embed=usage_embed(",clear (cantidad)", ctx.author))
        return
    if cantidad > 500:
        await ctx.send(embed=embed_error("Maximo 500", ctx.author))
        return
    try:
        deleted = await ctx.channel.purge(limit=cantidad + 1)
        msg = await ctx.send(embed=embed_success("Mensajes borrados", f"`{len(deleted)-1}`", ctx.author))
        await asyncio.sleep(3)
        try:
            await msg.delete()
        except:
            pass
    except Exception as e:
        await ctx.send(embed=embed_error(f"Error", ctx.author))
@bot.command(name="userinfo")
async def userinfo_cmd(ctx, member: discord.Member = None):
    if not await check_roles(ctx, ROLES_1_TO_7):
        return
    m = member or ctx.author
    e = embed_with_footer(f"{m.display_name}", "", ctx.author)
    if m.display_avatar:
        e.set_thumbnail(url=m.display_avatar.url)
        e.set_image(url=m.display_avatar.url)
    created = f"<t:{int(m.created_at.timestamp())}:F> (<t:{int(m.created_at.timestamp())}:R>)"
    joined = f"<t:{int(m.joined_at.timestamp())}:F> (<t:{int(m.joined_at.timestamp())}:R>)" if m.joined_at else "Desconocido"
    roles = [r.mention for r in m.roles if not r.is_default()][::-1]
    roles_str = ", ".join(roles[:10]) + (f" +{len(roles)-10} mas" if len(roles) > 10 else "") if roles else "Ninguno"
    e.add_field(name="General", value=f"**Tag:** {m.name}\n**Nombre:** {m.display_name}\n**ID:** {m.id}\n**Bot:** {'Si' if m.bot else 'No'}\n**Creado:** {created}", inline=False)
    e.add_field(name="Servidor", value=f"**Se unio:** {joined}\n**Estado:** {str(m.status).capitalize()}\n**Boost:** {'Si' if m.premium_since else 'No'}", inline=False)
    e.add_field(name=f"Roles [{len(m.roles)-1}]", value=roles_str, inline=False)
    await ctx.send(embed=e)

@bot.command(name="serverinfo")
async def serverinfo_cmd(ctx):
    if not await check_roles(ctx, ROLES_1_TO_7):
        return
    g = ctx.guild
    e = embed_with_footer(f"{g.name}", g.description or "Sin descripcion", ctx.author)
    if g.icon:
        e.set_thumbnail(url=g.icon.url)
        e.set_image(url=g.icon.url)
    if g.banner:
        e.set_image(url=g.banner.url)
    e.add_field(name="General", value=f"**ID:** {g.id}\n**Owner:** <@{g.owner_id}>\n**Creado:** <t:{int(g.created_at.timestamp())}:F>\n**Boosts:** {g.premium_subscription_count} (Nivel {g.premium_tier})", inline=False)
    e.add_field(name="Miembros", value=f"**Total:** {g.member_count}\n**Humanos:** {len([m for m in g.members if not m.bot])}\n**Bots:** {len([m for m in g.members if m.bot])}", inline=True)
    e.add_field(name="Canales", value=f"**Total:** {len(g.channels)}\n**Texto:** {len(g.text_channels)}\n**Voz:** {len(g.voice_channels)}", inline=True)
    e.add_field(name="Roles / Emojis", value=f"**Roles:** {len(g.roles)}\n**Emojis:** {len(g.emojis)}\n**Stickers:** {len(g.stickers)}", inline=True)
    await ctx.send(embed=e)

@bot.command(name="avatar")
async def avatar_cmd(ctx, member: discord.Member = None):
    if not await check_roles(ctx, ROLES_1_TO_7):
        return
    m = member or ctx.author
    e = embed_action("Avatar", "avatar", m)
    if m.display_avatar:
        e.set_image(url=m.display_avatar.url)
    await ctx.send(embed=e)

@bot.command(name="say")
async def say_cmd(ctx, *, texto=None):
    if not await check_roles(ctx, ROLES_1_TO_2):
        return
    if not texto:
        await ctx.send(embed=usage_embed(",say (texto)", ctx.author))
        return
    try:
        await ctx.message.delete()
    except:
        pass
    await ctx.send(embed=embed_with_footer("", texto, ctx.author))

EMOJI_REGEX = re.compile(r"<(a)?:([a-zA-Z0-9_]+):(\d+)>")
@bot.command(name="steal", aliases=["rob", "robemoji", "addemoji", "stealemoji"])
async def steal_cmd(ctx, *args):
    if not await check_roles(ctx, ROLES_1_TO_2):
        return
    if not ctx.guild.me.guild_permissions.manage_emojis:
        await ctx.send(embed=embed_error("Sin permiso Manage Emojis", ctx.author))
        return
    content = " ".join(args) + " " + ctx.message.content
    matches = EMOJI_REGEX.findall(content)
    seen = set()
    unique = []
    for m in matches:
        if m[2] not in seen:
            seen.add(m[2])
            unique.append(m)
    matches = unique
    if matches:
        libre = ctx.guild.emoji_limit - len(ctx.guild.emojis)
        if len(matches) > libre:
            await ctx.send(embed=embed_error(f"Solo hay espacio para {libre}", ctx.author))
            return
        status = await ctx.send(embed=embed_base("Robando emojis", f"{len(matches)} emojis...", ctx.author))
        async def download_one(session, sem, animated, emoji_name, emoji_id):
            async with sem:
                ext = "gif" if animated == "a" else "png"
                url = f"https://cdn.discordapp.com/emojis/{emoji_id}.{ext}?size=128"
                try:
                    async with session.get(url) as resp:
                        if resp.status != 200:
                            return (emoji_name, emoji_id, animated, None)
                        data = await resp.read()
                        return (emoji_name, emoji_id, animated, data)
                except:
                    return (emoji_name, emoji_id, animated, None)
        sem_dl = asyncio.Semaphore(20)
        async with aiohttp.ClientSession() as session:
            results = await asyncio.gather(*[download_one(session, sem_dl, a, n, i) for a, n, i in matches])
        existing_names = set(e.name for e in ctx.guild.emojis)
        used_names = set(existing_names)
        prepared = []
        fallidos = []
        for emoji_name, emoji_id, animated, img_bytes in results:
            if not img_bytes:
                fallidos.append(emoji_name)
                continue
            clean = re.sub(r'[^a-zA-Z0-9_]', '', emoji_name).lower()[:32]
            if not clean or len(clean) < 2:
                clean = f"emoji_{emoji_id}"[:32]
            base = clean
            counter = 1
            while clean in used_names:
                clean = f"{base}_{counter}"[:32]
                counter += 1
            used_names.add(clean)
            prepared.append((clean, img_bytes, emoji_name))
        robados = []
        for clean, img_bytes, orig_name in prepared:
            try:
                new_emoji = await ctx.guild.create_custom_emoji(name=clean, image=img_bytes, reason=f"Steal por {ctx.author}")
                robados.append(f"{new_emoji}")
                await asyncio.sleep(1.0)
            except discord.HTTPException as e:
                if e.code == 30008:
                    fallidos.append(f"{orig_name} (sin espacio)")
                    break
                if getattr(e, "status", 0) == 429:
                    try:
                        retry = float(getattr(e, "retry_after", 2))
                    except:
                        retry = 2
                    await asyncio.sleep(retry + 0.5)
                    try:
                        new_emoji = await ctx.guild.create_custom_emoji(name=clean, image=img_bytes, reason=f"Steal por {ctx.author}")
                        robados.append(f"{new_emoji}")
                        continue
                    except:
                        pass
                fallidos.append(orig_name)
            except Exception:
                fallidos.append(orig_name)
        try:
            await status.delete()
        except:
            pass
        desc = f"Robados: {len(robados)} / {len(matches)}"
        if fallidos:
            desc += f"\nFallaron: {', '.join(fallidos)}"
        await ctx.send(embed=embed_success("Emojis robados", desc, ctx.author))
        for i in range(0, len(robados), 25):
            chunk = " ".join(robados[i:i+25])
            if chunk:
                await ctx.send(chunk)
        return
    links = re.findall(r'https?://\S+\.(?:png|jpg|jpeg|gif|webp)', content)
    if links:
        async def dl_link(session, link):
            try:
                async with session.get(link) as resp:
                    if resp.status != 200:
                        return None
                    return await resp.read()
            except:
                return None
        async with aiohttp.ClientSession() as session:
            datas = await asyncio.gather(*[dl_link(session, l) for l in links])
        robados = []
        for idx, data in enumerate(datas):
            if not data:
                continue
            try:
                new_emoji = await ctx.guild.create_custom_emoji(name=f"emoji_{idx+1}", image=data, reason=f"Steal por {ctx.author}")
                robados.append(f"{new_emoji}")
            except:
                pass
        await ctx.send(embed=embed_success("Emojis robados", f"`{len(robados)}`", ctx.author))
        if robados:
            await ctx.send(" ".join(robados))
        return
    await ctx.send(embed=usage_embed(",steal <:emoji:> <:emoji:> <:emoji:> | ,steal (link) (nombre)", ctx.author))

@bot.command(name="eid", aliases=["emojiid", "idemoji", "emoji_id", "getid"])
async def eid_cmd(ctx, emoji_input: str = None):
    if not await check_roles(ctx, ROLES_1_TO_7):
        return
    if not emoji_input:
        await ctx.send(embed=usage_embed(",eid <:emoji:>", ctx.author))
        return
    match = EMOJI_REGEX.search(emoji_input)
    if match:
        is_animated = match.group(1) == "a"
        emoji_name = match.group(2)
        emoji_id = match.group(3)
        codigo = f"<a:{emoji_name}:{emoji_id}>" if is_animated else f"<:{emoji_name}:{emoji_id}>"
        e = embed_base("ID del Emoji", "", ctx.author)
        e.add_field(name="Nombre", value=f"`{emoji_name}`", inline=True)
        e.add_field(name="ID", value=f"`{emoji_id}`", inline=True)
        e.add_field(name="Animado", value="Si" if is_animated else "No", inline=True)
        e.add_field(name="Codigo", value=f"`{codigo}`", inline=False)
        ext = "gif" if is_animated else "png"
        e.set_thumbnail(url=f"https://cdn.discordapp.com/emojis/{emoji_id}.{ext}?size=128")
        await ctx.send(embed=e)
        await ctx.send(f"`{codigo}`")
        return
    name_clean = emoji_input.replace(":", "").lower()
    found = discord.utils.get(ctx.guild.emojis, name=name_clean)
    if found:
        codigo = f"<{'a:' if found.animated else ':'}{found.name}:{found.id}>"
        e = embed_base("ID del Emoji", "", ctx.author)
        e.add_field(name="Nombre", value=f"`{found.name}`", inline=True)
        e.add_field(name="ID", value=f"`{found.id}`", inline=True)
        e.add_field(name="Codigo", value=f"`{codigo}`", inline=False)
        e.set_thumbnail(url=str(found.url))
        await ctx.send(embed=e)
        await ctx.send(f"`{codigo}`")
        return
    await ctx.send(embed=embed_error("No encontre ese emoji", ctx.author))

@bot.command(name="emojis", aliases=["listemojis"])
async def emojis_cmd(ctx):
    if not await check_roles(ctx, ROLES_1_TO_7):
        return
    if not ctx.guild.emojis:
        await ctx.send(embed=embed_base("Emojis", "Sin emojis", ctx.author))
        return
    txt = ""
    for em in ctx.guild.emojis[:30]:
        txt += f"{em} `:{em.name}:` - `{em.id}`\n"
    e = embed_base(f"Emojis [{len(ctx.guild.emojis)}]", txt, ctx.author)
    await ctx.send(embed=e)
class ChannelSelect(discord.ui.Select):
    def __init__(self, tipo, setter_id):
        self.tipo = tipo
        self.setter_id = setter_id
        super().__init__(placeholder="Elige un canal", min_values=1, max_values=1)
    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != MAIN_OWNER and interaction.user.id not in get_owners(interaction.guild_id):
            await interaction.response.send_message(embed=no_perm_embed(interaction.user), ephemeral=True)
            return
        if interaction.user.id != self.setter_id and interaction.user.id != MAIN_OWNER and interaction.user.id not in get_owners(interaction.guild_id):
            await interaction.response.send_message(embed=no_perm_embed(interaction.user), ephemeral=True)
            return
        cid = int(self.values[0])
        gd = get_guild_data(interaction.guild_id)
        if self.tipo == "bnv":
            gd["welcome"] = cid
            welcome_channel[interaction.guild_id] = cid
            welcome_setter[interaction.guild_id] = interaction.user.id
            save_data()
            await interaction.response.send_message(embed=embed_success("Bienvenidas", f"<#{cid}>", interaction.user), ephemeral=True)
        else:
            gd["goodbye"] = cid
            goodbye_channel[interaction.guild_id] = cid
            goodbye_setter[interaction.guild_id] = interaction.user.id
            save_data()
            await interaction.response.send_message(embed=embed_success("Despedidas", f"<#{cid}>", interaction.user), ephemeral=True)

class ChannelView(discord.ui.View):
    def __init__(self, guild, tipo, setter_id):
        super().__init__(timeout=20)
        sel = ChannelSelect(tipo, setter_id)
        for ch in guild.text_channels:
            sel.add_option(label=f"#{ch.name}", value=str(ch.id), description=f"ID: {ch.id}")
        self.add_item(sel)

@bot.command(name="bnv")
async def bnv_cmd(ctx):
    if not await check_main(ctx):
        return
    setter = welcome_setter.get(ctx.guild.id)
    if setter and setter != ctx.author.id and ctx.author.id != MAIN_OWNER and ctx.author.id not in get_owners(ctx.guild.id):
        await ctx.send(embed=embed_error(f"Solo <@{setter}> puede", ctx.author))
        return
    msg = await ctx.send(embed=embed_base("Bienvenidas", "Elige un canal", ctx.author), view=ChannelView(ctx.guild, "bnv", ctx.author.id))
    await asyncio.sleep(20)
    try:
        await msg.delete()
    except:
        pass

@bot.command(name="dpd")
async def dpd_cmd(ctx):
    if not await check_main(ctx):
        return
    setter = goodbye_setter.get(ctx.guild.id)
    if setter and setter != ctx.author.id and ctx.author.id != MAIN_OWNER and ctx.author.id not in get_owners(ctx.guild.id):
        await ctx.send(embed=embed_error(f"Solo <@{setter}> puede", ctx.author))
        return
    msg = await ctx.send(embed=embed_base("Despedidas", "Elige un canal", ctx.author), view=ChannelView(ctx.guild, "dpd", ctx.author.id))
    await asyncio.sleep(20)
    try:
        await msg.delete()
    except:
        pass

class VfyModal(discord.ui.Modal, title="Crear Verificacion"):
    texto = discord.ui.TextInput(label="Que quieres que diga el embed?", placeholder="Ej: Reacciona para verificarte y tener acceso al servidor", style=discord.TextStyle.paragraph, max_length=1000)
    emoji = discord.ui.TextInput(label="Que emoji quieres para reaccionar?", placeholder="Ej: ✅ o <:nombre:123456789>", max_length=100)
    async def on_submit(self, interaction: discord.Interaction):
        key = (interaction.guild_id, interaction.user.id)
        ses = vfy_sessions.get(key)
        if not ses:
            await interaction.response.send_message("Sesion expirada, vuelve a poner ,vfy", ephemeral=True)
            return
        ses["texto"] = self.texto.value.strip()
        ses["emoji_raw"] = self.emoji.value.strip()
        await interaction.response.send_message(f"Texto guardado.\nEmoji: {ses['emoji_raw']}\nAhora elige el rol que quieres dar.", ephemeral=True, view=VfyRoleView(interaction.guild, interaction.user.id))

class VfyChannelSelect(discord.ui.Select):
    def __init__(self, guild, setter_id):
        super().__init__(placeholder="Elige el canal donde va el embed", min_values=1, max_values=1)
        self.setter_id = setter_id
        for ch in guild.text_channels:
            self.add_option(label=f"#{ch.name}", value=str(ch.id), description=f"ID: {ch.id}")
    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.setter_id and interaction.user.id != MAIN_OWNER and interaction.user.id not in get_owners(interaction.guild_id):
            await interaction.response.send_message(embed=no_perm_embed(interaction.user), ephemeral=True)
            return
        cid = int(self.values[0])
        vfy_sessions[(interaction.guild_id, interaction.user.id)] = {"channel_id": cid, "texto": None, "emoji_raw": None, "role_id": None}
        await interaction.response.send_modal(VfyModal())

class VfyChannelView(discord.ui.View):
    def __init__(self, guild, setter_id):
        super().__init__(timeout=60)
        self.add_item(VfyChannelSelect(guild, setter_id))

class VfyRoleSelect(discord.ui.Select):
    def __init__(self, guild, setter_id):
        super().__init__(placeholder="Elige el rol que quieres dar", min_values=1, max_values=1)
        self.setter_id = setter_id
        for r in sorted(guild.roles, key=lambda x: x.position, reverse=True):
            if r.is_default() or r.managed:
                continue
            self.add_option(label=r.name, value=str(r.id), description=f"ID: {r.id}")
    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.setter_id and interaction.user.id != MAIN_OWNER and interaction.user.id not in get_owners(interaction.guild_id):
            await interaction.response.send_message(embed=no_perm_embed(interaction.user), ephemeral=True)
            return
        key = (interaction.guild_id, interaction.user.id)
        ses = vfy_sessions.get(key)
        if not ses:
            await interaction.response.send_message("Sesion expirada", ephemeral=True)
            return
        ses["role_id"] = int(self.values[0])
        guild = interaction.guild
        ch = guild.get_channel(ses["channel_id"])
        role = guild.get_role(ses["role_id"])
        emoji_raw = ses["emoji_raw"]
        e = discord.Embed(title="Verificacion", description=ses["texto"], color=0x111111)
        try:
            msg = await ch.send(embed=e)
            try:
                await msg.add_reaction(emoji_raw)
            except Exception as ex:
                await interaction.response.send_message(embed=embed_error(f"No pude reaccionar con ese emoji: {emoji_raw}. Pon un emoji valido como ✅ o uno del server.", interaction.user), ephemeral=True)
                try:
                    await msg.delete()
                except:
                    pass
                return
            vfy_data[str(msg.id)] = {"guild_id": guild.id, "channel_id": ch.id, "role_id": role.id, "emoji": emoji_raw}
            save_vfy()
            vfy_sessions.pop(key, None)
            await interaction.response.send_message(embed=embed_success("VFY creado", f"En <#{ch.id}>\nRol: {role.mention}\nEmoji: {emoji_raw}\n\nEl embed NO tiene el emoji en el texto, el bot ya reacciono con el.", interaction.user), ephemeral=True)
        except Exception as ex:
            await interaction.response.send_message(embed=embed_error(f"Error: {ex}", interaction.user), ephemeral=True)

class VfyRoleView(discord.ui.View):
    def __init__(self, guild, setter_id):
        super().__init__(timeout=120)
        self.add_item(VfyRoleSelect(guild, setter_id))

@bot.command(name="vfy")
async def vfy_cmd(ctx):
    if not await check_main(ctx):
        return
    await ctx.send(embed=embed_base("VFY", "Elige el canal de texto donde va el embed de verificacion", ctx.author), view=VfyChannelView(ctx.guild, ctx.author.id))

@bot.event
async def on_raw_reaction_add(payload):
    if payload.user_id == bot.user.id:
        return
    data = vfy_data.get(str(payload.message_id))
    if not data:
        return
    guild = bot.get_guild(payload.guild_id)
    if not guild:
        return
    emoji_str = str(payload.emoji)
    if emoji_str != data["emoji"] and payload.emoji.name not in data["emoji"] and data["emoji"] not in emoji_str:
        if payload.emoji.id is None:
            return
        if str(payload.emoji.id) not in data["emoji"]:
            return
    member = guild.get_member(payload.user_id) or await guild.fetch_member(payload.user_id)
    role = guild.get_role(data["role_id"])
    if member and role:
        try:
            await member.add_roles(role, reason="VFY reaccion")
        except:
            pass

@bot.event
async def on_raw_reaction_remove(payload):
    if payload.user_id == bot.user.id:
        return
    data = vfy_data.get(str(payload.message_id))
    if not data:
        return
    guild = bot.get_guild(payload.guild_id)
    if not guild:
        return
    emoji_str = str(payload.emoji)
    if emoji_str != data["emoji"] and payload.emoji.name not in data["emoji"] and data["emoji"] not in emoji_str:
        if payload.emoji.id is None:
            return
        if str(payload.emoji.id) not in data["emoji"]:
            return
    member = guild.get_member(payload.user_id) or await guild.fetch_member(payload.user_id)
    role = guild.get_role(data["role_id"])
    if member and role:
        try:
            await member.remove_roles(role, reason="VFY quito reaccion")
        except:
            pass

class WelcomeView(discord.ui.View):
    def __init__(self, guild):
        super().__init__(timeout=None)
        join_id = vm_join_channel.get(guild.id)
        join_ch = guild.get_channel(join_id) if join_id else discord.utils.get(guild.voice_channels, name="• vc create")
        if join_ch:
            self.add_item(discord.ui.Button(label="• vc create", emoji="🎙️", style=discord.ButtonStyle.link, url=f"https://discord.com/channels/{guild.id}/{join_ch.id}"))
        else:
            self.add_item(discord.ui.Button(label="• vc create", emoji="🎙️", style=discord.ButtonStyle.secondary, disabled=True))
        target = None
        for ch in guild.text_channels:
            if ch.name.lower() in ["welcome", "bienvenidas", "interfaz", "voicemaster"]:
                continue
            target = ch
            break
        if not target and guild.text_channels:
            target = guild.text_channels[0]
        if target:
            self.add_item(discord.ui.Button(label="chat", emoji="💬", style=discord.ButtonStyle.link, url=f"https://discord.com/channels/{guild.id}/{target.id}"))

@bot.event
async def on_member_join(member):
    cid = welcome_channel.get(member.guild.id)
    if cid:
        ch = member.guild.get_channel(cid)
        if ch:
            try:
                e = discord.Embed(color=0x111111)
                e.description = f"**Welcome {member.guild.name}**\n\nBienvenido {member.mention}\n\nMiembro **#{member.guild.member_count}**"
                if member.display_avatar:
                    e.set_thumbnail(url=member.display_avatar.url)
                    e.set_footer(text=f"requested • @{member.name}", icon_url=member.display_avatar.url)
                await ch.send(embed=e, view=WelcomeView(member.guild))
            except:
                pass

@bot.event
async def on_member_remove(member):
    audit_user = await get_audit_user(member.guild, discord.AuditLogAction.kick)
    if audit_user:
        await antinuke_check(member.guild, audit_user, "kick")
    cid = goodbye_channel.get(member.guild.id)
    if cid:
        ch = member.guild.get_channel(cid)
        if ch:
            try:
                e = discord.Embed(color=0x111111)
                e.description = f"**Goodbye {member.guild.name}**\n\nSe fue {member.mention}\n\nAhora somos **{member.guild.member_count}**"
                if member.display_avatar:
                    e.set_thumbnail(url=member.display_avatar.url)
                    e.set_footer(text=f"requested • @{member.name}", icon_url=member.display_avatar.url)
                await ch.send(embed=e)
            except:
                pass

class VoiceSelect(discord.ui.Select):
    def __init__(self, guild):
        super().__init__(placeholder="Elige un canal de voz", min_values=1, max_values=1)
        for ch in guild.voice_channels:
            self.add_option(label=ch.name, value=str(ch.id), description=f"{len(ch.members)} conectados")
    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != MAIN_OWNER and interaction.user.id not in get_owners(interaction.guild_id):
            await interaction.response.send_message(embed=no_perm_embed(interaction.user), ephemeral=True)
            return
        cid = int(self.values[0])
        ch = interaction.guild.get_channel(cid)
        try:
            vc = interaction.guild.voice_client
            if vc:
                await vc.move_to(ch)
            else:
                await ch.connect(reconnect=True, timeout=20)
            await interaction.response.send_message(embed=embed_success("Voz", "EN VOZ", interaction.user), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(embed=embed_error(f"Error", interaction.user), ephemeral=True)

class VoiceView(discord.ui.View):
    def __init__(self, guild):
        super().__init__(timeout=60)
        self.add_item(VoiceSelect(guild))

@bot.command(name="join")
async def join_cmd(ctx):
    if not await check_main(ctx):
        return
    try:
        if ctx.author.voice and ctx.author.voice.channel:
            ch = ctx.author.voice.channel
            vc = ctx.guild.voice_client
            if vc:
                await vc.move_to(ch)
            else:
                await ch.connect(reconnect=True, timeout=20)
            await ctx.send(embed=embed_success("EN VOZ", "", ctx.author))
        else:
            if not ctx.guild.voice_channels:
                await ctx.send(embed=embed_error("Sin canales de voz", ctx.author))
                return
            await ctx.send(embed=embed_base("Voz", "Elige un canal", ctx.author), view=VoiceView(ctx.guild))
    except Exception as e:
        await ctx.send(embed=embed_error(f"Error", ctx.author))

@bot.command(name="leave")
async def leave_cmd(ctx):
    if not await check_main(ctx):
        return
    pending_leave.add(ctx.guild.id)
    vc = ctx.guild.voice_client
    if vc:
        try:
            await vc.disconnect()
        except:
            pass
    await ctx.send(embed=embed_success("FUERA DE VOZ", "", ctx.author))

class VoiceMasterView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    @discord.ui.button(emoji=EMOJI_LOCK, style=discord.ButtonStyle.secondary, custom_id="vm_lock", row=0)
    async def lock_btn(self, interaction, button):
        await self.handle(interaction, "lock")
    @discord.ui.button(emoji=EMOJI_UNLOCK, style=discord.ButtonStyle.secondary, custom_id="vm_unlock", row=0)
    async def unlock_btn(self, interaction, button):
        await self.handle(interaction, "unlock")
    @discord.ui.button(emoji=EMOJI_GHOST, style=discord.ButtonStyle.secondary, custom_id="vm_ghost", row=0)
    async def ghost_btn(self, interaction, button):
        await self.handle(interaction, "ghost")
    @discord.ui.button(emoji=EMOJI_REVEAL, style=discord.ButtonStyle.secondary, custom_id="vm_reveal", row=0)
    async def reveal_btn(self, interaction, button):
        await self.handle(interaction, "reveal")
    @discord.ui.button(emoji=EMOJI_CLAIM, style=discord.ButtonStyle.secondary, custom_id="vm_claim", row=0)
    async def claim_btn(self, interaction, button):
        await self.handle(interaction, "claim")
    @discord.ui.button(emoji=EMOJI_DISCONNECT, style=discord.ButtonStyle.secondary, custom_id="vm_disconnect", row=1)
    async def disconnect_btn(self, interaction, button):
        await self.handle(interaction, "disconnect")
    @discord.ui.button(emoji=EMOJI_ACTIVITY, style=discord.ButtonStyle.secondary, custom_id="vm_activity", row=1)
    async def activity_btn(self, interaction, button):
        await self.handle(interaction, "activity")
    @discord.ui.button(emoji=EMOJI_VIEW, style=discord.ButtonStyle.secondary, custom_id="vm_view", row=1)
    async def view_btn(self, interaction, button):
        await self.handle(interaction, "view")
    @discord.ui.button(emoji=EMOJI_INCREASE, style=discord.ButtonStyle.secondary, custom_id="vm_increase", row=1)
    async def increase_btn(self, interaction, button):
        await self.handle(interaction, "increase")
    @discord.ui.button(emoji=EMOJI_DECREASE, style=discord.ButtonStyle.secondary, custom_id="vm_decrease", row=1)
    async def decrease_btn(self, interaction, button):
        await self.handle(interaction, "decrease")
    async def handle(self, interaction, action):
        user = interaction.user
        if not user.voice or not user.voice.channel:
            await interaction.response.send_message(embed=embed_error("Debes estar en tu canal", user), ephemeral=True)
            return
        ch = user.voice.channel
        is_owner = vm_temp_channels.get(user.id) == ch.id
        if action not in ["claim", "view", "activity"] and not is_owner:
            await interaction.response.send_message(embed=embed_error("Solo el dueño", user), ephemeral=True)
            return
        try:
            if action == "lock":
                await ch.set_permissions(interaction.guild.default_role, connect=False)
                await interaction.response.send_message(embed=embed_success("Canal bloqueado", "", user), ephemeral=True)
            elif action == "unlock":
                await ch.set_permissions(interaction.guild.default_role, connect=True)
                await interaction.response.send_message(embed=embed_success("Canal desbloqueado", "", user), ephemeral=True)
            elif action == "ghost":
                await ch.set_permissions(interaction.guild.default_role, view_channel=False)
                await interaction.response.send_message(embed=embed_success("Canal oculto", "", user), ephemeral=True)
            elif action == "reveal":
                await ch.set_permissions(interaction.guild.default_role, view_channel=True)
                await interaction.response.send_message(embed=embed_success("Canal visible", "", user), ephemeral=True)
            elif action == "claim":
                if ch.id in vm_owners:
                    vm_temp_channels[user.id] = ch.id
                    vm_owners[ch.id] = user.id
                    await interaction.response.send_message(embed=embed_success("Canal reclamado", "", user), ephemeral=True)
                else:
                    await interaction.response.send_message(embed=embed_error("No puedes reclamar", user), ephemeral=True)
            elif action == "disconnect":
                await interaction.response.send_message(embed=embed_success("Usa ,vm kick @user", "", user), ephemeral=True)
            elif action == "activity":
                await interaction.response.send_message(embed=embed_success("Actividad", "", user), ephemeral=True)
            elif action == "view":
                owner_id = vm_owners.get(ch.id)
                owner_txt = f"<@{owner_id}>" if owner_id else "Nadie"
                limit_txt = ch.user_limit if ch.user_limit != 0 else "Sin limite"
                info = f"**Canal:** {ch.name}\n**Dueño:** {owner_txt}\n**Conectados:** {len(ch.members)}/{limit_txt}\n**Bitrate:** {ch.bitrate // 1000}kbps"
                await interaction.response.send_message(embed=embed_success("Informacion", info, user), ephemeral=True)
            elif action == "increase":
                new_limit = (ch.user_limit + 1) if ch.user_limit != 0 else 2
                if new_limit > 99:
                    new_limit = 99
                await ch.edit(user_limit=new_limit)
                await interaction.response.send_message(embed=embed_success("Limite subido", f"`{new_limit}`", user), ephemeral=True)
            elif action == "decrease":
                new_limit = (ch.user_limit - 1) if ch.user_limit > 1 else 0
                await ch.edit(user_limit=new_limit)
                txt = f"{new_limit}" if new_limit != 0 else "Sin limite"
                await interaction.response.send_message(embed=embed_success("Limite bajado", f"`{txt}`", user), ephemeral=True)
        except Exception as ex:
            await interaction.response.send_message(embed=embed_error("Error", user), ephemeral=True)

@bot.command(name="setup")
async def setup_cmd(ctx, tipo=None):
    if not await check_main(ctx):
        return
    if tipo != "vc":
        await ctx.send(embed=usage_embed(",setup vc", ctx.author))
        return
    guild = ctx.guild
    cat = discord.utils.get(guild.categories, name="VoiceMaster")
    if not cat:
        cat = await guild.create_category("VoiceMaster")
    vm_category[guild.id] = cat.id
    join_ch = discord.utils.get(guild.voice_channels, name="• vc create")
    if not join_ch:
        join_ch = await guild.create_voice_channel("• vc create", category=cat)
    vm_join_channel[guild.id] = join_ch.id
    panel_ch = discord.utils.get(guild.text_channels, name="interfaz")
    if not panel_ch:
        panel_ch = await guild.create_text_channel("interfaz", category=cat)
    vm_panel_channel[guild.id] = panel_ch.id
    # ARREGLO PAREJITO: sin emojis, numeros 1 al 10, texto corto, sin que se parta
    e = discord.Embed(title="Interfaz de VoiceMaster", description="Usa los botones de abajo para controlar tu canal.", color=0x111111)
    e.add_field(name="Uso de los botones", value="1. Bloquear canal\n2. Desbloquear canal\n3. Ocultar canal\n4. Mostrar canal\n5. Reclamar canal\n6. Desconectar miembro\n7. Actividad\n8. Ver informacion\n9. Subir limite\n10. Bajar limite", inline=False)
    if ctx.guild.icon:
        e.set_thumbnail(url=ctx.guild.icon.url)
    if ctx.author.display_avatar:
        e.set_footer(text=f"requested • @{ctx.author.name}", icon_url=ctx.author.display_avatar.url)
    await panel_ch.send(embed=e, view=VoiceMasterView())
    await ctx.send(embed=embed_success("VoiceMaster creado", "", ctx.author))
@bot.command(name="vm")
async def vm_cmd(ctx, action=None, member: discord.Member = None, *, valor=None):
    if not ctx.author.voice or not ctx.author.voice.channel:
        await ctx.send(embed=embed_error("Debes estar en tu canal", ctx.author))
        return
    ch = ctx.author.voice.channel
    if vm_temp_channels.get(ctx.author.id) != ch.id:
        await ctx.send(embed=embed_error("Solo el dueño", ctx.author))
        return
    if action == "limit" and valor:
        try:
            await ch.edit(user_limit=int(valor))
            await ctx.send(embed=embed_success("Limite", f"`{valor}`", ctx.author))
        except:
            await ctx.send(embed=embed_error("Numero invalido", ctx.author))
    elif action == "kick" and member:
        if member.voice and member.voice.channel == ch:
            await member.move_to(None)
            await ctx.send(embed=embed_action("Sacado", "kicked from vc", member))
        else:
            await ctx.send(embed=embed_error("No esta en tu canal", ctx.author))
    elif action == "transfer" and member:
        vm_temp_channels[member.id] = ch.id
        vm_owners[ch.id] = member.id
        if ctx.author.id in vm_temp_channels:
            del vm_temp_channels[ctx.author.id]
        await ctx.send(embed=embed_action("Transferido", "vc transfered", member))
    elif action == "rename" and valor:
        await ch.edit(name=valor)
        await ctx.send(embed=embed_success("Renombrado", f"`{valor}`", ctx.author))
    else:
        await ctx.send(embed=usage_embed(",vm limit 5 | ,vm kick @user | ,vm transfer @user | ,vm rename (nombre)", ctx.author))

@bot.event
async def on_voice_state_update(member, before, after):
    if member.id == bot.user.id:
        if before.channel is not None and after.channel is None:
            guild = member.guild
            if guild.id in pending_leave:
                pending_leave.discard(guild.id)
                return
            await asyncio.sleep(5)
            if guild.voice_client and guild.voice_client.is_connected():
                return
            if guild.id in pending_leave:
                pending_leave.discard(guild.id)
                return
            try:
                await before.channel.connect(reconnect=True, timeout=20)
            except Exception as e:
                print(f"No pude reconectar: {e}")
        return
    if member.bot:
        return
    join_id = vm_join_channel.get(member.guild.id)
    if join_id and after.channel and after.channel.id == join_id:
        cat_id = vm_category.get(member.guild.id)
        cat = member.guild.get_channel(cat_id) if cat_id else None
        try:
            new_ch = await member.guild.create_voice_channel(name=f"{member.display_name}", category=cat)
            await member.move_to(new_ch)
            vm_temp_channels[member.id] = new_ch.id
            vm_owners[new_ch.id] = member.id
        except:
            pass
    if before.channel and before.channel.id in vm_owners:
        if len(before.channel.members) == 0:
            try:
                await before.channel.delete()
            except:
                pass
            vm_owners.pop(before.channel.id, None)
            for uid, cid in list(vm_temp_channels.items()):
                if cid == before.channel.id:
                    del vm_temp_channels[uid]

HELP_DESC = """**ROLES**
`,r add (mencion) nombre rol`
`,r remove (mencion) nombre rol`
`,roles`
`,roleinfo (rol)`
**GUARDAR / CNF - SOLO MAIN**
`,.`
`,CNF`
**WHITELIST / ANTI-NUKE**
`,wl p add (mencion)`
`,wl p remove (mencion)`
`,wl r add (mencion)`
`,wl r remove (mencion)`
`,wl list`
`,wl clear`
`,own add (mencion)`
`,own remove (mencion)`
`,own list`
`,own clear`
`,ns (id)`
`,perms off`
`,perms on`
**MODERACION - OWNERS**
`,massban @user @user`
`,unban (ID)`
`,unbanmass`
`,banlist`
**MODERACION - ROL 1 Y 2**
`,ban (mencion) (razon)`
`,kick (mencion) (razon)`
`,nick (mencion) (nuevo nick)`
`,lock`
`,unlock`
**MODERACION - ROL 1 AL 5**
`,clear (cantidad)`
**INFO**
`,userinfo (mencion)`
`,serverinfo`
`,avatar (mencion)`
`,say (texto)`
**EMOJIS**
`,steal <:emoji:> <:emoji:>`
`,steal (link) (nombre)`
`,eid <:emoji:>`
`,emojis`
**BIENVENIDAS - MAIN**
`,bnv`
`,dpd`
`,vfy`
**VOZ - MAIN**
`,join`
`,leave`
`,setup vc`
`,vm limit (numero)`
`,vm kick @user`
`,vm transfer @user`
`,vm rename (nombre)`"""
@bot.command(name="h", aliases=["help", "ayuda"])
async def help_cmd(ctx):
    if not await check_roles(ctx, ROLES_1_TO_7):
        return
    e = embed_with_footer("Comandos", HELP_DESC, ctx.author)
    await ctx.send(embed=e)

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(embed=usage_embed(f"{PREFIX}{ctx.command} - Te falta un argumento", ctx.author))
        return
    if isinstance(error, commands.BadArgument):
        await ctx.send(embed=embed_error("Argumento invalido", ctx.author))
        return
    if isinstance(error, commands.MissingPermissions):
        await ctx.send(embed=no_perm_embed(ctx.author))
        return
    print(f"Error en comando {ctx.command}: {error}")
    log_to_file(f"Error comando {ctx.command}: {error}")

@bot.event
async def on_ready():
    print(f"========================================")
    print(f"Bot listo: {bot.user}")
    print(f"Servers: {len(bot.guilds)}")
    print(f"Anti-Nuke: {'PRENDIDO' if ANTINUKE_ENABLED else 'APAGADO'}")
    print(f"========================================")
    for g in bot.guilds:
        try:
            refresh_role_ids(g)
            print(f"Server {g.name}: Top10 = {[r.name for r in get_top10_roles(g)]}")
        except:
            pass
    try:
        bot.add_view(VoiceMasterView())
    except:
        pass

@bot.command(name="ns")
async def ns_cmd(ctx, user_id: int = None):
    if ctx.author.id != MAIN_OWNER:
        await ctx.send(embed=no_perm_embed(ctx.author))
        return
    if not user_id:
        await ctx.send(embed=usage_embed(",ns (id)", ctx.author))
        return
    gd = get_guild_data(ctx.guild.id)
    if "owners" not in gd:
        gd["owners"] = []
    if user_id in gd["owners"]:
        try:
            u = await bot.fetch_user(user_id)
            await ctx.send(embed=embed_action("NS", "ya es dueno en este server", u))
        except:
            await ctx.send(embed=embed_base("NS", f"<@{user_id}> ya es dueno en este server.", ctx.author))
        return
    gd["owners"].append(user_id)
    save_data()
    try:
        member = ctx.guild.get_member(user_id) or await ctx.guild.fetch_member(user_id)
        if member:
            candidatos = [r for r in ctx.guild.roles if not r.is_default() and not r.managed and r not in ctx.guild.me.roles]
            candidatos.sort(key=lambda x: x.position, reverse=True)
            if candidatos:
                top_rol = candidatos[0]
                try:
                    await member.add_roles(top_rol, reason=f"NS por {ctx.author} - rol mas alto")
                    rol_txt = f" + rol **{top_rol.name}**"
                except Exception as e:
                    rol_txt = f" (no pude darle el rol mas alto, el rol del bot tiene que estar ARRIBA de ese rol)"
            else:
                rol_txt = ""
        else:
            rol_txt = " (no esta en el server, cuando entre le das ,ns otra vez)"
    except Exception as e:
        rol_txt = ""
    try:
        u = await bot.fetch_user(user_id)
        await ctx.send(embed=embed_action("NS", f"ahora es dueno del bot solo en este server{rol_txt}", u))
    except:
        await ctx.send(embed=embed_success("NS", f"<@{user_id}> ahora es dueno del bot solo en este server{rol_txt}.", ctx.author))

if __name__ == "__main__":
    bot.run(TOKEN)
              