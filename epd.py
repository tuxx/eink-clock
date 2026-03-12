#!/usr/bin/env python3
import time
import os
import spidev
import RPi.GPIO as GPIO
from PIL import Image

# ---- Pins ----
BUSY_PIN = 24
RST_PIN  = 17
DC_PIN   = 25
CS_PIN   = 8    # CE0
SPI_BUS  = 0
SPI_DEV  = 0

FRONTLIGHT_PIN = int(os.environ["EPD_FRONTLIGHT_PIN"]) if "EPD_FRONTLIGHT_PIN" in os.environ else None

IMAGE_ROTATION = int(os.environ.get("EPD_IMAGE_ROTATION", "0"))
BUFFER_LAYOUT  = os.environ.get("EPD_BUFFER_LAYOUT", "column")
BIT_ORDER      = os.environ.get("EPD_BIT_ORDER", "msb")
MIRROR_X       = os.environ.get("EPD_MIRROR_X", "0") == "1"
MIRROR_Y       = os.environ.get("EPD_MIRROR_Y", "0") == "1"

PANEL_WIDTH  = 416
PANEL_HEIGHT = 240
BUF_SIZE     = PANEL_WIDTH * PANEL_HEIGHT // 8  # 12480

PARTIAL_LUT = bytes([
    0x01, 0x0E, 0x01, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x0E, 0x01, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x8E, 0x81, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x4E, 0x41, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x0E, 0x41, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x01, 0x01,
    0x09, 0x10, 0x3F, 0x3F, 0x00, 0x00,
])


class EPD:
    def __init__(self):
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)

        GPIO.setup(BUSY_PIN, GPIO.IN)
        GPIO.setup(RST_PIN, GPIO.OUT)
        GPIO.setup(DC_PIN, GPIO.OUT)
        GPIO.setup(CS_PIN, GPIO.OUT)

        if FRONTLIGHT_PIN is not None:
            GPIO.setup(FRONTLIGHT_PIN, GPIO.OUT)
            GPIO.output(FRONTLIGHT_PIN, 0)

        GPIO.output(CS_PIN, 1)
        GPIO.output(RST_PIN, 1)
        GPIO.output(DC_PIN, 1)

        self.spi = spidev.SpiDev()
        self.spi.open(SPI_BUS, SPI_DEV)
        self.spi.max_speed_hz = 10_000_000
        self.spi.mode = 0b00
        self.frame_image = Image.new("1", (PANEL_WIDTH, PANEL_HEIGHT), 255)

    def digital_write(self, pin, value):
        GPIO.output(pin, value)

    def digital_read(self, pin):
        return GPIO.input(pin)

    def write_cmd(self, cmd):
        self.digital_write(CS_PIN, 0)
        self.digital_write(DC_PIN, 0)
        self.spi.writebytes([cmd])
        self.digital_write(CS_PIN, 1)

    def write_data(self, data):
        self.digital_write(CS_PIN, 0)
        self.digital_write(DC_PIN, 1)
        if isinstance(data, int):
            self.spi.writebytes([data])
        else:
            self.spi.writebytes(list(data))
        self.digital_write(CS_PIN, 1)

    def reset(self):
        self.digital_write(RST_PIN, 0)
        time.sleep(0.01)
        self.digital_write(RST_PIN, 1)
        time.sleep(0.01)

    def wait_idle(self):
        while self.digital_read(BUSY_PIN) == 0:
            time.sleep(0.01)

    def init(self):
        self.reset()
        self.write_cmd(0x04)   # Power on
        self.wait_idle()
        self.write_cmd(0x50)   # VCOM and data interval setting
        self.write_data(0x97)

    def init_fast(self):
        self.reset()
        self.write_cmd(0x04)   # Power on
        self.wait_idle()
        self.write_cmd(0xE0)
        self.write_data(0x02)
        self.write_cmd(0xE5)
        self.write_data(0x32)
        self.write_cmd(0x50)   # VCOM and data interval setting
        self.write_data(0x97)

    def write_partial_lut(self):
        self.write_cmd(0x20)
        self.write_data(PARTIAL_LUT[0:42])
        self.write_cmd(0x21)
        self.write_data(PARTIAL_LUT[42:84])
        self.write_cmd(0x22)
        self.write_data(PARTIAL_LUT[84:126])
        self.write_cmd(0x23)
        self.write_data(PARTIAL_LUT[126:168])
        self.write_cmd(0x24)
        self.write_data(PARTIAL_LUT[168:210])

    def init_partial(self):
        self.reset()
        self.wait_idle()
        self.write_cmd(0x04)
        self.wait_idle()

        self.write_cmd(0x00)
        self.write_data(0xB7)
        self.write_data(0x8D)

        self.write_cmd(0x01)
        self.write_data(0x03)
        self.write_data(PARTIAL_LUT[211])
        self.write_data(PARTIAL_LUT[212])
        self.write_data(PARTIAL_LUT[213])
        self.write_data(PARTIAL_LUT[214])

        self.write_cmd(0x06)
        self.write_data(0xD7)
        self.write_data(0xD7)
        self.write_data(0x2F)

        self.write_cmd(0x30)
        self.write_data(PARTIAL_LUT[210])

        self.write_cmd(0x50)
        self.write_data(0xD7)

        self.write_cmd(0x60)
        self.write_data(0x22)

        self.write_cmd(0x65)
        self.write_data([0x00, 0x00, 0x00, 0x00])

        self.write_cmd(0x82)
        self.write_data(PARTIAL_LUT[215])

        self.write_cmd(0xE3)
        self.write_data(0x88)

        self.write_partial_lut()

    def refresh(self):
        self.write_cmd(0x12)   # display refresh
        time.sleep(0.01)
        self.wait_idle()
        self.power_off()

    def clear_white(self):
        chunk = [0xFF] * 256
        self.write_cmd(0x10)
        remaining = BUF_SIZE
        while remaining > 0:
            n = min(remaining, len(chunk))
            self.write_data(chunk[:n])
            remaining -= n
        self.write_cmd(0x13)
        remaining = BUF_SIZE
        while remaining > 0:
            n = min(remaining, len(chunk))
            self.write_data(chunk[:n])
            remaining -= n
        self.refresh()
        self.frame_image = Image.new("1", (PANEL_WIDTH, PANEL_HEIGHT), 255)

    def display_image(self, image):
        if image.mode != "1":
            image = image.convert("1")
        if image.size != (PANEL_WIDTH, PANEL_HEIGHT):
            image = image.resize((PANEL_WIDTH, PANEL_HEIGHT))

        buf = image_to_epd_buffer(image)

        self.write_cmd(0x10)
        remaining = BUF_SIZE
        chunk = [0xFF] * 256
        while remaining > 0:
            n = min(remaining, len(chunk))
            self.write_data(chunk[:n])
            remaining -= n

        self.write_cmd(0x13)
        for i in range(0, len(buf), 256):
            self.write_data(buf[i:i + 256])

        self.refresh()
        self.frame_image = image.copy()

    def display_partial_image(self, image, x, y):
        if image.mode != "1":
            image = image.convert("1")

        width, height = image.size
        if x < 0 or y < 0 or x + width > PANEL_WIDTH or y + height > PANEL_HEIGHT:
            raise ValueError("partial image is out of panel bounds")

        aligned_x = x
        aligned_y = y
        aligned_w = width
        aligned_h = height
        paste_x = 0
        paste_y = 0

        if BUFFER_LAYOUT == "column":
            aligned_y = (y // 8) * 8
            aligned_h = ((y + height + 7) // 8) * 8 - aligned_y
            paste_y = y - aligned_y
        if BUFFER_LAYOUT == "row":
            aligned_x = (x // 8) * 8
            aligned_w = ((x + width + 7) // 8) * 8 - aligned_x
            paste_x = x - aligned_x

        region = Image.new("1", (aligned_w, aligned_h), 255)
        region.paste(image, (paste_x, paste_y))
        old_crop = self.frame_image.crop((aligned_x, aligned_y, aligned_x + aligned_w, aligned_y + aligned_h))
        new_frame_region = old_crop.copy()
        new_frame_region.paste(image, (paste_x, paste_y))

        old_buf = image_to_epd_buffer(old_crop)
        new_buf = image_to_epd_buffer(new_frame_region)

        # Vendor partial mode uses controller coords with axes swapped
        x_start = aligned_y
        x_end   = aligned_y + aligned_h - 1
        y_start = aligned_x
        y_end   = aligned_x + aligned_w - 1

        self.write_cmd(0x91)
        self.write_cmd(0x90)
        self.write_data(x_start)
        self.write_data(x_end)
        self.write_data((y_start >> 8) & 0xFF)
        self.write_data(y_start & 0xFF)
        self.write_data((y_end >> 8) & 0xFF)
        self.write_data(y_end & 0xFF)
        self.write_data(0x01)

        self.write_cmd(0x10)
        for i in range(0, len(old_buf), 256):
            self.write_data(old_buf[i:i + 256])

        self.write_cmd(0x13)
        for i in range(0, len(new_buf), 256):
            self.write_data(new_buf[i:i + 256])

        self.write_cmd(0x12)
        time.sleep(0.01)
        self.wait_idle()
        self.power_off()

        self.frame_image.paste(image, (x, y))

    def frontlight_on(self):
        if FRONTLIGHT_PIN is not None:
            GPIO.output(FRONTLIGHT_PIN, 1)
            return True
        return False

    def frontlight_off(self):
        if FRONTLIGHT_PIN is not None:
            GPIO.output(FRONTLIGHT_PIN, 0)
            return True
        return False

    def power_off(self):
        self.write_cmd(0x02)
        self.wait_idle()

    def sleep(self):
        self.power_off()
        time.sleep(0.1)
        self.write_cmd(0x07)   # deep sleep
        self.write_data(0xA5)

    def close(self):
        try:
            self.spi.close()
        finally:
            GPIO.cleanup()


def image_to_epd_buffer(image):
    image = image.convert("1")
    width, height = image.size
    pixels = image.load()
    buf = bytearray(width * height // 8)

    def sample_pixel(x, y):
        if MIRROR_X:
            x = width - 1 - x
        if MIRROR_Y:
            y = height - 1 - y
        return pixels[x, y]

    i = 0
    if BUFFER_LAYOUT == "row":
        for y in range(height):
            for x_byte in range(width // 8):
                b = 0
                for bit in range(8):
                    x = x_byte * 8 + bit
                    if sample_pixel(x, y) != 0:
                        b |= (0x80 >> bit) if BIT_ORDER == "msb" else (0x01 << bit)
                buf[i] = b
                i += 1
    else:
        for x in range(width):
            for y_byte in range(height // 8):
                b = 0
                for bit in range(8):
                    y = y_byte * 8 + bit
                    if sample_pixel(x, y) != 0:
                        b |= (0x80 >> bit) if BIT_ORDER == "msb" else (0x01 << bit)
                buf[i] = b
                i += 1
    return buf
