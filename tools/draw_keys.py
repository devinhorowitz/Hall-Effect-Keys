"""Draws the pictures of the key display into gamedata/textures/ui/hall_keys.

    python tools/draw_keys.py

White shapes; the script gives them their colors. A key has round corners, and a wide one is squeezed
into a picture of 2:1, so its corners are drawn wider here and come out round on the screen.
"""
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(os.path.dirname(HERE), "gamedata", "textures", "ui", "hall_keys")
ROUND, EDGE = 0.14, 0.045                                       # in keys
PICTURES = {                                                    # name -> pixels across and down, keys across, only the edge?
    "key": (128, 128, 1, False), "key_edge": (128, 128, 1, True),
    "wide": (256, 128, 1.55, False), "wide_edge": (256, 128, 1.55, True),
    "white": (4, 4, None, False),
}


def cover(distance, pixel):
    """How much of a pixel is on the inside, from its middle's distance to the line."""
    return min(1, max(0, 0.5 - distance / pixel))


def alpha(px, py, across, down, keys, edge):
    if keys is None:
        return 1
    x, y = (px + 0.5) / across * keys, (py + 0.5) / down
    dx, dy = abs(x - keys / 2) - (keys / 2 - ROUND), abs(y - 0.5) - (0.5 - ROUND)
    outside = (max(dx, 0) ** 2 + max(dy, 0) ** 2) ** 0.5 + min(max(dx, dy), 0) - ROUND
    inside = cover(outside + 0.5 / down, 1 / down)              # half a pixel in, so nothing is cut off at the side
    return inside - cover(outside + 0.5 / down + EDGE, 1 / down) if edge else inside


def picture(across, down, keys, edge):
    """A DDS file with 32 bits a pixel and no smaller copies in it."""
    head = struct.pack("<4s7I44x", b"DDS ", 124, 0x100F, down, across, across * 4, 0, 0)
    form = struct.pack("<2I4s5I", 32, 0x41, b"\0" * 4, 32, 0xFF0000, 0xFF00, 0xFF, 0xFF000000)
    pixels = b"".join(bytes((255, 255, 255, round(255 * alpha(x, y, across, down, keys, edge)))) for y in range(down) for x in range(across))
    return head + form + struct.pack("<5I", 0x1000, 0, 0, 0, 0) + pixels


def files():
    return {name + ".dds": picture(*shape) for name, shape in PICTURES.items()}


if __name__ == "__main__":
    os.makedirs(FOLDER, exist_ok=True)
    for name, data in files().items():
        with open(os.path.join(FOLDER, name), "wb") as f:
            f.write(data)
        print(name, len(data), "bytes")
