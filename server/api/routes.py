from fastapi import APIRouter
import os
import json
from dotenv import load_dotenv
from core.workers.video_worker import process_stream, process_stream_worker
from utils.redis_init import redis_client

load_dotenv()

router = APIRouter(prefix="/video")

v_source = str = os.getenv("VIDEO_SOURCE", "0")


@router.post("/start")
def start_tracking(source=v_source):
    # Accept numeric source param from querystring as well
    if isinstance(source, str) and source.isdigit():
        source = int(source)

    try:
        # Start the video processing
        task = process_stream.delay(source)
        return {
            "status": "success",
            "task_id": task.id,
            "message": "Video tracking started... please wait..",
        }
    except Exception as e:
        # fallback: direct run for local quick test
        try:
            process_stream_worker(source)
            return {
                "status": "success",
                "task_id": None,
                "message": "Video tracking started in-process.",
            }
        except Exception as inner:
            return {"status": "error", "message": f"{e}; {inner}"}


@router.get("/count")
def get_count():
    count = redis_client.get("total_count")
    return {"total_unique_people": int(count) if count else 0}


@router.get("/active")
def get_active_ids():
    ids = redis_client.get("active_ids")
    if not ids:
        return {"active_ids": []}

    try:
        return {"active_ids": json.loads(ids.decode())}
    except Exception:
        return {"active_ids": []}
