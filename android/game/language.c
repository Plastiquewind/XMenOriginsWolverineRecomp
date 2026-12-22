/* The game's language, text and speech, from the launcher's "game_language" option (PORT_OPTION_GAME_LANGUAGE).
 *
 * The game asks one function for its language, UE3's appGetLanguageExt (sub_008C2B30): the command line's LANGUAGE=,
 * else the installer's registry value HKLM\SOFTWARE\Activision\Wolverine GameLanguage (1 FRA, 2 ITA, 4 ESN), else
 * Language in WEngine.ini, which is "int". There is no installer here, so the answer is always "int"; the three
 * letters of that answer are replaced, which leaves the player's configuration alone.
 *
 * A language whose start-up package is not in the installation (a copy without it) falls back to the game's own
 * answer instead of starting without texts and speech.
 *
 * cdecl: [esp+4] = the returned FString {TCHAR *data, int count, int max}, also returned in eax. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "host.h"

void __real_sub_008C2B30(void);
void __wrap_sub_008C2B30(void);

static const char *choose(void)
{
    static const char *const languages[] = {"FRA", "ITA", "ESN"};
    const char *option = getenv("PORT_OPTION_GAME_LANGUAGE"), *folder = getenv("PORT_PART_GAME");
    const char *mount = getenv("PORT_MOUNT_GAME");
    for (size_t i = 0; option && i < sizeof languages / sizeof languages[0]; ++i) {
        if (strcmp(option, languages[i])) continue;
        char path[1100];
        /* A game played from a stored ZIP has no folder to look in. */
        if (folder && !(mount && *mount)) {
            int size = snprintf(path, sizeof path, "%s/WGame/CookedPC/Startup_%s.xxx", folder, languages[i]);
            if (size > 0 && size < (int)sizeof path && access(path, F_OK)) {
                void_log("[language] %s is not in the installation (%s): the game's default instead", option, path);
                return "";
            }
        }
        void_log("[language] %s", languages[i]);
        return languages[i];
    }
    void_log("[language] the game's default (INT)");
    return "";
}

void __wrap_sub_008C2B30(void)
{
    static const char *chosen;   /* set to the same value by whichever thread asks first */
    const char *language = __atomic_load_n(&chosen, __ATOMIC_ACQUIRE);
    if (!language) {
        language = choose();
        __atomic_store_n(&chosen, language, __ATOMIC_RELEASE);
    }
    __real_sub_008C2B30();
    uint32_t data = MEM32(g_eax);
    if (!*language || !data || MEM32(g_eax + 4) != 4) return;   /* three letters and the terminator */
    for (uint32_t i = 0; i < 3; ++i) MEM16(data + 2 * i) = (uint16_t)language[i];
}
