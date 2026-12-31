# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | disc layout, file types, boot flow | verified except where marked |
| [text.md](text.md) | encoding, event scripts and opcodes, `sol00.bin`, EBOOT strings, buffer limits | verified except where marked |
| [paks.md](paks.md) | `.pak.gz` table and compression, `phead.pak`, texture extraction | verified |
| [graphics.md](graphics.md) | every picture and movie with Japanese, and what to do with it | static sweep; marker tour pending |
| [debug.md](debug.md) | warps, scene list, string viewer, screen proofs | verified |
| [engine.md](engine.md) | EBOOT patches: condensed text, string copies, moved strings | verified in the emulator |
