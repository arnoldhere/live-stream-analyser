class EntryExitLineService:
    def __init__(self, line_pos=150, cooldown_frames=10):
        self.line_x = line_pos  # X-coordinate of virtual counting line

        self.track_history = {}  # Stores last known centroid for each track_id
        self.track_last_state = (
            {}
        )  # Stores last known state (entry/exit/unknown) for each track_id
        self.cooldown = {}  # Prevents multiple counts for same object

        self.in_count = 0  # Total entries (left → right crossing)
        self.out_count = 0  # Total exits (right → left crossing)

        self.cooldown_frames = (
            cooldown_frames  # Number of frames to ignore after counting
        )

    def get_centroid(self, bbox):
        x1, y1, x2, y2 = bbox  # Bounding box coordinates
        return int((x1 + x2) / 2), int((y1 + y2) / 2)
        # Returns center point of the object → used to track movement across line

    def detect_entry_exit(self, tracks):
        events = {}  # Stores event result per track_id

        for t in tracks:
            track_id = t["id"]  # Unique ID for each tracked object
            cx, cy = self.get_centroid(t["bbox"])  # Current position of object

            prev = self.track_history.get(track_id, None)
            # Get previous position of same object (if exists)

            # =========================
            # INITIALIZATION STEP
            # =========================
            if prev is None:
                # First time seeing this object → no movement yet
                self.track_history[track_id] = (cx, cy)
                self.track_last_state[track_id] = "unknown"
                continue  # Skip detection until we have movement

            prev_cx, _ = prev  # Only care about X movement (horizontal line crossing)

            # =========================
            # COOLDOWN LOGIC
            # =========================
            if self.cooldown.get(track_id, 0) > 0:
                # If object was just counted, ignore for few frames
                self.cooldown[track_id] -= 1
                self.track_history[track_id] = (cx, cy)
                continue

            # =========================
            # ENTRY CONDITION
            # =========================
            if prev_cx < self.line_x and cx >= self.line_x:
                # Object moved from LEFT → RIGHT across line
                self.in_count += 1
                events[track_id] = "entry"
                self.cooldown[track_id] = self.cooldown_frames
                # cooldown Prevent multiple counts due to jitter near line

            # =========================
            # EXIT CONDITION
            # =========================
            elif prev_cx > self.line_x and cx <= self.line_x:
                # Object moved from RIGHT → LEFT across line
                self.out_count += 1
                events[track_id] = "exit"
                self.cooldown[track_id] = self.cooldown_frames

            else:
                # No crossing → normal movement
                events[track_id] = "normal"

            # Update last known position for next frame comparison
            self.track_history[track_id] = (cx, cy)

        return events

    def get_counts(self):
        # Returns total counts
        return {"entry": self.in_count, "exit": self.out_count}
