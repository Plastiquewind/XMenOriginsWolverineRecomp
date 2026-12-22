/* The executable imports D3DX from the March 2009 SDK (d3dx9_39.dll, d3dx10_39.dll). The port does not lift those
 * DLLs: both are pseudo-DLLs (game.c), and the imports the host's D3DX already answers are forwarded here to its
 * implementation. These exports keep the same stdcall signature from the August 2007 SDK through June 2010, so a
 * forwarder only calls the host's shim, which reads the guest arguments and pops them itself.
 *
 * Left out, so they trap with their name if ever called: D3DXCreateMesh, D3DXSimplifyMesh, D3DXWeldVertices,
 * D3DXCleanMesh, D3DXUVAtlasPack and D3DXPreprocessShader (the engine's mesh import, lightmap UVs and runtime
 * shader compiling, none of which a cooked build runs) and D3DX10CompileFromMemory (the Direct3D 10 renderer). */
#include "host.h"

typedef struct { const char *dll, *name; const void_shim *target; } d3dx_forward;

static void forward(d3dx_forward *f)
{
    const void_shim *target = __atomic_load_n(&f->target, __ATOMIC_ACQUIRE);
    if (!target) {
        target = void_shim_find(f->dll, f->name, 0);
        if (!target) void_fatal("d3dx_versions: %s!%s has no host implementation", f->dll, f->name);
        __atomic_store_n(&f->target, target, __ATOMIC_RELEASE);
    }
    target->fn();
}

/* d3dx9_43.dll's lookup tries the host's d3dx9_25 and d3dx9_35 registrations. */
#define FORWARD(from, to, symbol) \
    static d3dx_forward symbol##_##from##_forward = { to, #symbol, NULL }; \
    static void symbol##_##from##_entry(void) { forward(&symbol##_##from##_forward); } \
    static const void_shim symbol##_##from##_shim VOID_SHIM_SECTION = \
        { #from ".dll", #symbol, 0, symbol##_##from##_entry };

FORWARD(d3dx9_39, "d3dx9_43.dll", D3DXCompileShader)
FORWARD(d3dx9_39, "d3dx9_43.dll", D3DXDisassembleShader)
FORWARD(d3dx9_39, "d3dx9_43.dll", D3DXCreateBuffer)
FORWARD(d3dx9_39, "d3dx9_43.dll", D3DXDebugMute)
FORWARD(d3dx9_39, "d3dx9_43.dll", D3DXUVAtlasPartition)
FORWARD(d3dx10_39, "d3dx9_25.dll", D3DXMatrixInverse)
