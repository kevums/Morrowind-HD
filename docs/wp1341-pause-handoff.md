# WP1341 safely paused for owner HDD reset

Historical pause record: the owner subsequently said `resume`. Work resumed,
the fresh WP1339 baseline audit and WP1341 forwarding host test passed, and
the diagnostic-only native build started. Follow `wp1341-large-allocation-trace.md`
and `current-handoff.md` for current progress; the pause below is no longer active.

The owner requested a safe pause before resetting the HDD. No WP1341 host test,
native compiler, linker, finalizer or RPCS3 runner has been started. All read-only
WSL commands completed. Do not resume work until the owner resumes it.

Production remains the restored and reverified WP1339 baseline. HEAD b495ef19
records WP1340's rejected cache-only cleanup experiment. No hardware package
was promoted; WP1312 v2.37 remains the hardware package.

WP1341 has three uncommitted, unbuilt diagnostic files only:
- tests/renderer/native_large_alloc_trace_wp1341.cpp
- tests/renderer/test_large_alloc_trace_wp1341.cpp
- scripts/check-large-alloc-trace-wp1341.sh

These trace six allocation entry points during the first 1-15 nearby terrain
frames, bounded to 64 requests of at least 1 MiB. They forward the original
calls and record caller return addresses. No production sources were changed.
The forwarding/gating host test has been written but NOT run. No native build
or audit tool exists for this experiment yet. Review the source before resuming.

Read-only findings from CLOSED evidence:
- WP1339 also makes the two 0x4e0000 (5,111,808-byte) allocations seen in WP1340.
  Both succeed in WP1339, then are freed about 0.76 seconds later.
- The work falls in viewer updateTraversal. WP1339 engine sample 3/frame 190
  reports update_us=768545; WP1340 sample 3/frame 193 reports 8561 after the
  second allocation fails. The higher-level allocation caller remains unknown.
- The actual game link uses -B and -L pointing to
  /home/kevums/.cache/openmw-ps3/wp962-128k-heap-region-runtime-prefix,
  whose librt.a SHA is 5b8759f213fcbc44e18678c56f4e49c014804fe81bd4998a52cf788341520201.
  Do not analyze the default SDK librt.a as the linked implementation.
- That override is built by scripts/build-batched-64k-heap-runtime-prefix-wp962.sh,
  applying WP535 early-init, WP600 64-KiB-page and WP962 128-KiB-region patches
  to PSL1GHT commit e965e3d895e13f4d6118e14556e7791967060ce6.
- OSG Viewer::updateTraversal is at src/osgViewer/Viewer.cpp:1142 in the pinned
  a827840baf0786d72e11ac16d5338a4ee25779db source. Existing timing narrows the
  phase but does not identify which callback or update operation allocates.

No emulator slot is held. MAG was previously notified of WP1340 release;
its independent PS3 server/DNS and any unrelated emulator must remain untouched.
