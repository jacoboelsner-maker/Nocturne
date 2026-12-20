# Suspect voice and face

Turns what a suspect says into sound, lip sync and a living face, one sentence at a time. Sits on top of `tools/suspect_brain` and has no Unreal in it. The whole picture, the research and the steps for the PC are in `docs/VOICE_PIPELINE.md`.

**Status:** the pipeline, the local server and the tests work, and the on-device voice has been run and timed in a cloud machine. **Nobody has heard a voice or seen a face move yet.** Nothing here has run in Unreal.

## Try it

From the repo folder:

```
python -m unittest tests.test_suspect_voice                          62 tests on stand-ins, 4 more with the voice model
python -m tools.suspect_voice.server --provider mock --voice mock    the game's server on stand-ins
python -m tools.suspect_voice.player lucia                           talk to her in a terminal (sound on Windows)
```

With the real voice (once: `pip install kokoro-onnx`, and the two model files in `voice_models/`, see `tts/kokoro.py`):

```
python -m tools.suspect_voice.audition --out auditions               render every audition line to listen to
python -m tools.suspect_voice.server                                 the player's AI key, the on-device voice
python -m tools.suspect_voice.bench --out tests/voice/reports/kokoro how long before a suspect is heard
```

## Files

| File | What it is |
|---|---|
| `casting.py` | Per-suspect voice settings from the casting briefs. The one file to edit after listening. |
| `text.py` | Tidies a line for speech, finds the Italian in it, cuts the opening sentence for speed. |
| `tts/` | The voices: `kokoro.py` (on this PC, the default), `gemini.py` (online, optional, never run live), `mock.py` (a hum, for tests). |
| `visemes.py` | Lip sync: timed speech sounds to ten mouth curves, sent as letters. |
| `face.py` | Blinks, eyes, brows, head, the written reactions and the flinch when caught. |
| `pipeline.py` | One turn: the engine's events with audio, lip sync and face added. Start here. |
| `server.py` | The local server the game talks to. |
| `player.py` | A stand-in for the game: plays the sound in order, and holds the reference for reading the curves (`sample`, `Reader`). It has no face to move. |
| `bench.py`, `audition.py` | Latency runs, and audition clips. |
