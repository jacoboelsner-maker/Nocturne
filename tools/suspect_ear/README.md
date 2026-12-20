# The detective's own voice

The microphone, what was said, and how it was said. Everything runs on the player's processor; the graphics card is not used. The whole picture, the measurements and the steps for the PC are in `docs/SPEAKING.md`.

**Status:** the rules and routes are tested on made-up sound and a stand-in recogniser, and the real speech model has been timed in a cloud machine on machine-spoken questions. **No real microphone and no human voice has been through it, and nothing here has run in Unreal.**

```
python -m unittest tests.test_suspect_ear          40 tests, no packages needed
python -m tools.suspect_ear.install                the recogniser and its model, into ear_models/ (tools\install_ear.ps1 on the PC)
python -m tools.suspect_ear.install --check        what is there, and which microphones Windows offers
python -m tools.suspect_ear.bench --wavs DIR       speed and word errors on recorded questions
```

| File | What it is |
|---|---|
| `vad.py` | Finds a question in the microphone's sound: start, pause, end. Loudness against the room, no model. |
| `tone.py` | Pace, loudness, pauses, cutting in, each against the player's own usual voice. |
| `fix.py` | Drops what a speech model writes over a breath, and spells the case's names right. |
| `stt/` | The recognisers: `whisper.py` (on this PC, the default), `mock.py` (tests). |
| `mic.py` | The microphone (`sounddevice`). The one part that cannot be tested without a sound card. |
| `session.py` | An interview's listening: the three ways of talking, the microphone check, the `heard` record. Start here. |
| `door.py` | The plain-text routes the game calls (`/bp/listen...`). |
| `install.py`, `bench.py` | Setting up on a PC, and measuring. |
