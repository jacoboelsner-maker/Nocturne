"""Checks on the sound manifest and the parts of tools/unreal/import_audio.py that run without Unreal.
Run: python -m unittest tests.test_audio_manifest"""
import importlib.util, json, os, tempfile, unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
spec = importlib.util.spec_from_file_location('import_audio', os.path.join(REPO, 'tools', 'unreal', 'import_audio.py'))
ia = importlib.util.module_from_spec(spec); spec.loader.exec_module(ia)


class AudioManifest(unittest.TestCase):
    def setUp(self):
        self.m = ia.load_manifest()

    def test_manifest_is_consistent(self):
        self.assertEqual(ia.check(self.m), [])

    def test_check_catches_a_bad_licence_and_class(self):
        m = json.loads(json.dumps(self.m))
        next(x for x in m['sounds'] if x.get('sources'))['sources'][0]['licence'] = 'CC BY-NC 4.0'
        m['sounds'][1]['class'] = 'SC_Nope'
        bad = ia.check(m)
        self.assertTrue(any('licence not allowed' in b for b in bad))
        self.assertTrue(any('unknown class' in b for b in bad))

    def test_every_loop_moment_has_a_sound(self):
        uses = ' '.join(s['use'] for s in self.m['sounds'])
        for moment in ('new notebook entry', 'two clues link', 'no link', 'new admission', 'room opens', 'Caught in a lie', 'names the killer', 'Verdict'):
            self.assertIn(moment, uses)

    def test_original_music_is_in_the_repo(self):
        local = [s for s in self.m['sounds'] if s.get('local')]
        # 21 from render_music.py; the night's sounds from render_nature.py are checked in test_nature_sounds.py
        self.assertEqual(len([s for s in local if not s.get('made')]), 21)
        for s in local:
            # a single footstep is under a second, so a little smaller
            self.assertGreater(os.path.getsize(os.path.join(REPO, s['local'])), 4000 if s['name'].startswith('FS_') else 15000, s['name'])

    def test_notes_do_not_duck_the_score_and_stingers_duck_under_speech(self):
        cls = {s['name']: s['class'] for s in self.m['sounds']}
        self.assertEqual(cls['ST_Note_01'], 'SC_UI')
        interview = next(x for x in self.m['mixes'] if x['name'] == 'Mix_Interview')
        self.assertIn('SC_Music_Stinger', [a['class'] for a in interview['adjust']])

    def test_levels(self):
        self.assertAlmostEqual(ia.db_to_linear(-8), 0.3981, places=3)
        for s in self.m['sounds']:
            v = ia.wave_volume(s, self.m)
            self.assertTrue(0.0 < v <= 1.0, s['name'])
        interview = next(x for x in self.m['mixes'] if x['name'] == 'Mix_Interview')
        self.assertEqual(interview['passive_on'], 'SC_Voice')
        self.assertEqual({a['class']: a['db'] for a in interview['adjust']}['SC_Music_Score'], -8)   # STYLE.md 7

    def test_credits_name_every_attribution_author(self):
        # the generated notices file is made from this manifest (tools/release/credits.py); CREDITS.md keeps no second list
        credits = open(os.path.join(REPO, 'docs', 'release', 'THIRD_PARTY_NOTICES.txt'), encoding='utf-8').read()
        from tools.release import credits as tool
        for r in tool.sounds()[0]:              # every candidate, or the ones used once the import's record is committed
            self.assertIn(r['author'], credits, '%s by %s is not credited' % (r['asset'], r['author']))

    def test_map_lists_every_sound(self):
        doc = open(os.path.join(REPO, 'docs', 'AUDIO_MAP.md'), encoding='utf-8').read()
        for s in self.m['sounds']:
            self.assertIn(s['name'], doc)

    def test_fetch_prefers_originals_and_reports_manual(self):
        with tempfile.TemporaryDirectory() as d:
            old = ia.SRC; ia.SRC = d
            for k in ia.REPORT: ia.REPORT[k] = {} if k == 'packs' else []
            try:
                asked = []
                def opener(url):
                    asked.append(url)
                    if url.endswith('-hq.mp3'):
                        raise IOError('404')
                    return b'x' * 5000
                m = {'sounds': [
                    {'name': 'A', 'sources': [{'download': 'https://cdn.freesound.org/previews/1/1_2-lq.mp3', 'title': 't', 'author': 'a', 'licence': 'CC0 1.0', 'page': 'https://p/a'}]},
                    {'name': 'B', 'sources': [{'download': None, 'author': 'b', 'licence': 'CC0 1.0', 'page': 'https://p/b'}]},
                    {'name': 'C', 'local': 'x.flac'}]}
                ia.fetch(m, opener)
                self.assertEqual(asked, ['https://cdn.freesound.org/previews/1/1_2-hq.mp3', 'https://cdn.freesound.org/previews/1/1_2-lq.mp3'])
                self.assertTrue(os.path.isfile(os.path.join(d, 'A.mp3')))
                self.assertEqual([x['name'] for x in ia.REPORT['manual']], ['B'])
                prov = json.load(open(os.path.join(d, 'provenance.json')))
                self.assertEqual(prov['A']['author'], 'a')
                open(os.path.join(d, 'originals', 'A.wav'), 'wb').write(b'y' * 5000)
                self.assertTrue(ia.local_file(m['sounds'][0]).endswith(os.path.join('originals', 'A.wav')))
                ia.fetch(m, opener)
                self.assertIn('A', ia.REPORT['reused'])
            finally:
                ia.SRC = old


if __name__ == '__main__':
    unittest.main()
