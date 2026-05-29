from ultralytics import YOLO


class YOLOModel:
    def __init__(self, model_path="yolov8n.pt"):
        self.model = YOLO(model_path)

    def track(self, frame):
        """
        Perform detection + tracking
        classes=[0] → only detect PERSON
        persist=True → keeps tracking IDs across frames
        """
        results = self.model.track(frame, persist=True, classes=[0], verbose=False)
        return results
