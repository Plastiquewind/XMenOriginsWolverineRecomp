/* user32.dll!GetKeyboardLayout, which the host does not answer yet. The engine asks for the input locale once its
 * window and device are up; the host's virtual keys and scan codes follow a US layout, so the answer is US English
 * (0x04090409), what Windows returns for that layout whatever the thread. */
#include "host.h"

WINAPI_EXPORT("user32.dll", GetKeyboardLayout, 1) { return 0x04090409u; }
