#!/usr/bin/env python3
"""
ac-ereader-jp: Japanese Card e-Reader+ support for Animal Crossing (GameCube)

Patches your own disc image of Animal Crossing (USA, GAFE01) or Animal Crossing
Deluxe (GADEXX) so the game's e-Reader features work with a Japanese Card e-Reader+
and Doubutsu no Mori e+ "Card-e+" cards:
  * readable on-screen text on the e-Reader+
  * villager cards (C) at the post office -> a letter in romaji with the card's gift
    (sent by Pelly)
  * design cards (D) at the Able Sisters -> the pattern, with a romaji name
  * town tune cards (K) at the town tune board -> the tune
  * US Animal Crossing e-Reader cards (letters, designs, town tunes) also work on the
    Japanese reader: it reads them as foreign-region cards and the patch hands them
    to the original US code unchanged (emulator-tested only)
  * any other card is saved in the e-Reader+'s flash memory ("dump #N") for analysis

It also changes the game's check for the reader's ID ("PSAE" -> "PSAJ"), so the game
accepts the Japanese reader without a cheat code. After patching, the game no longer
accepts a US e-Reader; use --undo to go back.

Deluxe only: fixes sending data to a GBA over the link cable (the island). Deluxe's
build leaves the GBA boot handshake's data blocks at addresses that aren't 32-byte
aligned, so on real hardware the handshake never finishes and the transfer screen
hangs. The patch re-points those blocks to aligned memory (two instructions).

This script contains no Nintendo code. It reads the e-Reader program from your disc,
adds this project's code to it, checks the result against the tested build, and
writes it back.

Usage (Python 3.7 or newer, no extra packages):
    python ac_ereader_jp_patch.py "D:\\games\\Animal Crossing [GAFE01]\\game.iso"
    python ac_ereader_jp_patch.py "D:\\games\\Animal Crossing [GAFE01]\\game.iso" --undo
For Deluxe, run it on the .iso that the Deluxe patcher produced. After a Deluxe
update, build the new Deluxe .iso and run this script on it again.

The ISO must be a plain .iso (GCM). If yours is .rvz/.nkit/.ciso, convert it with
Dolphin first (right-click the game > Convert File... > ISO).
A backup file "<iso>.acejp-backup" is written next to the ISO; --undo needs it.
Running a newer version of this script on an ISO patched by an older one swaps the
patch automatically - keep the backup file next to the ISO for that.

Project page and documentation: see README.md in the repository.
"""
import sys, os, struct, hashlib, base64, zlib, json, heapq, itertools
from collections import defaultdict

VERSION = "2.4.0"
ORIG_SHA1 = "340ddf7e434af3e6d8e958cfaaee4a5978acb0c1"   # my_original.bin as shipped on the US disc (and in Deluxe)
KNOWN = {                                                 # earlier releases of the patched my_original.bin
    "e9abf9639e9cf71bad7dc91861fca9324c3ef59f": "phase1b",
    "24dd8485e931a09419a0fd7f3b3c976587d5a469": "phase2-letters",
    "a19113ac80e4a27cef7d67f4381372136939cc3c": "2.1-2.3",
}
ARC_NAME = "forest_2nd.arc"
FILE_NAME = "my_original.bin"
GAME_US = "GAFE01"
US_PSAE_ADDR = 0x800DAA5C        # where the US game keeps "PSAE" (checked before changing it)

PROG_BASE = 0x02000000           # where the e-Reader loads the program
ORIG_ENTRY = 0x020001E1          # the program's entry point (THUMB), word at image offset 8
HOOK_BASE = 0x02008400           # where this project's code is appended
DESIGN_SIZE = 0x800              # my_original.bin: 0x800-byte design block, then the program container
CONTAINER_HDR = 0x34             # e-Reader program container header

# --- BEGIN GENERATED (tools/build_patcher.py) ---
HOOK_SHA1 = "b949be7cfe695a5cac7f34472a2db935dad6949f"
NEW_SHA1 = "19541ee6582d0084388b57a35eae9ebc1f9ff2bf"
HOOK = """
eNrFWHl4U9eVP/fpPS228YIN1obR4lXyLmPWBPsZjCUBMY5JDBYONhhsDLYGGxBOOiWEZljSBiwW
SwJMQ5KC3aakDUlnQlJD+7VJm8y8R8jUYDuR2V6zliyNWAyac2XT9utMpzP/zLzv+91z7rn7veee
c+6LK8n5qKS/51pc8NiIPpw3Elfyxu+L4nuuJSDPvFNy2QeuK3vBlehHnEMMIxiAqCRsA/2Hr9E2
MchT+i0vMCMEmNEfAHMS+foZMrkuFgxJVtkAUzFQQszqEveC/vKE0niI8shawUKEOiszDKZz1e4F
y/XMmigPKThXfUOStdZZ2SEqOVsN5qewNP80mFjY4wJrtJjWqoYDPDv4I+1qjZ/nRGLIP8OcUS4g
hZ9L11xvub7DE5HYvpDA8KWUf/p9Dwtg+C7PDcnArlutPsLLhu63CLpE185I7a+w9tcSmG+cZsGT
rgb5oj08M3gjUuuyq9dVWPIo31lKbNvUX0qvvwhMWdP2pvjTXl52iWly6eetFKvjz5AzsMBgkuFo
3rLS2Tpcu2KWny8pdS8As/s0AzHYLxfp1x3p94Ire0WRDjTE9rX0+veBuXFaOhUDZK+si/Xuw/mG
Q1fCbKCbh6EXgmAm/kdTinunwP7y+KAW4oEUHuMZ4Z9dhqyb4kmQv7RnyapyMu2tyv181GAiHOcV
Q/k5H4vrA2BViCR9My8PUv6WQHJCw+SBXFji5LyQoxXb9SA8EVy0GHJAPBCUBY7wMPxsMAvyIRw6
Pjb+8D8FIfUFvkGwrSD+xKWk6CbuFOP1gbx3d03xCWVNAjCHuZ7ntXM0O/mkoQtxZ5P38vWlkKqS
q2K/z4OwQ8v4ie153PsowWBs0DNdBY6EpR9IpOfbrrXVpOCK1K7XCZAtEwwmq1OLI/wU+/bXFJ9c
VpMI6RU/0PZrfHzykBD32+R9fFkpGOjuPoU979SmqmWBw7xmaMpDRpiBc7ZH5pwwBGZlkPSEXb+u
JragdNtFfL9B7jB/a8gAa0+NnSx54FvSqyDv+7KmuO8LHCmmYpvWx0cP/TZZiIuMk0bH6eNBbJW+
q10vkcNXXb/EXj6VyANrpGy4KJ1BXZfBMdNim25nLXteVqsMqOMcuhgvnzxwztWvLvNMtLBi0uzl
Kd7SGt69gMUcMRjwHJgZIUmGOcYQb/1SkM24IRFDCf+Z1F+uVQJQTdxzSrYXNaYr38Huy39I1SXz
o74NRo/PHawy4V1jliOhmuSD6Y06mZ/MIl1eforI+nvV2ZBmZ7p6oUpttEOXch/j388nDhLsIUrk
/GBRCLmpWseURU/qk6qzq6urZfnExkx/V2KMnXVB6QXUa0O60hdL+/YzxiV1z5SDUXX0aY38YMJi
xcH6+TGDDeX15WCBS2AEv4pVJbGF0FWiJkVvS+CH9IOPKfzf0xxcIfc/gud7Xcr8ETCZPwZm3Slg
spD/+Ce4b63LU2r5wWRtCWrTGnrL6aqTYCpMgV2nZPsS1yS6mb3ghcDYylW48sgdMzIBv0PnOe+K
Qg3IGbGro/gJQuJM1GAhCwyoAx/ehQCxgZfBlPF+IInykvefdQSw7Hv2I65waOAuZH4kGuAZezh0
HvkryO9G/h3kh5HfifyvkI9G/mnk+5HnkN+B/L8gj3qKo/SEfy2ZW4l1wvAV9fKUiZ5mi1JkZqs9
4dB2rMOItM53w1uNlB68+7I0UbHm/Q2RWbgjszgwPsIG7PXZ8RFakN+FPBEac94R0lshN2H4uIb2
vskSI5JcThgbYQnWYSOzcIW3GN+VDFCHLdej9GXsxYX8GuT7kF+O/Mrx3muQXx7pvTnnCLZeivmq
8bKHkV8YKduU86xAcmGoRnpR055CR9OiHMRKiXkwH3OJNCfYpSekX1hjhTesMQKkT8d1BdTcSf8K
sEwSZLmJwsZqUhxCXZD5SOE+/rNhxl/lYS2yiwmwYibJSh9gsA3Xp90GJq7Pv/QQnuBBPl/QekjX
KkuaWOtpsprEGBvxEr+8T+sGs7z3vIY7eZQ3iErTzzWQzvYF1B8sfY3Xi3ONrLTS8u9CArQVUIvD
ZgkXFxZOlE+MZSwvD/xGIt3h0D+PQuZFATIuSdNhQKpxCXiLB3DX5CdpmbzvQw2Z+4AnE/fz+dGy
lO7SEn46cCWD10nGxevU3r/+HDAnjgLTh3gJcQrxCuJniNcRbyJ+iziL+CXi14jWDAD3aQ5iYHJK
3PAvmsAah9YvHBoZBfMnK1/UGHE8UhQOXRx9kb8puiO6zTeB5QtB1hRQk9k6jxbyZ6ksqgEl7vp5
XEG8kGOkc+wf/VDKtEYPTLUqLspNhoivCRdeKjmveO+CwfiZdM/6b8JtCUzxp6nHZMVw6PXwmH8i
hX+Ubpz+5NQk0APerX2MJXY42vMOelWnZ6JVKX5PfyhlZsT2bx0lmTB8LAjZU4RuB5iTQPCA8Tt8
1CViUxbGWUNiQhCObnE94nqN/6NICnbyoaFBuKJe1gQBnRq8OVrIAuEp6rlMeqjij/DM8KRsGPrH
IFiUg8dBdXJ5JRiNvUcqZ/b6KkmR+0huylIhDdJTqgRIW5Wi8M7sDYC/JhdIVy9fIarQH7Bdxt6e
Gta/vxwCq+bJvK9rNy4mRzhvIXA+GZ6ycpTq6ZHgVx65V+7nArJunzYcSqIrGeoKrnF+BrWa4TZ5
IKxlA3e0qxez2JKNtPzkDm35T9iS83J+drxl6A5t+USQ+Jc7z6N+f9DKYVtFwIgz66mEjDPoGzcH
IVcmFACDvZSHIUeGNojyJeGWcXv1AMBBp53KisNbJPC95TqXqRfBEjX4fVCd4CvBYOzdg7uws5KY
SFEVvzr9GO5OdOUyvbIvoNFUriym9BcPplQ+r4mG5RJYM4Z9+pN86iU4+o16s0eTO1W8WvxKuRzW
lic++CBPhK8zJ0f6x35e2r4E0o29T2H/T4/3T6VPLWHSjX1nK2f2/Qr3/j2JWnItLNP/q0SmKYtj
0ZJWS5DWIhG0oMSrLI6xgtAkQfo26XWYiSdBLJyYHFnTO/fI9E5JdbKmhrHEiWh3jWr1kt5wSHM3
3r7kRDgUdafZz3QvwXu29d5HkrHXV/Mkf20YAirtkl61Ohzi7n6OPu9CDzALjwFzBlGN+A3en7cQ
T/TQuOjlU3IvmFemT4W4rp85Yvdy+15bqOji0CvkCbH+867nXApDApCSQl4jQJ5GeNnhSSmBbXXn
UiayE2OIBQYI/LCiM6UK4ut28onizhQmM37ghL1GX1lFbJckyPuDqOjuhMSq4xUr9JOqvl9BpidU
fSH15H01DKlxgUSvPDDJ63NGeQPOaATnNUPS/sn75fsn7Jf7D/GpQ5ARF0g6uiLlTdSIwMh0jLQm
CTMwnSjQSAmtGHqjGb7p3Xm2ZNybg2G0ucNx/ie1e9RHeRh8cyQfCsb9Oudn0pY+FuUHY1VdTFeM
75nyWH/DPEVXdERSX16lVXURjNVSRyBHISbhGEQg5sleSDVDd5AxZcG+Mi4rJDBYZ9KIHH09iMkj
6PPRi8v9pPAQxpOvYJ41TKyr1KN+D/xoBHdI7B1hMf3BCItnnzcis4CgHAFjVIBJ1T8WG9BplN7o
AGMK1K1wxHsxWPOAeQfO/OsgKUBrkPUNxpiPOmsWJXgtGBAoUS/427hG4RMPGI7z5FI+XNUm0NhS
vBZUToPMT4SxWuW3GbQy7wXlAcbWgzP7Q5ALyHEUhYkYON/ubTG+eH+Vdpn+SZ67uCzlSZ65yM6u
4WtKwQx7Fb5E1K/uu09KioDSH3B9B3ci15ol4o5nxwi5xsQTJFuPti/rNuXDobTbk/eTIowLcReU
XUq/yrebHxmkeyLvivIzhVG4x0xhNOoVU8h1TZTCoZjbxJwNk71Xpe1WVjBZ08QJuN+p4mRMY9CW
015v3wLc/XsR/utbEw5A6rtSEu76H4XEwJgVVxq1sLvMYPlUuGf9WFAX0Jof3romPWXViHcj7QZu
QSoxT9g/2WuFH0tNJ9GnoM/5fR/6nF5griOl9+OVY2N3BFJpFHHUZYYX+W7BBsaI/U+xThhoclAf
oHq/ABJPTN4fDv3wliX31Yh2/FSic+bG53wsMmdaKxzy33oBo3mld7Ok8o/t6AujA9eJ0c5L15VH
Pne973oJo6xoidi6+W+GVL7kXgWem+VOnj/5pCTRSEAjORc5F98/9/Jb98/9ME+Gr2pJ/mk8dYVE
T/1TQSYRcy0fJzGzKnm+lDEwM58sA5GYoUvlnyyt9zyu57z3suWiydziJuZiL9dDplVfv5sti0jA
/EepGNcRHYl87DiSXDBD/WyN9YsBw5z17s8lY/YVYW72iJCbHS0+rj+KPqfPk2sdRKvwO8GK3AXx
fYm2tWLb34n5c1TZFy6+g5YuNaN6RWzfoCYDSufWrtDkMQOGolR5auxUzEdyNrrHZNoJXiYc5iWB
FBqvH+bvoK6lpsX+cLXmqutCNd2hkJjo0UP9HE32ZwOG2YnujyViYnN2iw1o42gMgTethNq4JHzv
cU5tE+ekL1jOyTk0TQmrOYd2pXvBDwGUlQ+XOkY3gYy+L/Q7qA1MgiccB06x+/bibn4UjB6KmkW5
D4Mex15+irDFwfomrTfB5eBmB5WrRzYh/UrsWNS6DnKJCDdaRreZwPwPFVVw1jWCc/Xyt3H2LQ03
R1oc+kLZbxiIwpNoD65btM7RxxuEdYv6sN9mTLVCs8PL28UmB2QliSsca51Ni6d7pgDkzRBVmbOG
IIsR8gs07hX63MgZ5ednuvvc8wrB+DBGH/XiLw1vQ6m2Qg+Dzni6p8sqdIy57HB5ZaoMtqfZ7ar1
3L4ED+2FzIFspwgmxs27G8pZX2kFdxhujI4q8GU3adw+TnWTYmJ7U4qaQQp+Li2wVzj28G8LC3CG
pkhqFGZiahBmYTo1wqcIM+1a4My7+dPiXMcgnFefX39KoiVXxDlOnWeOA6wnhDkOYn1BnO04jrfh
E9TSjyTGLEky8zWJNV+RSEG3FIe68IieagPnnlrABeOgHnVDgTlDJO4sdRcCk+/DevlzVXmfXtyW
xV0k7iW4si+Eg/o/SIaZURiTzjdOtZABk32X60lc51VJhSeXtH6qY7cUNrE+tN0Oeo5wY/voU6gz
fgbAh6B6cA7pMGLOCWD8rwJTYwXmA/SR8UhvWoApQfop5gHL/xWp/zV8c6FsGPmkbGB2IH8BdW/O
FmCMaE8IIoH6XdRFlsU3p+nFRR/XWxrWNfQ2PI+zmhyZx9xRRQqIay5zGB8NBeV432dIbGDEpvMs
w5jg0GU2cBn5euT3IX8F+U7k9yB/Ffl85L+D/FJbiicqFy5++/KzuOMMSpNRutgW5WUDK20KTPtt
MZgKNq2n1qNjEss4zJ3HHiag52ePUB/6yDRiKwDwZsK3HbNt4dBXd6KMu3QxIN8L2ZMF1m/TBNRL
sYXBCuKzwW2YPhN8F9NdwT6NTkMtsR7H3RGsTyGpbU4l9ntCQ/sF7wbHHOzvt3fkQP9BZFMPUexd
KkdLIxcMJrlvlXN5dTQQm9xbt7BhEeSqBFfRSs+9kDJM34I55jQwo1bKAwGN2qofTjZ16d4rG3vX
yn3VC8GLLy0nmXkvFBvGudJ3m9lcLYv0Jw98pVZbmWF1ujzwjZbeUIPBaa+CtyI3lNqXCkeZXd79
FG8ZBPN8x3b1T/mswXlOlVeOcUVUACMLM3j32lYa0Xp3h3EVTXcgVblXsV8ZOM5vHVYEjlk3CzOc
yUG2+16oF+cLl94YgYxHrpM5qyRI7Rx/C70rfeQSkf6bhGsveo53CdoVBstNjMeVgT5eNqwK1K4w
4PtAETgKac5v1GaMg1Kdcd7kIJn2mWRG3Yn2xXW/7Sp1xRhKtVXqfgszRGxH0AIVbdPrOrbpQYF+
VtHFFr/AT4rMaqJg1cViTJGlC6rvhVrv9WcODin8sc4uuFAVUMf6l29TYOyp8GaDD+8B1Xl6B6ju
NiGvRmgQJXwc0LtA/yfQfwv0PxqkpkE/7lC/8+xi5f5orwJ34qGhNxwKXwv4quQ5zFAeZKdwwuNw
oe7xlFp4r+6qFkz079G9UFlYsZfW6Me433kZ8mCo9PLjKdHezpQfOauwphGIaQYovfdCuWFIVwaO
wAnnZ2plQOXVaWK9x52KvXFeVSAWI9OCwVdyZUOKQL8VhtIvQzYMU+s2IEajVoE4+bLPycztxBko
A9E9et079N9jHWP+ok4V6Mf9uH4XcqIFZYCz6dT9VvkQcvn9auVeUsQWH5Si/S1wuIpM+0bCkXEs
uMQVM+aP6sD8+7q4SPtf3VXh7qm8xWp22qtSIky4PB0WTlce+rHrTLmy53crzswHAYykcC//5RD9
V3EYfQYxKo6sn9ZvNphgXyZ683uhV++ix3B0846huQbWV12g8rQ6SYnGzQU2oM1MFjifilXF6pjo
Mh27zq6L4by16ma7jtXF7OGLBmRmzhddsox3lnK+Wl5Twu1LxHfaLZsqSuOm3G0bpYLxToS+O3M0
QuW+uxEKxntIJwTChYluYqp2Lm8AE7UY2m1soMpRiTRwfUxnX5IesnOBWvUNIx15F+zhz14Eo9Op
3skdPsYzAzU7j/Fnz5MC1hab9TXeKM77LxK9DeZ7kGm5xPoWF0TvrGVrY7Qwt6KycDufM8B2b3fF
WrJEnTq+d0CzJB88P6uOyzQOkOnxed9gD9E4h2n2SptmWyK+H1l/Q0FVodoT7yaFxLabvyUuvg6Z
CjEHLR2etbDgOrH1Ncy7jrG2WHod0klGEXybz8BXRIYzwx50ZTjhxi6MyDj/Y4Vme43L59qJEVf5
CL6zrd+IRofRObHJaNc17ebL0DcaKuJdO8rZ7m2uHfNni6RwN76+weoRPqn/8/6QWZW2Voneifv/
3DaiL+h6bcxvwI1weDRuzI/I4tHuC+Hwerw30UoA1oByvGPVmH+e3qUgYdJeZZTxSJUIPdYxIMVX
y/kUIEVx2X4R8mYOgqnT2WnXuoltD1qtUvNme7S7zLjFqXFvcTIYG2xG+0fTBOQ3OZUzaSpDvsM5
dSZNSXHKynanFtGBMRCY2+1sd7+rJmIFb4lcoNI2sKLe3oY79fVNyCSiDXagj7Y27JBa0FMlRzzV
Jzf71ikA30MY80t32EDAsxmjdjCtcvobwqEPUDLoceOOsgHd1hbrl0hrt+ZbP0fK+gNbz2/VySey
iWWsv6qTphM7J6IXYr07zVgKfv6SWOWENDna2yWOKCO16Xk25gA5wHWFQy/dXOQkEG+CAxzqlW40
CxzOj9UJbtZPph3A+RvS5P4nCrPgabypL7t8S0lxfG5IjDM+1xlVstOo7TCYdsExV3c1Pc3b4hz7
c/rVao0nIaJPz2H7w1KuaYZT617u9rtlZoWXeomihUV2xREG6P/6yy76b7sf1yZH7cpw5i1SoG+w
QLyReJmDK81wKAYj89qb6EmBerwCyLdlOOBQFEorb6L1trLDy1NOugxZIPz+GhgvazGGFL68NmUR
mIgxafFn6o+voS0clEsZwEpUJ+AGYQhSBiFDsAgOIUcoxnUlBhH/FzrzAOpRxIZTW46YcXLMfne+
AowJ4xr6j/gnqJ8nsEyJZeoFhgWZC/IXzFjQX97eBKuaYB20NzUj0wzrmmHNJti8CVY3QkcbrG6D
jo5GeLh+c+NqQ327YfWmDW6DGZa2trS2bWk1rKrfuDoX5lHhhsYNbRu3GprbDWs2rV+fi53Vb6xf
1dG4cbxSB63fsam1cTy/urG9ee39Hha3bTG0d9S3rm5uXWto2JqbmwuVG9tWNba3U8Ga+ub1jVjr
0Y1tmKMtDB1b3Y1YZ31jfXujoX1Ls7vRUA+tzYYt9dgxTTvaaIqSDW3QgjOBtZhrQwGmhq1thtbG
MYamY3w7Nq2nEkxR0lLfWg+dbdDZiD1iJ1vrYZIGmA6M675G2ok0Eek2pJNqgXmaypG+g1QCIPuQ
nkNK/7Woke6n9ZAeQqpB+i1aHyn9r4k2mdB/m7VId6Fcj/Qc5lcgFTGvXpks80coMMcpTQbmJKVR
wPwY6UrMH0H6BZafphTzryPlkoA5S8uxn58hTUb6JtIopD9BenZ8HjeQ/grpH5C+Tef5d9bJPQ7M
M3+xjvvzvb/uv17v/XXeXx+NmXN7xuLm0p6xeLu6ZyzeppTG3JTSuLuRUnvT/vnzD6xpXjf/8bIn
5tXN/9NXTpMKMMiMYKrFGC/DDKn5aZBeng4Z5RnoKzIhKyoLLMUWsMZZIfuxbMjJzsF3Wy7kyfIU
SlVUdMzkZLVGq9NPSSktmz9v6aLKAjk79nH0k+PHsrLIx419CjkmhFXK5QSUrBLYP31KwspYlpFx
tDHLyrEiPgA42hDF2BkHHDfWjVzBsQqFXBEpk2NOLqMpfgB0TOXY8LQ2cOMzwZp0PjI6AoP3Gj9a
nxACMmZcgB8+Och9HjlWKVPK/1T49z+mHpNmxCZEI6IN0YLCFhS2oLAFhS0oxAsTMRvtKGtHWTvK
OlBGzUgHCtFuUBMCeI/ovYNWrIcXi15DaEIZVqO2BppQ1oSyDSjb0Dw2CSN9NSE2YPkGLE9DPh2R
gchEZCEsCCsiG5GDyEXkIfIR+JyBQoQNUYSYhihGTEfMQMxEzELMRsxBvIJ4EDEXUYIoRfCIMsQ8
xHxEOWIBogJhRzgQTsRCxCLEYsRDiErEEkQV4mFENWIp4hHEo4gaxDLEcro+XLcLKVoX2IprfYzy
KKNn0IBYhVg9fg5rEGsRTePns46eC2I97QfROn5WbsQ/IDYi2hEd42e5GbEF4aFjIDppHRxoI3a2
EStsbBxbP4zvpWkc2eN52vd/pRv14/m2v1Ci/28duq83dH/v7y3d179e70aUbakf2zt0evBz+LOs
bXxP/6drRg8Da7HiWixYixXXYmEnytClQifK0JNQh4L+5c8y9LLUx0IDyhpQ1oCyBpQ1oMyNMjfK
3Chzo8zd9n8zhuzvfGhwZDLy54/50/efBH/9yWhL2X9Tjh+BSCdsDP2SkpJS57H/q4/QTqLpl5iY
aIa/We9vru8/AKg22z4=
"""
# --- END GENERATED ---


def u32(b, o): return struct.unpack_from(">I", b, o)[0]
def die(msg): print("ERROR: " + msg); sys.exit(1)
def align(x, a): return (x + a - 1) // a * a


# ---------------------------------------------------------------------------
# VPK0 (the compression the e-Reader uses for programs)
# ---------------------------------------------------------------------------
class _BitReader:
    def __init__(self, data, pos=0): self.d = data; self.bitpos = pos * 8
    def bit(self):
        b = (self.d[self.bitpos >> 3] >> (7 - (self.bitpos & 7))) & 1; self.bitpos += 1; return b
    def bits(self, n):
        v = 0
        for _ in range(n): v = (v << 1) | self.bit()
        return v

def _read_tree(br):
    stack = []
    while True:
        if br.bit() == 0:
            stack.append(br.bits(8))
        else:
            if len(stack) < 2: break
            r = stack.pop(); l = stack.pop(); stack.append((l, r))
    return stack[0] if stack else None

def _read_value(br, tree):
    n = tree
    while isinstance(n, tuple):
        n = n[1] if br.bit() else n[0]
    return br.bits(n)

def vpk0_decode(data):
    if data[:4] != b"vpk0": raise ValueError("not VPK0 data")
    size = int.from_bytes(data[4:8], "big"); method = data[8]
    br = _BitReader(data, 9)
    offs = _read_tree(br); lens = _read_tree(br)
    out = bytearray()
    while len(out) < size:
        if br.bit():
            if method == 1:
                init = _read_value(br, offs)
                if init < 3:
                    back = ((init + 1) + (_read_value(br, offs) << 2)) - 8
                else:
                    back = (init << 2) - 8
            else:
                back = _read_value(br, offs)
            n = _read_value(br, lens)
            st = len(out) - back
            if st < 0: raise ValueError("bad VPK0 back-reference")
            for i in range(n): out.append(out[st + i])
        else:
            out.append(br.bits(8))
    return bytes(out[:size])

class _BitWriter:
    def __init__(self): self.out = bytearray(); self.acc = 0; self.n = 0
    def bit(self, b):
        self.acc = (self.acc << 1) | (b & 1); self.n += 1
        if self.n == 8: self.out.append(self.acc); self.acc = 0; self.n = 0
    def bits(self, v, n):
        for i in range(n - 1, -1, -1): self.bit((v >> i) & 1)
    def flush(self):
        while self.n: self.bit(0)
        return bytes(self.out)

def _huffman_lengths(freqs):
    syms = [s for s, f in freqs.items() if f > 0]
    if len(syms) == 1: return {syms[0]: 0}
    cnt = itertools.count()
    h = [(f, next(cnt), s) for s, f in freqs.items() if f > 0]
    heapq.heapify(h)
    nodes = {}
    while len(h) > 1:
        f1, _, a = heapq.heappop(h); f2, _, b = heapq.heappop(h)
        nid = ("n", next(cnt)); nodes[nid] = (a, b)
        heapq.heappush(h, (f1 + f2, next(cnt), nid))
    root = h[0][2]; lens = {}
    def walk(n, d):
        if isinstance(n, tuple) and n and n[0] == "n" and n in nodes:
            walk(nodes[n][0], d + 1); walk(nodes[n][1], d + 1)
        else:
            lens[n] = d
    walk(root, 0)
    return lens

def _tree_from_lengths(lens):
    items = sorted(lens.items(), key=lambda kv: (kv[1], kv[0]))
    if len(items) == 1: return items[0][0], {items[0][0]: ""}
    codes = {}; code = 0; prev = items[0][1]
    for i, (s, l) in enumerate(items):
        if i > 0:
            code = (code + 1) << (l - prev); prev = l
        codes[s] = format(code, "0%db" % l)
    root = [None, None]
    for s, c in codes.items():
        n = root
        for ch in c[:-1]:
            k = int(ch)
            if n[k] is None: n[k] = [None, None]
            n = n[k]
        n[int(c[-1])] = s
    def conv(n):
        return (conv(n[0]), conv(n[1])) if isinstance(n, list) else n
    return conv(root), codes

def _write_tree(bw, t):
    def emit(n):
        if isinstance(n, tuple):
            emit(n[0]); emit(n[1]); bw.bit(1)
        else:
            bw.bit(0); bw.bits(n, 8)
    emit(t); bw.bit(1)

class _Coder:
    def __init__(self, codes): self.codes = codes; self.ws = sorted(codes)
    def width_for(self, v):
        bl = v.bit_length()
        for w in self.ws:
            if w >= bl: return w
        return None
    def cost(self, v):
        w = self.width_for(v)
        return None if w is None else len(self.codes[w]) + w
    def emit(self, bw, v):
        w = self.width_for(v)
        for ch in self.codes[w]: bw.bit(int(ch))
        bw.bits(v, w)

def _offset_values(back):
    l = back % 4
    return [back // 4 + 2] if l == 0 else [l - 1, back // 4 + 2]

def _choose_coder(values):
    if not values: return _Coder({1: ""}), 1
    bl = defaultdict(int)
    for v in values: bl[v.bit_length()] += 1
    maxbl = max(bl)
    cur = set(range(0, maxbl + 1))
    def total(ws):
        ws = sorted(ws)
        if not ws or ws[-1] < maxbl: return None, None
        freq = defaultdict(int)
        for b, c in bl.items():
            w = next(x for x in ws if x >= b); freq[w] += c
        lens = _huffman_lengths(freq)
        t = sum(c * (lens[w] + w) for w, c in freq.items())
        t += 9 * len(lens) + len(lens)
        return t, lens
    best, blens = total(cur)
    improved = True
    while improved:
        improved = False
        for w in sorted(cur):
            if len(cur) == 1: break
            cand = cur - {w}
            t, l = total(cand)
            if t is not None and t < best:
                best, blens, cur = t, l, cand; improved = True
    tree, codes = _tree_from_lengths(blens)
    return _Coder(codes), tree

def _match_len(data, i, j, n, maxlen):
    lim = min(maxlen, n - i)
    if lim <= 0 or data[j] != data[i]: return 0
    lo = 1; step = 4
    while lo + step <= lim and data[j:j + lo + step] == data[i:i + lo + step]:
        lo += step; step *= 2
    hi = min(lim, lo + step)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if data[j:j + mid] == data[i:i + mid]: lo = mid
        else: hi = mid - 1
    return lo

def _find_matches(data, i, chains, maxchain, maxlen=0x7FFF):
    n = len(data); res = []
    if i + 3 > n: return res
    best = 0; cnt = 0
    for j in reversed(chains.get(data[i:i + 3], ())):
        if cnt >= maxchain: break
        cnt += 1
        if i + best < n and data[j + best:j + best + 1] != data[i + best:i + best + 1]: continue
        L = _match_len(data, i, j, n, maxlen)
        if L > best:
            best = L; res.append((i - j, L))
    return res

def _parse(data, offc, lenc, maxchain):
    n = len(data)
    chains = defaultdict(list)
    INF = float("inf")
    cost = [INF] * (n + 1); cost[0] = 0
    choice = [None] * (n + 1)
    allm = [None] * n
    for i in range(n):
        allm[i] = _find_matches(data, i, chains, maxchain)
        if i + 3 <= n: chains[data[i:i + 3]].append(i)
    for i in range(n):
        c = cost[i]
        if c == INF: continue
        lc = c + 9
        if lc < cost[i + 1]: cost[i + 1] = lc; choice[i + 1] = (i, 0, 0)
        for back, L in allm[i]:
            oc = 0; ok = True
            for v in _offset_values(back):
                x = offc.cost(v)
                if x is None: ok = False; break
                oc += x
            if not ok: continue
            cands = set(range(2, min(L, 12) + 1)); cands.add(L)
            for w in lenc.ws:
                b = (1 << w) - 1
                if 2 <= b <= L: cands.add(b)
            for ln in cands:
                lcst = lenc.cost(ln)
                if lcst is None: continue
                t = c + 1 + oc + lcst
                if t < cost[i + ln]: cost[i + ln] = t; choice[i + ln] = (i, back, ln)
    toks = []; p = n
    while p > 0:
        i, back, ln = choice[p]
        toks.append((i, back, ln)); p = i
    toks.reverse()
    return toks

def vpk0_encode(data, iters=4, maxchain=128):
    """Deterministic VPK0 encoder (method 1). Same input -> same output on any Python 3.7+."""
    offc = _Coder({w: format(i, "04b") for i, w in enumerate([2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15])})
    lenc = _Coder({w: format(i, "03b") for i, w in enumerate([2, 3, 4, 5, 6, 8, 10, 12])})
    best = None
    for _ in range(iters):
        toks = _parse(data, offc, lenc, maxchain)
        ovals = []; lvals = []
        for i, back, ln in toks:
            if ln: ovals += _offset_values(back); lvals.append(ln)
        offc, otree = _choose_coder(ovals)
        lenc, ltree = _choose_coder(lvals)
        bw = _BitWriter()
        bw.out += b"vpk0" + len(data).to_bytes(4, "big") + bytes([1])
        _write_tree(bw, otree); _write_tree(bw, ltree)
        ok = True
        for i, back, ln in toks:
            if ln == 0:
                bw.bit(0); bw.bits(data[i], 8)
            else:
                vals = _offset_values(back)
                if any(offc.width_for(v) is None for v in vals) or lenc.width_for(ln) is None: ok = False; break
                bw.bit(1)
                for v in vals: offc.emit(bw, v)
                lenc.emit(bw, ln)
        if not ok: continue
        out = bw.flush()
        if best is None or len(out) < len(best): best = out
    return best


# ---------------------------------------------------------------------------
# The e-Reader program: original (from your disc) + this project's code
# ---------------------------------------------------------------------------
def hook_code():
    code = zlib.decompress(base64.b64decode("".join(HOOK.split())))
    if hashlib.sha1(code).hexdigest() != HOOK_SHA1: die("the embedded patch code is corrupt (re-download the script)")
    return code

def split_program(orig):
    """my_original.bin -> (design block, container header, decompressed program image)"""
    design, prog = orig[:DESIGN_SIZE], orig[DESIGN_SIZE:]
    hdr = prog[:CONTAINER_HDR]
    clen = struct.unpack_from("<H", prog, CONTAINER_HDR)[0]
    image = vpk0_decode(prog[CONTAINER_HDR + 2:CONTAINER_HDR + 2 + clen])
    return design, hdr, image

def build_program(orig, hook, check=True):
    """Return the patched my_original.bin built from the original one and the hook code."""
    if check and hashlib.sha1(orig).hexdigest() != ORIG_SHA1:
        die("my_original.bin is not the original US version. Nothing changed.")
    design, hdr, image = split_program(orig)
    if struct.unpack_from("<I", image, 8)[0] != ORIG_ENTRY or len(image) > HOOK_BASE - PROG_BASE:
        die("unexpected e-Reader program layout. Nothing changed.")
    img = bytearray(image)
    img += b"\0" * (HOOK_BASE - PROG_BASE - len(img))
    img += hook
    struct.pack_into("<I", img, 8, HOOK_BASE)        # entry -> entry_stub, which calls hook_init then the original entry
    img = bytes(img)
    comp = vpk0_encode(img)
    if vpk0_decode(comp) != img: die("internal error: compression check failed. Nothing changed.")
    payload = struct.pack("<H", len(comp)) + comp
    h = bytearray(hdr)
    struct.pack_into("<I", h, 0x2C, len(payload))
    body = bytes(h) + payload
    body += b"\0" * ((-len(body)) % 32)
    new = design + body
    if check and hashlib.sha1(new).hexdigest() != NEW_SHA1:
        die("the rebuilt e-Reader program doesn't match the tested build. Nothing changed.")
    return new


# ---------------------------------------------------------------------------
# GameCube disc image (GCM), RARC archive and main program (DOL)
# ---------------------------------------------------------------------------
def read_fst(f):
    f.seek(0); hdr = f.read(0x440)
    if len(hdr) < 0x440 or u32(hdr, 0x1C) != 0xC2339F3D:
        die("this is not a plain GameCube ISO (GCM). Convert it to .iso with Dolphin first.")
    gid = hdr[:6].decode("ascii", "replace")
    fst_off, fst_size = u32(hdr, 0x424), u32(hdr, 0x428)
    f.seek(fst_off); fst = f.read(fst_size)
    n = u32(fst, 8); strtab = n * 12
    entries = []
    for i in range(n):
        w0, a, b = struct.unpack_from(">III", fst, i * 12)
        isdir = (w0 >> 24) != 0; no = w0 & 0xFFFFFF
        e = fst.index(b"\0", strtab + no)
        entries.append((isdir, fst[strtab + no:e].decode("ascii", "replace"), a, b))
    return hdr, gid, fst_off, entries

def parse_rarc(arc):
    if arc[:4] != b"RARC": die("forest_2nd.arc is not an uncompressed RARC archive (unexpected game version?)")
    data_off = u32(arc, 0x0C) + 0x20
    nnodes, node_off, nent, ent_off, strlen_, str_off = struct.unpack_from(">IIIIII", arc, 0x20)
    ent_off += 0x20; str_off += 0x20
    for i in range(nent):
        eid, eh, attr_name, doff, dsize = struct.unpack_from(">HHIII", arc, ent_off + i * 0x14)
        nm_off = attr_name & 0xFFFFFF
        e = arc.index(b"\0", str_off + nm_off)
        if arc[str_off + nm_off:e] == FILE_NAME.encode() and not ((attr_name >> 24) & 2):
            return dict(entry_pos=ent_off + i * 0x14, attr=attr_name >> 24, doff=doff, dsize=dsize, data_off=data_off)
    die("my_original.bin not found inside forest_2nd.arc")

def build_arc(arc, info, newfile):
    """Append the new file at the end of the archive's data area and point the entry at it."""
    arc = bytearray(arc)
    data_len = u32(arc, 0x10)
    new_rel = align(data_len, 32)
    body = arc[:info["data_off"] + data_len]
    body += b"\0" * (info["data_off"] + new_rel - len(body))
    body += newfile + b"\0" * (align(len(newfile), 32) - len(newfile))
    added = len(body) - (info["data_off"] + data_len)
    struct.pack_into(">II", body, info["entry_pos"] + 8, new_rel, len(newfile))
    struct.pack_into(">I", body, 0x04, len(body))
    struct.pack_into(">I", body, 0x10, data_len + added)
    field = 0x18 if info["attr"] & 0x20 else (0x14 if info["attr"] & 0x10 else 0x1C)
    struct.pack_into(">I", body, field, u32(body, field) + added)
    return bytes(body)

def locate(f):
    hdr, gid, fst_off, entries = read_fst(f)
    if gid != GAME_US and not gid.startswith("GADE"):
        die("game ID is %s, expected GAFE01 (Animal Crossing USA) or GADEXX (Animal Crossing Deluxe)." % gid)
    idx = [i for i, e in enumerate(entries) if not e[0] and e[1] == ARC_NAME]
    if not idx: die("forest_2nd.arc not found on the disc")
    return hdr, gid, fst_off, entries, idx[0]

def read_program_file(f, entries, ai):
    _, _, arc_off, arc_len = entries[ai]
    f.seek(arc_off); arc = f.read(arc_len)
    info = parse_rarc(arc)
    cur = arc[info["data_off"] + info["doff"]: info["data_off"] + info["doff"] + info["dsize"]]
    return arc, info, cur

def find_in_dol(f, hdr, needle):
    """(iso offset, memory address) of every occurrence of needle in the main DOL"""
    dol_off = u32(hdr, 0x420)
    f.seek(dol_off); dh = f.read(0x100)
    offs = struct.unpack_from(">18I", dh, 0)
    addrs = struct.unpack_from(">18I", dh, 0x48)
    sizes = struct.unpack_from(">18I", dh, 0x90)
    hits = []
    for o, a, s in zip(offs, addrs, sizes):
        if not s or s > 0x1000000: continue
        f.seek(dol_off + o); sec = f.read(s)
        i = sec.find(needle)
        while i >= 0:
            hits.append((dol_off + o + i, a + i)); i = sec.find(needle, i + 1)
    return hits

def read_dol_text(f, hdr):
    """[(iso offset, memory address, bytes)] for the DOL's text sections"""
    dol_off = u32(hdr, 0x420)
    f.seek(dol_off); dh = f.read(0x100)
    offs = struct.unpack_from(">18I", dh, 0)
    addrs = struct.unpack_from(">18I", dh, 0x48)
    sizes = struct.unpack_from(">18I", dh, 0x90)
    out = []
    for i in range(7):
        if sizes[i] and sizes[i] < 0x1000000:
            f.seek(dol_off + offs[i]); out.append((dol_off + offs[i], addrs[i], f.read(sizes[i])))
    return out

def gba_param_fix(f, hdr):
    """GBAInit sets __GBA[chan].param = &SecParams[chan] (4 x 0x40 bytes). The GBA boot code
    invalidates/flushes those blocks by cache line and hands them to the DSP, so they must be
    32-byte aligned. If they aren't, return the two instruction changes that point the four
    blocks at aligned addresses inside the same array (start rounded up, stride 0x20; only one
    GBA boots at a time and each boot rewrites its block). [] if aligned or not recognised."""
    def sx(v): return v - 0x10000 if v & 0x8000 else v
    for base_off, base_addr, code in read_dol_text(f, hdr):
        n = len(code) // 4
        for k in range(n):
            if struct.unpack_from(">I", code, k * 4)[0] != 0x939D00F8:          # stw r28,0xF8(r29)
                continue
            nxt = [struct.unpack_from(">I", code, j * 4)[0] for j in range(k + 1, min(n, k + 5))]
            if 0x3BBD0100 not in nxt or 0x3B9C0040 not in nxt:                  # addi r29,r29,0x100 / addi r28,r28,0x40
                continue
            stride_k = k + 1 + nxt.index(0x3B9C0040)
            for j in range(k - 1, max(-1, k - 40), -1):
                w = struct.unpack_from(">I", code, j * 4)[0]
                if (w >> 26) == 14 and ((w >> 21) & 31) == 28:                   # addi r28, rA, imm
                    ra = (w >> 16) & 31
                    for i in range(j - 1, max(-1, j - 24), -1):
                        x = struct.unpack_from(">I", code, i * 4)[0]
                        if (x >> 26) == 15 and ((x >> 21) & 31) == ra and ((x >> 16) & 31) == 0:   # lis rA, hi
                            base = (((x & 0xFFFF) << 16) + sx(w & 0xFFFF)) & 0xFFFFFFFF
                            if base % 32 == 0:
                                return []
                            imm = sx(w & 0xFFFF) + (32 - base % 32)
                            if not -0x8000 <= imm < 0x8000:
                                return []
                            new_w = (w & 0xFFFF0000) | (imm & 0xFFFF)
                            return [(base_off + j * 4, w, new_w), (base_off + stride_k * 4, 0x3B9C0040, 0x3B9C0020)]
                    return []
            return []
    return []

def reader_check(f, hdr, gid):
    """-> ("patch", iso_pos) | ("done", None) | ("missing", None)"""
    psae = find_in_dol(f, hdr, b"PSAE")
    if len(psae) == 1 and (gid != GAME_US or psae[0][1] == US_PSAE_ADDR):
        return "patch", psae[0][0] + 3            # "PSAE" -> "PSAJ": one byte
    if not psae and len(find_in_dol(f, hdr, b"PSAJ")) == 1:
        return "done", None
    return "missing", None


# ---------------------------------------------------------------------------
# Patch / undo
# ---------------------------------------------------------------------------
def undo(path, quiet=False):
    bk = path + ".acejp-backup"
    if not os.path.exists(bk):
        if not quiet: die("no backup file found (%s)" % bk)
        return False
    raw = open(bk, "rb").read()
    j = raw.index(b"\n"); meta = json.loads(raw[:j]); blob = raw[j + 1:]
    with open(path, "r+b") as f:
        f.seek(meta["fst_entry_pos"]); f.write(bytes.fromhex(meta["fst_entry"]))
        if meta["mode"] == "inplace":
            f.seek(meta["arc_off"]); f.write(blob)
        if meta.get("dol_fix_pos") is not None:
            f.seek(meta["dol_fix_pos"]); f.write(bytes.fromhex(meta["dol_fix_old"]))
        for pos, old in meta.get("dol_words", []):
            f.seek(pos); f.write(struct.pack(">I", old))
        f.flush()
        if meta["mode"] == "append":
            f.truncate(meta["iso_size"])
    os.remove(bk)
    if not quiet: print("Restored the original game files. Backup removed.")
    return True

def apply(path):
    hook = hook_code()
    if os.path.exists(path + ".acejp-backup"):
        print("Found an earlier patch - undoing it first...")
        undo(path, quiet=True)
    with open(path, "r+b") as f:
        hdr, gid, fst_off, entries, ai = locate(f)
        check, dol_fix = reader_check(f, hdr, gid)
        if check == "missing" and gid != GAME_US:
            die("couldn't find the e-Reader check in this Deluxe build. Nothing changed.")
        dol_old = b""
        if dol_fix is not None:
            f.seek(dol_fix); dol_old = f.read(1)
        island_fix = gba_param_fix(f, hdr) if gid != GAME_US else []
        arc, info, cur = read_program_file(f, entries, ai)
        _, _, arc_off, arc_len = entries[ai]
        cur_sha = hashlib.sha1(cur).hexdigest()
        if cur_sha != ORIG_SHA1:
            bk = path + ".acejp-backup"
            if cur_sha == NEW_SHA1:
                if island_fix or check == "patch":
                    die("this ISO already has this e-Reader program, but its backup file is missing (%s), so it "
                        "can't be updated. Build a fresh ISO and run this script on it. Nothing changed." % bk)
                die("this ISO already has this e-Reader program installed. Nothing changed.")
            if cur_sha in KNOWN:
                die("this ISO has an older version (%s) of the patch, but its backup file is missing (%s). "
                    "Start again from a clean ISO, then run this script on it. Nothing changed." % (KNOWN[cur_sha], bk))
            die("my_original.bin is not the original US version (already modified?). Nothing changed.")
        print("Building the e-Reader program from your disc (a few seconds)...")
        newfile = build_program(cur, hook)
        new_arc = build_arc(arc, info, newfile)
        f.seek(0, 2); iso_size = f.tell()
        others = [e[2] for i, e in enumerate(entries) if not e[0] and i != ai and e[2] > arc_off]
        others += [x for x in (fst_off, u32(hdr, 0x420)) if x > arc_off]
        next_off = min(others) if others else iso_size
        fst_entry_pos = fst_off + ai * 12
        f.seek(fst_entry_pos); fst_entry = f.read(12)
        if arc_off + len(new_arc) <= next_off:
            mode, new_off = "inplace", arc_off
            f.seek(arc_off); old = f.read(len(new_arc))
        else:
            mode, new_off = "append", align(iso_size, 0x8000)
            old = b""
        meta = dict(version=VERSION, mode=mode, arc_off=arc_off, arc_len=arc_len, iso_size=iso_size,
                    fst_entry_pos=fst_entry_pos, fst_entry=fst_entry.hex(),
                    dol_fix_pos=dol_fix, dol_fix_old=dol_old.hex(),
                    dol_words=[[pos, old_w] for pos, old_w, new_w in island_fix])
        with open(path + ".acejp-backup", "wb") as b:
            b.write(json.dumps(meta).encode() + b"\n" + old)
        if mode == "append":
            f.seek(iso_size); f.write(b"\0" * (new_off - iso_size))
        f.seek(new_off); f.write(new_arc)
        f.seek(fst_entry_pos + 4); f.write(struct.pack(">II", new_off, len(new_arc)))
        if dol_fix is not None:
            f.seek(dol_fix); f.write(b"J")
        for pos, old_w, new_w in island_fix:
            f.seek(pos); f.write(struct.pack(">I", new_w))
        f.flush()
    # verify
    with open(path, "rb") as f:
        hdr, gid, fst_off, entries, ai = locate(f)
        if dol_fix is not None:
            f.seek(dol_fix - 3)
            if f.read(4) != b"PSAJ": die("verification failed - run with --undo")
        for pos, old_w, new_w in island_fix:
            f.seek(pos)
            if f.read(4) != struct.pack(">I", new_w): die("verification failed - run with --undo")
        _, _, got = read_program_file(f, entries, ai)
        if got != newfile: die("verification failed - run with --undo")
    game = "Animal Crossing Deluxe" if gid != GAME_US else "Animal Crossing (US)"
    print("Patched OK (%s, version %s, %s). forest_2nd.arc: %d -> %d bytes." % (game, VERSION, mode, arc_len, len(new_arc)))
    if check in ("patch", "done"):
        print("The game now accepts the Japanese e-Reader+ by itself - no cheat code needed.")
    else:
        print("Keep the Gecko code 040DAA5C 5053414A enabled - it makes the game accept the Japanese reader.")
    if island_fix:
        print("Fixed the GBA link boot (island transfer): the GBA boot data is now 32-byte aligned.")
    print("Backup: %s.acejp-backup  (use --undo to restore)" % path)

def main(argv):
    if sys.version_info < (3, 7): die("Python 3.7 or newer is needed.")
    args = [a for a in argv[1:] if not a.startswith("--")]
    if not args or "--help" in argv or "-h" in args: print(__doc__ + "\nVersion " + VERSION); return 1
    p = args[0]
    if not os.path.isfile(p): die("file not found: " + p)
    if "--undo" in argv: undo(p)
    else: apply(p)
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
