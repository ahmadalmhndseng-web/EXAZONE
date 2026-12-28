"""Timeline layers that are whole scenes, and the module that draws each type."""
from . import brand_scenes, collage_scenes, pop_scenes, world

TYPES = {"collage": collage_scenes, "motion": brand_scenes, "pop": pop_scenes, "world": world}


def of(layer):
    """The module that draws a scene, or None for a layer that is no scene."""
    return TYPES.get(layer["type"])
