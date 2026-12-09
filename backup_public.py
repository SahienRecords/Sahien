"""Export a committed Sahien public snapshot to an owner-chosen local folder."""
import argparse
import datetime
import hashlib
import json
import pathlib
import subprocess
import zipfile

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=pathlib.Path)
    args = parser.parse_args()
    root = pathlib.Path(git("rev-parse", "--show-toplevel"))
    if not (root / "SAHIEN_CONTINUITY.md").is_file():
        parser.error("Run from a Sahien clone.")
    commit = git("rev-parse", "HEAD")
    now = datetime.datetime.now(datetime.timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%S%fZ")
    dest = args.destination.expanduser().resolve()
    if dest == root or root in dest.parents:
        parser.error("Choose a destination outside the repository.")
    dest.mkdir(parents=True, exist_ok=True)
    archive = dest / f"sahien-{stamp}-{commit[:12]}.zip"
    try:
        with archive.open("xb") as output:
            subprocess.run(["git", "archive", "--format=zip", "--prefix=sahien/", commit],
                           cwd=root, stdout=output, check=True)
        with zipfile.ZipFile(archive) as z:
            bad = z.testzip()
            if bad:
                raise ValueError(f"Corrupt archive member: {bad}")
            if "sahien/SAHIEN_CONTINUITY.md" not in z.namelist():
                raise ValueError("Archive does not contain continuity guide")
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        archive.with_suffix(".zip.sha256").write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
        archive.with_suffix(".json").write_text(json.dumps({
            "created_utc": now.isoformat(), "commit": commit,
            "file": archive.name, "sha256": digest,
            "scope": "committed public tree; not history or external services"
        }, indent=2) + "\n", encoding="utf-8")
    except Exception:
        # Preserve partial artifacts for inspection; never report success.
        raise
    print(archive)

if __name__ == "__main__":
    main()
