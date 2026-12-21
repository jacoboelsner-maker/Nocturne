"""The suspects' voice and face: text to speech to lip sync, one sentence at a time.

Read README.md in this folder, or docs/VOICE_PIPELINE.md for the whole picture.

VoicePipeline is loaded only when asked for, so that the brain helper can use body.py (the suspects'
bodies, tools/suspect_brain/body_door.py) without the voice: the helper bundle carries only what body.py needs.
"""

__all__ = ["VoicePipeline"]


def __getattr__(name):
    if name == "VoicePipeline":
        from .pipeline import VoicePipeline
        return VoicePipeline
    raise AttributeError(name)
