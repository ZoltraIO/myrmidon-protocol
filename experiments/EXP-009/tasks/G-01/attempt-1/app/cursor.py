"""S7 ingest: page cursor. BUG: serves the OLDEST records instead of the newest page."""


class PageCursor:
    def __init__(self, page=2):
        self.page = page
        self.entries = []

    def record(self, item):
        self.entries.append(item)

    def latest_page(self):
        # BUG: returns the first `page` entries instead of the last.
        return self.entries[: self.page]
