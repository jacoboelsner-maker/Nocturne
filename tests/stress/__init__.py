"""qa-agent's whole-case stress suite. SPOILERS throughout.

    python -m unittest tests.test_stress        everything here, on stand-in models (free, about a minute)
    python -m tests.live_benchmark              the same scripts on a real model, with the player's key

standins.py   badly behaved stand-in models (a model that never volunteers, a
              model that gossips, a seeded "chaos" model that tries everything)
session.py    runs a scripted session through the real engine and checks every line
scripts.py    the sessions: the long game, cross-examination, player styles
paths.py      the reveal graph: what each admission gates, dead ends, softlocks
fairness.py   honest, clumsy and wrong-but-reasonable accusations for the judge
"""
