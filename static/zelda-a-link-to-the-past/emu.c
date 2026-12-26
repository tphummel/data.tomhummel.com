/* Headless libretro (snes9x) driver: reads commands from stdin.
 * usage: emu CORE.so ROM SRM < commands
 *   run N | tap KEYS [hold] [after] | shot FILE.ppm | state FILE | restore FILE
 *   dump FILE (128 KiB work RAM) | peek ADDR LEN | poke ADDR BYTE | vram FILE | sram FILE
 * ADDR is a hex offset into work RAM ($7E0000 is 0). The SRM is copied into cartridge RAM
 * at start and is never written back; "sram FILE" writes the current cartridge RAM out.
 * Get the core and header without installing:
 *   apt-get download libretro-snes9x && dpkg -x libretro-snes9x_*.deb root
 *   curl -LO https://raw.githubusercontent.com/libretro/RetroArch/master/libretro-common/include/libretro.h
 * Build: cc -O2 -I. emu.c -o emu -ldl
 * KEYS: A B X Y SELECT START RIGHT LEFT UP DOWN L R, joined with '+'. */
#include <dlfcn.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "libretro.h"

static const char* KEYS[] = {"B","Y","SELECT","START","UP","DOWN","LEFT","RIGHT","A","X","L","R"};
static uint32_t held;
static unsigned char* frame;
static unsigned fw, fh;
static enum retro_pixel_format fmt = RETRO_PIXEL_FORMAT_0RGB1555;

static bool env(unsigned cmd, void* data) {
    switch (cmd) {
    case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT: fmt = *(enum retro_pixel_format*)data; return true;
    case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
    case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY: *(const char**)data = "."; return true;
    case RETRO_ENVIRONMENT_GET_CAN_DUPE: *(bool*)data = true; return true;
    default: return false;
    }
}
static void video(const void* data, unsigned w, unsigned h, size_t pitch) {
    if (!data) return;
    fw = w; fh = h;
    frame = realloc(frame, w * h * 3);
    for (unsigned y = 0; y < h; ++y)
        for (unsigned x = 0; x < w; ++x) {
            unsigned char* o = frame + (y * w + x) * 3;
            const unsigned char* row = (const unsigned char*)data + y * pitch;
            if (fmt == RETRO_PIXEL_FORMAT_XRGB8888) {
                uint32_t p = ((const uint32_t*)row)[x];
                o[0] = p >> 16; o[1] = p >> 8; o[2] = p;
            } else {
                uint16_t p = ((const uint16_t*)row)[x];
                int g6 = fmt == RETRO_PIXEL_FORMAT_RGB565;
                unsigned r = (p >> (g6 ? 11 : 10)) & 31, g = (p >> 5) & (g6 ? 63 : 31), b = p & 31;
                o[0] = r * 255 / 31; o[1] = g * 255 / (g6 ? 63 : 31); o[2] = b * 255 / 31;
            }
        }
}
static void audio(int16_t l, int16_t r) {}
static size_t audio_batch(const int16_t* d, size_t n) { return n; }
static void poll_input(void) {}
static int16_t input(unsigned port, unsigned dev, unsigned idx, unsigned id) {
    if (port || dev != RETRO_DEVICE_JOYPAD) return 0;
    return id < 12 ? (held >> id) & 1 : 0;
}
static void* sym(void* h, const char* n) {
    void* p = dlsym(h, n);
    if (!p) { fprintf(stderr, "missing %s\n", n); exit(1); }
    return p;
}
#define F(ret, name, args) ret (*name) args = (ret (*) args)sym(h, "retro_" #name)

int main(int argc, char** argv) {
    if (argc != 4) return fprintf(stderr, "usage: emu CORE ROM SRM\n"), 1;
    void* h = dlopen(argv[1], RTLD_NOW);
    if (!h) return fprintf(stderr, "%s\n", dlerror()), 1;
    F(void, set_environment, (retro_environment_t));
    F(void, set_video_refresh, (retro_video_refresh_t));
    F(void, set_audio_sample, (retro_audio_sample_t));
    F(void, set_audio_sample_batch, (retro_audio_sample_batch_t));
    F(void, set_input_poll, (retro_input_poll_t));
    F(void, set_input_state, (retro_input_state_t));
    F(void, init, (void));
    F(bool, load_game, (const struct retro_game_info*));
    F(void, run, (void));
    F(void*, get_memory_data, (unsigned));
    F(size_t, get_memory_size, (unsigned));
    F(size_t, serialize_size, (void));
    F(bool, serialize, (void*, size_t));
    F(bool, unserialize, (const void*, size_t));
    set_environment(env); set_video_refresh(video); set_audio_sample(audio);
    set_audio_sample_batch(audio_batch); set_input_poll(poll_input); set_input_state(input);
    init();

    FILE* f = fopen(argv[2], "rb");
    if (!f) return fprintf(stderr, "bad rom\n"), 1;
    fseek(f, 0, SEEK_END);
    struct retro_game_info game = { argv[2], NULL, ftell(f), NULL };
    void* rom = malloc(game.size);
    rewind(f);
    if (fread(rom, 1, game.size, f) != game.size) return 1;
    fclose(f);
    game.data = rom;
    if (!load_game(&game)) return fprintf(stderr, "load failed\n"), 1;

    unsigned char* sram = get_memory_data(RETRO_MEMORY_SAVE_RAM);
    size_t sram_size = get_memory_size(RETRO_MEMORY_SAVE_RAM);
    unsigned char* wram = get_memory_data(RETRO_MEMORY_SYSTEM_RAM);
    f = fopen(argv[3], "rb");
    if (!f || !sram) return fprintf(stderr, "bad save\n"), 1;
    size_t got = fread(sram, 1, sram_size, f);
    fclose(f);
    fprintf(stderr, "sram %zu of %zu bytes loaded\n", got, sram_size);

    char line[1024], cmd[16], a[900];
    while (fgets(line, sizeof line, stdin)) {
        int hold = 4, after = 30;
        unsigned addr, n;
        if (sscanf(line, "%15s %899s %d %d", cmd, a, &hold, &after) < 2) continue;
        if (!strcmp(cmd, "run")) {
            for (int i = atoi(a); i > 0; --i) run();
        } else if (!strcmp(cmd, "tap")) {
            held = 0;
            for (char* k = strtok(a, "+"); k; k = strtok(NULL, "+"))
                for (int i = 0; i < 12; ++i) if (!strcmp(k, KEYS[i])) held |= 1 << i;
            while (hold--) run();
            held = 0;
            while (after--) run();
        } else if (!strcmp(cmd, "shot")) {
            f = fopen(a, "wb");
            fprintf(f, "P6\n%u %u\n255\n", fw, fh);
            fwrite(frame, 3, fw * fh, f);
            fclose(f);
        } else if (!strcmp(cmd, "state") || !strcmp(cmd, "restore")) {
            size_t size = serialize_size();
            void* buf = malloc(size);
            int save = cmd[0] == 's';
            f = fopen(a, save ? "wb" : "rb");
            if (!f) fprintf(stderr, "state failed: %s\n", a);
            else if (save) { serialize(buf, size); fwrite(buf, 1, size, f); }
            else if (fread(buf, 1, size, f) != size || !unserialize(buf, size)) fprintf(stderr, "state failed: %s\n", a);
            if (f) fclose(f);
            free(buf);
        } else if (!strcmp(cmd, "dump") || !strcmp(cmd, "sram") || !strcmp(cmd, "vram")) {
            unsigned id = cmd[0] == 'd' ? RETRO_MEMORY_SYSTEM_RAM : cmd[0] == 's' ? RETRO_MEMORY_SAVE_RAM : RETRO_MEMORY_VIDEO_RAM;
            f = fopen(a, "wb");
            fwrite(get_memory_data(id), 1, get_memory_size(id), f);
            fclose(f);
        } else if (!strcmp(cmd, "peek") && sscanf(line, "%*s %x %u", &addr, &n) == 2) {
            printf("%05x", addr);
            for (unsigned i = 0; i < n && addr + i < 0x20000; ++i) printf(" %02x", wram[addr + i]);
            printf("\n");
        } else if (!strcmp(cmd, "poke") && sscanf(line, "%*s %x %x", &addr, &n) == 2) {
            if (addr < 0x20000) wram[addr] = n;
        }
    }
    return 0;
}
