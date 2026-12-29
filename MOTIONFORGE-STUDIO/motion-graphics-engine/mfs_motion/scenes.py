"""Timeline layers that are whole scenes, and the module that draws each type."""
from . import app3d, brand_scenes, collage_scenes, dot, halftone, journey, magazine, poem, pop_scenes, world

TYPES = {"collage": collage_scenes, "motion": brand_scenes, "pop": pop_scenes, "world": world, "halftone": halftone, "dot": dot, "app3d": app3d, "poem": poem, "magazine": magazine, "journey": journey}


def of(layer):
    """The module that draws a scene, or None for a layer that is no scene."""
    return TYPES.get(layer["type"])
