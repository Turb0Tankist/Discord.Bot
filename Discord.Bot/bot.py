import discord
from discord import app_commands
from discord.ext import commands
import json
import os
from datetime import datetime, timezone

# --- TOKEN (Railway uses environment variables) ---
BOT_TOKEN = os.environ["BOT_TOKEN"]

LOG_CHANNEL_NAME = "vouch-logs"
DATA_FILE = "reputation_data.json"

# --- Bot Setup ---
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# --- Data system ---
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def get_user_data(user_id):
    data = load_data()
    if user_id not in data:
        data[user_id] = {
            "vouch_total": 0,
            "scam_total": 0,
            "vouch_proofs": [],
            "scam_proofs": []
        }
        save_data(data)
    return data[user_id]

def update_user_data(user_id, user_data):
    data = load_data()
    data[user_id] = user_data
    save_data(data)

# --- Safety check ---
async def is_safe_attachment(attachment):
    if not attachment.content_type:
        return False
    if not any(x in attachment.content_type for x in ["image", "video"]):
        return False
    if attachment.size > 25 * 1024 * 1024:
        return False
    return True

# --- Embed helper ---
def create_embed(title, description, color):
    embed = discord.Embed(
        title=f"🍩 {title} 🍩",
        description=description,
        color=color,
        timestamp=datetime.now(timezone.utc)
    )
    embed.set_footer(text="Donut SMP Reputation System 🍩")
    return embed

# --- Ready event ---
@bot.event
async def on_ready():
    print(f"🍩 Logged in as {bot.user}")
    await bot.tree.sync()

# --- /vouch ---
@bot.tree.command(name="vouch", description="Vouch for a user")
async def vouch(interaction: discord.Interaction, user: discord.Member, proof: discord.Attachment):

    if user == interaction.user:
        await interaction.response.send_message("❌ You can't vouch yourself.", ephemeral=True)
        return

    if user.bot:
        await interaction.response.send_message("❌ You can't vouch bots.", ephemeral=True)
        return

    if not await is_safe_attachment(proof):
        await interaction.response.send_message("❌ Invalid file.", ephemeral=True)
        return

    data = get_user_data(str(user.id))
    data["vouch_total"] += 1
    data["vouch_proofs"].append(proof.url)
    data["vouch_proofs"] = data["vouch_proofs"][-10:]
    update_user_data(str(user.id), data)

    embed = create_embed(
        "Vouch Added",
        f"{user.mention} now has **{data['vouch_total']}** vouches!",
        discord.Color.green()
    )
    embed.set_image(url=proof.url)

    await interaction.response.send_message(embed=embed)

# --- /scam ---
@bot.tree.command(name="scam", description="Report a user for scamming")
async def scam(interaction: discord.Interaction, user: discord.Member, reason: str, proof: discord.Attachment):

    if user == interaction.user:
        await interaction.response.send_message("❌ You can't report yourself.", ephemeral=True)
        return

    if user.bot:
        await interaction.response.send_message("❌ You can't report bots.", ephemeral=True)
        return

    if not await is_safe_attachment(proof):
        await interaction.response.send_message("❌ Invalid file.", ephemeral=True)
        return

    data = get_user_data(str(user.id))
    data["scam_total"] += 1
    data["scam_proofs"].append({
        "url": proof.url,
        "reason": reason
    })
    data["scam_proofs"] = data["scam_proofs"][-10:]
    update_user_data(str(user.id), data)

    embed = create_embed(
        "Scam Reported",
        f"{user.mention} was reported!\n\n📝 Reason: {reason}\n⚠️ Total reports: {data['scam_total']}",
        discord.Color.red()
    )
    embed.set_image(url=proof.url)

    await interaction.response.send_message(embed=embed)

# --- /check ---
@bot.tree.command(name="check", description="Check reputation")
async def check(interaction: discord.Interaction, user: discord.Member):

    data = get_user_data(str(user.id))

    embed = create_embed(
        f"{user.display_name}'s Reputation",
        f"✅ Vouches: **{data['vouch_total']}**\n⚠️ Scams: **{data['scam_total']}**",
        discord.Color.blue()
    )

    await interaction.response.send_message(embed=embed)

# --- RUN BOT ---
bot.run(BOT_TOKEN)