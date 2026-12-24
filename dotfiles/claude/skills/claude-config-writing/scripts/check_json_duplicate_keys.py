#!/usr/bin/env python3
'''
Purpose: find duplicated keys in JSON files such as settings.json.
Python's json module and JavaScript's JSON.parse keep only the last value
of a duplicated key without any error, so a whole block of hooks can
silently disappear. This script makes that mistake visible.

Usage: check_json_duplicate_keys.py <json file> [<json file> ...]
Exit code: 0 when every file is valid JSON without duplicated keys, 1 otherwise.
'''
import json
import sys
from pathlib import Path


def _reject_duplicated_keys(json_key_value_pairs: list[tuple[str, object]]) -> dict[str, object]:
    '''
    Purpose: passed to json as object_pairs_hook, so that every JSON object
    is checked for keys written twice, instead of keeping only the last value.

    Raises ValueError that names the duplicated keys.
    '''
    seen_json_keys: set[str] = set()
    duplicated_json_keys: list[str] = []
    for json_key, _json_value in json_key_value_pairs:
        if json_key in seen_json_keys:
            duplicated_json_keys.append(json_key)
        seen_json_keys.add(json_key)
    if duplicated_json_keys:
        raise ValueError(f"duplicated keys: {', '.join(duplicated_json_keys)}")
    return dict(json_key_value_pairs)


def main() -> int:
    '''
    Purpose: check every JSON file given on the command line, and report
    through the exit code whether all of them can be used safely.

    Returns 0 when every file is valid JSON without duplicated keys, 1 otherwise.
    '''
    checked_json_paths: list[Path] = [Path(json_path_arg) for json_path_arg in sys.argv[1:]]
    if not checked_json_paths:
        print("usage: check_json_duplicate_keys.py <json file> [<json file> ...]")
        return 1

    all_files_are_valid: bool = True
    for checked_json_path in checked_json_paths:
        try:
            json_text: str = checked_json_path.read_text(encoding="utf-8")
            json.loads(json_text, object_pairs_hook=_reject_duplicated_keys)
        except (OSError, ValueError) as error:
            # json.JSONDecodeError is a subclass of ValueError.
            print(f"[NG] {checked_json_path}: {error}")
            all_files_are_valid = False
            continue
        print(f"[OK] {checked_json_path}")

    if all_files_are_valid:
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
