/* game.c of this port: the definitions port_game.h declares. */
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

#include "port_game.h"

/* System DLLs the game imports that the host answers without a file (besides the host's own list in pe.c). */
/* The March 2009 D3DX: the host's D3DX answers it through d3dx_versions.c instead of a lift. */
const char *const port_game_pseudo_dlls[] = { "d3dx9_39.dll", "d3dx10_39.dll" };
const size_t port_game_pseudo_dll_count = sizeof port_game_pseudo_dlls / sizeof port_game_pseudo_dlls[0];

/* XAPOFX1_1 was linked against the system CRT; the port lifts VC8's
 * msvcr80.dll, which exports every symbol it imports, including data exports such as
 * _adjust_fdiv and _iob. Binding those data imports to host code thunks crashes. */
const port_dll_alias port_game_dll_aliases[] = { {"msvcrt.dll", "msvcr80.dll"} };
const size_t port_game_dll_alias_count = 1;

/* Registry values the game reads, e.g. its installation directory: {"HKLM\\Software\\Vendor\\Game",
 * "InstallDir", 1 (REG_SZ), 0, PORT_GAME_ROOT}; and every key that exists, parents included. */
/* PhysXLoader 2.8.1 (from the PhysX system software, lifted from its redistributable) loads PhysXCore.dll from
 * "<PhysXCore Path>\v2.8.1\" under this key. The folder need not exist: the host resolves a library by its file
 * name, and PhysXCore.dll is lifted. Without the value PhysX fails to initialise. */
const port_reg_value port_game_registry[] = {
    {"HKLM\\Software\\Ageia Technologies", "PhysXCore Path", 1u /* REG_SZ */, 0,
     "C:\\Program Files\\NVIDIA Corporation\\PhysX\\Engine"},
};
const size_t port_game_registry_count = sizeof port_game_registry / sizeof port_game_registry[0];
const char *const port_game_registry_keys[] = {
    "HKLM\\Software\\Ageia Technologies",
};
const size_t port_game_registry_key_count = sizeof port_game_registry_keys / sizeof port_game_registry_keys[0];

/* "key=" lines of the installation's UTF-16 text files to serve changed, e.g. PC-only prompts. */
const port_text port_game_texts[] = { {"", "", ""} };
const size_t port_game_text_count = 0;

/* The game thread, once a frame: poll the game's state here if the port needs it. */
void port_game_frame(void) {}

/* PORT_STATE_* bits; the touch pad shows in PORT_STATE_GAMEPLAY. Without a way to tell, report gameplay. */
int port_game_state(void) { return PORT_STATE_GAMEPLAY; }

/* 1 to make CreateFile of an existing file report it missing (leaf name), e.g. unskippable startup movies. */
int port_game_hidden_file(const char *leaf) { (void)leaf; return 0; }

/* The GLES renderer's shader pairs to prelink while a map loads (FNV-1a 64 of the vertex and pixel bytecode,
 * (D3DCOLOR input mask << 8) | alpha-test variant); none until collected from devices (shader_pairs.py). */
const uint64_t d3d_shipped_pairs[][3] = { {0, 0, 0} };
const uint32_t d3d_shipped_pair_count = 0;

/* After a GPU hang the driver goes on without the frames that were in flight, and the occlusion queries of
 * those frames never get a result. The host answers a query stuck for a second itself, and the rest of the batch
 * at once, but the engine moves on to the next query sooner than that: measured, it went without a frame for 70 s.
 * With a quarter of a second the game goes on at once. The limit also holds without a hang, when one query really
 * takes that long: an occlusion query is then answered as visible, which draws something hidden, and an event query
 * as passed. The host logs each case ("stuck"). userdata/env.txt still overrides this. */
__attribute__((constructor)) static void answer_stuck_queries_early(void)
{
    setenv("VOID_DXVK_QUERY_TIMEOUT_MS", "250", 0);
}
