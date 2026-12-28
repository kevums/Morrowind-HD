# WP-605 SDL GameController late-hotplug boundary

## Result

WP-605 connects the PSL1GHT pad backend to SDL 2.31's current joystick and
GameController surfaces. The v1.14 diagnostic runtime observes RPCS3's Pad 0
after OpenMW's startup enumeration, emits one SDL hotplug event, completes
`SDL_GameControllerOpen`, and remains live for the full bounded observation
without an emulator or guest fatal line.

The passing v42 controlled run lasted 176.003 seconds. A second v43 window
remained live for 328.712 seconds. Both requested and honored RPCS3's static
PPU interpreter, crossed the loader boundary, observed the native lifecycle
marker, produced `fatal_lines=0`, and restored the emulator configuration
byte-for-byte.

This is emulator evidence for the in-game late-controller-open path. It is not
yet a claim that a human observed a particular button move an OpenMW menu, nor
is it physical-console evidence. The pre-game launcher uses a separate native
pad path and therefore was never sufficient evidence for SDL input inside the
engine.

## SDL backend changes

- Register the PSL1GHT joystick driver in SDL's central driver table and use
  named callbacks matching the current `SDL_JoystickDriver` layout.
- Initialize the seven Cell pad ports instead of passing the legacy 127-entry
  storage limit to `cellPadInit`.
- Use `ioPadGetInfo2`, scan all seven port-status entries, retain the real PS3
  port for each SDL device, and read state from that port.
- Map Cross/Circle/Square/Triangle to SDL A/B/X/Y, with both sticks, D-pad,
  shoulders, triggers, Start, Select, L3, and R3 exposed through the automatic
  GameController mapping.
- Zero pad and hardware state, and convert unsigned 8-bit axes to signed SDL
  axes without a negative signed shift.
- Detect topology transitions, emit stable add/remove instance IDs, and log
  only transitions rather than every per-frame `ioPadGetInfo2` poll.
- Supply the non-null Steam-slot and device-path callbacks that SDL calls while
  opening a late controller.

The final SDL archive is built from pinned source commit
`ff728706388b4cfa0bd666e3a8897987e1400681`. Its SHA-256 is
`e129ffda205a64ec6d090167cec5ff399ec926f6389b711421ad65fa5a0a0fa1`.

## Root-cause ladder

1. v40 showed SDL initialize with no pads, then observe Pad 0 later. The
   previous backend updated its count but never emitted a hotplug event, so
   OpenMW's startup-only enumeration remained empty.
2. v41 emitted the late add event and reached `SDL_JoystickOpen`, proving the
   timing fix. It then froze at address `0x019bd83c` with a null read. Symbol and
   source correlation identified SDL's unconditional `GetDevicePath` call;
   the legacy driver table had left that callback null.
3. v1.14 supplies a stable per-port path (`PAD00` through `PAD06`). The same
   late topology transition completes without the v41 null call and stays
   active beyond both bounded observation windows.

OpenMW prints `Detected game controller` only in its constructor's initial
enumeration loop. Its late `SDL_CONTROLLERDEVICEADDED` handler instead forwards
the event to the input binding system, which calls `SDL_GameControllerOpen`
without printing that startup message. The v41/v1.14 comparison and the
resolved `SDL_JoystickOpen` fault are therefore the acceptance signal for the
late-open path.

## Runtime evidence

- Initial late-pad diagnosis:
  `reports/runtime/wp605-owned-goty-interactive-rpcs3-0042-interpreter-v40-pad-port-state-correctness`
- Hotplug event with null path-callback failure:
  `reports/runtime/wp605-owned-goty-interactive-rpcs3-0042-interpreter-v41-late-pad-hotplug`
- Passing controlled result:
  `reports/runtime/wp605-owned-goty-interactive-rpcs3-0042-interpreter-v42-required-path-callback`
- Passing extended hands-on window:
  `reports/runtime/wp605-owned-goty-interactive-rpcs3-0042-interpreter-v43-hands-on-xinput1`
- RPCS3: pinned 0.0.42, static PPU interpreter requested and honored
- Passing EBOOT SHA-256:
  `8c9d10752cce5d8dd2066a556807b99ead0c4a8527ef2b0109d1c9a69debc125`
- Finalized v1.14 package SHA-256:
  `f01a0dd3c9fe303bb5d45738091b9536d0d32d8740ee9b41d1bf71fd4c0ce2b7`
- Runtime files: 351; total payload files: 353
- v42 elapsed/fatal lines: 176.003 seconds / 0
- v43 elapsed/fatal lines: 328.712 seconds / 0
- Configuration unchanged: yes in both passing runs
- Topology log: one `old=0x00 new=0x01` transition per passing run
- Per-frame `Got info2` log lines: 0

The linked debug ELF SHA-256 is
`7929ebf9df5816d2cfacf02960740d1ceda959ff5962b8ed31af175684c2cc65`.
Its `.got` is 51,512 bytes (`0xc938`), below the 64 KiB Cell limit.

All committed inputs and packaged files remain free engine/tooling changes.
The runtime mounts the user's external GOTY data; no proprietary content is
copied into Git or the update package.

## Remaining boundary

Physical XInput button response in OpenMW still needs an explicit human
pass/fail report. Real DualShock 3 hardware, gameplay-cell input, expansion
gameplay, performance targets, and physical-console operation also remain
unproved.
