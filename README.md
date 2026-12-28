# ぜいきんのゆくえ

税金が何に使われ、だれが決め、何が残ったのか。47都道府県のお金と選挙、都道府県議会の活動を集めた、公式資料へのリンクつきの記録です。

- サイト: https://zeikin-no-yukue-dun.vercel.app/
- AI向けの説明: https://zeikin-no-yukue-dun.vercel.app/llms.txt
- 評価、順位、おすすめの候補者は出しません

## 中身

| 場所 | 内容 |
|---|---|
| `data/manual/` | PDFから書き写した値。海外活動24件、政務活動費5年度分 |
| `data/*.json` | サイトとダウンロード用のデータ |
| `data/pending/` | AIが作った要約。人が `status` を「公開」に変えるまで載りません |
| `data/library.json` | 開示請求で出た文書の一覧。`python -X utf8 scripts/add_shiryo.py` で足す(確かめてから `--checked`)。受け取り用の Google フォームのURLは `data/manual/shiryo_form.json` |
| `site/` | サイトの文章と見た目 |
| `docs/` | できあがったサイト(main に push すると Vercel が配信。前の github.io のアドレスは新しい方へ移る) |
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

## 「お金をかけて、よくなった?」のデータ

`data/manual/seika.json` に、グラフの数字(公式資料から手で写したもの)、当事者アンケート、使い道の話との対応を書きます。公式の表(Excel)から読む分は `python -X utf8 scripts/build_seika.py` で取り込み、`data/seika.json` ができます。元の表は `data/raw/seika/` に置きます(ファイル名はスクリプトと `seika.json` の `from` を見てください)。新しい年の数字が出たら、ここを直します。

## 47都道府県のデータ
`scripts/build_ken.py` が、総務省の決算・人口・統一地方選挙の表などから `data/ken.json` を作ります。元の表の場所はスクリプトの `SRC` にあります。47の合計が総務省の合計と合わないときは止まります。福岡県議会だけは、海外活動など1件ずつの記録も集めています。

## 東京・神奈川・大阪の議員と質問

```
python -X utf8 scripts/fetch_giin.py tokyo --new      # kanagawa / osaka も同じ。--new は一覧だけ取り直す
pip install pdfplumber && python -X utf8 scripts/build_osaka_pdf.py   # 大阪の「質問予定概要」(PDF)から項目を読む
python -X utf8 scripts/build_giin.py                  # data/giin/<県>.json
```

会派ごとの人数が公式の表と合わないとき、選挙区の定数より議員が多いとき、連絡先がまざったときは止まります。住所と電話番号は集めません。自動更新はまだありません。議会を足すときは `site/content.py` の `GIKAIS` に1行足します。
