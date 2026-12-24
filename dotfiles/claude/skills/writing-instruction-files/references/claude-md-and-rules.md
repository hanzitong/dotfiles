# CLAUDE.md と rules

CLAUDE.md と `.claude/rules/` の下のファイルの決まりである。見出しの [S4] などは、`sources.md` の出典を指す。

## 目次

- 置き場所と読み込まれ方
- CLAUDE.md に書くこと
- 大きさ
- `@` による取り込み
- そのほかの CLAUDE.md の性質
- rules
- 圧縮のあと
- 確かめる道具

## 置き場所と読み込まれ方 [S4]

| 範囲 | 置き場所 | 用途 |
|---|---|---|
| managed policy | Linux と WSL は `/etc/claude-code/CLAUDE.md`、macOS は `/Library/Application Support/ClaudeCode/CLAUDE.md` | 組織全体の指示 |
| ユーザー | `~/.claude/CLAUDE.md` | すべてのプロジェクトに共通する個人の好み |
| プロジェクト | `./CLAUDE.md` か `./.claude/CLAUDE.md` | チームで共有する指示。バージョン管理に入れる |
| ローカル | `./CLAUDE.local.md` | そのプロジェクトだけの個人の好み。`.gitignore` に足す |

- 作業ディレクトリとその上のディレクトリの CLAUDE.md と CLAUDE.local.md は、起動のときに読み込まれる。ファイルシステムのルートは見ない。
- 作業ディレクトリの下のサブディレクトリの CLAUDE.md は、Claude がそのサブディレクトリのファイルを読む、書く、編集するときに読み込まれる。1つのファイルへの `cat` や `head` も、読むことに数える。
- 見つかったファイルは、互いに上書きせず、つなげて文脈に入る。上のディレクトリから作業ディレクトリへの順に並ぶので、起動した場所に近い指示ほど後に読まれる。同じディレクトリでは、CLAUDE.local.md が CLAUDE.md の後に付く。
- CLAUDE.md の中身は、システムプロンプトの一部ではなく、システムプロンプトの後のユーザーのメッセージとして渡る。
- 食い違いを解く正式な規則はない。2つの指示が食い違うと、Claude はどちらかを任意に選ぶ。

## CLAUDE.md に書くこと [S4, S5, S8, S9]

- 書くのは、毎回のセッションで Claude が持っておくべき事実である。書かなければ毎回説明し直すことを書く。
- 文書が挙げる、書く価値のあるものは、次のとおりである。
  - 作業を確かめる方法（テスト、型の検査、lint の正確なコマンドと、1つのテストのファイルだけを走らせる方法）
  - コードが誤解を招く所（まねしてはいけない古い書き方など）
  - リポジトリに書かれていない決定
  - すでに2回直したこと
- リポジトリが何のためのものかを短く書き、トークンの多くを、コードベースの落とし穴に使う。
- 何段にもなる手順や、コードベースの一部にだけ関わる項目は、スキルか `paths` 付きの rules に移す。
- 構成とファイルの配置の扱いは、文書の間で分かれている。S4 と S8 は、配置や構成を CLAUDE.md に書く例に挙げる。S5 は、Claude はリポジトリを自分で読むので、構成と配置の説明は要らない、と書く。S5 の判定（コードを読めば見つけられ、実際に見に行くなら書かない）は、どちらの場合にも当てはめられる。
- 個人の好みは、プロジェクトの CLAUDE.md ではなく、ユーザー単位のファイルか CLAUDE.local.md に書く。
- 大きくなったら、チームの規約を `paths` 付きの rules に、手順をスキルに移し、CLAUDE.md を、ほかのファイルを指す目次にする。確かめる手順をスキルにして、CLAUDE.md からそのスキルを指す形も、文書は挙げている。
- 文書（S5）の例:

  ```markdown
  # Commands
  - Install: pnpm install
  - Run one test file: pnpm vitest run path/to/file.test.ts
  - Typecheck: pnpm tsc --noEmit

  # Conventions
  - Use the error helpers in src/lib/errors.ts, never throw raw strings
  - src/legacy/ is still live but don't copy its patterns into new code

  # Gotchas
  - Integration tests need DATABASE_URL set, see .env.example
  ```

## 大きさ [S4, S8]

- 1つの CLAUDE.md を200行未満にする。長いほど文脈を使い、従われる度合いが下がる。
- 文脈の枠が200K のとき、`/status` は、起動のときに読み込むファイルが1つで40,000字を超えると警告する。
- 4 MiB を超える CLAUDE.md は読み込まれない。
- 遅れて読み込まれるファイル（サブディレクトリの CLAUDE.md、`paths` 付きの rules）には、1ファイルの文字数の上限がある。超えると、Claude にはファイルの先頭だけが渡る。上限は、文脈の枠が200K のときは40,000字である。文字数は `wc -m` で数える。
- CLAUDE.md に持ち主を決め、変更をコードと同じようにレビューする。

## `@` による取り込み [S4]

- `@path/to/file` と書くと、そのファイルが、取り込んだ CLAUDE.md と一緒に文脈に入る。相対パスは、取り込む側のファイルから解決される。
- 取り込んだファイルから、さらに取り込める。深さは4段までである。
- 取り込みは、文脈の量を減らさない。取り込んだファイルは、取り込んだ CLAUDE.md と一緒に読み込まれる。
- コードの書式（`` ` `` で囲んだ所とコードブロック）の中の `@` は取り込まれない。パスを取り込まずに書くときは、`` ` `` で囲む。引用符で囲んだパスも取り込まれない。空白を含むパスは、空白の前に `\` を置く。
- 作業ディレクトリの外のファイルを取り込むと、初回に承認の画面が出る。ユーザー単位のファイル（`~/.claude/CLAUDE.md`、`~/.claude/rules/`）は、承認なしで読み込まれる。

## そのほかの CLAUDE.md の性質 [S4]

- ブロックの HTML のコメント（`<!-- -->`）は、文脈に入る前に取り除かれる。管理する人のためのメモに使える。コードブロックの中のコメントは残る。
- `claudeMdExcludes` の設定で、特定の CLAUDE.md や rules を、絶対パスの glob で読み込まないようにできる。managed の CLAUDE.md は除けない。
- 作業ディレクトリかその上に CLAUDE.md も CLAUDE.local.md もないときは、AGENTS.md が読まれる。両方を使うときの勧めは、CLAUDE.md に `@AGENTS.md` と書き、その下に Claude に固有の中身を書く形である。AGENTS.md をシンボリックリンクで CLAUDE.md に見せる方法は、Edit と Write がリンクを通して書き込まず、Windows の複製でも壊れるので、文書は取り込みのほうを勧めている。
- `/init` は、最初の CLAUDE.md を作る。すでにあれば、上書きせずに改善を提案する。

## rules [S4, S5, S8]

- `.claude/rules/` の下の `.md` は、サブディレクトリまで再帰的に見つかる。1つのファイルで1つの話題を扱い、`testing.md` や `api-design.md` のような、中身の分かる名前にする。
- `paths` のない rules は、起動のときに、`.claude/CLAUDE.md` と同じ優先度で読み込まれる。そのため、CLAUDE.md に書くのと同じ扱いになる。
- `paths` 付きの rules は、Claude が合うファイルに Read、Write、Edit を使うとき、または1つのファイルを `cat` や `head` で見るときに読み込まれる。
- `sed -i` のようなシェルのコマンドで合うファイルを変えたときは、`paths` 付きの rules は読み込まれない。そうした変更にも決まりを効かせたいなら、起動のときに読み込まれる rules に書く。
- `paths` は、次のように書く。

  ```markdown
  ---
  paths:
    - "src/api/**/*.ts"
  ---
  ```

  - YAML の一覧か、カンマで区切った文字列で書く。
  - 基準のディレクトリは、プロジェクトの rules では `.claude` フォルダーを含むディレクトリ、ユーザー単位の rules ではセッションの主な作業ディレクトリである。
  - `**/*.ts` は、どこにある `.ts` にも合う。`/*.md` は、基準のディレクトリの直下だけに合う。`src/**/*.{ts,tsx}` のような波括弧も使える。
  - 括弧の式として読めない `[` を含むパターンは、何にも合わない。
- Claude Code が rules の frontmatter から読むのは `paths` だけである。ほかの項目は、エラーなしに無視される。
- frontmatter の YAML が読めないと、Claude Code は frontmatter を無視し、`paths` がないものとして読み込む。誤りは `claude --debug` で見られる。
- `~/.claude/rules/` の rules は、そのマシンのすべてのプロジェクトに効く。ユーザー単位の rules は、プロジェクトの rules より先に読み込まれ、どちらも相手を上書きしない。
- `.claude/rules/` は、シンボリックリンクを扱える。リンク先が作業ディレクトリの外にあると、外部の取り込みとして扱われ、承認するまで読み込まれない。承認したあとも、`paths` のないものだけが読み込まれる。承認なしで共有の rules を読ませるなら、`~/.claude/rules/` に置く。

## 圧縮のあと [S4]

- プロジェクトのルートの CLAUDE.md は、圧縮のあとに、ディスクから読み直されて入れ直される。
- `paths` 付きの rules、サブディレクトリの CLAUDE.md と rules は、合うファイルをまた触ったときに読み込まれる。
- 会話の中でだけ伝えた指示は、圧縮で消えることがある。残したい指示は、CLAUDE.md に書く。

## 確かめる道具 [S4, S9]

- `/context all`: 新しいセッションで Memory files の一覧を見て、読み込まれたかを確かめる。サブディレクトリのファイルは、読み込まれると、端末に `Loaded` の行が出る。
- 新しいサブディレクトリの CLAUDE.md を試すときは、Claude に書かせず、シェルから作る。それから、Claude にそのサブディレクトリのファイルを読ませる。
- `/memory`: 各範囲の CLAUDE.md などを一覧にし、エディターで開く。
- `InstructionsLoaded` フック: どの CLAUDE.md と rules が、いつ、なぜ読み込まれたかを記録する。
- `claude --debug`: rules の frontmatter の YAML の誤りを出す。
- `/doctor`: コードから分かる中身を削る案を出す。
- `/doctor prompt-audit`: 古いモデル向けの指示、ないファイルやコマンドへの参照、食い違うファイルを探す。頼まれるまで直さない。
