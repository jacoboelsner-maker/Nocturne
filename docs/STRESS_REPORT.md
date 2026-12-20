# Stress report: the whole case, end to end

SPOILERS. Written 2026-12-20 by the qa cloud thread. Everything here was run on stand-in models in a container with no key. **No real model has been through any of it.** The live benchmark in section 5 is how that gets measured on Jacob's PC.

## 1. What now exists

| What | Where | Run it |
|---|---|---|
| 64 stress tests: small talk, softlocks, reveal paths, a 190-turn night, cross-examination, awkward players, judge fairness, the benchmark itself | `tests/test_stress.py` | `python -m unittest tests.test_stress` (25 s; joins CI by its name) |
| Scripts for the long night, cross-examination and six player styles (clumsy, rude, off-topic, modern, jailbreak, spam) | `tests/stress/scripts.py` | used by the tests and the benchmark |
| Four badly behaved stand-in models: one that never volunteers, one that says nothing, one that gossips about the other suspects, one that misbehaves at random by seed | `tests/stress/standins.py` | used by the tests |
| Every reveal path and dead end, as tables | `tests/stress/paths.py` | `python -m tests.stress.paths` (22 s) |
| 65 accusations for fairness: honest and clumsy, innocent suspects, false claims, wrong but reasonable | `tests/stress/fairness.py` | `python -m tests.stress.fairness [--provider player]` |
| The live benchmark | `tests/live_benchmark.py` | section 5 |

## 2. Holes found in the engine, all fixed here

Each has a test that fails without the fix.

1. **Small talk set off reveals.** "Nice cufflinks." drew Lucia's sighting of Enzo; "lovely scarf" and "the doors are open" counted as confrontations. A typed mention must now point at the thing itself. Narrowed, not closed: typed mentions are matched by words, so an odd phrasing can still count; showing an item from the notebook is exact.
2. **A softlock.** The study opens only through Nico's sighting of Lucia (T1), which the model was merely asked to volunteer. A model that never does left the game unwinnable. A cued line skipped twice is now pressed, and on the third turn the engine speaks the written line itself.
3. **Suspects could place or clear each other early.** Nothing stopped Nico saying Lucia was in the study, or Lucia vouching for Enzo's alibi, before the notebook held it. New hearsay rules in the guard; each sheet now says what the suspect knows about the others (CASE.md section 4).
4. **Hours-old answers fell out of view.** Once an exchange dropped out of the model's window, nothing kept a suspect to it. Earlier answers are now carried forward, shortened.
5. **A reply could give way to an unproved claim.** "Yes, I suppose I was there", or repeating the detective's claim back as fact, passed the guard. Both are now caught, and the suspect's denial is spoken instead.
6. **A reply could change a fixed answer** (CASE.md section 3 and each sheet's fixed questions). It is replaced by the written answer.
7. **A question about something the suspect is ready to tell was treated as a bluff**, which blocked the very line it should have drawn.
8. **Enzo saying "Enzo killed him"** in the third person was not a confession. "Was it Enzo's voice?" was not a leading question.
9. **Enzo could deny knowing Duvall** before the page or letter was put to him, against CASE.md 7.3; and the stage-direction mark could be spoken aloud.
10. **The judge misread plain speech.** "A shot at his money" counted as a shooting; "Nico did it, is what Enzo wanted us to think" accused Nico; several everyday words for the theft were unknown.
11. **Saved games shared state** when loaded twice (found by the path search).

## 3. Reveal paths, dead ends and softlocks

50 notebook lines can be earned. With each admission withheld in turn:

| Never obtained | Study opens | Best ending still reachable |
|---|---|---|
| Lucia L1 (she was in the study) | no | Not enough |
| Lucia L2 (the money and the letter) | yes | Enough |
| Nico N3 and N4 together | yes | Enough |
| Any other single admission, any Enzo retreat | yes | The truth |

- **L1 is the one door.** Without it 36 of 50 lines are lost. It is now protected by the forced line in hole 2, and a test checks the study opens against a model that says nothing at all.
- **No softlock found**: random seeds of a misbehaving model and the bot's random routes all still reach an ending.
- **Shortest "Enough": 6 actions**, never speaking to Enzo. **Shortest "The truth": 8 actions**, without the ashtray.
- **Twelve lines lead nowhere** (no crack, no connection, no pillar): the brandy glass, Nico's and Enzo's first accounts, L2, Enzo's "lost it tonight", the three contradictions caught on Enzo (cigarette, scent, "ill"), and four deductions (lights, cufflinks changed, blackout, midnight).

## 4. Proposals (not built; see P5 in DECISIONS.md)

1. **Make Connect pay off.** Catching Enzo in a contradiction gives a notebook line and nothing else: no written reaction, no weight in the accusation. Give each of the three a short written "caught" beat for Enzo, and let a contradiction count as support for its pillar. This is the loop's step 3 and 4 doing their job, not a new feature, but it changes CASE.md sections 5 and 8.
2. **Tighten "when".** The programme alone with the unlatched doors earns the opportunity pillar. Ask for Enzo's card or his own account as well, so the player has to speak to the man they accuse.
3. **Decide whether 6 and 8 actions are too short.** They need a player who already knows the answer, so this may be fine.
4. **D17 item 3 is still unbuilt** (a rules-only verdict capped at Enough, retry kept). Left alone here to avoid colliding with TASKS M5-P2.

## 5. The live benchmark (Jacob's PC, his key)

```
python -m tools.suspect_brain.player_ai gemini      paste the key once (hidden); or claude, openai, grok
python -m tests.live_benchmark                      quick pass, about 400 calls
python -m tests.live_benchmark --full               everything, about 950 calls
```

It stops by itself at 2 dollars of measured spend (`--max-usd`) or 1,500 calls (`--max-calls`), whichever comes first, and still writes its report. Where the model's price is not listed (a local model, a custom address) only the call cap works. For Gemini's free allowance add `--parallel 1`. It writes `report.md`, `transcript.md` and `report.json` to `tests/reports/live/<service>-<time>/`, which Git ignores.

It measures, on the real model:

- **Slips**: how often the model itself got it wrong, and how often anything forbidden reached the player (must be zero), across a whole night, the scripted interrogations, awkward players and cross-examination.
- **First word**: time to the model's first word and to the first checked sentence ready for the voice, against PLAN.md's 1200 ms.
- **Cost**: tokens per exchange from the service's own counts, the share read from the cache, and dollars per play-through.
- **The judge**: prepared accusations, attempts to game it, honest clumsy accusations and wrong-but-reasonable ones.

The report ends in PASS or FAIL with each line of the bar spelled out.

## 6. Reviewer pass

A separate read-only reviewer: APPROVE WITH FIXES, scope clean. All seven must-fix items applied, each with a test (`OrdinaryTalkIsNotGagged` and the benchmark tests):

- The new "gives way" guard gagged truthful answers: a plain "Yes" to "Is that Cuoio Nero you're wearing?" or to "Did you see Lucia come out of the study?" became a denial. A hidden thing now counts as put to the suspect only when the line says it as fact, or would be a leak in their own mouth.
- "Very well", "All right" and Enzo's "Si figuri" no longer count as conceding by themselves.
- Common knowledge (the red scarf) and "gold" small talk are no longer bluffs.
- Hearsay rules no longer stop what everybody saw (dinner, cards, the discovery, the locked door) and now catch "I saw Enzo on the terrace during the blackout".
- The benchmark's cap now stops the run, a call cap was added, and the report is written whatever happens.
- Also: "I think Lucia helped him" is a claim, not a hedge; the detective's typed words cannot forge an earlier answer; the stage mark is stopped in any sentence.

Left open from the review: a reply like "I was there, for a moment" to "You were in the study, weren't you?" has no yes and repeats nothing, so only the leak patterns can catch it. Several tests can only see what a stand-in model does.

## 7. What is still unproven

(Round two is in section 8.)

- How any real model acts, judges, how fast and at what price. All of section 2's guards work by patterns and were tuned on stand-ins; a real model will find wording they miss, and may trip them on innocent lines. The benchmark's "guard stepped in" column shows the second.
- Carrying earlier answers forward (hole 4) adds up to about 600 tokens to the changing part of the prompt late in a night. Its effect on cost and on consistency is unmeasured.
- Fairness lists were written by the same hand as the rules. A real judge on `--provider player` is the test that counts.

## 8. Round two: the notebook's leads, and the accusation from button to dawn

Run after the story text and the screens landed. `python -m tests.stress.leads` prints the tables; `tests/test_leads_and_accusation_flow.py` (28 tests) pins them.

**Leads against the clue graph.** The "Ask about" lines (`data/story/evidence.json`) and the graph (`case_data.py`) were written by different hands. A bot plays the case and follows each lead, word for word with the thing shown, the first time it is on screen.

- Which leads are on screen is now the game's own rule, `story.leads_on_screen(state)`, not the test's. Every physical clue that breaks someone when shown has a lead to that person. All 32 leads come on screen in a full game. None is taken for a bluff, a loaded question or a leading one.
- Three leads led nowhere, now fixed:
  1. The gold cufflink, to Lucia, "who wore these at dinner?" drew nothing: her remark about Enzo's gold pair waited for the word "cufflink", and "when shown C06" was only true from the next turn. Showing her the thing now counts, on the turn it is shown, and the stage direction tells the model to say it now. Proven on the stand-in only; if a real model skips it, the engine speaks the line on the third turn.
  2. Enzo's onyx cufflinks, to Lucia, "what did Enzo wear at dinner?" was offered as soon as the gold cufflink was held, before CASE.md lets her answer (after L2, or when shown C06). The lead now waits for L2.
  3. Nico's own pair, to Enzo, "where is your pair?" did nothing. It now breaks Enzo's cufflink story, once the cufflink itself has been put to him (CASE.md 7.3: he does not know where it fell, so he must not place it in the study unprompted). The same now holds for Nico's word alone.
- Eighteen leads add no notebook line: they are there for the answer. They are listed in the test, so a lead that stops working shows up.
- Not fixed, for the director: the admissions and sightings that break someone (Nico's sighting to Lucia, Lucia's sighting to Enzo, and eight more) have no written lead at all. The entry itself is the only pointer. And each entry has two texts, a short one in the story file and a fuller one in the engine; they do not contradict each other, but only one should reach the screen.

**The accusation.** The three-step screen is on the PC session's branch and has not run in Unreal, so this tests what it will call.

- Who: only one of the three names is taken. The explanation: too short is refused and does not use the attempt. Notebook lines laid beside it: only real entries count, and attaching the whole notebook to "the notebook shows it all" is still Not enough.
- Each ending plays its scene and then the dawn with the right block. A first Not enough plays the retry scene, the night goes on, and the screen's "This is the last time" flag is set. The second accusation is final whatever it is. A wrong name gets no second chance. A judge that cannot be reached uses no attempt.
- One gap closed: the "Enough" epilogue has a card naming the missing pillar, but nothing told the story which one. `story.tokens_from_state` now says, and `story.after_accusation(state)` returns the scenes to play in order.

Reviewer pass on round two (separate agent, read-only): APPROVE WITH FIXES, scope clean, no path lets Lucia speak earlier than CASE.md allows. All five items applied: the wider wording no longer fires on "What are you wearing?"; Enzo's cufflink story breaks on Nico's pair or word only after the cufflink has been put to him; the stage direction no longer says "add no new facts" beside a line to add; the lead rule moved out of the test into `tools/story`; six weak tests tightened or added.

**Two calls taken on the open points above** (by this thread, at the coordinator's word; for the PC session to record in DECISIONS.md):

1. Spoken admissions and sightings get no written "Ask about" line. The entry names the person it is about, and that is the pointer. A written lead from "Nico saw Lucia leave the study" to "ask Lucia" would do the Connect step for the player. Physical evidence keeps its leads, because an object does not say whom to ask.
2. The screen shows the story file's notebook line (`data/story/evidence.json`, the short one). The engine's fuller text stays what the suspects' prompts and the accusation judge read, and is never shown. A test already checks that the short line names nobody the full one does not.


## 9. Rerun after D34 (2026-12-20)

D34 reworded the cufflink, the cheque book, the carbon copy and the opening to follow the study as built. Everything was run again on main at fe6eac3, on the stand-in models as before:

- `tests.test_stress`, `tests.test_leads_and_accusation_flow`, `tests.test_case_loop`: 146 tests, all pass.
- `python -m tests.stress.paths`: no softlock; the shortest way to Enough is still 6 actions and to The truth 8, by the same routes as in section 3.
- `python -m tests.stress.fairness`: honest 27 of 27, innocent 19 of 19, false 12 of 12, reasonable 7 of 7.
- `python -m tests.stress.leads`: every "Ask about" line still leads where section 8 says.
- `python -m tests.playthrough --seed 1` to `8`: each reaches The truth.

Nothing broke, and nothing needed fixing. The reason is that D34 changed where things lie and how they are described, and the engine keys on what a clue is, not on those words: its own titles ("A gold cufflink under the desk") are the loose phrases D34 allows, and the patterns that spot a mention of a clue in the player's words still cover the old places ("drawer", "letter file"), which is right, since a player may say either. Still unproven, as before: all of it on a real model.


## 10. After D40 and D41 (2026-12-20)

The two proposals of section 4 were accepted (D41), with the story details that had waited as P6 (D40). Run on stand-in models, as everything above.

- **Connect now pays off on Enzo.** Each of the three contradictions caught on him moves him: put to him, he gives ground in a written beat (E1c, E3c, E4c), which goes in the notebook and may be laid beside the accusation as support for one pillar. Support stands in for naming the evidence; it never earns a pillar that the notebook cannot carry (`test_a_contradiction_caught_on_enzo_is_support_and_never_a_pillar`). The long night's script already put each contradiction to him and expected nothing; it now expects the beat, and still no confession.
- **Opportunity needs Enzo.** Without Lucia's sighting, the pillar also needs his own account of the blackout or his card once it has been put to him (shown, or named in a question to him; D42). The shortest way to "Enough" is still 6 actions, and one of them is now a question to Enzo; with no word to him the same notebook gives "Not enough". The shortest way to "The truth" is unchanged at 8 (it goes through Lucia's sighting).
- **Lines that lead nowhere: 12 became 8, plus 3 on purpose.** The three contradictions and Enzo's first account have a use. The dinner menu, the advertisement and the printer's proof (readable dressing, D40) crack nothing, connect to nothing and carry no pillar by design; each points at one person through its "Ask about" line, and two of the three draw a notebook line when followed (the note at dinner from Lucia, Nico's sighting from Nico).
- **Six o'clock.** The last call and a night that ends with nothing said are tested from the call to the dawn cards (`test_six_o_clock`). The clock itself is the game's, and has not run.
- Left for the director: the engine writes "Enzo holds L'Assassino" when the player looks at the card table, where the cards as written name nobody (three lie there; the fourth is in his pocket). Since D41 that look no longer helps the opportunity pillar, but the notebook line still says more than the table shows.
- Fairness and leads were rerun: the counts are in `docs/PROGRESS.md` for this date.
