# e-Reader test harness

A small command-line program built on [mGBA](https://github.com/mgba-emu/mgba)'s core library. It runs the e-Reader+ ROM, plays the **GameCube's side** of the link cable, and follows a script. It was used to test every version of the patch before it went onto real hardware.

It can:

- send the e-Reader program the same way the game does (`mGcgba_send_eAppri` in ac-decomp's `JoyBoot.c`)
- ask the program for a letter, design or town tune card, the way the post office terminal, Able Sisters and town tune board do
- queue a card scan using mGBA's e-Reader emulation, then capture the bytes sent back to the "GameCube"
- press buttons, take screenshots, save and load states, and trace the program counter

Nothing from Nintendo is included. You need your own dumps:

| File | What it is |
|---|---|
| e-Reader+ ROM | a dump of the Japanese Card e-Reader+ cartridge (game code `PSAJ`) |
| GBA BIOS | a dump of the Game Boy Advance BIOS |
| e-Reader+ save | a backup of the reader's flash memory (optional; recommended, so the reader boots straight to its menu) |
| cards | raw card data (`.raw`, 2112 bytes), e.g. scanned with a dot-code reader or made with HunterRDev's e-Reader Card Creator |

## Build

1. Build mGBA as a static library. This harness was built against mGBA master, commit `143adf5` (October 2026):

   ```sh
   git clone https://github.com/mgba-emu/mgba.git && cd mgba && mkdir build && cd build
   cmake .. -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED=OFF -DBUILD_STATIC=ON \
     -DBUILD_QT=OFF -DBUILD_SDL=OFF -DBUILD_GL=OFF -DBUILD_GLES2=OFF -DBUILD_GLES3=OFF \
     -DUSE_FFMPEG=OFF -DUSE_EPOXY=OFF -DUSE_LUA=OFF -DUSE_ELF=OFF -DUSE_DISCORD_RPC=OFF \
     -DUSE_SQLITE3=OFF -DUSE_LIBZIP=OFF -DUSE_MINIZIP=OFF -DUSE_EDITLINE=OFF \
     -DUSE_DEBUGGERS=ON -DM_CORE_GB=OFF -DUSE_PNG=ON -DUSE_ZLIB=ON
   ninja
   ```

2. Build the harness. `defs.txt` holds the compile definitions that match the configuration above; if you configure mGBA differently, copy the definitions from its build instead.

   ```sh
   MGBA=/path/to/mgba sh harness/build.sh
   ```

## Run

```
SAVE=ereader.sav harness/harness <e-Reader+ ROM> <GBA BIOS> <script>
```

`SAVE` is a copy of the reader's flash memory, which the harness reads and writes. Example scripts are in [`scripts/`](scripts):

```sh
python tools/make_send.py game.iso send.bin --patched   # the patched program, built from your disc
cp my_card.raw card.raw
for s in boot comm send letter; do SAVE=ereader.sav harness/harness psaj.gba bios.bin harness/scripts/$s.txt; done
# -> letter_out.bin: the 256-byte letter the game would receive, plus letter.png
```

Use `READSIZE=544` with `design.txt` and `READSIZE=16` with `tune.txt`. The harness prints the results of the transfer and scan on stderr.

## Script commands

| Command | Meaning |
|---|---|
| `frames N` | run N frames |
| `press KEY [hold] [after]` | press A, B, SELECT, START, RIGHT, LEFT, UP, DOWN, R or L |
| `hold KEY` / `release KEY` | hold or release a key |
| `shot file.png` | screenshot |
| `save file.ss` / `load file.ss` | save state / load state |
| `sendprog file [magic] [frames]` | send a program as the GameCube does; `magic` is the reader game code to accept (default `PSAJ`) |
| `readletter CMD out.bin [card.raw]` | request a card as the GameCube does (`FFFE010C` letter, `FFFE0108` design, `FFFE010B` town tune), scan `card.raw`, write what comes back |
| `card file.raw` | queue a card scan |
| `dump ADDR LEN file` | write memory to a file |
| `poke8` / `poke32 ADDR VALUE` | write memory |
| `pc` | print CPU registers |
| `trace PC,PC,...` then `tframes N` | print registers each time one of the addresses runs |
| `gcwrite` / `gcread` / `gcstatus` | raw link-cable commands |
| `verbose N`, `echo text` | logging |
