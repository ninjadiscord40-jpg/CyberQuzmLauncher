# -*- coding: utf-8 -*-
"""
بيجهّز إصدار جديد ويرفعه على جيتهاب.

الاستخدام (أو دوس مرتين على release.bat):
    py make_release.py                  # بيسألك عن وصف التحديث ويزوّد رقم الإصدار 1.0.0 -> 1.0.1
    py make_release.py "وصف التحديث"
    py make_release.py "وصف" --version 1.2.0
    py make_release.py --no-git         # يحدّث version.json بس من غير رفع
    py make_release.py --refresh        # يحدّث البصمات من غير ما يغيّر الإصدار

بيعمل: يحسب بصمة sha256 لكل ملفات app/ (ماعدا tools) ويكتبها في app/version.json،
وبعدها (لو git موجود) يعمل add + commit + push.
"""
import hashlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(ROOT, "app")
VERSION_FILE = os.path.join(APP, "version.json")
INCLUDE_EXT = (".py", ".png", ".ico", ".ttf", ".otf", ".jpg", ".jpeg", ".svg")
TEXT_EXT = (".py", ".json", ".txt", ".md")
SKIP_DIRS = {"tools", "__pycache__"}


def file_hash(path):
    with open(path, "rb") as f:
        data = f.read()
    if path.lower().endswith(TEXT_EXT):
        data = data.replace(b"\r\n", b"\n")          # نفس اللي بيعمله updater.py
    return hashlib.sha256(data).hexdigest()


def scan():
    files = {}
    for base, dirs, names in os.walk(APP):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in names:
            if n.lower().endswith(INCLUDE_EXT):
                full = os.path.join(base, n)
                rel = os.path.relpath(full, APP).replace("\\", "/")
                files[rel] = file_hash(full)
    return dict(sorted(files.items()))


def current_version():
    try:
        with open(VERSION_FILE, "r", encoding="utf-8") as f:
            return str(json.load(f).get("version", "1.0.0"))
    except Exception:
        return "1.0.0"


def bump(v):
    parts = [int("".join(c for c in p if c.isdigit()) or 0) for p in v.split(".")]
    while len(parts) < 3:
        parts.append(0)
    parts[2] += 1
    return ".".join(map(str, parts[:3]))


def git(*args):
    return subprocess.run(["git"] + list(args), cwd=ROOT, text=True, encoding="utf-8", errors="ignore",
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def main():
    args = [a for a in sys.argv[1:]]
    if "--refresh" in args:                      # بيحدّث البصمات بس من غير ما يغيّر الإصدار (build.bat بيستخدمه)
        try:
            with open(VERSION_FILE, "r", encoding="utf-8") as f:
                manifest = json.load(f)
        except Exception:
            manifest = {"version": "1.0.0", "notes": ""}
        manifest["files"] = scan()
        with open(VERSION_FILE, "w", encoding="utf-8", newline="\n") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print("version.json: %s" % manifest["version"])
        return 0
    no_git = "--no-git" in args
    args = [a for a in args if a != "--no-git"]
    version = None
    if "--version" in args:
        i = args.index("--version")
        version = args[i + 1]
        del args[i:i + 2]
    notes = args[0] if args else None
    if notes is None:
        notes = input("اكتب وصف التحديث (اللي هيظهر للعميل): ").strip()

    version = version or bump(current_version())
    manifest = {"version": version, "notes": notes, "files": scan()}
    with open(VERSION_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("الإصدار الجديد: %s  (%d ملف)" % (version, len(manifest["files"])))

    if no_git:
        return 0
    if not os.path.isdir(os.path.join(ROOT, ".git")):
        print("\nمفيش git في الفولدر ده. ارفع الفولدر كله على جيتهاب بنفسك (GitHub Desktop مثلاً).")
        return 0
    for cmd in (("add", "-A"), ("commit", "-m", "v%s: %s" % (version, notes)), ("push",)):
        r = git(*cmd)
        print("git " + " ".join(cmd[:1]) + ":", (r.stdout or "").strip()[:300])
        if r.returncode != 0 and cmd[0] != "commit":
            print("فشل — ارفع بنفسك.")
            return 1
    print("\nاترفع ✔ العملاء هيلاقوا زرار التحديث.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
