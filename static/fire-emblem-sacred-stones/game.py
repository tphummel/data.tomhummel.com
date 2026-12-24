"""Everything that differs between the two games. This file is for The Sacred Stones."""
TITLE = "Fire Emblem: The Sacred Stones"
SLUG = "fire-emblem-sacred-stones"
SAVE_FILE = "sacred-stones.sav"
ROM_NAME = "Fire Emblem - The Sacred Stones (USA, Australia)"
ROM_CODE = b"BE8E"
MARKER = b"AGB-FE9\0"          # name field at the start of the save
MAGIC32 = 0x40624
DECOMP = "FireEmblemUniverse/fireemblem8u"

# ROM file offsets. CHARS/CLASSES/ITEMS point at entry number 1 / 0 / 0.
CHARS, CLASSES, ITEMS = 0x803D64, 0x807110, 0x809B10
TEXT_TABLE, HUFFMAN_TREE, HUFFMAN_ROOT = 0x15D48C, 0x15A72C, 0x15D488
CHAPTERS, CHAPTER_STRIDE, CHAPTER_COUNT = 0x8B0890, 0x94, 0x4F
SUPPORT_TALKS, SUPPORT_STRIDE, SUPPORT_WIDE = 0x9ED10C, 0x10, True
NODES, NODE_COUNT = 0x2060B0, 29

# Save layout.
PLAYST_SIZE, UNIT_COUNT, CONVOY_COUNT = 0x4C, 51, 100
CONVOY_PACKED = True       # 100 item numbers, then 100 six-bit use counts
GAME_BLOCKS = [("playst", 0x0, 0x4C), ("units", 0x4C, 0x72C), ("monster", 0x778, 0x24), ("convoy", 0x79C, 0xB0),
               ("records", 0x84C, 0x460), ("chapters", 0xCAC, 0xC0), ("flags", 0xD6C, 0x1C),
               ("bonus", 0xD88, 0x4), ("world", 0xD8C, 0x24), ("dungeons", 0xDB0, 0x18)]
FLAG_BYTES = 0x19
RANKINGS, SOUND_ROOM, ARENA = 0x7190, 0x7224, 0x691C
ROUTES = {1: "Shared chapters", 2: "Eirika", 3: "Ephraim"}
# Meaning of each bit of byte 0x0E of the save header.
CLEAR_BITS = {2: "Eirika, Easy", 3: "Eirika, Normal", 4: "Eirika, Hard", 5: "Ephraim, Easy", 6: "Ephraim, Normal",
              7: "Ephraim, Hard"}
# The ranking tables, in the order the save holds them: route, then route again on Hard.
RANKING_ORDER = ["Shared chapters, Normal", "Eirika, Normal", "Ephraim, Normal",
                 "Shared chapters, Hard", "Eirika, Hard", "Ephraim, Hard"]
HAS_EASY = True
SOUND_TABLE = 0xA20E74       # Sound Room list: 16 bytes a track, ending at song -1
TACTICIAN = False          # the game records a tactician profile

# Button presses for the screenshots. Each starts from power-on with a fresh copy of the save.
_TITLE = "run 900\ntap START 6 240\ntap START 6 180\ntap A 6 120\n"
_FILES = _TITLE + "tap START 6 150\ntap A 6 90\n"
_LOAD = _FILES + "tap UP 6 40\ntap UP 6 40\ntap A 6 400\n" + "tap START 6 200\n" * 6 + "tap B 6 200\n"
_UNITS = _LOAD + "tap LEFT 30 30\ntap LEFT 30 30\ntap A 6 90\n"
SCREENS = [
    ("title", "Title screen", _TITLE),
    ("files", "The three files, with file 3's play time", _FILES),
    ("units", "File 1's unit list in chapter 10", _UNITS + "tap A 6 120\n"),
    ("stats", "Ephraim in file 1", _LOAD + "tap R 6 120\ntap RIGHT 6 90\n"),
    ("status", "File 1's chapter status", _UNITS + "tap DOWN 6 30\ntap A 6 180\n"),
]
