#!/usr/bin/env python3
"""
Test the frontlight GPIO pin.

Uses EPD_FRONTLIGHT_PIN env var by default.
Override with: python test_frontlight.py <BCM_PIN>
"""
import sys
import time
import os
import RPi.GPIO as GPIO

BLINK_COUNT = 5
BLINK_ON_S  = 1.0
BLINK_OFF_S = 0.5


def main():
    if len(sys.argv) > 1:
        pin = int(sys.argv[1])
        print(f"Using pin from command line: BCM {pin}")
    elif "EPD_FRONTLIGHT_PIN" in os.environ:
        pin = int(os.environ["EPD_FRONTLIGHT_PIN"])
        print(f"Using EPD_FRONTLIGHT_PIN: BCM {pin}")
    else:
        print("No frontlight pin configured.")
        print("Set EPD_FRONTLIGHT_PIN=<BCM pin> or pass the pin as an argument:")
        print(f"  python {sys.argv[0]} <BCM_PIN>")
        sys.exit(1)

    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    GPIO.setup(pin, GPIO.OUT)
    GPIO.output(pin, 0)

    try:
        print(f"Blinking BCM {pin} x{BLINK_COUNT} ({BLINK_ON_S}s on / {BLINK_OFF_S}s off) ...")
        for i in range(BLINK_COUNT):
            print(f"  [{i+1}/{BLINK_COUNT}] ON")
            GPIO.output(pin, 1)
            time.sleep(BLINK_ON_S)
            print(f"  [{i+1}/{BLINK_COUNT}] OFF")
            GPIO.output(pin, 0)
            time.sleep(BLINK_OFF_S)

        print("Leaving frontlight ON for 3 s ...")
        GPIO.output(pin, 1)
        time.sleep(3)
        GPIO.output(pin, 0)
        print("Done.")

    finally:
        GPIO.cleanup()


if __name__ == "__main__":
    main()
