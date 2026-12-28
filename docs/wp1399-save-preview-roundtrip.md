# WP1399 — ordinary save-preview roundtrip

**Result: native RPCS3 save/reload preview pass.** Both new saves contain real
518x266 JPEGs and display their thumbnails through the ordinary Load menu. All
three files retain every explored-map pixel. The second capture succeeds after
reload releases the previous readback tile, which closes the WP1397 regression.

This checkpoint tests the WP1398 native preview allocation-lifetime change in
RPCS3. No native source or binary was rebuilt for this test. ROOT remains parked
at WP1350 and must not be built directly. The full goal stays active; physical
PS3 New Game and stereo freezes are unresolved. The hardware package remains
WP1385 v2.47.

## Inputs and route

The isolated WP1398 EBOOT SHA-256 is
`7ae4d55a24c498e955c043fb2420dfae0dd1c0a3daa8941ff55716ed5f1446af`.
Its native identity SHA-256 is
`670aa6d17c8e3af3c5fc239a0d846cce1ff10f636b36c0ca2bc3c72d88f48b13`.
The payload has 398 immutable hard-linked files; EBOOT is its only change from
WP1397. Runtime assets and settings are independent writable copies. Six owner
ESM/BSA files are referenced through the existing content arrangement.

The test uses 720p mono, gamepad, static PPU interpreter, and the private WP1394
5 p.m. interior fixture. The prescribed route is load, save under a distinct
6 p.m. name, reload that save, inspect journal and maps, save under a distinct
7 p.m. name, inspect the second thumbnail, and capture the final office frame.
No New Game or chargen automation is enabled. Controller actions have numbered,
hashed completion receipts and neutral releases. Computer Use observations are
archived immediately. Guest logs, memory and saves are not inspected live.

Twenty-seven inputs were frozen before launch, including a per-save checker.
The checker pairs each completed save by name with its own capture and encode
queries and JPEG, retaining the 8 MiB reserve. It requires the second capture to
allocate a fresh tile after reload released the previous 1 MiB readback. All
three saved maps must retain the original 192 explored pixels, bounds and marker.

## Evidence locations

- Runtime: `artifacts/diagnostics/wp1399-save-preview-roundtrip-live-0001`
- Payload: `artifacts/diagnostics/wp1399-save-preview-roundtrip-payload-v1`
- Evidence: `reports/runtime/wp1399-save-preview-roundtrip-0001`
- Frozen inputs: `reports/input/wp1399-save-preview-roundtrip-inputs-v1.json`
- Independent closed review: `reports/input/wp1399-save-preview-roundtrip-review-v2.json`
- Visual observations: `reports/input/wp1399-save-preview-roundtrip-visual-v1.json`
- Completion seal: `reports/input/wp1399-completion-seal-v2.json`

## Closed result

The 1,076.117-second native session completed the two loads and two saves with
41 controller/diagnostic commands and 46 archived host observations. All 65
runner checks and all 12 corrected independent checks pass. All 398 payloads,
six owner files and 27 frozen inputs retain their expected hashes, except the
explicitly allowed runtime resolution-settings append. The original fixture is
unchanged. Both native map restores use 262,760 bytes of workspace with a 61,768
byte arena peak and two complete decodes.

| Save | Capture buffer | Free bytes at capture / encode | JPEG bytes |
| --- | --- | --- | --- |
| 6 p.m. | Existing 1 MiB readback | 11,902,976 / 11,902,976 | 87,843 |
| 7 p.m. | Fresh tile after reload | 11,378,688 / 11,378,688 | 87,670 |

Both capture and encoding preserve the 8 MiB reserve. The second capture budgets
1 MiB, releases it, and then encoding budgets 2 MiB. The former simultaneous
3 MiB allowance would have rejected the observed second save by 155,648 bytes.
This is not a measurement of maximum heap usage. The first save reused an
existing diagnostic readback; the second explicitly reports existing_readback=0.

All three 954x864 RGBA maps have 192 explored pixels, zero changed pixels and zero
lost explored pixels, with identical bounds and marker. Their decoded SHA-256 is
`12d59cc5588bef51b2f304e8374edea81f3f0e5c42cd12ef755cc8cf99be5ea9`.
Both stored JPEGs were extracted unchanged and visually inspected. The final
1280x720 PPM matches its native FNV hash `bcf90194e193aaf6`; its lossless PNG was
also inspected.

The original independent review v1 failed only its cleanup ordering check. It
incorrectly expected the second Reading-save-file log before scene cleanup.
The actual executed StateManager::loadGame calls cleanup first. The v2 checker
requires first-save completion, release, second read-log, then second capture.
The v1 tools, frozen inputs and failed report remain intact; a hashed derivation
records the correction. Eight checker controls pass, including rejection of
missing cleanup, wrong ordering, absent encoding admission, reused second tile,
and the previous WP1397 missing-preview result. No runtime replay was needed.

Session 33745 exited 0. RPCS3 PID 14704 and runner PID 38308 stopped. Shared
settings/input were restored, the exclusive lease probe passed, and the shared
M.A.G. task received the release notification. The lock file was retained.
Closed guest inspection started only after the session exited.

## Observed limitations

The pause menu initially displays a stale Save or Load highlight while its
logical focus starts at Return. Navigating down confirms New, Save, then Load.
The first Save dialog proposed the original 5 p.m. name; it was cancelled without
writing, then gameplay continued until the proposed name became distinct.
The reloaded journal contains the Caius Cosades orders and the world map is
visible. The local map shows a small dark room outline and door markers; its
presentation is not certified correct. Interpreter timing is not PS3 performance.
Native load-error handling, ICU formatted labels, local-map presentation and
physical New Game/stereo diagnosis remain open. Do not repeat the pending
hardware engine-log question.
