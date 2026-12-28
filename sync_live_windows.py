#!/usr/bin/env python3
"""Generate source links and the approved rotation pool from the public registry."""
import argparse
import html
import json
from pathlib import Path
import re
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DOCS = ROOT / 'docs'
REGISTRY = DOCS / 'live-windows.json'
PAGE = DOCS / 'video-library.html'
START = '<!-- live-windows:start -->'
END = '<!-- live-windows:end -->'

def render(data):
    e = lambda value: html.escape(value, quote=True)
    assert data['rotation_hours'] == 12
    assert data['featured']
    def valid_https(url):
        return urlparse(url).scheme == 'https' and bool(urlparse(url).netloc)
    names = set()
    for item in data['featured']:
        assert re.fullmatch(r'[A-Za-z0-9_-]{11}', item['video_id'])
        assert valid_https(item['source'])
        assert item['video_id'] not in names
        names.add(item['video_id'])
        if 'photo' in item:
            assert item['photo'].startswith('assets/live-windows/') and (DOCS/item['photo']).is_file()
    first = data['featured'][0]
    output = [START, '<section class="live-windows" id="live-streams" aria-labelledby="live-heading">',
        '<h2 id="live-heading">A window into the world</h2>',
        '<p>Somewhere, life is unfolding right now. The featured live camera changes every 12 hours.</p>',
        '<article class="live-feature">',
        '<div class="live-feature-copy"><p class="small">Featured live camera</p>',
        f'<h3 id="live-name">{e(first["name"])}</h3><p id="live-location">{e(first["location"])}</p>',
        f'<p class="small" id="live-provider">Source: {e(first["provider"])}</p>',
        '<div id="live-player" class="live-player" hidden></div>',
        '<div class="live-actions"><button id="live-watch" type="button" hidden>Play live stream <span aria-hidden="true">▶</span></button>',
        '<button id="live-close" type="button" hidden>Close player</button>',
        '<button id="live-next" type="button" hidden>Try another camera</button>',
        f'<a id="live-source" href="{e(first["source"])}" rel="noreferrer">Open original camera source ↗</a></div>',
        '<p id="live-status" class="small" aria-live="polite">Broadcasts may pause or go offline. If the player does not work, try another camera or open the original source.</p>',
        '<p class="small">Playing connects to YouTube under its own privacy terms. Audio starts muted.</p></div></article>',
        '<h2 class="live-directory-title">More live windows</h2>',
        '<p class="small">Choose a place to visit its external camera source. Some cameras operate seasonally or intermittently. Photographs below show places, not live footage.</p>',
        '<div class="live-regions">']
    links = set()
    for i, region in enumerate(data['regions']):
        output.append(f'<section class="live-region" aria-labelledby="live-region-{i}"><h3 id="live-region-{i}">{e(region["name"])}</h3>')
        if region['photos']:
            output.append('<div class="live-photos">')
            for p in region['photos']:
                assert p['file'].startswith('assets/live-windows/') and (DOCS/p['file']).is_file()
                assert valid_https(p['source']) and valid_https(p['license_url'])
                output.append(f'<figure><img src="{e(p["file"])}" alt="{e(p["title"])}" loading="lazy" decoding="async"><figcaption>{e(p["title"])} · <a href="{e(p["source"])}" rel="noreferrer">{e(p["author"])}</a> · <a href="{e(p["license_url"])}" rel="noreferrer">{e(p["license"])}</a> · Resized preview</figcaption></figure>')
            output.append('</div>')
        output.append('<ul class="live-links">')
        for item in region['links']:
            assert valid_https(item['url']) and item['url'] not in links
            links.add(item['url'])
            output.append(f'<li><a href="{e(item["url"])}" rel="noreferrer"><strong>{e(item["name"])}</strong><span>{e(item["location"])}</span><span class="live-arrow" aria-hidden="true">↗</span></a></li>')
        output.append('</ul></section>')
    output.extend(['</div></section>', '<script type="application/json" id="live-featured-data">'+json.dumps(data['featured'], ensure_ascii=False).replace('<','\\u003c')+'</script>', END])
    return '\n'.join(output)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    page = PAGE.read_text()
    assert page.count(START) == page.count(END) == 1
    new = re.sub(re.escape(START)+r'.*?'+re.escape(END), lambda _: render(json.loads(REGISTRY.read_text())),page,flags=re.S)
    if args.check:
        if new != page:
            raise SystemExit('Live window generated section differs: run python sync_live_windows.py')
    else:
        PAGE.write_text(new)
if __name__ == '__main__':
    main()
