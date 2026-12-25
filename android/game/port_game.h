/* port_game.h of this port.
 *
 * What the generic host (android-win32-d3d9-host/host) needs to know about the game it runs. The host includes it as
 * "port_game.h"; the definitions it declares live in the game layer's C files (template/game.c). */
#ifndef PORT_GAME_H
#define PORT_GAME_H
#include <stddef.h>
#include <stdint.h>

/* ------------------------------------------------------------ identity */
#define PORT_GAME_NAME "X-Men Origins: Wolverine"           /* for logs */
/* Android log tag (logcat) and the files the host writes into userdata. */
#define PORT_LOG_TAG "Wolverine"
#define PORT_LOG_FILE "wolverine.log"
#define PORT_CRASH_FILE "wolverine-crash.txt"
/* The Java package of the game's activity, for JNI names and FindClass: both spellings must match. */
#define PORT_JAVA_PACKAGE "com/xmenoriginswolverinerecomp/port"
#define PORT_JNI(cls, method) Java_com_xmenoriginswolverinerecomp_port_##cls##_##method

/* ------------------------------------------------------- guest layout */
/* The installation directory as the guest sees it, the executable's folder below it and its name.
 * The PC Uncaged Edition puts Wolverine.exe in Binaries\ and its cooked data in WGame\CookedPC\. */
#define PORT_GAME_ROOT "C:\\Games\\Wolverine"
#define PORT_GAME_BIN "Binaries"
#define PORT_GAME_EXE "Wolverine.exe"
#define PORT_GAME_EXE_PATH PORT_GAME_ROOT "\\" PORT_GAME_BIN "\\" PORT_GAME_EXE
/* The arguments after the executable when nothing else gives a command line. */
#define PORT_GAME_ARGS ""
/* The engine plays through XAudio2 2.2 (the host's xaudio2.c). */
#define PORT_XAUDIO2 1
/* The game's data and userdata when no launcher passes folders (the command-line build). */
#define PORT_GAME_STORAGE "/sdcard/XMenOriginsWolverine"

/* ---------------------------------------------------------- platform */
/* Delisted disc-era game, never sold on Steam. */
#define PORT_STEAM_APP_ID 0u
/* Stack of guest threads. Large lifted bodies compiled without optimisation need more. */
#define PORT_HOST_STACK_SIZE (64u << 20)
/* 1: Turnip renders in sysmem unless the player's turnip-flags.txt says "gmem". */
#define PORT_TURNIP_SYSMEM 1
/* On PanVK a signal wakes only the waits on its object (threads.c), as in the Batman: Arkham ports (same engine family).
 * Not measured in this game yet; VOID_TARGETED_WAKES=0 in userdata/env.txt turns it off. */
#define PORT_TARGETED_WAKES_PANVK 1

/* ------------------------------------------------------------- tables */
/* System DLLs the host answers itself besides its own list (pe.c): no file is looked for. */
extern const char *const port_game_pseudo_dlls[];
extern const size_t port_game_pseudo_dll_count;

/* An import of one DLL that another lifted or host DLL answers (pe.c find_by_name). */
typedef struct { const char *from, *to; } port_dll_alias;
extern const port_dll_alias port_game_dll_aliases[];
extern const size_t port_game_dll_alias_count;

/* Registry values the guest reads (system.c), and the keys that exist without values. */
typedef struct { const char *key, *name; uint32_t type, dword; const char *text; } port_reg_value;
extern const port_reg_value port_game_registry[];
extern const size_t port_game_registry_count;
extern const char *const port_game_registry_keys[];
extern const size_t port_game_registry_key_count;

/* Lines of the installation's UTF-16 text files (with a BOM) the port serves changed, from the overlay
 * (files.c void_files_port_texts): "key=" lines of `path` (below PORT_GAME_ROOT, '\\' separated) get `text`
 * (UTF-8, BMP only). Entries of one file are adjacent. */
typedef struct { const char *path, *key, *text; } port_text;
extern const port_text port_game_texts[];
extern const size_t port_game_text_count;

/* -------------------------------------------------------------- hooks */
/* The game thread, once a frame (XInputGetState of controller 0). */
void port_game_frame(void);
/* PORT_STATE_* bits from any thread; PORT_STATE_UNKNOWN before the game can tell. The touch pad shows in
 * PORT_STATE_GAMEPLAY. */
enum {
    PORT_STATE_UNKNOWN = -1,
    PORT_STATE_GAMEPLAY = 1, PORT_STATE_PROMPT = 2, PORT_STATE_NO_PLAYER = 4, PORT_STATE_MOVIE = 8,
    PORT_STATE_CINEMATIC = 16, PORT_STATE_MENU = 32, PORT_STATE_PAUSED = 64,
};
int port_game_state(void);
/* Whether CreateFile of an existing file (leaf name) reports it missing, e.g. startup movies. */
int port_game_hidden_file(const char *leaf);

#endif
