"""The options menu's resolutions per screen (android/game/menu_sizes.h), checked against the modes the host lists
(d3d9_modes.inc): a size that is not listed is greyed out. On the PC, with the NDK's clang-cl; run with
python tests/test_menu_sizes.py."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "ext/android-win32-d3d9-host"
sys.path.insert(0, str(HOST))
from tests.host_environment import CLANG, environment   # the host's Windows compiler set-up

CODE = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "d3d9_modes.inc"
#include "menu_sizes.h"
int main(int argc, char **argv) {
    uint32_t w = (uint32_t)atoi(argv[1]), h = (uint32_t)atoi(argv[2]), t[MENU_SIZE_COUNT][2], m[D3D9_SCREEN_MODE_MAX][2];
    memcpy(t, menu_sizes_original, sizeof t);
    printf("%d\n", menu_sizes_for(w, h, t));
    unsigned n = d3d9_screen_modes(w, h, m);
    for (int i = 0; i < MENU_SIZE_COUNT; i++) {
        int listed = 0, moved = memcmp(t[i], menu_sizes_original[i], sizeof t[i]) != 0;
        for (unsigned k = 0; k < n; k++) listed |= m[k][0] == t[i][0] && m[k][1] == t[i][1];
        printf("%ux%u:%d:%d\n", t[i][0], t[i][1], listed, moved);
    }
    return argc != 3;
}
'''


class MenuSizes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        source = Path(cls.folder.name) / "menu.c"
        source.write_text(CODE)
        cls.exe = Path(cls.folder.name) / "menu.exe"
        env, linker = environment("x64")
        for command in ([CLANG, "/nologo", "/W4", "/WX", "/D_CRT_SECURE_NO_WARNINGS", "/I", ROOT / "android/game",
                         "/I", HOST / "host", "/clang:--target=x86_64-pc-windows-msvc", "/c", source, "/Fomenu.obj"],
                        [linker, "/nologo", "menu.obj", "/OUT:menu.exe"]):
            result = subprocess.run([str(part) for part in command], cwd=cls.folder.name, env=env, capture_output=True, text=True)
            if result.returncode:
                raise AssertionError(result.stdout + result.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def table(self, w, h):
        changed, *rows = subprocess.run([self.exe, str(w), str(h)], check=True, capture_output=True, text=True).stdout.split()
        return int(changed), {size: (listed == "1", moved == "1") for size, listed, moved in (r.split(":") for r in rows)}

    def test_other_shapes_get_sizes_that_fill_the_screen(self):
        for w, h, expected in [(1620, 1080, ["816x540", "1080x720", "1620x1080"]), (3200, 2136, ["1080x720", "1624x1080"]),
                               (2400, 1080, ["1200x540", "1600x720", "2400x1080"]), (2712, 1220, ["1608x720", "2408x1080"]),
                               (1280, 960, ["720x540", "960x720", "1280x960"]), (1280, 800, ["1152x720", "1280x800"]),
                               (2048, 1536, ["960x720", "1440x1080", "1600x1200"]), (1240, 1080, ["1240x1080"])]:
            _, sizes = self.table(w, h)
            self.assertEqual(len(sizes), 10, (w, h, sizes))
            for size in expected:
                self.assertIn(size, sizes, (w, h))
            for size, (listed, moved) in sizes.items():
                if moved:
                    self.assertTrue(listed, (w, h, size))
            self.assertIn("1280x720", sizes)

    def test_16_9_keeps_the_table(self):
        for w, h in [(1920, 1080), (1280, 720), (2560, 1440), (1366, 768), (0, 0), (1080, 2400)]:
            self.assertEqual(self.table(w, h)[0], 0, (w, h))


if __name__ == "__main__":
    unittest.main()
