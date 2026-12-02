"""Preflight + build prep for the Electron desktop installer.

Run from the project root:

    karees\\Scripts\\python scripts\\build_desktop.py

What it does:
  1. Checks Python version, required packages (django, whitenoise).
  2. Runs `collectstatic` so electron-builder ships `staticfiles/`.
  3. Verifies the embedded Python layout (warns if missing - installer
     must include it, see electron/README.md).
  4. Verifies electron/ shell files are present and parse (node --check).

It does NOT download embedded Python or code-sign - those need network
access and a certificate (see electron/README.md).
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ELECTRON = ROOT / "electron"
REQUIRED_FILES = ["main.js", "preload.js", "package.json"]


def run(cmd, **kwargs):
    print("+", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, check=True, cwd=ROOT, **kwargs)


def check_manifest_case(staticfiles_dir):
    """Windows is case-insensitive but whitenoise indexes case-sensitively.
    A stale on-disk name (e.g. Logo.png vs logo.png) silently 404s."""
    import json

    manifest = staticfiles_dir / "staticfiles.json"
    if not manifest.exists():
        sys.exit("staticfiles.json missing after collectstatic.")
    paths = json.loads(manifest.read_text(encoding="utf-8"))["paths"]
    on_disk = {
        str(p.relative_to(staticfiles_dir)).replace("\\", "/")
        for p in staticfiles_dir.rglob("*")
        if p.is_file()
    }
    bad = [v for v in paths.values() if v.replace("\\", "/") not in on_disk]
    if bad:
        for v in bad:
            norm = v.replace("\\", "/")
            close = [d for d in on_disk if d.lower() == norm.lower()]
            print(f"CASE MISMATCH: manifest wants '{norm}', disk has {close}")
        sys.exit("Static file case mismatches found - delete staticfiles/ and rerun collectstatic.")
    print(f"Manifest/disk case consistent ({len(paths)} entries).")


def main():
    if sys.version_info < (3, 12):
        sys.exit("Need Python 3.12+ for the backend bundle.")

    try:
        import django  # noqa: F401
        import whitenoise  # noqa: F401
    except ImportError as e:
        sys.exit(f"Missing dependency in this interpreter: {e}. Run pip install -r requirements.txt")

    missing = [f for f in REQUIRED_FILES if not (ELECTRON / f).exists()]
    if missing:
        sys.exit(f"Missing electron shell files: {missing}")

    run([sys.executable, "manage.py", "check"])
    run([sys.executable, "manage.py", "collectstatic", "--noinput"])
    check_manifest_case(ROOT / "staticfiles")

    embedded = ELECTRON / "python" / ("python.exe" if sys.platform == "win32" else "bin/python3")
    if not embedded.exists():
        print("WARNING: embedded Python not found at", embedded)
        print("Download the embeddable Python 3.14 zip and unpack it there before `npm run dist`.")
    else:
        print("Embedded Python OK:", embedded)

    node = shutil.which("node")
    if node:
        for f in ("main.js", "preload.js"):
            run([node, "--check", str(ELECTRON / f)])
    else:
        print("WARNING: node not on PATH - skipping JS syntax check.")

    print("Build prep OK. Next: cd electron && npm install && npm run dist")


if __name__ == "__main__":
    main()
