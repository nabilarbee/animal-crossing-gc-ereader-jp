/* generated: e+ (Doubutsu no Mori e+) charset tables for the romaji converter */
#define RJ_SP 0
#define RJ_PUNCT 1
#define RJ_ALNUM 2
#define RJ_HIRA 3
#define RJ_KATA 4
#define RJ_OTHER 5
#define RJ_SMALLV 8
#define RJ_SMALLY 16
#define RJ_SOKUON 32
#define RJ_CHOON 64
static const u8 EP_CLS[256] = {
    3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3,
    3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3,
    0, 1, 1, 3, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
    2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1,
    1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2,
    2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 1, 3, 3, 1,
    3, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2,
    2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 1,
    0, 1, 1, 1, 1, 1, 4, 12, 12, 12, 12, 12, 20, 20, 20, 36,
    68, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4,
    4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4,
    4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 1,
    3, 3, 3, 3, 11, 11, 11, 11, 11, 19, 19, 19, 35, 0, 4, 4,
    4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4,
    4, 4, 4, 4, 4, 4, 4, 3, 3, 3, 3, 3, 3, 3, 3, 3,
    3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3,
};
static const char EP_RJ[256][4] = {
    "a", "i", "u", "e", "o", "ka", "ki", "ku",
    "ke", "ko", "sa", "shi", "su", "se", "so", "ta",
    "chi", "tsu", "te", "to", "na", "ni", "nu", "ne",
    "no", "ha", "hi", "fu", "he", "ho", "ma", "mi",
    "", "\x21", "\x22", "mu", "me", "\x25", "\x26", "\x27",
    "\x28", "\x29", "\x2a", "\x2b", "\x2c", "\x2d", "\x2e", "\x2f",
    "0", "1", "2", "3", "4", "5", "6", "7",
    "8", "9", "\x3a", "\x3b", "\x3c", "\xb4", "\x3e", "\x3f",
    "\x40", "A", "B", "C", "D", "E", "F", "G",
    "H", "I", "J", "K", "L", "M", "N", "O",
    "P", "Q", "R", "S", "T", "U", "V", "W",
    "X", "Y", "Z", "mo", "\x5c", "ya", "yu", "\x5f",
    "yo", "a", "b", "c", "d", "e", "f", "g",
    "h", "i", "j", "k", "l", "m", "n", "o",
    "p", "q", "r", "s", "t", "u", "v", "w",
    "x", "y", "z", "ra", "ri", "ru", "re", "\x3f",
    "", "\x2e", "\x22", "\x22", "\x2c", "\x2e", "o", "a",
    "i", "u", "e", "o", "a", "u", "o", "",
    "", "a", "i", "u", "e", "o", "ka", "ki",
    "ku", "ke", "ko", "sa", "shi", "su", "se", "so",
    "ta", "chi", "tsu", "te", "to", "na", "ni", "nu",
    "ne", "no", "ha", "hi", "fu", "he", "ho", "ma",
    "mi", "mu", "me", "mo", "ya", "yu", "yo", "ra",
    "ri", "ru", "re", "ro", "wa", "n", "vu", "\xbf",
    "ro", "wa", "o", "n", "a", "i", "u", "e",
    "o", "a", "u", "o", "", "", "ga", "gi",
    "gu", "ge", "go", "za", "ji", "zu", "ze", "zo",
    "da", "ji", "zu", "de", "do", "ba", "bi", "bu",
    "be", "bo", "pa", "pi", "pu", "pe", "po", "ga",
    "gi", "gu", "ge", "go", "za", "ji", "zu", "ze",
    "zo", "da", "ji", "zu", "de", "do", "ba", "bi",
    "bu", "be", "bo", "pa", "pi", "pu", "pe", "po",
};
/* hiragana codes */
#define K_HA 0x19
#define K_HE 0x1C
#define K_WO 0xC2
#define K_GA 0xE7
#define K_NO 0x18
#define K_NI 0x15
#define K_DE 0xF4
#define K_TO 0x13
#define K_MO 0x5B
#define K_YA 0x5D
#define K_YO 0x60
#define K_NE 0x17
#define K_SA 0x0A
#define K_WA 0xC1
#define K_ZO 0xF0
#define K_ZE 0xEF
#define K_DA 0xF1
#define K_KA 0x05
#define K_NA 0x14
#define K_RA 0x7B
#define K_N 0xC3 /* ん */
static int rj_vowel_or_y(u8 c) { return c == 0x00 || c == 0x01 || c == 0x02 || c == 0x03 || c == 0x04 || c == 0x5D || c == 0x5E || c == 0x60 || c == 0x91 || c == 0x92 || c == 0x93 || c == 0x94 || c == 0x95 || c == 0xB4 || c == 0xB5 || c == 0xB6; }
