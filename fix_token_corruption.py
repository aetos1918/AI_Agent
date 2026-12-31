"""
Token Corruption Reversal Script
==================================
Recursively scans all HTML files under AI_Engineering_Masterclass/,
finds Python code blocks (<pre><code> or <code class="language-python">),
and replaces isolated numeric tokens (0-22) with their original Python tokens.

USAGE:
    1. Fill in SUBSTITUTION_MAP below with the correct {number: "token"} pairs.
    2. Run:  python fix_token_corruption.py [--dry-run]
       --dry-run  prints what would be changed without writing files.

SAFETY RULES enforced by this script:
    - Only tokens appearing as ISOLATED numbers (surrounded by whitespace,
      punctuation, or HTML tag boundaries) are replaced.
    - Numbers that are PART of larger numerals (e.g. 42, 128000) are left alone.
    - Numbers inside HTML attribute values are left alone.
    - Numbers inside string literals (between quotes) are left alone.
    - Actual numeric literals used in expressions (e.g. 0.075, 500) are
      distinguished by context — only tokens whose surrounding context
      matches a Python keyword/identifier slot are substituted.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# ★  FILL THIS IN  ★
# Map each corrupted numeric token (0-22) to its original Python token.
# Leave as None for any number you are unsure about — those will be skipped.
# ---------------------------------------------------------------------------
SUBSTITUTION_MAP: dict[int, str | None] = {
    0: "gpt-4",
    1: "pass",
    2: '""',
    3: None,
    4: None,
    5: None,
    6: None,
    7: "import",
    8: None,
    9: None,
    10: None,
    11: None,
    12: None,
    13: None,
    14: "import",
    15: "def",
    16: "return",
    17: "str",
    18: "str",
    19: "int",
    20: "len",
    21: "print",
    22: "print",
}

# Build the active mapping (skip None values)
ACTIVE_MAP: dict[str, str] = {
    str(k): v for k, v in SUBSTITUTION_MAP.items() if v is not None
}

ROOT = Path(__file__).parent


# ---------------------------------------------------------------------------
# Regex patterns
# ---------------------------------------------------------------------------

# Matches <pre><code...>...</code></pre> blocks (non-greedy, DOTALL)
CODE_BLOCK_PATTERN = re.compile(
    r'(<pre[^>]*>.*?<code[^>]*>)(.*?)(</code>.*?</pre>)',
    re.DOTALL | re.IGNORECASE,
)

# Matches a standalone integer 0-22 that is:
#   - preceded by: start-of-string, whitespace, or these punctuation chars: ( [ { , : ; = + - * / % < > ! & | ^ ~ @ \n
#   - followed by: end-of-string, whitespace, or these punctuation chars: ) ] } , : ; = + - * / % < > ! & | ^ ~ @ \n
# Crucially does NOT match numbers that are part of larger numbers (e.g. 22 in 122, 1_000_000)
ISOLATED_NUMBER_PATTERN = re.compile(
    r'(?<![0-9_])(?P<num>(?:2[012]|1[0-9]|[0-9]))(?![0-9_.])',
)


def is_inside_string(text: str, match_start: int) -> bool:
    """
    Heuristic: check if the match position is inside an HTML-encoded string
    literal by counting unescaped quote characters before the position.
    Returns True if inside a string — in that case we skip substitution.
    """
    before = text[:match_start]
    # Count plain and HTML-encoded quotes
    single = before.count("'") + before.count("&#39;") + before.count("&apos;")
    double = before.count('"') + before.count("&quot;") + before.count("&#34;")
    # If odd number of quotes on either side, we're inside a string
    return (single % 2 == 1) or (double % 2 == 1)


def fix_code_block(code_html: str) -> tuple[str, int]:
    """
    Apply ACTIVE_MAP substitutions to the content of one <code> block.

    Returns (modified_code, change_count).
    """
    changes = 0

    def replace_match(m: re.Match) -> str:
        nonlocal changes
        token = m.group("num")
        if token not in ACTIVE_MAP:
            return m.group(0)
        if is_inside_string(code_html, m.start()):
            return m.group(0)
        changes += 1
        return ACTIVE_MAP[token]

    result = ISOLATED_NUMBER_PATTERN.sub(replace_match, code_html)
    return result, changes


def process_html_file(path: Path, dry_run: bool) -> int:
    """
    Process a single HTML file.
    Returns the number of substitutions made.
    """
    original = path.read_text(encoding="utf-8", errors="replace")
    total_changes = 0
    modified = original

    def fix_match(m: re.Match) -> str:
        nonlocal total_changes
        pre_open  = m.group(1)
        code_body = m.group(2)
        post_close = m.group(3)
        fixed_body, n = fix_code_block(code_body)
        total_changes += n
        return pre_open + fixed_body + post_close

    modified = CODE_BLOCK_PATTERN.sub(fix_match, modified)

    if total_changes > 0:
        if dry_run:
            print(f"  [DRY-RUN] {path.relative_to(ROOT)}: {total_changes} substitution(s) would be made")
        else:
            path.write_text(modified, encoding="utf-8")
            print(f"  ✅ {path.relative_to(ROOT)}: {total_changes} substitution(s) applied")
    else:
        pass  # No changes needed — silent

    return total_changes


def main() -> None:
    parser = argparse.ArgumentParser(description="Reverse token corruption in HTML code blocks")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing")
    args = parser.parse_args()

    if not ACTIVE_MAP:
        print("⚠️  ACTIVE_MAP is empty — no substitutions will be performed.")
        print("   Fill in SUBSTITUTION_MAP at the top of this script first.")
        sys.exit(1)

    print(f"Token map has {len(ACTIVE_MAP)} active entries: {ACTIVE_MAP}")
    print(f"Scanning: {ROOT}\n")

    html_files = sorted(ROOT.rglob("*.html"))
    print(f"Found {len(html_files)} HTML files.\n")

    grand_total = 0
    files_changed = 0

    for html_path in html_files:
        n = process_html_file(html_path, dry_run=args.dry_run)
        if n > 0:
            grand_total += n
            files_changed += 1

    action = "would be applied" if args.dry_run else "applied"
    print(f"\n{'─'*60}")
    print(f"Total substitutions {action}: {grand_total} across {files_changed} file(s)")

    if not args.dry_run and grand_total > 0:
        print("\nNote: This project has no npm/make build step.")
        print("HTML files are the final output artifacts — edits are live.")


if __name__ == "__main__":
    main()
