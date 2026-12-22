"""Send Betaflight CLI commands over USB and print the replies.

Usage on the Pi:  python3 bf_cli.py "status" "get blackbox"      (read-only)
                  python3 bf_cli.py --save "set x = 1" ...         (ends with 'save', board restarts)
Without --save the session ends with 'exit', which restarts the board and discards nothing saved.
"""
import sys
import time

import serial

PORT = "/dev/ttyACM0"


def main(args):
    save = "--save" in args
    cmds = [a for a in args if a != "--save"]
    s = serial.Serial(PORT, 115200, timeout=0.3)
    s.write(b"#\r\n")
    time.sleep(1.0)
    s.read(65536)
    for c in cmds:
        s.write((c + "\r\n").encode())
        out, t0 = b"", time.time()
        while time.time() - t0 < 4:            # read until the prompt comes back
            out += s.read(65536)
            if out.rstrip().endswith(b"#"):
                break
        print(">>", c)
        print(out.decode(errors="replace").strip().rstrip("#").strip())
    s.write(b"save\r\n" if save else b"exit\r\n")
    time.sleep(0.3)
    s.close()


if __name__ == "__main__":
    main(sys.argv[1:])
