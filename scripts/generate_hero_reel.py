"""Generate a real YOLOv11n-backed showcase reel MP4 for CivicLens AI's Hero section."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from inference.predictor import CivicLensPredictor  # noqa: E402

WIDTH = 1280
HEIGHT = 960
FPS = 30
SCENE_SECONDS = 3.2
FADE_SECONDS = 0.4


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def cover_crop_params(src_w: int, src_h: int, dst_w: int, dst_h: int, zoom: float, pan_x: float, pan_y: float) -> tuple[float, float, float]:
    base_scale = max(dst_w / src_w, dst_h / src_h)
    scale = base_scale * zoom
    scaled_w = src_w * scale
    scaled_h = src_h * scale
    max_shift_x = max(0.0, scaled_w - dst_w)
    max_shift_y = max(0.0, scaled_h - dst_h)
    offset_x = max_shift_x * pan_x
    offset_y = max_shift_y * pan_y
    return scale, offset_x, offset_y


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def draw_corner_box(
    draw: ImageDraw.ImageDraw,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: tuple[int, int, int],
    progress: float,
) -> None:
    if progress <= 0.02:
        return
    expand = (1.0 - ease_in_out(progress)) * 22.0
    rx1, ry1, rx2, ry2 = x1 - expand, y1 - expand, x2 + expand, y2 + expand

    # Subtle translucent fill (blend emulated cleanly via stipple/outline + solid brackets)
    draw.rectangle([rx1, ry1, rx2, ry2], outline=color, width=2)

    corner = max(14.0, min(32.0, (rx2 - rx1) * 0.2, (ry2 - ry1) * 0.2))
    w = 5
    # Top-left
    draw.line([(rx1, ry1), (rx1 + corner, ry1)], fill=color, width=w)
    draw.line([(rx1, ry1), (rx1, ry1 + corner)], fill=color, width=w)
    # Top-right
    draw.line([(rx2 - corner, ry1), (rx2, ry1)], fill=color, width=w)
    draw.line([(rx2, ry1), (rx2, ry1 + corner)], fill=color, width=w)
    # Bottom-left
    draw.line([(rx1, ry2 - corner), (rx1, ry2)], fill=color, width=w)
    draw.line([(rx1, ry2), (rx1 + corner, ry2)], fill=color, width=w)
    # Bottom-right
    draw.line([(rx2 - corner, ry2), (rx2, ry2)], fill=color, width=w)
    draw.line([(rx2, ry2 - corner), (rx2, ry2)], fill=color, width=w)


def render_scene_frame(
    img: Image.Image,
    scene: dict[str, Any],
    t_norm: float,
    font_sm: ImageFont.ImageFont,
    font_md: ImageFont.ImageFont,
    font_lg: ImageFont.ImageFont,
) -> Image.Image:
    src_w, src_h = img.size
    zoom = scene["zoom_start"] + (scene["zoom_end"] - scene["zoom_start"]) * ease_in_out(t_norm)
    pan_x = scene["pan_x_start"] + (scene["pan_x_end"] - scene["pan_x_start"]) * ease_in_out(t_norm)
    pan_y = scene["pan_y_start"] + (scene["pan_y_end"] - scene["pan_y_start"]) * ease_in_out(t_norm)

    scale, off_x, off_y = cover_crop_params(src_w, src_h, WIDTH, HEIGHT, zoom, pan_x, pan_y)
    resized = img.resize((int(round(src_w * scale)), int(round(src_h * scale))), Image.Resampling.LANCZOS)
    ix = int(round(off_x))
    iy = int(round(off_y))
    canvas = resized.crop((ix, iy, ix + WIDTH, iy + HEIGHT)).convert("RGBA")

    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Subtle scanline sweep from t=0.08 to t=0.58
    if 0.06 <= t_norm <= 0.62:
        scan_t = (t_norm - 0.06) / 0.56
        scan_y = int(84 + scan_t * (HEIGHT - 168))
        for dy, alpha in [(-14, 18), (-6, 36), (0, 175), (6, 36)]:
            draw.line([(28, scan_y + dy), (WIDTH - 28, scan_y + dy)], fill=(217, 164, 65, alpha), width=2)

    # Animate real YOLOv11n bounding boxes locking onto detections
    lock_p = max(0.0, min(1.0, (t_norm - 0.20) / 0.26))
    for det in scene["detections"]:
        x1, y1, x2, y2 = det["bbox_xyxy"]
        sx1 = x1 * scale - off_x
        sy1 = y1 * scale - off_y
        sx2 = x2 * scale - off_x
        sy2 = y2 * scale - off_y
        r, g, b = det["rgb"]

        if lock_p > 0.05:
            fill_alpha = int(34 * ease_in_out(lock_p))
            draw.rectangle([sx1, sy1, sx2, sy2], fill=(r, g, b, fill_alpha))
            draw_corner_box(draw, sx1, sy1, sx2, sy2, (r, g, b, 240), lock_p)

        if lock_p > 0.55:
            tag = f"{det['label']}  {det['conf_str']}"
            bbox = draw.textbbox((0, 0), tag, font=font_md)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            ty = max(76, sy1 - th - 14) if sy1 > 110 else min(HEIGHT - 110, sy2 + 6)
            tx = max(24, min(WIDTH - tw - 44, sx1))
            draw.rounded_rectangle([tx, ty, tx + tw + 18, ty + th + 12], radius=4, fill=(r, g, b, 235))
            draw.text((tx + 9, ty + 5), tag, font=font_md, fill=(255, 255, 255, 255))

    # Minimal editorial telemetry header & footer bar
    draw.rounded_rectangle([24, 22, WIDTH - 24, 68], radius=6, fill=(32, 42, 39, 215), outline=(229, 229, 223, 85), width=1)
    draw.ellipse([40, 39, 52, 51], fill=(217, 164, 65, 255))
    draw.text((62, 34), f"CIVICLENS AI  |  {scene['header']}", font=font_sm, fill=(246, 245, 240, 255))
    right_badge = scene["status_right"]
    rb_box = draw.textbbox((0, 0), right_badge, font=font_sm)
    draw.text((WIDTH - 42 - (rb_box[2] - rb_box[0]), 34), right_badge, font=font_sm, fill=(217, 164, 65, 255))

    draw.rounded_rectangle([24, HEIGHT - 74, WIDTH - 24, HEIGHT - 22], radius=6, fill=(32, 42, 39, 215), outline=(229, 229, 223, 85), width=1)
    draw.text((40, HEIGHT - 59), scene["footer_title"], font=font_lg, fill=(255, 255, 255, 255))
    f_sub = scene["footer_meta"]
    fs_box = draw.textbbox((0, 0), f_sub, font=font_sm)
    draw.text((WIDTH - 40 - (fs_box[2] - fs_box[0]), HEIGHT - 56), f_sub, font=font_sm, fill=(229, 229, 223, 240))

    combined = Image.alpha_composite(canvas, overlay).convert("RGB")
    return combined


def main() -> None:
    pred = CivicLensPredictor()

    img_dir = PROJECT_ROOT / "frontend" / "public" / "images"
    out_dir = PROJECT_ROOT / "frontend" / "public" / "videos"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / "civiclens-hero-reel.mp4"

    # Compute genuine detections from our trained models
    p1 = img_dir / "hero-civic-damage.jpg"
    r1 = pred.predict(p1, tasks=["pothole"])
    dets1 = [
        {
            "label": "Pothole (D40)" if d["class_name"] == "D40" else d["class_name"],
            "conf_str": f"{d['confidence'] * 100:.1f}%",
            "bbox_xyxy": d["bbox_xyxy"],
            "rgb": (83, 102, 90),
        }
        for d in r1.get("detections", [])[:2]
    ]

    p2 = img_dir / "cat-garbage.jpg"
    r2 = pred.predict(p2, tasks=["garbage"])
    dets2 = [
        {
            "label": d["class_name"].replace("_", " ").title(),
            "conf_str": f"{d['confidence'] * 100:.1f}%",
            "bbox_xyxy": d["bbox_xyxy"],
            "rgb": (194, 138, 50),
        }
        for d in r2.get("detections", [])[:3]
    ]

    p3 = img_dir / "cat-road-damage.jpg"
    r3 = pred.predict(p3, tasks=["water_leakage"])
    dets3 = [
        {
            "label": "Surface Water Pooling",
            "conf_str": f"{d['confidence'] * 100:.1f}%",
            "bbox_xyxy": d["bbox_xyxy"],
            "rgb": (71, 123, 92),
        }
        for d in r3.get("detections", [])[:2]
    ]

    scenes = [
        {
            "path": p1,
            "detections": dets1,
            "zoom_start": 1.0,
            "zoom_end": 1.07,
            "pan_x_start": 0.45,
            "pan_x_end": 0.55,
            "pan_y_start": 0.55,
            "pan_y_end": 0.45,
            "header": "VISION TASK: ROAD DAMAGE",
            "status_right": "MODEL: POTHOLE YOLOv11n",
            "footer_title": "Structural Pothole & Surface Deterioration",
            "footer_meta": f"{len(dets1)} Verified Detection(s)  ·  Priority Triage",
        },
        {
            "path": p2,
            "detections": dets2,
            "zoom_start": 1.02,
            "zoom_end": 1.08,
            "pan_x_start": 0.35,
            "pan_x_end": 0.65,
            "pan_y_start": 0.50,
            "pan_y_end": 0.55,
            "header": "VISION TASK: SOLID WASTE",
            "status_right": "MODEL: GARBAGE YOLOv11n",
            "footer_title": "Overflowing Waste & Roadside Litter",
            "footer_meta": f"{len(dets2)} Verified Detection(s)  ·  Sanitation Dispatch",
        },
        {
            "path": p3,
            "detections": dets3,
            "zoom_start": 1.0,
            "zoom_end": 1.06,
            "pan_x_start": 0.50,
            "pan_x_end": 0.46,
            "pan_y_start": 0.48,
            "pan_y_end": 0.52,
            "header": "VISION TASK: WATER LEAKAGE",
            "status_right": "MODEL: WATER LEAKAGE YOLOv11n",
            "footer_title": "Standing Water & Drainage Hazard",
            "footer_meta": f"{len(dets3)} Verified Detection(s)  ·  Ward Escalation",
        },
    ]

    font_sm = load_font(18, bold=True)
    font_md = load_font(20, bold=True)
    font_lg = load_font(22, bold=True)

    loaded_imgs = [Image.open(s["path"]).convert("RGB") for s in scenes]
    scene_frames = int(round(SCENE_SECONDS * FPS))
    fade_frames = int(round(FADE_SECONDS * FPS))

    all_frames: list[np.ndarray] = []
    # Pre-render each scene's main frames
    rendered_scenes: list[list[Image.Image]] = []
    for idx, scene in enumerate(scenes):
        frames = [
            render_scene_frame(loaded_imgs[idx], scene, f / max(1, scene_frames - 1), font_sm, font_md, font_lg)
            for f in range(scene_frames)
        ]
        rendered_scenes.append(frames)

    # Assemble seamless looping reel with cross-dissolves (including last -> first!)
    num_scenes = len(rendered_scenes)
    for idx in range(num_scenes):
        curr = rendered_scenes[idx]
        nxt = rendered_scenes[(idx + 1) % num_scenes]
        body_end = scene_frames - fade_frames
        for f in range(body_end):
            all_frames.append(np.asarray(curr[f], dtype=np.uint8))
        for f in range(fade_frames):
            alpha = ease_in_out((f + 1) / (fade_frames + 1))
            blended = Image.blend(curr[body_end + f], nxt[f], alpha)
            all_frames.append(np.asarray(blended, dtype=np.uint8))

    writer = imageio_ffmpeg.write_frames(
        str(out_mp4),
        size=(WIDTH, HEIGHT),
        fps=FPS,
        codec="libx264",
        pix_fmt_in="rgb24",
        pix_fmt_out="yuv420p",
        output_params=["-movflags", "+faststart", "-crf", "22", "-preset", "medium"],
    )
    writer.send(None)
    for frame in all_frames:
        writer.send(frame)
    writer.close()

    print(f"Generated {out_mp4} ({len(all_frames)} frames, {out_mp4.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
