# KeyFontChanger

Keynote (.key) ファイルのフォントを一括変更する macOS 専用 CLI ツール。

## インストール

```bash
uv sync
```

## 使い方

```bash
# PostScript フォント名を確認
uv run key-font-changer list-fonts --filter Hiragino

# フォント一括変更
uv run key-font-changer change presentation.key HiraginoSans-W3

# 変更結果の検証
uv run key-font-changer verify presentation.key HiraginoSans-W3
```

詳細は `CLAUDE.md` を参照。
