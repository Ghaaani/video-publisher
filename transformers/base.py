"""
transformers/base.py - what every Transformer must look like.

A Transformer takes a downloaded file and makes a new video from it
(swap the sound, add a voiceover, add text...). To add one, make a new file
in transformers/, inherit from Transformer, and fill in apply().
"""
from abc import ABC, abstractmethod


class Transformer(ABC):
    name = "transformer"

    @abstractmethod
    def apply(self, input_path, output_path, row):
        """
        Read `input_path` (a video or a photo), write the finished video to `output_path`.
        `row` is the pin's CSV row, for transformers that need the caption, media_type, etc.
        """
