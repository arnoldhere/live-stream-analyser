import json
from core.celery_app import celery_app
from utils.yolo_model import YOLOModel
from services.video_service import VideoService
from services.tracker_service import TrackingService
from services.counter_service import CounterService
from dotenv import load_dotenv
from utils.redis_init import redis_client
from utils.encode_frame import encode_frame
from utils.draw_utils import draw_tracks

load_dotenv()

# ========
# init yolomodel
# ========
model = YOLOModel(model_path="yolo26n.pt")


def process_stream_worker(source=0):
    video = VideoService(source)
    tracker = TrackingService()
    counter = CounterService()

    while True:
        frame = video.get_frame()
        if frame is None:
            print("No frame received, retrying...")
            continue

        # track the objects using yolo
        res = model.track(frame)
        tracks = tracker.extract_tracks(res)

        # manage unique ids
        counter.update(tracks)

        # compute active ids in current frame
        active_ids = [t["id"] for t in tracks]

        # Draw bounding boxes and overlays
        frame = draw_tracks(frame, tracks, counter.total_count())

        # encode the frame
        encoded_frame = encode_frame(frame)

        # store data to redis
        redis_client.set("total_count", counter.total_count())
        redis_client.set("active_ids", json.dumps(active_ids))
        redis_client.set("frame", encoded_frame)

    video.release()


@celery_app.task(bind=True)
def process_stream(self, source=0):
    return process_stream_worker(source)
