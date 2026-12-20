"""Writes the play-through bot's default route as data, for tests/m5_playthrough.py to carry out in the game.

    python -m tests.make_route checkpoints/M5/route.json
"""
import json, sys
from tests import playthrough as p
from tools.suspect_brain.providers import make

r = p.run(make('mock'), out=lambda s: None)
v = r['verdict']
json.dump({'route': r['steps'], 'closing': p.CLOSING, 'verdict': {'outcome': v.get('outcome'), 'ending': v.get('ending')}}, open(sys.argv[1], 'w'), indent=1, default=str)
print(len(r['steps']), v.get('outcome'), v.get('ending'))
