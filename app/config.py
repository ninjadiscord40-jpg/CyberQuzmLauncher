# -*- coding: utf-8 -*-
"""إعدادات اللانشر: بتتخزن في %APPDATA%\\CyberQuzm\\config.json (جنب البرنامج مش جواه)."""
import json
import os
import sys

APP_NAME = "سايبر القزم"
APP_DIR_NAME = "CyberQuzm"

# ---- التحديث من جيتهاب ----
# الريبو لازم يكون Public (مفيش أي أسرار في الكود: المفاتيح بتتخزن عند العميل بس).
# شكله: "اسم-الحساب/اسم-الريبو"
UPDATE_REPO = "ninjadiscord40-jpg/CyberQuzmLauncher"
UPDATE_BRANCH = "main"

DEFAULT_GAME_EXE = r"D:\GameLoop\PUBGMobile.exe"

# الحجم اللي خطوات تسجيل الدخول مظبوطة عليه (إحداثيات الضغطات في account_tools.py).
# غيّره من الإعدادات لو الحجم اللي جربت عليه مختلف.
DEFAULT_ACCOUNT_SIZE = (1280, 720)

DEFAULTS = {
    "w": 1280,
    "h": 720,
    "exe": "",
    "supabase_url": "",
    "anon_key": "",
    "cafe_key": "",
    "account_w": DEFAULT_ACCOUNT_SIZE[0],
    "account_h": DEFAULT_ACCOUNT_SIZE[1],
}


def app_dir():
    """فولدر البرنامج (جنب الـ exe أو السكريبت)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


# فولدر الكود اللي شغّال دلوقتي (جوه الـ exe أو نسخة التحديث في %APPDATA%)
CODE_DIR = os.path.dirname(os.path.abspath(__file__))


def bundled_dir():
    """نسخة الكود المدمجة جوه الـ exe (بتتبدّل بس لما تبني exe جديد)."""
    if getattr(sys, "frozen", False):
        return os.path.join(getattr(sys, "_MEIPASS", app_dir()), "app")
    return CODE_DIR


def resource(*parts):
    """ملف من الكود الشغّال (بما فيه التحديثات)، وبعدها جنب الـ exe، وبعدها المدمج."""
    for base in (CODE_DIR, app_dir(), bundled_dir()):
        p = os.path.join(base, *parts)
        if os.path.exists(p):
            return p
    return os.path.join(CODE_DIR, *parts)


CFG_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), APP_DIR_NAME)
OVERLAY_DIR = os.path.join(CFG_DIR, "app")            # نسخة الكود المحدّثة
PENDING_DIR = os.path.join(CFG_DIR, "app_pending")    # تحديث اتنزّل وهيتركّب عند التشغيل الجاي
BAD_VERSION_FILE = os.path.join(CFG_DIR, "bad_version.txt")


def version_tuple(v):
    out = []
    for part in str(v).strip().lstrip("vV").split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        out.append(int(digits or 0))
    return tuple(out)


def read_version(folder):
    """نسخة الكود اللي في فولدر (من version.json) أو None."""
    try:
        with open(os.path.join(folder, "version.json"), "r", encoding="utf-8") as f:
            return str(json.load(f).get("version", "")).strip() or None
    except Exception:
        return None


APP_VERSION = read_version(CODE_DIR) or "0.0.0"
CFG_FILE = os.path.join(CFG_DIR, "config.json")
ERROR_FILE = os.path.join(CFG_DIR, "errors.txt")


def load_cfg(path=None):
    cfg = dict(DEFAULTS)
    try:
        with open(path or CFG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            cfg.update(data)
    except Exception:
        pass
    return cfg


def save_cfg(cfg, path=None):
    try:
        target = path or CFG_FILE
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def keys_ready(cfg):
    return all(str(cfg.get(k, "")).strip() for k in ("supabase_url", "anon_key", "cafe_key"))


def write_error(where, err):
    """بيسجل الأخطاء في errors.txt ومبيرميش استثناء أبداً."""
    import time
    import traceback
    try:
        if isinstance(err, BaseException):
            detail = "".join(traceback.format_exception(type(err), err, err.__traceback__))
        else:
            detail = str(err)
        os.makedirs(CFG_DIR, exist_ok=True)
        with open(ERROR_FILE, "a", encoding="utf-8") as f:
            f.write("[%s] %s: %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), where, detail.rstrip()))
    except Exception:
        pass
