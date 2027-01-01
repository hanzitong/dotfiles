---
paths:
  - "**/*.py"
---

# Python の変数と関数の名前

- ユーザーが「命名規則」と言うときは、`~/.claude/rules/descriptive-names.md` と `~/.claude/rules/python/python-private-names.md` に書いたことを指す。中でも、動詞を含む変数名、名詞だけの変数名、関数名の先頭の `_` の、3つの決まりを指す。
- 定数の名前は、大文字の SNAKE_CASE で書く。
- クラス名は、PEP 8 に合わせて CapWords（`ConnectionMonitor`）で書く。この項は Claude の解釈であり、ユーザーには確かめていない。
