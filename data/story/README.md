# data/story: every written word in the game

**SPOILERS.** `docs/CASE.md` is the truth. These files add wording only.

| File | Holds |
|---|---|
| `evidence.json` | Every examinable thing: object text, what is seen up close, the notebook line, the "Ask about" lines |
| `scenes.json` | The opening, the night's captions, the accusation, the endings, the dawn |
| `ambient.json` | Short written lines the suspects say outside an interview |
| `ui_text.json` | Interface words, subtitle rules, sound captions |
| `csv/DT_*.csv` | The same, as Unreal DataTable CSVs. Written by the build; do not edit |

Edit the JSON, then:

```
python -m tools.story.build            # rewrites csv/ and docs/STORY_TEXT.md
python -m unittest tests.test_story_text
```

From Python (the conversation engine, or an editor script):

```python
from tools import story
story.evidence()                                   # clues and readable dressing; include_proposed=True adds anything still waiting
story.last_call(state, "06:00")                    # Enzo's last call and the gathering, if the case is still open at six
story.pages(item)                                  # page texts for the examine view
story.ambient("lucia", "approach", tokens, "00:20", used)
story.scene("DAWN_ARRIVAL", tokens, ending="ENOUGH")
story.cues("A spoken line.")                       # subtitle cues, two lines of 42
```

`tokens` is a set such as `{"lucia:L1", "flag:STUDY_OPEN", "missing:why"}`; `story.tokens_from_state(state)` builds it from the engine's game state.

In Unreal, run `tools/unreal/import_story.py` in the editor's Python. **It has not been run in the editor yet** (dry-run only). It is written to make the evidence documents' data assets and one DataTable per CSV under `/Game/Nocturne/Data/Story/`. Each table needs a Blueprint struct made first under `/Game/Nocturne/Data/Story/Structs/`; the names, fields and types are `SCHEMA` in `tools/story/build.py`, and the script reports any that are missing. Text still waiting for sign-off is left out unless `INCLUDE_PROPOSED` is set. The first CSV column, `---`, is the row name.
