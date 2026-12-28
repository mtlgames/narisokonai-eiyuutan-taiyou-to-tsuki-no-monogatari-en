# Archives: `.pak.gz`, `phead.pak`

Verified by `tools/pak.py`, `tools/recon_check.py` and `tools/identity.py` unless marked otherwise.

- A `.pak.gz` contains a pak with `u32 count`, `u32 0`, then `count` records of
  `u24 key`, `u24 byte offset`, `u16 trailing padding length`. The table and each entry are zero-padded
  to 16 bytes. Subtract the padding from the distance to the next entry (or EOF) before decompressing.
  With this rule all 710 standalone GIMs match their internal lengths. The key's meaning remains unknown.
- Entry byte 0 = 0: stored. Else a token stream (decompressor 0x08813A40): token = type nibble, length nibble (+1),
  0-2 extra length bytes; types 0-2 literal, 3-5 byte fill, 6-8 two-byte fill, 9-B four-byte fill. Storing an edited
  entry raw (byte 0 = 0) is the easy way back, if the reader's buffers allow the size.
- 1,827 entries in 208 paks: 710 GIM textures, 708 GMO models (textures inside), 357 RIFF sounds, the rest data.
  `pak.rebuild` re-encodes unchanged entries using their original runs and recomputes offsets and padding.
  `pack_gzip` keeps the filename and timestamp, reuses the original DEFLATE stream for matching data,
  and writes a fresh CRC and size. Changed data uses zlib level 6. Growth is unit-tested only.
- **`phead.pak` holds 208 concatenated headers**, without alignment padding. All match headers on disc,
  but some repeat. Only 196 of the 208 pak files have a matching header in this sequence. The 12 exceptions
  are `ms01`, `ms02`, `ms07`, `ms26`, `ms40` and `ms42` through `ms48`. `pak.rebuild_phead` takes a mapping
  from old header bytes to new ones. The survey's `tex01` header is unique and first. Before changing
  an archive with a shared header, verify its slot in the loader to avoid changing every copy.
- `.gmo` files are also on the disc loose and as `.gmo.gz` twins. Which copy the game reads is not known.
- Fill the texture tree: `tools/pak.py extract` on every pak, then `gim.py scan work/pakx work/gimsrc --out work/gim`
  (1,033 GIMs, 830 unique, all round-trip).
