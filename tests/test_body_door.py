"""The suspects' bodies through the game's own door (tools/suspect_brain/body_door.py, D62).

    python -m unittest tests.test_body_door -v
"""
import threading
import time
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

from tools.suspect_brain import body_door, bridge
from tools.suspect_brain import server as brain_server
from tools.suspect_brain.engine import Engine
from tools.suspect_brain.providers import make
from tools.suspect_voice import body as engine_body


def fields(line):
    return line.split(body_door.FIELD)


def frames(line):
    f = fields(line)
    count = int(f[2])
    letters = f[4]
    return [engine_body.sample(letters, count, int(f[1]), (i + 0.5) / int(f[1])) for i in range(len(letters) // (2 * count))]


class Clock(object):
    def __init__(self):
        self.t = 100.0

    def __call__(self):
        return self.t


class Door(unittest.TestCase):
    def test_an_answer_is_one_line_the_blueprint_can_read(self):
        b = body_door.Bodies()
        for s in ('lucia', 'nico', 'enzo'):
            f = fields(b.line(s, 2000, True))
            self.assertEqual(f[0], 'body')
            self.assertEqual(len(f), 5)
            names = f[3].split(',')
            self.assertEqual(names, engine_body.channels(s))
            self.assertEqual(int(f[2]), len(names))
            self.assertEqual(len(f[4]) % (2 * len(names)), 0)
            self.assertEqual(len(f[4]) // (2 * len(names)), 60, 'two seconds at thirty frames')
            self.assertTrue(set(f[4]) <= set('ABCDEFGHIJKLMNOPQRSTUVWXY'))

    def test_a_length_is_kept_within_bounds(self):
        b = body_door.Bodies()
        self.assertEqual(len(frames(b.line('nico', 99999))), 120)
        self.assertEqual(len(frames(b.line('nico', 1))), 6)
        self.assertTrue(body_door.door(None, {'game': 'x', 'suspect': 'nico', 'ms': 'nan'}).startswith('body<t>30<t>'))
        self.assertTrue(body_door.door(None, {'game': 'x', 'suspect': 'nico', 'ms': 'abc'}).startswith('body<t>30<t>'))
        self.assertEqual(fields(body_door.door(None, {'game': 'x', 'suspect': 'arturo'}))[:2], ['body', 'off'])

    def test_each_answer_starts_where_the_game_is(self):
        clock = Clock()
        b = body_door.Bodies(clock=clock)
        first = frames(b.line('nico', 2000))
        clock.t += 0.5                                   # the game has played half a second of it
        again = frames(b.line('nico', 2000))
        for a, z in zip(first[15], again[0]):
            self.assertLess(abs(a - z), 0.03, 'the new answer begins at the frame the game had reached')

    def test_an_answer_off_the_tenth_of_a_second_does_not_step_back(self):
        clock = Clock()
        b = body_door.Bodies(clock=clock)
        first = frames(b.line('nico', 2000))
        clock.t += 0.25                                  # not a whole number of the body's snapshots
        b.line('nico', 2000)
        self.assertAlmostEqual(b.bodies['nico'].t - 2.0, 0.25, delta=1.0 / 30 + 1e-6)
        clock.t += 0.25
        again = frames(b.line('nico', 2000))
        for a, z in zip(first[15], again[0]):
            self.assertLess(abs(a - z), 0.03)

    def test_a_held_night_takes_over_the_loose_bodies(self):
        q = {'game': 'adopt1', 'suspect': 'lucia'}
        body_door.door(None, q)
        loose = body_door._LOOSE['adopt1']
        engine = Engine(make('mock'))
        body_door.door(engine, q)
        self.assertIs(engine.bodies, loose)
        self.assertNotIn('adopt1', body_door._LOOSE)

    def test_a_turn_makes_no_bodies(self):
        engine = Engine(make('mock'))
        body_door.feed(engine, 'lucia', {'type': 'beat', 'register': 'caught'})
        self.assertFalse(isinstance(getattr(engine, 'bodies', None), body_door.Bodies))

    def test_a_beat_reaches_the_very_next_answer(self):
        clock = Clock()
        b = body_door.Bodies(clock=clock)
        b.line('lucia', 2000, True)
        clock.t += 0.3
        b.feed('lucia', {'type': 'beat', 'beat': 'crack', 'register': 'caught', 'emotion': 'tense', 'gesture': 'lower_hand',
                         'pause_ms': 350, 'tell': False})
        self.assertEqual(b.bodies['lucia'].gesture, 'lower_hand')
        out = frames(b.line('lucia', 2000))
        shrug = engine_body.channels('lucia').index('shrugR')
        self.assertGreater(max(f[shrug] for f in out[:12]), 0.02, 'the flinch is in the first moments of the answer')

    def test_speech_marks_the_talking_after_the_written_pause(self):
        clock = Clock()
        b = body_door.Bodies(clock=clock)
        b.feed('nico', {'type': 'beat', 'beat': 'talk', 'register': 'calm', 'emotion': 'calm', 'gesture': None, 'pause_ms': 400})
        b.feed('nico', {'type': 'speech', 'text': 'Arturo taught me everything I know about the bergamot.'})
        body = b.bodies['nico']
        self.assertAlmostEqual(body.talk_from, 0.4, delta=0.01)
        self.assertGreater(body.talk_until, 3.0)
        self.assertTrue(body.accents)
        seconds, marks = body_door.stresses('Arturo taught me everything I know about the bergamot.')
        self.assertTrue(all(0 <= m < seconds for m in marks))
        self.assertTrue(all(b2 - a >= 0.35 for a, b2 in zip(marks, marks[1:])))

    def test_the_models_own_tell_never_reaches_the_body(self):
        b = body_door.Bodies()
        b.feed('lucia', {'type': 'beat', 'beat': 'talk', 'register': 'calm', 'emotion': 'calm', 'gesture': None, 'pause_ms': 0})
        b.feed('lucia', {'type': 'tags', 'register': 'evasive', 'emotion': 'tense', 'gesture': 'touch_earring'})
        self.assertNotEqual(b.bodies['lucia'].gesture, 'touch_earring')
        self.assertEqual(b.bodies['lucia'].register, 'evasive', 'the register still comes through')
        # but the rules' beat may name it
        b.feed('lucia', {'type': 'beat', 'beat': 'talk', 'register': 'evasive', 'emotion': 'tense', 'gesture': 'touch_earring',
                         'pause_ms': 350, 'tell': True})
        self.assertEqual(b.bodies['lucia'].gesture, 'touch_earring')

    def test_bad_events_are_ignored(self):
        b = body_door.Bodies()
        for e in (None, 'x', {}, {'type': 'speech'}, {'type': 'beat', 'pause_ms': 'soon'}, {'type': 'tags', 'gesture': 3}):
            b.feed('enzo', e)
        b.feed('arturo', {'type': 'beat'})
        self.assertTrue(b.line('enzo').startswith('body<t>'))

    def test_a_body_engine_that_cannot_load_says_off(self):
        real = body_door._engine
        body_door._engine = lambda: None
        try:
            b = body_door.Bodies()
            self.assertEqual(fields(b.line('nico'))[:2], ['body', 'off'])
            b.feed('nico', {'type': 'beat'})
        finally:
            body_door._engine = real


class Turns(unittest.TestCase):
    def test_a_turn_tells_the_body(self):
        engine = Engine(make('mock'))
        engine.grant('T1')
        body_door.door(engine, {'game': 'turns1', 'suspect': 'lucia'})       # the game has asked for a body
        turn = bridge.start_turn(engine, 'lucia', 'Explain this.', ['T1'])
        for _ in range(300):
            if bridge.poll(turn, 0).split(bridge.ROW)[0].split(bridge.FIELD)[2] == '1':
                break
            time.sleep(0.02)
        b = body_door.of(engine)
        lucia = b.bodies['lucia']
        self.assertIn(lucia.register, ('caught', 'cracking', 'evasive', 'calm'))
        self.assertEqual(lucia.mode, 'listening')
        self.assertGreater(lucia.talk_until, 0.5, 'the answer was spoken')
        self.assertIs(body_door.of(engine), b, 'one set of bodies a night')


class Http(unittest.TestCase):
    def test_the_door_answers_a_get_and_makes_no_night(self):
        httpd = ThreadingHTTPServer(('127.0.0.1', 0), brain_server.Handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        before = set(brain_server.GAMES)
        url = 'http://127.0.0.1:%d/bp/body?game=bodytest&suspect=enzo&ms=1000&attend=1' % httpd.server_address[1]
        with urllib.request.urlopen(url, timeout=10) as r:
            text = r.read().decode()
        self.assertEqual(fields(text)[0], 'body')
        self.assertEqual(len(frames(text)), 30)
        self.assertEqual(set(brain_server.GAMES), before, 'a read makes no night')
        req = urllib.request.Request(url, method='POST', data=b'')
        with urllib.request.urlopen(req, timeout=10) as r:
            self.assertTrue(r.read().decode().startswith('body<t>'), 'a POST is read the same')


if __name__ == '__main__':
    unittest.main()
