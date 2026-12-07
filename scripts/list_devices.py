"""List serial candidates without opening or resetting any port."""


def main():
    try:
        from serial.tools import list_ports
    except ImportError:
        print("Install pyserial with python -m pip install -r requirements-dev.txt.")
        return 1
    ports = sorted(list_ports.comports())
    for port in ports:
        print(f"{port.device}\t{port.description}\t{port.hwid}")
    if not ports:
        print("No serial devices detected. Check the USB data cable and port permissions.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
