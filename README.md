# X-Men Origins: Wolverine for Android

Native Android ARM64 port of **X-Men Origins: Wolverine** (PC, Uncaged Edition), built by statically recompiling the
original x86 `Wolverine.exe` and the DLLs it loads to C, compiling that C for AArch64 with the Android NDK, and
supplying an Android Win32 / Direct3D 9 compatibility host. Direct3D 9 runs on Vulkan through DXVK, on the device's
driver or a bundled Mesa Turnip (PanVK on Mali GPUs, experimental), or on OpenGL ES 3.2 through the host's own renderer. No x86 emulator runs on the
phone.

> **The original port.** This repository is the original X-Men Origins: Wolverine Android port, and its official
> builds are published only on its [Releases](https://github.com/Plastiquewind/XMenOriginsWolverineRecomp/releases)
> page. Builds from forks are made and supported by their authors, not by this project.

> **Work in progress.** The port is under active development. Expect bugs, missing pieces and changes between
> builds.

**Bring your own game.** The port needs the files of your own copy of the PC version. This repository contains the
port, its build tools and pinned dependencies. The original executables, DLLs and game assets, and the C generated
from them, are not part of it.

This is an unofficial fan project, not affiliated with or endorsed by Raven Software, Activision, Marvel, 20th Century
Studios or their parent companies. The game and its content belong to their respective owners.

## Status and priorities

The port runs on a device and is under development. Its priorities are:

1. **Turnip.** DXVK on Mesa's Turnip driver (Adreno 6xx/7xx) is the renderer the port is built and tuned for.
2. **A physical controller.** The game is played with a gamepad: a handheld's built-in controls or a connected
   controller.
3. **Android devices with active cooling.** The game needs sustained CPU and GPU performance; handhelds with a fan
   hold it, passively cooled phones may throttle.

Everything else is secondary: other drivers on Adreno (the system Vulkan driver, the OpenGL ES renderer), touch-only
play, and phones without active cooling. These may work, but get less attention and testing.

**Adreno GPUs are supported; Mali GPUs are an experiment.** On ARM Mali and Immortalis GPUs the launcher offers DXVK on
Mesa's PanVK driver as an experimental renderer, next to OpenGL ES. It may be slow, show glitches or not start at all on
a given device. Bug reports from Mali devices are welcome and stay open, but they get less attention and may not be fixed.

Devices with any other GPU (Samsung Xclipse, Imagination PowerVR and others) may run the port, but problems on them are
not investigated or fixed, and bug reports from them are closed. The launcher says so once, before the first start.

Pull requests that fix something on a GPU other than Adreno are considered, but the maintainer can check few such
devices, if any: such a pull request must not change anything on Adreno, must include evidence from the contributor's own
device (device, GPU, driver version, before and after), and may break again in a later release without notice.

Tested on a Retroid Pocket 5 (Snapdragon 865, Adreno 650, active cooling) with DXVK on Turnip. The menus, movies,
gameplay, saves, a physical controller with rumble, and the on-screen pad work. The game's options
menu offers 16:9 resolutions and, on a screen of another shape, up to three that fill it (such as 1280x960 on a 4:3
screen); it greys out what does not suit the screen.

The experimental PanVK renderer was tested on one Mali device, a Samsung Galaxy S21 (Exynos 2100, Mali-G78): the title
and the start of the first level, at 800x480.

## Install and supply the game

1. Install the APK (Android 11 or later, arm64-v8a) from the
   [latest release](https://github.com/Plastiquewind/XMenOriginsWolverineRecomp/releases/latest), or your own build with
   `adb install -r --no-incremental build/apk/wolverine.apk`. An APK installs as an update only over one signed with
   the same key, and uninstalling the port deletes its saves.
2. Copy the `WGame`, `Engine` and `RavenShared` folders of the PC installation to the device, for example to
   `/sdcard/XMenOriginsWolverine/game`, or pack them into one ZIP. The folder you choose is the one that contains these
   three. The `Binaries` folder with the Windows program and its DLLs is not needed. A ZIP made without compression
   (_Store_) can be played without unpacking; an archive split into parts has to be joined into one file first.
3. In the launcher, choose **Folder…** or **ZIP archive…** on the **Game** page.
4. Choose a renderer on the **Display & graphics** page:
   - **DXVK (Turnip)**: DXVK on the bundled Mesa Turnip driver, for Adreno 6xx/7xx. The default.
   - **DXVK (Vulkan)**: DXVK on the device's own Vulkan driver, which needs Vulkan 1.3 and DXT (BC) textures.
   - **DXVK (PanVK) · experimental**: DXVK on the bundled Mesa PanVK driver, offered on Mali GPUs only.
   - **OpenGL ES**: the host's Direct3D 9 on OpenGL ES 3.2, for devices where no DXVK choice runs. The default on Mali.
5. Press **Play**.

The game's settings, saves and logs are in `Android/data/com.xmenoriginswolverinerecomp.port/files/userdata`: the saves
in `Documents/Wolverine/WGame/SaveData`, the log in `wolverine.log`, and the reason of a crash in
`wolverine-crash.txt`.

## Launcher options

- **Game language** (Game): English, French, Italian or Spanish, for text and speech. A language missing from your
  game files starts in English.
- **Frame rate limit** (Display & graphics): 30, 40, 45 or 60 fps (the default), or the screen's highest refresh rate.
- **FPS counter** (Display & graphics): off (the default), the frame rate, frame times, or those plus the system.
- **On-screen controls** (Controls): _Auto_ (the default) hides the pad while a physical gamepad is connected; it can
  also be always visible or always hidden. Its opacity can be set, and the camera is either a virtual right stick or
  swipes.
- **Rumble through the device** (Controls): the device vibrates when the controller in use has no rumble motor. On by
  default.
- **Crash monitor** (Diagnostics): off by default. With it on, the launcher shows why the game crashed and offers the
  report to attach to an issue.
- **Remove files the game does not use…** (Storage, on the Game page): deletes the Windows program, its DLLs and the
  `Docs` folder from the game folder on the device, after showing their count and size.

- **Graphics quality** (Display & graphics): Low, Medium, High, or Custom, which shows each setting on its own. Game
  default brings back the values the game came with. Applies from the next start.

Resolution, brightness, Low Detail Mode and sound are set in the game's own menu; the launcher does not touch them.

### Settings menu in the game

Swipe the handle at the edge of the screen inwards, hold Select (Back) on a gamepad, or press Android's Back key: a
settings menu opens over the game, which stands still meanwhile. The frame rate limit, FPS counter, on-screen
controls and rumble change at once, and the on-screen pad's buttons can be moved and resized. Back, B or a tap
beside the menu closes it. A keyboard's Escape key still goes to the game.

## Build

Requirements:

- Windows 10 or 11 (x64) with your own copy of the PC game installed.
- Python 3.11 or newer with the packages of `requirements.txt`.
- Android SDK with build-tools 36.0.0, a platform (android-37), CMake and NDK 27.2.12479018; JDK 17 or newer.
- Git, and the [Vulkan SDK](https://vulkan.lunarg.com/) for `glslangValidator` (shader compiler for DXVK).
- The input files named with their SHA-256 in `config/modules.json`: the game's executable and DLLs, the Visual C++
  2005 runtime, `XAPOFX1_1.dll` from the DirectX redistributable and the PhysX 2.8.1 system software.

Clone with `git clone --recursive`. The tools find the game, the SDK and the JDK through `WOLVERINE_GAME_DIR`,
`ANDROID_SDK_ROOT` and `JAVA_HOME`; anything else can be set in `local.json`, copied from `local.example.json`.

```powershell
python -m pip install -r requirements.txt
python ext/android-port-native-libs/tools/fetch_panvk.py   # the PanVK driver for Mali GPUs
python tools/check_toolchain.py
```

`check_toolchain.py` builds an APK whose launcher opens but which has no game in it. It proves the setup before the
long part, and needs no game files. The first run downloads a few hundred MB and builds the native libraries from
upstream sources, except the experimental PanVK driver, which `fetch_panvk.py` downloads finished.

The lift reads its images from `game_pc/` and refuses any whose hash differs from `config/modules.json`. The game's
executable has to be unpacked first; this repository has no tool for that. It also needs
the list of function starts for each image, `config/<module>.functions.json`, which `tools/make_catalogs.py` writes
from an analysis of those images. With both in place:

```powershell
python tools/lift_wolverine.py                          # generated/: the C for the executable and its DLLs
python ext/android-port-build/tools/make_pe_tables.py   # after any lift
python tools/protocol_plans.py                          # after any lift, about 25 minutes and 6 GB of memory
python ext/android-port-build/tools/build_android.py --shared
python ext/android-port-build/tools/build_apk.py --library build/android/libwolverine.so   # build/apk/wolverine.apk
```

`protocol_plans.py` writes the plans of the optimised build. Use it instead of the shared analysis tools: they read a
different image of this executable than the C was lifted from, and a build with their plans crashes at the start.
`build_android.py --no-call-protocol` builds without the plans, which is slower to run but useful to compare against.

A full build takes about 15 minutes. `game_pc/`, `analysis/` and `generated/` are derived from your copy of the game and
are gitignored. The launcher's backdrop and the loading screen are composed at build time from the installed game
(`tools/launcher_art.py`), so the repository holds none of the game's art; the app icon was drawn for the port.

`build_apk.py` signs with a local debug key unless a release key is configured (`PORT_KEYSTORE`, or `keystore` in
`local.json`).

## Releases and updates

The launcher checks this repository's releases for a newer version and opens the APK's link in the browser; the player
installs it from there. It reads `update.json`, which the workflow `.github/workflows/update-manifest.yml` builds from
the published releases and attaches to the latest one. The workflow needs **Settings → Actions → General → Workflow
permissions: Read and write**. The version comes from the `v*` tag on the checked-out commit.

## Repository layout

| Path | Contents |
| --- | --- |
| `android/game` | What the host needs to know about the game: `port_game.h`, the hooks and fixes, `build.json` |
| `android/app` | The game activity, its input handling, the icons, the manifest and resources |
| `android/port.json` | The launcher's description of the port: renderers, game files, options, update repository |
| `config` | The pinned input images |
| `tools` | This game's analysis, lift and build tools |
| `ext/android-win32-d3d9-host` | The Win32 / Direct3D 9 host and the Direct3D 9 on OpenGL ES renderer |
| `ext/x86-recomp-lifter` | The x86-to-C lift on pcrecomp |
| `ext/android-port-native-libs` | DXVK, Mesa Turnip, vkd3d-shader and OpenAL Soft, built from pinned sources; the pinned PanVK driver |
| `ext/android-port-launcher` | The launcher |
| `ext/android-port-app` | Shared Java of the game activity |
| `ext/android-port-build` | The native and APK builders, PE tables and device tools |

The folders under `ext` are git submodules.

## License and credits

The port is licensed under the GNU General Public License, version 3 or (at your option) any later version; see
`LICENSE`. Its game layer (`android/game`), app and analysis tools (`tools`) belong to this port;
`tools/disasm32_local.py` is adapted from pcrecomp (MIT).

It runs on the shared repositories made from the
[Batman: Arkham City port](https://github.com/Plastiquewind/BatmanArkhamCityRecomp) by this port's author, and its touch
controls and launcher options come from the author's earlier ports. Those repositories contain code from
[phys-winner](https://github.com/phys-winner)'s ports (GPL-3.0), by way of their
[Unreal Tournament 3 port](https://github.com/phys-winner/pc_decomp_ut3), on which the Arkham City port was built:

- the Win32 / Direct3D 9 host and its ARM64 runtime (`ext/android-win32-d3d9-host`), from their Heroes of Might and
  Magic V port, itself based on their The Void port;
- the x86 lifting tools (`ext/x86-recomp-lifter`), from their The Void and Heroes V ports;
- the launcher, and the reader that plays the game from a stored ZIP (`zipmount.c`), from their launcher base;
- DXVK's Android window code, from their Frostpunk port;
- the build tools in `ext/android-port-build`.

Third-party components keep their own licenses, listed with their notices in `THIRD_PARTY_NOTICES.md`: pcrecomp,
MojoShader, dlmalloc, AMD FidelityFX Super Resolution 1.0, DXVK, vkd3d-shader, OpenAL Soft, Oboe, libadrenotools,
linkernsbypass, Mesa Turnip, Mesa PanVK, fmt, Microsoft GSL, PFFFT and LLVM libc++.

Many thanks to phys-winner, the author of the [BioShock port](https://github.com/phys-winner/pc_decomp_bs1), for the
references and the inspiration.
