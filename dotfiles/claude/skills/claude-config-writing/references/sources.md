# 出典

claude-config-writing スキルと、その `references/` の下のファイルは、次の文書をもとに書いた。Claude Code の仕様は変わるので、決まりが実際の動きと合わないときは、Claude が、この一覧の文書を読み直して確かめる。一覧の文書は、2026-12-24 に読んだ。

| 文書 | 発行元 | このスキルで使った内容 |
|---|---|---|
| [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) | Anthropic（Claude の開発者向けの文書） | スキルの name と description、500行、参照の深さ、スクリプト、試し方 |
| [Skills](https://code.claude.com/docs/en/skills) | Anthropic（Claude Code の文書） | Claude Code に固有の frontmatter、スキルの置き場所、圧縮のあとの残り方 |
| [How Claude remembers your project](https://code.claude.com/docs/en/memory) | Anthropic（Claude Code の文書） | CLAUDE.md の200行、ルールの読み込まれ方、`paths`、シンボリックリンク |
| [Best practices for Claude Code](https://code.claude.com/docs/en/best-practices) | Anthropic（Claude Code の文書） | CLAUDE.md に書くこと、強い言葉を使わないこと、指示とフックの使い分け |
| [Create custom subagents](https://code.claude.com/docs/en/sub-agents) | Anthropic（Claude Code の文書） | エージェントの description、`tools`、`model` |
| [Hooks reference](https://code.claude.com/docs/en/hooks) | Anthropic（Claude Code の文書） | フックの構造、終了コード、`onFailure`、JSON の出力 |
| [Steering Claude Code: when to use CLAUDE.md, skills, hooks, and subagents](https://claude.com/blog/steering-claude-code-skills-hooks-rules-subagents-and-more) | Anthropic（Claude のブログ） | 種類の選び方と、種類ごとの文脈に読み込まれる量 |
| [The new rules of context engineering for Claude 5 generation models](https://claude.com/blog/the-new-rules-of-context-engineering-for-claude-5-generation-models) | Anthropic（Claude のブログ） | 規則より判断を書くこと、例が考える範囲を狭めること、同じことを繰り返さないこと |
