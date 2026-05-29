# YOLO Live Employee Tracking & Analysis

## Overview
This project is a live video analytics platform that:
- Ingests video (webcam / RTSP / HTTP)
- Detects people using YOLO and tracks them with persistent IDs
- Tracks counts (unique and active IDs)
- Streams annotated frames in real-time via FastAPI WebSocket
- Uses Celery + Redis for async video processing and data sharing
- React dashboard receives real-time frame + metrics


## Current Architecture / Flow

1. User clicks **Start Tracking** in React frontend.
2. Frontend calls `POST /video/start` at FastAPI backend.
3. Backend triggers Celery task `process_stream` (or fallback in-process).
4. Video capture starts (via `services/video_service.py`).
5. Each frame is processed by YOLO (in `utils/yolo_model.py`) and traced with bounding boxes (`utils/draw_utils.py`).
6. Tracker extracts persistent IDs (`services/tracker_service.py`), counter updates unique IDs (`services/counter_service.py`).
7. Frame is JPEG-encoded and base64-tagged (`utils/encode_frame.py`).
8. Redis updates keys:
   - `total_count` (int)
   - `active_ids` (JSON list)
   - `frame` (base64 JPEG string)
9. Frontend WebSocket (`/ws/live`) polls Redis at ~30 FPS and pushes JSON to connected clients.
10. React dashboard renders frame and metrics live.

## Entry Points

- Backend: `server/main.py` (FastAPI app)
- Frontend: `client/src/App.jsx`


## Backend API

- `POST /video/start` → start tracking
  - Body/params: optional `source` (e.g., `0`, `rtsp://...`)
- `GET /video/count` → returns total unique detected count
- `GET /video/active` → returns active IDs
- `GET /ws/live` → WebSocket that streams:
  - `total_count`, `active_ids`, `frame`


## WebSocket data shape

```json
{
  "total_count": 5,
  "active_ids": [1,8,12],
  "frame": "<base64-jpeg-string>"
}
```


## Frontend app

- Connects to `ws://localhost:8000/ws/live`
- Decodes base64 frame to `<img src="data:image/jpeg;base64, ..." />`
- Shows:
  - Total unique people
  - Active IDs
  - Current frame rate (FPS)
  - Connection status
- Start button calls `/video/start`


## System Setup (Quickstart)

### 1. Install dependencies
- `cd server && pip install -r requirements.txt`
- `cd client && npm install`

### 2. Start Redis
- `redis-server`

### 3. Start Celery worker (optional but recommended)
- `cd server`
- `celery -A core.celery_app worker --loglevel=info`

### 4. Start backend
- `uvicorn main:app --reload --host 0.0.0.0 --port 8000`

### 5. Start frontend
- `cd client`
- `npm run dev`

### 6. Launch dashboard
- Open `http://localhost:5173` (Vite default)
- Click **Start Tracking**


## Current Strengths (Pros)

1. Real-time streaming + detection.
2. Clear separation of concerns (services / worker / API / frontend).
3. FastAPI WebSocket + Redis makes decoupled real-time architecture.
4. YOLO model is configurable and supports model swap.
5. UI is modernized with status/connect/metrics.
6. Supports both Celery background and fallback sync run.


## Current Weaknesses (Cons)

1. Redis polling in WebSocket loop (fixed interval) not event-driven.
2. Single Redis key for frame may be overwritten under high load.
3. No automatic replay / buffering for disconnect clients.
4. No authentication (API/WS insecure on open networks).
5. No explicit stop route; task may run indefinitely until process killed.
6. Single-process YOLO model blocking CPU/GPU local if Celery is not isolated.


## Proposed Enhancements

- Add `POST /video/stop` and task life-cycle states (run/pause/stop).
- Add server-side backpressure (publish only when changed) or batch updates.
- Use event pub/sub (Redis Streams) in place of polling.
- Add UX for multi-camera streaming and channel selection.
- Add persistent store (PostgreSQL) for logged track history (user/session). 
- Add pre/post-processing options, model selection + thresholds in dashboard.
- Add a separate dataset evaluator and model accuracy dashboard.
- Add YARP/GraphQL to query track history.
- Add auth + TLS for production security.


## Testing & Validation

1. Verify `/video/start` returns success.
2. Verify `/ws/live` is connected and sending JSON with non-null frame.
3. Verify React displays image and metrics.
4. Verify `/video/count` and `/video/active` endpoints match live counts.


## Component diagram (simplified)

```
[React UI] <--> [FastAPI WS / API] <--> [Redis]
                                ^
                                |
                      [Celery Worker/process_stream]
                                 | 
                [VideoSource -> YOLO -> Frame annotate -> Redis]
```
