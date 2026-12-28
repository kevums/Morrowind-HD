# WP-400 physical frame-packed check

This is the first checkpoint in the project that needs a real PS3 and 3D
display. RPCS3 has already completed everything it can: it executes the native
capability query but reports mode `0x81` unavailable.

## Before running

- Use a regular PS3 connected over HDMI to a television/display that supports
  PlayStation 3 720p frame-packed 3D.
- In PS3 display settings, enable 3D and set the current output to 720p. The
  probe deliberately refuses to switch from a different baseline so it can
  restore the exact ordinary mode safely.
- Install the finalized package:
  `artifacts/updates/wp400-v0.51-framepacked-preflight/openmw-ps3-wp400-v0.51-framepacked-preflight-update.gnpdrm.pkg`.
- Verify its SHA-256 is
  `19937b432e1ad5c42e75b5e755dc484b4306cb89f33c3082ded349da0b454a4a`.

## What to do

1. Start **OpenMW PS3 RSX Probe** from the XMB.
2. Watch whether the television explicitly enters its 3D mode.
3. The test image should remain visible for about 12 seconds, then return to
   ordinary 720p/XMB. Note whether the transition and restoration are clean.
4. If practical, take one photo/video showing the TV's 3D indicator and test
   image.
5. Retrieve these files from the PS3 with the FTP/file tool you normally use:

   - `/dev_hdd0/tmp/openmw_ps3_wp400_framepacked.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp400_framepacked.ppm`

6. Send back the two files plus a short note saying whether 3D engaged, the
   picture looked stable through the glasses, and 720p restored normally.

If the screen stays ordinary, goes blank, or fails to restore, do not keep
rerunning it. Report exactly what the display did; the text result may still
identify whether the capability query or mode configuration failed.

## Expected machine result

The text file should contain `passed=1`, availability greater than zero,
configured resolution `0x81`, surface `1280x1470`, eye size `1280x720`, eye Y
positions `0,750`, two eye passes, one stereo pair, one flip, and all Boolean
checks equal to one. The PPM should be 5,644,820 bytes and contain both eye
pictures plus the 30-row blanking interval. These checks do not yet certify
comfort limits or 30-pairs-per-second performance.
