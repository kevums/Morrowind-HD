# WP-775 legal empty-cell world boundary

WP-775 advances the exact WP-760 executable from the stable legal engine loop
into a deterministic interior cell. It does not claim a stable or presented
world frame. The RPCS3-only stage preserves EBOOT SHA-256
`2e1188928bc2fd931f28f1178f66f6f0277f611c266027fb7fa07d93b23bce7c`
and verifies all 353 source-manifest files before adding generated diagnostic
content.

The optional fixture is 5,207 bytes, contains 81 ESM3 records, and has SHA-256
`9f2cd984c43e43d229f2a65f50456927bc4ca540903eae367ad34cd8fad5f7b4`.
It adds one empty interior named `OpenMW PS3 Diagnostic Cell`, no references,
no cell geometry, and only the globals, typed game settings, magic effects,
class/race/player data, and skills required to enter it. It contains no
Bethesda or third-party content. Two 165-byte geometry-free NIF aliases supply
the required base skeleton names; both self-parse as a single `Bip01` NiNode.

## RPCS3 result

The final controlled run used RPCS3 `0.0.42-19745-2dc6cf01`, the LLVM PPU
recompiler, and the official TES3MP 0.8.1 server on `127.0.0.1:25565`. It
observed all of the intended startup boundaries:

```text
session_ready=True
renderer_handoff_ready=True
engine_entry_observed=True
diagnostic_content_loaded=True
Starting a new game
Changing to interior
Loading cell OpenMW PS3 Diagnostic Cell
new_game_start_failed=False
```

No missing GMST, MGEF, or frame exception remained. Providing the warned
`xbase_anim.1st.nif` alias changed neither the failing address nor the result,
which rules out that fallback as the immediate fault. The run then entered the
first world-render traversal, reported unsupported light state and rejected
legacy GL work, and froze on a null read at `0x01d670ac`. The 30-second
cell/world gate correctly remained red; a cell-load log is not a stable-frame
pass.

## Exact fault localization

The 983,095,000-byte debug ELF is the exact build behind the tested EBOOT: its
SHA-256 is
`76ea9bc6fd3430d9c6d1b59b2b777a50cec7d63befae59fa1ba47d408d736a0f`,
matching the WP-760 build report. Cell `ppu-addr2line` maps the failure and its
callers to:

```text
osg::Material::apply(osg::State&) const
osg::State::applyAttribute
osg::State::apply
osgUtil::RenderStage::drawImplementation
osgUtil::RenderBin::draw
osgUtil::SceneView::draw
osgViewer::Renderer::cull_draw
osgViewer::ViewerBase::renderingTraversals
OMW::Engine::frame
```

Disassembly at `0x01d66ffc` shows the PSL1GHT `Material::apply` fallback load a
function descriptor from `osg::State` offset `0x650` and indirect-call it. That
slot is the unsupported `State::Color` dispatch and is null. The saved link
address is `0x01d670ac`. This explains why the null access followed the first
material application even after the legal fixture had no remaining startup
dependency error.

Evidence is under
`reports/runtime/wp775-empty-cell-static-ppu-attempt-15` (ignored runtime
output) and is hash-pinned in the JSON report. The diagnostic stage is also
ignored and is not a package for hardware.

The next checkpoint is WP-780: extend the existing PSL1GHT native OSG
state-apply bypass to `Material::apply`, rebuild the cumulative EBOOT, and
require the same legal empty cell to survive the 30-second RPCS3 world-frame
gate. No physical PS3 test is requested yet.
