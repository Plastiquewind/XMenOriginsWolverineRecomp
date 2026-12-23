"""The launcher's graphics choices in the game's settings files, and the way back (GraphicsRecord, WolverineConfig)."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'android/app/src/com/xmenoriginswolverinerecomp/port'

PROGRAM = r"""
package com.xmenoriginswolverinerecomp.port;
import java.io.File;
import java.nio.charset.*;
import java.nio.file.Files;
import java.util.*;
public class GraphicsCheck {
    static final Map<String, String> options = new HashMap<>();
    static File data, main;
    static void check(boolean ok, String what) { if (!ok) throw new AssertionError(what); }
    static String get(File file, String key) throws Exception { return GraphicsRecord.section(GraphicsRecord.read(file)).get(key); }
    static int start(String... pairs) throws Exception {
        options.clear();
        for (int i = 0; i < pairs.length; i += 2) options.put(pairs[i], pairs[i + 1]);
        return WolverineConfig.graphics(data, options::get);
    }
    static void write(File file, String text, boolean wide) throws Exception {
        Files.write(file.toPath(), wide ? ("\uFEFF" + text).getBytes(StandardCharsets.UTF_16LE) : text.getBytes(StandardCharsets.ISO_8859_1));
    }
    static final String MAIN = "[Engine.Engine]\r\nBloom=keep\r\n[SystemSettings]\r\nDynamicShadows=True\r\nBloom=True\r\nDetailMode=2\r\n"
        + "MaxShadowResolution=777\r\nStaticDecals=True\r\nDynamicDecals=True\r\nLightEnvironmentShadows=True\r\nTEXTUREGROUP_World=(MinLODSize=256,MaxLODSize=1024,LODBias=0)\r\n"
        + "TEXTUREGROUP_UI=(MinLODSize=1,MaxLODSize=4096,LODBias=0)\r\n\r\n[Other]\r\nA=\u00e9\r\n";
    public static void main(String[] args) throws Exception {
        data = new File(args[0]);
        File config = new File(data, WolverineConfig.CONFIG);
        config.mkdirs();
        main = new File(config, "WEngine.ini");
        check(start("graphics", "low") == 0 && !main.exists(), "before the game's first start there is nothing to change");
        new File(data, "graphics-originals.properties").delete();
        write(main, MAIN, false);
        byte[] before = Files.readAllBytes(main.toPath());
        check(start("graphics", "game") == 0 && start() == 0, "the game's default touches nothing");
        check(start("graphics", "low") == 1 && start("graphics", "low") == 0, "a preset is written once");
        check("256".equals(get(main, "MaxShadowResolution")) && "0".equals(get(main, "DetailMode")), "low values");
        start("graphics", "custom", "gfx_shadows", "off", "gfx_bloom", "0", "gfx_textures", "low");
        check("False".equals(get(main, "Bloom")), "custom values");
        check("(MinLODSize=256,MaxLODSize=1024,LODBias=2)".equals(get(main, "TEXTUREGROUP_World")), "a quarter: " + get(main, "TEXTUREGROUP_World"));
        /* The game's own menu switched "Low Detail Mode" on meanwhile. */
        String menu = "StaticDecals DynamicDecals LightEnvironmentShadows";
        Map<String, String> low = new HashMap<>();
        for (String key : menu.split(" ")) low.put(key, "False");
        write(main, GraphicsRecord.put(GraphicsRecord.read(main), low), false);
        for (String choice : new String[]{"low", "medium", "high", "custom", "game"}) {
            start("graphics", choice, "gfx_shadows", "high");
            for (String key : menu.split(" ")) check("False".equals(get(main, key)), key + " belongs to the game's menu (" + choice + ")");
        }
        for (String key : low.keySet()) low.put(key, "True");
        check(Arrays.equals(GraphicsRecord.put(GraphicsRecord.read(main), low).getBytes(StandardCharsets.ISO_8859_1), before), "everything else is back");
        System.out.println("graphics settings: presets, custom, record and restore work");
    }
}
"""


class GraphicsSettingsTest(unittest.TestCase):
    def test_apply_and_restore(self):
        home = os.environ.get('JAVA_HOME')
        if not home:
            self.skipTest('JAVA_HOME is not set')
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            source = folder / 'GraphicsCheck.java'
            source.write_text(PROGRAM, encoding='utf-8')
            sources = [APP / name for name in ('GraphicsRecord.java', 'WolverineConfig.java')]
            classes, data = folder / 'classes', folder / 'data'
            classes.mkdir()
            data.mkdir()
            for command in ([Path(home) / 'bin/javac', '--release', '8', '-encoding', 'UTF-8', '-d', classes, source, *sources],
                            [Path(home) / 'bin/java', '-ea', '-cp', classes, 'com.xmenoriginswolverinerecomp.port.GraphicsCheck', data]):
                result = subprocess.run(list(map(str, command)), capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_every_option_is_read(self):
        import json
        options = json.loads((ROOT / 'android/port.json').read_text(encoding='utf-8'))['options']
        offered = {o['key'] for o in options if o['key'].startswith('gfx_')}
        read = set(re.findall(r'"(gfx_[a-z_]+)"', (APP / 'WolverineConfig.java').read_text(encoding='utf-8')))
        self.assertEqual(offered, read)


if __name__ == '__main__':
    unittest.main()
