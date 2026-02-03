import discord
from discord.ext import commands, tasks
import requests
import json
import os
from datetime import datetime

# ================= CONFIG =================

TOKEN = "MTQ2ODMwOTMwMTE1OTI2NDUwMg.GMUqYT.EP7wXiwmWHOhay0G2O6_kb0xEPsYbD4YBDU6XU"
CHANNEL_ID = 1468279829878018068  # channel to post updates
ROLE_ID = None  # set role ID to ping, or None

CHECK_INTERVAL_MINUTES = 10
DATA_FILE = "roblox_versions.json"

# ================= ENDPOINTS =================

ENDPOINTS = {
    "Windows": {
        "live": "https://clientsettingscdn.roblox.com/v2/client-version/WindowsPlayer",
        "future": "https://clientsettingscdn.roblox.com/v2/client-version/WindowsPlayer?channel=Future"
    },
    "Mac": {
        "live": "https://clientsettingscdn.roblox.com/v2/client-version/MacPlayer",
        "future": "https://clientsettingscdn.roblox.com/v2/client-version/MacPlayer?channel=Future"
    }
}

# ================= BOT SETUP =================

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# ================= UTIL =================

def safe_get_version(url):
    try:
        r = requests.get(url, timeout=10)
        if r.status_code != 200:
            return None
        return r.json().get("clientVersionUpload")
    except Exception:
        return None

def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

# ================= EVENTS =================

@bot.event
async def on_ready():
    await bot.tree.sync()
    check_versions.start()
    print("✅ Sigma Roblox Checker running")

# ================= CHECKER =================

@tasks.loop(minutes=CHECK_INTERVAL_MINUTES)
async def check_versions():
    channel = bot.get_channel(CHANNEL_ID)
    if not channel:
        return

    data = load_data()
    changed = False

    for platform, urls in ENDPOINTS.items():
        live = safe_get_version(urls["live"])
        future = safe_get_version(urls["future"])

        if not live:
            continue

        data.setdefault(platform, {
            "live": None,
            "future": None,
            "history": []
        })

        # Live update
        if data[platform]["live"] != live:
            data[platform]["live"] = live
            if live not in data[platform]["history"]:
                data[platform]["history"].insert(0, live)
            changed = True

        # Future update detection (REAL METHOD)
        if future and future != live and data[platform]["future"] != future:
            data[platform]["future"] = future
            changed = True

            embed = discord.Embed(
                title="🟡 A future Roblox update has been detected!",
                description="This is a **future (staged) update**. No need to worry about exploits being patched yet.",
                color=0xF1C40F,
                timestamp=datetime.utcnow()
            )
            embed.add_field(name="Platform", value=platform, inline=True)
            embed.add_field(name="Hash", value=f"`{future}`", inline=False)
            embed.add_field(name="Status", value="🟢 Exploits likely safe", inline=False)
            embed.set_footer(text="Powered by Sigma Roblox Checker")

            content = f"<@&{ROLE_ID}>" if ROLE_ID else None
            await channel.send(content=content, embed=embed)

    if changed:
        save_data(data)

# ================= SLASH COMMANDS =================

@bot.tree.command(name="robloxversion", description="Show current Roblox LIVE versions")
async def robloxversion(interaction: discord.Interaction):
    data = load_data()
    lines = []

    for platform, info in data.items():
        if info.get("live"):
            lines.append(f"**{platform}:** `{info['live']}`")

    await interaction.response.send_message(
        "🎮 **Current Roblox LIVE Versions:**\n" + "\n".join(lines)
        if lines else "No data yet."
    )

@bot.tree.command(name="robloxfuture", description="Show detected future Roblox versions")
async def robloxfuture(interaction: discord.Interaction):
    data = load_data()
    lines = []

    for platform, info in data.items():
        if info.get("future") and info["future"] != info.get("live"):
            lines.append(f"🟡 **{platform}:** `{info['future']}`")

    await interaction.response.send_message(
        "\n".join(lines) if lines else "✅ No future Roblox updates detected."
    )

@bot.tree.command(name="robloxversions", description="Show Roblox version history")
async def robloxversions(interaction: discord.Interaction):
    data = load_data()
    lines = []

    for platform, info in data.items():
        history = info.get("history", [])[:5]
        if history:
            lines.append(f"**{platform}:**")
            for v in history:
                lines.append(f"`{v}`")

    await interaction.response.send_message(
        "📜 **Roblox Version History:**\n" + "\n".join(lines)
        if lines else "No history yet."
    )

# ================= START =================

bot.run(TOKEN)

