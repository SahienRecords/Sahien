"""Read-only deployment checks for the default branch. Run from repository root."""
from datetime import datetime, timedelta, timezone
from html import escape
import json
from pathlib import Path
import re
import subprocess
from time import sleep
from xml.etree import ElementTree

ROOT = 'https://sahien.org/'
DOCS = Path('docs')


def fetch(url):
    return subprocess.check_output([
        'curl', '-fsS', '--proto', '=https', '--max-time', '15', '--retry', '1',
        '--user-agent', 'SahienMaintenance/1.0 (+https://sahien.org/)', url])


def check(path, body, photos):
    if path in ('robots.txt', 'sitemap.xml', 'live-windows.js', 'live-windows.json'):
        if body.strip() != (DOCS / path).read_bytes().strip():
            raise ValueError('deployment differs from checkout')
    if path.endswith('.html') or not path:
        page = body.decode()
        if '<html' not in page.lower():
            raise ValueError('missing HTML')
        excluded = 'noindex' in page.lower()
        if excluded != (path == 'unrecorded.html'):
            raise ValueError('unexpected indexing directive')
        if path in ('', 'daily-8.html'):
            for photo in photos:
                if 'src="' + escape(photo['thumbnail']) + '"' not in page:
                    raise ValueError('Daily 8 photograph missing or different')


def main():
    latest = max(DOCS.glob('daily-8/????-??-??.json'))
    record = json.loads(latest.read_text())
    cutoff = datetime.fromisoformat(record['selection_window_end_utc'])
    errors = 0
    if datetime.now(timezone.utc) - cutoff > timedelta(hours=48):
        print('Daily 8 selection is over 48 hours old. Review the dated edition.')
        errors += 1
    paths = {'robots.txt', 'sitemap.xml', 'live-windows.js', 'live-windows.json',
             'unrecorded.html'}
    for loc in ElementTree.parse(DOCS / 'sitemap.xml').iterfind('.//{*}loc'):
        if not loc.text.startswith(ROOT):
            raise ValueError('Unexpected sitemap origin')
        paths.add(loc.text[len(ROOT):])
    for path in sorted(paths):
        try:
            body = fetch(ROOT + path)
            if not body:
                raise ValueError('empty response')
            check(path, body, record['photos'])
        except (ValueError, subprocess.CalledProcessError) as error:
            print(path or '/', error)
            errors += 1
    print(f'{len(paths)} deployment targets checked. {errors} findings.')
    for i, photo in enumerate(record['photos'], 1):
        if not re.fullmatch(r'https://(?:thumb|upload)\.wikimedia\.org/[^\s]+', photo['thumbnail']):
            print(f'::warning::Review thumbnail host for photograph {i}')
            continue
        sleep(2)
        try:
            data = fetch(photo['thumbnail'])
            if not data.startswith((b'\xff\xd8', b'\x89PNG', b'RIFF', b'GIF')):
                raise ValueError('unknown image format')
        except (ValueError, subprocess.CalledProcessError):
            print(f'::warning::Review photograph {i} manually before any replacement')
    return int(bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())
