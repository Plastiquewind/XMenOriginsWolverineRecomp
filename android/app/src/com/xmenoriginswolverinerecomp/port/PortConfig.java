package com.xmenoriginswolverinerecomp.port;

/** Names this port shares between Java and native code: keep them equal to android/game/build.json ("library")
 *  and android/game/port_game.h (PORT_LOG_TAG, PORT_LOG_FILE, PORT_CRASH_FILE). */
final class PortConfig {
    static final String LIBRARY = "wolverine";            /* lib<library>.so */
    static final String LOG_TAG = "Wolverine";            /* PORT_LOG_TAG */
    static final String LOG_FILE = "wolverine.log";       /* PORT_LOG_FILE, in userdata */
    static final String CRASH_FILE = "wolverine-crash.txt";   /* PORT_CRASH_FILE, in userdata: why the game stopped */
    static final String DXVK_LOG_FILE = "app_process64_d3d9.log";   /* DXVK's own log, in userdata */
    private PortConfig() {}
}
