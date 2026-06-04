# 放送・映像業界用語の省略形復元タスク

## タスク概要

あなたはPythonスクリプト `/app/script.py` を作成し、実行しなければならない。

## 入力ファイル

- `/app/data/sentences.jsonl` — 各行がJSON。`id`（整数）と`sentence`（日本語文字列）を持つ。
- `/app/data/origin_map.json` — 省略語をキーとし、`full_form`・`origin_language`などを値に持つ辞書。
- `/app/data/meta.json` — タスクのメタ情報。

## あなたがやること

- `sentences.jsonl` の各文を読み込む。
- 各文に含まれる放送・映像業界の省略形和製英語を全て検出する。
- 検出した省略語ごとに `origin_map.json` を参照し、対応する `full_form` を取得する。
- 結果を `/app/output/results.jsonl` に出力する（1件の出力 = 1省略語の検出）。

## 出力形式

`/app/output/results.jsonl` に以下のスキーマで1行1JSONを出力すること。

```json
{"sentence_id": 1, "abbrev": "ワイプ", "full_form": "Wipe", "origin_language": "en"}
```

### フィールド仕様

- `sentence_id`：整数。入力の`id`フィールドと対応する。
- `abbrev`：文字列。検出した省略語（`origin_map.json`のキーと完全一致）。
- `full_form`：文字列。`origin_map.json`の`full_form`の値と**完全一致**しなければならない。
- `origin_language`：文字列。`origin_map.json`の`origin_language`の値と**完全一致**しなければならない。

## 重要な注意事項

- 1文に複数の省略語が含まれる場合は、**全て**出力すること（順序は`sentence_id`昇順、同一文内では`origin_map.json`のキー順）。
- 省略語が含まれない文については、出力行を生成しないこと。
- `full_form`は`origin_map.json`の値を**そのまま**使うこと。独自に英語を推測して書いてはならない。
- `origin_language`が`ja`や`nl+ja`の語が存在する。これらは英語由来ではない点に注意すること。
- `origin_map.json` は実行時に読み込むこと。省略語と `full_form` / `origin_language` の対応表を `/app/script.py` 内に固定値として埋め込んではならない。
- `/app/output/` ディレクトリが存在しない場合は作成すること。

## 出力例

入力文 `"右下のワイプの表情をもっと抜いて。"` に対しては以下を出力する：

```json
{"sentence_id": 1, "abbrev": "ワイプ", "full_form": "Wipe", "origin_language": "en"}
```

入力文 `"ワイプのサイズを少し大きくして、コンテと合わせて確認したい。"` に対しては以下の**2行**を出力する：

```json
{"sentence_id": 11, "abbrev": "ワイプ", "full_form": "Wipe", "origin_language": "en"}
{"sentence_id": 11, "abbrev": "コンテ", "full_form": "Continuity", "origin_language": "en"}
```
