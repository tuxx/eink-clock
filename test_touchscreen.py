#!/usr/bin/env python3
"""
Test FT6336 touchscreen over I2C.

Detects short press (<500 ms) and long press (>=500 ms), prints coordinates.

Usage:
    python test_touchscreen.py [i2c_bus]
    (tries bus 1 then bus 0 by default)
"""

import sys
import time
import smbus2

# ---- Config ---------------------------------------------------------------
I2C_ADDR      = 0x38
LONG_PRESS_MS = 500
POLL_HZ       = 50          # polls per second

# ---- FT6336 registers -----------------------------------------------------
REG_DEVICE_MODE  = 0x00
REG_TD_STATUS    = 0x02   # lower nibble = touch count
REG_TOUCH1       = 0x03   # 4 bytes: XH XL YH YL
REG_TOUCH2       = 0x09
REG_THGROUP      = 0x80   # touch-valid threshold (Arduino uses 22)
REG_PERIODACTIVE = 0x88   # active-mode report rate (Arduino uses 14)
REG_CHIP_ID      = 0xA3
REG_FW_ID        = 0xA6

# Event flags in XH bits [7:6]
EVT_PRESS_DOWN = 0x00
EVT_LIFT_UP    = 0x40
EVT_CONTACT    = 0x80


def open_bus():
    """Open the first available I2C bus (1 then 0, or from argv)."""
    if len(sys.argv) > 1:
        candidates = [int(sys.argv[1])]
    else:
        candidates = [1, 0]
    for n in candidates:
        try:
            bus = smbus2.SMBus(n)
            # Probe: raises OSError if nothing on bus
            bus.read_byte_data(I2C_ADDR, REG_CHIP_ID)
            print(f"FT6336 found on I2C bus {n}")
            return bus
        except FileNotFoundError:
            pass   # bus doesn't exist
        except OSError:
            pass   # bus exists but device not at 0x38
    return None


def ft6336_init(bus):
    """Mirror the Arduino FT6336_Init: set device mode, threshold, rate."""
    bus.write_byte_data(I2C_ADDR, REG_DEVICE_MODE,  0)   # normal mode
    bus.write_byte_data(I2C_ADDR, REG_THGROUP,      22)  # touch threshold
    bus.write_byte_data(I2C_ADDR, REG_PERIODACTIVE, 14)  # report rate


def read_touches(bus):
    """Return list of (x, y) for all active touch points."""
    count = bus.read_byte_data(I2C_ADDR, REG_TD_STATUS) & 0x0F
    if count == 0:
        return []
    points = []
    for reg in (REG_TOUCH1, REG_TOUCH2)[:count]:
        buf   = bus.read_i2c_block_data(I2C_ADDR, reg, 4)
        event = buf[0] & 0xC0
        if event in (EVT_PRESS_DOWN, EVT_CONTACT):
            x = ((buf[0] & 0x0F) << 8) | buf[1]
            y = ((buf[2] & 0x0F) << 8) | buf[3]
            points.append((x, y))
    return points


def main():
    bus = open_bus()
    if bus is None:
        print(f"FT6336 not found on any I2C bus.")
        print("Check: I2C enabled in raspi-config, wiring, and try bus number as arg.")
        sys.exit(1)

    chip_id = bus.read_byte_data(I2C_ADDR, REG_CHIP_ID)
    fw_id   = bus.read_byte_data(I2C_ADDR, REG_FW_ID)
    print(f"  chip_id=0x{chip_id:02X}  fw_id=0x{fw_id:02X}")

    ft6336_init(bus)

    print(f"Listening for touches (long press >= {LONG_PRESS_MS} ms). Ctrl+C to quit.\n")

    interval   = 1.0 / POLL_HZ
    touching   = False
    press_time = 0.0
    press_xy   = (0, 0)

    try:
        while True:
            now    = time.monotonic()
            points = read_touches(bus)

            if points and not touching:
                # Finger just landed
                touching   = True
                press_time = now
                press_xy   = points[0]

            elif not points and touching:
                # Finger lifted — classify
                duration_ms = (now - press_time) * 1000
                kind = "LONG " if duration_ms >= LONG_PRESS_MS else "SHORT"
                print(f"[{kind}]  x={press_xy[0]:4d}  y={press_xy[1]:4d}  "
                      f"duration={duration_ms:.0f} ms")
                touching = False

            elif points and touching:
                press_xy = points[0]   # track finger movement

            time.sleep(interval)

    except KeyboardInterrupt:
        print("\nDone.")
    finally:
        bus.close()


if __name__ == "__main__":
    main()
