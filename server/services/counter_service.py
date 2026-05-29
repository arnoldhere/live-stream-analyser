class CounterService:
    def __init__(self):
        # Stores unique IDs
        self.unique_ids = set()

    def update(self, tracks):
        # add new unique ids to the storage
        new_ids = []

        for t in tracks:
            track_id = t["id"]

            if track_id not in self.unique_ids:
                self.unique_ids.add(track_id)
                new_ids.append(track_id)

        return new_ids

    def total_count(self):
        return len(self.unique_ids)
