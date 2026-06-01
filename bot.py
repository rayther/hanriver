import os
import random

import aiohttp
import discord
from dotenv import load_dotenv


load_dotenv()


def read_env(name: str):
    value = os.getenv(name)
    return value.strip() if value else value


TOKEN = read_env("DISCORD_BOT_TOKEN")
TARGET_EMOJI = read_env("TARGET_EMOJI")
TARGET_EMOJI_ID = read_env("TARGET_EMOJI_ID")
MENTION_USER_ID = read_env("MENTION_USER_ID")
HANGANG_API_URL = "https://api.hangang.life/"

if TARGET_EMOJI and TARGET_EMOJI.isdigit() and not TARGET_EMOJI_ID:
    TARGET_EMOJI_ID = TARGET_EMOJI
    TARGET_EMOJI = None


intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

RESPONSES = [
    "이재영 운은 저 승아가 보장하는 씹고트영장류중최강운이예요!",
    "이재영 운은진짜 이거이거",
    "이재영 운의 반의반의반의반의반만 닮고싶다",
    "이재영 옆에옆에 옆에옆에 옆에옆에옆에",
    "재영센빠이 마라탕후루두쫀쿠자바칩프라푸치노휘핑빼고칩12번추가해서사줘",
]

HANGANG_KEYWORDS = ["한강 물 온도", "한강물온도", "한강 수온", "한강수온"]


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


def validate_config() -> int:
    if not TOKEN:
        print("Missing environment variable: DISCORD_BOT_TOKEN")
        return 1
    if MENTION_USER_ID and not MENTION_USER_ID.isdigit():
        print("MENTION_USER_ID must be a Discord user ID.")
        return 1
    if TARGET_EMOJI_ID and not TARGET_EMOJI_ID.isdigit():
        print("TARGET_EMOJI_ID must be a Discord emoji ID.")
        return 1
    return 0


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

    if any(kw in message.content for kw in HANGANG_KEYWORDS):
        try:
            data = await fetch_han_river_data()
            print("Hangang API response:", data)
            await message.channel.send(format_response(data))
        except Exception as e:
            await message.channel.send(f"수온 정보를 가져오지 못했어요: {e}")
        return

    has_target_emoji = False
    if TARGET_EMOJI and TARGET_EMOJI in message.content:
        has_target_emoji = True
    if TARGET_EMOJI_ID and f":{TARGET_EMOJI_ID}>" in message.content:
        has_target_emoji = True

    if has_target_emoji:
        await message.channel.send(random.choice(RESPONSES))


if __name__ == "__main__":
    code = validate_config()
    if code:
        raise SystemExit(code)
    client.run(TOKEN)
