# Sahien maintenance log

## 2026-12-29 UTC · baseline 532feb2

Reviewed 198 tracked files by inventory, workflow definitions, generation paths and deployment. The latest 15 test runs and 15 Pages deployments succeeded, as did the latest MCP and preview runs. No repository cron existed. Tests run on pushes and pull requests. MCP smoke checks run on selected pushes or dispatch. The manually dispatchable preview builder runs on changes to its workflow and can commit images. Pages handles deployment. Render specifies a free Python 3.12.12 MCP service with /health. Its running state was not verified.

All 43 sitemap locations and five additional deployment targets responded. Local regression checks covered navigation, fragments, image alt attributes and intentional exclusions. Chromium showed no horizontal overflow on 25 local pages at 360 and 1280 CSS pixels with external requests blocked. This leaves keyboard, screen reader, actual device and performance testing open. The homepage HTML alone exceeded 400 KB. Live email obfuscation changes markup, so avoid byte comparisons on HTML.

Both Daily 8 views matched the December 28 record. Five thumbnails and corresponding source pages responded initially. Three pairs returned HTTP 429. Capture validation passed, independent rights review remains open. The camera script rotates three candidates every 12 hours and preserves active playback. Of 49 directory entries, 41 returned 403 and one failed to connect. YouTube metadata requests were blocked. These results do not establish outages or permission to embed. No content replaced.

## Changes and recurring procedure

Extended Sahien tests with daily 10:37 UTC and manual runs, read-only permissions and generated-file checks. Run python site_health.py from a matching checkout with Python 3.12 and curl. Deployment failures and selection cutoffs older than 48 hours fail the job. This staleness alarm is separate from the 48-hour capture rule. External image issues produce warnings. Review Actions logs and record confirmed incidents here with UTC date, revision, evidence, repair, tests and remaining risk. Never auto-publish replacements. Revert the maintenance commit to roll back, reconciling later file inventory changes first.

## Priorities

1. Confirm manual and scheduled runs on main and keep existing daily oversight. Verify private repository archive and independent ZIP retention per BACKUP.md. A workspace restore alone is insufficient. No independent storage or private continuity log verified.
2. Review affected images, source credits and licenses in a normal browser. Verify camera playback and provider embedding terms, starting with featured streams. Review directory alternatives only after confirming outages.
3. Review dependency updates and version pinning for mcp>=1.12,<2 and uvicorn>=0.34,<1, unpinned Pillow and CairoSVG in the write-enabled preview job, and mutable checkout v4 and setup-python v5 tags. No vulnerability scan or production service health certification implied.
4. Test keyboard navigation, screen readers and mobile loading on slow connections. Preserve optional paths, the intentionally excluded page and click-to-load media.
