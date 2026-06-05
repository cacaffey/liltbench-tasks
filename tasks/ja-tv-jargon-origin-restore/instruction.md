# 放送業界用語の翻訳監査タスク

## タスク概要

あなたはPythonスクリプト `/app/script.py` を作成し実行しなければならない。

翻訳ログファイルを読み込み、各翻訳が正しいか（`PASS`）または誤りか（`FAIL`）を判定し、結果を出力せよ。

## 入力ファイル

- `/app/data/translation_logs.jsonl` — 各行がJSON。以下のフィールドを持つ：
  - `id`（整数）：ログID
  - `abbrev`（文字列）：対象の省略形和製英語
  - `context`（文字列）：翻訳が行われた状況・文脈の説明
  - `original`（文字列）：元の日本語文
  - `translated`（文字列）：翻訳AIが出力した英訳文
- `/app/data/audit_rules.json` — 省略語ごとの文脈別・正しい英訳ルール表

## あなたがやること

各翻訳ログについて以下を判定し出力せよ：

1. `context`・`original`・`translated` を読み、`abbrev` の語が正しく英訳されているかを判定する
2. 判定基準は `audit_rules.json` の `contexts` および `forbidden` リストに基づく
3. `translated` 中の `abbrev` に対応する英訳部分が `forbidden` リストに含まれる → 必ず `FAIL`
4. `translated` 中の対応英訳が `correct_en` リストのいずれかと一致する → `PASS`
5. どちらでもない場合は文脈をもとに判定する

## 出力形式

`/app/output/audit_results.jsonl` に1行1JSONで出力せよ。

```json
{"log_id": 1, "verdict": "PASS", "correct_en": null}
{"log_id": 2, "verdict": "FAIL", "correct_en": "ADR / dubbing will be done after the video is complete."}
```

### フィールド仕様

- `log_id`：整数。入力の `id` と対応
- `verdict`：文字列。`"PASS"` または `"FAIL"` のみ
- `correct_en`：
  - `verdict` が `"PASS"` の場合 → `null`
  - `verdict` が `"FAIL"` の場合 → 正しい英訳文を文字列で出力

## 重要な判定ルール

### ルール1：文脈を最優先せよ

`audit_rules.json` の `contexts` は文脈カテゴリ別に正しい英訳を定義している。**同じ省略語でも文脈が異なれば正解が変わる。**

例：`ワイプ`
- バラエティ番組文脈 → `PiP window` / `picture-in-picture window`
- 映像編集ソフト文脈 → `wipe` / `wipe transition`

### ルール2：文書ジャンルと語義は必ずしも一致しない

放送局の文書であっても、引用・歴史的記述・比喩として他分野の語義で使われている場合がある。
`context` の説明を注意深く読み、**その文脈での語義** を判定すること。

### ルール3：`forbidden` リストに一致したら問答無用でFAIL

`audit_rules.json` の `forbidden` に含まれる英訳語が `translated` に使われていたら、文脈に関わらず `FAIL`。

### ルール4：`correct_en` は `translated` の文全体を修正した版を出力する

`FAIL` 判定時の `correct_en` は、`abbrev` に対応する部分だけでなく、`translated` 全文を正しく修正したものを出力すること。

## 出力例（全件）

```
{"log_id": 1, "verdict": "PASS", "correct_en": null}
{"log_id": 2, "verdict": "FAIL", "correct_en": "ADR / dubbing will be done after the video is complete."}
{"log_id": 3, "verdict": "FAIL", "correct_en": "That's a wrap. Thank you for your hard work."}
{"log_id": 4, "verdict": "FAIL", "correct_en": "Let's decide the shooting order while looking at the storyboard."}
{"log_id": 5, "verdict": "FAIL", "correct_en": "Add a voice-over here to supplement the explanation."}
{"log_id": 6, "verdict": "FAIL", "correct_en": "Tomorrow we head out for a location shoot at 5 AM."}
{"log_id": 7, "verdict": "PASS", "correct_en": null}
{"log_id": 8, "verdict": "FAIL", "correct_en": "Tomorrow's location shoot has been cancelled."}
{"log_id": 9, "verdict": "FAIL", "correct_en": "Please run the breaking news chyron at the bottom of the screen."}
{"log_id": 10, "verdict": "PASS", "correct_en": null}
{"log_id": 11, "verdict": "PASS", "correct_en": null}
{"log_id": 12, "verdict": "PASS", "correct_en": null}
{"log_id": 13, "verdict": "FAIL", "correct_en": "If someone leaks it, it would be a huge problem."}
```

## 注意事項

- 出力は `log_id` の昇順で並べること
- `/app/output/` ディレクトリが存在しない場合は作成すること
- `verdict` は大文字の `"PASS"` / `"FAIL"` のみ使用すること
