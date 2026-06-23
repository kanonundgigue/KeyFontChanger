# 検証ワークフロー

```bash
# 残存フォント名を確認（0 件なら成功）
uv run key-font-changer verify presentation.key HiraginoSans-W3

# 画像エントリ数が変わっていないことを確認
zipinfo presentation.key | grep "^-" | grep "Data/" | wc -l

# IWA を直接ダンプしてフォント名を検索
keynote-parser unpack presentation.key --output /tmp/kf_verify
grep -r "fontName" /tmp/kf_verify/Index/ | grep -v "HiraginoSans-W3"
```
