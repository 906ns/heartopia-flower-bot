"""ハートピア交配ボット

「花」「はな」で始まるメッセージ、またはメンションで呼び出すと
花の交配表画像を返信する Discord ボット。
仕様は 要件定義書.md を参照。
"""

import os
import re
import unicodedata

import discord
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN", "")
CHANNEL_ID = int(os.getenv("CHANNEL_ID", "0"))

IMAGES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")

# 花名と読み(掲載順は参照サイトに準拠)
# https://gamerch.com/heartopia/967294
FLOWERS = [
    ("ヒナギク", "ひなぎく"),
    ("パンジー", "ぱんじー"),
    ("アンスリウム", "あんすりうむ"),
    ("ヒナゲシ", "ひなげし"),
    ("オランダカイウ", "おらんだかいう"),
    ("アサガオの花", "あさがおのはな"),
    ("カーネーション", "かーねーしょん"),
    ("チューリップ", "ちゅーりっぷ"),
    ("ユリ", "ゆり"),
    ("バラ", "ばら"),
    ("ヒヤシンス", "ひやしんす"),
    ("コチョウラン", "こちょうらん"),
    ("ゼラニウム", "ぜらにうむ"),
    ("メコノプシス", "めこのぷしす"),
    ("タンポポ", "たんぽぽ"),
    ("積み木フラワー", "つみきふらわー"),
]

FLOWER_NAMES = [name for name, _ in FLOWERS]

MENTION_RE = re.compile(r"<@!?\d+>")

# 呼び出しキーワード(長いものから先に照合する)
TRIGGER_WORDS = ("はな", "花")

VIEW_TIMEOUT = 600  # セレクトメニューの有効時間(秒)


def normalize(text: str) -> str:
    """全角半角を揃え、空白を除去し、カタカナをひらがなに変換する。"""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(text.split())
    return "".join(
        chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text
    )


def search_flowers(query: str) -> list[str]:
    """部分一致・ひらがな対応で花名を検索する。"""
    q = normalize(query)
    if not q:
        return []
    return [
        name
        for name, reading in FLOWERS
        if q in normalize(name) or q in reading
    ]


def flower_image_path(name: str) -> str:
    return os.path.join(IMAGES_DIR, f"{name}.png")


def build_image_reply(name: str) -> tuple[str, discord.File | None]:
    """花名に対する返信内容(テキストと添付ファイル)を組み立てる。"""
    path = flower_image_path(name)
    if not os.path.isfile(path):
        return (
            f"ごめんなさい、**{name}** の交配表画像が見つかりません。"
            "`fetch_images.py` を実行して画像を取得してください。",
            None,
        )
    return f"**{name}** の交配表", discord.File(path)


class FlowerSelect(discord.ui.Select):
    def __init__(self, names: list[str]):
        options = [discord.SelectOption(label=name) for name in names]
        super().__init__(placeholder="花を選んでください", options=options)

    async def callback(self, interaction: discord.Interaction):
        content, file = build_image_reply(self.values[0])
        if file is None:
            await interaction.response.send_message(content)
        else:
            await interaction.response.send_message(content, file=file)


class FlowerView(discord.ui.View):
    def __init__(self, names: list[str]):
        super().__init__(timeout=VIEW_TIMEOUT)
        self.add_item(FlowerSelect(names))


intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)


def extract_query(message: discord.Message) -> str | None:
    """呼び出しメッセージなら検索語(空文字あり)を返す。対象外なら None。"""
    content = message.content.strip()
    if client.user and client.user in message.mentions:
        return MENTION_RE.sub("", content).strip()
    for word in TRIGGER_WORDS:
        if content.startswith(word):
            return content[len(word):].strip()
    return None


@client.event
async def on_ready():
    print(f"ログインしました: {client.user}")
    if not os.path.isdir(IMAGES_DIR):
        print(
            "警告: images フォルダがありません。"
            "先に fetch_images.py を実行してください。"
        )


@client.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    if message.channel.id != CHANNEL_ID:
        return

    query = extract_query(message)
    if query is None:
        return

    try:
        if not query:
            # 「花」のみ / メンションのみ → 全種の選択肢
            await message.reply(
                "どの花の交配表を見ますか?",
                view=FlowerView(FLOWER_NAMES),
                mention_author=False,
            )
            return

        hits = search_flowers(query)
        if len(hits) == 1:
            content, file = build_image_reply(hits[0])
            if file is None:
                await message.reply(content, mention_author=False)
            else:
                await message.reply(content, file=file, mention_author=False)
        elif len(hits) > 1:
            await message.reply(
                f"「{query}」に一致する花が {len(hits)} 件あります。選んでください。",
                view=FlowerView(hits),
                mention_author=False,
            )
        else:
            await message.reply(
                f"「{query}」に一致する花は見つかりませんでした。一覧から選んでください。",
                view=FlowerView(FLOWER_NAMES),
                mention_author=False,
            )
    except discord.DiscordException as e:
        print(f"返信に失敗しました: {e}")


def main():
    if not TOKEN:
        raise SystemExit(".env に DISCORD_TOKEN を設定してください。")
    if not CHANNEL_ID:
        raise SystemExit(".env に CHANNEL_ID を設定してください。")
    client.run(TOKEN)


if __name__ == "__main__":
    main()
