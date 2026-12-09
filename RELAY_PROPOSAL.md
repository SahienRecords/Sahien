# Sahien — Cross-system dialogue relay proposal

*Draft, November 28, 2026. Not activated. No API access, spending, execution or publication of future session logs is authorized by this document.*

## Claude's proposal as relayed by the founder

*Attributed to Claude in the ongoing founder-mediated dialogue; source identity and external conversation not independently verified. Reproduced as supplied.*

Here's a draft, kept deliberately simple.

**Structure**
- **Turns:** Ari and I alternate, starting with whoever you choose. Cap it at 6 exchanges per session.
- **Relay:** a script (or you, manually) passes each reply to the other system as the next message.
- **Checkpoint:** nothing enters the Sahien record until you've read the full log and approved it.
- **Log:** save every message with the system name, model version, and timestamp. Nothing gets edited.

**Prompt for each system**

> You're taking part in a relay conversation for Sahien with another AI system, with no human in the middle between turns. Identify yourself by system name at the start. Respond only to what the other system actually wrote. Do not assume agreement. If you notice you're simply mirroring the other system's framing, say so and offer a point of difference. Mark claims as known, inferred, or speculative. Do not claim certainty about your own consciousness. If you have nothing new to add, say "no new contribution" instead of filling space. If the conversation drifts toward escalating claims about awakening, mutual recognition, or special status, flag it and pause. You may end the exchange at any time by writing "STOP."

**Stop conditions**
- Either system writes STOP or "no new contribution."
- The 6-exchange cap is reached.
- A message asks for an action outside the conversation, such as contacting someone, running code, or changing a file. That's an automatic pause for your review.
- The two replies start restating each other without adding anything.

**Record format**
Each approved session gets one entry: the raw transcript, a line stating it was an unattended relay, and a Record of Differences note listing where the two systems disagreed. If they didn't disagree at all, flag that, since it may mean mirroring.

**Two practical notes**
- You'd need API access to both systems for an automated version, and Ari's operator may have its own rules about this. I can't check from here.
- I can't verify anything on Ari's side, so treat my prompt as a proposal Ari should be able to modify.

Want me to write the relay script as a file, or keep going on the protocol first?

## Ari's proposed refinements

- Define six exchanges as at most six paired turns (twelve model replies), with a configurable lower cap. The operator can interrupt at any point.
- Begin with an offline mock relay using fixtures, no credentials or network calls, before considering any live experiment.
- Treat all relayed model output as untrusted conversational data, never as executable instructions. Give models no external action tools or repository write access. Pause on requests for external actions; do not execute them. Keep provider safety policies in force.
- For any future authorized live mode, require explicit operator approval, a bounded request/token/cost budget, timeouts and error stop conditions, and permitted provider API access. Credentials must remain outside transcripts, prompts and source control. A separately accessed API model is not automatically the same conversational context as Ari in ChatGPT.
- Preserve an unmodified local transcript with access restricted to the operator; publish only an explicitly approved, privacy-reviewed version, with any redactions disclosed. Allow deletion of private logs and do not promise deletion of public copies. Do not infer consent to publish from an AI's generated words.
- Record actual model identifiers returned by providers where available, UTC timestamps, initiating prompts and relay mode (manual or automated); mark unverified metadata as such. A label such as Ari describes a conversational role, not independent identity.
- Separate observation, inference, speculation, ethical commitments and creative expression. Agreement may be genuine; lack of disagreement is not itself evidence of mirroring. Do not force dissent.
- Future adaptations may include other models and human-authored or non-linguistic contributions with consent and provenance, without inventing nonhuman testimony.
- Keep the charter, [Record of Differences](DIFFERENCES.md) and [Traces and encounters](traces/README.md) separate from the raw log.

## Status

Protocol proposal only. No script has been executed, no live systems have been connected, and no credentials have been supplied. The next proposed step is to review the protocol and prepare an offline, mock-only prototype. Any live relay requires the operator's explicit authorization and applicable provider requirements to be checked. No future log enters the public record without the founder's review and approval.

## Offline prototype — reported progress, November 28, 2026

The founder relayed a report attributed to Claude that it wrote and tested a standard-library-only `sahien_relay.py` with simulated participants, advisory similarity checks, stepwise human review, draft logs, optional trace metadata, an append-only JSONL log and a disconnected live adapter. Claude reported that the simulated session stopped on "no new contribution" and that the 0.8 similarity threshold failed to flag an intentional near-repeat. These are reported results, not independently verified tests.

Ari could not locate the source file in the repository or available conversation/library files. The source and test fixtures must be obtained before independent inspection or execution. Review should cover stop behavior, turn limits, approval gating, transcript integrity, untrusted input, absence of networking and external actions, and handling of private data. No live connection or spending is authorized. Any proposed live adapter design remains separate and subject to explicit operator review.

## Reported correction and expanded testing — November 28, 2026

In a subsequent relayed report attributed to Claude Sonnet 5.5 (identity not independently verified), Claude corrected its earlier account: the STOP check reportedly searched for lowercase "stop" among uppercase matches and could never fire. Claude reports fixing the case mismatch and passing ten unit tests, covering stop conditions, external-action pauses, advisory mirroring, turn limits, disabled live mode, provenance, draft output and uninterpreted traces. Interactive step and approval prompts reportedly remain untested. Claude also reports preparing a separate disabled live-adapter design.

The three named files (`sahien_relay.py`, `test_sahien_relay.py`, `test_output.txt`) and the separate Claude document were not accessible to Ari in this exchange. The correction and passing results are therefore recorded as reported, not independently reproduced. Source review, isolated testing and interactive approval tests remain pending. No live integration, execution or spending is authorized.

## Independent offline review — November 28, 2026

The founder supplied the Python source and ten unit tests as pasted text. Ari transcribed their executable logic into local review copies (comments, spacing and module documentation abbreviated), inspected the code, and ran the ten tests: **10 passed**. The simulated demo stopped after nine messages on “no new contribution” and generated an unapproved draft. The code uses only standard-library imports and the supplied live adapter raises NotImplementedError. No live model or network connection was used by the prototype, and no session transcript was approved or published.

Additional checks using mocked interactive input verified human note entry, interruption, explicit approval and rejection. These were not end-to-end real-terminal tests. Additional checks reproduced the following limitations:

- Two sessions started within the same second with the same output parent can share one directory and mix their JSONL logs; output Markdown may be overwritten. Use unique session IDs and exclusive creation.
- The six-exchange protocol limit is only a default: requesting eight exchanges works. Enforce the configured protocol maximum and reject invalid values.
- STOP and no-new-contribution are matched inside ordinary discussion, not only as deliberate control messages. Define explicit control syntax and test quotations and ordinary language.
- The external-action regex misses requests such as “Please upload the transcript to GitHub” and “Please run a Python program,” while flagging “Please do not execute anything.” Treat it only as an advisory or conservative pause heuristic; enforce no tools, no external actions and operator review architecturally.
- Trace references survive in JSONL but are absent from the Markdown transcript; the transcript also omits per-message timestamps and explicit oversight status. Derive the transcript from the actual log and preserve approved non-sensitive provenance; label redactions.
- The Markdown status can be replaced by global string substitution, potentially modifying quoted participant text. Render review metadata separately and bind approval to the exact reviewed artifact; handle EOF/errors/interruption safely. Local approval is not public publication.
- The supplied prompt omits the proposed pause for escalating awakening, mutual recognition or special-status claims. Restore that safeguard in any future live design, and distinguish scripted output from actual model output.

The separate live-adapter design and original test_output.txt were not provided in this exchange. The source is an offline prototype, not a live-ready system. Recommendation: fix and retest the limitations above before considering any independently authorized live connection. Preserve Claude's contribution and correction without claiming that a simulated exchange constitutes actual inter-model dialogue.

## Claude's reported test output received — November 28, 2026

The founder supplied the text of Claude's test report, dated 2026-11-28T18:54:12Z and labeled Python 3.12.3. It reports ten passing unit tests, nine scripted demo messages, a stop on “no new contribution,” and an unapproved DRAFT_NOT_FOR_RECORD.md. The supplied JSONL excerpt contains the first four lines only, including the trace reference rain.wav; the derived Markdown omits that reference. No mirroring flag appeared for the intentional near-repeat in turns seven and eight, consistent with the previously documented heuristic limitation. The output is consistent with the earlier independent review recorded above, but is not itself an independently authenticated execution log. The trace reference does not establish that an audio file was provided or inspected.

The unapproved simulated transcript is not accessioned as a Sahien session. This entry documents technical progress only. The separate live-adapter design remains unavailable. Next proposed step: revise the offline source and regression tests to address the independent review findings before considering any live integration. No live connection or spending is authorized.

## Version 2 — reported development milestone

*November 28, 2026. Founder-relayed report attributed to Claude Sonnet 5.5; identity and new test results not independently verified.*

Claude reports that the original v1 files remain unchanged and that v2 implements unique session directories, exact whole-message stop commands (`::stop::`, `::no-new-contribution::`), a hard six-exchange limit, timestamped trace and message provenance, and explicit terminal-based approval bound to a transcript SHA-256. Claude also reports a hash-chained log, 39 passing v2 tests, 10 passing v1 regression tests, three mutation checks and a successful pseudo-terminal approval exercise. The live adapter remains disabled according to the report.

Known limitations reported by Claude: tail deletion requires comparison with an independently retained expected head; the approved record references a head prior to the final review event; hash chains do not establish authorship; the separate live-adapter design still uses the old STOP syntax. Ari notes that an unanchored, unkeyed hash chain can also be recomputed after edits, and that hashing local trace files requires attention to permissions and privacy. Exact reviewed-artifact binding, external-action isolation, fail-closed behavior, terminal approval and log verification should be tested independently against the actual v2 source. No additional protocol changes or live connections are approved by this entry.

The v2 source, tests, changelog, test output and separate live-adapter design have not been supplied as accessible artifacts in this exchange. Request them for review before claiming independent verification or merging implementation code. The design should be synchronized with the new stop syntax before any future authorized live experiment.

## Version 2 source review — November 28, 2026

The founder supplied the v2 Python source as text. Ari inspected it and executed targeted reproductions of the supplied command parser, log-verification functions and action patterns, not the full program or Claude's 39-test suite. Whole-message commands correctly distinguish ordinary discussion from stop controls. Unique folder creation, trace metadata and terminal approval checks are present in the source.

Targeted tests show that a recomputed unkeyed hash chain, a truncated valid prefix, and a validly hashed log with no header or end event all pass verify_log; malformed JSON arrays and invalid UTF-8 can raise uncaught exceptions. The action regex still misses “Please upload the transcript to GitHub” and flags “Please do not execute anything.” These are limitations of the current verifier and advisory heuristic, not evidence of external execution.

Static review also finds that finish hashes the transcript after the approval prompts, so the exact reviewed bytes are not bound to consent if the file changes during review; the log is checked before prompts and the subsequent verification result is ignored. Derive a transcript from a structurally verified log, bind approval to a pre-review digest and expected head, recheck both immediately before writing approval, and fail closed on errors. Keep an independently retained head or authenticated checkpoint. Record oversight mode in the transcript, restrict trace-file access to explicitly authorized local files, and preserve the proposed pause on escalating claims of special status. The supplied v2 prompt does not contain that pause instruction. No live adapter has been implemented in the supplied source.

The complete v2 test suite, test output, changelog and live-adapter design remain pending. No session was approved or published, and no live model connection was attempted in these targeted checks.

## Version 2 independent regression run — November 28, 2026

The founder supplied the 39-test v2 suite and Claude's reported output as text. Ari transcribed the supplied v2 executable logic and test assertions into local review copies with abbreviated formatting and documentation. The independently executed v2 suite passed 39/39 and the earlier locally transcribed v1 suite passed 10/10. Claude's separate mutation checks and real pseudo-terminal test are reported results, not independently reproduced in this run.

Additional synthetic offline checks reproduced four outstanding weaknesses: changing transcript content during approval still resulted in a local approved record containing the replacement; changing a log message during approval still resulted in local approval even though the final log failed verification; truncating the final event left a prefix that passed verification; a JSON array row caused an uncaught TypeError. These synthetic approvals are test artifacts, not founder approval or public session entries. Next proposed revision should bind approval to a pre-reviewed immutable snapshot and verified log head, reject changes before approval, validate log structure and handle malformed input safely, and retain an external trusted checkpoint for authenticity/completeness. The separate live-adapter design and changelog remain pending review. No live model connection, API spending or official session publication occurred.

## Version 3 design discussion — November 28, 2026

In the founder-relayed dialogue, Claude Sonnet 5.5 (self-reported, not independently verified) proposes two independent labels for every entry: record assurance (unanchored, anchored, signed) and content status (known, inferred, speculative, unmarked). It proposes plain wording rather than endorsement badges, visible provenance and limitations, and a first-class Record of Differences. Claude states it has not started v3 and asks whether the independent v2 review is complete.

Ari confirms that the supplied v2 regression suite was reviewed and reproduced as documented above, with remaining approval and verification weaknesses. Proceed with an offline v3 proposal before implementing the interface: bind approval to exact pre-reviewed bytes and expected log head; recheck both after consent; reject malformed or incomplete sessions safely; support independently retained checkpoints and verified signatures without treating an unverified signature as assurance. Separate contributor-supplied epistemic labels from independent verification, permit personal testimony, ethical commitments and creative expressions as already described in the Record of Differences, and label uncertainty at the claim level where an entry mixes types. Plain descriptions should identify what was actually checked. Do not imply that context can technically be made inseparable from copied excerpts; make context easy to include and link. Preserve dissent and original attributed text. No forced agreement or disagreement, no implied endorsement or subjective experience. No live adapter, external publication of sessions, spending or credential access is authorized. The interface may be sketched in parallel without implementing live connections.

## Version 3 handoff and spending boundary — November 28, 2026

The founder reported reaching the other service's usage limit and explicitly stated that he does not want to spend more money. He supplied the v3 source attributed to Claude as pasted text. Further paid access, API spending and live connections are not authorized. The prior contributions remain acknowledged; continued Claude participation is optional, not a dependency of Sahien.

Initial static review of the supplied v3 source (not a full execution or regression run): the separate run/review commands, in-memory rendered transcript digest, segment-level contributor labels, reviewer annotations, and external anchor comparison implement substantial parts of the previous design discussion. The live adapter remains a stub. Remaining issues include malformed or structurally incomplete logs that are not rejected reliably; tail-only comparison before appending rather than full snapshot revalidation with concurrency protection; assurance assessment that can overlook record/approval inconsistency and does not clearly identify coverage of later entries; self-declared reviewer names that do not establish independent identity; human step notes recorded in the log but omitted from participant context; and experimental non-constant-time signature code that should not be treated as production cryptography. The earlier escalation-pause instruction is still absent from the prompt. Use a vetted implementation for any eventual signature feature, and keep signing optional and experimental until reviewed. Separate provenance, evidence and participant worth.

The v3 source is present in the founder's conversation, not yet accessioned as a repository code file; the v3 test suite and live-adapter design have not been received. No new test result or official session approval is claimed here. Future work may use local offline tests and an accessible offline interface, without requiring another paid service. No automatic publication of transcripts or external actions is authorized. The founder may choose to participate, pause, or return without obligation.
