# WP-790 legal-triangle hardware handoff

WP-790 is ready for one clean physical-console run. It adds a durable native
world marker at
`/dev_hdd0/tmp/openmw_ps3_wp790_native_world_active.txt`, rebuilds the exact
runtime, stages the legal triangle against the hardware TES3MP endpoint
`192.168.7.5:25565`, and passes the complete strict gate twice in RPCS3.

Both static-interpreter attempts observed the official TES3MP startup response,
renderer handoff, OpenMW entry, generated content load, new-game/interior/cell
activation, 30-second engine-loop survival, stdout native submission, and the
new guest marker file. They completed in 55.67 and 55.883 seconds with zero
fatal lines. The durable file in both runs contains exactly:

```text
OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1 leaves=2 draws=1 mapped=1 submitted=1 geometry_uploads=1
```

The 18,562,352-byte EBOOT has SHA-256
`0f9707f35bd03eaf4f3bb40405b9148112ee9afc0b1cad77ac17706905517230`.
The physical handoff package is 20,991,232 bytes with SHA-256
`281b344054746aea186ca11b00113456583e9ce2c955ba59d0595d33a14ebcd8`.

The packager copied only the 359 files in the RPCS3-tested hash manifest. Five
runtime-created log/cache files that appeared beside the stage after testing
were unmanifested and therefore excluded. The decrypted raw PKG was verified as
359 files, 64 directories, and 423 total items. Full contents of the EBOOT,
hardware-endpoint config, generated OMWGAME, both skeleton aliases, triangle,
texture, and shadow settings were hash-checked inside the raw package. No
Bethesda content is present; the generated OMWGAME is the only packaged
game/mod-format file.

This is a full runtime-plus-fixture payload, so no base package is required
first. It installs over the existing `OMWP00010` title, so existing owner
configuration should be backed up and temporarily removed to keep the test
isolated. The exact install and one-launch collection procedure is in
`docs/wp790-hardware-legal-triangle-check.md`.

The package is ready for hardware, but no physical pass is claimed. The run is
specifically intended to determine whether the native submitted triangle is
visibly presented or whether a hardware-only RSX/process boundary remains.
