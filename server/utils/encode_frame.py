import cv2
import base64


def encode_frame(frame):
    # convert the opencv frame to string
    frame = cv2.resize(frame, (640, 480))  # Resize for performance
    _, buffer = cv2.imencode(".jpg", frame)
    jpg_as_txt = base64.b64encode(buffer).decode("utf-8")
    return jpg_as_txt
