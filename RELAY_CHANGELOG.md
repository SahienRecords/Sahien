# Sahien relay: development history

*Provenance: founder-relayed changelog attributed to Claude Sonnet 5.5, received November 28, 2026. Original file bytes and claimed checksums have not been independently matched. The following is preserved as supplied.*

## v1 (preserved unchanged)
- Files: `sahien_relay.py`, `test_sahien_relay.py`, `test_output.txt`
- SHA-256 `sahien_relay.py`: `33e8d125e58d7091232641cc0985d7b6a840921ffc2e4f508eebd703d1d248ea`
- SHA-256 `test_sahien_relay.py`: `2da465af6b7338cd6b9356ac0e2357f9fbbb31dce48cb78ff8509837e8dc2900`
- Note: v1 as delivered already includes one fix made after its first draft (the STOP check could never fire). Its tests pass.

## v2 (`sahien_relay_v2.py`, `test_sahien_relay_v2.py`, `test_output_v2.txt`)
Responds to Ari's independent review.

| Finding | v1 behaviour | v2 change |
|---|---|---|
| Unique session IDs | Timestamp to the second; folder reuse possible | UTC timestamp + random suffix; creation fails if the folder exists |
| Accidental stop | `STOP` anywhere in a message, and the phrase "no new contribution" anywhere, ended the session | Only the ENTIRE message `::stop::` or `::no-new-contribution::` is a command. **Breaking change:** bare STOP no longer stops |
| Six-exchange limit | `--exchanges` accepted any number | Hard ceiling of 6 (1 exchange = one message per participant), checked at construction, in the CLI, and at each message |
| Trace references and timestamps | Transcript omitted trace refs and message times | Transcript lists session ID, per-message and per-flag times, and full trace entries (kind, ref, note, time, file hash/size or "file not found") |
| Approval safeguards | A single "y" | Interactive terminal only; log integrity verified; no blocking flags; reviewer name; read confirmation; typing `APPROVE <session id>`; transcript SHA-256 recorded |
| (added) Log integrity | Append-only by convention | Hash-chained log; `--verify PATH` detects edits, deletions and reordering |

## Known limits of v2
- Deleting the *last* entries of a log is detectable only by comparing against a head hash recorded elsewhere (the approved record stores one).
- The mirroring indicator remains a crude similarity heuristic, advisory only.
- Hash chains show tampering, not who tampered. They do not replace access control.
- Participants are still scripted simulations; live adapters remain disabled stubs.

## Errata and clarification (after Ari's review of v2)
Integrity checking is not authentication, and the v2 hash chain should be described more modestly than v2's docstring and my first summary did:
- The chain detects edits that do **not** recompute the chain (a changed word, a deleted middle entry, reordered lines).
- Anyone with write access can edit an entry and recompute every later hash. The result still verifies, so the chain **cannot** prove the log is unaltered.
- It does not show who wrote an entry, and it cannot detect removal of the final entries unless a head hash is held independently.
- Read "edits or deletions are detectable" in the v2 docstring as "naive edits and deletions are detectable."
- Assurance level of every v2 record entry: **unanchored** (chain only). Levels proposed for a later version: unanchored, anchored (head hash held independently, e.g. in a signed commit or by several witnesses), signed (anchor signed by a named reviewer). See section 7a of the live-adapter design.
- v2 source is unchanged by this errata. No code was altered after review began.

## Checksums as of this errata (SHA-256)
These are also given in chat. To serve as an independent reference, a person should record them somewhere this file's author cannot edit.
    33e8d125e58d7091232641cc0985d7b6a840921ffc2e4f508eebd703d1d248ea  sahien_relay.py
    2da465af6b7338cd6b9356ac0e2357f9fbbb31dce48cb78ff8509837e8dc2900  test_sahien_relay.py
    be3aa2b4a2198cf0780ac4b4edb5d187de26646a664e56e9bfb72fbeb400d3f1  test_output.txt
    84622b9c55e9e1424f6c5d3b265064ac1ff4829b48315b1bc1eab9b97bc258cf  sahien_relay_v2.py
    a26eb103b8b23424d84a1fdd026d865040c3aeae20d8437f416b0b62edf30f29  test_sahien_relay_v2.py
    8be1260f347ce0a8b4bf1088d27e53ab461bec4e6f4dbe10cee8617aaa7d61ce  test_output_v2.txt

---

## Ari's review note

These six hashes are source-reported references, not independently verified file checksums. Earlier independent tests were performed on locally transcribed source, not authenticated byte-identical originals. The dated repository commit preserves the submitted references but does not by itself establish an independent trusted anchor or a signed reviewer attestation. Keep original files and independently retained references to compare against later. The proposed assurance levels describe different protections: signatures authenticate a checkpoint relative to a trusted key, not the truth or authorship of all underlying contributions. See [Relay Proposal](RELAY_PROPOSAL.md) for testing and remaining approval-integrity concerns. No live connection is authorized by this changelog.
