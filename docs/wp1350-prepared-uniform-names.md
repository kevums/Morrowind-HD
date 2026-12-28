# WP1350: prepared live-uniform query names

WP1350 removes repeated construction of fixed query names in the production
PS3 render-leaf bridge. Eighteen immutable strings initialize together on first
use; the renderer then passes them by reference. This covers fifteen scalar
call sites and both three-cascade shadow-name arrays. Typed float/int wrappers
also accept a string reference.

The live StateSet resolver body is unchanged. Uniform values and pointers are
not cached, so live edits, replacements, removals, type checks, OVERRIDE and
PROTECTED semantics remain intact. Lazy initialization avoids introducing
pre-main string construction. Other renderer behavior, nearby loading and the
short-fog/distant-off policy remain inherited from WP1349.

## Source and host verification

The preparer reconstructs the candidate from the exact WP1349 renderer and
reverses every transformation to verify the scope. A fresh WP1349 native audit
verified 2,661 files before the live source changed; its original renderer is
retained as an exact snapshot.

Real-OSG tests include the actual production renderer. They pass all 4,096
inheritance combinations, missing names and live value/type/replacement/removal
checks. All eighteen prepared names use zero query allocations after first
initialization. Six long names previously allocate on ordinary implicit string
construction; initialization allocates six times on the host. These are host
allocator measurements, not instrumented PS3 allocator counts.

The inherited untextured/particle pipeline, five first-person profiles,
primitive validation/cache and leaf-phase regressions pass. The first focused
test compilation exposed an untyped-null return in the test helper. Correcting
the lambda return type and rerunning only the focused test passes; the original
failed log remains evidence. The host seal covers 591 files.

## Native identity

The unchanged WP1349 renderer consumer reproduces exactly before compiling
the candidate. One of 34 controlled objects changes; the other 33, all seven
applied engine source copies and 45 protected originals are retained. The
unchanged engine and RSX archives reproduce byte-for-byte. Scratch archives
are removed after verification.

The native audit passes across 2,945 files. Finalization verifies 585 imports,
zero savres branches and all restoration checks. No allocation wrappers link
into the game.

* Native root: `artifacts/diagnostics/wp1350-uniform-names-nativepack-v1`
* Raw ELF SHA-256: `f625daeae481cfdaf3741809d5c5aa4a3e6f49831ad01558b671e7116609e897`
* Linked ELF SHA-256: `848b2bcc96554e18aab916b9d2e6d26ab919272d81210f397ed2ace6633e7da4`
* EBOOT SHA-256: `af0405ddbcdfd8dedba1441c9f17a2d26f83c9ecd141527d3cc40375f2eed0cc`
* Source: `reports/renderer/wp1350-uniform-names-source-v1.json`
* Host: `reports/renderer/wp1350-host-verification.json`
* Native: `reports/renderer/wp1350-native-candidate-verification.json`

## Runtime acceptance

The CLOSED run lasts 325.79 seconds with zero fatal/ENOMEM lines. Runner 25084
and tool session 98330 exit 0; configuration and input restore, the temporary
profile is removed, all 411 payloads plus six owner files pass the audit and the
shared lease releases. MAG is notified. Its heavy probe was terminal before
launch and its next population comparison was deferred until closure; its live
server remains active.

All eleven scene and four hand gates pass, with 256 valid timing partitions
and 32 nonempty hand records. The inherited generic menu-action gate remains
false in the original raw result; the direct-save fixture does not execute
those actions. Three losslessly converted, inspected captures show one, one
and two NPCs respectively; buildings, ground, smoke and HUD persist. The hand
and dagger appear in captures two and three. Water routing is present in every
sampled main pass, although this north-facing street view does not expose its
surface clearly.

Coverage remains identical to WP1349: 1,849 registered references, 142 residents,
141 near residents, zero eligible near omissions and 43 eligible far omissions.
Initial IDs, all 134 activation IDs, all seventeen update records' policy
fields, kind totals and nearest-dormant records match. No loading is blocked,
no object retires and the last available-memory reading is 13,213,696 bytes.
The one census at frame 208 costs 6,505 microseconds and changes observed heap
allocation by zero bytes.

After excluding readbacks and census, 250 ordinary frames per run give:

| CPU interval | WP1349 | WP1350 | Observed change |
| --- | ---: | ---: | ---: |
| Binding work, mean per entry | 79.402 us | 64.949 us | 18.20% lower |
| Lighting work, mean per entry | 77.095 us | 74.139 us | 3.83% lower |
| Rendering, median per frame | 115.129 ms | 113.450 ms | 1.679 ms lower |
| Whole engine, median per frame | 166.805 ms | 165.451 ms | 1.354 ms lower |

Different actor work and host scheduling prevent an isolated whole-frame
speedup claim. Settled world mean is slightly higher (1.366 versus 1.295 ms),
while median remains approximately 1.1 ms; the WP1349 source/cadence is retained.
The recorded main passes contain 150–259 draws, 43,757–49,936 source triangles,
1–8 repeated fingerprints, fifteen base terrain draws, forty-four blend draws,
one water draw and three sky draws. No stereo-eye work or fingerprint overflow
appears. Repeated fingerprints alone do not prove redundant rendering.

WP1350 is accepted as the rolling engine baseline. Its identity SHA-256 is
`b837ca7845250b6a29ee10ce3f6d7a9526ef64a253b47deb8e39110ea9411735`.
The initial native/assessment promotion fields remain false as pre-review
records; `reports/renderer/wp1350-runtime-review.json` records acceptance.
A final cross-platform evidence recheck passes across 6,493 files in
`reports/renderer/wp1350-final-evidence-seal.json`.
Hardware remains WP1343 v2.38. This checkpoint does not establish full nearby
parity, physical FPS or completion of the final display/Move/content requirements.

Next partition the largest remaining viewer rendering interval (22.52% of
measured render CPU) into culling/traversal, submission and synchronization
costs. Preserve nearby coverage and hands. Explicit creature/enemy visibility
evidence is still needed before full nearby parity can be claimed; distant
terrain remains disabled.
