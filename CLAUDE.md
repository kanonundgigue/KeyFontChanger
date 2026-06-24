# CLAUDE.md

## 概要

**KeyFontChanger** — Keynote (.key) ファイルのフォントを一括変更する macOS 専用 CLI ツール。

### 二段構え戦略

| ステージ | 手法 | 対象 |
|---|---|---|
| Stage 1 | AppleScript (`osascript`) | 現在スライド上に表示されているすべてのテキスト |
| Stage 2 | IWA 直接編集 (`keynote-parser`) | 段落スタイル・表スタイルのフォント既定値 |

**macOS 専用**（AppleScript / osascript が必要）

## 主要コマンド

```bash
# 依存関係インストール
uv sync

# PATH に登録（デフォルト: ~/.local/bin/key-font-changer）
./scripts/install-command.sh

# フォント一括変更（両ステージ）
key-font-changer change presentation.key HiraginoSans-W3

# Stage 1 のみ（Keynote が開いているとき）
key-font-changer change presentation.key HiraginoSans-W3 --stage1-only

# Stage 2 のみ（Keynote を閉じてから実行）
key-font-changer change presentation.key HiraginoSans-W3 --stage2-only

# インストール済みフォントの PostScript 名一覧
key-font-changer list-fonts
key-font-changer list-fonts --filter Hiragino

# 変更結果の検証
key-font-changer verify presentation.key HiraginoSans-W3
```

## アーキテクチャ

```
src/key_font_changer/
├── cli.py          # typer エントリポイント・サブコマンド定義
├── applescript.py  # Stage 1: osascript subprocess 実行
├── iwa.py          # Stage 2: keynote-parser を使った IWA 直接編集
├── backup.py       # バックアップ作成・管理
└── fonts.py        # fc-list で PostScript フォント名列挙
```

PATH に登録して使うランチャーは `bin/key-font-changer`、登録用スクリプトは
`scripts/install-command.sh`。ランチャーは任意の PATH ディレクトリからの
シンボリックリンク実行を想定し、実体の場所からプロジェクトルートを解決する。

## 重要な落とし穴・設計制約

- **PostScript 名で指定する**：`HiraginoSans-W3`（フォントブック表示名「ヒラギノ角ゴ」ではない）
- **`Data/` エントリ（画像）には触れない**：ZIP 再構築時に画像エントリが脱落する既知の問題を回避するため、変更した `Index/*.iwa` のみを ZIP に上書きする
- **Protobuf フィールド名の確認**：`keynote-parser unpack sample.key` で展開した YAML を見て `fontName` フィールドのパスを確認する。Keynote バージョンによって変わる可能性あり
- **Stage 2 は Keynote が閉じている状態で実行**：開いたままだと変更が上書きされる

## コーディング規約

- Python >=3.12、パッケージ管理は `uv`
- 型ヒント必須
- Docstring・コメントは日本語、NumPy スタイル
- 外部コマンド呼び出しはすべて `subprocess.run()` で `timeout` を明示
- バックアップなしでファイルを変更しない
