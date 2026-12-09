#!/usr/bin/env python3
"""Local pre-publication check. Run before committing or opening a pull request.

Usage: python privacy_preflight.py [--private-terms /path/outside/repo]
The optional UTF-8 file contains one private identifier per line. Never stage it.
This check is advisory and cannot inspect images, remote history, or cached views.
"""
import argparse
import re
import subprocess
from pathlib import Path


def git(*args):
    return subprocess.check_output(['git', *args], stderr=subprocess.DEVNULL)


def allowed(address):
    address = address.lower()
    return address.endswith('@users.noreply.github.com') or address == 'records@sahien.org'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--private-terms', type=Path)
    args = parser.parse_args()
    terms = []
    if args.private_terms:
        path = args.private_terms.resolve()
        root = Path(git('rev-parse', '--show-toplevel').decode().strip()).resolve()
        if path == root or root in path.parents:
            parser.error('Keep the private terms file outside the repository.')
        terms = [line.strip().casefold() for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    issues = 0
    for role in ('AUTHOR', 'COMMITTER'):
        identity = git('var', 'GIT_' + role + '_IDENT').decode()
        match = re.search(r'<([^>]+)>', identity)
        if not match or not allowed(match.group(1)) or any(t in identity.casefold() for t in terms):
            print(f'REVIEW: {role.lower()} identity is not approved.')
            issues += 1
    paths = git('diff', '--cached', '--name-only', '--diff-filter=ACMR', '-z').split(b'\0')
    for raw in filter(None, paths):
        path = raw.decode('utf-8', errors='surrogateescape')
        data = git('show', ':' + path)
        if b'\0' in data:
            print('MANUAL REVIEW: staged binary; inspect metadata and content privately.')
            issues += 1
            continue
        try:
            content = data.decode('utf-8')
        except UnicodeDecodeError:
            print('MANUAL REVIEW: non-UTF-8 staged file.')
            issues += 1
            continue
        emails = re.findall(r'[\w.+%-]+@[\w.-]+\.[A-Za-z]{2,}', content)
        if any(not allowed(e) for e in emails) or any(t in (path + '\n' + content).casefold() for t in terms):
            print('REVIEW: a staged file contains a possible identifier or non-project email.')
            issues += 1
    print('Review required.' if issues else 'Automated check passed; manual privacy review remains necessary.')
    return int(bool(issues))


if __name__ == '__main__':
    raise SystemExit(main())
