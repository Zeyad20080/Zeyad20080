"""Render assets/board.gif: a circuit board drawn in ASCII characters.

Run by hand after changing the design (needs numpy and Pillow):
    python3 profile/render_board.py
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
COLS, ROWS, CELL_W, CELL_H = 184, 86, 7, 14
SUB_X, SUB_Y = 2, 4  # rays per character cell
FRAMES, HOLD = 84, 12
RAMP = " .,:;-~=+*oxO#%@"
SHADES = 5
BACKGROUND = (10, 13, 12)

COLORS = {
    "board": (44, 140, 92),
    "trace": (226, 178, 84),
    "steel": (214, 222, 226),
    "ink": (120, 130, 136),
    "black": (158, 150, 190),
    "die": (120, 170, 250),
    "copper": (232, 130, 78),
    "white": (240, 240, 232),
}
NAMES = list(COLORS)
# How strongly each material reflects light: sets which characters it is drawn with.
ALBEDO = dict(board=.21, trace=.95, steel=.92, ink=.015, black=.44, die=.55, copper=.85, white=1.0)
M = {name: i for i, name in enumerate(NAMES)}


def board_texture(size=(1000, 700)):
    image = Image.new("L", size, M["board"])
    draw = ImageDraw.Draw(image)
    gold, white = M["trace"], M["white"]

    def route(*points):
        draw.line(points, fill=gold, width=9, joint="curve")
        x, y = points[-1]
        draw.ellipse((x - 12, y - 12, x + 12, y + 12), fill=gold)

    for i in range(7):  # processor to memory
        y = 215 + i * 34
        route((610, y), (650, y), (680, y - 30 + i * 10), (720, y - 30 + i * 10))
    for i in range(6):  # processor to the left edge
        y = 230 + i * 38
        route((250, y), (205 - i * 6, y), (165 - i * 6, y + 40), (60 + i * 8, y + 40))
    for i in range(8):  # processor to the edge connector
        x = 300 + i * 34
        route((x, 520), (x, 560), (x - 24, 590), (x - 24, 640))
    for i in range(6):  # processor to the power stage
        x = 310 + i * 44
        route((x, 180), (x, 130))
    for i in range(22):  # edge connector contacts
        draw.rectangle((190 + i * 22, 655, 202 + i * 22, 700), fill=gold)
    draw.rectangle((4, 4, 995, 695), outline=white, width=7)
    for x, y in ((36, 36), (964, 36), (36, 664), (964, 664)):
        draw.ellipse((x - 20, y - 20, x + 20, y + 20), fill=gold)
        draw.ellipse((x - 9, y - 9, x + 9, y + 9), fill=M["ink"])
    return np.array(image)


def lid_texture():
    image = Image.new("L", (360, 360), M["steel"])
    draw = ImageDraw.Draw(image)
    draw.rectangle((10, 10, 349, 349), outline=M["ink"], width=8)
    word = Image.new("L", (400, 160))
    ImageDraw.Draw(word).text((200, 80), "ZEYAD", font=ImageFont.truetype(FONT, 100), fill=255, anchor="mm")
    word = word.crop(word.getbbox()).resize((290, 170))
    image.paste(M["ink"], (35, 95), word.point(lambda value: 255 * (value > 127)))
    return np.array(image)


def die_texture():
    image = Image.new("L", (200, 200), M["die"])
    draw = ImageDraw.Draw(image)
    for x in range(4):  # cores
        for y in (0, 1):
            draw.rectangle((8 + x * 48, 8 + y * 126, 46 + x * 48, 66 + y * 126), fill=M["copper"])
    for x in range(8):  # cache
        draw.rectangle((10 + x * 24, 80, 22 + x * 24, 120), fill=M["white"])
    return np.array(image)


def substrate_texture():
    image = Image.new("L", (380, 380), M["board"])
    draw = ImageDraw.Draw(image)
    for i in range(12):
        for j in range(12):
            if not (3 < i < 8 and 3 < j < 8):
                draw.rectangle((14 + i * 30, 14 + j * 30, 28 + i * 30, 28 + j * 30), fill=M["trace"])
    return np.array(image)


TEXTURES = {
    "board": board_texture(), "lid": lid_texture(),
    "die": die_texture(), "substrate": substrate_texture(),
}


def scene(lift):
    """List (kind, x, z, width, depth, bottom, height, material, texture)."""
    cpu_x, cpu_z = -.7, 0
    items = [
        ("box", 0, 0, 10, 7, -.3, .3, "board", "board"),
        ("box", cpu_x, cpu_z, 4.0, 3.9, 0, .16, "black", None),
        ("box", cpu_x, cpu_z, 3.5, 3.5, .16 + lift * .9, .14, "board", "substrate"),
        ("box", cpu_x, cpu_z, 1.7, 1.7, .30 + lift * 2.2, .12, "die", "die"),
        ("box", cpu_x, cpu_z, 3.3, 3.3, .42 + lift * 5.1, .28, "steel", "lid"),
    ]
    for i in range(3):  # memory modules with their chips
        x = 2.6 + i * .72
        up = lift * (.5 + .35 * i)
        items.append(("box", x, -.35, .34, 5.0, 0, .16, "black", None))
        items.append(("box", x, -.35, .12, 4.8, .16 + up, 1.15, "board", None))
        items.append(("box", x, -.35, .13, 4.8, .16 + up, .16, "trace", None))
        for j in range(5):
            items.append(("box", x, -2.25 + j * .95, .28, .66, .48 + up, .62, "black", None))
    for i in range(6):  # capacitors
        items.append(("cyl", -2.55 + i * .74, -2.95, .25, .25, lift * .5, .75, "steel", None))
    for i in range(4):  # inductors
        items.append(("box", -4.2, -2.3 + i * .72, .55, .52, 0, .42, "copper", None))
    items += [
        ("box", -3.9, 2.35, 1.1, 1.0, 0, .2, "black", None),
        ("box", 3.4, 2.75, 1.5, .8, 0, .2, "black", None),
        ("cyl", -4.35, 1.1, .3, .3, 0, .2, "steel", None),
    ]
    return items


def hit(items, origin, ray):
    """Return nearest distance, item index and normal axis for each ray."""
    count = len(ray)
    near, index, axis = np.full(count, 1e9), np.full(count, -1), np.zeros(count, int)
    with np.errstate(divide="ignore", invalid="ignore"):
        inverse = 1 / np.where(np.abs(ray) < 1e-9, 1e-9, ray)
        for n, (kind, x, z, w, d, y, h, *_ ) in enumerate(items):
            if kind == "box":
                low = np.array([x - w / 2, y, z - d / 2])
                high = np.array([x + w / 2, y + h, z + d / 2])
                a, b = (low - origin) * inverse, (high - origin) * inverse
                enter = np.minimum(a, b)
                start, end = enter.max(1), np.maximum(a, b).min(1)
                side = enter.argmax(1)
                good = (start < end) & (start > 1e-4)
            else:
                ox, oz = origin[:, 0] - x, origin[:, 2] - z
                a = ray[:, 0] ** 2 + ray[:, 2] ** 2 + 1e-12
                b = ox * ray[:, 0] + oz * ray[:, 2]
                root = b * b - a * (ox * ox + oz * oz - w * w)
                wall = (-b - np.sqrt(np.maximum(root, 0))) / a
                wall_y = origin[:, 1] + wall * ray[:, 1]
                on_wall = (root > 0) & (wall > 1e-4) & (wall_y >= y) & (wall_y <= y + h)
                cap = (y + h - origin[:, 1]) * inverse[:, 1]
                on_cap = (cap > 1e-4) & (
                    (ox + cap * ray[:, 0]) ** 2 + (oz + cap * ray[:, 2]) ** 2 <= w * w)
                start = np.where(on_cap, cap, np.where(on_wall, wall, 1e9))
                side = np.where(on_cap, 1, 3)
                good = on_cap | on_wall
            closer = good & (start < near)
            near[closer], index[closer], axis[closer] = start[closer], n, side[closer]
    return near, index, axis


def frame(number):
    turn = max(0, number - HOLD) / (FRAMES - HOLD)
    smooth = turn * turn * (3 - 2 * turn)
    yaw = np.radians(-5 + 360 * smooth)
    lift = np.sin(np.pi * smooth) ** 1.5
    pitch = np.radians(50 - 8 * lift)
    items = scene(lift)

    forward = np.array([-np.sin(yaw) * np.cos(pitch), -np.sin(pitch), -np.cos(yaw) * np.cos(pitch)])
    right = np.array([np.cos(yaw), 0, -np.sin(yaw)])
    up = np.cross(right, forward)
    eye = np.array([0, .05 + lift * 1.05, 0]) - forward * 30
    width, height = COLS * SUB_X, ROWS * SUB_Y
    u = (np.arange(width) + .5) / width * 2 - 1
    v = 1 - (np.arange(height) + .5) / height * 2
    u, v = np.meshgrid(u, v)
    span = .222
    ray = forward + u.reshape(-1, 1) * span * right \
        + v.reshape(-1, 1) * span * (ROWS * CELL_H) / (COLS * CELL_W) * up
    ray /= np.linalg.norm(ray, axis=1, keepdims=True)
    origin = np.broadcast_to(eye, ray.shape)
    near, index, axis = hit(items, origin, ray)

    seen = index >= 0
    light = -forward * .35 + right * -.55 + np.array([0, .95, 0])
    light /= np.linalg.norm(light)
    point = origin + ray * np.where(seen, near, 0)[:, None]
    material, normal = np.zeros(len(ray), int), np.zeros_like(ray)
    for n, (kind, x, z, w, d, _, _, base, texture) in enumerate(items):
        mine = index == n
        material[mine] = M[base]
        if kind == "cyl":
            wall = mine & (axis == 3)
            normal[wall, 0], normal[wall, 2] = (point[wall, 0] - x) / w, (point[wall, 2] - z) / w
        if texture:
            top = mine & (axis == 1)
            pixels = TEXTURES[texture]
            tx = ((point[top, 0] - x) / w + .5) * pixels.shape[1]
            tz = ((point[top, 2] - z) / d + .5) * pixels.shape[0]
            material[top] = pixels[tz.astype(int).clip(0, pixels.shape[0] - 1),
                                   tx.astype(int).clip(0, pixels.shape[1] - 1)]
    flat = np.flatnonzero(seen & (axis < 3))
    normal[flat, axis[flat]] = -np.sign(ray[flat, axis[flat]])
    shine = np.maximum(normal @ light, 0)
    _, blocker, _ = hit(items, point + normal * 1e-3, np.broadcast_to(light, ray.shape))
    shine[blocker >= 0] *= .3
    albedo = np.array([ALBEDO[name] for name in NAMES])[material]
    glow = np.where(seen, albedo * (.22 + .92 * shine), 0)

    def cells(values):
        return values.reshape(ROWS, SUB_Y, COLS, SUB_X).swapaxes(1, 2).reshape(ROWS, COLS, -1)

    glow = cells(glow)
    votes = np.stack([(cells(np.where(seen, material, -1)) == i).sum(-1) for i in range(len(NAMES))])
    return glow.mean(-1), votes.argmax(0)


def draw(result):
    glow, material = result
    font = ImageFont.truetype(FONT, 12)
    glyphs = []
    for char in RAMP:
        cell = Image.new("1", (CELL_W, CELL_H))
        ImageDraw.Draw(cell).text((0, 11), char, font=font, fill=1, anchor="ls")
        glyphs.append(np.array(cell))
    glyphs = np.array(glyphs)
    level = np.clip(glow ** .75 * len(RAMP), 0, len(RAMP) - 1).astype(int)
    level[(glow > .02) & (level == 0)] = 1
    shade = np.clip(glow ** .6 * SHADES, 0, SHADES - 1).astype(int)
    color = 1 + material * SHADES + shade
    pixels = glyphs[level] * color[..., None, None]
    return pixels.swapaxes(1, 2).reshape(ROWS * CELL_H, COLS * CELL_W).astype(np.uint8)


def one(number):
    return draw(frame(number))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "assets" / "board.gif")
    parser.add_argument("--still", type=int, nargs="*", help="Save only these frames as PNG")
    args = parser.parse_args()
    palette = list(BACKGROUND)
    for name in NAMES:
        for step in range(SHADES):
            palette += [round(c * (.42 + .58 * step / (SHADES - 1))) for c in COLORS[name]]
    numbers = args.still if args.still is not None else range(FRAMES)
    with ProcessPoolExecutor() as pool:
        images = []
        for pixels in pool.map(one, numbers):
            image = Image.fromarray(pixels, "P")
            image.putpalette(palette)
            images.append(image)
    if args.still is not None:
        for number, image in zip(numbers, images):
            image.save(args.output.with_name(f"{args.output.stem}-{number}.png"))
    else:
        durations = [900] + [80] * (len(images) - 1)
        images[0].save(args.output, save_all=True, append_images=images[1:],
                       duration=durations, loop=0, optimize=False)
