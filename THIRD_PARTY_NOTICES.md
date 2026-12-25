# Third-party notices

This port runs on shared repositories made from the Batman: Arkham City Android port by this port's author
(<https://github.com/Plastiquewind/BatmanArkhamCityRecomp>), which was built on phys-winner's Unreal Tournament 3 port
(<https://github.com/phys-winner/pc_decomp_ut3>, GPL-3.0-or-later). From phys-winner's ports they contain:

- The Win32 / Direct3D 9 host and the ARM64 runtime (`ext/android-win32-d3d9-host`), from the Heroes V port, itself
  based on The Void port. Its license and original notices are retained in
  `ext/android-win32-d3d9-host/reference/homm5/`, and the copied files' hashes in
  `ext/android-win32-d3d9-host/dependencies-host.json`.
- The x86 lifting tools (`ext/x86-recomp-lifter/tools`), from The Void and Heroes V ports.
- The launcher (`ext/android-port-launcher`), including `zipmount.c`, from their launcher base.
- DXVK's Android WSI, from the Frostpunk port.
- The build tools in `ext/android-port-build`.

Upstream-derived portions retain the terms described below. Exact source and copied-file hashes are recorded in the
shared repositories' dependency records.

| Component | Revision/version | License | Retained notice |
| --- | --- | --- | --- |
| pcrecomp analysis and lifting tools; `tools/disasm32_local.py` is adapted from them | `904ac3129d0c9d05efbeec19a1dce6abbe7f5d26`, with the local lift fixes on <https://github.com/Plastiquewind/pcrecomp>, branch `android-port-fixes` | MIT | `ext/x86-recomp-lifter/reference/pcrecomp/LICENSE` |
| MojoShader, including marked local shader-compatibility extensions | `cf2661bcb55d9a8732e86f79922592d7efdf5383` | Zlib | `ext/android-win32-d3d9-host/reference/mojoshader/LICENSE.txt` |
| dlmalloc | 2.8.6, relicensed 2023 | MIT-0 | Notice at the beginning of `ext/android-win32-d3d9-host/reference/dlmalloc/malloc.c` |
| AMD FidelityFX Super Resolution 1.0 (`ffx_fsr1.h`) | 1.0 | MIT | `ext/android-win32-d3d9-host/reference/fsr1/FSR1-MIT.txt` |
| Adapted x87 sliding-window algorithm by sistemas3cecasem | NFSU2 revision `62a1d3a17fc7619b9d32df182b4b47d1a4f2e959` | MIT | Original patch and attribution in `ext/android-win32-d3d9-host/reference/homm5/x87-attribution/` |

MojoShader's sources contain marked local changes. They are an altered source snapshot and must not be represented as
an unmodified upstream release.

## Shipped native libraries

The APK bundles these libraries, built from the pinned upstream sources named below by the tools in
`ext/android-port-native-libs`, except the PanVK driver, which is downloaded finished. The licences are packaged in `assets/native-licenses/` and listed on the launcher's
third-party components page.

| Component | Revision/version | License | Notice shipped in the APK |
| --- | --- | --- | --- |
| DXVK Native, with the port's Android WSI and x86 COM bridge | 2.4.1, `0cf05780abd7250c2cd713b7749cf32180157cf5` | zlib/libpng | `DXVK.txt` |
| MinGW-w64 and native DirectX headers bundled with DXVK | Revision in the DXVK tree | LGPL and MinGW-w64 terms | `MinGW-w64 headers (DXVK).txt` |
| Mesa Turnip Vulkan driver (freedreno), built from source | Mesa 27.0.0-devel, `c5ef4bdfabf2e1a76d5e41ab8e5d75ddbc121275`, with local patches | MIT for Mesa's core; other licenses for some files, see Mesa's `docs/license.rst` | `Mesa Turnip.txt` |
| Mesa PanVK Vulkan driver for Arm Mali GPUs, built and patched by faux123 | PanVK faux123 universal 2.0.0 (Mesa 26.3.0-devel, `5a07217f`, with the patches of zenithblue-oss/panvk-kbase-android) | MIT | `Mesa PanVK.txt` |
| libadrenotools | `8fae8ce254dfc1344527e05301e43f37dea2df80` | BSD-2-Clause | `adrenotools.txt` |
| linkernsbypass (bundled with libadrenotools) | `aa3975893d83ef1bc84c321ec60c65fbf1287887` | BSD-2-Clause | `linkernsbypass.txt` |
| vkd3d-shader, linked statically into `libwolverine.so` | 2.1, <https://gitlab.winehq.org/wine/vkd3d> | LGPL-2.1-or-later | `vkd3d-shader (LGPL-2.1).txt`, `vkd3d-shader authors.txt` |
| OpenAL Soft | 1.25.2, `b2c48f7718ef3fcf67921a8b6534c4914e328970` | LGPL-2.0-or-later | `OpenAL Soft.txt`, `Native audio sources.txt` |
| Oboe | 1.11.0, `b115f47593969fd67a21e9f63640ffef749b5067` | Apache-2.0 | `Oboe.txt` |
| fmt (bundled with OpenAL Soft) | 11.2.0 | MIT | `fmt (OpenAL Soft).txt` |
| Microsoft GSL (bundled with OpenAL Soft) | Snapshot in the OpenAL Soft source tree | MIT | `Microsoft GSL (OpenAL Soft).txt` |
| PFFFT (bundled with OpenAL Soft) | Snapshot in the OpenAL Soft source tree | BSD-style terms, including FFTPACK attribution | `PFFFT (OpenAL Soft).txt` |
| LLVM libc++ shared runtime | Android NDK 27.2.12479018 | Apache-2.0 with LLVM exceptions and included notices | `LLVM libc++ (Android NDK).txt` |

The complete corresponding source of `libopenal.so` is the upstream release named above, and the build recipe is
`ext/android-port-native-libs/tools/build_native_audio.py` with `dependencies-audio.json`. Turnip is built with the
patches in `ext/android-port-native-libs/patches/mesa`. A Turnip driver the player chooses in the launcher is the
player's own file and is not distributed with the port. `ext/android-port-native-libs/reference/vkd3d` holds the
complete source vkd3d-shader is built from; `hlsl_codegen.c` and `hlsl.c` carry dated modifications marked "UT3 port",
and `tools/build_vkd3d.py` there rebuilds the library, so a changed one can be linked in its place.

The PanVK driver is not built here: `ext/android-port-native-libs/tools/fetch_panvk.py` downloads the finished driver from
[its author's release](https://github.com/faux123/panvk-faux123-driver-ace/releases/tag/v2.0.0), checks it against the hash
in `dependencies-panvk.json` and packages it unchanged as `libport_panvk.so`. The author's own patches are not public as
source.

## The game and its middleware

X-Men Origins: Wolverine and its content, including the executable, DLLs, data, music, voices, videos and artwork,
belong to their rights holders, among them Raven Software, Activision, Marvel and 20th Century Studios. The game's
images also contain third-party middleware, among it Unreal Engine 3 by Epic Games, PhysX by NVIDIA, Bink Video by RAD
Game Tools, Scaleform GFx, FaceFX by OC3 Entertainment, Kynapse, Ogg Vorbis by Xiph.Org, zlib, libpng and Microsoft's
C/C++ runtime. These notices do not grant rights to any of them.

None of the game's files are in this repository. The builder reads the player's own copy: `libwolverine.so` holds
native code statically translated from `Wolverine.exe`, `binkw32.dll`, `NxCooking.dll`, `ogg.dll`, `vorbis.dll`,
`vorbisfile.dll`, `PhysXExtensions.dll`, the PhysX 2.8.1 system software (`PhysXLoader.dll`, `PhysXCore.dll`,
`PhysXCooking.dll`, `PhysXDevice.dll`, `physxcudart_20.dll`), the Visual C++ 2005 runtime (`msvcr80.dll`, `msvcp80.dll`)
and `XAPOFX1_1.dll`. Those translated bodies are in the APK built from these files and in no repository. The game data
comes from the player. The launcher's backdrop and the loading screen are composed from the installed game at build
time; the app icon was drawn for the port.

Android system libraries, the NDK, Java, Python and installed Python packages are separate development and runtime
dependencies with their own notices.
