[app]

title = Calculadora
package.name = calculadora
package.domain = org.test

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,db

version = 0.1

# Dependencias exactas compatibles con tu main.py
requirements = python3,kivy==2.3.0,kivymd==1.2.0,sqlite3,pillow

presplash.filename = %(source.dir)s/calcu.png
icon.filename = %(source.dir)s/calcu.png

orientation = portrait
fullscreen = 0

# Configuración estable de Android para GitHub Actions
android.permissions = WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 21
android.ndk = 25b
android.ndk_api = 21
android.build_tools = 33.0.2
android.accept_sdk_license = True
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.debug_artifact = apk

[buildozer]

log_level = 2
warn_on_root = 1
