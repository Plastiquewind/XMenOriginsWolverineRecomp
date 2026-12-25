"""This game's hooks of the shared APK build (ext/android-port-build/tools/build_apk.py).

resources(res): the launcher's backdrop and the loading splash, composed from the player's installed game at build
time (tools/launcher_art.py), so the repository holds none of the game's art. The app icon is drawn for the port
(android/app/res).
"""
import launcher_art


def resources(res):
    launcher_art.backdrop(res / "drawable-nodpi/launcher_backdrop.jpg")
    launcher_art.backdrop_upright(res / "drawable-port-nodpi/launcher_backdrop.jpg")
    launcher_art.splash(res / "drawable-nodpi/game_splash.jpg")
