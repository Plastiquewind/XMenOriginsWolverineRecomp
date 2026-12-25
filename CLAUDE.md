# X-Men Origins: Wolverine Android port: notes for agents

A native Android ARM64 port of X-Men Origins: Wolverine (Uncaged Edition, PC): the game's x86 executable and DLLs are statically recompiled to C, compiled
for ARM64 with a Win32 / Direct3D 9 host, and rendered through DXVK (on the device's Vulkan driver or a bundled Mesa
Turnip) or OpenGL ES. The architecture and pitfalls shared by every port are in
[android-port-devkit](https://github.com/Plastiquewind/android-port-devkit): read its `docs/ARCHITECTURE.md` and
`docs/PITFALLS.md` from a clone next to this repository (`../android-port-devkit/docs/`), or on GitHub where there is
none.

## Layout

`android/game` is the game layer (`port_game.h`, `game.c`, wraps, `build.json`), `android/app` the game's Java,
`android/port.json` the launcher spec, `config/` the pinned inputs, `tools/` this game's tools, `tests/` this game's
tests. `ext/` holds the shared repositories as git submodules (clone with `--recursive`), each with its own
`CLAUDE.md`:

| Folder | Repository |
| --- | --- |
| `ext/android-win32-d3d9-host` | Plastiquewind/android-win32-d3d9-host |
| `ext/android-port-native-libs` | Plastiquewind/android-port-native-libs |
| `ext/x86-recomp-lifter` | Plastiquewind/x86-recomp-lifter |
| `ext/android-port-launcher` | Plastiquewind/android-port-launcher |
| `ext/android-port-app` | Plastiquewind/android-port-app |
| `ext/android-port-build` | Plastiquewind/android-port-build |

The android-port-devkit plugin has procedures for this work (`new-port`, `analyze-and-lift`, `device-loop`,
`triage-crash`, `relift-function`, `implement-win32-api`, `perf-profile`, `release`, `try-changes`).
`.claude/settings.json` enables it for this repository, so Claude Code offers to install it on the first session
here; by hand it is `/plugin marketplace add Plastiquewind/android-port-devkit` and
`/plugin install android-port-devkit@android-port-devkit`.

At the start of port work, load the devkit's `orchestrate` skill and follow it: it says which model each phase
needs (Opus for a first lift and first device run and for crashes the usual causes do not explain, Sonnet for routine
work) and which of the plugin's subagents (`port-scout`, `device-runner`, `port-builder`, `perf-runner`,
`crash-analyst`, `change-reviewer`) takes which piece. A skill cannot change the session's own model: when the phase
needs a stronger one, say so and let the user switch.

## Build

```powershell
python ext/android-port-native-libs/tools/fetch_panvk.py   # once: the PanVK driver for Mali GPUs
python tools/check_toolchain.py
python ext/android-port-build/tools/make_pe_tables.py   # after any lift
python tools/protocol_plans.py                          # after any lift, about 25 minutes and 6 GB of memory
python ext/android-port-build/tools/build_android.py --shared   # build/android/libwolverine.so
python ext/android-port-build/tools/build_apk.py --library build/android/libwolverine.so   # build/apk/wolverine.apk
```

The plans of the optimised build (masked call protocol, x87 locals) come from `tools/protocol_plans.py`, never from the
shared `call_protocol.py` and `x87_locals.py` directly: those read the run-time image, not the one the C was lifted from,
and do not know that this executable's functions are split into pieces that share callee-saved registers. A build with
their plans crashes at the start. When a crash looks like a lost register, build with `--no-call-protocol` to compare.

A full build of a large game takes about 15 minutes; run long builds in the background. The analysis inputs and
`generated/` come from the user's own game files; they never go into git.

## Device

Package `com.xmenoriginswolverinerecomp.port`; userdata in
`/sdcard/Android/data/com.xmenoriginswolverinerecomp.port/files/userdata` (log `wolverine.log`, crash journal
`wolverine-crash.txt`, logcat tag `Wolverine`); game data in `/sdcard/XMenOriginsWolverine/game`. Follow the devkit's
`device-loop` skill:

- `adb shell df -h /data` before every install; stop when space is short.
- `adb install -r --no-incremental build/apk/wolverine.apk`. Never uninstall and never lower the versionCode: both delete the
  player's saves and configuration.
- Do not delete or change anything on the device beyond the install without asking.

## Rules

- **Names are the user's call.** Ask before naming a new repository, package, tag or release, and before creating or
  publishing anything on GitHub. Commit locally; push only when asked.
- **New features are planned first.** Before building something new, or changing how something looks or behaves for
  players, show a short plan and, for anything visible, a mockup, and wait for the user's approval of both: no branch
  and no code before it, also when a ticket describes the feature. Bug fixes, routine work and changes the user has
  already spelled out go ahead. The devkit's `plan-feature` skill has the procedure.
- **Shared repositories stay game-neutral.** Code, comments, tests and docs under `ext/` must not name this game or
  any other port, except the existing credits in READMEs and `THIRD_PARTY_NOTICES.md`. Code about this game goes into
  `android/game`, `android/app`, `tools/` or `tests/` here.
- **Submodule workflow.** `ext/<name>/` is a checkout of its repository. A change to shared code is committed inside
  it (`git -C ext/<name> switch main` first; a submodule starts on a detached HEAD), then the new pin is committed
  here on its own. Pushing the shared repository is the user's decision and comes before pushing a pin that names it.
  Move a pin to the latest main with `git submodule update --remote ext/<name>` and commit it.
- **Shared changes reach the other ports.** A change under `ext/` is picked up by every other port when it moves its
  pin. Before changing shared code for this game, prefer a game-layer hook or setting here; if the shared code must
  change, follow the "Existing ports run on this code" rule in that repository's `CLAUDE.md` (current behaviour
  stays the default, nothing the other ports use is renamed or removed, the change is checked in the other ports).
- **Moving a pin can change this game.** Other ports change the shared repositories too. After moving a pin, read the
  shared repository's log since the old pin, build, and run the game before committing the new pin.
- **`generated/` is output.** Fix the lifter, the inputs or the game layer, then lift again; never edit lifted C.
- **No game content in git**: no executables, DLLs, assets, analysis output or lifted C, and no keys (`keys/`,
  `local.json`).
- Documentation in plain English prose.

## Game specifics

- Raven Software's 2009 UE3 game, published by Activision; the PC "Uncaged Edition" is the target. Delisted, no Steam
  app id. The executable is `Binaries\Wolverine.exe` and the cooked data lives under `WGame\`.
- Community reports say the Windows build needs the legacy PhysX files `cudart32_60.dll` and `PhysXLoader.dll` in
  `Binaries\` or it loads to a black screen and crashes. These are DLL imports to account for in the lift or host.
- Controller support is native (Xbox 360 era); `WEngine.ini` can change resolution and controller behaviour.
