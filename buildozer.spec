[app]
title = Prime File Manager
package.name = primefilemanager
package.domain = org.primeredzone
source.dir = .
source.include_exts = py,kv,png,jpg,atlas,html,txt
version = 1.0
requirements = python3,kivy
orientation = portrait
fullscreen = 0

# The starter app uses its own private workspace and does not request broad storage access.
android.permissions =
android.api = 33
android.minapi = 23
android.ndk = 25b
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
