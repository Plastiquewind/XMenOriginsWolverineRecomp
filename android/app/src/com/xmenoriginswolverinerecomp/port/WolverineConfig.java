package com.xmenoriginswolverinerecomp.port;

import java.io.File;
import java.io.IOException;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.UnaryOperator;

/** The launcher's graphics options (port.json "graphics" and "gfx_*") in the game's own settings, WEngine.ini.
 *
 *  The game's options menu keeps what it offers: the resolution, fullscreen, the brightness, and "Low Detail Mode",
 *  which switches StaticDecals, DynamicDecals and LightEnvironmentShadows together (sub_00681888) and shows itself as
 *  on whenever StaticDecals is off. None of these keys may be written here.
 *
 *  MaxMultisamples is not offered: the game reads it only for its settings structure (sub_00CB8040), never for its
 *  render targets, and 2 and 4 samples changed neither the picture nor the GPU's work. */
final class WolverineConfig {
    static final String CONFIG = "Documents/Wolverine/WGame/Config";

    private WolverineConfig() {}

    static Map<String, String> graphics(String preset) {
        LinkedHashMap<String, String> v = new LinkedHashMap<>();
        String[] keys = {"DetailMode", "DynamicShadows", "MotionBlur", "DepthOfField", "AmbientOcclusion", "LensFlares",
            "Distortion", "MaxShadowResolution", "MaxAnisotropy"};
        String[] values;
        if ("low".equals(preset)) values = new String[]{"0", "False", "False", "False", "False", "False", "False", "256", "2"};
        else if ("medium".equals(preset)) values = new String[]{"1", "True", "False", "True", "False", "True", "True", "512", "4"};
        else if ("high".equals(preset)) values = new String[]{"2", "True", "True", "True", "True", "True", "True", "1024", "8"};
        else return v;
        for (int i = 0; i < keys.length; i++) v.put(keys[i], values[i]);
        return v;
    }

    /** The launcher's own settings ("graphics" = custom), each from its option; a value it does not offer counts as the
     *  Medium one, which is also where every option starts. */
    static Map<String, String> custom(UnaryOperator<String> option) {
        LinkedHashMap<String, String> v = new LinkedHashMap<>();
        String shadows = one(option, "gfx_shadows", "medium", "off", "low", "high");
        boolean lit = !"off".equals(shadows);
        v.put("DynamicShadows", lit ? "True" : "False");
        v.put("MaxShadowResolution", "high".equals(shadows) ? "1024" : "medium".equals(shadows) ? "512" : "256");
        v.put("DetailMode", one(option, "gfx_detail", "1", "0", "2"));
        v.put("MaxAnisotropy", one(option, "gfx_anisotropy", "4", "2", "8", "16"));
        v.put("AmbientOcclusion", on(option, "gfx_ambient_occlusion", false));
        v.put("Bloom", on(option, "gfx_bloom", true));
        v.put("DepthOfField", on(option, "gfx_depth_of_field", true));
        v.put("MotionBlur", on(option, "gfx_motion_blur", false));
        v.put("LensFlares", on(option, "gfx_lens_flares", true));
        v.put("Distortion", on(option, "gfx_distortion", true));
        return v;
    }

    /** How much smaller the world's textures are: 1, 2 or 4. Only with custom settings. */
    static int textureDivisor(UnaryOperator<String> option) {
        if (!"custom".equals(option.apply("graphics"))) return 1;
        String textures = one(option, "gfx_textures", "game", "medium", "low");
        return "low".equals(textures) ? 4 : "medium".equals(textures) ? 2 : 1;
    }

    private static String one(UnaryOperator<String> option, String key, String normal, String... others) {
        String value = option.apply(key);
        return value != null && Arrays.asList(others).contains(value) ? value : normal;
    }

    private static String on(UnaryOperator<String> option, String key, boolean normal) {
        String value = option.apply(key);
        return (value == null || value.isEmpty() ? normal : "1".equals(value) || "true".equals(value)) ? "True" : "False";
    }

    /** The graphics choice, a preset or the player's own settings, into WEngine.ini; "game" gives it its original
     *  values back. option reads a launcher option by key. The game writes the file at its first start, so before
     *  that there is nothing to change. Returns how many files changed. */
    static int graphics(File userdata, UnaryOperator<String> option) throws IOException {
        String choice = option.apply("graphics");
        return new GraphicsRecord(new File(userdata, CONFIG), new File(userdata, "graphics-originals.properties"),
            "WEngine.ini", null, Collections.emptyMap(), Collections.emptyList())
            .apply("custom".equals(choice) ? custom(option) : graphics(choice), textureDivisor(option));
    }
}
