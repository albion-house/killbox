#!/usr/bin/env python3
"""Verify Killbox's static Pages entry points and literal local asset paths."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urljoin, urlsplit

BASE = 'https://albion-house.github.io/killbox/'
ENTRY_POINTS = ('index.html', 'killbox.html')
# Killbox uses literal image paths in both HTML and the inline game script.
# Dynamically assembled names and remote URLs still need browser smoke tests.
ASSET_RE = re.compile(r'(?<![\w/])assets/[\w./-]+\.(?:png|jpe?g|svg|webp|gif)(?![\w.])', re.IGNORECASE)


class ReferenceParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.references = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.references.update(attrs[key] for key in ('href', 'src', 'poster') if attrs.get(key))
        if tag == 'meta' and attrs.get('http-equiv', '').lower() == 'refresh':
            match = re.search(r'\burl\s*=\s*(.+)', attrs.get('content', ''), re.IGNORECASE)
            if match:
                self.references.add(match[1].strip().strip("\"'"))

    handle_startendtag = handle_starttag


def check_site(root):
    root = root.resolve()
    failures = []
    checked = set()
    for entry in ENTRY_POINTS:
        page = root / entry
        if not page.is_file():
            failures.append(f'Missing entry point: {entry}')
            continue
        markup = page.read_text(encoding='utf-8')
        parser = ReferenceParser()
        parser.feed(markup)
        refs = parser.references | set(ASSET_RE.findall(markup))
        for ref in sorted(refs):
            url = urlsplit(urljoin(BASE + entry, ref))
            if url.scheme not in ('http', 'https') or url.hostname != 'albion-house.github.io':
                continue
            if not url.path.startswith('/killbox/'):
                # Explicit links outside the app are navigation, not deployment assets.
                if urlsplit(ref).scheme or ref.startswith('//'):
                    continue
                failures.append(f'{entry}: local path leaves /killbox/: {ref}')
                continue
            relative = unquote(url.path.removeprefix('/killbox/'))
            target = root / relative
            if target.is_dir():
                target /= 'index.html'
            if not target.resolve().is_relative_to(root):
                failures.append(f'{entry}: local path escapes deployment root: {ref}')
            elif not target.is_file():
                failures.append(f'{entry}: missing local file: {relative}')
            else:
                checked.add(target.relative_to(root).as_posix())
    return checked, failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, nargs='?', default=Path(__file__).resolve().parents[1] / 'src')
    args = parser.parse_args()
    checked, failures = check_site(args.root)
    if failures:
        print('\n'.join(failures), file=sys.stderr)
        return 1
    print(f'Killbox Pages validation passed: {len(ENTRY_POINTS)} entry pages, {len(checked)} local referenced files')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
