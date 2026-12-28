# ADR 0230: Support stock account authentication and park TES3MP

- Status: accepted partial emulator implementation evidence
- Date: 2026-08-26
- Work package: WP-1051
- Production target behavior changed: optional diagnostic account authentication

## Context

The first sustained exterior-actor attempts ended after only two or three
updates. The native renderer and A/B capture path were initially plausible
causes, but both the guest and the independent anchor disappeared on a
per-peer schedule approximately 60 seconds after connecting.

The stock TES3MP server's Lua login flow starts a 60-second `loginTime`
expiration after presenting its login or registration password dialog. A peer
that has not authenticated when the callback runs is kicked. The PS3 client
previously ignored `ID_GUI_MESSAGEBOX`, so the schedule could never outlive
that stock-server timeout.

## Decision

Add an optional `tes3mp-account-password` endpoint setting, the stock GUI
message codec, and the official TES3MP SHA-256 account-response transform.
When that setting is present, the diagnostic client automatically answers only
password dialogs with login id 1 or registration id 2. Logs record the action,
dialog metadata, whether a credential was configured, and whether a reply was
sent; they never record the password or derived response.

Keep the production boundary explicit: this is configuration-driven diagnostic
authentication, not a finished interactive PS3 login UI.

## Evidence

The codec self-test reproduces the expected response and round-trips the stock
dialog fields. RPCS3 run `wp1051-owned-goty-tes3mp-sustained-exterior-actor-
rpcs3-0008` then registers both peers against the unchanged stock server. The
anchor completes all six requested movement/stat epochs with zero malformed
packets or losses and is still active at its bounded end. The guest applies all
six epochs, remains alive for the roughly 371-second run, captures both native
readback pairs, and exits without `std::bad_alloc`, ENOMEM, or a fatal line.

The full WP1051 endpoint gate does **not** pass. Epoch 1 isolates ordinary actor
pixels, while the epoch 6 present/absent pair has no substantial coherent
component and is correctly classified as inconclusive. This result proves the
account/network repair, not sustained actor-pixel visibility.

## Consequence and boundary

Do not spend another iteration on that TES3MP-specific endpoint now. The user
has prioritized base Morrowind single-player, so the active gates become
ordinary launch and process survival, correct cabin/world presentation,
controller input, cell travel, save/reload, and sustained play. TES3MP remains
parked over the same shared engine implementation and can resume later from
this checkpoint.

RPCS3 remains implementation evidence only. This work creates no package and
makes no physical PS3 claim. Some possible wooden-door geometry was previously
seen by Kevin on hardware, but neither correct playable single-player nor
TES3MP start-to-visible-world is physically certified.
