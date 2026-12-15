# ac-ereader-jp

**Use a Japanese Card e-Reader+ and *Doubutsu no Mori e+* cards with US *Animal Crossing* on GameCube, and with the fan mod *Animal Crossing Deluxe*.**

Japanese villager cards arrive as letters (in romaji) with their gifts. Design cards become patterns at the Able Sisters, and town tune cards set your town tune. A single Python script patches your own disc image. It contains no Nintendo code.

> **Status: version 2.4.0.** Works on real hardware with the US disc and with Deluxe 0.43.3. Reading US cards on the Japanese reader works in the emulator and still needs a hardware test.

## Why this exists

The e-Reader is region-locked twice. Japanese cards only scan on a Japanese reader, and the US game only talks to a US reader. The Japanese e+ cards were made for *Doubutsu no Mori e+*, a GameCube game sold only in Japan. If you own a Japanese e-Reader+ and e+ cards but play the US game, nothing works.

This patch closes that gap. You don't need the Japanese game, and you don't need any new hardware.

## What it does

| Feature | Where in the game | Tested on |
|---|---|---|
| The game accepts the Japanese Card e-Reader+ | all e-Reader spots | real hardware |
| Readable English text on the e-Reader+ screen | all e-Reader spots | real hardware |
| **Villager cards** (e+ "C" cards) become a letter in romaji, with the card's gift, sent by Pelly | post office e-Reader terminal | real hardware |
| **Design cards** ("D") become a pattern with a romaji name | Able Sisters | real hardware |
| **Town tune cards** ("K") set the town tune | town tune board | real hardware |
| **US *Animal Crossing* cards** also work on the Japanese reader | all three | emulator |
| Unknown cards are saved in the reader's memory for analysis | all three | real hardware¹ |
| **Deluxe: the GBA island transfer works on real hardware again** | Deluxe only | real hardware |
| Automatic backup, byte-exact undo, upgrades from older versions | patcher | real and synthetic disc images |

¹ On an earlier version. The current one stores dumps in different flash sectors and was tested in the emulator.

## Who it's for

- You have a Japanese **Card e-Reader+** and Japanese ***Doubutsu no Mori e+* cards**, and you play **US *Animal Crossing*** (GAFE01) or ***Animal Crossing Deluxe***.
- You play **Deluxe on real hardware** and want the GBA island to work. The fix is applied even if you never use an e-Reader.
- You're curious how the GameCube, GBA and e-Reader talk to each other. The [docs](docs/how-it-works.md) explain the whole chain.

It's **not** for you if:

- **You only have a US e-Reader.** After patching, the game accepts only the Japanese reader. Use `--undo` to go back.
- **You want e+ villagers to move in.** Villager cards deliver their letter and gift; the villager doesn't move to your town.
- **You want English translations.** Letters are transliterated into romaji, not translated.
- **You play the Japanese or European version**, or a mod that isn't Deluxe. Only GAFE01 and Deluxe are supported.

## What you need

**Hardware**

- a GameCube, or a Wii that runs GameCube games. Tested: Japanese Wii with Nintendont (via USB Loader GX), Native Control on.
- a Game Boy Advance or GBA SP (tested on GBA SP)
- the Nintendo GameCube Game Boy Advance cable (DOL-011)
- a Japanese **Card e-Reader+** (カードeリーダー+, the 2003 model with a link port on top). The original 2001 Card e-Reader has no link support and won't work.
- Japanese ***Doubutsu no Mori e+*** cards (どうぶつの森カードe+), and optionally US *Animal Crossing* e-Reader cards

**Software**

- your own disc image of *Animal Crossing* (USA, GAFE01) as a plain `.iso`, or the `.iso` that the [Deluxe patcher](https://cuyler36.github.io/acdx/) made from it
- Python 3.7 or newer, on Windows, macOS or Linux. No extra packages.

## Quick start

1. **Get a plain .iso.** If yours is `.rvz`, `.nkit` or `.ciso`, convert it in Dolphin: right-click the game → *Convert File…* → *ISO*.
2. **Download** [`ac_ereader_jp_patch.py`](ac_ereader_jp_patch.py).
3. **Patch:**

   ```
   python ac_ereader_jp_patch.py "D:\games\Animal Crossing\game.iso"
   ```

   ```
   Building the e-Reader program from your disc (a few seconds)...
   Patched OK (Animal Crossing Deluxe, version 2.4.0, append). forest_2nd.arc: 3431808 -> 3450848 bytes.
   The game now accepts the Japanese e-Reader+ by itself - no cheat code needed.
   Fixed the GBA link boot (island transfer): the GBA boot data is now 32-byte aligned.
   Backup: D:\games\Animal Crossing\game.iso.acejp-backup  (use --undo to restore)
   ```

4. **Keep the `.acejp-backup` file** next to the ISO. Undo and updates need it.
5. **Play.** Connect the GBA to a free controller port with the cable: on a GBA SP use the SP's own link port, on an original GBA the e-Reader+'s pass-through port. Turn it on and choose **つうしん** (communication), then **ゲームキューブとつうしん** (with GameCube) on the e-Reader+ menu. In the game, use the e-Reader terminal at the post office, ask the Able Sisters about designs, or go to the town tune board. The game sends its program to the e-Reader+, which takes a little over a minute. Swipe a card when the e-Reader+ asks for one.
6. **Undo** at any time:

   ```
   python ac_ereader_jp_patch.py "D:\games\Animal Crossing\game.iso" --undo
   ```

**Deluxe updates:** build the new Deluxe ISO from your clean US disc as usual, then run the script on it again.

**Gecko code:** older instructions used the code `040DAA5C 5053414A` (US disc) to make the game accept the Japanese reader. The script now makes that change on the disc, so you don't need the code; leaving it on is harmless. If the script can't make the change, it tells you to use the code.

## Compatibility

| Game | Status |
|---|---|
| *Animal Crossing* (USA, GAFE01, rev 0) | works, tested on hardware |
| *Animal Crossing Deluxe* 0.43.3 (GADEXX) | works, tested on hardware, including the island fix |
| other *Deluxe* versions | should work: the script finds what it needs by pattern and refuses to patch if it can't. Untested. |
| Japanese, European or other versions | not supported |

Tested on a Wii with Nintendont. Not tested on an original GameCube, on other loaders, or in Dolphin.

## How it works

When you use an e-Reader spot, the game sends a small program over the link cable to the e-Reader, which runs it. That program reads the cards and sends their data back. The patch makes three changes:

1. **One byte in the game:** it asks for the Japanese reader's ID (`PSAJ`) instead of the US one (`PSAE`).
2. **About 9 KB of new code inside the e-Reader program** (C, compiled for the GBA's ARM CPU). It sits between Nintendo's original US program, which is otherwise unchanged, and the Japanese e-Reader+'s system software. It converts text into a font the Japanese reader can draw, recognises e+ cards, and rewrites them into the US formats the program and the game already understand.
3. **Deluxe only: two instructions in the game's GBA library** that fix the island transfer ([details](docs/deluxe-island-fix.md)).

```mermaid
flowchart LR
    card["e+ card"] -->|swipe| scan["e-Reader+ scanner"]
    subgraph gba["GBA + Japanese e-Reader+"]
        scan --> hook["new code<br/>(this project)"]
        hook -->|"US-format letter,<br/>design or tune"| prog["original US<br/>e-Reader program"]
    end
    prog -->|link cable| game["Animal Crossing<br/>on GameCube"]
    game --> out["letter in your mailbox,<br/>pattern, town tune"]
```

The game itself receives exactly the data it would get from a US card, so its own checks and save handling stay in charge. Example conversions (made-up text):

| e+ text | Letter text |
|---|---|
| きょうは いい てんきだね。 | Kyou wa ii tenki da ne. |
| あした、ぼくの いえに あそびに きてよ! | Ashita, boku no ie ni asobi ni kite yo! |
| ｢おはよう｣って いったら、｢おはよっ｣って かえってきたよ･･･ | "Ohayou" tte ittara, "Ohayo" tte kaettekita yo... |

The full explanation is in [docs/how-it-works.md](docs/how-it-works.md). Card formats are in [docs/card-formats.md](docs/card-formats.md), and test results in [docs/testing.md](docs/testing.md).

## Risks and limitations

Read this before you patch.

### Your disc image

- **The script modifies the ISO you give it, in place.** Before writing, it saves everything it will overwrite to `<iso>.acejp-backup`, and `--undo` restores the image byte for byte. A separate copy of your ISO is still the safest option.
- **Don't lose the backup file.** Without it you can't undo or update the patch; you'd have to start again from a clean ISO. The script refuses, and changes nothing, if it finds a patched image with no backup.
- **Plain `.iso` only.** Compressed formats must be converted first.
- **Re-patch after every Deluxe update**, because the Deluxe patcher builds a fresh ISO.

### Your e-Reader+

- **Sending the game's program replaces the program the e-Reader+ kept from its last GameCube session.** The unpatched game does the same.
- **Unknown cards are written to the e-Reader+'s flash memory.** When you scan a card the patch doesn't recognise, it saves a copy and shows "Saved as dump #N".
  - Dumps 1–6 go into flash sectors `0x07`–`0x0C` and stay there. Dumps 7–15 are cleared the next time the game sends its program.
  - The patch treats any sector without one of its dumps as free. It doesn't check whether the e-Reader+ stored something else there. On the tested reader those sectors were empty, and the reader's calibration data is never touched.
  - If your e-Reader+ holds saved data you care about, scan only supported cards (villager, design and town tune cards) at the in-game terminals, or first back up the reader's save with a cartridge dumper. Details are in [how-it-works.md](docs/how-it-works.md#unknown-cards-and-the-e-readers-flash-memory).
- No hardware modification is involved. The patch only changes software that runs on the console and the reader.

### Your save file

- Letters, gifts, patterns and tunes go into your save the same way US cards do. There's no new save data and no format change.
- Gifts are checked against the US game's item ID ranges; an invalid ID becomes "no gift", so a card can't put a broken item into your town.
- The game accepts each card number once per day. An e+ card and a US card with the same number count as the same card.

### Compatibility

- **After patching, the US e-Reader no longer works with that ISO.** Keep an unpatched copy, or use `--undo`, if you also use a US reader.
- Only the versions in the table above have been tested. Reading US cards on the Japanese reader hasn't been confirmed on hardware yet.

### Quality

- **Romaji is generated by rules, not by understanding.** Japanese doesn't use spaces between words, so some phrases run together (for example "kiniittekureruto ureshiina"), and a katakana name followed by hiragana is joined ("Hanakoyori").
- Letters longer than six lines end in "...". Design names are cut to 16 characters.
- **Letters from e+ villagers are always sent by Pelly**, because those villagers don't exist in the US game.
- The original US program only reads 0x220 bytes of compressed design data. Real cards fit; only unusually large hand-made cards would be cut short.

### Software

- The script is one plain Python file. It doesn't use the network and only writes to the ISO you name and the backup file next to it. You can read it before running it.
- It refuses to patch unless your disc's e-Reader program is the known original, and unless its rebuilt program matches the build tested on hardware.
- The code was written with an AI model and checked with automated tests, the emulator harness and real hardware (see [About this project](#about-this-project)). It's provided as-is, under the MIT license, without warranty.

### Legal

- This project is not affiliated with or endorsed by Nintendo or the *Animal Crossing Deluxe* team.
- **This repository contains no Nintendo code or data**: no ROMs, BIOS files, disc images, game files or card scans. The patched e-Reader program is built on your computer, from your own disc.
- Use it with games and hardware you own. Don't share patched ISOs; that's sharing the game.
- *Animal Crossing*, *Doubutsu no Mori*, e-Reader, GameCube and Game Boy Advance are trademarks of Nintendo.

## FAQ

**Can the Japanese reader read my English cards?**
Yes, in emulator tests. The Japanese reader decodes US cards completely and only flags them as foreign; the patch then hands US *Animal Crossing* letter, design and town tune cards to the original US program unchanged. This still needs a hardware test.

**Can I use both a US and a Japanese reader?**
Not with one patched ISO yet. Making the game accept either reader is possible and planned, after the current version has been tested.

**What about other cards, like the older *Doubutsu no Mori+* Card-e cards, or e+ cards with mini-games?**
They're treated as unknown cards and saved as dumps for later study. Nothing is sent to the game.

**Will it work in Dolphin?**
Untested. The patch was developed with real hardware and an mGBA-based [harness](harness/).

**Is my save safe?**
The game receives the same kind of data as from US cards, and its own checks still apply. See [Your save file](#your-save-file).

## Roadmap

1. Confirm US cards on the Japanese reader on real hardware.
2. Let one patched ISO accept both the US and the Japanese reader.
3. Store dumps only in blank flash sectors.
4. On Deluxe, which already includes the e+ villagers, send letters from the real villager instead of Pelly.

## Repository layout

```
ac_ereader_jp_patch.py   the patcher (what users download)
hook/                    the code added to the e-Reader program (C and ARM assembly)
tools/                   build tools, reference converters in Python, card and dump utilities
tests/                   automated tests (no game data needed)
harness/                 mGBA-based e-Reader+ test harness with a simulated GameCube
docs/                    how it works, card formats, the Deluxe island fix, testing
```

## Building and testing

```sh
python -m unittest discover -s tests -v                    # tests (Python 3.7+, gcc for the C tests)
sh hook/build.sh                                           # build the hook (needs arm-none-eabi-gcc)
python tools/build_patcher.py --check                      # embedded hook == source build?
python tools/build_patcher.py --original path/to/game.iso  # after changing the hook: embed it
```

`build_patcher.py --original` needs your disc to recompute the hash the patcher checks against. See [hook/README.md](hook/README.md), [tools/README.md](tools/README.md) and [harness/README.md](harness/README.md).

## About this project

It started as a question: could a Japanese e-Reader+ work with the US game at all? The answer turned out to be yes, with the right adapter code. The project was built by its maintainer working with Claude, Anthropic's AI model. The maintainer set the goals, owned the hardware, ran every real-hardware test and decided what shipped. Claude did the reverse engineering and wrote the code, tests and documentation, which were then checked in the emulator harness and on hardware.

## Credits

- [ac-decomp](https://github.com/ACreTeam/ac-decomp) by ACreTeam: the decompilation of US *Animal Crossing*, which made the game's side of the link protocol readable
- [ACSE](https://github.com/Cuyler36/ACSE) by Cuyler36: character set tables; and Cuyler and the team behind [*Animal Crossing Deluxe*](https://cuyler36.github.io/acdx/)
- [mGBA](https://github.com/mgba-emu/mgba) by endrift and contributors: e-Reader emulation used by the test harness
- [e-Reader Card Creator](https://github.com/HunterRDev/e-ReaderCardCreator) by Hunter R.: card templates used to make US test cards
- e-Reader research by CaitSith2, Tim Schuerewegen and BlackShark, and Martin Korth's GBATEK
- [Nookipedia](https://nookipedia.com/wiki/E-Reader) and [TCRF](https://tcrf.net/Animal_Crossing) for background on the e-Reader cards and *Doubutsu no Mori e+*

## License

MIT, see [LICENSE](LICENSE). Third-party data and notices are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
