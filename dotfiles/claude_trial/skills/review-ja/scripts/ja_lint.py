#!/usr/bin/python3
"""日本語の文章を機械的に点検する。判断の要らない誤りと、誤読を招きやすい形だけを拾う。

規則は textlint-rule-preset-ja-technical-writing と、文化庁「公用文作成の考え方」
(令和4年、文化審議会建議)の「文の書き方」に基づく。形態素解析を使わず、正規表現で
近似するので、誤検出がありうる。動作主の欠落や修飾語の係り先のように判断の要る点は、
このスクリプトではなく、review-ja スキルと ja-reviewer エージェントが読んで確かめる。

使い方:
  ja_lint.py FILE...   指摘を「path:行: [規則] 説明」の形で出す。指摘があれば終了コード 1
  ja_lint.py --hook    Claude Code の PostToolUse フックとして動く。編集した範囲の指摘を返す

ファイルに <!-- ja-lint: off --> と書くと、そのファイルを点検しない。
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

JP = re.compile(r'[぀-ヿ一-鿿]')
MAX_SENTENCE = 100   # textlint の sentence-length の既定値
MAX_TEN = 3          # max-ten の既定値
MAX_KANJI = 6        # max-kanji-continuous-len の既定値
SKIP_PATH = re.compile(r'/(?:skills/synced|node_modules|\.git)/')


@dataclass
class Finding:
    line: int
    rule: str
    message: str


@dataclass
class Unit:
    """段落、箇条書きの項目、見出し、表の行のいずれか。"""
    kind: str
    text: str = ''
    lines: list[int] = field(default_factory=list)  # text の各文字が元の何行目にあるか
    indent: int = 0
    group: int = -1            # 箇条書きの項目が属するリストの番号
    after_heading: bool = False

    def add(self, text: str, line: int) -> None:
        if self.text and text and not JP.search(self.text[-1]) and not JP.search(text[0]):
            self.text += ' '
            self.lines.append(line)
        self.text += text
        self.lines.extend([line] * len(text))

    def line_at(self, index: int) -> int:
        if not self.lines:
            return 0
        return self.lines[min(max(index, 0), len(self.lines) - 1)]


@dataclass
class Fence:
    line: int
    lang: str
    body: list[str] = field(default_factory=list)


# ---- Markdown を単位に分ける ----

INLINE_CODE = re.compile(r'`+[^`]*`+')
IMAGE = re.compile(r'!\[[^\]]*\]\([^)]*\)')
LINK = re.compile(r'\[([^\]]*)\]\([^)]*\)')
URL = re.compile(r'<?https?://[^\s>)]+>?')
HTML_TAG = re.compile(r'</?[a-zA-Z][^>]*>')
EMPHASIS = re.compile(r'\*\*|__')
LIST_ITEM = re.compile(r'^(\s*)(?:[-*+]|\d+[.)])\s+(.*)$')
HEADING = re.compile(r'^\s{0,3}#{1,6}\s')
TABLE_SEPARATOR = re.compile(r'^\s*\|?\s*:?-{3,}')


def clean(text: str) -> str:
    """インラインのコードと URL を1文字の印に置き換え、リンクや強調の記号を外す。"""
    text = INLINE_CODE.sub('□', text)
    text = IMAGE.sub('', text)
    text = LINK.sub(r'\1', text)
    text = URL.sub('□', text)
    text = HTML_TAG.sub('', text)
    return EMPHASIS.sub('', text)


def parse(source: str) -> tuple[list[Unit], list[Fence]]:
    lines = source.split('\n')
    units: list[Unit] = []
    fences: list[Fence] = []
    current: Unit | None = None
    fence: Fence | None = None
    fence_mark = ''
    in_comment = False
    after_heading = False
    group = -1
    last_was_item = False
    start = 0
    if lines and lines[0].strip() == '---':  # frontmatter
        for i in range(1, len(lines)):
            if lines[i].strip() == '---':
                start = i + 1
                break

    for index in range(start, len(lines)):
        number, raw = index + 1, lines[index]
        stripped = raw.strip()
        if fence is not None:
            if stripped.startswith(fence_mark):
                fences.append(fence)
                fence = None
            else:
                fence.body.append(raw)
            continue
        if in_comment:
            in_comment = '-->' not in raw
            continue
        opening = re.match(r'^\s*(`{3,}|~{3,})(.*)$', raw)
        if opening:
            fence, fence_mark = Fence(number, opening.group(2).strip().lower()), opening.group(1)
            current = None
            continue
        if stripped.startswith('<!--'):
            in_comment = '-->' not in stripped
            continue
        if not stripped:
            current = None
            continue
        if HEADING.match(raw):
            units.append(Unit('heading', clean(stripped.lstrip('#').strip()), [number] * len(stripped)))
            current, after_heading, last_was_item = None, True, False
            continue
        if stripped.startswith('|'):
            if not TABLE_SEPARATOR.match(stripped):
                for cell in stripped.strip('|').split('|'):
                    unit = Unit('table')
                    unit.add(clean(cell.strip()), number)
                    units.append(unit)
            current, last_was_item = None, False
            continue
        if stripped.startswith('>'):
            current, last_was_item = None, False
            continue
        item = LIST_ITEM.match(raw)
        if item:
            if not last_was_item:
                group += 1
            current = Unit('item', indent=len(item.group(1).expandtabs(4)), group=group,
                           after_heading=after_heading)
            current.add(clean(item.group(2).strip()), number)
            units.append(current)
            after_heading, last_was_item = False, True
            continue
        if current is not None and (current.kind == 'para' or raw.startswith((' ', '\t'))):
            current.add(clean(stripped), number)
            continue
        current = Unit('para', after_heading=after_heading)
        current.add(clean(stripped), number)
        units.append(current)
        after_heading, last_was_item = False, False
    return units, fences


# ---- 文に分ける ----

SENTENCE_END = re.compile(r'[^。．！？!?]*[。．！？!?]+[)）」』]*|[^。．！？!?]+$')


def sentences(unit: Unit) -> list[tuple[str, int]]:
    """(文, 文の先頭の文字の位置) の列。"""
    return [(m.group(0), m.start()) for m in SENTENCE_END.finditer(unit.text) if m.group(0).strip()]


QUOTED = re.compile(r'「[^「」]*」|『[^『』]*』|“[^”]*”|"[^"]*"')


def unquote(text: str) -> str:
    """引用の中の語を言い回しの規則で拾わないよう、かぎ括弧の中を伏せる(長さは保つ)。"""
    return QUOTED.sub(lambda m: '〇' * len(m.group(0)), text)


# ---- 規則 ----

PHRASE_RULES: list[tuple[str, re.Pattern, str]] = [
    ('二重否定', re.compile(r'ないことはな|なくはな|なくもな|ないわけではな|ないとは(?:言え|いえ)な|ないではな'),
     '肯定の形で書く(例:「しないわけではない」→「することもある」)。'),
    ('ら抜き', re.compile(r'(?:見|来|食べ|寝|着|居|起き|決め|考え|答え|受け|調べ|変え|止め|覚え|教え|信じ|生き)'
                         r'れ(?:る|ない|ます|ません|た|て|なかった)'),
     '「られる」の形にする(例:「見れる」→「見られる」)。'),
    ('弱い表現', re.compile(r'かもしれ(?:ない|ません)|と思(?:う|います|われ)|と考えられ|だろう|でしょう|気がす'),
     '言い切るか、不確かさを根拠と確度で書く。'),
    ('決めない表現', re.compile(r'が望ましい|が好ましい|を検討(?:する|します)(?=[。．]|$)|した方が(?:よい|良い|いい)'),
     '決めたなら「〜する」と言い切る。決めていないなら、何が分かれば決めるかを書く。'),
    ('冗長', re.compile(r'すること(?:が|は|も)?(?:不)?可能'), '「すること」を削る(例:「変更することが可能」→「変更できる」)。'),
    ('冗長', re.compile(r'すること(?:が|は|も)?でき'), '「〜できる」にする(例:「変更することができる」→「変更できる」)。'),
    ('冗長', re.compile(r'であると(?:言え|いえ|考えてい)'), '「である」か「と言える」を削る。'),
    ('冗長', re.compile(r'(?<![一-龥])(?!処理)([一-龥]{2,})を(?:行|おこな)(?:う|い|っ|わ|え|お)'),
     '「〜を行う」を「〜する」にする(例:「確認を行う」→「確認する」)。'),
    ('遠い指示語', re.compile(r'上記|前述|先述|後述'),
     '指す先が離れている。指す先の語句をそのまま書く。'),
]
CONJUNCTION = re.compile(r'^(しかし|また|そして|さらに|ただし|なお|つまり|したがって|そのため|一方|例えば|ところが)[、,]?')
# 節の最初の文の指示語。「この節」「このディレクトリ」のように、いま読んでいる文書や場を指す語は除く。
SELF_REFERENCE = ('節|章|文書|ページ|スキル|ファイル|ディレクトリ|リポジトリ|プロジェクト|ワークスペース|セッション'
                  '|会話|規則|表|図|手順|仕様|エージェント|フック|スクリプト|ツール|コマンド|パッケージ|マシン|開発機')
DEMONSTRATIVE = re.compile(rf'^(?!それぞれ|その他|このとき|(?:この|その)(?:{SELF_REFERENCE}))'
                           r'(?:これ|それ|あれ|この|その|あの|こう|そう|そこ)')
# 「本年の当課の取組の中心」のように、名詞を「の」で3つ以上つなぐ形(公用文作成の考え方 Ⅲ-3-キ)。
NO_CHAIN = re.compile(r'(?:の[一-龥々ァ-ヶーA-Za-z0-9□_]{1,8}){2,}の')
DEMONSTRATIVE_WORDS = re.compile(r'この|その|あの|どの|もの')
DESUMASU = re.compile(r'(?:です|ます|でした|ました|ません|でしょう|ください)[。．]')
DEARU = re.compile(r'(?:[るただいうくすつぬぶむずかよ]|である)[。．]')
PAIRS = [('(', ')'), ('（', '）'), ('「', '」'), ('『', '』'), ('[', ']')]
BOX = re.compile(r'[┌┐└┘│─├┤┬┴┼━┃╋]')
TREE_ONLY = set('├└│─')
ARROW = re.compile(r'[→←↑↓⇒⇔▶◀►◄▲▼]|-{1,2}>|<-{1,2}|={1,2}>')
ASCII_BOX = re.compile(r'^\s*\+[-=]{3,}\+')
DIAGRAM_LANGS = {'', 'text', 'txt', 'plain', 'plaintext', 'ascii'}


def check_sentence(sentence: str, unit: Unit, offset: int, out: list[Finding]) -> None:
    if not JP.search(sentence):
        return
    body = sentence.strip()
    line = unit.line_at(offset + len(sentence) - len(sentence.lstrip()))
    if unit.kind in ('para', 'item') and len(body) > MAX_SENTENCE:
        out.append(Finding(line, '長い文', f'{len(body)}字ある。一文の論点を一つにして、文を分ける。'))
    ten = body.count('、') + body.count('，')
    if unit.kind in ('para', 'item') and ten > MAX_TEN:
        out.append(Finding(line, '読点が多い', f'読点が {ten} 個ある。文を分ける。'))
    for match in re.finditer(r'[一-龥々〆ヵヶ]{%d,}' % (MAX_KANJI + 1), body):
        out.append(Finding(line, '漢字の連続', f'「{match.group(0)}」。「の」や送り仮名で区切る。'))
    masked = unquote(body)
    for rule, pattern, advice in PHRASE_RULES:
        for match in pattern.finditer(masked):
            out.append(Finding(line, rule, f'「{match.group(0)}」。{advice}'))
    for match in NO_CHAIN.finditer(DEMONSTRATIVE_WORDS.sub('〇〇', masked)):
        out.append(Finding(line, '「の」の連続', f'「{body[match.start():match.end()]}」。係り先が曖昧になる。'
                                                 '語順を変えるか、動詞で言い換える。'))
    if unit.kind in ('para', 'item'):
        for mark in re.findall(r'[！？]|(?<=[぀-ヿ一-鿿])[!?]', masked):
            out.append(Finding(line, '感嘆符・疑問符', f'「{mark}」。技術文書では句点で終える。'))


def check_unit(unit: Unit, out: list[Finding], previous_start: list[str]) -> None:
    parts = sentences(unit)
    for index, (sentence, offset) in enumerate(parts):
        check_sentence(sentence, unit, offset, out)
        if unit.kind == 'para':
            conjunction = CONJUNCTION.match(sentence.strip())
            word = conjunction.group(1) if conjunction else ''
            if word and previous_start and previous_start[-1] == word:
                out.append(Finding(unit.line_at(offset), '接続詞の連続', f'「{word}」で始まる文が続いている。'))
            previous_start.append(word)
        if index == 0 and unit.after_heading and DEMONSTRATIVE.match(sentence.strip()):
            out.append(Finding(unit.line_at(offset), '遠い指示語',
                               f'節の最初の文が指示語「{sentence.strip()[:4]}」で始まる。指す先の語句をそのまま書く。'))
    text = unit.text
    for left, right in PAIRS:
        opened: list[int] = []
        unmatched = None
        for index, char in enumerate(text):
            if char == left:
                opened.append(index)
            elif char == right:
                if opened:
                    opened.pop()
                elif unmatched is None:
                    unmatched = index
        if opened or unmatched is not None:
            where = opened[0] if opened else unmatched
            out.append(Finding(unit.line_at(where), '括弧の対応', f'「{left}」と「{right}」が対応していない。'))
    if unit.kind == 'para' and JP.search(text):
        tail = re.sub(r'[\s)）」』\]】□]+$', '', text)
        if tail and not re.search(r'[。．！？!?:：]$', tail):
            out.append(Finding(unit.line_at(len(text) - 1), '句点がない', '本文の文は「。」で終える。'))


def check_lists(units: list[Unit], out: list[Finding]) -> None:
    """同じリストの同じ深さの項目が、すべて文か、すべて語句かを確かめる。"""
    siblings: dict[tuple[int, int], list[Unit]] = {}
    for unit in units:
        if unit.kind == 'item':
            siblings.setdefault((unit.group, unit.indent), []).append(unit)
    for items in siblings.values():
        kinds = []
        for item in items:
            text = item.text.strip()
            if not JP.search(text) or re.search(r'[:：]$', text):
                continue  # 日本語を含まない項目と、下位の項目を導く項目は数えない
            ends = re.sub(r'[)）」』\]】□\s]+$', '', text)
            kinds.append((item, 'sentence' if re.search(r'[。．！？!?]$', ends) else 'phrase'))
        sentence = [i for i, k in kinds if k == 'sentence']
        phrase = [i for i, k in kinds if k == 'phrase']
        if sentence and phrase:
            minority = phrase if len(phrase) <= len(sentence) else sentence
            where = '、'.join(str(i.line_at(0)) for i in minority[:5])
            out.append(Finding(minority[0].line_at(0), '箇条書きの並列',
                               f'文の項目が {len(sentence)} 個、語句の項目が {len(phrase)} 個まじっている'
                               f'(少ない方は {where} 行目)。すべて文か、すべて語句にそろえ、粒度もそろえる。'))


def check_file(units: list[Unit], source: str, out: list[Finding]) -> None:
    prose = [u for u in units if u.kind in ('para', 'item', 'table')]
    # 句読点の種類の混在
    jp_marks = [(u, i) for u in prose for i, c in enumerate(u.text) if c in '、。']
    en_marks = [(u, i) for u in prose for i, c in enumerate(u.text) if c in '，．']
    if jp_marks and en_marks:
        minority = en_marks if len(en_marks) <= len(jp_marks) else jp_marks
        mark = '「，．」' if minority is en_marks else '「、。」'
        for unit, index in minority[:3]:
            out.append(Finding(unit.line_at(index), '句読点の混在', f'{mark}がまじっている。一つの文書では一種類にそろえる。'))
    # 文体の混在
    styles: list[tuple[Unit, int, str]] = []
    for unit in (u for u in units if u.kind == 'para'):
        for sentence, offset in sentences(unit):
            tail = sentence.strip()
            if DESUMASU.search(tail[-6:]):
                styles.append((unit, offset, 'desu'))
            elif DEARU.search(tail[-6:]):
                styles.append((unit, offset, 'dearu'))
    desu = [s for s in styles if s[2] == 'desu']
    dearu = [s for s in styles if s[2] == 'dearu']
    if desu and dearu and max(len(desu), len(dearu)) >= 3:
        minority = desu if len(desu) <= len(dearu) else dearu
        name = '「です・ます」' if minority is desu else '「だ・である」'
        for unit, offset, _ in minority[:3]:
            out.append(Finding(unit.line_at(offset), '文体の混在', f'{name}の文がまじっている。一つの文書では一つの文体にそろえる。'))
    # 文字の種類
    for number, raw in enumerate(source.split('\n'), 1):
        if re.search(r'[Ａ-Ｚａ-ｚ０-９]', raw):
            out.append(Finding(number, '全角英数字', '英数字は半角で書く。'))
        if re.search(r'[ｦ-ﾟ]', raw):
            out.append(Finding(number, '半角カナ', 'カタカナは全角で書く。'))
        if re.search(r'[​-‍﻿]|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]|[゙゚]', raw):
            out.append(Finding(number, '不可視の文字', 'ゼロ幅の文字、制御文字、分解された濁点を取り除く。'))


def is_diagram(lines: list[str]) -> bool:
    """罫線や矢印で描いた図か。ディレクトリの木と、矢印を1つ含むだけの例文は図とみなさない。"""
    boxes = {c for line in lines for c in BOX.findall(line)}
    arrows = [len(ARROW.findall(line)) for line in lines]
    if boxes and not (boxes <= TREE_ONLY and not any(arrows)):
        return True
    if any(ASCII_BOX.match(line) for line in lines):
        return True
    return any(n >= 2 for n in arrows) or sum(1 for n in arrows if n) >= 3


def check_fences(fences: list[Fence], out: list[Finding]) -> None:
    for fence in fences:
        if fence.lang in DIAGRAM_LANGS and is_diagram(fence.body):
            out.append(Finding(fence.line, 'ASCII の図', '図を Mermaid で書く(flowchart、sequenceDiagram、'
                                                          'classDiagram、stateDiagram-v2)。矢印には意味のラベルを付ける。'))


def lint(source: str) -> list[Finding]:
    units, fences = parse(source)
    out: list[Finding] = []
    previous_start: list[str] = []
    for unit in units:
        if unit.kind != 'para':
            previous_start.clear()
        check_unit(unit, out, previous_start)
    check_lists(units, out)
    check_file(units, source, out)
    check_fences(fences, out)
    unique = {(f.line, f.rule, f.message): f for f in out}
    return sorted(unique.values(), key=lambda f: (f.line, f.rule))


# ---- 実行 ----

def edited_lines(source: str, data: dict) -> set[int] | None:
    """フックの入力から、編集した範囲の行を求める。Write なら None(ファイル全体)。"""
    tool_input = data.get('tool_input') or {}
    if data.get('tool_name') == 'Write':
        return None
    lines: set[int] = set()
    for edit in tool_input.get('edits') or [tool_input]:
        new = edit.get('new_string') or ''
        if not new.strip():
            continue
        start = source.find(new)
        while start != -1:
            first = source.count('\n', 0, start) + 1
            lines.update(range(first, first + new.count('\n') + 1))
            start = source.find(new, start + 1)
    return lines


def run_hook() -> None:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    path = Path((data.get('tool_input') or {}).get('file_path', ''))
    if path.suffix.lower() not in ('.md', '.markdown') or not path.is_file() or SKIP_PATH.search(path.as_posix()):
        return
    source = path.read_text(encoding='utf-8', errors='replace')
    if 'ja-lint: off' in source or not JP.search(source):
        return
    scope = edited_lines(source, data)
    findings = [f for f in lint(source) if scope is None or f.line in scope]
    if not findings:
        return
    shown = '\n'.join(f'{path.name}:{f.line}: [{f.rule}] {f.message}' for f in findings[:12])
    rest = f'\nほか {len(findings) - 12} 件。' if len(findings) > 12 else ''
    context = (f'日本語の機械的な点検(ja_lint)で、編集した範囲に {len(findings)} 件の指摘がある。'
               f'規則は正規表現による近似なので、誤検出もありうる。\n{shown}{rest}')
    json.dump({'hookSpecificOutput': {'hookEventName': 'PostToolUse', 'additionalContext': context}},
              sys.stdout, ensure_ascii=False)


def main() -> None:
    if sys.argv[1:] == ['--hook']:
        run_hook()
        return
    if not sys.argv[1:] or sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        return
    total = 0
    for name in sys.argv[1:]:
        source = Path(name).read_text(encoding='utf-8', errors='replace')
        if 'ja-lint: off' in source:
            continue
        for finding in lint(source):
            print(f'{name}:{finding.line}: [{finding.rule}] {finding.message}')
            total += 1
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
