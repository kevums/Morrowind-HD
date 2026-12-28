# WP-545 single-RSX-context handoff evidence

WP-545 removes the renderer's second RSX allocation. The pre-game display now
uses the renderer-sized 32 MiB host arena, releases only its frame buffers, and
transfers a typed context handle to `RsxRenderDevice`. Standalone probes still
initialize their own context; the complete shell adopts the transferred one.

Both pinned RPCS3 static interpreters log exactly one `0xf900000` RSX memory
allocation. Schema 5 then reports every readiness field as one, all three
native marker files are present, and the surface is 1280x720. This proves the
single context, device, sink, first frame lifecycle, pre-game binding, and
complete shell-ready boundary. The old entry marker is now written only after
that complete predicate, so it is no longer the WP-540 false positive.

## Exact diagnostic artifact

The v0.78 diagnostic debug ELF is 979,022,352 bytes with SHA-256
`9a002e789ca053838d67d26df3b548d61c3154b3c72f1dbb436af798ab4f9de0`;
an immediate no-op rebuild matched. The exact EBOOT is 18,336,416 bytes with
SHA-256 `b9f3c2371c023ff11e34100060aa882e9b432d37d8db1391b983de057d77a4c5`.
The finalized two-file diagnostic update is 18,338,032 bytes with SHA-256
`e7913bc6666e94c34428933118f01a5fc0880f28649fd86dae74aa7c7303e03e`.
The production cache was restored with pre-game automation disabled; its ELF
is 979,022,104 bytes with SHA-256
`637bdc26c2eb1c6ed9cad00f3b449f9cb0c147aef0114c03d368e6e08292375e`.

## Post-shell boundary

The result is complete shell readiness, not stable gameplay. RPCS3 0.0.30
reaches schema 5 at 17.834538 seconds and 0.0.42 at 18.142387 seconds. Both
then fault in `__libc_lock_acquire_recursive` during a temporary string free.
The executable contains the correct malloc-lock address in its GOT, but the
call arrives with `r2=0x031f1400` instead of Newlib's descriptor TOC
`0x031e1600`. The compiled `-19160` load therefore reads the wrong slot and
passes null. This is a cross-TOC call-handoff defect after shell readiness, not
an RSX failure.

The current runner deliberately separates `complete_game_shell_observed` from
`post_shell_stability_observed` and keeps the strict exit code at one when a
fatal line follows the schema-5 boundary. Gameplay and physical-console entry
remain unproved.
