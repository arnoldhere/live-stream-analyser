from celery import Celery
from dotenv import load_dotenv
import os
import logging
from database.models import EmployeeDetection
from database.config import SessionLocal

load_dotenv()

BROKER = os.getenv("CELERY_BROKER")
BACKEND = os.getenv("CELERY_BACKEND")
celery_app = Celery("Employee_Tracker", broker=BROKER, backend=BACKEND)

celery_app.conf.task_routes = {
    "core.celery_app.record_new_emp_task": {"queue": "employee_tracker_queue"}
}


# ==============
# v1 method for inital recording and detection
# ==============

# @celery_app.task
# def record_new_emp_task(track_id: int, source: str):
#     """
#     This function runs in the background. It takes the newly detected ID
#     and saves it to the SQLite database without pausing the video feed.
#     """
#     db = SessionLocal()
#     try:
#         new_record = EmployeeDetection(yolo_track_id=track_id, source=source)
#         db.add(new_record)
#         db.commit()
#         logging.info(f"Successfully recorded the ID # {track_id} to database...")
#     except Exception as e:
#         db.rollback()
#         logging.error(f"Failed to record ID {track_id} : {e}")
#     finally:
#         db.close()
