/* The resolutions of the game's options menu on a screen whose shape it does not know (resolutions.c); apart from it
 * for tests/test_menu_sizes.py. */
#ifndef MENU_SIZES_H
#define MENU_SIZES_H
#include <stdint.h>

/* The table in the executable: always ten entries, and the menu's labels are made from it. */
#define MENU_SIZE_COUNT 10
static const uint32_t menu_sizes_original[MENU_SIZE_COUNT][2] = {
    {800, 600}, {1024, 768}, {1280, 1024}, {1600, 1200}, {800, 480},
    {1152, 720}, {1280, 720}, {1680, 1050}, {1920, 1080}, {1920, 1200},
};

static inline int menu_same_shape(uint32_t w, uint32_t h, uint32_t width, uint32_t height)
{
    int64_t a = (int64_t)w * height, b = (int64_t)width * h, d = a > b ? a - b : b - a;
    return d * 100 < b * 2;                                       /* within 2 %: widths are rounded to 8 */
}

/* Puts up to three sizes in the shape of a width x height screen into the table: 540 and 720 lines, and 1080 lines or
 * the whole screen when it has fewer. They take the places of 1600x1200, 1920x1200, 800x480 and 1680x1050, in that
 * order, except for one that itself fits the screen. The widths are those the host lists (d3d9_modes.inc), because the
 * menu greys out a size that is not listed. A 16:9 screen has its sizes in the table already and keeps it.
 * Returns how many entries changed. */
static inline int menu_sizes_for(uint32_t width, uint32_t height, uint32_t table[MENU_SIZE_COUNT][2])
{
    static const uint32_t lines[] = {540, 720, 1080};
    static const uint8_t places[] = {3, 9, 4, 7};
    int changed = 0;
    unsigned place = 0;
    if (!width || !height || width < height || menu_same_shape(16, 9, width, height)) return 0;
    for (unsigned i = 0; i < 3; i++) {
        uint32_t h = lines[i], w;
        int known = 0;
        if (h >= height) { h = height; w = width; }
        else w = (uint32_t)((((uint64_t)h * width + height / 2) / height + 7) / 8 * 8);
        for (int k = 0; k < MENU_SIZE_COUNT; k++) known |= table[k][0] == w && table[k][1] == h;
        if (known) continue;
        while (place < sizeof places && table[places[place]][0] <= width && table[places[place]][1] <= height &&
               menu_same_shape(table[places[place]][0], table[places[place]][1], width, height)) place++;
        if (place == sizeof places) break;
        table[places[place]][0] = w;
        table[places[place]][1] = h;
        place++;
        changed++;
    }
    return changed;
}
#endif
