# ADR 0378: Transfer finalized dialogue INFO ownership on PS3

- Date: 2026-09-04
- Status: Unaccepted candidate; memory gain measured, full-GOTY runtime rejected
- Work package: WP1296

WP1295 registers all three GOTY masters with the cumulative production image
and fails the unchanged memory and exterior gates. Source inspection identifies
avoidable dialogue residency: `InfoOrder::extractOrderedInfo` copies all INFO
nodes into `Dialogue::mInfo`, keeping both lists and their response strings,
result scripts, sounds and condition vectors resident after setup.

On PS3, clear the destination, splice the existing nodes into it, and release
the construction hash index including its bucket allocation. Desktop behavior
is unchanged. The owner of finalized INFOs is now `Dialogue::mInfo`; both journal
and topic branches of `OpFillJournal` read that list on PS3. All other engine
consumers already use the runtime list. `ESMStore::setUp` rejects a second setup,
and all plugins load before finalization. This transfer belongs at that one-time
boundary; it is not a content filter or a runtime deletion policy.

The host harness compiles the real `InfoOrder<DialInfo>` headers in desktop and
PS3 variants. Five corpora cover empty/single/multiple records, same-ID overrides,
relocation, deletion and restoration, and replacement of a nonempty destination.
All 3,547 surviving INFO records retain their order and tested fields. The
candidate retains every original node address, empties the construction list,
and allocates zero times during extraction. The control allocates 24,801 times.
An initial control assertion incorrectly assumed that a single-item list copy
must allocate despite reusable destination capacity; that harness failure is
retained separately, and the corrected host-v2 passes both implementations.

The PPU build layers the change onto WP1294's cumulative production path,
retaining the direct VBO scan and existing BSA/NIF/DDS policies without recent
profilers. The outer transaction audits restoration of both dialogue source
files; the inherited builders restore OSG, DDS, and the original executable.
The binary verifier bounds `ESM::Dialogue::setUp` by its ELFv1 descriptor and
symbol size. It requires the old image to contain allocation/string/condition
copy work, the candidate to omit those calls, and one list-node transfer in the
candidate. Supplying the old executable as the candidate is rejected.

The RPCS3 stage changes only EBOOT relative to WP1295's full-GOTY fixture. It
pins the same configuration and payload, revalidates the six owner-content
identities, and retains the inherited save, water, stereo, UI, 108-instance
exterior and 12 MiB memory gates. The full-GOTY analysis is separate from the
inherited result, and the failed control evidence remains unchanged.

The initial full-GOTY control also exposes a fixture timing problem: its fixed
button window ends before native-world readiness. An opt-in input-helper mode
waits for a complete, fresh world marker with nonzero submitted geometry, then
uses the same 12 Cross cycles and camera rotation. Four tests reject missing,
stale, incomplete and zero-submission markers and accept the current valid one.
Both the repeated control and candidate use this mode with 480-second timeout
and 360-second post-session grace. Readiness does not relax the exterior,
rendering or memory gates; its observation and helper hash are recorded.

This fixture does not exercise expansion quests or expansion-native cells.
Physical boot and performance remain separate requirements; WP1292 v2.35 is
still the pending physical menu checkpoint.

The exact EBOOT builds and packages successfully, passes both dialogue and VBO
binary checks, and has all 408 staged payload hashes verified. Thirteen original
source/build files pass the restoration audit. At the same global-map restore
and first-person animation boundaries, the candidate has 18,612,224 bytes
(17.75 MiB) more available memory than the full-GOTY control. This is a measured
pre-transition gain, not a sustained-gameplay memory or FPS guarantee.

The runtime nevertheless fails. At 115.022 seconds RPCS3 freezes on a background
worker with an access violation at 0x10. The raw-image address resolves to
`_Unwind_Resume`; r31 is zero before `ld r9,16(r31)`. The caller chain runs through
`ObjectPaging::createChunk`, `getChunk`, and `QuadTreeWorld::preload`. A preceding
`sys_fs_fstat` on that worker reports `CELL_EBADF`. The originating exception and
its relationship to this ownership change remain unproved. No distant instances
are accepted and the exterior gate fails, despite the memory floor passing and
zero ENOMEM lines. Do not promote the candidate.

The generic runner detects the VM fault and freeze, while a later TTY-only
wrapper overwrites its fatal-line count. The inherited final decision still
fails. The independent full-GOTY analyzer now checks VM/freeze errors directly
and requires the emulator log; two new behavioral cases verify this. The
initial candidate capture and analysis are retained, with a separate audit.

The owner has clarified the next priority: nearby rendering correctness and
frame cost before further distant-land optimization. Establish a full-GOTY
baseline with distant terrain and object paging disabled; verify nearby terrain,
buildings, actors, water, effects, hands and UI, then measure actual submissions
per pass and remove unnecessary rendering. Reintroduce distant land only after
that baseline passes. The ObjectPaging worker failure remains an open defect.

See `reports/renderer/wp1296-dialogue-info-handoff.json` for exact evidence,
artifact hashes, memory comparisons and the rejected runtime outcome.
