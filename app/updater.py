# -*- coding: utf-8 -*-
"""
نظام التحديث من جيتهاب (بدون ما تبني exe تاني).

الفكرة:
- الريبو فيه فولدر app/ وجواه version.json (فيه رقم الإصدار + بصمة sha256 لكل ملف).
- اللانشر بيقارن رقمه برقم الريبو. لو الريبو أحدث بينزّل الملفات اللي اتغيرت بس
  في %APPDATA%\\CyberQuzm\\app_pending، وبعدها بيتقفل ويفتح تاني.
- main.py (اللي جوه الـ exe) بيركّب التحديث ويشغّل الكود الجديد.
بيستخدم urllib بس.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request

from config import (APP_VERSION, CODE_DIR, BAD_VERSION_FILE, PENDING_DIR, UPDATE_BRANCH,
                    UPDATE_REPO, bundled_dir, version_tuple, write_error)

TEXT_EXT = (".py", ".json", ".txt", ".md")
NO_WINDOW = 0x08000000


def _raw_url(path):
    return "https://raw.githubusercontent.com/%s/%s/app/%s" % (
        UPDATE_REPO, UPDATE_BRANCH, urllib.parse.quote(path.replace("\\", "/")))


def _get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "CyberQuzmLauncher",
                                               "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def file_hash(data, name):
    """نفس طريقة make_release.py: الملفات النصية بتتحسب بعد توحيد نهايات الأسطر."""
    if name.lower().endswith(TEXT_EXT):
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def _bad_version():
    try:
        with open(BAD_VERSION_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


def check():
    """
    بيرجّع manifest (dict) لو فيه إصدار أحدث، وإلا None.
    بيرمي استثناء لو مفيش نت (الواجهة بتتجاهله).
    """
    raw = _get(_raw_url("version.json") + "?t=%d" % int(time.time()))
    manifest = json.loads(raw.decode("utf-8"))
    remote = str(manifest.get("version", "")).strip()
    if not remote or not isinstance(manifest.get("files"), dict):
        return None
    if version_tuple(remote) <= version_tuple(APP_VERSION):
        return None
    if remote == _bad_version():            # إصدار فشل عندنا قبل كده، منعرضوش تاني
        return None
    manifest["_raw"] = raw.decode("utf-8")
    return manifest


def _local_copy(name):
    """الملف الحالي (من الكود الشغّال أو المدمج) لو موجود."""
    for base in (CODE_DIR, bundled_dir()):
        p = os.path.join(base, *name.split("/"))
        if os.path.isfile(p):
            return p
    return None


def download(manifest, progress=None):
    """
    بيجهّز نسخة كاملة من الإصدار الجديد في app_pending:
    الملف اللي بصمته زي الحالي بيتنسخ، واللي اتغيّر بيتنزّل ويتتأكد من بصمته.
    """
    files = manifest["files"]
    if os.path.isdir(PENDING_DIR):
        shutil.rmtree(PENDING_DIR, ignore_errors=True)
    os.makedirs(PENDING_DIR, exist_ok=True)
    total, done = len(files), 0
    try:
        for name, want in sorted(files.items()):
            norm = name.replace("\\", "/")
            if norm.startswith("/") or ".." in norm.split("/"):
                raise RuntimeError("اسم ملف مش مقبول: %s" % name)
            dest = os.path.join(PENDING_DIR, *norm.split("/"))
            os.makedirs(os.path.dirname(dest), exist_ok=True)

            data = None
            local = _local_copy(norm)
            if local:
                with open(local, "rb") as f:
                    cur = f.read()
                if file_hash(cur, norm) == want:
                    data = cur
            if data is None:
                for attempt in range(3):
                    try:
                        data = _get(_raw_url(norm), timeout=60)
                        if file_hash(data, norm) == want:
                            break
                        data = None
                    except Exception:
                        data = None
                        time.sleep(1.5)
                if data is None:
                    raise RuntimeError("ما قدرتش أنزّل الملف: %s" % norm)
            if norm.lower().endswith(TEXT_EXT):
                data = data.replace(b"\r\n", b"\n")
            with open(dest, "wb") as f:
                f.write(data)
            done += 1
            if progress:
                progress(done, total)
        # version.json آخر حاجة: وجوده = التحديث كامل
        with open(os.path.join(PENDING_DIR, "version.json"), "w", encoding="utf-8") as f:
            f.write(manifest["_raw"])
    except Exception:
        shutil.rmtree(PENDING_DIR, ignore_errors=True)
        raise


def restart_app():
    """بيشغّل نسخة جديدة من البرنامج (بنفس صلاحيات الأدمن). بعدها اقفل النسخة الحالية."""
    env = os.environ.copy()
    env.pop("_MEIPASS2", None)
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"      # عشان الـ exe يفك نفسه من جديد
    if getattr(sys, "frozen", False):
        cmd = [sys.executable] + sys.argv[1:]
    else:
        cmd = [sys.executable] + sys.argv
    try:
        subprocess.Popen(cmd, env=env, cwd=os.getcwd(), close_fds=True,
                         creationflags=NO_WINDOW if os.name == "nt" else 0)
        return True
    except Exception as e:
        write_error("restart", e)
        return False
