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
- [ ] sol00:02D5D2 - The Spirit suggests collecting the reward after Alfred leaves - The honorific departs from the Spirit's established bare-name voice - Alfred's gone off already, so let's go get our reward at the guild!
- [ ] sol00:02DBDE - The Spirit suggests returning to Alfred - Same honorific inconsistency as 02D5D2 - %PN10, maybe it's about time we went back to see Alfred.
- [ ] sol00:05435C - The leader's death ends the adventure - The translation merges two separately highlighted phrases, losing the original emphasis on cause and consequence. - Being the leader is a big responsibility! If %P1the leader dies in battle%P0, %P1the adventure is over%P0!
- [ ] sol00:05C6C1 - The Liuresia temple guard is waiting outside the guild - Calling the client a soldier immediately after identifying him as a Temple Guard makes the quest directions less consistent. - The temple guard who put in the request is waiting outside the guild in Liuresia. Off you go!
- [ ] sol00:0039CB - The once-inexperienced adventurer's journey is ending - The abrupt instructional "When ready, talk" breaks the reflective first-person voice at the emotional close of the quest log - So ends the journey of a once half-baked adventurer. Let's see the World Tree reborn. When we're ready, let's speak to the moon priest.
- [ ] sol00:003A89 - Defeated the evil dragon alongside the hero, supposedly - "A hero" weakens the reference to Graham and the joke about who actually deserves the credit - Beat the dragon with the hero (?)
- [ ] sol00:003E2E - Met the fire priestess Panini - Omitting her elemental affiliation makes this introduction less informative than the corresponding introductions for Holto and Camilla - Met fire priestess %PN09-sama
- [ ] sol00:086994 - Bread closes his request after insisting that he is fine - "That's the end of my request. Thank you." loses his familiar warmth immediately after a painful confession - Well, that takes care of my little job. Thanks, %PN10.
- [ ] sol00:03D081 - The older boy admits the house is their secret base - The plate changes from Feisty Boy to Feisty Child for this one admission. Keep Feisty Boy throughout. - Ngh... This is... This is our secret base!
- [ ] sol00:0BE6BB - Danish or Cornet wants to know everything about Folia - "I must know all!" sounds more like Croque than either protagonist - I wanna know everything!
- [ ] sol04:09B7E8 - Muffin begins his declaration of love at first sight - The choice ends on the nearly meaningless "when I", giving little indication of the romantic option - %PN09-sama, I fell...
- [ ] sol04:09B951 - Muffin declares that he fell in love at first sight as deeply as he loves money - "I came to love you" weakens the instantaneous infatuation and the buildup to his financial punchline - %PN09-sama, I fell in love with you the instant I saw you! I love you every bit as much as I love money!
- [ ] sol04:0A1F72 - Pudding asks for a reminder about the blessing - "A blessing, was it?" sounds unusually genteel for Pudding - What's this blessing?
- [ ] sol04:0A210B - Pudding demands an explanation of the Moon oracle's blessing - The genteel opening carries through into her spoken line - What's this blessing? The Moon oracle's blessing or whatever? What's that supposed to be?
- [ ] sol04:0A6255 - Bread is overcome by the news of the oracle's death - "O-of all the things to happen" sounds like frustration over an inconvenience and weakens his rare moment of genuine shock - Wh-what...! Oh, no... I-I can't believe it...!
- [ ] sol04:0A9A3D - Bread gently reassures the Spirit about finally discovering its identity - "Isn't it nice to know about yourself?" sounds clinical and loses his easy warmth - Never figured you for... the Spirit of the World Tree Fruit. Still, it must feel good to finally know who you are, huh?
- [ ] sol04:0AAD49 - Cornet worries whether she can shoulder the responsibility - "Will someone like me be okay" sounds more concerned with her own safety than her ability to save the world - Whoa, that's a big job... C-can someone like me really pull it off...?
- [ ] sol04:0ABF4D - Bread gently encourages a devastated Folia to move forward - "Moping around forever" sounds dismissive of her grief and self-blame - Come on, Folia, let's go. It's not like you to let something keep you down for long.
