/* Every resolution in the options menu that fits the screen can be chosen.
 *
 * The menu offers a fixed table (800x600, 1024x768, 1280x1024, 1600x1200, 800x480, 1152x720, 1280x720, 1680x1050,
 * 1920x1080, 1920x1200) and accepts an entry only when the Direct3D renderer's GetSupportedResolution
 * (sub_0131E3F0, reached through GDynamicRHI's vtable) gives the same size back. That function snaps to the nearest
 * IDirect3D9 adapter mode, and the host lists 16:9 modes only, so all but 1280x720 and 1920x1080 were refused with
 * "is not a supported fullscreen resolution on this computer". The Android surface scales any back buffer to the
 * screen, so a size is kept as asked when it is no larger than the render size; a larger one still snaps.
 *
 * thiscall: ecx = the RHI, [esp+4] = &width, [esp+8] = &height; ret 8.
 *
 * On a screen that is not 16:9 no entry of the table may fill it. The first call, while the game creates its window
 * and long before the menu, puts sizes in the screen's shape into the table (menu_sizes.h). */
#include <stdlib.h>
#include <string.h>
#include "host.h"
#include "menu_sizes.h"

#define MENU_SIZES 0x014F6140u

void __real_sub_0131E3F0(void);
void __wrap_sub_0131E3F0(void);

static void fit_menu_sizes(uint32_t width, uint32_t height)
{
    uint32_t table[MENU_SIZE_COUNT][2], old = 0;
    memcpy(table, GPTR(MENU_SIZES), sizeof table);
    if (memcmp(table, menu_sizes_original, sizeof table) || !menu_sizes_for(width, height, table)) return;
    int writable = void_vm_writable(MENU_SIZES, sizeof table);
    if (!writable) void_vm_protect(MENU_SIZES, sizeof table, 4 /* PAGE_READWRITE */, &old);
    if (!void_vm_writable(MENU_SIZES, sizeof table)) { void_log("[menu] the resolution table cannot be changed"); return; }
    memcpy(GPTR(MENU_SIZES), table, sizeof table);
    if (!writable) void_vm_protect(MENU_SIZES, sizeof table, old, &old);
    void_log("[menu] resolutions in the shape of the %ux%u screen added", width, height);
}

void __wrap_sub_0131E3F0(void)
{
    static uint32_t max_w, max_h;
    if (!max_w) {
        const char *w = getenv("VOID_RENDER_WIDTH"), *h = getenv("VOID_RENDER_HEIGHT");
        max_h = h ? (uint32_t)atoi(h) : 0;
        max_w = w && max_h ? (uint32_t)atoi(w) : 0xFFFFFFFFu;
        if (max_w != 0xFFFFFFFFu) fit_menu_sizes(max_w, max_h);
    }
    uint32_t pw = MEM32(g_esp + 4), ph = MEM32(g_esp + 8);
    uint32_t w = pw ? MEM32(pw) : 0, h = ph ? MEM32(ph) : 0;
    if (max_w != 0xFFFFFFFFu && w && h && w <= max_w && h <= max_h) {
        g_esp += 12;
        return;
    }
    __real_sub_0131E3F0();
}
