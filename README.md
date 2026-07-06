# ハートピア交配ボット

ゲーム「ハートピア」の花の交配表画像を Discord で表示するボット。
詳細な仕様は [要件定義書.md](要件定義書.md) を参照。

Raspberry Pi で常時稼働させる場合は [ラズパイ移行手順.md](ラズパイ移行手順.md) を参照。
日常操作のコマンドは [コマンド一覧.md](コマンド一覧.md) にまとめてある。

## セットアップ

```bash
cd ハートピア交配ボット
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium   # 画像取得用ブラウザ(初回のみ)
cp .env.example .env          # トークンとチャンネルIDを記入
```

### Discord 側の設定

1. [Discord Developer Portal](https://discord.com/developers/applications) でアプリを作成し、Bot のトークンを `.env` に設定
2. Bot タブで **MESSAGE CONTENT INTENT** を有効化(必須)
3. 権限「メッセージを送信」「ファイルを添付」「メッセージ履歴を読む」でサーバーに招待
4. 動作させたいチャンネルの ID を `.env` の `CHANNEL_ID` に設定

## 使い方

```bash
# 1. 交配表画像を取得(初回・サイト更新時)
python fetch_images.py

# 2. ボットを起動
python bot.py
```

Discord 側では指定チャンネルで:

- `花` / `はな` またはメンション → 花一覧のセレクトメニューを表示
- `花 ぱんじー` のように花名を付ける → 部分一致・ひらがなOKで即画像を返信
