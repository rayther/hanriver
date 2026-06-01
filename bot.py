import os

import aiohttp
import discord
from dotenv import load_dotenv


load_dotenv()


def read_env(name: str):
    value = os.getenv(name)
    return value.strip() if value else value


TOKEN = read_env("DISCORD_BOT_TOKEN")
HANGANG_API_URL = "https://api.hangang.life/"

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

HANGANG_KEYWORDS = ["한강물온도", "한강수온"]


def matches_hangang_keyword(content: str) -> bool:
    normalized = "".join(content.split())
    return any(kw in normalized for kw in HANGANG_KEYWORDS)


async def fetch_han_river_data():
    async with aiohttp.ClientSession() as session:
        async with session.get(HANGANG_API_URL) as resp:
            return await resp.json(content_type=None)


def format_response(data):
    stations = data.get("DATAs", {}).get("DATA", {}).get("HANGANG", {})
    if not stations:
        return "한강 수온 데이터를 찾지 못했어요. (콘솔 응답 확인)"

    temps = []
    last_update = None
    for info in stations.values():
        temp = info.get("TEMP")
        if temp in (None, "", "-"):
            continue
        try:
            temps.append(float(temp))
        except (TypeError, ValueError):
            continue
        if not last_update:
            last_update = info.get("LAST_UPDATE")

    if not temps:
        return "응답은 받았지만 수온 값이 비어있어요."

    avg = round(sum(temps) / len(temps), 1)
    msg = f"지금 한강 온도는 {avg}°C 입니다"
    if last_update:
        msg += f"\n측정 시각: {last_update}"
    return msg


@client.event
async def on_ready():
    print(f"Logged in as {client.user} (ID: {client.user.id})")
    print("Waiting for messages...")


@client.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    print(
        f"[#{getattr(message.channel, 'name', 'unknown')}] "
        f"{message.author}: {message.content}"
    )

    if matches_hangang_keyword(message.content):
        try:
            data = await fetch_han_river_data()
            print("Hangang API response:", data)
            await message.channel.send(format_response(data))
        except Exception as e:
            await message.channel.send(f"수온 정보를 가져오지 못했어요: {e}")


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("Missing environment variable: DISCORD_BOT_TOKEN")
    client.run(TOKEN)
