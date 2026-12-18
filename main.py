# -*- coding: utf-8 -*-
"""
غلاف اللانشر (ده اللي جوه الـ exe). مبيتغيرش كتير، وكل الشغل الحقيقي في فولدر app/.

بيعمل 3 حاجات:
1) لو في تحديث منزّل (app_pending) بيركّبه.
2) بيختار أحدث كود: النسخة المحدّثة في %APPDATA%\\CyberQuzm\\app أو المدمجة في الـ exe.
3) لو النسخة المحدّثة بوظت وما فتحتش، بيرجع للنسخة المدمجة ويفتح تاني لوحده.

لو التحديث محتاج مكتبة جديدة (غير الموجودة تحت) لازم تبني exe جديد بـ build.bat.
"""
import os
import sys

# ---- مكتبات الكود اللي في app/ بيستخدمها. PyInstaller بيدمجها من هنا. ----
# (لو ضفت في التحديث import لمكتبة جديدة من مكتبات بايثون العادية، ضيفها هنا وابنِ exe مرة واحدة)
import base64, binascii, collections, ctypes, ctypes.wintypes, datetime, hashlib, http.client  # noqa
import json, math, random, re, shutil, socket, ssl, struct, subprocess, tempfile  # noqa
import threading, time, traceback, urllib.error, urllib.parse, urllib.request, uuid, zipfile  # noqa
import xml.etree.ElementTree  # noqa
if os.name == "nt":
    import winreg  # noqa
from PySide6 import QtCore, QtGui, QtWidgets  # noqa

APP_DIR_NAME = "CyberQuzm"
CFG_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), APP_DIR_NAME)
OVERLAY = os.path.join(CFG_DIR, "app")
PENDING = os.path.join(CFG_DIR, "app_pending")
BAD_FILE = os.path.join(CFG_DIR, "bad_version.txt")
LOG_FILE = os.path.join(CFG_DIR, "errors.txt")
MODULES = ("launcher", "engine", "config", "account_tools", "display_tools", "updater")


def log(msg):
    try:
        os.makedirs(CFG_DIR, exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write("[%s] bootstrap: %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
    except Exception:
        pass


def bundled_dir():
    if getattr(sys, "frozen", False):
        return os.path.join(sys._MEIPASS, "app")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "app")


def read_version(folder):
    try:
        with open(os.path.join(folder, "version.json"), "r", encoding="utf-8") as f:
            return str(json.load(f).get("version", "")).strip() or None
    except Exception:
        return None


def vtuple(v):
    out = []
    for part in str(v or "0").strip().lstrip("vV").split("."):
        out.append(int("".join(c for c in part if c.isdigit()) or 0))
    return tuple(out)


def install_pending():
    """يبدّل فولدر التحديث القديم بالجديد (بيحاول كذا مرة لحد ما النسخة القديمة تقفل)."""
    if not (os.path.isfile(os.path.join(PENDING, "version.json"))
            and os.path.isfile(os.path.join(PENDING, "launcher.py"))):
        if os.path.isdir(PENDING):
            shutil.rmtree(PENDING, ignore_errors=True)      # تحديث ناقص
        return
    old = OVERLAY + "_old"
    for _ in range(20):
        try:
            if os.path.isdir(old):
                shutil.rmtree(old)
            if os.path.isdir(OVERLAY):
                os.rename(OVERLAY, old)
            os.rename(PENDING, OVERLAY)
            shutil.rmtree(old, ignore_errors=True)
            return
        except OSError:
            time.sleep(0.5)
    log("ما قدرتش أركّب التحديث (ملفات مقفولة). هجرّب في التشغيل الجاي.")


def pick_code_dir():
    bundled = bundled_dir()
    if os.path.isfile(os.path.join(OVERLAY, "launcher.py")):
        if vtuple(read_version(OVERLAY)) >= vtuple(read_version(bundled)):
            return OVERLAY
    return bundled


def restart():
    env = os.environ.copy()
    env.pop("_MEIPASS2", None)
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    cmd = [sys.executable] + (sys.argv[1:] if getattr(sys, "frozen", False) else sys.argv)
    subprocess.Popen(cmd, env=env, close_fds=True)


def main():
    install_pending()
    code = pick_code_dir()
    sys.path.insert(0, code)
    try:
        import launcher
        launcher.main()
    except SystemExit:
        raise
    except BaseException as e:
        import traceback
        log("فشل التشغيل من %s: %s" % (code, "".join(traceback.format_exception(type(e), e, e.__traceback__))))
        if os.path.abspath(code) == os.path.abspath(OVERLAY):
            # التحديث ده بوظ: شيله، وافتكر رقمه عشان ما يتنزّلش تاني، وافتح بالنسخة المدمجة
            try:
                with open(BAD_FILE, "w", encoding="utf-8") as f:
                    f.write(read_version(OVERLAY) or "")
                shutil.rmtree(OVERLAY + "_bad", ignore_errors=True)
                os.rename(OVERLAY, OVERLAY + "_bad")
            except OSError as err:
                log("ما قدرتش أرجّع النسخة المدمجة: %s" % err)
                raise
            restart()
            return
        raise


if __name__ == "__main__":
    main()
