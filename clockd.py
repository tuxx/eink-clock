#!/usr/bin/env python3
import time
from datetime import datetime, timedelta
from epd import EPD, FRONTLIGHT_PIN, IMAGE_ROTATION, BUFFER_LAYOUT, BIT_ORDER, MIRROR_X, MIRROR_Y
from clock_draw import make_clock_image, make_clock_partial


def current_time_text():
    return datetime.now().strftime("%H:%M")


def seconds_until_next_minute():
    now = datetime.now()
    next_minute = now.replace(second=0, microsecond=0) + timedelta(minutes=1)
    return max(0.1, (next_minute - now).total_seconds())


def main():
    epd = EPD()
    try:
        print("init")
        epd.init()

        print("frontlight on")
        if epd.frontlight_on():
            print(f"frontlight GPIO {FRONTLIGHT_PIN} enabled")
        else:
            print("frontlight pin not configured; set EPD_FRONTLIGHT_PIN=<BCM pin> if it is GPIO-controlled")

        print("clear")
        epd.clear_white()
        time.sleep(1)

        print("init fast")
        epd.init_fast()

        current_text = current_time_text()
        print(
            f"draw {current_text} (rotation {IMAGE_ROTATION}, layout {BUFFER_LAYOUT}, "
            f"bit order {BIT_ORDER}, mirror_x {MIRROR_X}, mirror_y {MIRROR_Y})"
        )
        epd.display_image(make_clock_image(current_text))

        print("clock loop started")
        while True:
            time.sleep(seconds_until_next_minute())
            new_text = current_time_text()
            if new_text == current_text:
                continue

            partial, box = make_clock_partial(new_text)
            print(f"partial update {new_text} at {box}")
            epd.init_partial()
            epd.display_partial_image(partial, box[0], box[1])
            current_text = new_text

    finally:
        epd.close()


if __name__ == "__main__":
    main()
