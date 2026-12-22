/* UE3's render command ring (FRingBuffer GRenderCommandBuffer at 0x01867824) between the game thread, which writes
 * commands, and the rendering thread (sub_00BA1C50), which runs them. The ring has no lock and counts on x86's store
 * order: the writer builds a command, then Commit stores the new write pointer; the reader loads the write pointer,
 * then reads the command. ARM may make those stores visible in the other order. On the Retroid Pocket 5 the
 * rendering thread loaded a command whose vtable was still zero and read guest address 4 at 0x00BA1CA6, about one
 * start in three. The wraps add the ordering x86 gives for free (the same fix as in the other UE3 ports):
 *   sub_008CAA70  AllocationContext constructor: reads the read pointer          -> acquire after
 *   sub_008CAAE0  AllocationContext::Commit: stores the write pointer (8CAAEF)   -> release before
 *   sub_008CFDD0  a second, byte-identical Commit (8CFDDF) most writers call     -> release before
 *   sub_008CAB30  BeginRead: reads the write pointer, returns the command        -> acquire after
 *   sub_008CAB80  FinishRead: stores the read pointer after the command ran      -> release before
 * No caller shares a translation unit with these bodies (functions_0538.c, functions_0542.c), so the linker's
 * --wrap reaches every call; the unwind funclets that jump to 0x8CFDD0 dispatch by address to the wrapped symbol. */
#include "host.h"

extern void __real_sub_008CAA70(void), __real_sub_008CAAE0(void), __real_sub_008CFDD0(void),
    __real_sub_008CAB30(void), __real_sub_008CAB80(void);
void __wrap_sub_008CAA70(void);
void __wrap_sub_008CAAE0(void);
void __wrap_sub_008CFDD0(void);
void __wrap_sub_008CAB30(void);
void __wrap_sub_008CAB80(void);

void __wrap_sub_008CAA70(void) { __real_sub_008CAA70(); __atomic_thread_fence(__ATOMIC_ACQUIRE); }
void __wrap_sub_008CAAE0(void) { __atomic_thread_fence(__ATOMIC_RELEASE); __real_sub_008CAAE0(); }
void __wrap_sub_008CFDD0(void) { __atomic_thread_fence(__ATOMIC_RELEASE); __real_sub_008CFDD0(); }
void __wrap_sub_008CAB30(void) { __real_sub_008CAB30(); __atomic_thread_fence(__ATOMIC_ACQUIRE); }
void __wrap_sub_008CAB80(void) { __atomic_thread_fence(__ATOMIC_RELEASE); __real_sub_008CAB80(); }
