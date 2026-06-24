# 概要

Keynote (.key) ファイルのすべてのテキストフォントを任意の PostScript フォント名に一括変更するコマンドラインツール。

図のタイトル・キャプション・グループ内テキスト・表セルを含む全オブジェクトと、段落スタイルの既定フォントも変更する。

## 設計

二段構え戦略：
1. **Stage 1 (AppleScript)**: `osascript` 経由で Keynote を操作し、表示中のテキストをすべて上書き
2. **Stage 2 (IWA 編集)**: `keynote-parser` で `.key` 内部の `Index/*.iwa` を解析・書き換え

## 実装状況

### 実装済み

- [x] プロジェクト骨格・pyproject.toml
- [x] CLI エントリポイント（typer）
- [x] Stage 1: AppleScript によるフォント変更
- [x] Stage 2: IWA 直接編集
- [x] バックアップ管理
- [x] PostScript フォント名一覧取得
- [x] 任意の PATH ディレクトリから実行できるランチャーと登録スクリプト
- [x] GitHub 公開向け README
- [x] MIT License

### 未実装・TODO

- [ ] テストコードの追加
- [ ] `--old-font` オプション（特定フォントのみ置換）
- [ ] Keynote バージョン別の IWA フィールド名確認・対応
