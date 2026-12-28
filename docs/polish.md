# Polish

Small things to settle in phase 7 (its gate wants every box ticked). The story pass adds its Minor findings here.

## Labels cut short by their field (D4: no abbreviations, engine first)

- [ ] Equipment slot labels, 5 cells (tables:0530FF 053120 053136 05343E 053453 053461): "Wpn", "Shld", "Acc" -> Weapon, Shield, Accessory. Move the item name right, or draw the label on its own row.
- [ ] Stat labels, 10 cells (tables:0533F0 0533FB 0535B7 0535C8): "Magic Atk", "Magic Def" -> Magic Attack, Magic Defense.
- [ ] Menu tabs, 9 cells, and headings, 10 cells (tables:052F1F 0530F2 0531B5 0532A7 0532ED): "Arrow", "Team", "Orders" -> Arrow of Light, Team Skill, Register Orders.
- [ ] Image button, 6 cells (tables:0533C6): "Image" -> Switch Image.
- [ ] EBOOT labels in 3-byte slots (eboot:08941820 0894182C 088F767C): "Mag", "Res", "Shd" -> Magic Attack, Magic Defense, Shield. Needs the string moved and its references patched.
- [ ] EBOOT short labels: 08944450 "Team" (Team Skill), 08944164 "Leader" (Leader Skill), 08944190 "Call" (Call Allies), 088F6100 "Pending" (Unsolved), 088F61D4 "Unknown" (Not learned).

## Strings the code copies at a fixed length

- [ ] EBOOT strings copied with the Japanese length hard-coded (seen at 088A3458 and 08847990) lose their end or their NUL when the English is longer. Known rows: 088F606C 088F6100 088F6108 088F6120 088F765C 088F7670 088F767C 088F768C 088F76A0 088F76C4 088F76D8 088F76E0 088F76E8 08944170 08944178 08944180 089441B4 08944440. Find the rest with `mips.py xref`, then patch each copy.

## To see in the game

- [ ] sol03:0B08A0 keeps the original's stray % ("%%P0"): does a % show?
- [ ] Field buttons (texture 1636_0) with the circle icon drawn over them, and the 1648_0 messages (their sprite cells were not found; 14-pixel rows assumed).
- [ ] tex01.pak.gz grows because edited textures are stored uncompressed: does it still load?
