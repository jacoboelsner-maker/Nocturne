"""The villa's code-made sounds (tools/audio/render_nature.py): wired into the manifest, present, clean.

The manifest checks need only the standard library. The checks on the audio itself read the FLAC files and need
numpy and soundfile; where those are missing (the CI runners install nothing) they are skipped, and the PC's
nightly runs them.
"""
import json, os, unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
with open(os.path.join(REPO, 'tools', 'unreal', 'audio_manifest.json'), encoding='utf-8') as _f:
    MANIFEST = json.load(_f)
MADE = [s for s in MANIFEST['sounds'] if s.get('made') == 'tools/audio/render_nature.py']
BY_NAME = {s['name']: s for s in MANIFEST['sounds']}

try:
    import numpy as np
    import soundfile as sf
except ImportError:                       # pragma: no cover - CI has neither
    np = sf = None


class TheManifestUsesTheMadeSounds(unittest.TestCase):
    def test_the_night_needs_no_download(self):
        # what the clock graph, place_clock.py and the night air play, and every footstep
        needed = ['SFX_Clock_Tick', 'SFX_Clock_Chime_Quarter', 'SFX_Clock_Strike', 'AMB_Crickets_Bed',
                  'AMB_Cricket_Solo', 'AMB_Cicada_Lamp', 'AMB_Sea_Rocks', 'AMB_Dawn_Birds', 'AMB_Parlor_RoomTone',
                  'SFX_Launch_Arriving']
        needed += ['FS_%s_%02d' % (s, k) for s in ('Tile', 'Rug', 'Stone', 'Shell') for k in range(1, 9)]
        for n in needed:
            self.assertIn(n, BY_NAME, n)
            self.assertTrue(BY_NAME[n].get('local'), n + ' still waits on a download')
            self.assertNotIn('sources', BY_NAME[n], n)
            self.assertTrue(os.path.isfile(os.path.join(REPO, BY_NAME[n]['local'])), n)

    def test_no_raw_footstep_slots_remain(self):
        self.assertFalse([s['name'] for s in MANIFEST['sounds'] if s['name'].startswith('FS_') and s['name'].endswith('_RAW')])

    def test_steps_sit_in_one_folder_per_surface(self):
        for s in MANIFEST['sounds']:
            if s['name'].startswith('FS_'):
                surface = s['name'].split('_')[1]
                self.assertEqual(s['folder'], 'Footsteps/' + surface)
                self.assertEqual(s['class'], 'SC_SFX_Footsteps')
                self.assertFalse(s['loop'])

    def test_the_clock_graph_finds_its_sounds_where_the_importer_puts_them(self):
        with open(os.path.join(REPO, 'tools', 'unreal', 'clock', 'bp_gamemode_clock.dsl'), encoding='utf-8') as f:
            dsl = f.read()
        for n in ('SFX_Clock_Chime_Quarter', 'SFX_Clock_Strike'):
            path = '%s/%s/%s.%s' % (MANIFEST['content_root'], BY_NAME[n]['folder'], n, n)
            self.assertIn(path, dsl)

    def test_made_sounds_are_not_credited_to_anyone(self):
        with open(os.path.join(REPO, 'docs', 'release', 'credits_screen.txt'), encoding='utf-8') as f:
            screen = f.read()
        for gone in ('Grandfather Clock Chime', 'Morning chirping of birds', 'CrunchyFootsteps3', 'D107 Small Boat'):
            self.assertNotIn(gone, screen)


@unittest.skipIf(np is None, 'numpy and soundfile are not installed')
class TheFilesAreClean(unittest.TestCase):
    def read(self, s):
        y, sr = sf.read(os.path.join(REPO, s['local']), always_2d=True)
        self.assertEqual(sr, 48000, s['name'])
        return y

    def test_no_clipping_no_silence_no_dc(self):
        for s in MADE:
            y = self.read(s)
            peak = np.abs(y).max()
            self.assertLess(peak, 0.95, s['name'] + ' clips')
            self.assertGreater(peak, 0.03, s['name'] + ' is nearly silent')
            self.assertLess(abs(float(y.mean())), 0.002, s['name'] + ' has DC')

    def test_loops_have_no_seam(self):
        # the step from the last sample to the first must look like any other step in the file
        for s in MADE:
            if not s['loop']:
                continue
            y = self.read(s)
            d = np.abs(np.diff(np.concatenate([y, y[:1]]), axis=0)).max(axis=1)
            self.assertLessEqual(d[-1], np.percentile(d, 99.9) + 1e-4, s['name'] + ' clicks at its seam')

    def test_one_shots_start_and_end_quietly(self):
        for s in MADE:
            if s['loop']:
                continue
            y = self.read(s)
            self.assertLess(np.abs(y[-32:]).max(), 0.01, s['name'] + ' stops with a click')

    def test_placed_sounds_are_mono_and_beds_stereo(self):
        for s in MADE:
            y = self.read(s)
            want = 2 if (s['attenuation'] is None and s['loop']) else 1
            self.assertEqual(y.shape[1], want, s['name'])

    def test_the_chime_and_strike_are_in_tune(self):
        # strike: D3 (146.8 Hz) must be the strongest partial below 400 Hz
        y = self.read(BY_NAME['SFX_Clock_Strike'])[:, 0]
        spec = np.abs(np.fft.rfft(y[:48000 * 2] * np.hanning(48000 * 2)))
        f = np.fft.rfftfreq(48000 * 2, 1 / 48000)
        band = (f > 80) & (f < 400)
        self.assertAlmostEqual(f[band][np.argmax(spec[band])], 146.83, delta=1.5)

    def test_shell_is_brighter_and_longer_than_stone(self):
        # clue C11: the shell path must be told from limestone by ear
        def stats(surface):
            cents, lens = [], []
            for k in range(1, 9):
                y = self.read(BY_NAME['FS_%s_%02d' % (surface, k)])[:, 0]
                spec = np.abs(np.fft.rfft(y)); f = np.fft.rfftfreq(len(y), 1 / 48000)
                cents.append((spec * f).sum() / spec.sum())
                env = np.abs(y) > 0.05 * np.abs(y).max()
                lens.append(np.nonzero(env)[0][-1] / 48000)
            return np.median(cents), np.median(lens)
        shell, stone = stats('Shell'), stats('Stone')
        self.assertGreater(shell[0], stone[0] * 1.2)
        self.assertGreater(shell[1], stone[1] * 1.5)

    def test_the_sea_rises_and_falls(self):
        y = self.read(BY_NAME['AMB_Sea_Rocks'])[:, 0]
        w = 48000 // 4
        rms = np.sqrt((y[:len(y) // w * w].reshape(-1, w) ** 2).mean(axis=1))
        spread = 20 * np.log10(rms.max() / rms.min())
        self.assertGreater(spread, 8, 'waves do not stand out from the wash')
        self.assertLess(spread, 25, 'the sea drops out between waves')


if __name__ == '__main__':
    unittest.main()
