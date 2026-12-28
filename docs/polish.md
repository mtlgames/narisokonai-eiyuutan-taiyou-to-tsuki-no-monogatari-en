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
- [ ] sol02:0B85D0 - Danish and Cornet immediately propose pursuing the kidnappers - "Chase Folia" makes Folia sound like the fleeing culprit - We have to go after her!
- [ ] sol02:0B866A - Danish and Cornet immediately propose pursuing the kidnappers - Match the revised choice - We have to go after her!
- [ ] sol02:0BCBE4 - Muffin sympathizes with Folia's loneliness - The Japanese explicitly uses Folia-san here, but the English style reference assigns Muffin Folia-sama - Folia-sama, how lonely...
- [ ] sol02:0BCD02 - Muffin sympathizes with Folia's loneliness - Match his prescribed form of address and the revised choice - Folia-sama, how lonely... you must have been all this time.
- [ ] sol04:0ADF54 - Roll praises Cornet - The missing exclamation point makes this one response noticeably flatter than Roll's other praise choices. - Good job, %PN05-chan!
- [ ] sol04:0AE34C - Roll enthusiastically backs Pudding's hunch - The choice reads as a disconnected cheer for Pudding instead of the beginning of Roll's reassurance at 0B06A1. - Yeaaah! %PN06-chan's...
- [ ] sol04:0BC36D - Holto insists the vampires have died out without their food - Making "food" explicit would strengthen the later joke when the heroes realize they qualify as 'food' themselves. - Hmph! What is there to fear!? Fresh blood is their food, and they have been sealed away without it for 15 long years! Surely they have died out by now!
- [ ] sol04:0BE70E - Jokia explains what qualifies the fruit to sprout - The opening misreads the fruit as an introductory "In truth," leaving two successive pronouns without a clear subject in this optional explanation. - Only with the Moon oracle's blessing does the fruit earn the right to sprout into a World Tree. Without that blessing, it will never grow into one.
- [ ] sol05:0B3221 - Bread boasts that the priest regretted picking a fight - Repeating "sorry" and "regretted" makes his suave boast unnecessarily labored. - Heh. We made him sorry. He picked the wrong people to mess with.
- [ ] sol05:0B6C8E - The senior adventurer wants to start over with his junior partner - "My junior" sounds unnatural and weakens the reciprocal partner gag at 0B6F21. - I'm going to take my junior partner on a journey and start over from scratch... Honestly, where's that scatterbrain wandered off to now!?
- [ ] sol04:0C4EC8 - Savarin respectfully acknowledges Folia's efforts before instructing the leader - "You have my respect" sounds like a fresh declaration of esteem rather than the knight's customary greeting. - Folia-sama, thank you for your tireless efforts! %PN10, in my absence, never let down your guard. See that you protect Folia-sama well.
- [ ] sol05:0D5BAA - Bread suggests stepping outside - Restore his easy conversational delivery and match the choice. - He gives me the creeps... How about we step outside for a little fresh air?
- [ ] sol00:017A88 - Ingredient acquired - "Another" assumes a previous ingredient has been collected, which the Japanese leaves open - Ingredient! GOT iiiit!
- [ ] sol00:017CD3 - For now, ingredient acquired - The same assumption could contradict the first pickup - For now... Ingredient! GOT iiiiiit!
- [ ] sol00:017E24 - Hooray, ingredient acquired - The same assumption could contradict the first pickup - We did it! Ingredient! GOT iiiit!
- [ ] sol00:06A28C - Down the stairs and away from the port - The added choice opening makes the leader repeat the entire direction, switching from "port" to "harbor" mid-thought. - Down, away from the port... We take the stairs......
- [ ] sol03:0986CD - The intruders could have avoided meeting the guardian by standing still - The imperative followed by a past counterfactual makes the first version of the puzzle hint awkward - Fools! If you'd kept still, we'd never have met!
- [ ] sol03:0A749E - Zelf wishes Panini success in finding the World Tree fruit - The opening exchange uses "the fruit" before establishing the term in this scene - Not at all! Please, think nothing of it. To have been of help is our greatest joy. I pray with all my heart that you find the World Tree fruit.
- [ ] sol03:0A89ED - Folia introduces the Spirit as a traveling companion who cannot explain its own appearance - Repeating "friend" makes Folia sound unnaturally detached from someone she treats affectionately - A dear friend who's traveling with us in search of the World Tree fruit. Even our little friend doesn't know why, well... why this is how things are...
- [ ] sol05:0CD325 - The Spirit repeats that he had fun six times - The past tense restores the farewell echo, but two repetitions are missing - It was fun it was fun it was fun it was fun it was fun it was fun
- [ ] `eboot:088F63E4` - Fond of cats - "Catty" suggests spitefulness and loses the animal-loving characterization. - Cat-Loving
- [ ] `eboot:088F63EC` - Fond of dogs - "Doggy" describes resemblance rather than affection. - Dog-Loving
- [ ] `eboot:088F65E4` - Fond of dogs - Repeat the corrected descriptor consistently. - Dog-Loving
- [ ] `eboot:088F65F0` - Fond of cats - Repeat the corrected descriptor consistently. - Cat-Loving
- [ ] `eboot:089401A4` - The wind priest's double - The generic "Priest's Double" drops the elemental affiliation distinguishing Zelf from the other priests. - Wind Priest's Double
- [ ] `eboot:08943784` - Savarin warns against underestimating any enemy - "No foe is weak!" changes a knight's tactical warning into an absolute claim. - Respect every foe!
- [ ] `tables:04639B` - The legendary knight's treasure and sacred relic of the Land of the Tree - "Fabled knight's own tree sacred relic" obscures the Sun Sword's provenance. - Legendary knight's%Ksacred Tree relic
- [ ] `tables:09000D` - For an old companion's daughter... - Dropping the trailing pause loses the hesitation introducing Bread's personal quest. - For an old friend's daughter...
- [ ] `plate:世界樹の実…` - The World Tree fruit... - The missing pause flattens a moment of apprehension during the Valda sequence. - World Tree fruit...
- [ ] niko:000932 - Danish praises the leader by name - The personal acknowledgment disappears. The corresponding line at niko0000:00093C supplies the leader variable and stronger Danish phrasing. - %PN10, you're everything a leader oughta be!
- [ ] niko:000C54 - Danish is glad this particular person leads the party - The leader's name disappears again despite the corresponding version at niko0000:000C57. - Man, I'm glad %PN10's our leader!
- [ ] niko:00BFFF - Auguste wishes eternal life to his revolutionary comrades - The closing fragment loses the force of his final exhortation. - Long live the Rebel Army! Comrades of the revolution, live forever!
- [ ] sol00:0039CB - Talk to the moon priest when ready - "Go to" drops the explicit instruction to speak to him to advance the story - So ends the journey of a once half-baked adventurer. Let's see the World Tree reborn. When we're ready, let's talk to the moon priest.
