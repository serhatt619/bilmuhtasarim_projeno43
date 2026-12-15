"""Build the Android APK with the local Flet camera extension."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
EXTENSION = ROOT / "extensions" / "okiyici_camera"


def main() -> int:
    parser = argparse.ArgumentParser(description="Okıyıcı Android APK'sını derle.")
    parser.add_argument(
        "--arch", nargs="+", default=["arm64-v8a"], choices=("arm64-v8a", "x86_64", "armeabi-v7a"),
    )
    parser.add_argument("--output", default="build/apk", type=Path)
    parser.add_argument("--prepare-only", action="store_true", help="Yalnızca kamera uzantısını paketle.")
    args, flet_options = parser.parse_known_args()
    output = (ROOT / args.output).resolve()
    if args.prepare_only:
        output.mkdir(parents=True, exist_ok=True)
        return subprocess.call([
            sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir", str(output), str(EXTENSION),
        ], cwd=ROOT)

    flet_cli = "from flet_cli.cli import main; raise SystemExit(main())"
    if not shutil.which("flutter") or not shutil.which("dart"):
        parser.exit(1, "Flutter ve Dart bulunamadı. Flutter 3.29.2'nin bin dizinini PATH'e ekleyin.\n")

    with TemporaryDirectory(prefix="okiyici-camera-") as directory:
        subprocess.run([
            sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir", directory, str(EXTENSION),
        ], cwd=ROOT, check=True)
        wheel_uri = Path(directory).resolve().as_uri()
        env = os.environ.copy()
        for name in ("PIP_FIND_LINKS", "UV_FIND_LINKS"):
            env[name] = " ".join(filter(None, (env.get(name), wheel_uri)))
        return subprocess.call([
            sys.executable, "-c", flet_cli, "build", "apk", "--arch", ",".join(args.arch),
            "--output", str(output), *flet_options,
        ], cwd=ROOT, env=env)


if __name__ == "__main__":
    raise SystemExit(main())
