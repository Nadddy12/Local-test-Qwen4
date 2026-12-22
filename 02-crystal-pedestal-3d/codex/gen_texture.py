# Generates crate_tex.png (512x512 dark metallic sci-fi panel texture with
# glowing cyan circuit lines, rivets, and subtle panel seams).
# Run with: blender.exe --background --python gen_texture.py
import os
import bpy
import numpy as np

W = H = 512
OUT = r"D:\Local AI\mcp-test\codex\crate_tex.png"
rng = np.random.default_rng(20261222)


def upsample(grid, out_h, out_w):
    """Bilinear upsample a small random grid to (out_h, out_w)."""
    gh, gw = grid.shape
    ys = np.linspace(0, gh - 1, out_h)
    xs = np.linspace(0, gw - 1, out_w)
    y0 = np.floor(ys).astype(np.int32)
    y1 = np.minimum(y0 + 1, gh - 1)
    fy = (ys - y0).astype(np.float32)[:, None]
    x0 = np.floor(xs).astype(np.int32)
    x1 = np.minimum(x0 + 1, gw - 1)
    fx = (xs - x0).astype(np.float32)[None, :]
    g00 = grid[y0[:, None], x0[None, :]]
    g01 = grid[y0[:, None], x1[None, :]]
    g10 = grid[y1[:, None], x0[None, :]]
    g11 = grid[y1[:, None], x1[None, :]]
    return g00 * (1 - fy) * (1 - fx) + g01 * fy * (1 - fx) \
        + g10 * (1 - fy) * fx + g11 * fy * fx


def fbm(cell, octaves=4):
    acc = np.zeros((H, W), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(2, int(cell / (2 ** o)))
        gh, gw = max(2, H // c), max(2, W // c)
        acc += amp * upsample(rng.random((gh, gw), dtype=np.float32), H, W)
        tot += amp
        amp *= 0.55
    return acc / tot


def blur_axis(a, r, axis):
    n = a.shape[axis]
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r, r)
    p = np.pad(a, pad, mode="edge")
    zshape = list(p.shape)
    zshape[axis] = 1
    p = np.concatenate([np.zeros(zshape, p.dtype), p], axis=axis)
    c = np.cumsum(p, axis=axis)
    hi = [slice(None)] * a.ndim
    hi[axis] = slice(2 * r + 1, 2 * r + 1 + n)
    lo = [slice(None)] * a.ndim
    lo[axis] = slice(0, n)
    return (c[tuple(hi)] - c[tuple(lo)]) / (2 * r + 1)


def box_blur(a, r, passes=2):
    out = a
    for _ in range(passes):
        out = blur_axis(out, r, 1)
        out = blur_axis(out, r, 0)
    return out


# ---------------------------------------------------------------- base metal
mottle = fbm(110, 4)                                   # large tonal variation
fine = box_blur(rng.random((H, W), np.float32), 1, 1)  # fine grain
streak = box_blur(upsample(rng.random((H, W // 8), np.float32), H, W), 2, 1)
metal_v = 0.55 * mottle + 0.30 * fine + 0.15 * streak  # 0..1

base = np.zeros((H, W, 3), np.float32)
base[..., 0] = 0.075 + 0.050 * metal_v
base[..., 1] = 0.085 + 0.055 * metal_v
base[..., 2] = 0.105 + 0.070 * metal_v

# ------------------------------------------------------------- panel layout
panels = [
    (0, 0, 256, 170), (256, 0, 256, 170),
    (0, 170, 256, 170), (256, 170, 256, 170),
    (0, 340, 256, 172), (256, 340, 256, 172),
]

seams = np.zeros((H, W), np.float32)
seams[:, 255:258] = 1.0            # vertical seam
seams[169:172, :] = 1.0            # horizontal seam
seams[339:342, :] = 1.0

border = np.zeros((H, W), np.float32)
for (px, py, pw, ph) in panels:
    i = 12
    border[py + i, px + i:px + pw - i] = 1
    border[py + ph - i - 1, px + i:px + pw - i] = 1
    border[py + i:py + ph - i, px + i] = 1
    border[py + i:py + ph - i, px + pw - i - 1] = 1

# bevel shading around seams: highlight above, shadow below
hl = np.zeros((H, W), np.float32)
lo = np.zeros((H, W), np.float32)
hl[2:, :] = seams[:-2, :]
lo[:H - 2, :] = seams[2:, :]

base *= (1.0 - 0.70 * seams[..., None])
base *= (1.0 + 0.30 * hl[..., None])
base *= (1.0 - 0.18 * lo[..., None])
base *= (1.0 - 0.35 * border[..., None])

# ------------------------------------------------------------------- rivets
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
for (px, py, pw, ph) in panels:
    for (cx, cy) in [(px + 24, py + 24), (px + pw - 24, py + 24),
                     (px + 24, py + ph - 24), (px + pw - 24, py + ph - 24)]:
        d2 = (xx - cx) ** 2 + (yy - cy) ** 2
        r = 6.0
        m = d2 <= r * r
        ring = (d2 > r * r) & (d2 <= (r + 2.2) ** 2)
        s = (xx - cx) + (yy - cy)
        hi = m & (s < -2.0)
        sh = m & (s > 2.5)
        base[ring] *= 0.65
        base[m] = base[m] * 1.10 + 0.030
        base[hi] += 0.10
        base[sh] -= 0.045

# ------------------------------------------------- glowing cyan circuit lines
core = np.zeros((H, W), np.float32)
pad_ring = np.zeros((H, W), dtype=bool)
pad_hole = np.zeros((H, W), dtype=bool)

for t in range(30):
    x = int(rng.integers(24, W - 24))
    y = int(rng.integers(24, H - 24))
    horiz = bool(rng.random() < 0.5)
    segs = []
    for k in range(int(rng.integers(2, 5))):
        length = int(rng.integers(28, 95))
        if horiz:
            x2 = int(np.clip(x + length * (1 if rng.random() < 0.5 else -1), 12, W - 13))
            segs.append((x, y, x2, y))
            x = x2
        else:
            y2 = int(np.clip(y + length * (1 if rng.random() < 0.5 else -1), 12, H - 13))
            segs.append((x, y, x, y2))
            y = y2
        horiz = not horiz
    for (x0, y0, x1, y1) in segs:
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            px = int(round(x0 + (x1 - x0) * i / n))
            py = int(round(y0 + (y1 - y0) * i / n))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if 0 <= px + dx < W and 0 <= py + dy < H:
                        core[py + dy, px + dx] = 1.0
    # termination pad with dark hole
    d2 = (xx - x) ** 2 + (yy - y) ** 2
    pad_ring |= (d2 <= 42)        # r ~ 6.5
    pad_hole |= (d2 <= 9)         # r = 3

glow = np.clip(box_blur(core, 4, 3) * 1.35 + box_blur(core, 11, 2) * 0.55, 0, 1)
cyan = np.array([0.15, 0.95, 1.00], np.float32)
cyan_hot = np.array([0.55, 1.00, 1.00], np.float32)

base += glow[..., None] * cyan * 0.50

pm = pad_ring
base[pm] = base[pm] * 0.25 + cyan * 0.85
phm = pad_hole
base[phm] *= 0.15

cm = core.astype(bool)
base[cm] = base[cm] * 0.3 + cyan_hot * 0.95

# slight darkening where glow spills, keeps metal reading as metal
base = np.clip(base, 0.0, 1.0)

# ---------------------------------------------------------------- save as PNG
img = bpy.data.images.new("crate_tex", W, H, alpha=False, float_buffer=False)
rgba = np.ones((H, W, 4), np.float32)
rgba[..., :3] = base
img.pixels.foreach_set(rgba.ravel())
img.filepath_raw = OUT
img.file_format = "PNG"
img.save()
print("WROTE", OUT, os.path.getsize(OUT), "bytes")
