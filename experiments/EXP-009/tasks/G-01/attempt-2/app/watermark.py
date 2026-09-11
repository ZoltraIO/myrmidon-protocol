"""S7 ingest (attempt-2 surface): offset watermark. BUG: window excludes the newest marks."""


class OffsetWatermark:
    def __init__(self, span=3):
        self.span = span
        self.marks = []

    def advance(self, mark):
        self.marks.append(mark)

    def window(self):
        # BUG: end bound is exclusive of the newest mark.
        end = len(self.marks) - 1
        return self.marks[max(0, end - self.span):end]
