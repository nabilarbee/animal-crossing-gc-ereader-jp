/* Host build of hook/romaji.c + hook/letter.c for tests/test_letter.py: gcc -I hook tests/host/letter_host_test.c */
#include <stdio.h>
#include <string.h>
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;
#include "romaji.c"
#include "letter.c"
/* stdin: lines "L <hex 0x81c scan buffer>" or "D <hex 0x220 jp design>" -> hex output */
int main(void) {
    static char line[8192];
    while (fgets(line, sizeof line, stdin)) {
        char kind; static char hx[8000];
        if (sscanf(line, "%c %7999s", &kind, hx) < 2) continue;
        static u8 in[4096]; int n = 0;
        for (int i = 0; hx[i] && hx[i + 1]; i += 2) { unsigned v; sscanf(hx + i, "%2x", &v); in[n++] = v; }
        static u8 out[1024]; int on = 0;
        if (kind == 'L') { build_letter(in, out); on = 256; }
        else { convert_design(in, out); on = 0x220; }
        for (int i = 0; i < on; ++i) printf("%02x", out[i]);
        printf("\n");
    }
    return 0;
}
