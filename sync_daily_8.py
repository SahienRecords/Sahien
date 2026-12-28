#!/usr/bin/env python3
"""Render both public Daily 8 views from the latest dated source record.

Run after adding a reviewed edition: python sync_daily_8.py
CI: python sync_daily_8.py --check
No network access; provenance and image rights still require editorial review.
"""
import argparse
from datetime import date, datetime, time, timedelta, timezone
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parent
WINDOW_FROM = date(2026, 12, 27)
CAPTURE_WINDOW = timedelta(hours=48)
MONTHS = ("January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December")


def label(day):
    return f"{MONTHS[day.month - 1]} {day.day}, {day.year}"


def utc_timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value):
        raise ValueError("Expected source-supported UTC timestamp (YYYY-MM-DDTHH:MM:SSZ)")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def selection_cutoff(record, day):
    end = utc_timestamp(record.get("selection_window_end_utc"))
    if end.astimezone(ZoneInfo("America/Los_Angeles")).date() != day:
        raise ValueError("Selection cutoff must be on the Pacific edition date")
    return end


def validate_recent_capture(photo, end):
    start = end - CAPTURE_WINDOW
    uploaded = utc_timestamp(photo["uploaded_utc"])
    if uploaded > end:
        raise ValueError("Photo upload occurs after the selection cutoff")
    try:
        zone = ZoneInfo(photo["capture_timezone"])
        captured_date = date.fromisoformat(photo["capture_date_as_reported"])
    except (KeyError, TypeError, ValueError, ZoneInfoNotFoundError) as exc:
        raise ValueError("Require a source-reported local capture date and documented IANA time zone") from exc
    if photo["capture_date_as_reported"] != captured_date.isoformat():
        raise ValueError("Capture date must use YYYY-MM-DD")
    if photo.get("captured_at_utc") is not None:
        captured = utc_timestamp(photo["captured_at_utc"])
        if captured.astimezone(zone).date() != captured_date:
            raise ValueError("Capture timestamp disagrees with its local capture date")
        if not start <= captured <= uploaded:
            raise ValueError("Capture timestamp must be in the 48-hour capture window and no later than upload")
    else:
        # Date-only evidence bounds capture between local midnight and upload.
        # Admit only when that entire possible interval is inside the selection window.
        earliest = datetime.combine(captured_date, time.min, tzinfo=zone).astimezone(timezone.utc)
        if not start <= earliest <= uploaded:
            raise ValueError("Date-only evidence cannot establish capture within the 48-hour window")


def reviewed_record(record, day):
    if record.get("edition") != day.isoformat():
        raise ValueError("Edition must match the dated source filename")
    end = selection_cutoff(record, day) if day >= WINDOW_FROM else None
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
        utc_timestamp(photo["uploaded_utc"])
        if end is not None:
            validate_recent_capture(photo, end)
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
    upload = utc_timestamp(p["uploaded_utc"])
    capture = escape(p["capture_date_as_reported"]) + " (source-reported)"
    if "capture_timezone" in p:
        capture = escape(p["capture_date_as_reported"]) + " local · " + escape(p["capture_timezone"])
        if p.get("captured_at_utc"):
            capture += " · " + escape(p["captured_at_utc"]) + " (source-reported capture time)"
        else:
            capture += " (source-reported date only)"
    return (f'<figure class="glimpse">{image_link(p)}<figcaption>'
            f'<h2>{escape(p["place"])}</h2><p>{escape(p["title"])}</p>'
            f'<p class="small">Upload: <time datetime="{escape(p["uploaded_utc"], quote=True)}">'
            f'{upload:%Y-%m-%d · %H:%M:%S} UTC</time> · Taken '
            f'{capture}</p>'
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
    record = json.loads(latest.read_text(encoding="utf-8"))
    photos = reviewed_record(record, day)
    old = day < WINDOW_FROM
    if not old and len(records) > 1:
        previous_photos = json.loads(records[-2].read_text(encoding="utf-8"))["photos"]
        if {p["source"] for p in photos} & {p["source"] for p in previous_photos}:
            raise ValueError("New Daily 8 must not reuse photographs from the preceding edition")
    edition = f"Edition: {label(day)}"
    if old:
        edition += " · Historical upload-based selection"
    intro = ("Eight moments from different parts of Earth. This earlier edition was selected by upload date."
             if old else "Eight new photographs from around Earth, captured within a rolling 48-hour window.")
    note = ("Historical photographs may have been taken earlier than the edition date."
            if old else "Capture dates are source-reported; time zones account for local dates. Date-only sources are not exact timestamps.")
    if not old:
        end = selection_cutoff(record, day)
        note += f" Capture window: {(end - CAPTURE_WINDOW):%Y-%m-%d %H:%M UTC} through {end:%Y-%m-%d %H:%M UTC}."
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
