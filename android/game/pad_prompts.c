/* Button prompts name gamepad buttons.
 *
 * The game writes its hints with pad tokens ("[PRESS_HOLD_CAP] [LT] to Block") and turns them into either Xbox 360
 * button glyphs or the PC key bound to the action ("Press and hold Z to Block"). sub_00663120 makes that choice for
 * every caller: it answers 1 only when the first local player's PlayerInput has bUsingGamepad set (bit 0 of +0xD8)
 * and an XInput device slot is still marked connected. Here bUsingGamepad starts clear, so the title screen says
 * "Press Enter", and the game clears it again whenever a mouse axis moves, which the host's touch input does. The
 * port's controls are a gamepad or the on-screen pad, whose buttons carry the same Xbox labels, so the answer is
 * always 1. */
#include "host.h"

void __real_sub_00663120(void);
void __wrap_sub_00663120(void);

void __wrap_sub_00663120(void)
{
    g_eax = 1;
    g_esp += 4;
}
