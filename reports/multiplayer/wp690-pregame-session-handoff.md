# WP-690 TES3MP pre-game session handoff

WP-690 adds an explicit `SINGLE PLAYER` / `TES3MP` game-mode row to the native
pre-game page. Single-player remains the default. The 16-byte saved selection
advances to version 3 and stores the mode in a formerly reserved bit covered by
the existing CRC. Version 1 and version 2 records still decode and migrate to
single-player; unknown versions and reserved bits fail closed.

The portable input and page-renderer tests pass after covering mode cycling,
commit locking, persistence, corrupt records, and both legacy migrations. The
native automation now selects TES3MP deliberately before choosing the existing
CRT option and committing the launch transaction.

The cumulative OpenMW 0.51 Cell game-shell target also recompiles and links
with the v3 selection and the new durable session-mode marker.

The final GCC 13 Cell build passes RPCS3 `0.0.42-19745-2dc6cf01`: it renders 91
frames, saves all 16 bytes, publishes binding generation 1, and exports
`session_mode=1`, `handoff_ready=1`, and `openmw_runtime_bound=1`. Evidence is
in `reports/runtime/wp690-pregame-session-rpcs3-20260821`.
The saved record begins `4f4d504903001000`; byte 4 is version 3, byte 6 is
size 16, and byte 10 is `03` (right tracked hand plus the TES3MP bit).

This is the durable pre-game decision boundary for WP-685 transport. It does
not yet start that transport inside the game shell, edit a server endpoint, or
claim any gameplay/world synchronization.
