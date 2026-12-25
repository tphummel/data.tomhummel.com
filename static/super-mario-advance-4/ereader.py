"""The report's section on World-e and the e-Reader cards.

The level and card facts are the game's, cached in data/ereader.json and below; the sources are in
METHODOLOGY.md. Only what "on this cartridge" says comes from the save.
"""
import json
from pathlib import Path

DATA = Path(__file__).parent / "data/ereader.json"
THRESHOLDS = [(30, "Blue", "a digging game"), (50, "Red", "a ball-throwing game"),
              (80, "Orange", "a climb with a P-Wing, dodging spikes")]
# The bit of a file's switch word each card sets, from the disassembly's RAM map
SWITCH_CARDS = [("Orange Switch", "6", "yes", "Fireballs turn enemies into coins"),
                ("Blue-Green Switch", "0", "yes", "Grass to pull vegetables from appears in the main game"),
                ("Red Switch", "7, 9, 11, 13", "no", "Harder: tougher enemies, bosses with double health, double points"),
                ("Yellow Switch", "8", "no", "Luigi gets his World-e jump and fireballs in the main game"),
                ("Blue Switch", "10", "no", "1-Up Mushrooms become 3-Up Moons"),
                ("Green Switch", "4", "no", "World-e's clock and music run slow for the first 50"),
                ("Cyan Switch", "1", "no", "The P-meter fills in half the time in World-e")]
POWER_UPS = ["Super Mushroom", "Fire Flower", "Super Leaf", "Frog Suit", "Tanooki Suit", "Hammer Suit", "Starman",
             "P-Wing", "Cape Feather", "3 Fire Flowers", "3 Super Leaves", "5 Starmen",
             "4-item set (Mushroom, Flower, Leaf, Starman)", "3-suit set (Frog, Tanooki, Hammer)",
             "8-item set", "1-Up Mushroom", "5-Up Mushroom", "10-Up Mushroom"]
DEMOS = ["1-1 speed run", "1-2 endless 1-Ups", "3-4 endless 1-Ups", "4-6 endless 1-Ups",
         "Hidden Toad Houses in 2-2, 3-8, 4-2, 5-5, 6-7 and 7-2", "3-2 Starman chain"]


def section(doc, saves, focus):
    levels = json.loads(DATA.read_text())["levels"]
    us = [l for l in levels if l["us_card"]]
    coins = lambda group: sum(l["advance_coins"] or 0 for l in group)
    single = len(saves) == 1

    doc.heading(2, "World-e and the e-Reader levels", "e-reader")
    doc.para("World-e is a ninth, separate world: an island reached from Level Card on the file select screen. It "
             "holds levels that came on printed e-Reader cards. The levels are not inside this cartridge: the game "
             "has the engine, the island and the menus, and each card carries its level as a strip of dots. "
             "World-e's progress belongs to the cartridge, not to a file, and it does not count towards finishing "
             "the game.")

    doc.heading(3, "On " + ("this cartridge" if single else "these cartridges"))
    rows = []
    for i, save in enumerate(saves, 1):
        w = save["world_e"]
        got = sum(l["advance_coins"] for l in w["levels"])
        rows.append(["This cartridge" if single else f"Cartridge {i}" + (" (the finished file's)" if save is focus else ""),
                     len(w["levels"]), got, sum(l["e_coin_collected"] for l in w["levels"]), w["coins"], w["lives"]])
    doc.table(["", "Levels stored", "Advance Coins", "e-Coins", "World-e coins", "World-e lives"], rows)
    if not any(save["world_e"]["levels"] for save in saves):
        doc.para("No level card has ever been saved: the level list is empty and every World-e block is blank. All "
                 "three Toad Houses are still locked. Beating the main game changed nothing here.")
    for i, save in enumerate(saves, 1):
        if save["world_e"]["levels"]:
            doc.table(["Slot", "Level" + ("" if single else f" (cartridge {i})"), "Advance Coins", "e-Coin", "Cleared by"], [
                [l["slot"], l["name"], f"{l['advance_coins']} of {l['advance_coins_in_level']}",
                 "–" if l["e_coin"] is None else "collected" if l["e_coin_collected"] else "not yet",
                 " and ".join(n for n, k in (("Mario", "cleared_mario"), ("Luigi", "cleared_luigi")) if l[k]) or "nobody"]
                for l in save["world_e"]["levels"]])

    doc.heading(3, "The island")
    doc.table(["Place", "What it does"], [
        ["Level pad", "A opens the list of stored levels. R moves to Level Card; A then waits for an e-Reader"],
        ["Castle", "A gallery with a frame for each e-Coin"]] + [
        [f"{colour} Toad House", f"Opens at {n} Advance Coins: {game}. 30 coins a turn"]
        for n, colour, game in THRESHOLDS])

    doc.heading(3, "Using the cards")
    doc.para("Scanning needs two Game Boy Advances (or SPs), a link cable and an e-Reader. The game goes in one "
             "system and the e-Reader in the other. There are three kinds of card.")
    doc.table(["Card", "Where", "Effect"], [
        ["Level", "World-e's level pad", "Stores a level. 32 are kept for good, plus one temporary slot; 73 can be listed"],
        ["Power-Up", "R on a map", "Puts items in the inventory, or flips a switch. Can be scanned again and again"],
        ["Demo", "R on a map", "Plays a recording showing a trick. Nothing is saved"]])

    doc.heading(3, "All 38 levels")
    doc.para(f"{len(us)} came out on English cards, worth {coins(us)} Advance Coins. That opens the Blue house "
             "(30) and falls one short of the Red one (50). The other "
             f"{len(levels) - len(us)} were on Japanese cards only. The 37 levels with a known count hold "
             f"{coins(levels)} coins, plenty for all three houses.")
    for title, group in (("Released on English cards", us),
                         ("Japanese cards only", [l for l in levels if not l["us_card"]])):
        doc.raw(f"<h4>{title}</h4>", f"#### {title}")
        doc.table(["Code", "Level", "Difficulty", "Clock", "Advance Coins", "e-Coin", "What it is"], [
            [l["code"], l["name"], "★" * l["stars"], l["time"],
             "?" if l["advance_coins"] is None else l["advance_coins"],
             f"#{l['e_coin']}" if l["e_coin"] else "–", l["what"]] for l in group])

    doc.heading(3, "The eight e-Coins")
    doc.para("One is hidden in each of eight levels, and each can be taken once. English cards could give three.")
    name = {1: "Super Leaf", 2: "Starman", 7: "Super Mushroom", 8: "Fire Flower"}
    by_coin = sorted((l for l in levels if l["e_coin"]), key=lambda l: l["e_coin"])
    doc.table(["Frame", "Design", "Level", "English card"], [
        [l["e_coin"], name.get(l["e_coin"], "one of Mario, Luigi, Toad, Peach"), f"{l['code']} {l['name']}",
         "yes" if l["us_card"] else "no"] for l in by_coin])

    doc.heading(3, "Switch cards")
    on = [(("This file" if single else f"Cartridge {i}, file {x['file']}"), x["copies"][0]["current"]["switches"])
          for i, save in enumerate(saves, 1) for x in save["files"] if x["copies"]]
    on = [f"{who} has on: {', '.join(sw)}." for who, sw in on if sw]
    doc.para("A switch card changes the rules for one file; scanning it again changes them back. "
             + (" ".join(on) if on else "Every switch is off in every file."))
    doc.table(["Switch", "Bit in the save", "English card", "Effect"], SWITCH_CARDS)

    doc.heading(3, "Power-Up and Demo cards")
    doc.para("English Power-Up cards: " + ", ".join(POWER_UPS) + ". The Cape Feather is new to this game and comes "
             "only from cards and e-Reader levels. Japan also had Boomerang Suit and larger sets.")
    doc.para("English Demo cards: " + "; ".join(DEMOS) + ".")

    doc.heading(3, "Playing the levels now")
    doc.para("With the original hardware, only cards you can still find. The Nintendo Switch Online version includes "
             "all 38 levels without cards, as the Wii U version did before that console's shop closed. On a real "
             "cartridge, community tools (smaghetti, sma4savtool) can write levels into the save file, which a "
             "cartridge reader can then write back. Keep an untouched copy of the save first. This report has not "
             "tried writing to a cartridge.")
