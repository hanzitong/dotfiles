#!/usr/bin/env python3
'''
Purpose: check the YAML frontmatter of skills (SKILL.md), subagents
(agents/*.md) and path-scoped rules (rules/*.md) before Claude Code reads them.
Claude Code ignores frontmatter that is not valid YAML without any error,
so a broken skill description or a broken `paths:` list goes unnoticed.

Requires PyYAML (`import yaml`).
Usage: check_frontmatter.py <markdown file> [<markdown file> ...]
Exit code: 0 when every file passes, 1 otherwise.
'''
import re
import sys
from pathlib import Path

import yaml

# Limits from Anthropic's "Skill authoring best practices" page.
_SKILL_NAME_MAX_CHARS: int = 64
_SKILL_DESCRIPTION_MAX_CHARS: int = 1024
_SKILL_NAME_PATTERN: re.Pattern[str] = re.compile(r'^[a-z0-9-]+$')
_XML_TAG_PATTERN: re.Pattern[str] = re.compile(r'<[A-Za-z/][^>]*>')


def _read_frontmatter_text(markdown_text: str) -> str:
    '''
    Purpose: cut out the frontmatter block, because Claude Code only treats
    the text between the first two `---` lines as frontmatter, and only when
    the first line of the file is `---`.

    Raises ValueError when the file has no frontmatter block.
    '''
    markdown_lines: list[str] = markdown_text.split('\n')
    if not markdown_lines or markdown_lines[0].strip() != '---':
        raise ValueError('the first line is not `---`')
    for line_index in range(1, len(markdown_lines)):
        if markdown_lines[line_index].strip() == '---':
            return '\n'.join(markdown_lines[1:line_index])
    raise ValueError('the closing `---` line is missing')


def _find_problems_in_frontmatter(markdown_path: Path, frontmatter: dict[str, object]) -> list[str]:
    '''
    Purpose: find the mistakes that make Claude Code or claude.ai skip or
    misuse a skill or subagent, such as a missing description or a name
    with characters that are not allowed.

    Returns the problems as messages; an empty list means no problem was found.
    '''
    found_problems: list[str] = []
    is_skill_file: bool = markdown_path.name == 'SKILL.md'
    is_agent_file: bool = markdown_path.parent.name == 'agents'
    if not (is_skill_file or is_agent_file):
        # A rule file: Claude Code reads only `paths`.
        if 'paths' not in frontmatter:
            found_problems.append('a rule has frontmatter but no `paths` (only `paths` is read)')
        return found_problems

    frontmatter_name: object = frontmatter.get('name')
    frontmatter_description: object = frontmatter.get('description')
    if not isinstance(frontmatter_description, str) or not frontmatter_description.strip():
        found_problems.append('`description` is missing or empty')
    elif _XML_TAG_PATTERN.search(frontmatter_description):
        found_problems.append('`description` contains an XML tag')

    if is_agent_file:
        if not isinstance(frontmatter_name, str) or not frontmatter_name.strip():
            found_problems.append('`name` is missing (a subagent without `name` is skipped)')
        return found_problems

    if frontmatter_name is not None:
        if not isinstance(frontmatter_name, str) or not _SKILL_NAME_PATTERN.match(frontmatter_name):
            found_problems.append('`name` must use only lowercase letters, digits and hyphens')
        elif len(frontmatter_name) > _SKILL_NAME_MAX_CHARS:
            found_problems.append(f'`name` is longer than {_SKILL_NAME_MAX_CHARS} characters')
    if isinstance(frontmatter_description, str) and len(frontmatter_description) > _SKILL_DESCRIPTION_MAX_CHARS:
        found_problems.append(
            f'`description` has {len(frontmatter_description)} characters '
            f'(limit: {_SKILL_DESCRIPTION_MAX_CHARS})')
    return found_problems


def main() -> int:
    '''
    Purpose: check every markdown file given on the command line, and report
    through the exit code whether all of them can be loaded as intended.

    Returns 0 when every file passes, 1 otherwise.
    '''
    checked_markdown_paths: list[Path] = [Path(path_arg) for path_arg in sys.argv[1:]]
    if not checked_markdown_paths:
        print('usage: check_frontmatter.py <markdown file> [<markdown file> ...]')
        return 1

    all_files_pass: bool = True
    for checked_markdown_path in checked_markdown_paths:
        try:
            markdown_text: str = checked_markdown_path.read_text(encoding='utf-8')
            frontmatter_text: str = _read_frontmatter_text(markdown_text)
            parsed_frontmatter: object = yaml.safe_load(frontmatter_text)
        except (OSError, ValueError, yaml.YAMLError) as error:
            print(f'[NG] {checked_markdown_path}: {error}')
            all_files_pass = False
            continue
        if not isinstance(parsed_frontmatter, dict):
            print(f'[NG] {checked_markdown_path}: the frontmatter is not a YAML mapping')
            all_files_pass = False
            continue
        found_problems: list[str] = _find_problems_in_frontmatter(checked_markdown_path, parsed_frontmatter)
        if found_problems:
            print(f'[NG] {checked_markdown_path}: {"; ".join(found_problems)}')
            all_files_pass = False
            continue
        print(f'[OK] {checked_markdown_path}')

    if all_files_pass:
        return 0
    return 1


if __name__ == '__main__':
    sys.exit(main())
