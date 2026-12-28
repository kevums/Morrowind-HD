# WP-020 Endian Fixture Validation

Status: native-host and forced-big-endian tests passed; PPU compile passed; real PS3 hardware not tested

The same 98-byte synthetic little-endian fixture was parsed and reproduced by both the native-host policy and the
simulated big-endian policy. Both emitted byte-identical semantic JSON and the same canonical semantic SHA-256:

`7cda9da9462cfaba8704a39c46d7595f8fff7d4ce7734990e772e00e45e07655`

## Coverage

- signed and unsigned 8-, 16-, 32-, and 64-bit integers;
- IEEE-754 float and double;
- binary16 payload bits;
- 16- and 32-bit indices;
- explicit RGBA8 channel bytes;
- cache magic, schema, host-endian marker, 32-byte content identity, and converter version;
- truncated-read, undersized-write, and invalid-marker rejection.

## Commands

```sh
scripts/test-endian.sh
PS3DEV=/path/to/pinned/ps3dev scripts/test-endian-ppu-compile.sh
python3 tools/audit_endian.py
```

The host build used GCC 13.3.0, CMake 3.28.3, and Ninja 1.11.1 on Ubuntu 24.04 under WSL2. The same test translation
unit compiled to a Cell PPU object with the pinned GCC 13.2.0 toolchain; that is compile-only evidence, not a runtime
claim. The complete structured result is in `reports/endian/fixture-validation.json`; the source-risk inventory is
in `reports/endian/openmw-endian-audit.json`.

## Evidence boundary

This proves the new primitive framework and forced-endian test mechanism on the host. It does not yet prove ESM,
BSA, NIF, save, cache, RSX, or SPU paths on real PS3 hardware. Those claims require format-specific fixtures and,
where RPCS3 cannot settle behavior, a supplied hardware test package.
