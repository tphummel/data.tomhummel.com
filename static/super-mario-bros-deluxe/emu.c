/* Headless mGBA driver for Game Boy Color: reads commands from stdin.
 * usage: emu ROM SAVE < commands
 *   run N | tap KEYS [hold] [after] | shot FILE.ppm | state FILE | restore FILE
 *   dump FILE (32 KiB work RAM) | peek ADDR LEN | poke ADDR BYTE
 * Build (Debian/Ubuntu, package libmgba-dev):  cc -O2 emu.c -o emu -lmgba
 * Run it on copies of the ROM and save: the game writes to the save file.
 *   printf 'run 1500\ntap START 6 240\nshot title.ppm\n' | ./emu game.gba play.sav
 * KEYS: A B SELECT START RIGHT LEFT UP DOWN R L, joined with '+'. */
#include <mgba/flags.h>
#include <mgba/core/core.h>
#include <mgba/core/config.h>
#include <mgba/core/log.h>
#include <mgba-util/vfs.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void quiet(struct mLogger* l, int c, enum mLogLevel v, const char* f, va_list a) {}
static struct mLogger logger = { .log = quiet };
static const char* KEYS[] = {"A","B","SELECT","START","RIGHT","LEFT","UP","DOWN","R","L"};

int main(int argc, char** argv) {
    mLogSetDefaultLogger(&logger);
    struct mCore* core = mCoreFind(argv[1]);
    if (!core || !core->init(core)) return fprintf(stderr, "no core\n"), 1;
    mCoreInitConfig(core, NULL);
    unsigned w, h;
    core->desiredVideoDimensions(core, &w, &h);
    color_t* video = calloc(w * h, sizeof(color_t));
    core->setVideoBuffer(core, video, w);
    if (!mCoreLoadFile(core, argv[1])) return fprintf(stderr, "bad rom\n"), 1;
    if (!mCoreLoadSaveFile(core, argv[2], false)) return fprintf(stderr, "bad save\n"), 1;
    core->reset(core);

    char line[1024], cmd[16], a[900];
    while (fgets(line, sizeof line, stdin)) {
        int hold = 4, after = 30;
        unsigned addr, n;
        if (sscanf(line, "%15s %899s %d %d", cmd, a, &hold, &after) < 2) continue;
        if (!strcmp(cmd, "run")) {
            for (int i = atoi(a); i > 0; --i) core->runFrame(core);
        } else if (!strcmp(cmd, "tap")) {
            uint32_t mask = 0;
            for (char* k = strtok(a, "+"); k; k = strtok(NULL, "+"))
                for (int i = 0; i < 10; ++i) if (!strcmp(k, KEYS[i])) mask |= 1 << i;
            core->setKeys(core, mask);
            while (hold--) core->runFrame(core);
            core->setKeys(core, 0);
            while (after--) core->runFrame(core);
        } else if (!strcmp(cmd, "shot")) {
            FILE* f = fopen(a, "wb");
            unsigned cw, ch;
            cw = 160, ch = 144; /* no Super Game Boy border */
            fprintf(f, "P6\n%u %u\n255\n", cw, ch);
            for (unsigned y = 0; y < ch; ++y)
                for (unsigned x = 0; x < cw; ++x) fwrite(&video[y * w + x], 1, 3, f);
            fclose(f);
        } else if (!strcmp(cmd, "state") || !strcmp(cmd, "restore")) {
            int save = cmd[0] == 's';
            struct VFile* v = VFileOpen(a, save ? O_CREAT | O_TRUNC | O_RDWR : O_RDONLY);
            if (!v || !(save ? mCoreSaveStateNamed(core, v, 2) : mCoreLoadStateNamed(core, v, 2)))
                fprintf(stderr, "state failed: %s\n", a);
            if (v) v->close(v);
        } else if (!strcmp(cmd, "dump")) {
            /* 32 KiB work RAM: bank 0 at C000, then banks 1-7 at D000. */
            FILE* f = fopen(a, "wb");
            for (addr = 0xC000; addr < 0xD000; ++addr) fputc(core->rawRead8(core, addr, 0), f);
            for (n = 1; n < 8; ++n)
                for (addr = 0xD000; addr < 0xE000; ++addr) fputc(core->rawRead8(core, addr, n), f);
            fclose(f);
        } else if (!strcmp(cmd, "peek") && sscanf(line, "%*s %x %u", &addr, &n) == 2) {
            printf("%08x", addr);
            for (unsigned i = 0; i < n; ++i) printf(" %02x", core->busRead8(core, addr + i));
            printf("\n");
        } else if (!strcmp(cmd, "poke") && sscanf(line, "%*s %x %x", &addr, &n) == 2) {
            core->busWrite8(core, addr, n);
        }
    }
    core->deinit(core);
    return 0;
}
