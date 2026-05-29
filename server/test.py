import cv2
from services.video_service import VideoService
from services.counter_service import CounterService
from services.tracker_service import TrackingService
from services.entry_exit_line import EntryExitLineService
from utils.draw_utils import draw_tracks, draw_door_line
from utils.yolo_model import YOLOModel


def run():
    """
    start the streaming and tracking process and display the results
    """
    # video_service = VideoService("rtsp://192.168.1.204:8554/stream")
    video_service = VideoService(0)
    tracker_service = TrackingService()
    counter_service = CounterService()
    yolo_model = YOLOModel(model_path="yolo26n.pt")
    entry_exit = EntryExitLineService(250)

    while True:
        frame = video_service.get_frame()
        if frame is None:
            break

        # Run YOLO detection and tracking
        results = yolo_model.track(frame)
        tracks = tracker_service.extract_tracks(results)

        # Update counts
        counter_service.update(tracks)

        # Draw tracking results on the frame
        draw_tracks(frame, tracks, counter_service.total_count())
        draw_door_line(frame, entry_exit.line_x)

        # Display the frame
        cv2.imshow("Employee Tracker", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    video_service.release()


run()
