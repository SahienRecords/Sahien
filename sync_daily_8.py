#!/usr/bin/env python3
"""Render both public Daily 8 views from the latest dated source record.

Run after adding a reviewed edition: python sync_daily_8.py
CI: python sync_daily_8.py --check
No network access; provenance and image rights still require editorial review.
"""
import argparse
from datetime import date, datetime
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
SAME_DAY_FROM = date(2026, 12, 27)
MONTHS = ("January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December")


def label(day):
    return f"{MONTHS[day.month - 1]} {day.day}, {day.year}"


def reviewed_record(record, day):
    if record.get("edition") != day.isoformat():
        raise ValueError("Edition must match the dated source filename")
    photos = record.get("photos", [])
    if len(photos) != 8:
        raise ValueError("Daily 8 must contain exactly eight photographs")
    required = ("place", "title", "source", "thumbnail", "creator", "license",
                "license_url", "uploaded_utc", "capture_date_as_reported", "description")
    for photo in photos:
        for key in required:
            if not isinstance(photo.get(key), str) or not photo[key].strip():
                raise ValueError(f"Missing or empty photo field: {key}")
        for key in ("source", "thumbnail", "license_url"):
            url = urlsplit(photo[key])
            if url.scheme != "https" or not url.hostname or url.username or url.password:
                raise ValueError(f"Invalid HTTPS photo reference: {key}")
        datetime.strptime(photo["uploaded_utc"], "%Y-%m-%dT%H:%M:%SZ")
        if day >= SAME_DAY_FROM and photo["capture_date_as_reported"] != day.isoformat():
            raise ValueError("New Daily 8 photographs must have a matching source-reported capture date")
    if len({p["source"] for p in photos}) != 8 or len({p["thumbnail"] for p in photos}) != 8:
        raise ValueError("Daily 8 cannot repeat a photo")
    if len({p["place"] for p in photos}) != 8:
        raise ValueError("Daily 8 must feature eight distinct places")
    return photos


def a(url, text):
    return f'<a href="{escape(url, quote=True)}" rel="noreferrer">{escape(text)}</a>'


def image_link(p):
    return (f'<a href="{escape(p["source"], quote=True)}" rel="noreferrer">'
            f'<img src="{escape(p["thumbnail"], quote=True)}" '
            f'alt="{escape(p["description"], quote=True)}" loading="lazy" decoding="async" '
            'referrerpolicy="no-referrer"></a>')


def credits(p):
    creator = p["creator"]
    if urlsplit(p["source"]).hostname == "commons.wikimedia.org":
        creator += " / Wikimedia Commons"
    return a(p["source"], creator) + " · " + a(p["license_url"], p["license"])


def home_card(p):
    return (f'<figure class="daily-peek-card">{image_link(p)}<figcaption>'
            f'<strong>{escape(p["place"])}</strong><span class="daily-peek-subject">'
            f'{escape(p["title"])}</span><small>{credits(p)}</small></figcaption></figure>')


def gallery_card(p):
    upload = datetime.strptime(p["uploaded_utc"], "%Y-%m-%dT%H:%M:%SZ")
    return (f'<figure class="glimpse">{image_link(p)}<figcaption>'
            f'<h2>{escape(p["place"])}</h2><p>{escape(p["title"])}</p>'
            f'<p class="small">Upload: <time datetime="{escape(p["uploaded_utc"], quote=True)}">'
            f'{upload:%Y-%m-%d · %H:%M:%S} UTC</time> · Taken '
            f'{escape(p["capture_date_as_reported"])} (source-reported)</p>'
            f'<p class="small">{credits(p)}</p></figcaption></figure>')


def replace_section(text, name, body):
    start = f"<!-- daily-8:{name}:start -->"
    end = f"<!-- daily-8:{name}:end -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"Expected exactly one {name} generated section")
    before, rest = text.split(start, 1)
    _, after = rest.split(end, 1)
    return before + start + body + end + after


def render(docs):
    records = sorted(p for p in (docs / "daily-8").glob("*.json")
                     if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.stem))
    if not records:
        raise ValueError("No dated Daily 8 records")
    latest = records[-1]
    day = date.fromisoformat(latest.stem)
    photos = reviewed_record(json.loads(latest.read_text(encoding="utf-8")), day)
    old = day < SAME_DAY_FROM
    edition = f"Edition: {label(day)}"
    if old:
        edition += " · Historical upload-based selection"
    intro = ("Eight moments from different parts of Earth. This earlier edition was selected by upload date."
             if old else "Eight photographs taken on the same local calendar date, around Earth.")
    note = ("Historical photographs may have been taken earlier than the edition date."
            if old else "Capture dates are reported by the original sources; times and simultaneity are not independently verified.")
    homepage = (f'\n  <p class="daily-peek-intro">{escape(intro)}</p>'
                f'\n  <p class="daily-peek-edition" id="daily-peek-edition">{escape(edition)}</p>'
                '\n  <div class="daily-peek-grid" id="daily-peek-grid">\n'
                + "\n".join(home_card(p) for p in photos)
                + '\n  </div>\n  <p class="daily-peek-note">'
                + escape(note) + ' Photographs are not live views. Capture dates, upload times and sources are in '
                '<a href="daily-8.html">the full gallery</a>.</p>\n')
    header = (f'<h1>Our Daily 8</h1><p>{escape(intro)}</p>'
              f'<p class="edition">{escape(edition)} · Upload times in UTC</p>'
              f'<p class="small">{escape(note)} These are not live views.</p>')
    links = [f'<a href="daily-8/{latest.name}">This edition’s dated source record</a>']
    for path in reversed(records[-3:-1]):
        links.append(f'<a href="daily-8/{path.name}">{label(date.fromisoformat(path.stem))} source record</a>')
    links.append('<a href="https://github.com/SahienRecords/Sahien/tree/main/docs/daily-8" rel="noreferrer">All dated source records</a>')
    links.append('<a href="https://tally.so/r/gbAA5N" rel="noreferrer">Request correction or removal</a>')
    home_path, gallery_path = docs / "index.html", docs / "daily-8.html"
    home_html = replace_section(home_path.read_text(encoding="utf-8"), "home", homepage)
    gallery_html = replace_section(gallery_path.read_text(encoding="utf-8"), "header", header)
    gallery_html = replace_section(gallery_html, "gallery", "".join(gallery_card(p) for p in photos))
    gallery_html = replace_section(gallery_html, "sources", " · ".join(links))
    return {home_path: home_html, gallery_path: gallery_html}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if either view differs from the source record")
    args = parser.parse_args()
    rendered = render(ROOT / "docs")
    stale = [path for path, value in rendered.items() if path.read_text(encoding="utf-8") != value]
    if args.check:
        if stale:
            raise SystemExit("Daily 8 views out of sync: " + ", ".join(p.name for p in stale))
    else:
        for path in stale:
            path.write_text(rendered[path], encoding="utf-8")
    print("Daily 8: both views match the latest dated source record.")


if __name__ == "__main__":
    main()
