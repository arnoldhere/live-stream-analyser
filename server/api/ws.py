import asyncio
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from utils.redis_init import redis_client
from utils.yolo_model import YOLOModel
from utils.draw_utils import draw_tracks, draw_door_line
from services.tracker_service import TrackingService
from services.counter_service import CounterService
from services.entry_exit_line import EntryExitLineService
from ws.manager import manager
import base64
import numpy as np
import cv2

router = APIRouter(prefix="/ws")

model = YOLOModel(model_path="yolo26n.pt")
tracker = TrackingService()
counter = CounterService()
entry_exit = EntryExitLineService()


# using integrate webcam/camera
@router.websocket("/start-stream")
async def ws_start_stream(ws: WebSocket):
    await ws.accept()

    try:
        while True:
            data = await ws.receive_json()
            frame_data = data.get("frame")

            if not frame_data:
                continue

            # =========================
            # Decode frame safely
            # =========================
            try:
                img_bytes = base64.b64decode(frame_data)
            except Exception:
                continue

            np_arr = np.frombuffer(img_bytes, np.uint8)
            frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

            if frame is None:
                continue

            # =========================
            #  Resize (performance)
            # =========================
            frame = cv2.resize(frame, (640, 480))

            # =========================
            # YOLO (non-blocking)
            # =========================
            res = await asyncio.to_thread(model.track, frame)

            tracks = tracker.extract_tracks(res)
            counter.update(tracks)

            # =========================
            #  door entry exit
            # =========================
            events = entry_exit.detect_entry_exit(tracks)
            counts = entry_exit.get_counts()

            # =========================
            #  Draw overlays
            # =========================
            frame = draw_tracks(frame, tracks, counter.total_count(), events)
            frame = draw_door_line(frame, entry_exit.line_x)

            # =========================
            #  Encode frame
            # =========================
            _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 70])

            encoded = base64.b64encode(buffer).decode("utf-8")
            # print("total count", counter.total_count())
            # =========================
            #  Send response
            # =========================
            await ws.send_json(
                {
                    "frame": encoded,
                    "total_count": counter.total_count(),
                    "active_ids": [t["id"] for t in tracks],
                    "entry_count": counts["entry"],
                    "exit_count": counts["exit"],
                }
            )

            # =========================
            # Prevent overload
            # =========================
            await asyncio.sleep(0.01)

    except WebSocketDisconnect:
        print("Client disconnected")


@router.websocket("/rtsp-stream")
async def ws_rtsp_stream(ws: WebSocket):
    await ws.accept()

    cap = None

    try:
        # =========================
        # Receive RTSP URL ONCE
        # =========================
        data = await ws.receive_json()
        rtsp_url = data.get("rtsp_url")

        if not rtsp_url:
            await ws.close()
            return

        print(f"RTSP Connected: {rtsp_url}")

        # =========================
        # Open RTSP Stream
        # =========================
        cap = cv2.VideoCapture(rtsp_url)

        if not cap.isOpened():
            print("Failed to open RTSP stream")
            await ws.close()
            return

        # =========================
        # Stream loop
        # =========================
        while True:
            ret, frame = cap.read()

            if not ret or frame is None:
                await asyncio.sleep(0.1)
                continue

            # Resize for performance
            frame = cv2.resize(frame, (640, 480))

            # =========================
            # YOLO model (non-blocking)
            # =========================
            # res = model.track(frame)
            res = await asyncio.to_thread(model.track, frame)

            tracks = tracker.extract_tracks(res)
            counter.update(tracks)
            # =========================
            #  door entry exit
            # =========================
            events = entry_exit.detect_entry_exit(tracks)
            counts = entry_exit.get_counts()

            # =========================
            #  Draw overlays
            # =========================
            frame = draw_tracks(frame, tracks, counter.total_count(), events)
            frame = draw_door_line(frame, entry_exit.line_x)
            # Encode frame
            _, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
            encoded = base64.b64encode(buffer).decode("utf-8")

            # Send to frontend
            await ws.send_json(
                {
                    "frame": encoded,
                    "total_count": counter.total_count(),
                    "active_ids": [t["id"] for t in tracks],
                    "entry_count": counts["entry"],
                    "exit_count": counts["exit"],
                }
            )

            # Control FPS (IMPORTANT)
            await asyncio.sleep(0.01)

    except WebSocketDisconnect:
        print("RTSP client disconnected")

    except Exception as e:
        print(f"RTSP Error: {e}")

    finally:
        if cap:
            cap.release()


@router.websocket("/live-from-backend")
async def ws_live(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            count = redis_client.get("total_count")
            ids = redis_client.get("active_ids")
            frame = redis_client.get("frame")
            # 1. Safely handle the frame string
            if frame:
                frame_str = frame.decode("utf-8") if isinstance(frame, bytes) else frame
            else:
                await asyncio.sleep(0.1)
                continue
            # if isinstance(frame, bytes):
            #     frame_str = frame.decode("utf-8")
            # elif isinstance(frame, str):
            #     frame_str = frame
            # else:
            #     frame_str = None

            # 2. Safely handle the active IDs
            if isinstance(ids, bytes):
                ids_str = ids.decode("utf-8")
            else:
                ids_str = ids

            active_ids = []
            if ids_str:
                try:
                    active_ids = json.loads(ids_str)
                except Exception:
                    active_ids = []

            # 3. Build the payload without double-decoding
            data = {
                "total_count": int(count) if count else 0,
                "active_ids": active_ids,
                "frame": frame_str,
            }

            await ws.send_json(data)
            await asyncio.sleep(0.05)  # ~20 FPS (stable)

    except WebSocketDisconnect:
        manager.disconnect(ws)
    except Exception as e:
        print(f"WebSocket Error: {e}")
        manager.disconnect(ws)
