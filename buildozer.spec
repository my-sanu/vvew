[app]
title = Colour Eye
package.name = coloureye
package.domain = org.sanu
source.dir = .
source.include_exts = py,kv,png,jpg,atlas,ttf
version = 1.0
requirements = python3,kivy,opencv
orientation = portrait
fullscreen = 0
android.permissions = READ_MEDIA_VIDEO
android.api = 35
android.minapi = 23
android.archs = arm64-v8a
p4a.bootstrap = sdl2
# OpenCV is a native dependency; cloud build may take several minutes.

[buildozer]
log_level = 2
warn_on_root = 1
