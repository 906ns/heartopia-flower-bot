"""交配表画像の事前取得スクリプト

参照サイトの花ごとの交配表(div.mu__table)を要素スクリーンショットで
images/<花名>.png に保存する。サイト更新時に再実行するだけでよい。

実行前に一度だけ: playwright install chromium
"""

import os
import time

from playwright.sync_api import sync_playwright

URL = "https://gamerch.com/heartopia/967294"

IMAGES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")

# 見出しと照合する花名(bot.py の FLOWERS と揃えること)
FLOWER_NAMES = [
    "ヒナギク",
    "パンジー",
    "アンスリウム",
    "ヒナゲシ",
    "オランダカイウ",
    "アサガオの花",
    "カーネーション",
    "チューリップ",
    "ユリ",
    "バラ",
    "ヒヤシンス",
    "コチョウラン",
    "ゼラニウム",
    "メコノプシス",
    "タンポポ",
    "積み木フラワー",
]

WAIT_BETWEEN_SHOTS = 1.0  # サイトへの負荷を避けるための待機(秒)


def match_flower(heading_text: str, remaining: list[str]) -> str | None:
    """見出しテキストに含まれる花名を返す(長い名前を優先)。"""
    for name in sorted(remaining, key=len, reverse=True):
        if name in heading_text:
            return name
    return None


def main():
    os.makedirs(IMAGES_DIR, exist_ok=True)
    remaining = list(FLOWER_NAMES)
    saved = []

    # ラズパイ32bit版など Playwright 同梱の Chromium が使えない環境では
    # 環境変数 CHROMIUM_PATH にシステムの Chromium のパスを指定する
    # (例: CHROMIUM_PATH=/usr/bin/chromium-browser)
    chromium_path = os.environ.get("CHROMIUM_PATH") or None

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chromium_path)
        page = browser.new_page(viewport={"width": 1280, "height": 2000})
        # 広告など外部ドメインへの通信を遮断する
        # (読み込みが終わらずスクリーンショットが固まるのを防ぐ)
        page.route(
            "**/*",
            lambda route: route.continue_()
            if "gamerch" in route.request.url
            else route.abort(),
        )
        print(f"ページを開いています: {URL}")
        # 広告の通信が続くサイトのため networkidle は使わず、
        # 本文の交配表が現れるのを待つ
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_selector("div.mu__table", timeout=30000)

        for heading in page.query_selector_all("h2, h3"):
            if not remaining:
                break
            text = (heading.inner_text() or "").strip()
            name = match_flower(text, remaining)
            if name is None:
                continue

            table = heading.query_selector(
                "xpath=following-sibling::div[contains(@class,'mu__table')][1]"
            )
            if table is None:
                print(f"スキップ: 「{text}」の直後に交配表が見つかりません")
                continue

            # 表を画面内に入れてサイト側の遅延読み込みを発火させる
            # (src がダミーSVG(data:)から実URLに置き換わり、読み込み完了するまで待つ)
            table.scroll_into_view_if_needed()
            loaded_check = (
                "el => Array.from(el.querySelectorAll('img'))"
                ".every(img => img.complete && img.naturalWidth > 0"
                " && !img.src.startsWith('data:'))"
            )
            try:
                page.wait_for_function(loaded_check, arg=table, timeout=20000)
            except Exception:
                print(f"警告: 「{name}」の表内画像が読み込み切れていない可能性があります")
            time.sleep(0.5)  # フェードイン表示の完了待ち
            img_total = table.evaluate("el => el.querySelectorAll('img').length")
            img_loaded = table.evaluate(
                "el => Array.from(el.querySelectorAll('img'))"
                ".filter(img => img.complete && img.naturalWidth > 0"
                " && !img.src.startsWith('data:')).length"
            )
            path = os.path.join(IMAGES_DIR, f"{name}.png")
            table.screenshot(path=path)
            print(f"保存しました: {path} (画像 {img_loaded}/{img_total} 件読み込み済み)")
            saved.append(name)
            remaining.remove(name)
            time.sleep(WAIT_BETWEEN_SHOTS)

        browser.close()

    print(f"\n完了: {len(saved)} / {len(FLOWER_NAMES)} 件")
    if remaining:
        print("取得できなかった花:")
        for name in remaining:
            print(f"  - {name}")
        print("サイトの構成が変わった可能性があります。セレクタを確認してください。")


if __name__ == "__main__":
    main()
