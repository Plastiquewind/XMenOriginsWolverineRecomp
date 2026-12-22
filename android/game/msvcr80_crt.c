/* msvcr80.dll's start-up chains a few CRT hooks to the system CRT: sub_7813441A calls GetModuleHandleA("msvcrt.dll")
 * and stores the encoded addresses of msvcrt's _set_error_mode, set_terminate, set_unexpected, __set_app_type,
 * __get_app_type and three more, which msvcr80's own exports then call (msvcr80's __set_app_type, sub_7813113D,
 * calls the decoded hook at 0x781C3FDC first).
 *
 * The port aliases msvcrt.dll to the lifted msvcr80.dll (game.c), because XAPOFX1_1 imports CRT functions and data
 * from msvcrt.dll. That alias also answers GetModuleHandleA, so every hook pointed back at msvcr80 itself and its
 * __set_app_type called itself until the guest stack ran out (SIGSEGV just below the main thread's stack at start-up).
 *
 * The wrap takes the function's own "msvcrt.dll is not loaded" path instead: every hook holds the encoded null
 * pointer (_encoded_null, sub_78132BD0), which the exports compare against and then skip, and the function returns 0.
 * It saves and restores nothing because the original's only effects are those nine stores and EAX. */
#include "host.h"

void __wrap_sub_7813441A(void);

void __wrap_sub_7813441A(void)
{
    static const uint32_t hooks[] = {
        0x781C3FD4u, 0x781C3FDCu, 0x781C3FE4u, 0x781C3FE8u, 0x781C3FD0u,
        0x781C3FE0u, 0x781C3FD8u, 0x781C3FCCu, 0x781C3FECu,
    };
    uint32_t encoded_null = void_call_guest(0x78132BD0u, 0, NULL, 0);
    for (size_t i = 0; i < sizeof hooks / sizeof hooks[0]; ++i) MEM32(hooks[i]) = encoded_null;
    g_eax = 0;
    g_esp += 4u;   /* ret */
}
