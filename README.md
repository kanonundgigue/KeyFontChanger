# KeyFontChanger

Keynote (.key) ファイルのフォントを一括変更する macOS 専用 CLI ツール。

図のタイトル・キャプション・グループ内テキスト・表セルを含む全オブジェクトと、
段落スタイルの既定フォントまでまとめて、任意の PostScript フォント名に変更します。

## 特徴

- **二段構え**で見落としなく変更（表示テキスト + IWA 内部の既定スタイル）
- 変更前に**自動バックアップ**を作成
- 画像エントリ（`Data/`）には触れないため、画像が壊れない
- 変更結果を**検証**するサブコマンド付き

## 動作環境

- macOS（AppleScript / `osascript` を使用するため必須）
- [Keynote](https://www.apple.com/keynote/)
- [uv](https://docs.astral.sh/uv/)（Python 3.12 以上の環境管理に使用）
- 任意: `fontconfig`（`fc-list`）。未導入の場合は `osascript` 経由でフォント一覧を取得します

## インストール

```bash
uv sync
```

### PATH に登録して使う

`uv run` なしで実行したい場合は、任意の PATH ディレクトリにランチャーを登録する。
デフォルトでは `~/.local/bin/key-font-changer` へのシンボリックリンクを作成する。

```bash
./scripts/install-command.sh
```

別のディレクトリやコマンド名を使う場合:

```bash
./scripts/install-command.sh ~/.local/bin key-font-changer
```

`~/.local/bin` が PATH に入っていない場合は、シェル設定（例: `~/.zshrc`）に追加する。

```bash
export PATH="$HOME/.local/bin:$PATH"
```

## 使い方

```bash
# PostScript フォント名を確認
key-font-changer list-fonts --filter Hiragino

# フォント一括変更
key-font-changer change presentation.key HiraginoSans-W3

# 変更結果の検証
key-font-changer verify presentation.key HiraginoSans-W3
```

`uv sync` だけで PATH 登録していない場合は、各コマンドの前に `uv run` を付けて実行します
（例: `uv run key-font-changer change presentation.key HiraginoSans-W3`）。

### コマンド一覧

| コマンド | 説明 |
|---|---|
| `change <file.key> <PostScript名>` | フォントを一括変更（Stage 1 + Stage 2） |
| `list-fonts [--filter <文字列>] [--json]` | インストール済みフォントの PostScript 名を一覧表示 |
| `verify <file.key> <PostScript名> [--show-remaining]` | 期待フォントに統一されているか検証 |

`change` の主なオプション:

| オプション | 説明 |
|---|---|
| `--stage1-only` | AppleScript による変更のみ（Keynote を開いたまま実行する場合に推奨） |
| `--stage2-only` | IWA 直接編集のみ（Keynote を閉じてから実行） |
| `--no-backup` | バックアップを作成しない（非推奨） |
| `--backup-dir <dir>` | バックアップ先ディレクトリを指定 |
| `--verbose`, `-v` | 詳細ログを出力 |

## 仕組み

| ステージ | 手法 | 対象 |
|---|---|---|
| Stage 1 | AppleScript (`osascript`) | スライド上に表示されているすべてのテキスト |
| Stage 2 | IWA 直接編集 ([`keynote-parser`](https://github.com/psobot/keynote-parser)) | 段落スタイル・表スタイルのフォント既定値 |

## 注意点

- **PostScript 名で指定する**：`HiraginoSans-W3` のように指定します（フォントブックの表示名「ヒラギノ角ゴ」ではありません）。`list-fonts` で確認できます。
- **Stage 2 は Keynote を閉じてから実行**：開いたままだと変更が上書きされる場合があります。
- 重要なファイルは事前にバックアップを取ることを推奨します（既定で自動バックアップを作成します）。

開発者向けの設計メモは [`docs/requirements.md`](docs/requirements.md) を参照してください。

## ライセンス

[MIT License](LICENSE)
