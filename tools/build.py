"""Tests Hall Effect Keys, then installs it or packs it.

    python tools/build.py                       run every test
    python tools/build.py --install <folder>    and copy the mod into Mod Organizer's "mods" folder
    python tools/build.py --zip                 and pack it into build/

It stops at the first problem. The version is the one in hall_keys.script; CHANGELOG.md has to have it.
"""
import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GAMEDATA = os.path.join(ROOT, "gamedata")
NAME = "Hall Effect Keys"
URL = "https://github.com/devinhorowitz/Hall-Effect-Keys"


def read(*path):
    return open(os.path.join(ROOT, *path), "rb").read()


def version():
    return re.search(rb'(?m)^VERSION = "([^"]+)"', read("gamedata", "scripts", "hall_keys.script")).group(1).decode()


def mod_files():
    """The mod's files, by their path under gamedata."""
    return sorted(os.path.relpath(os.path.join(folder, f), GAMEDATA).replace(os.sep, "/")
                  for folder, _, files in os.walk(GAMEDATA) for f in files)


def test():
    if not re.search(rb"(?m)^## " + re.escape(version().encode()) + rb" ", read("CHANGELOG.md")):
        sys.exit("CHANGELOG.md has no section for %s" % version())
    tests = sorted(glob.glob(os.path.join(HERE, "test_*.py")))
    with ThreadPoolExecutor() as pool:
        results = list(pool.map(lambda t: subprocess.run([sys.executable, "-I", "-B", t], capture_output=True, text=True, encoding="utf-8"), tests))
    for t, r in zip(tests, results):
        print("%-22s %s" % (os.path.basename(t), (r.stdout.strip().splitlines() or ["no output"])[-1]))
    failed = "".join(r.stdout + r.stderr for r in results if r.returncode)
    if failed:
        sys.exit(failed)


def install(mods):
    if not os.path.isdir(mods):
        sys.exit("there is no folder " + mods)
    running = subprocess.run(["tasklist"], capture_output=True, text=True, errors="replace").stdout.lower()
    if "modorganizer.exe" in running or "anomalydx" in running:
        sys.exit("close the game and Mod Organizer first")
    target = os.path.join(mods, NAME)
    shutil.rmtree(os.path.join(target, "gamedata"), ignore_errors=True)
    shutil.copytree(GAMEDATA, os.path.join(target, "gamedata"))
    with open(os.path.join(target, "meta.ini"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write("[General]\ngameName=stalkeranomaly\nmodid=0\nversion=%s\nurl=%s\nhasCustomURL=true\n" % (version(), URL))
    print("installed %s %s, %d files" % (NAME, version(), len(mod_files())))


def pack():
    files = {"gamedata/" + f: read("gamedata", f) for f in mod_files()}
    files.update({f: read(f) for f in ("README.md", "CHANGELOG.md", "LICENSE", "key-check.html")})
    # the clips play only on the project page; anywhere else their links lead nowhere
    files["README.md"] = re.sub(rb"(?m)^https://github\.com/user-attachments/\S+\n\n", b"", files["README.md"])
    os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
    path = os.path.join(ROOT, "build", "Hall-Effect-Keys-%s.zip" % version())
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr("%s/%s" % (NAME, name), data)
    print("%s\n%d files, sha256 %s" % (path, len(files), hashlib.sha256(open(path, "rb").read()).hexdigest()))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] not in ("--install", "--zip") or args[:1] == ["--install"] and len(args) != 2:
        sys.exit(__doc__)
    test()
    if args[:1] == ["--install"]:
        install(args[1])
    elif args == ["--zip"]:
        pack()
