"""Sources: where the media comes from. Add new ones to SOURCES so the command line can use them."""
from sources.pinterest import PinterestSource

SOURCES = {
    "pinterest": PinterestSource(),
}
