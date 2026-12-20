"""Brings the dry runs of the Unreal build scripts into the ordinary unit tests, so GitHub runs them
on every pull request: the rooms (tests/rooms/test_rooms.py), the cameras (tests/camera/test_camera.py),
the people (tests/characters/test_characters.py), their bodies (tests/animation/test_animation.py)
the art-direction pass (tests/rooms/test_beauty.py) and the lamps against the room's exposure
(tests/rooms/test_exposure.py).

Each check there becomes one test here. They run the editor scripts against a stand-in for the
`unreal` module: they prove layout, sightlines, rules and that the scripts run. They prove nothing
about how Unreal itself behaves or how anything looks."""
import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, *parts):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, *parts))
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[name] = mod
    sys.path.insert(0, os.path.dirname(spec.origin))
    spec.loader.exec_module(mod)
    return mod


def _case(mod):
    fns = {n: f for n, f in vars(mod).items() if n.startswith('test_') and callable(f)}
    return type(mod.__name__.title().replace('_', ''), (unittest.TestCase,),
                {n: (lambda self, f=f: f()) for n, f in fns.items()})


Rooms = _case(_load('test_rooms', 'rooms', 'test_rooms.py'))
Cameras = _case(_load('test_camera', 'camera', 'test_camera.py'))
Characters = _case(_load('test_characters', 'characters', 'test_characters.py'))
Animation = _case(_load('test_animation', 'animation', 'test_animation.py'))
Beauty = _case(_load('test_beauty', 'rooms', 'test_beauty.py'))
Exposure = _case(_load('test_exposure', 'rooms', 'test_exposure.py'))
del _case, _load

if __name__ == '__main__':
    unittest.main()
