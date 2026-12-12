[app]

title = Melody Player
package.name = melodyplayer
package.domain = org.melody

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,mp3

version = 1.0

requirements = python3,kivy

orientation = portrait
fullscreen = 0

android.permissions = INTERNET

android.api = 35
android.minapi = 24
android.skip_update = False

[buildozer]

log_level = 2
warn_on_root = 1
