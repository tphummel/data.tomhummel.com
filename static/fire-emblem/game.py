"""Everything that differs between the two games. This file is for the first Fire Emblem."""
TITLE = "Fire Emblem"
SLUG = "fire-emblem"
SAVE_FILE = "fire-emblem.sav"
ROM_NAME = "Fire Emblem (USA, Australia)"
ROM_CODE = b"AE7E"
MARKER = b"AGB-FE7\0"
MAGIC32 = 0x30317
DECOMP = "MokhaLeee/FireEmblem7J"

CHARS, CLASSES, ITEMS = 0xBDCE4C, 0xBE015C, 0xBE222C
TEXT_TABLE, HUFFMAN_TREE, HUFFMAN_ROOT = 0xB808AC, 0xB7D71C, 0xB808A8
CHAPTERS, CHAPTER_STRIDE, CHAPTER_COUNT = 0xC9A200, 0x98, 0x31
SUPPORT_TALKS, SUPPORT_STRIDE, SUPPORT_WIDE = 0xC9F9F4, 0x14, False
NODES, NODE_COUNT = None, 0

PLAYST_SIZE, UNIT_COUNT, CONVOY_COUNT = 0x48, 52, 100
CONVOY_PACKED = False      # 100 plain item values
GAME_BLOCKS = [("playst", 0x0, 0x48), ("units", 0x48, 0x750), ("convoy", 0x798, 0xC8),
               ("records", 0x860, 0x460), ("chapters", 0xCC0, 0xC0), ("flags", 0xD80, 0xC)]
FLAG_BYTES = 0xC
RANKINGS, SOUND_ROOM, ARENA = 0x7044, 0x70FC, 0x67D0
ROUTES = {1: "Lyn's tale", 2: "Eliwood", 3: "Hector"}
CLEAR_BITS = {1: "Lyn's tale", 2: "Eliwood after Lyn, Normal", 3: "Eliwood, Normal", 4: "Hector, Normal",
              5: "Eliwood after Lyn, Hard", 6: "Eliwood, Hard", 7: "Hector, Hard"}
RANKING_ORDER = ["Lyn's tale, Normal", "Eliwood, Normal", "Hector, Normal",
                 "Lyn's tale, Hard", "Eliwood, Hard", "Hector, Hard"]
HAS_EASY = False
SOUND_TABLE = 0xCE4D28       # Sound Room list: 16 bytes a track, ending at song -1
TACTICIAN = True          # the game records a tactician profile

# Button presses for the screenshots. Each starts from power-on with a fresh copy of the save.
_MENU = "run 900\ntap START 6 240\ntap START 6 180\n"
_FILES = _MENU + "tap DOWN 6 40\ntap A 6 90\n"
_EXTRAS = _MENU + "tap DOWN 6 40\n" * 1 + "tap DOWN 6 40\ntap DOWN 6 40\ntap A 6 90\n"
_HISTORY = _EXTRAS + "tap DOWN 6 40\n" * 3 + "tap A 6 180\ntap RIGHT 6 90\n"
_CH15 = _FILES + "tap A 6 120\ntap LEFT 6 40\ntap A 6 500\n" + "tap START 6 200\n" * 8 + "run 300\ntap B 6 120\n"
SCREENS = [
    ("title", "Title screen", "run 900\ntap START 6 240\n"),
    ("files", "The three files, with file 3's play time", _FILES),
    ("history", "Battle History for Eliwood's tale", _HISTORY),
    ("stats", "Eliwood in file 3", _CH15 + "tap R 6 150\n"),
    ("chapter", "File 3 at the start of chapter 15", _CH15),
]

# Units in a suspended battle: offset in the block, then how many of each side, 0x34 bytes each.
SUSPEND_UNITS = 0x64
SUSPEND_SIDES = (("player", 51), ("enemy", 50), ("other", 10))
