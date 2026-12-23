# ぜいきんのゆくえ

税金が何に使われ、だれが決め、何が残ったのか。福岡県議会から始める、公式資料へのリンクつきの記録です。

- サイト: https://ogin-ogin.github.io/zeikin-no-yukue/
- AI向けの説明: https://ogin-ogin.github.io/zeikin-no-yukue/llms.txt
- 評価、順位、おすすめの候補者は出しません

## 中身

| 場所 | 内容 |
|---|---|
| `data/manual/` | PDFから書き写した値。海外活動24件、政務活動費5年度分 |
| `data/*.json` | サイトとダウンロード用のデータ |
| `data/pending/` | AIが作った要約。人が `status` を「公開」に変えるまで載りません |
| `data/library.json` | 開示請求で出た文書の一覧(1件目から作ります) |
| `site/` | サイトの文章と見た目 |
| `docs/` | できあがったサイト(GitHub Pagesが配信) |
| `scripts/` | 取得、点検、毎日の更新 |

## 動かし方

Python 3.13 だけで作れます。

```
python -X utf8 site/build.py          # サイトを作る
python -X utf8 scripts/check_manual.py  # 金額の検算
python -X utf8 scripts/check_site.py    # リンク切れなどの点検
python -X utf8 scripts/test_all.py      # 更新プログラムのテスト
python -X utf8 scripts/daily_update.py  # 公式ページの新しい資料を確認
```

`scripts/build_*.py` と `check_source.py` は、元のPDFやCSV(`data/raw/`、容量が大きいため未収録)がある環境で使います。

## 毎日の自動更新

`automation/daily.yml` を `.github/workflows/` に置くと動きます。AIの要約も使うときは、リポジトリの Secrets に `ANTHROPIC_API_KEY` を登録してください。鍵がなくても、新しい資料の検知と質問の取り込みは動きます。

AIの要約は、金額と引用が元の文章に見つかるかを機械で照合します。照合に通っても自動では公開しません。

## ライセンス

コードは MIT、自作データは CC BY 4.0。元資料の権利は各作成者にあります。

文字は [Zen Maru Gothic](https://github.com/googlefonts/zen-marugothic)(SIL Open Font License 1.1)から、使う字だけを取り出して `site/font/` に入れています。外部のフォント配信は使っていません。

## 47都道府県のデータ
`scripts/build_ken.py` が、総務省の決算・人口・統一地方選挙の表などから `data/ken.json` を作ります。元の表の場所はスクリプトの `SRC` にあります。47の合計が総務省の合計と合わないときは止まります。福岡県議会だけは、海外活動や質問など1件ずつの記録も集めています。
