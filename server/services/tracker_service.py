class TrackingService:
    def extract_tracks(self, results):
        """
        Extract tracking IDs + bounding boxes
        """
        tracks = []

        if results[0].boxes.id is None:
            return tracks

        boxes = results[0].boxes.xyxy
        ids = results[0].boxes.id
        confs = results[0].boxes.conf

        for box, track_id, conf in zip(boxes, ids, confs):
            tracks.append(
                {
                    "id": int(track_id.item()),
                    "bbox": box.tolist(),
                    "confidence": float(conf.item()),
                }
            )

        return tracks
