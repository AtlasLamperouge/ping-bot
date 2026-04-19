import discord
from discord.ext import commands, tasks
import asyncio
import re

BOT_TOKEN = "YOUR_NEW_BOT_TOKEN_HERE"
GUILD_ID = 1380086715670335599
ROLE_ID = 1415628382795993208
EXCLUDED_CHANNELS = {1415628974314487838, 1415629064571715598, 1417121198839562271}
CHANNELS_PER_CATEGORY = 50
CREATE_DELAY = 3
PING_DELAY = 1

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)
is_running = False


def get_highest_channel_number(guild):
    highest = 0
    for ch in guild.text_channels:
        m = re.fullmatch(r"ping_(\d+)", ch.name)
        if m:
            highest = max(highest, int(m.group(1)))
    return highest


def get_all_ping_channels(guild):
    channels = []
    for ch in guild.text_channels:
        if ch.id in EXCLUDED_CHANNELS:
            continue
        m = re.fullmatch(r"ping_(\d+)", ch.name)
        if m:
            channels.append((int(m.group(1)), ch))
    channels.sort(key=lambda x: x[0])
    return channels


async def get_or_create_category(guild, channel_num):
    cat_num = ((channel_num - 1) // CHANNELS_PER_CATEGORY) + 1
    cat_name = f"ム・Spam Ping Zone [{cat_num}]"
    for cat in guild.categories:
        if cat.name == cat_name:
            return cat
    return await guild.create_category(cat_name)


@tasks.loop(seconds=CREATE_DELAY)
async def create_loop():
    if not is_running:
        return
    guild = bot.get_guild(GUILD_ID)
    if not guild:
        return
    role = guild.get_role(ROLE_ID)
    next_num = get_highest_channel_number(guild) + 1
    category = await get_or_create_category(guild, next_num)
    try:
        channel = await guild.create_text_channel(
            name=f"ping_{next_num}",
            category=category
        )
        if role:
            await channel.send(role.mention)
    except discord.errors.HTTPException:
        await asyncio.sleep(10)


@tasks.loop(seconds=PING_DELAY)
async def ping_all_loop():
    if not is_running:
        return
    guild = bot.get_guild(GUILD_ID)
    if not guild:
        return
    role = guild.get_role(ROLE_ID)
    if not role:
        return
    channels = get_all_ping_channels(guild)
    for _, ch in channels:
        try:
            await ch.send(role.mention)
            await asyncio.sleep(0.3)
        except discord.errors.HTTPException:
            await asyncio.sleep(1)


@create_loop.before_loop
async def before_create():
    await bot.wait_until_ready()


@ping_all_loop.before_loop
async def before_ping():
    await bot.wait_until_ready()


@bot.command(name="start")
@commands.has_permissions(administrator=True)
async def start_cmd(ctx):
    global is_running
    if is_running:
        await ctx.send("Already running.")
        return
    is_running = True
    if not create_loop.is_running():
        create_loop.start()
    if not ping_all_loop.is_running():
        ping_all_loop.start()
    await ctx.send("Started.")


@bot.command(name="stop")
@commands.has_permissions(administrator=True)
async def stop_cmd(ctx):
    global is_running
    is_running = False
    await ctx.send("Stopped.")


@bot.command(name="reorder")
@commands.has_permissions(administrator=True)
async def reorder_cmd(ctx):
    guild = ctx.guild
    msg = await ctx.send("Reordering channels...")
    ping_channels = get_all_ping_channels(guild)
    if not ping_channels:
        await msg.edit(content="No ping channels found.")
        return
    fixed = 0
    for num, channel in ping_channels:
        correct_cat_num = ((num - 1) // CHANNELS_PER_CATEGORY) + 1
        correct_cat_name = f"ム・Spam Ping Zone [{correct_cat_num}]"
        category = discord.utils.get(guild.categories, name=correct_cat_name)
        if not category:
            category = await guild.create_category(correct_cat_name)
        if channel.category_id != category.id:
            await channel.edit(category=category)
            fixed += 1
            await asyncio.sleep(0.4)
    position = 0
    for _, channel in ping_channels:
        try:
            await channel.edit(position=position)
            position += 1
            await asyncio.sleep(0.2)
        except discord.errors.HTTPException:
            pass
    await msg.edit(content=f"Done. Fixed {fixed} channels.")


@bot.command(name="status")
async def status_cmd(ctx):
    guild = bot.get_guild(GUILD_ID)
    highest = get_highest_channel_number(guild) if guild else "?"
    channels = len(get_all_ping_channels(guild)) if guild else "?"
    state = "Running" if is_running else "Stopped"
    await ctx.send(f"Status: {state} | Total ping channels: {channels} | Last: ping_{highest}")


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    create_loop.start()
    ping_all_loop.start()


bot.run(BOT_TOKEN)