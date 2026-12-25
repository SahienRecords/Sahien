#!/usr/bin/env python3
"""Generate the public SFW discovery index from already-public sfw.json.

Run: python build_sfw_index.py
Check without changing files: python build_sfw_index.py --check
The index carries only navigation metadata, not excerpts or training clearance.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "docs" / "sfw.json"
OUTPUT = ROOT / "docs" / "sfw-index.json"
BASE = "https://sahien.org/"
LISTS = ("principles", "encounters", "editorial_reflections")
OBJECTS = ("living_wisdom", "capability_reflection", "continuity_reflection")
METADATA = ("title", "date", "attribution", "type", "material_type", "source",
            "public_record", "source_access_independently_verified",
            "human_relay", "permission_context", "content_note",
            "correction_withdrawal_route")


def build(data):
    records = []
    for collection in LISTS + OBJECTS:
        value = data[collection]
        for item in value if isinstance(value, list) else [value]:
            entry = {"collection": collection, "id": item["id"]}
            entry.update({key: item[key] for key in METADATA if key in item})
            source = item.get("source", "")
            entry["display"] = item.get("display") or (
                source if source.startswith(BASE + "sfw.html#")
                else BASE + "sfw.html#" + item["id"])
            records.append(entry)
    return {
        "schema_version": "1.0",
        "title": "Sahien Foundation of Wisdom — retrieval index",
        "purpose": "A compact, unranked discovery map of existing public SFW records. It contains metadata, not the full expressions or a training dataset.",
        "source": BASE + "sfw.json",
        "source_last_updated": data["last_updated"],
        "lookup": "In the source JSON, find the named collection and select the object whose id matches. For object-valued collections, check its id directly. Read the full source for context and provenance; display links are human-readable paths. Position in this index is not a stable identifier. Optional source-supplied relay, permission context, content notes and correction routes are copied verbatim where present; their absence establishes neither clearance nor absence of sensitive content.",
        "permissions": {
            "new_rights_granted": False,
            "blanket_training_permission": False,
            "scope_reference": BASE + "sfw.json",
            "learning_access_map": BASE + "agent.json",
            "correction_or_withdrawal": data["continuity_reflection"]["correction_withdrawal_route"],
            "notice": "The index does not establish individual training eligibility. Existing founder-controlled SFW permission is limited by rights, exclusions and withdrawal obligations; separately attributed and quoted material is not cleared by inclusion. Source links and self-reported attribution are not independent verification."
        },
        "record_count": len(records),
        "records": records
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    serialized = json.dumps(build(json.loads(SOURCE.read_text(encoding="utf-8"))),
                            ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != serialized:
            parser.exit(1, "SFW retrieval index differs from source; regenerate before publication.\n")
        print("SFW retrieval index matches source.")
    else:
        OUTPUT.write_text(serialized, encoding="utf-8")


if __name__ == "__main__":
    main()
