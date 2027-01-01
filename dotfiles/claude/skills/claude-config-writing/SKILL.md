---
name: claude-config-writing
description: Claude の設定のファイル（rules、skills、agents、CLAUDE.md、settings.json のフックと権限）を書くとき、直すときに使う。Anthropic の公式の文書にもとづいて、どの種類のファイルに書くかの選び方、短く書いて判断を任せる書き方、スキルの description と段階的な読み込み、ルールの paths、フックの終了コード、シンボリックリンクの張り方、frontmatter と JSON の確かめ方、新しいセッションでの試し方をまとめたもの。ユーザーに「ルールを書いて」「スキルを作って」「エージェントを作って」「settings.json を直して」「好みをルールに残して」と言われたときに使う。既存の設定のファイルを少しだけ直すときにも使う。
---

# Claude の設定のファイルの書き方

このスキルは、Claude の設定のファイルを書く手順と、書いたあとに確かめることをまとめたものである。前提は、次のとおりである。

- Claude の設定のファイルには、2つの種類がある。
  - Claude（モデル）が読んで従う指示: `CLAUDE.md` と、`rules`、`skills`、`agents` の下のファイル。Claude は、場面に合わないと判断した指示には従わないことがある。
  - Claude Code（ハーネス）が必ず実行する設定: フック、権限の `deny`。
- 種類ごとに、Claude の文脈に読み込まれる量が違う（手順1の表）。
- このユーザーは、設定のファイルの実体を dotfiles の `~/dotfiles/dotfiles/claude/` に置き、`~/.claude/` の下からシンボリックリンクで指している。
- dotfiles で管理する設定のファイルは、すべて、個人用の PC で使うことを想定して作る。

決まりの中身の一部は、下の表のルールに書いてある。このスキルとルールが食い違うときは、ルールを正とする。

## 参照するもの

| 話題 | ファイル |
|---|---|
| 理由の書き方、経緯を書かないこと | `~/.claude/rules/markdown/claude-config-reasons.md` |
| 話題ごとにファイルを分けること | `~/.claude/rules/markdown/split-files-by-topic.md` |
| 日本語の書き方 | `~/.claude/rules/markdown/japanese-document-style.md` |
| `settings.json` やスクリプトに書くコマンドの形 | `~/.claude/rules/simple-commands-in-files.md` |
| スキルとエージェントに固有の決まり | `references/skills-and-agents.md` |
| ルール、CLAUDE.md、フックに固有の決まり | `references/rules-and-hooks.md` |
| ルールのひな形 | `references/rule-template.md` |
| 調べた出典 | `references/sources.md` |

## 手順

### 1. 書く先の種類を選ぶ

Claude は、書く内容に合わせて、次の表で種類を選ぶ。

| 書く内容 | 種類 | 文脈に読み込まれる量 |
|---|---|---|
| 例外なく必ず守らせること（特定のファイルを書き換えない、など） | フック（`PreToolUse`）か、権限の `deny` | 主の会話の文脈には、ほぼ読み込まれない |
| どのセッションでも要る判断の目安 | `paths:` のないルール | 毎回のセッションで、全文 |
| 特定のファイルを読み書きするときだけ要る目安 | `paths:` を付けたルール | 合うファイルを読み書きしたときだけ |
| 特定の作業の手順 | スキル | 起動のときは description だけ。使うときに本文 |
| 主の会話を長くする調べものや、書いたときの文脈を知らない立場での点検 | エージェント | 呼ぶまで読み込まれない |

- Claude は、手順（順番のある作業）を、ルールや CLAUDE.md に書かない。手順は、スキルに書く。
- 文章の指示に書いても守られないことがあったら、Claude は、フックか権限に移す案をユーザーに示す。「必ず」を重ねる、「IMPORTANT」を付けるなどの強い言葉で守らせようとはしない。
  - 理由: 強い言葉を重ねても、守られるようにはならない。かえって、Claude が、その決まりを当てはまらない場面にまで当てはめるようになる。

### 2. 書く前に確かめる

Claude は、書き始める前に、書き足す内容に合う既存のファイルがあるかと、書く内容と食い違う既存の文がないかを確かめる。そのうえで、書き込む先を、dotfiles の下の実体のパスに決める。

1. Claude は、書き足す内容に合う既存のファイルがあるかを、`~/dotfiles/dotfiles/claude/` の下で確かめる。合うファイルがあれば、そのファイルに書き足す。
2. Claude は、書く内容と食い違う文が、`rules`、`skills`、`agents` の下の既存のファイルにないかを、Grep で確かめる。食い違う文があれば、どちらに揃えるかをユーザーに尋ねる。
   - 理由: 2つの指示が食い違うと、Claude は、どちらに従うかを、その場で任意に選ぶ。
3. Claude は、新しいファイルを、dotfiles の下に作る。既存のファイルを直すときも、`~/.claude/` の下のシンボリックリンクではなく、dotfiles の下の実体のパスを Edit と Write に渡す。
   - 理由: `~/.claude/` に直接作ったファイルは、dotfiles の git に入らない。また、Edit と Write は、シンボリックリンクを通しての書き込みを断ることがある。
4. Claude は、新しいルールを、`rules/` の下の、次の分類のディレクトリに作る。分類のディレクトリは、ルールが読み込まれる場面を変えないので、特定のファイルを扱うときだけ読み込ませるルールには、`paths:` を付ける。
   - `cpp/`: C++ の決まり
   - `python/`: Python の決まり
   - `markdown/`: マークダウンの文書（ADR、Claude の設定のファイルなど）の決まり
   - `others/`: どの分類にも当てはまらない決まり
   - `rules/` の直下: 言語に共通する、コードとスクリプトの決まり

### 3. 書く

Claude は、種類に共通する書き方と、種類ごとの決まり（この節の最後に挙げるファイルに書いてある）に従って書く。種類に共通する書き方は、次のとおりである。

- Claude は、情報量が少ない文を書かない。Claude がすでに知っていること（一般的な技術やコマンドの説明、リポジトリを読めば分かること）と、ほかの文から推測できることは、新しい情報として数えない。書くのは、このユーザーに特有の好み、決定、つまずきやすい点だけである。
  - 理由: 読み込まれた指示は、会話の履歴と、文脈の量を取り合う。指示が長いほど、Claude が1つ1つの指示に従う度合いも下がる。
  - 書き終えたら、1文ずつ、その文を消すと Claude の動きが変わるかを確かめる。変わらない文は消す。
  - 例外: 前提の説明（何の話か、登場するもの、それぞれの役割、いまの状況）は、消さずに残す。冗長と前提の違いは、`japanese-document-style.md` に従う。
- Claude は、細かい規則を並べるより、判断の基準と狙いを書く。理由は、`claude-config-reasons.md` に従って書く。
  - 理由: 狙いが分かれば、Claude は、書かれていない場面でも、狙いに沿って判断できる。規則を細かく決めすぎると、かえって判断の幅が狭まる。
- Claude は、例を、文だけでは伝わらない形（コマンドの書き方、出力の書式など）にだけ付ける。
  - 理由: 例があると、Claude の考える範囲が、例の近くに狭まることがある。
- Claude は、同じ決まりを、2つのファイルに写さない。ほかのファイルにある決まりは、パスで参照する。
- Claude は、1つのファイルの中で、同じものを同じ言葉で呼ぶ。
- Claude は、時が経つと古くなる書き方（「いまは」「2026年からは」など）を、決まりの文に使わない。

種類ごとの決まりは、次のファイルを読んで従う。

- ルールと CLAUDE.md: `references/rule-template.md` と `references/rules-and-hooks.md`
- スキルとエージェント: `references/skills-and-agents.md`
- `settings.json` のフック: `references/rules-and-hooks.md` と `simple-commands-in-files.md`

### 4. 大きさを確かめる

Claude は、ファイルを作ったとき、大きく書き足したときに、大きさを測ってユーザーに報告する。

- CLAUDE.md: 200行未満にする。
- スキル: `SKILL.md` の本文を500行未満にする。長くなる部分は `references/` の下のファイルに分け、`SKILL.md` から直接参照する。

### 5. シンボリックリンクを張る

新しいファイルを作ったときは、Claude が、`~/.claude/` の下からのシンボリックリンクを張る。

- ルール: `ln -s ~/dotfiles/dotfiles/claude/rules/<分類>/<名前>.md ~/.claude/rules/<分類>/<名前>.md`（分類のディレクトリがなければ、先に作る。直下に置くルールでは、`<分類>/` を省く）
- スキル: `ln -s ~/dotfiles/dotfiles/claude/skills/<名前> ~/.claude/skills/<名前>`
- エージェント: `ln -s ~/dotfiles/dotfiles/claude/agents/<名前>.md ~/.claude/agents/<名前>.md`

`~/dotfiles/setup_script/setup_dotfiles.sh` は、これらのファイルを glob で拾うので、スクリプトを直す必要はない。Claude は、`setup_dotfiles.sh` の全体は実行しない。

- 理由: `setup_dotfiles.sh` は、Claude の設定のほかに、VS Code などの設定のリンクも張り直す。

### 6. スクリプトで確かめる

Claude は、次のスクリプトを実行して、結果をユーザーに報告する。スクリプトの中身は、読まなくてよい。

- `skills` の `SKILL.md`、`agents` の下のファイル、`rules` の下の `paths:` 付きのファイルを書いたとき: `python3 ~/.claude/skills/claude-config-writing/scripts/check_frontmatter.py <ファイル>`
  - 理由: frontmatter が YAML として読めないと、Claude Code は、エラーを出さずに frontmatter を無視する。ルールの `paths:` が無視されると、そのルールは毎回読み込まれる。
- JSON のファイル（`settings.json` など）を直したとき: `python3 ~/.claude/skills/claude-config-writing/scripts/check_json_duplicate_keys.py <ファイル>`
  - 理由: 同じキーが2つあると、Claude Code は、エラーを出さずに後の値を使う。そのため、前の値（フックの設定のまとまりなど）が、気づかないうちに消える。

### 7. 試し方をユーザーに示す

`skills`、`agents`、`rules` の下に新しいファイルを作ったときは、Claude が、それが使われるはずの依頼の文を3つ、ユーザーに示す。ユーザーは、新しいセッションでその依頼を試し、スキルやエージェントが使われるか、決まりどおりに動くかを確かめる。

- 理由: 書いた Claude は、書いたときの文脈を知っているので、説明が足りない所に気づきにくい。文脈を知らない新しいセッションで試すと、description の言葉の不足や、決まりの抜けが見つかる。

### 8. 日本語を点検する

新しいファイルを作ったときと、節の構成を変えたときは、Claude が、ja-revise スキルで日本語を点検する。

### 9. 報告する

Claude は、ユーザーに、次のことを報告する。

- 作ったファイルと直したファイル
- 張ったシンボリックリンク
- 手順4で測った大きさと、手順6のスクリプトの結果
- 手順7の、試すための依頼の文
- commit していないこと（commit と push は、ユーザーに頼まれたときだけする）
