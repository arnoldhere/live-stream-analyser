import cv2

# Modern color palette (BGR format)
COLORS = {
    "PRIMARY": (51, 204, 255),  # Cyan - Primary accent
    "SECONDARY": (255, 102, 51),  # Orange - Secondary accent
    "SUCCESS": (0, 200, 100),  # Green - Positive/Success
    "WARNING": (0, 165, 255),  # Orange-Red - Warning
    "DANGER": (0, 0, 255),  # Red - Danger/Critical
    "INFO": (255, 204, 0),  # Blue - Info
    "TEXT_LIGHT": (255, 255, 255),  # White - Light text
    "TEXT_DARK": (20, 20, 20),  # Near-black - Dark text
    "BORDER": (100, 180, 255),  # Light orange - Border/outline
}


def draw_door_line(frame, line_x):
    """Draw entry/exit door reference line with enhanced visual styling."""
    height, width, _ = frame.shape

    # Draw main line with glow effect
    cv2.line(frame, (line_x, 0), (line_x, height), COLORS["DANGER"], 3)
    cv2.line(frame, (line_x - 2, 0), (line_x - 2, height), COLORS["PRIMARY"], 1)
    cv2.line(frame, (line_x + 2, 0), (line_x + 2, height), COLORS["PRIMARY"], 1)

    # Draw label with background for better readability
    label = "DOOR LINE"
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.7
    thickness = 2

    text_size = cv2.getTextSize(label, font, font_scale, thickness)[0]
    x_pos = line_x + 15
    y_pos = 50

    # Background rectangle
    padding = 5
    cv2.rectangle(
        frame,
        (x_pos - padding, y_pos - text_size[1] - padding),
        (x_pos + text_size[0] + padding, y_pos + padding),
        COLORS["SECONDARY"],
        -1,
    )

    # Text
    cv2.putText(
        frame, label, (x_pos, y_pos), font, font_scale, COLORS["TEXT_LIGHT"], thickness
    )

    return frame


def draw_tracks(frame, tracks, total_count, events):
    for t in tracks:
        x1, y1, x2, y2 = map(int, t["bbox"])
        track_id = t["id"]

        state = events.get(track_id, "normal")

        # Color logic
        if state == "entry":
            color = (0, 255, 0)  # green
        elif state == "exit":
            color = (0, 0, 255)  # red
        else:
            color = (0, 255, 255)  # yellow

        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

        cv2.putText(
            frame,
            f"ID:{track_id} {state}",
            (x1, y1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            2,
        )

    return frame
