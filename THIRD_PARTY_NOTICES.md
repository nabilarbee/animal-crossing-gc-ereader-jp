# Third-party notices

This project's own code is under the MIT license (see [LICENSE](LICENSE)). It includes or derives small pieces of data from the projects below. No code or data from Nintendo is included.

## ACSE (Animal Crossing Save Editor)

<https://github.com/Cuyler36/ACSE>. The US *Animal Crossing* and *Doubutsu no Mori e+* character set tables in `tools/charmaps.json` (and the tables generated from them in `hook/romaji_tables.h`) are based on ACSE.

```
MIT License

Copyright (c) 2018 Cuyler36

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## e-Reader Card Creator

<https://github.com/HunterRDev/e-ReaderCardCreator>. The 48-byte North American card header template in `tools/ecard.py` comes from this project's `Header_Blank.vpk`.

```
MIT License

Copyright (c) 2024 Hunter R.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## ac-decomp

<https://github.com/ACreTeam/ac-decomp>, released under CC0 1.0 (public domain). The US font's character widths in `hook/us_font.h` and `tools/us_font_offset.json` come from `src/game/m_font_offset.c_inc`. The test harness's GameCube side follows the decompiled `JoyBoot.c`.

## mGBA

<https://github.com/mgba-emu/mgba>, Mozilla Public License 2.0. The test harness in `harness/` is built against mGBA's library. mGBA itself is not included.
