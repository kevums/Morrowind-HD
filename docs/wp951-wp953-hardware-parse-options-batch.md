# WP951-WP953 ordered physical parse-options batch

These are update packages for title `OMWP00010`. They require the already
installed WP620 owner-content supplement. Each auto-selects DualShock 3,
Single Player, 720p60, and presentation filter OFF, then targets
`Unknown Shipwreck, Cabin`. Each contains `ICON0.PNG`, `ICON1.PAM`, `PIC1.PNG`,
and `SND0.AT3`; none contains Bethesda game data.

Test them in this exact order. Select **Start Game** once after each install.
If the cabin/world becomes visible, stop and report which package succeeded.
Otherwise note whether it returned to XMB, stayed black, or froze, then install
the next package.

1. WP951 v1.81 — baseline parse trace and exception capture

   `artifacts/updates/wp951-v1.81-single-player-parse-trace/openmw-ps3-wp951-v1.81-single-player-parse-trace-update.gnpdrm.pkg`

   SHA256: `c9dcfea9352f13e5db92962e55925ba63137a9e5199e60c9ce13cf538c6342f7`

2. WP952 v1.82 — explicit `/app_home` runtime paths and durable OpenMW log

   `artifacts/updates/wp952-v1.82-single-player-explicit-runtime-paths/openmw-ps3-wp952-v1.82-single-player-explicit-runtime-paths-update.gnpdrm.pkg`

   SHA256: `86e214142f0fa0a9293b2b0a12b44d26c3fbffffae9798f8dd119d83caba1c67`

3. WP953 v1.83 — explicit paths plus tolerant runtime-directory creation

   `artifacts/updates/wp953-v1.83-single-player-tolerant-runtime-directories/openmw-ps3-wp953-v1.83-single-player-tolerant-runtime-directories-update.gnpdrm.pkg`

   SHA256: `c3be961c1ea8080d4691ee800f9d82e899ca92d40610f6568594129401cc1dd3`

After the final attempted package, copy these two groups from `/dev_hdd0/tmp`:

- `openmw_ps3_*.txt`
- `openmw-wp95*.log`

The highest-priority new files are:

- `openmw_ps3_wp951_parse_options_trace.txt`
- `openmw_ps3_wp951_exception.txt` if present
- `openmw_ps3_wp952_parse_options_trace.txt`
- `openmw_ps3_wp952_exception.txt` if present
- `openmw-wp952.log` if present
- `openmw_ps3_wp953_parse_options_trace.txt`
- `openmw_ps3_wp953_exception.txt` if present
- `openmw-wp953.log` if present

The package-specific filenames survive later installs, so all three attempts
can be returned together. WP951-WP953 passed exact-runtime RPCS3 cabin and
framebuffer gates, but that is not physical-PS3 proof. This batch tests only
the open single-player start-to-cabin gate; it does not test TES3MP.
