# フォント変更ワークフロー

1. 変更前に `zipinfo presentation.key | grep ^Data | wc -l` で画像エントリ数を記録
2. `uv run key-font-changer change presentation.key <PostScript名>` を実行
3. `uv run key-font-changer verify presentation.key <PostScript名>` で 0 件を確認
4. `zipinfo presentation.key | grep ^Data | wc -l` で画像エントリ数が変わっていないことを確認
5. Keynote で開き直して目視確認
