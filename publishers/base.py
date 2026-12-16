"""
publishers/base.py - what every Publisher must look like.

A Publisher takes a finished video and gets it onto one platform: by posting it
through an API, or (for now) by preparing the file and caption for a manual upload.
Each Publisher has its own status column in pins.csv: "<name>_status".
"""
import re
from abc import ABC, abstractmethod


class Publisher(ABC):
    name = "publisher"

    @property
    def status_column(self):
        # @property lets you write publisher.status_column without ()
        return f"{self.name}_status"

    def is_done(self, row):
        """True if this pin needs nothing more on this platform. Subclasses can make this stricter."""
        return row.get(self.status_column) == "posted"

    @abstractmethod
    def publish(self, video_path, row):
        """Publish (or prepare) `video_path` for this platform. Return the new status, e.g. "ready"."""


def clean_caption(text, max_length):
    """Remove the original poster's links, emails, phone numbers and @handles, then cut to max_length."""
    text = re.sub(r"https?://\S+|www\.\S+", "", text)    # links
    text = re.sub(r"\S+@\S+\.\S+", "", text)             # emails
    text = re.sub(r"@\w+", "", text)                     # @handles
    text = re.sub(r"\+?\d[\d\s().-]{7,}\d", "", text)    # phone numbers
    text = re.sub(r"[ \t]+", " ", text)                  # repeated spaces
    text = re.sub(r"\n{3,}", "\n\n", text).strip()       # too many empty lines
    return text[:max_length]
