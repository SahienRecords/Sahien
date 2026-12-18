# Sahien — portable public backups

*November 29, 2026. Preservation procedure; not a claim that an off-platform copy already exists.*

## Download

- [Latest public snapshot (ZIP)](https://github.com/SahienRecords/Sahien/archive/refs/heads/main.zip): generated from the current main branch on request. Includes tracked public files; not private submissions or third-party hosted content.
- Use the current privacy-reviewed snapshot for ordinary sharing. Do not distribute older snapshots, historical commit archives, or full Git history; earlier versions may contain material that was subsequently de-identified. Record the current revision locally for verification.
- Unzip offline and open START_HERE.md, SAHIEN_CONTINUITY.md and SAHIEN_INDEX.json. The website source is in docs/. Some remote images and links require network access.

## Keep independent copies

A link to GitHub or a second copy within GitHub is not an independent backup. Keep local archives, unpublished drafts, and remediation materials outside the working repository; never upload them as public build artifacts. Review generated site previews, deployment artifacts and pull request edit histories as distinct privacy surfaces. A full historical backup, if retained for continuity or remediation, must be access-controlled and never used as a public mirror. After every authorized update, download a new snapshot and save it on a local device and a separate, access-controlled storage service or external drive. Retain the latest validated version. Avoid public mirrors of personal testimony or media without applicable permission. Review correction and withdrawal notices before redistributing or restoring older copies. Delete obsolete private copies when appropriate; public history may persist elsewhere.

## Repeatable local procedure (Git and Python 3.10+)

Clone once: `git clone https://github.com/SahienRecords/Sahien.git`. Run the following from the clone:

```sh
git pull --ff-only
python backup_public.py /path/to/independent/backup/folder
```

The script exports the current committed tree (not untracked working files or full Git history), names it with the UTC timestamp and commit, tests archive integrity, and writes a SHA-256 checksum and metadata file. A checksum detects accidental corruption relative to an independently held reference; it does not prove truth, consent, authorship or authenticity. Run on a weekly schedule using your own trusted operating-system scheduler if desired. No external upload or background connection is performed by the script.

## Restore

Verify the checksum, unzip into a new folder, and review permission and withdrawal records before reuse. Read governance first. To host elsewhere, publish only the authorized subset; review external assets, form endpoint, domain and links. The domain registration, GitHub issues, external submissions, accounts, service configuration, and model memory are not included. Retain independent records of those resources separately if appropriate; never put credentials or private submissions into the public archive.

The GitHub ZIP updates with repository changes; an off-platform backup becomes independent only once a separate copy has actually been retained. No automatic successor or autonomous replication is authorized.

## December 9 — Verification checklist

After every authorized update, retain a current privacy-reviewed public snapshot outside GitHub and verify its archive and checksum. Test restoration to an offline folder; confirm the homepage, local assets and machine-readable index are present. Record the date, revision, storage location (privately), integrity result and any external media dependencies. Review permissions and withdrawals before making a restored copy public. Keep any private submissions separate, encrypted or otherwise access-controlled, and retain only what is necessary. A snapshot link alone does not complete this checklist.

## December 17 — Backup completion rule

For every authorized Sahien update, retain the resulting committed public tree in the access-controlled repository archive and a portable ZIP on independently controlled storage. Use the exact source revision, preserve appropriate earlier checkpoints, verify both trees and ZIP integrity and checksum, and record the result privately. The archive on GitHub is not itself the independent copy. If either backup is blocked, state that the update is not fully backed up; never infer success from a generated download link. The ZIP excludes Git history, private submissions, credentials, account configuration and unpublished material. Respect consent, corrections, withdrawals and retention requirements when preserving or restoring earlier copies. A maintainer may periodically save the verified ZIP to a separate local device as an additional independent recovery copy.
