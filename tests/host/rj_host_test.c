/* Host build of hook/romaji.c for tests/test_romaji.py: gcc -I hook tests/host/rj_host_test.c */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;
#include "romaji.c"
/* stdin lines: <cap_first> <hex src> [<hex name>] ; prints hex of output */
int main(void) {
    char line[4096];
    while (fgets(line, sizeof line, stdin)) {
        int cap; char hx[2048] = {0}, nh[64] = {0};
        if (sscanf(line, "%d %2047s %63s", &cap, hx, nh) < 2) continue;
        u8 src[1024]; int n = 0; for (int i = 0; hx[i] && hx[i+1]; i += 2) { unsigned v; sscanf(hx + i, "%2x", &v); src[n++] = v; }
        u8 nm[32]; int nn = 0; if (strcmp(nh, "-")) for (int i = 0; nh[i] && nh[i+1]; i += 2) { unsigned v; sscanf(nh + i, "%2x", &v); nm[nn++] = v; }
        u8 out[1024]; int on = rj_convert(src, n, out, sizeof out, cap, nn ? nm : 0, nn);
        for (int i = 0; i < on; ++i) printf("%02x", out[i]);
        printf("\n");
    }
    return 0;
}
