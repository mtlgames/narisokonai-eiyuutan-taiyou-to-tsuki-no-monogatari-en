# Archives: `.pak.gz`, `phead.pak`

All verified (`tools/pak.py`, `tools/recon_check.py`).

- A `.pak.gz` is a gzip of a pak: `u32 count`, `u32 0`, `count` x (`u32 key`, `u16 start`, `u16 kind`), then entries
  padded to 16 bytes. Entry offset = `start * 256 + (key >> 24)`. `key`'s low 24 bits and `kind`: not yet explained
  (**guess**: sizes), read them before rebuilding.
- Entry byte 0 = 0: stored. Else a token stream (decompressor 0x08813A40): token = type nibble, length nibble (+1),
  0-2 extra length bytes; types 0-2 literal, 3-5 byte fill, 6-8 two-byte fill, 9-B four-byte fill. Storing an edited
  entry raw (byte 0 = 0) is the easy way back, if the reader's buffers allow the size.
- 1,827 entries in 207 paks: 710 GIM textures, 708 GMO models (textures inside), 357 RIFF sounds, the rest data.
- **`phead.pak` holds a second copy of the pak headers** (196 of 208, concatenated; `tex01` first). A rebuilt pak
  must have its header rewritten there too.
- `.gmo` files are also on the disc loose and as `.gmo.gz` twins. Which copy the game reads is not known.
- Fill the texture tree: `tools/pak.py extract` on every pak, then `gim.py scan work/pakx work/gimsrc --out work/gim`
  (1,033 GIMs, 830 unique, all round-trip).
