import cv2


class VideoService:
    def __init__(self, source="rtsp://192.168.1.204:8554/stream"):
        """
        Supports:
        - Webcam (0 or '0')
        - RTSP streams
        - HTTP streams
        """
        if isinstance(source, str) and source.isdigit():
            source = int(source)

        self.cap = cv2.VideoCapture(source)

        if not self.cap.isOpened():
            raise Exception(f"Cannot open video source: {source}")

    def get_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            return None
        return frame

    def release(self):
        self.cap.release()
        cv2.destroyAllWindows()
