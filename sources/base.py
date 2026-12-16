"""
sources/base.py - what every Source must look like.

A Source finds media by keyword and returns them as rows for pins.csv.
To add a new site (Pexels, Instagram...), make a new file in sources/,
write a class that inherits from Source, and fill in fetch().
"""
from abc import ABC, abstractmethod


class Source(ABC):
    # ABC = "abstract base class": you can't use Source directly, only classes built on it.
    name = "source"

    @abstractmethod
    def fetch(self, keyword, limit, media_type):
        """
        Search for `keyword` and return at most `limit` results.
        media_type is "videos" or "all-pins".
        Must return a list of dicts whose keys are the column names in storage.COLUMNS.
        """
