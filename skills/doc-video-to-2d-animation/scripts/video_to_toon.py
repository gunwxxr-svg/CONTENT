#!/usr/bin/env python3
"""Real video -> flat 2D cartoon look.

python3 video_to_toon.py in.mp4 out.mp4 [--style flat|ink|pastel] [--levels 6] [--width 960] [--edge 1.0]
Audio is kept. Runs offline (OpenCV + ffmpeg). Flat colour + ink outlines, no AI needed.
"""
import argparse, subprocess, json, numpy as np, cv2

def toon(fr, style, levels, edge):
    sm = fr
    for _ in range(3):
        sm = cv2.bilateralFilter(sm, 7, 38, 6)
    hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV).astype(np.float32)
    step = 255.0 / levels
    hsv[..., 2] = np.floor(hsv[..., 2] / step) * step + step / 2
    hsv[..., 1] = np.clip(hsv[..., 1] * (1.25 if style != "pastel" else 0.8), 0, 255)
    if style == "pastel":
        hsv[..., 2] = np.clip(hsv[..., 2] * 0.85 + 38, 0, 255)
    flat = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)
    g = cv2.medianBlur(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), 5)
    c = 9 if style == "ink" else 6
    e = cv2.adaptiveThreshold(g, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 9, c)
    if edge > 1.2: e = cv2.erode(e, np.ones((2, 2), np.uint8))
    e = cv2.cvtColor(e, cv2.COLOR_GRAY2BGR)
    return cv2.bitwise_and(flat, e) if edge > 0 else flat

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--style", default="flat", choices=["flat", "ink", "pastel"])
    ap.add_argument("--levels", type=int, default=6)
    ap.add_argument("--width", type=int, default=0, help="downscale to this width first (faster); 0 = keep")
    ap.add_argument("--edge", type=float, default=1.0, help="0 = no outlines")
    a = ap.parse_args()
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", a.src]))["streams"][0]
    w, h = info["width"], info["height"]; n, dn = info["r_frame_rate"].split("/"); fps = float(n) / float(dn)
    if a.width and a.width < w: h, w = int(h * a.width / w) // 2 * 2, a.width
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.src, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
        "-i", a.src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest", "-movflags", "+faststart", a.dst], stdin=subprocess.PIPE)
    size = w * h * 3
    while True:
        buf = rd.stdout.read(size)
        if len(buf) < size: break
        wr.stdin.write(toon(np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy(), a.style, a.levels, a.edge).tobytes())
    wr.stdin.close(); wr.wait(); print(a.dst)

if __name__ == "__main__": main()
