#!/usr/bin/env python3
# *****************************************************************************
#  Output folders: tools/v32dev.py creates the folder of a file it writes when it does not exist
#  (`format obj/cards/game.memc`, `serve ... --ch0 storage:img/disk.img,create=N`), and a plain
#  file in the way of a folder still fails as before. Needs python3 only.
#  Usage: python3 tests/outdirs/check.py
# *****************************************************************************
import contextlib, io, os, shutil, sys, tempfile

sys.dont_write_bytecode = True      # no tools/__pycache__ in the tree (or in make archive)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import v32dev  # noqa: E402

failures = 0


def check(ok, what):
    global failures
    if not ok:
        failures += 1
        print("FAIL: " + what)


sys.stdout = io.StringIO()      # the tool announces what it formatted
tmp = tempfile.mkdtemp(prefix="v32outdirs.")
try:
    # format creates a missing folder (nested too), relative and absolute
    card = os.path.join(tmp, "obj", "cards", "game.memc")
    check(v32dev.main(["format", card, "--ch0", "storage"]) == 0 and os.path.getsize(card) == v32dev.FILE_BYTES,
          "format creates a missing nested folder")
    cwd = os.getcwd()
    os.chdir(tmp)
    try:
        check(v32dev.main(["format", "rel/x/g.memc", "--ch0", "serial"]) == 0 and os.path.isfile("rel/x/g.memc"),
              "format creates a missing folder (relative path)")
        check(v32dev.main(["format", "plain.memc"]) == 0 and os.path.isfile("plain.memc"),
              "format into the current folder still works")
    finally:
        os.chdir(cwd)

    # storage create= makes the image's folder
    img = os.path.join(tmp, "img", "sub", "disk.img")
    dev = v32dev.StorageDevice(img, bytes_mode=True, create_sectors=4)
    dev.stop() if hasattr(dev, "stop") else None
    check(os.path.getsize(img) == 4 * 512, "storage create= makes a missing folder")

    # a plain file where a folder should be still fails (format: status 1 and an error)
    open(os.path.join(tmp, "afile"), "w").close()
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        rc = v32dev.main(["format", os.path.join(tmp, "afile", "g.memc")])
    check(rc == 1 and "error:" in err.getvalue(), "a file in the way of the folder still fails (status 1)")
    try:
        v32dev.StorageDevice(os.path.join(tmp, "afile", "d.img"), create_sectors=1)
        check(False, "storage create= with a file in the way should fail")
    except OSError:
        pass
finally:
    shutil.rmtree(tmp, ignore_errors=True)

sys.stdout = sys.__stdout__
print("FAIL: outdirs" if failures else "PASS: outdirs (6 checks)")
sys.exit(1 if failures else 0)
