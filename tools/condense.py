"""Which lines are drawn condensed (tools/engine.py reads the marker bytes), and how much a field holds that way."""
import re

import windows

SCALES = (30, 28, 26, 24, 22, 21)       # 32nds of the normal width
RESET = "\x10"
# Drawn by the firmware, typed by the player, a name the game copies elsewhere, or a box the engine wraps by counting
# characters: always full width.
PLAIN = {"save", "disc_title", "name_entry", "place", "hero_name", "name",
         "dialogue", "portrait", "choice", "battle_voice"}
# Fields whose string the game may follow with more text on the same line: end these at full width again.
COMPOSED = {"nickname", "speaker", "item", "inventory", "battle", "menu", "system", "job", "trait", "month", "command"}
EMBEDDED = re.compile(r"(?=%iM)")       # a slot label draws the equipped item's name through this code: full width again
# Groups whose field was measured in 7 px letters; every other in 8 px. Some screens draw the same field at 8 px, so
# the scale is always picked for 8 px letters.
SEVEN = {"hero", "hero_stats", "job", "trait", "stat", "equipment", "slot", "item", "inventory", "equipped", "help",
         "item_detail", "bestiary", "quest", "guild_title", "quest_detail", "quest_state", "system", "menu", "shop_label"}
# Fields whose width in pixels is not their limit in letters: the date takes 80 px before the timeline entry and the
# month is its first word; the item name stands 35 px after its slot label, which some screens draw 8 px a letter.
ROOM = {"month": 55, "slot": 40, "compare": 46, "button": 40, "nickname": 65, "command": 62}
PREFIX = re.compile(r"(?:%S~\d+|%S|%r|%%v|%v|#[0-9A-Fa-f]{6},\d,\d,|%L\w*|\*[01]?)*")    # the game reads a nickname's "*" at byte 0
BREAK = re.compile(r"(%%K|%K|\[0A\]|\n)")


def scale(cells, group, limit):
    """32 if `cells` fit a field of `limit`, else the widest condensed scale that fits them, else None."""
    if cells <= limit and (group not in ROOM or cells * 8 <= ROOM[group]):
        return 32
    if group in PLAIN:
        return None
    room = ROOM.get(group, limit * (7 if group in SEVEN else 8))
    return next((s for s in SCALES if cells * ((8 * s + 16) // 32) <= room), None)


def mark(row, text, token):
    """`text` with a marker before each line that is wider than its field. `token`: batches.TOKEN."""
    group = windows.group(row)
    if not group or group in PLAIN:
        return text
    limit = min(windows.limits()[view] for view in windows.views(row))
    parts = BREAK.split(text)
    for i in range(0, len(parts), 2):
        s = scale(windows.cells(windows.display(parts[i], token)), group, limit)
        if s and s < 32:
            start = PREFIX.match(parts[i]).end()
            tail = RESET if group in COMPOSED else ""
            body = EMBEDDED.sub(RESET, parts[i][start:])
            parts[i] = parts[i][:start] + chr(s) + body + tail
    return "".join(parts)
