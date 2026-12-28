# WP1312: controller reconnect lifetime candidate

The PSL1GHT SDL driver uses the physical port number as `SDL_JoystickID`, including
after disconnect and reconnect. SDL core retains detached handles until all
owners close them, and `SDL_JoystickOpen` returns an existing handle with the
same instance ID without reattaching it. Reusing that ID violates the core's
connection lifetime assumption. This is a plausible contributor to the owner's
physical timeout failure; it has not established that hardware failure's cause.

The candidate overlay allocates `SDL_GetNextJoystickInstanceID()` only when a
port newly connects. Retained ports keep their IDs, removal events name the old
connection, and physical port/player mapping stays separate. Device list
compaction still occurs before addition events. A failed `ioPadGetInfo2` query
preserves the previous topology.

`tools/check_psl1ght_connection_lifetime_wp1312.py` compiles the original and
patched driver's actual topology functions against mocked pad and event APIs.
The original fails fresh reconnect ID, 64 reconnect cycles and reinitialization;
the candidate passes all eight cases. This test does not compile SDL core or
simulate a physical Bluetooth timeout. Source and compiled driver object also
pass a PPU compile against the installed SDL/PSL1GHT headers.

Pinned original source SHA-256:
`2a76194e18f69d376a303dfe620f29d1b1e1bacd99e45031e10140cba474446f`.
Candidate source:
`3a9eed64089909572c917f52a0b0eb01ad9c2c88fdf3ad1092d64bcdf0966e6e`.
Host evidence: `artifacts/wp1312-controller-connection-contract-v2.log`.
PPU object/compile identity: `artifacts/diagnostics/wp1312-connection-id-ppu-v1`.
The first host attempt failed patch application; the corrected overlay was
regenerated with exact source context before the passing comparison.

An isolated candidate `libSDL2.a` is also prepared beside the object. All 148
members are compared byte-for-byte, and only `SDL_sysjoystick.o` changes.
Candidate SHA-256 is
`7f5b0d1b9a72ff75d7f7c61b03c49390c7d0f0f1170863c81089d8cf1016a6a4`.
Its original archive is
`03775cd2b1e5524d92386353895ed75905e71f9a27169e43dedbb5eb9bc78de7`;
the older WP480 manifest does not describe that current archive. The first
preparation attempt rejected this mismatch before writing anything. The current
driver object has no allocator import; the candidate imports the allocator,
which the existing SDL core defines. Details are in `archive-identity.json`.

The full SDL input-core test now reproduces the failure and verifies the fix.
`tools/check_psl1ght_sdl_core_lifetime_wp1312.py` builds the real SDL library
against each complete controller driver. Only ioPad is simulated; an unused
video bootstrap aborts if entered. The test deliberately retains one of two
owners when the controller disconnects, then reconnects the same port. The
original returns the old detached handle and loses button and axis input.
The candidate produces a distinct attached handle and both inputs work. All
11 candidate checks pass; the original fails the four expected reconnect checks.
Closing both owners releases the old handle in the harness. Report:
`reports/input/wp1312-sdl-core-lifetime.json`; passing log:
`artifacts/wp1312-sdl-core-lifetime-v5.log`.

Host setup failures are retained separately: v1/v2 could not resolve the unused
PS3 video bootstrap; v3/v4 hit a driver allocation crash caused by host dynamic
API renaming after public declarations, with implicit pointer-return declarations.
The host test now preincludes its generated host configuration and SDL's
internal header before the old driver's public headers, and treats implicit
declarations/pointer conversions as errors. Production PPU disables dynapi;
none of these host adaptations modifies the production source or archive.
The isolated reusable host cache is
`/home/kevums/.cache/openmw-ps3/wp1312-sdl-core-host-v1`.

OpenMW's controller manager enumerates existing controllers at construction;
the input wrapper also forwards later addition events. OICS opens on every
addition and overwrites its map entry for the same instance without closing a
duplicate open. Removal closes once. This is a plausible source of retained
ownership, but duplicate event delivery in the actual game has not been proven
by this harness; OICS is not compiled here. The SDL patch does not balance OICS
references, and the physical Bluetooth timeout remains unverified.

The candidate is not part of the earlier WP1311 executable. The
integration wrapper `scripts/build-openmw-controller-reconnect-wp1312.sh`
requires the passing full SDL report. It prepares the same cumulative OSG
libraries, then tries to reproduce the exact WP1311 raw executable using the
existing engine objects and original SDL archive. Only an exact SHA-256 match
allows a second isolated link substituting the candidate SDL archive. This
avoids a redundant rebuild while checking every linked engine input through
the reproduced executable. A mismatch requires a full rebuild. The source
wrappers retain their normal restoration checks.

Integration succeeded: the original SDL link exactly reproduced WP1311 raw
`09758f507388223b757820f4a216afe68aec74e34aa36254cc9f11983acccfc2`,
then the candidate link produced
`beed9ed2f4b0a1396f6a5656fdb435e6f5bbd193ea550fec2e8115927bc649f6`.
All 13 post-build restoration identities pass. The menu-isolated hardware EBOOT
is `e42cb50c41499840a05aaeffbc5854e165203c7436c26bd9cc342e655b384d76`.
Boot isolation preserves all five executable sections and the 147-probe
inventory, disables legacy automation/third-layer selection, and uses a fresh
WP1312 input record. The default WP1306 isolation still reproduces its prior
image exactly after the shared helper gained a package-number parameter.

The exact hardware image passes all 29 menu checks in closed RPCS3 evidence
`reports/runtime/wp1312-hardware-menu-rpcs3-0002` (175.522 seconds). An initial
run failed because its input sequence overlapped cold menu construction; the
repeat delays every action by 30 seconds. Options opens before and after
disconnect/reconnect. All three GOTY masters/archives load; no fatal or
CELL_ENOMEM lines; input profiles restore. The wrapper inherited base exit1
despite all checks passing, so it now explicitly exits zero on menu acceptance.

WP1312 v2.37 is packaged with 398 verified payloads and no owner game data or
save fixture. The six owner ESM/BSA files reverify unchanged. See
`docs/wp1312-hardware-check.md` for the package identity and physical timeout
test. Neither the SDL harness nor RPCS3 replaces that remaining hardware check.
