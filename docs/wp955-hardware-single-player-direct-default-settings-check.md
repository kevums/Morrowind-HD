# WP955 physical single-player direct-default-settings check

Install and run only this package:

`artifacts/updates/wp955-v1.84-single-player-direct-default-settings/openmw-ps3-wp955-v1.84-single-player-direct-default-settings-update.gnpdrm.pkg`

SHA256:
`340967233201e7351b2ddac3bca11bc22396a5f6840ffcb0794c5df6a9e852cd`

It is an update for title `OMWP00010`, version `01.84`, and requires the
already-installed WP620 owner-content supplement. It contains all four
owner-provided branding assets and no Bethesda game data.

The package auto-selects DualShock 3, Single Player, 720p60, and presentation
filter OFF. Select **Start Game** once. The intended scene is
`Unknown Shipwreck, Cabin`.

Report exactly one outcome: cabin/world visible, black screen while the app
stays open, freeze, or return to XMB. If the cabin appears, stop there; do not
launch a TES3MP package afterward.

After the run, copy these files from `/dev_hdd0/tmp` if present:

- `openmw_ps3_wp954_defaults_settings_trace.txt`
- `openmw_ps3_wp954_parse_options_trace.txt`
- `openmw_ps3_wp954_exception.txt`
- `openmw-wp954.log`

The defaults trace is decisive even if the app still exits. Stage 3 records
the C++ filesystem metadata result; stage 4 records the native file-open
result; stage 5 records the byte count; and stage 11 proves all 483 settings
initialized. RPCS3 completed all 11 stages and presented the cabin with this
exact EBOOT, but that is not physical-PS3 proof.
