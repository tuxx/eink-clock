from PIL import Image, ImageDraw
from epd import PANEL_WIDTH, PANEL_HEIGHT, IMAGE_ROTATION

SEGMENTS = {
    "0": ("a", "b", "c", "d", "e", "f"),
    "1": ("b", "c"),
    "2": ("a", "b", "g", "e", "d"),
    "3": ("a", "b", "g", "c", "d"),
    "4": ("f", "g", "b", "c"),
    "5": ("a", "f", "g", "c", "d"),
    "6": ("a", "f", "g", "e", "c", "d"),
    "7": ("a", "b", "c"),
    "8": ("a", "b", "c", "d", "e", "f", "g"),
    "9": ("a", "b", "c", "d", "f", "g"),
}


COLON_PAD = 16  # extra pixels of space on each side of the colon


def clock_bbox():
    digit_w = 64
    digit_h = 176
    gap = 6
    colon_w = 14
    total_w = digit_w * 4 + colon_w + gap * 4 + COLON_PAD * 2
    start_x = (PANEL_WIDTH - total_w) // 2
    start_y = (PANEL_HEIGHT - digit_h) // 2
    return (start_x, start_y, start_x + total_w + 1, start_y + digit_h + 1)


def draw_digit(draw, x, y, w, h, t, value):
    overlap = max(4, t // 3)
    mid = y + h // 2
    seg = {
        "a": (x + overlap, y, x + w - overlap, y + t),
        "b": (x + w - t, y + overlap, x + w, mid + overlap),
        "c": (x + w - t, mid - overlap, x + w, y + h - overlap),
        "d": (x + overlap, y + h - t, x + w - overlap, y + h),
        "e": (x, mid - overlap, x + t, y + h - overlap),
        "f": (x, y + overlap, x + t, mid + overlap),
        "g": (x + overlap, mid - t // 2, x + w - overlap, mid + (t + 1) // 2),
    }
    for name in SEGMENTS[value]:
        draw.rectangle(seg[name], fill=0)


def draw_colon(draw, x, y, h, t):
    dot = max(10, t)
    upper_y = y + h // 3 - dot // 2
    lower_y = y + (2 * h) // 3 - dot // 2
    draw.rectangle((x, upper_y, x + dot, upper_y + dot), fill=0)
    draw.rectangle((x, lower_y, x + dot, lower_y + dot), fill=0)


def make_clock_image(text="13:37"):
    image = Image.new("1", (PANEL_WIDTH, PANEL_HEIGHT), 255)
    draw = ImageDraw.Draw(image)

    digit_w = 64
    digit_h = 176
    thickness = 18
    gap = 6
    colon_w = 14
    start_x, start_y, _, _ = clock_bbox()

    cursor_x = start_x
    for char in text:
        if char == ":":
            cursor_x += COLON_PAD
            draw_colon(draw, cursor_x, start_y, digit_h, thickness)
            cursor_x += colon_w + gap + COLON_PAD
        else:
            draw_digit(draw, cursor_x, start_y, digit_w, digit_h, thickness, char)
            cursor_x += digit_w + gap

    if IMAGE_ROTATION:
        image = image.rotate(IMAGE_ROTATION, expand=False, fillcolor=255)

    return image


def make_clock_partial(text="13:37"):
    full = make_clock_image(text)
    box = clock_bbox()
    return full.crop(box), box
