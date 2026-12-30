"""Fast OpenCV face-center tracker for smooth live-preview & export webcam centering."""
from __future__ import annotations

import pathlib
from typing import Any

from .library import load_project, save_project
from .logging_util import get_logger

log = get_logger("face_track")


def track_webcam_face(clip_id: str, sample_fps: float = 2.0) -> dict[str, Any]:
    """Sample the paired webcam video, detect face centers, smooth the trajectory, and save to .project.json."""
    try:
        import cv2  # type: ignore
    except ImportError as exc:
        raise RuntimeError("opencv-python-headless is not installed in .venv.") from exc

    clip, project = load_project(clip_id)
    wc_path = clip.get("webcam_path")
    if not wc_path or not pathlib.Path(wc_path).is_file():
        raise RuntimeError("This clip has no paired webcam video to track.")

    cascade_path = str(pathlib.Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
    detector = cv2.CascadeClassifier(cascade_path)
    if detector.empty():
        raise RuntimeError("OpenCV Haar face cascade could not be loaded.")

    cap = cv2.VideoCapture(wc_path)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open webcam video: {wc_path}")

    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        step = max(1, int(round(fps / sample_fps)))
        raw_points: list[dict[str, float]] = []
        last_cx, last_cy = 0.5, 0.42
        detected_count = 0

        frame_idx = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            if frame_idx % step == 0:
                h, w = frame.shape[:2]
                # Downscale for ultra-fast detection (~5ms/frame)
                scale = 320.0 / max(1, w)
                small = cv2.resize(frame, (320, max(1, int(h * scale))))
                gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
                faces = detector.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=4, minSize=(28, 28))
                if len(faces) > 0:
                    fx, fy, fw, fh = max(faces, key=lambda b: b[2] * b[3])
                    cx = (fx + fw / 2.0) / small.shape[1]
                    cy = (fy + fh / 2.0) / small.shape[0]
                    if detected_count == 0:
                        last_cx, last_cy = cx, cy
                    else:
                        # Deadzone + gentle gimbal smoothing so tiny movements never jump
                        if abs(cx - last_cx) > 0.035:
                            last_cx = last_cx + 0.14 * (cx - last_cx)
                        if abs(cy - last_cy) > 0.035:
                            last_cy = last_cy + 0.14 * (cy - last_cy)
                    detected_count += 1
                raw_points.append({
                    "t": round(frame_idx / fps, 3),
                    "cx": round(max(0.15, min(0.85, last_cx)), 4),
                    "cy": round(max(0.15, min(0.85, last_cy)), 4),
                })
            frame_idx += 1
            if total_frames > 0 and frame_idx > total_frames + 30:
                break
    finally:
        cap.release()

    if not raw_points:
        raw_points = [{"t": 0.0, "cx": 0.5, "cy": 0.42}]

    avg_cx = round(sum(p["cx"] for p in raw_points) / len(raw_points), 4)
    avg_cy = round(sum(p["cy"] for p in raw_points) / len(raw_points), 4)

    project.setdefault("webcam", {})
    project["webcam"]["face_center"] = True
    project["webcam"]["face_cx"] = avg_cx
    project["webcam"]["face_cy"] = avg_cy
    project["webcam"]["face_track"] = raw_points
    save_project(clip_id, project)
    log.info("Face tracked %s: %d detections across %d samples (avg %.2f, %.2f)", clip_id, detected_count, len(raw_points), avg_cx, avg_cy)
    return {"clip_id": clip_id, "detections": detected_count, "samples": len(raw_points), "cx": avg_cx, "cy": avg_cy}
