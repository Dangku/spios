"""Program the Boot ROM loader at NOR offset zero, using the board's bundled image."""
import argparse
import hashlib
import os
from pathlib import Path
import sys
import time

SPILOADER_LIMIT = 128 * 1024
ROM_BANNER = b"SCI Download mode (Normal SCI boot)"
WRITER_ERRORS = (b"Unsupported flash ID:", b"Flash initialization failed",
                 b"Flash erase failed", b"Flash programming failed", b"Verify Error",
                 b"Address Input Error", b"Memory Boundary Error", b"Syntax Error")


def transfer_progress(label, sent, total):
    width = 20
    filled = sent * width // total
    bar = "#" * filled + "-" * (width - filled)
    end = "\r" if sys.stdout.isatty() and sent < total else "\n"
    print(f"{label} [{bar}] {sent * 100 // total:3d}%  {sent}/{total} bytes", end=end, flush=True)


def send_bytes(port, data, label):
    total = len(data)
    progress_step = 16 * 1024 if sys.stdout.isatty() else 64 * 1024
    for start in range(0, total, 4096):
        packet = data[start:start+4096]
        if port.write(packet) != len(packet):
            raise OSError("short serial write")
        sent = start + len(packet)
        if sent == total or sent % progress_step == 0:
            transfer_progress(label, sent, total)
    port.flush()


def expect(port, token, timeout=120, alternative=None, *, stage):
    buf = bytearray()
    started = time.monotonic()
    deadline = started + timeout
    next_status = started + 10
    while time.monotonic() < deadline:
        char = port.read(1)
        buf.extend(char)
        now = time.monotonic()
        if now >= next_status:
            print(f"{stage}: waiting for board reply ({int(now - started)} s).", flush=True)
            next_status = now + 10
        if token != ROM_BANNER and buf.endswith(ROM_BANNER):
            raise OSError(f"{stage}: board returned to Boot ROM. "
                          "Flashing stopped. Keep download mode selected and retry programming spiloader.")
        if char == b"\n":
            line = buf.splitlines()[-1]
            if any(msg in line for msg in WRITER_ERRORS):
                raise OSError(f"{stage}: {line.decode('ascii', 'replace')}")
        if token in buf:
            return token
        if alternative and alternative in buf:
            return alternative
        if len(buf) > 8192:
            del buf[:-4096]
    received = f"last bytes: {bytes(buf[-240:])!r}" if buf else "no serial bytes received"
    raise TimeoutError(f"{stage} on {port.port}: timed out waiting for {token!r} ({received})")


def program_spiloader(port, loader):
    stage = "spiloader"
    print(f"{stage}: preparing transfer.", flush=True)
    port.write(b"XLS2\r")
    expect(port, b"Please Input : H'", stage=stage)
    port.write(b"8101E00\r")
    expect(port, b"Please Input : H'", stage=stage)
    port.write(b"0\r")
    expect(port, b"please send !", stage=stage)
    send_bytes(port, loader, "spiloader TX")
    print(f"\n{stage}: sent. Waiting for flash programming to finish.", flush=True)
    done = b"SpiFlashMemory End Address"
    if expect(port, done, alternative=b"Clear OK?(y/n)", stage=stage) != done:
        print("Erasing the spiloader range before programming.", flush=True)
        port.write(b"y")
        expect(port, done, stage=stage)
    expect(port, b">", stage=stage)
    print(f"{stage}: programmed.", flush=True)


WRITERS = {
    "ai2h": ("Flash_Writer_SCIF_RZV2H_DEV_INTERNAL_MEMORY.mot", b"RZ/V2H"),
    "ai2n": ("Flash_Writer_SCIF_RZV2N_DEV_LPDDR4X.mot", b"RZ/V2N"),
}


def wait_for_rom(port):
    print(f"Listening on {port.port} at 115200 for up to 120 s. "
          "With DSW1 set to 4 OFF, 5 ON, press RESET now.", flush=True)
    expect(port, ROM_BANNER, alternative=b"Load Program to SRAM", stage="Download mode handshake")
    print("Boot ROM download handshake received.", flush=True)


def download_writer(port, name, data, product):
    print(f"Sending {name} to board RAM. Keep power connected; do not reset.", flush=True)
    send_bytes(port, data, "Flash Writer TX")
    print("Transfer finished. Waiting for Flash Writer startup.", flush=True)
    expect(port, b"Product Code : " + product, 30, stage="Identify chip")
    expect(port, b">", 10, stage="Start Flash Writer")
    print(f"Flash Writer started on {product.decode()}. Checking programming commands.", flush=True)
    port.write(b"H\r")
    expect(port, b"XLS2", 10, stage="Check Flash Writer commands")
    expect(port, b">", 10, stage="Check Flash Writer commands")


def choose(title, options):
    print(title)
    for index, label in enumerate(options, 1):
        print(f"  {index}) {label}")
    while True:
        try:
            index = int(input("Select a number: "))
        except ValueError:
            index = 0
        if 1 <= index <= len(options):
            return index - 1
        print(f"Enter a number from 1 to {len(options)}.")


def serial_device(selected):
    if selected:
        return selected
    ports = sorted(str(p) for pattern in ("ttyACM*", "ttyUSB*") for p in Path("/dev").glob(pattern))
    if not ports:
        raise ValueError("No USB serial port detected. Connect the download cable or specify --serial.")
    if len(ports) == 1:
        return ports[0]
    return ports[choose("Select the board's download port:", ports)]


def load_binary(directory, name):
    sums = (directory / "SHA256SUMS").read_text().splitlines()
    digest, = [line.split()[0] for line in sums if line.split()[1:] == [name]]
    data = (directory / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch: {name}")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", nargs="?", choices=WRITERS, help="select interactively if omitted")
    parser.add_argument("--serial", help="download port (auto-selected when only one is connected)")
    args = parser.parse_args()
    import serial

    board = args.board
    if board is None:
        boards = list(WRITERS)
        board = boards[choose("Select the board on the bench:", [f"BPI-{b.upper()}" for b in boards])]
    tools = Path(__file__).resolve().parents[1]
    output = Path(os.environ.get("OUT", tools.parent / "out"))
    directory = output / f"bpi-{board}" / "components/bootloader"
    loader = load_binary(directory, f"spiloader-bananapi-{board}.srec")
    writer, product = WRITERS[board]
    writer_data = load_binary(tools / "flash-writer" / board, writer)
    # S-records encode each payload byte as two ASCII digits plus record framing.
    if not 0 < len(loader) <= 2 * SPILOADER_LIMIT:
        raise ValueError("bundled spiloader S-record exceeds the station transfer limit")
    device = serial_device(args.serial)
    print(f"BPI-{board.upper()} / {device} / spiloader only / {len(loader)} S-record bytes", flush=True)
    with serial.Serial(device, 115200, timeout=0.25, write_timeout=120, exclusive=True) as port:
        wait_for_rom(port)
        download_writer(port, writer, writer_data, product)
        program_spiloader(port, loader)
    print("Spiloader programmed. Power off before switching back to SPI boot.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except EOFError:
        raise SystemExit("spiloader: selection cancelled")
    except (ImportError, OSError, ValueError) as error:
        raise SystemExit(f"spiloader: {error}")
