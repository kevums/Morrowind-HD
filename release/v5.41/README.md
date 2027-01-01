# Morrowind HD 5.41 release record

## All Mods installer

Use **Morrowind-HD-PS3-v5.41-All-Mods.pkg** for the complete 5.41 mod set. The package includes the same overlay files and 5.41 executable as the local full build. The six base GOTY master and archive files, other original Data Files, cinematics, PSReal pairing, saved Lua state and animated XMB media are supplied separately or remain on the console. The release includes a SHA-256 checksum and a file-by-file payload manifest. The [main installation guide](../../README.md#install-and-launch) shows where to put the GOTY files.

## Historical installer verification and restoration kit

The earlier standalone PS3 PKG was built from the cumulative 5.41 manifest and the 5.40 executable used by 5.41. The executable was matched against the original link record. The finalized installer was read back and all 453 files were compared to their expected payload. The XMB title remains Morrowind HD under OMWP00010.

- [Download checksums](SHA256SUMS)
- [Package file inventory](PKG-PAYLOAD-SHA256SUMS)
- [Optional local overlay inventory](OPTIONAL-OVERLAY-SHA256SUMS)

The standalone release omits the original game data, cinematics, XMB audio and animated media, third-party content without a release decision, and console-specific configuration. The Morrowind HD wallpaper at the top of the repository is the project's own release artwork.

In RPCS3 0.0.42, Package Manager installed the standalone PKG in an isolated profile. The title then loaded all three masters from separately supplied GOTY data and reached the main menu. The earlier complete disc-folder build also reached the main menu. A physical PS3 and an extended gameplay session remain untested for this standalone installer.

The release includes the optional PlayStation Real 5.39 Windows companion and the previously built Intel and Apple Silicon macOS companion archives. The macOS builds use their original version labels.

Use the [Mods Enabled restoration kit](MODS-ENABLED.md) to restore the historical mod collection from a local 5.41 title backup. The helper checks each exact overlay file and stages a USRDIR tree in a new directory. Copy its contents into the installed title after the base game launches. Run the command from this directory with Python 3.11 or newer.

```text
python stage_local_overlays.py <local-5.41-title-backup> <new-overlay-output>
```
