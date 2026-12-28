# WP-780 legal empty-cell world survival

WP-780 closes the null-dispatch sequence that began at the first world-render
traversal in WP-775. The exact 18,561,776-byte EBOOT has SHA-256
`2138f0c8d78ed3de2877b69732e587a73c204e8f436400a31b9b9a469a7a3573`.
It loaded `OpenMW PS3 Diagnostic Cell` and passed the 30-second RPCS3
cell/engine-loop survival gate twice, with zero fatal lines in both runs.

The OSG overlay remains PSL1GHT-only. It bypasses the unsupported
`Material::apply` legacy color dispatch, forces OSG's VBO/VAO capabilities off,
and makes its generic vertex-attribute dispatcher a no-op because the native
PS3 draw bridge consumes the retained CPU arrays. The existing PS3-only
`Program::apply` and `Texture2D::apply` guards remain intact. The cumulative
patch applies to pristine OpenSceneGraph 3.6.5 commit
`a827840baf0786d72e11ac16d5338a4ee25779db` with zero fuzz and zero offsets;
desktop OSG behavior is unchanged.

## Boundary progression

The controlled attempts advanced monotonically:

1. WP-775 stopped in `osg::Material::apply(osg::State&)` on a null
   `State::Color` entry at `0x01d670ac`.
2. The Material-only WP-780 build removed that fault and advanced to
   `osg::VertexArrayState::generateVertexArrayObject` at `0x01e55ee0`.
3. Disabling unsupported VBO/VAO capabilities advanced to
   `VertexAttribArrayDispatch::enable_and_dispatch` at `0x01e54300`.
4. Bypassing the unavailable generic-attrib entries on PSL1GHT allowed the
   same legal empty cell to survive the required grace period twice.

The final two RPCS3 runs used the static PPU interpreter and the TES3MP test
endpoint at `127.0.0.1:25565`. Each observed:

```text
session_ready=True
renderer_handoff_ready=True
engine_entry_observed=True
diagnostic_content_loaded=True
Starting a new game
Changing to interior
Loading cell OpenMW PS3 Diagnostic Cell
cell_activation_observed=True
process_alive_after_grace=True
engine_loop_observed=True
fatal_lines=0
passed=True
```

Run 03 completed in 56.864 seconds and run 04 in 57.89 seconds. Their ignored
runtime evidence is under
`reports/runtime/wp780-material-state-empty-cell-static-interpreter-attempt-03`
and `attempt-04`; every evidence file is hash-pinned in the JSON report.

## Exact artifacts and limits

The 983,095,000-byte debug ELF has SHA-256
`94465f13ee8cfebd3833355c99a21fad6d0eb4d220d74aa440ba371464c87979`.
The rebuilt `libosg.a` has SHA-256
`71da1adab2e8bd623281581471aa96ecbc070a4fb82cf1127f7d2634a249455a`.
The finalized 20,982,864-byte RPCS3 package has SHA-256
`da20196a7feeefbfb2ee3ed6d0b0edaaac19c4df9d39f8248a69e267b09025b5`.
The package is retained as a build artifact but is not yet a hardware-test
target.

The legal WP-775 fixture is preserved byte-for-byte: 5,207 bytes, 81 ESM3
records, no cell references, no geometry, and no Bethesda or third-party
content. Therefore this checkpoint proves stable engine-loop survival across
the empty-cell world boundary, not visible world geometry or playability.
RPCS3 still reports unsupported light, fog, and light-model state plus legacy
GL errors. Those warnings are nonfatal in this geometry-free gate, but they
remain presentation work.

All 18 focused Python tests pass, Python compilation passes, the RPCS3 runner
passes PowerShell parsing, and all 353 package-source manifest hashes verify.
No physical PS3 test is requested yet. WP-785 should add deterministic legal
geometry and a presentation-aware RPCS3 gate before sending a package to
hardware.
