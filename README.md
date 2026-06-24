# KeyFontChanger

Keynote (.key) ファイルのフォントを一括変更する macOS 専用 CLI ツール。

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

詳細は `CLAUDE.md` を参照。
