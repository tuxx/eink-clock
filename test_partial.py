#!/usr/bin/env python3
"""Benchmark partial update speed by cycling through minutes at 0.5 s intervals."""
import time
from datetime import datetime, timedelta
from epd import EPD
from clock_draw import make_clock_image, make_clock_partial

ITERATIONS = 20


def main():
    epd = EPD()
    try:
        print("init")
        epd.init()
        epd.frontlight_on()

        print("clear")
        epd.clear_white()
        time.sleep(1)

        print("init fast")
        epd.init_fast()

        now = datetime.now().replace(hour=23, minute=49, second=0, microsecond=0)
        current_text = now.strftime("%H:%M")
        print(f"first frame: {current_text}")
        epd.display_image(make_clock_image(current_text))

        for i in range(ITERATIONS):
            time.sleep(0.5)
            now += timedelta(minutes=1)
            if now.hour >= 24:
                now = now.replace(hour=0)
            new_text = now.strftime("%H:%M")

            partial, box = make_clock_partial(new_text)
            t0 = time.monotonic()
            epd.init_partial()
            epd.display_partial_image(partial, box[0], box[1])
            elapsed = time.monotonic() - t0
            print(f"[{i+1:2d}/{ITERATIONS}] {new_text}  {elapsed:.3f}s")

        print("done")

    finally:
        epd.close()


if __name__ == "__main__":
    main()
