# How it works

This page explains the whole chain, from the card to the letter in your mailbox, and what the patch changes along the way. Addresses are for the US disc (GAFE01) unless noted.

- [The pieces](#the-pieces)
- [What the game does at an e-Reader spot](#what-the-game-does-at-an-e-reader-spot)
- [Why a Japanese reader doesn't work out of the box](#why-a-japanese-reader-doesnt-work-out-of-the-box)
- [Changes on the GameCube side](#changes-on-the-gamecube-side)
- [Changes on the e-Reader side: the hook layer](#changes-on-the-e-reader-side-the-hook-layer)
- [How cards are handled](#how-cards-are-handled)
- [Turning an e+ letter into a US letter](#turning-an-e-letter-into-a-us-letter)
- [Romaji](#romaji)
- [Designs and town tunes](#designs-and-town-tunes)
- [Unknown cards and the e-Reader+'s flash memory](#unknown-cards-and-the-e-readers-flash-memory)
- [What the patcher does to your disc image](#what-the-patcher-does-to-your-disc-image)

## The pieces

| Piece | Role |
|---|---|
| *Animal Crossing* on the GameCube | Has three e-Reader spots: the post office terminal (letters from character cards), the Able Sisters (design cards) and the town tune board (town tune cards). |
| GameCube–GBA cable (DOL-011) | Carries 32-bit words between the GameCube and the GBA over the "JOY bus". |
| GBA with a Card e-Reader+ | The e-Reader+ is a cartridge with a card scanner, a ROM with its own system software, and 128 KB of flash memory. In link mode it waits for a program from the GameCube, stores it, and runs it. |
| The game's e-Reader program | A small GBA program inside the game's files (`my_original.bin` in `forest_2nd.arc`). The game sends it to the e-Reader, and it scans cards and sends their data back. |

## What the game does at an e-Reader spot

```mermaid
sequenceDiagram
    participant GC as Animal Crossing (GameCube)
    participant ER as e-Reader+ (GBA)
    Note over ER: link mode
    ER->>GC: reader's game code (PSAE on a US reader)
    GC->>GC: compare with "PSAE"
    GC->>ER: echo "PSAE", then program size
    GC->>ER: program, one 32-bit word at a time
    Note over ER: stores the program in flash, runs it
    ER->>GC: "AAFJ" (program is ready)
    GC->>ER: "GAFJ", then scan request (letter / design / tune)
    Note over ER: player scans a card
    ER->>GC: card data in blocks with checksums
    Note over GC: letter goes to the mailbox, design to the Able Sisters, tune to the board
```

The scan requests are `0xFFFE010C` (post office, a 256-byte letter), `0xFFFE0108` (Able Sisters, a 0x220-byte design) and `0xFFFE010B` (town tune board, 16 notes). The game-side code is readable in [ac-decomp](https://github.com/ACreTeam/ac-decomp): `src/static/GBA2/JoyBoot.c` (`mGcgba_send_eAppri`, `mGcgba_Read`) and `src/game/m_eappli.c`.

`my_original.bin` holds a 0x800-byte texture the game uses, followed by the program in the e-Reader's container format: a 0x34-byte header (CRC, title "Animal Crossing", size) and the program image compressed with VPK0. Before sending, the game fills in the size and CRC itself.

## Why a Japanese reader doesn't work out of the box

Three separate things stop it:

1. **The game only talks to a US reader.** It compares the reader's game code with the string `"PSAE"` (the US e-Reader). The Japanese Card e-Reader+ reports `"PSAJ"`, so the game never sends its program.
2. **The program's text is unreadable on the Japanese reader.** The US program draws ASCII text through the e-Reader's system calls. The e-Reader+'s fonts only draw Shift-JIS, so the screen fills with garbage.
3. **The cards are different.** *Doubutsu no Mori e+* cards use their own layouts and a Japanese character set. Villager cards in particular are "GameCube cards" carrying a whole villager, not the simple letter that US character cards hold.

The region lock on the cards themselves turned out to be softer than expected: the Japanese reader decodes US cards completely and only flags them as foreign (status 5, see below). That's how US cards work with this patch.

## Changes on the GameCube side

Kept as small as possible:

- **Reader check:** one byte. `"PSAE"` → `"PSAJ"` in the main program (`main.dol`), so the game sends its program to the Japanese reader and echoes the right code back. On the US disc the string is at `0x800DAA5C`; the patcher checks that address before changing it. On Deluxe it searches for the string (at `0x800DB8D1` in 0.43.3). If the patcher can't find it safely on the US disc, it leaves the DOL alone and tells you to use the Gecko code `040DAA5C 5053414A`, which makes the same change in memory.
- **Deluxe only, island fix:** two instructions in `GBAInit`. See [deluxe-island-fix.md](deluxe-island-fix.md).

Everything else, including how the game reads, checks and stores card data, is untouched. Converting the Japanese cards happens on the GBA, so the game receives exactly the formats it already understands.

## Changes on the e-Reader side: the hook layer

The patched program is the **original US program, byte for byte, plus about 9 KB of new code** (`hook/`, written in C and compiled for the GBA's ARM7TDMI CPU):

```
0x02000000  original US program (28,404 bytes; only its entry-point word is changed)
            zero padding
0x02008400  hook layer: entry stub, API filter, text conversion, card conversion, romaji, letter builder
```

1. The program's entry-point word (offset 8) now points at `entry_stub` (`hook/stubs.s`). It calls `hook_init()` and then jumps to the original entry point (`0x020001E1`).
2. `hook_init()` checks the cartridge's game code at `0x080000AC`. **Only on a Japanese Card e-Reader+ (`PSAJ`)** does it install itself, by replacing the e-Reader's system-call pointer at `[0x030075FC]` with `api_stub`. On any other reader the original program runs unchanged.
3. `api_stub` passes every system call straight through except five, which go to `hook_api()` in `hook/hook.c`:

| Call | What it does | What the hook changes |
|---|---|---|
| `0x299` | draw text | converts ASCII to full-width Shift-JIS, centres it, rewrites a few messages ("Now standing by...", "Wrong card type.", "Unknown card. Saved as dump #N.") |
| `0x290` | create a text region | moves the region so the wider text fits |
| `0x29A` | select a font | picks the 8-pixel font (24 full-width characters per line) |
| `0x2C2` | scan a card | classifies and converts the card (next section) |
| `0x2DD` | decompress a VPK0 block | hands over a converted letter or design instead |

The original program never knows it is running on a different reader: it keeps calling the same system functions and receives data in the US formats.

## How cards are handled

After a scan, the e-Reader+ returns a status and a 0x81C-byte buffer: 12 header bytes (the first is the card's region byte, `0x41` US, `0x62` e+), then 0x810 bytes of card data. The buffer is filled for three statuses:

| Status | Meaning | What the hook does |
|---|---|---|
| 0 | card for this region | e+ design card: converted when the program decompresses it. e+ town tune card: rewritten as a US town tune card. |
| 5 | card from another region | US *Animal Crossing* letter, design or town tune card: passed to the US program unchanged. |
| 6 | GameCube card | e+ villager card: becomes a US letter at the post office. Elsewhere the program says "Wrong card type." |

Any other card with one of these statuses is saved to flash memory as "dump #N", and the reader shows "Unknown card." Other statuses (a failed scan, for example) go back to the program unchanged, and it shows its usual message.

An e+ villager card is recognised by its letter block at offset `0x4E` and the Yaz0-compressed villager data that follows it (`"Yaz0"` at `0x4E + 147`).

## Turning an e+ letter into a US letter

The e+ villager card carries a short letter. The hook converts it into the 256-byte letter the US program would have read from a US card (`hook/letter.c`, reference: `tools/letter_ref.py`):

| US letter field | Built from |
|---|---|
| header (24 bytes) and the position where the game inserts your name | e+ header (10 characters) and its name position. A header that ends in へ ("to …") becomes "*yourname*," |
| body (192 bytes) | e+ body (96 characters), romanised and word-wrapped to the US letter's 6 lines of 192 pixels, using the US font's character widths. Text longer than 6 lines ends in "..." |
| footer (32 bytes) | e+ footer (16 characters), romanised; if it ends with the sender's name, the name is kept when shortening |
| paper | e+ paper number |
| present | e+ gift item ID, if it's a valid US item ID; otherwise no present |
| sender | Pelly (`0xD003`): the e+ villagers don't exist in the US game |
| card number | e+ card number |

The game then handles it exactly like a US card letter: it checks the sender type and the once-per-day rule for that card number, and puts the letter in your house's mailbox.

## Romaji

The e+ text uses its own 256-character set (hiragana, katakana, digits, Latin letters, symbols). The US font has no kana, so the hook transliterates to romaji (`hook/romaji.c`, reference `tools/romaji_ref.py`, character tables generated by `tools/gen_romaji_tables.py`).

Japanese doesn't put spaces between words, and the cards rarely do either, so the converter splits text with simple rules:

- kana to Hepburn-style romaji (`しゃ` → *sha*, `っか` → *kka*, `ー` repeats the vowel, `ん` before a vowel → *n'*)
- breaks at spaces, punctuation, and changes between hiragana and katakana
- particles split off: を → *o* anywhere; は → *wa*, へ → *e*, が, の, に, で, も, から … at the end of a phrase; と, や … after a katakana word; には/では/とは inside a run
- sentence-final particles split off (よ, ね, よね, かな …)
- quotes `｢…｣` become `"…"`, `･･` becomes `...`, a quotative `って` after a quote becomes *tte*
- capital letters at sentence starts and on the sender's name

| e+ text (made-up examples) | Output |
|---|---|
| きょうは いい てんきだね。 | Kyou wa ii tenki da ne. |
| あした、ぼくの いえに あそびに きてよ! | Ashita, boku no ie ni asobi ni kite yo! |
| ｢おはよう｣って いったら、｢おはよっ｣って かえってきたよ･･･ | "Ohayou" tte ittara, "Ohayo" tte kaettekita yo... |
| プレゼント きにいってくれると うれしいな | Purezento kiniittekureruto ureshiina |

The last line shows the main weakness: without a dictionary, verb phrases stay joined.

## Designs and town tunes

- **Design cards (D):** the e+ design unpacks to 0x220 bytes: a 10-character name, a palette number and 32×32 pixels at 4 bits each. The US layout has a 16-character name and the same pixel format, so the hook romanises the name, copies the palette and pixels, and hands the result to the US program in place of the decompressed data.
- **Town tune cards (K):** the e+ card holds the byte `0x0E` followed by 16 notes (0–15). The hook rewrites the scan buffer into the US town tune card layout (`04 20` followed by the 16 notes).

## Unknown cards and the e-Reader+'s flash memory

When a card isn't recognised, the hook saves the whole scan buffer into one 4 KB flash sector, so the card's format can be studied later (`tools/extract_dumps.py` reads them back from a backup of the reader's save). Each dump starts with the magic `ACEDUMP1`, a sequence number and the length. Scanning the same card again reuses its dump. There are 15 slots; after that the reader shows "Dump memory is full."

Observed flash layout on the tested e-Reader+, and what the patch does with it:

| Sectors | Observed use | This patch |
|---|---|---|
| `0x00`–`0x06` | managed by the e-Reader+ (erased when it re-initialises its save area); empty on the tested reader | not touched |
| `0x07`–`0x09` | same | dumps 1–3 |
| `0x0A`–`0x0C` | not erased by that re-initialisation; empty on the tested reader | dumps 4–6 |
| `0x0D`–`0x0E` | calibration data (header "Card-E Reader 2001", plus a copy) | not touched |
| `0x0F`, `0x1F` | 128-byte records, purpose unknown | not touched |
| `0x10`–`0x15` | the program received from the GameCube (the patched one fills `0x10`–`0x14`) | written by the e-Reader+ itself when the game sends the program |
| `0x16`–`0x1E` | erased by the e-Reader+ each time it receives a program | dumps 7–15 |

Receiving a program leaves sectors `0x00`–`0x0F` and `0x1F` alone, so dumps 1–6 stay until they're overwritten, while dumps 7–15 disappear the next time the game sends its program. The patch treats any sector without the `ACEDUMP1` magic as free and doesn't check it's blank, so it would overwrite anything the e-Reader+ itself stored in sectors `0x07`–`0x0C`. See the risks in the [README](../README.md#risks-and-limitations).

## What the patcher does to your disc image

`ac_ereader_jp_patch.py` is a single Python file with no dependencies. It **contains no Nintendo code**: it reads the e-Reader program from your own disc and builds the patched one on your computer.

1. **Read the disc.** Parse the GameCube disc header and file table, check the game ID (`GAFE01`, or `GADE…` for Deluxe), find `forest_2nd.arc` (a RARC archive) and `my_original.bin` inside it.
2. **Check the original.** `my_original.bin` must match the SHA-1 of the US original (`340ddf7e…`). Deluxe ships the same file.
3. **Build the patched program.** Decompress the program image (VPK0), set the entry-point word, append the hook code (embedded in the script, about 9 KB), and compress again with the script's own VPK0 encoder. The encoder is deterministic, so the result is the same on every computer: the script checks it against the SHA-1 of the build that was tested on hardware (`19541ee6…`) and refuses to continue if it differs.
4. **Write it back.** The new archive is about 19 KB bigger. If there's room before the next file on the disc, it's written in place; otherwise it's appended at the end of the image and the file table entry is updated. Nothing else moves.
5. **Patch the DOL.** The `PSAE` → `PSAJ` byte, and on Deluxe the two `GBAInit` instructions if the boot data is misaligned.
6. **Back up and verify.** Before writing, the script saves everything it will overwrite to `<iso>.acejp-backup` (a JSON header plus the original bytes). After writing, it reads everything back and compares.

`--undo` writes the saved bytes back (and truncates the image if the archive was appended), which gives a byte-identical copy of the original image. Running a newer version of the script on an image patched by an older one undoes the old patch first, using the same backup.
