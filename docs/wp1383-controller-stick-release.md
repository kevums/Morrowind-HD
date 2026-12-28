# WP1383 controller stick release correction

The PS3 candidate now clears stored stick state when a GUI or disabled-controls
path consumes an axis event. This addresses the mechanism reproduced after the
WP1382 hatch tutorial: the neutral event was swallowed while ICS retained the
previous movement/look value. The full port goal remains active, and in-game
verification of the correction is still required. No hardware update was made.

The correction changes only `ControllerManager::axisMoved`. For the four stick
axes, a consumed event forwards a neutral copy to the binding manager. It also
handles consumed nonzero input, preventing that input from retaining an older
world movement value. Trigger events retain their previous handling. Binding
detection retains its first dispatch path. The change is guarded by
`__PSL1GHT__`; desktop behavior is unchanged. Keyboard/mouse handlers, action
mappings, controller ABI and video code are not edited.

Reviewable overlay:
`overlays/openmw-0.51.0/wp1383-ps3-controller-stick-release.patch`.
The actual source copies are in
`artifacts/diagnostics/wp1383-controller-release-source-v1/{control,candidate}`.
ROOT still contains WP1350; never build it directly.

## Verification

The host regression compiles the exact original/candidate axis routing and GUI
axis handler bodies against real ICS controls/channels. Settings and window
flags are test boundaries; no real MyGUI window or SDL device backend is used.
The original reproduces nine failures: all four stick releases after a modal,
consumed nonzero input, controls-disabled release/nonzero input, controller-
disabled release, and near-zero modal release. The candidate passes all 25
checks under ASan/UBSan. Cursor movement/release, right-stick scrolling, trigger
hysteresis, POV zoom filtering, rebinding delegation, device isolation, normal
world input and deadzones retain their expected behavior. Actual device
rebinding, disconnect/reconnect and physical controller behavior are not accepted
by these host tests.

The first harness attempt stopped at compilation because its ICS channel setup
omitted the required direction argument. After correcting that harness call,
`wp1383-controller-release-host-v2` passed. No product-code change was made in
response to this harness failure.

Native control compilation reproduced the shipped controller object exactly:
`f77c13b044bc52008bc494a734885c4958ac32dec5482699fb8d1c1d26f72d61`.
It matches the original library member, which WP1379 retained in its linked
archive. The corrected object is
`c781017069bd37ac422bcaa776a394f2d0c00147683ff913deb2cc2920ea325c`.
All 500 dependency paths are unchanged; only this source's bytes differ.
Temporary source overrides and all protected inputs were restored.

The link adds this one controller object to the existing 42 selected objects;
all 42 retain their exact identities. All three previous archive controls
reproduce exactly, with only the engine archive changing for the new object.
The independent audit rehashes 4,762 files and verifies dependencies, retained
sources, archive records, link command, shared main-camera clear context,
restoration, final artifacts and all 585 PS3 imports. No additional rendering
work or distant-land settings are introduced.

Boot isolation applies the established 152 fixed-length data-string changes.
Independent reconstruction confirms all five executable sections are unchanged
by isolation and the expected 148 compiled probe paths are handled. Fresh
profile/startup names are **W1383**; New Game, GPU progress and RSX wait traces
remain w1375, w1374 and w1372 respectively. Private capture suffix is `.w1383of`.

## Candidate and evidence

- Native identity: `artifacts/diagnostics/wp1383-controller-release-nativepack-v1/candidate-identity.json`,
  SHA-256 `11dcba764a4460911e4a062d897a704194c377b3a174c357254c5672ce2df912`.
- Isolated runtime: `artifacts/diagnostics/wp1383-controller-release-isolated-nativepack-v1/EBOOT.BIN`,
  SHA-256 `bcef0579241882a91bb57317664b1297e0e1bf082c1fdb74e691fedf744e378a`.
- Isolated linked ELF SHA-256:
  `42e3b25b264936190b07f2558928a593d7c1aca80c0f4af6ba3c7eddd3a379a5`.
- `reports/renderer/wp1383-controller-release-native-audit-v1.json`.
- `reports/input/wp1383-controller-release-isolation-v1.json`.
- `reports/input/wp1383-controller-release-summary-v1.json` pins source, host,
  compiler, native audit and isolation evidence.
- Link and isolation derivation reports reproduce all four generated tools.

All work is terminal: host attempt 58345/runner 3548, corrected host 8110/runner
25656, native compile 19833/runner 14140, link 63868/runner 37380 and audit/isolation
12879/runner 34656. Shared leases are released, a fresh lock probe succeeded,
no RPCS3 process was present, and MAG was notified. No emulator was launched in
this turn. Unrelated WP1182 edits and old scratch are preserved.

## Next runtime check

Compare the shipped WP1381 v2.46 executable with the corrected candidate in the
same ordinary controller scene. After observing gameplay, hold movement/look,
open a normal menu while still holding the stick, release in the menu, then
dismiss it. Observe the world without further input to detect continued drift.
This needs a bounded external pad action that can press a menu button during a
stick hold; the existing helper neutralizes every standalone command. Preserve
its host-authored command/receipt contract, owned-window captures and no live
guest-log/memory reads. Test the correction in-game before packaging it.

Then continue the ordinary release-papers/save/reload route and controller
tutorial wording. The existing "Right Clicking" and mouse-look prompts remain
open. Latest install-over package remains **WP1381 v2.46**. Neither physical
New Game nor 3D freeze is confirmed fixed; inspect fresh hardware traces when
available and do not repeat the pending installed engine-log request. Full
stereo timing, maps, FPS, Move and all remaining port requirements stay open.
