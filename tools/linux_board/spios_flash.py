"""Write an approved AI2 factory release through Armbian MTD."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tarfile
import tempfile

MIB = 1 << 20
LAYOUT = {"spiloader": (0, MIB//8), "bl2": (MIB//8, MIB//4),
          "fip": (3*MIB//8, 15*MIB//2), "env": (63*MIB//8, MIB//8), "user": (8*MIB, 56*MIB)}


def file_hash(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(MIB), b""):
        h.update(chunk)
    return h


def unpack(directory):
    manifest = directory / "spios-update.json"
    key = Path(__file__).resolve().parents[1] / "keys/spios-update.pub"
    subprocess.run(["minisign", "-V", "-p", key, "-m", manifest, "-q"], check=True)
    m = json.loads(manifest.read_text())
    board = {"bpi-ai2h": "ai2h", "bpi-ai2n": "ai2n"}.get(m["board"])
    if (not board or
            m["type"] != "spios-factory" or m["raw_bytes"] != 64*MIB
            or not re.fullmatch(rf"spios-{board}-[A-Za-z0-9._-]+-factory\.img\.gz", m["file"])):
        raise ValueError("unexpected factory image type, size or board")
    with (directory / m["file"]).open("rb") as compressed:
        if file_hash(compressed).hexdigest() != m["sha256"]:
            raise ValueError("compressed factory image digest mismatch")
        compressed.seek(0)
        with gzip.GzipFile(fileobj=compressed) as stream:
            image = stream.read(64*MIB + 1)
    if len(image) != 64*MIB or hashlib.sha256(image).hexdigest() != m["raw_sha256"]:
        raise ValueError("factory image digest or length mismatch")
    return board, image


def default_package(directory):
    packages = sorted(path for path in directory.glob("*.tar") if path.is_file())
    if not packages:
        raise ValueError(f"Place a release .tar in {directory} or pass its path to the script")
    if len(packages) > 1:
        raise ValueError(f"Multiple .tar files in {directory}. Pass the path of the one to flash")
    return packages[0]


def read_release(path):
    if path.is_dir():
        return unpack(path)
    # Stage only these three regular files. Nothing from the archive is executed.
    with tempfile.TemporaryDirectory() as tmp, tarfile.open(path, "r:") as archive:
        directory = Path(tmp)
        remaining = {"manifest", "signature", "image"}
        for member in archive:
            if member.name == "spios-update.json":
                role, limit = "manifest", MIB
            elif member.name == "spios-update.json.minisig":
                role, limit = "signature", MIB
            elif re.fullmatch(r"spios-ai2[hn]-[A-Za-z0-9._-]+-factory\.img\.gz", member.name):
                role, limit = "image", 65 * MIB
            else:
                raise ValueError(f"Unexpected file in release archive: {member.name}")
            if (role not in remaining or member.type not in (tarfile.REGTYPE, tarfile.AREGTYPE)
                    or member.sparse is not None or not 0 < member.size <= limit):
                raise ValueError(f"Invalid archive entry: {member.name}")
            remaining.remove(role)
            with archive.extractfile(member) as source, (directory / member.name).open("xb") as dest:
                shutil.copyfileobj(source, dest)
        if remaining:
            raise ValueError("Incomplete SPIOS release archive")
        return unpack(directory)


def running_board():
    model = Path("/proc/device-tree/model").read_bytes().rstrip(b"\0").decode()
    for board in ("ai2h", "ai2n"):
        if model == "Bananapi BPI-" + board.upper():
            return board
    raise ValueError(f"Unsupported board: {model}")


def devices(board):
    if running_board() != board:
        raise ValueError("running board does not match selected factory image")
    targets = {}
    controllers = set()
    for p in Path("/sys/class/mtd").glob("mtd[0-9]*"):
        if not re.fullmatch(r"mtd\d+", p.name):
            continue
        name = (p / "name").read_text().strip()
        if name not in LAYOUT:
            continue
        geometry = tuple(int((p / k).read_text(), 0) for k in ("offset", "size"))
        dev = Path("/dev") / p.name
        st = dev.stat()
        major, minor = map(int, (p / "dev").read_text().split(":"))
        if (name in targets or geometry != LAYOUT[name] or (p / "type").read_text().strip() != "nor"
                or not stat.S_ISCHR(st.st_mode) or os.makedev(major, minor) != st.st_rdev):
            raise ValueError(f"{dev}: unexpected identity or geometry")
        controllers.add(p.resolve().parent)
        targets[name] = dev
    if set(targets) != set(LAYOUT) or len(controllers) != 1:
        raise ValueError("expected all five partitions on one NOR")
    return targets


def board_flash(image, board, write):
    targets = devices(board)
    # Update the first-stage loader last. All identities and the full input digest
    # have already been checked before the first partition can be erased.
    for name in ("user", "env", "fip", "bl2", "spiloader"):
        offset, size = LAYOUT[name]
        data = memoryview(image)[offset:offset+size]
        dev = targets[name]
        if write:
            with tempfile.NamedTemporaryFile() as f:
                count = len(bytes(data).rstrip(b"\xff"))
                f.write(data[:count])
                f.flush()
                subprocess.run(["mtd_debug", "erase", dev, "0", str(size)], check=True)
                if count:
                    subprocess.run(["mtd_debug", "write", dev, "0", str(count), f.name], check=True)
        with dev.open("rb", buffering=0) as f:
            if file_hash(f).digest() != hashlib.sha256(data).digest():
                raise ValueError(f"{name}: flash readback differs")
        print(f"Verified {name} ({size} bytes)", flush=True)


def main():
    output = Path(os.environ.get("OUT", Path(__file__).resolve().parents[2] / "out"))
    parser = argparse.ArgumentParser(description="Install or verify a signed SPIOS factory image")
    release = parser.add_mutually_exclusive_group()
    release.add_argument("package", nargs="?", type=Path, help="signed .tar or extracted directory (default: the only .tar in the running board's output directory)")
    release.add_argument("--release", type=Path, help="signed image .tar or extracted directory")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify the release without opening a device")
    mode.add_argument("--verify", action="store_true", help="read back the board NOR without erasing")
    args = parser.parse_args()
    package = args.package or args.release or default_package(output / ("bpi-" + running_board()))
    print(f"Release: {package}", flush=True)
    board, image = read_release(package)
    digest = hashlib.sha256(image).hexdigest()
    print(f"Verified {board} factory release. Factory image SHA-256: {digest}", flush=True)
    if args.check:
        return
    if args.verify:
        board_flash(image, board, False)
        return
    devices(board)
    if not shutil.which("mtd_debug"):
        raise ValueError("Install mtd-utils on the board")
    if os.geteuid() != 0:
        raise ValueError("Run the board flasher with sudo")
    if input(f"Factory erase includes env. Type {board} to proceed: ") != board:
        raise SystemExit("Cancelled")
    board_flash(image, board, True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, tarfile.TarError, ValueError, KeyError, subprocess.CalledProcessError, ImportError, EOFError) as err:
        raise SystemExit(f"SPIOS: {err}")
