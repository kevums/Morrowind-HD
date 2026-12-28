# WP-889 SDL gamepad actions and Inventory UI certification

WP-889 moves the deterministic gameplay test from Lua-written controls into OpenMW's normal SDL controller consumer. A sentinel-gated PS3 diagnostic injects left-stick Y and Circle/SDL B events through `ControllerManager`; the ordinary package path performs no diagnostic file I/O or logging per frame.

The first v1.68 run moved the player 36.570 units, proving the SDL axis reached `A_MoveForwardBackward`, but Inventory exposed a real renderer gap. Its character preview uses premultiplied alpha (`ONE`, `ONE_MINUS_SRC_ALPHA`), which the native MyGUI bridge rejected as status 4. v1.69 adds that blend mode to the native packet contract and selects the matching RSX source factor.

The v1.69 static-interpreter RPCS3 run passes every inherited native-world, independent framebuffer-readback, owned-GOTY, and third-person gate. The SDL action pulse moves the player 35.999 units and returns the abstract axis to 0.5. Circle/SDL B then triggers `A_Inventory`, the builtin Lua UI enters `GM_Inventory`, and frame 360 presents afterward with 38 world draws. There are no diagnostic failures, Lua errors, void resets, `bad_alloc` lines, or fatal errors.

The distributable v1.69 package contains 353 files and 59 directories and contains neither diagnostic sentinel nor Bethesda content. The owner stage links the existing GOTY data without copying it.

This certifies the SDL/OpenMW controller-action consumer and Inventory renderer path in RPCS3. It does not yet certify the PSL1GHT raw-pad event source or a physical DualShock 3; that remains a later hardware check when emulator evidence can no longer answer the question.

There is still no user-visible in-game geometry result on the physical PS3. Kevin's hardware runs have not crossed the Game Start/XMB boundary. All world-draw and framebuffer claims in this report come from automated RPCS3 logs and readback evidence.
