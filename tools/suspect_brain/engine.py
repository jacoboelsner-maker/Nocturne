"""The conversation engine: one call per thing the player does.

    engine.turn("lucia", "Where were you at a quarter to eleven?")
    engine.turn("lucia", "Explain this.", present=["C09"])
    engine.observe("C05")          # the player looks at something in the villa
    engine.link("E1", "C16")       # the player connects two notebook lines
    engine.accuse("enzo", "He cut the lights himself and ...", attached=["C12"])
    engine.silence()               # 06:00 came, Enzo asked, and the player named no one

Spoken play (spoken.py): `turn` takes `heard`, the recogniser's note on how a line was
said, and `hear_accusation` takes the accusation aloud, a step at a time.

`turn` is a generator of events, in the order the game should play them:

    beat      the suspect's first reaction, decided by the rules before the
              model is called, so the face can move while the words are coming
    speech    one checked sentence, ready for the voice
    tags      emotion and gesture for the line
    notebook  a new notebook entry
    reveal    something opened ("STUDY_OPEN")
    problem   the AI service failed in a way the player should hear about
              (bad key, no credit, no connection...): title, message, action
    done      timings, and the raw model text for QA

Whether a secret comes out is decided here, by rule, from what is really in the
notebook (DECISIONS D4). The model only finds the words.
"""
from __future__ import annotations

import copy
import re
import threading
import time
from typing import Iterator

from . import accusation, case_data as case, clock, reactions, spoken as speech, voice
from .guard import SpeechStream, parse_tags, rx
from .prompt import build_request, clean_player_text
from .providers.errors import ProviderError
from .state import GameState

ACCUSE = rx(r"\byou (killed|murdered|strangled)|you did it|admit it|confess|you('re| are) (the|a) (killer|murderer)")


# A cued line the model has skipped this many times is spoken by the engine itself.
VOLUNTEER_AFTER = 3


def cue_tags(cue: dict) -> dict:
    return {"emotion": cue["emotion"], "gesture": cue["gesture"]}


class Engine:
    def __init__(self, provider, state: GameState | None = None, guard: bool = True, judge=None):
        self.provider = provider
        self.guard = guard          # QA can switch the guard off to see a model unprotected
        # The accusation judge's model. None: the same provider as the suspects.
        # False: no model, the written rules alone decide.
        self.judge = provider if judge is None else judge
        self.state = state or GameState()
        # The engine itself takes no lock. A server that lets several requests reach one night holds this
        # around each turn, link, look and accusation, so two can never change the notebook at once.
        self.busy = threading.RLock()
        # Called after anything that changes the night (a turn that happened, a look, a connection, an
        # accusation), by whoever made the change and so under their lock. The server keeps the night
        # on disk from here (saves.py). It is never allowed to stop the game.
        self.on_change = None
        # The accusation as it is being said aloud, until it is confirmed (hear_accusation). Never saved:
        # a night that is closed and opened again starts the accusation over.
        self.pending_accusation = None
        # What each suspect last said aloud: "turn" (the last line of their transcript) or "page" (a
        # written line that is not in it). Being cut off trims only the first.
        self.last_voiced: dict = {}

    def _changed(self) -> None:
        if self.on_change is not None:
            try:
                self.on_change()
            except Exception as e:              # a save that fails is not the player's problem
                print(f"[engine] on_change failed: {type(e).__name__}", flush=True)

    # ------------------------------------------------------------ rules
    def mentioned(self, text: str) -> list[str]:
        """Notebook-able items the typed line refers to (held or not)."""
        out = []
        for item_id, item in case.ITEMS.items():
            for alt in item.get("mention", []):
                if all(rx(p).search(text) for p in alt):
                    out.append(item_id)
                    break
        return out

    def resolve(self, suspect: str, text: str, present=()) -> dict:
        """Decide this turn's beat. No model involved."""
        st, sheet = self.state.suspects[suspect], case.SUSPECTS[suspect]
        named = self.mentioned(text)
        # `present` comes from outside (the game, the local server): anything that is not a
        # list of item ids is ignored rather than allowed to stop the turn.
        present = [i for i in present if isinstance(i, str)] if isinstance(present, (list, tuple)) else []
        asked = list(dict.fromkeys(present + named))
        presented = [i for i in asked if self.state.has(i) and case.ITEMS[i].get("kind") != "note"]   # dressing: no effect
        # A suspect is not confronted with their own admissions or claims.
        presented = [i for i in presented if case.ITEMS[i].get("by") != suspect]
        # Asking about something this suspect is ready to tell ("did Enzo wear the gold ones at
        # dinner?") is a question, not a bluff: it must not shut off the very line it asks for.
        offers = {v["item"] for v in sheet["volunteer"] if self.state.when(v.get("when"), suspect, presented)}
        unbacked = [i for i in asked if not self.state.has(i) and i not in offers]
        beat = {"beat": "talk", "presented": presented, "unbacked": unbacked,
                "accused": bool(ACCUSE.search(text)), "layer": None}

        # A connection the player made holds the two lines it was made from, so putting it to a
        # suspect puts both (D60): "the cufflink under the desk is Enzo's" is the cufflink, with
        # Nico's pair beside it. Only for breaking; what counts as shown stays what was picked.
        weighed = list(dict.fromkeys(presented + [i for p in presented for i in case.PARTS.get(p, ())
                                                  if self.state.has(i) and case.ITEMS[i].get("by") != suspect]))
        for layer in sheet["layers"]:
            if layer["id"] in st.unlocked or not all(r in st.unlocked for r in layer["requires"]):
                continue
            for alt in layer["alts"]:
                # `shown`: things that must already have been put to this suspect, or are now.
                if (any(i in weighed for i in alt["present"])
                        and all(self.state.has(h) for h in alt.get("holding", []))
                        and all(i in st.shown or i in weighed for i in alt.get("shown", []))):
                    beat.update(beat="crack", layer=layer)
                    break
            if beat["layer"]:
                break
        if beat["beat"] == "talk":
            if presented:
                beat["beat"] = "evidence"
            elif unbacked:
                beat["beat"] = "bluff"

        # A question that takes a still-hidden secret for granted ("when you left the study...").
        beat["premise"] = None
        if beat["beat"] != "crack" and voice.PRESUPPOSES.search(text):
            for layer in sheet["layers"]:
                if layer["id"] not in st.unlocked and layer.get("premise") and rx(layer["premise"]).search(text):
                    beat["premise"] = layer["id"]
                    break

        # A line that puts something still hidden to the suspect ("You were in the study,
        # weren't you?"): turned into their own mouth it would be a leak. The reply is watched
        # for giving way; see guard.SpeechStream.claim. A layer's broad `premise` words count
        # only where the question already takes the secret for granted (beat["premise"]):
        # "Is that Cuoio Nero you're wearing?" must be free to get a plain yes, so the words
        # count only in a line that puts them as fact (a tag question, a statement about "you").
        beat["touches"] = None
        if beat["beat"] != "crack":
            mine = voice.as_their_own(text)
            beat["touches"] = beat["premise"] or next(
                (l["id"] for l in sheet["layers"] if l["id"] not in st.unlocked
                 and (any(rx(p).search(mine) for p in l["leak"])
                      or (l.get("premise") and voice.puts_as_fact(text) and rx(l["premise"]).search(text)))), None)
            # ... or that places or clears another guest ("Enzo crossed the terrace. You heard him.").
            if not beat["touches"]:
                beat["touches"] = next(("hearsay:" + r["id"] for r in case.HEARSAY
                                        if suspect not in r["exempt"] and not self.state.has(r["until"])
                                        and r["until"] not in st.unlocked
                                        and any(rx(p).search(text) for p in r["patterns"])), None)
        # A bluff matters to this suspect only if the thing named could break them.
        locked_needs = {i for l in sheet["layers"] if l["id"] not in st.unlocked
                        for alt in l["alts"] for i in alt["present"]}
        beat["bluffs_them"] = bool(set(unbacked) & locked_needs)

        # What is shown this turn counts as shown ("when shown C06" must work on the turn it is
        # shown), and showing the thing itself is a way of asking about it (`show`).
        # A thing whose `asked` words are in the question has been put to this suspect too,
        # quietly: no pressure and no evidence beat (D42, the Assassin's card). Held or not: Enzo
        # may name his card in answer, and the judge asks for the card in the notebook as well.
        beat["asked_about"] = [i for i, item in case.ITEMS.items()
                               if item.get("asked") and rx(item["asked"]).search(text)]
        beat["nudge"] = [v for v in sheet["volunteer"]
                         if v.get("line") and not self.state.has(v["item"])
                         and self.state.when(v.get("when"), suspect, presented)
                         and beat["beat"] in ("talk", "evidence") and not beat["premise"]
                         and (v.get("eager") or rx(v["ask"]).search(text)
                              or any(i in presented for i in v.get("show", [])))]
        # Shown something that breaks nothing and draws out nothing: the suspect looks at it and
        # says what they make of it, once (reactions.py, D60). Not over a trap or a volunteered line.
        beat["take"] = None
        if beat["beat"] == "evidence" and not beat["nudge"] and not beat["premise"]:
            for i in presented:
                line = None if i in st.shown else reactions.take(self.state, suspect, i)
                if line:
                    beat["take"] = {"item": i, "line": line}
                    break
        return beat

    def _apply(self, suspect: str, beat: dict) -> None:
        st = self.state.suspects[suspect]
        for i in beat.get("asked_about", []):       # remembered apart from `shown`: the tray does not dim
            if i not in st.asked:
                st.asked.append(i)
        for i in beat["presented"]:
            if i not in st.shown:
                st.shown.append(i)
        if beat["beat"] == "crack":
            st.unlocked.append(beat["layer"]["id"])
            st.pressure += 25
        elif beat["beat"] == "evidence":
            st.pressure += 5
        elif beat["beat"] == "bluff":
            st.pressure -= 5            # a bluff that fails makes them surer
        elif beat["accused"]:
            st.pressure += 8
        else:
            st.pressure -= 2
        st.pressure = max(0, min(100, st.pressure))

    def _deflection(self, suspect: str, premise: bool = False) -> str:
        st = self.state.suspects[suspect]
        lines = voice.VOICES[suspect]["denials"] if premise else case.SUSPECTS[suspect]["deflections"]
        if any(l in case.TAKES_BACK for l in st.unlocked):
            # Part of the account is gone: a line that stands on "I told you where I was" would
            # take it back in the game's own words.
            lines = [l for l in lines if not rx(case.STANDS_ON_ACCOUNT).search(l)] or lines
        st.deflect_i += 1
        return lines[(st.deflect_i - 1) % len(lines)]

    # ------------------------------------------------------------- turn
    def _from_the_page(self, suspect: str, reason: str, t0: float) -> Iterator[dict]:
        """A line that was not caught, or no line at all: the suspect says a written line and
        nothing else happens. No model, no notebook, no pressure, no minutes of the night, and
        nothing in the transcript. The line is picked in turn, never by what was asked."""
        st = self.state.suspects[suspect]
        if reason == "breath":                  # too short a silence to remark on
            said = ""
        elif reason == "silence":
            st.quiet_n += 1
            said = speech.line(suspect, reason, st.quiet_n - 1) if st.quiet_n <= speech.SILENCE_LINES else ""
        else:
            st.again_i += 1
            said = speech.line(suspect, reason, st.again_i - 1)
        if said:
            self.last_voiced[suspect] = "page"
        register = voice.state_for(st.composure, {})
        v = voice.VOICES[suspect]["states"][register]
        emotion = v["emotion"] if reason in ("silence", "breath") else "puzzled"
        yield {"type": "beat", "beat": "unheard", "layer": None, "register": register, "emotion": emotion,
               "gesture": v["gestures"][0], "pause_ms": 0, "tell": False, "premise": None,
               "presented": [], "unbacked": [], "unheard": reason}
        if said:
            yield {"type": "speech", "text": said}
            yield {"type": "tags", "register": register, "emotion": emotion, "gesture": v["gestures"][0]}
        ms = (time.perf_counter() - t0) * 1000
        yield {"type": "done", "beat": "unheard", "layer": None, "spoken": said, "raw": "", "guarded": False,
               "error": None, "void": True, "unheard": reason, "register": register, "premise": None,
               "first_speech_ms": ms if said else None, "total_ms": ms, "pressure": st.pressure}

    def turn(self, suspect: str, text: str, present=(), heard=None) -> Iterator[dict]:
        t0 = time.perf_counter()
        sheet, st = case.SUSPECTS[suspect], self.state.suspects[suspect]
        text = clean_player_text(text if isinstance(text, str) else "")
        self.pending_accusation = None          # an accusation left half said is over once the talk goes on
        if isinstance(heard, str):
            heard = speech.take(heard)
        note_id = isinstance(heard, dict) and heard.get("source") == "unknown"
        heard = speech.read(heard)              # None: the line was typed, and nothing below applies
        if note_id and not heard and not text:
            # The game sent a spoken turn with no words and a note nobody knows (no recogniser in this
            # build): a silence, never a question for the model.
            yield from self._from_the_page(suspect, "breath", t0)
            return
        if heard:
            if not text and heard["silence_ms"] is not None:
                yield from self._from_the_page(suspect, "silence" if heard["silence_ms"] >= speech.SILENCE_MS else "breath", t0)
                return
            text = speech.repair(text)
        beat = self.resolve(suspect, text, present)
        if heard:
            # Nothing that cannot be taken back hangs on words that may have been mis-heard. So an unsure
            # line that puts a notebook entry to the suspect by its words is asked for again, whether or
            # not it would break them: the rule must not show what they hide. An entry picked from the
            # notebook by hand was not heard at all, and goes through.
            clicked = [i for i in present if isinstance(i, str)] if isinstance(present, (list, tuple)) else []
            by_words = set(beat["presented"]) - set(clicked)
            reason = speech.unheard(text, heard) or ("unclear" if by_words and speech.unsure(heard) else None)
            if reason:
                yield from self._from_the_page(suspect, reason, t0)
                return
            if (heard["interrupted"] and st.history and st.history[-1].get("beat") != "crack"
                    and self.last_voiced.get(suspect) != "page"):       # a written line is not in the transcript
                # The suspect's memory of their own last line is what the detective let them say.
                last = st.history[-1]
                cut = speech.trim(last["reply"], heard["heard_chars"])
                if cut != last["reply"]:
                    last.update(reply=cut, cut=True)
            beat["heard"] = heard
        st.quiet_n = 0                          # the detective spoke: a later silence starts again
        self.last_voiced[suspect] = "turn"
        before = copy.deepcopy(st)      # so a turn the AI service never answered can be taken back
        unlocked_before = list(st.unlocked)
        self._apply(suspect, beat)
        layer = beat["layer"]
        # Face and body for the turn, from the voice bible. `tell` marks a question that
        # touched something the suspect is still lying about.
        cue = voice.cue(suspect, st.composure, unlocked_before, text, beat)
        if heard and not layer and not cue["tell"]:
            cue.update(speech.face(suspect, heard))     # a raised voice is met by a face; a written beat keeps its own

        yield {"type": "beat", "beat": beat["beat"], "layer": layer["id"] if layer else None,
               "register": cue["state"], "emotion": cue["emotion"], "gesture": cue["gesture"],
               "pause_ms": cue["pause_ms"], "tell": cue["tell"], "premise": beat["premise"],
               "presented": beat["presented"], "unbacked": beat["unbacked"],
               **({"tone": heard["tone"]} if heard else {})}

        # A line the model was cued to volunteer and skipped is pressed the next time.
        beat["pressed"] = [v["item"] for v in beat["nudge"] if st.nudged.get(v["item"], 0) >= 1]
        request = build_request(suspect, self.state, text, beat)
        # Risky turns (a bluff, evidence that does not break them, an accusation) are checked
        # whole before a word is spoken; the scripted beat above covers the wait. Ordinary
        # talk and real cracks stream sentence by sentence.
        led = beat["accused"] or bool(voice.LEADS.search(text))
        risky = beat["beat"] in ("bluff", "evidence") or led or bool(beat["premise"])
        claimed = not layer and (beat["touches"] or beat["bluffs_them"] or beat["accused"])
        asked_fixed = [f for f in sheet["fixed"] if not layer and self.state.when(f["when"], suspect)
                       and rx(f["ask"]).search(text)]
        stream = SpeechStream(suspect, self.state, hold=risky and not layer, enabled=self.guard,
                              must_push_back=bool(beat["premise"]), no_agreeing=led and not layer,
                              claim=text if claimed else "", bare=bool(beat["touches"]),
                              fixed=asked_fixed,
                              hidden=[l["premise"] for l in sheet["layers"] if beat["touches"]
                                      and l["id"] not in st.unlocked and l.get("premise")])
        first_ms, error, problem, answered = None, None, None, False

        def speak(sentence):
            nonlocal first_ms
            if first_ms is None:
                first_ms = (time.perf_counter() - t0) * 1000
            return {"type": "speech", "text": sentence}

        try:
            for chunk in self.provider.stream(request):
                answered = True
                for s in stream.feed(chunk):
                    yield speak(s)
                if stream.tripped:
                    break
            for s in stream.finish():
                yield speak(s)
        except ProviderError as e:
            error, problem = f"ProviderError: {e.kind}", e
        except Exception as e:                      # the game must never hang on the model
            error = f"{type(e).__name__}: {e}"

        # The service cannot answer until the player changes something (no key, bad key, no
        # credit, no connection) and it never began to answer: the turn did not happen. Nothing is
        # spoken or learned, and the same question can be asked again once it is fixed.
        if problem is not None and problem.setup and not answered:
            st.__dict__.update(before.__dict__)     # in place: others hold this object
            yield {"type": "problem", **problem.to_dict()}
            yield {"type": "done", "beat": beat["beat"], "layer": None, "spoken": "", "raw": "",
                   "guarded": False, "error": error, "void": True, "first_speech_ms": None,
                   "register": cue["state"], "premise": beat["premise"],
                   "total_ms": (time.perf_counter() - t0) * 1000, "pressure": before.pressure}
            return

        # The turn happened, so it took its minutes of the night (clock.py); what it brings is stamped with the new time.
        clock.spend(self.state, "confront" if beat["presented"] else "question")
        spoken = " ".join(stream.spoken)
        _, tags = parse_tags(stream.raw)
        tripped = stream.tripped

        # Something went wrong: say a safe line instead. On a crack, the written line.
        admitted = bool(layer) and all(rx(p).search(spoken) for p in layer["admit"])
        if layer and not admitted:
            for s in [layer["canon"]]:
                yield speak(s)
            spoken = (spoken + " " + layer["canon"]).strip()
        elif tripped or error or not spoken:
            gave_way = any(v["rule"] in ("conceded_claim", "parroted_claim") for v in tripped)
            changed = next((v["rule"].split(":")[1] for v in tripped if v["rule"].startswith("fixed_changed:")), None)
            plain = beat["beat"] == "talk" and not (beat["accused"] or beat["premise"] or beat["touches"] or led or gave_way)
            if changed:         # the fact itself is the safest line there is
                line = next(f["a"] for f in sheet["fixed"] if f["id"] == changed and self.state.when(f["when"], suspect))
            elif asked_fixed and plain:     # a plain question with a written answer: give it
                line = asked_fixed[0]["a"]
            elif beat.get("take") and not (gave_way or beat["touches"] or beat["accused"] or led):
                line = beat["take"]["line"]     # written for this very moment, and checked (tests/test_reactions.py)
            else:
                line = self._deflection(suspect, premise=bool(beat["premise"]) or gave_way)
            yield speak(line)
            spoken = (spoken + " " + line).strip()
        # No softlock, whatever the model does (the study only opens through T1): a line the
        # suspect was cued to volunteer and that has gone unsaid VOLUNTEER_AFTER times is said
        # from the page, after whatever was spoken, even if that was a safe line.
        forced = []
        if not layer:
            for v in beat["nudge"]:
                if self.state.has(v["item"]):
                    continue
                if not tripped and not error and (v["item"] in tags["clues"] or all(rx(p).search(spoken) for p in v["detect"])):
                    continue
                st.nudged[v["item"]] = st.nudged.get(v["item"], 0) + 1
                if st.nudged[v["item"]] >= VOLUNTEER_AFTER:
                    yield speak(v["line"])
                    spoken = (spoken + " " + v["line"]).strip()
                    forced.append(v["item"])
        if tripped or error:
            st.guard_log.append({"detective": text, "raw": stream.raw, "violations": tripped, "error": error})
            yield {"type": "guard", "violations": tripped, "error": error}
        if problem is not None:                     # passing trouble: the suspect covered, the game may say why
            yield {"type": "problem", **problem.to_dict()}

        # The model's own tags are used only if the face and body rigs know them, and never
        # over a written beat (a crack, a tell) or a line the guard replaced.
        scripted = bool(layer) or cue["tell"] or bool(tripped) or bool(error)
        yield {"type": "tags", "register": cue["state"],
               **(cue_tags(cue) if scripted else voice.clean_tags(suspect, tags, cue))}

        # Gather: the notebook writes itself.
        new, reveals = [], []
        if layer:
            new += [(i, spoken) for i in layer["grants"]]
            reveals += layer["reveals"]
        else:
            for v in sheet["volunteer"]:
                if not self.state.when(v.get("when"), suspect):
                    continue
                told = not tripped and not error and (v["item"] in tags["clues"] or all(rx(p).search(spoken) for p in v["detect"]))
                if v["item"] in forced or told:
                    st.nudged.pop(v["item"], None)
                    # A thing they bring up themselves has been put to them as surely as one the detective
                    # named (D56): Enzo showing his card unasked counts as the card asked about (D42).
                    for i in [v["item"]] + v.get("also", []):
                        if case.ITEMS[i].get("asked") and i not in st.asked:
                            st.asked.append(i)
                    new += [(i, spoken) for i in [v["item"]] + v.get("also", [])]
        for item_id, quote in new:
            entry = self.state.add(item_id, suspect, quote)
            if entry:
                yield {"type": "notebook", "id": entry.id, "title": entry.title, "text": entry.text,
                       "kind": entry.kind, "quote": quote}
        for r in reveals:
            if r not in self.state.flags:
                self.state.flags.append(r)
                yield {"type": "reveal", "id": r}

        st.history.append({"detective": text, "shown": beat["presented"], "reply": spoken,
                           "beat": beat["beat"], "safe_line": bool(tripped or error)})
        self._changed()
        yield {"type": "done", "beat": beat["beat"], "layer": layer["id"] if layer else None,
               "spoken": spoken, "raw": stream.raw, "guarded": bool(tripped), "error": error,
               "register": cue["state"], "premise": beat["premise"],
               "first_speech_ms": first_ms, "total_ms": (time.perf_counter() - t0) * 1000,
               "pressure": st.pressure}

    def say(self, suspect: str, text: str, present=(), heard=None) -> dict:
        """Run a whole turn and collect it. For tests, the CLI and QA."""
        events = list(self.turn(suspect, text, present, heard=heard))
        done = events[-1]
        return {**done, "events": events,
                "notebook": [e["id"] for e in events if e["type"] == "notebook"],
                "reveals": [e["id"] for e in events if e["type"] == "reveal"]}

    # ------------------------------------------------- gather and connect
    def observe(self, item_id: str) -> dict:
        """The player looks at something in the villa."""
        self.pending_accusation = None
        rule = case.OBSERVE.get(item_id) if isinstance(item_id, str) else None
        if rule is None:
            return {"ok": False, "why": "not something to look at"}
        if not all(self.state.token_true(n, "lucia") for n in rule.get("needs", [])):
            if "otherwise" not in rule:
                return {"ok": False, "why": "not reachable yet"}
            if not self.state.has(rule["otherwise"]):
                clock.spend(self.state, "look")
            self.state.add(rule["otherwise"], "look")
            self._changed()
            return {"ok": True, "added": [rule["otherwise"]]}
        self.state.notebook.pop(rule.get("otherwise", ""), None)
        if any(not self.state.has(i) for i in [item_id] + rule.get("also", [])):
            clock.spend(self.state, "look")         # a first close look takes its minutes; looking again is free
        added = [i for i in [item_id] + rule.get("also", []) if self.state.add(i, "look")]
        self._changed()
        return {"ok": True, "added": added}

    def link(self, a: str, b: str) -> dict:
        """The player connects two notebook lines. A good connection writes a new
        line in the notebook: a contradiction to confront someone with, or a
        deduction. A wrong one costs nothing and says nothing."""
        self.pending_accusation = None
        if not (isinstance(a, str) and isinstance(b, str)) or a == b or not (self.state.has(a) and self.state.has(b)):
            return {"ok": False, "why": "both must be in the notebook"}
        for l in case.LINKS:
            if set(l["pair"]) == {a, b}:
                if not self.state.has(l["grants"]):
                    clock.spend(self.state, "connect")
                entry = self.state.add(l["grants"], "link")
                self._changed()
                item = case.ITEMS[l["grants"]]
                return {"ok": True, "added": l["grants"], "new": entry is not None,
                        "title": item["title"], "text": item["text"], "kind": item["kind"]}
        return {"ok": False, "why": "these two do not connect"}

    # ----------------------------------------------------------- accuse
    def accuse(self, accused: str, text: str, attached=()) -> dict:
        """The player names the killer and says how, when and why. See accusation.py."""
        before = len(self.state.accusations)
        self.pending_accusation = None          # whatever was being said aloud is over
        verdict = accusation.accuse(self.state, accused, text, attached, provider=self.judge or None)
        if len(self.state.accusations) != before:       # counted: the retry is spent, or the night is over
            self._changed()
        return verdict

    def hear_accusation(self, text: str, heard=None, attached=(), begin: bool = False) -> dict:
        """The accusation, said aloud. One call per thing the detective says; the answer's `step`
        tells the game what to show, and `say` is the line to show (data/story/ui_text.json):

            again    it was not caught, or a yes was not heard clearly; nothing changed
            who      no one name could be made out
            why      a name, but not yet the how, when and why
            confirm  the name and the words as heard, read back: "yes" makes it count
            dropped  the detective said "not yet"; nothing was said in front of anyone
            verdict  it was said: the fields of `accuse` follow
            refused  `accuse` would not take it (too short, the night is over): `why`

        Nothing counts until a clear "yes" to `confirm`, and a yes is only a yes when it is the
        whole of what was said: an accusation cannot be taken back and a name is easy to mis-hear.
        The detective may speak in several breaths: the words add up until then. Who is accused is
        still one plain name, never the judge's reading. `begin`: the game has just opened the
        accusation, so anything left from before is thrown away. A half-said accusation is also
        over as soon as the detective does anything else, or another night is opened."""
        if self.state.case_closed:
            return {"step": "refused", "why": "the case is closed", "say": ""}
        pending = self.pending_accusation
        if begin or (pending and pending["night"] != self.state.token):
            pending = self.pending_accusation = None
        note = speech.read(heard) or {"confidence": None, "partial": False}
        # No end marks are guessed here: the judge reads a question as a question, and a claim made in
        # two breaths is still one sentence.
        text = speech.repair(accusation.clean(text if isinstance(text, str) else ""), marks=False)
        if speech.unheard(text, note):
            return {"step": "again", "say": speech.ui("accuse.spoken.again"), **self._pending_view()}
        answer = speech.yes_no(text)
        if answer == "no":
            self.pending_accusation = None
            return {"step": "dropped", "say": speech.ui("accuse.spoken.dropped")}
        if answer == "yes":
            if not (pending and pending["ready"]):          # a yes to nothing
                step = "who" if not (pending and pending["accused"]) else "why"
                name = speech.name_of(pending["accused"]) if step == "why" else ""
                return {"step": step, "say": speech.ui("accuse.spoken." + step, name=name), **self._pending_view()}
            if speech.unsure(note):
                return {"step": "again", "say": speech.ui("accuse.spoken.again"), **self._pending_view()}
            verdict = self.accuse(pending["accused"], pending["text"], pending["attached"] or attached)
            if not verdict.get("ok") or (verdict.get("judge_error") and verdict.get("judged_by") == "rules"):
                self.pending_accusation = pending           # nothing was counted: it need not be said again
                return {"step": "refused", "say": "", **verdict}
            return {"step": "verdict", "say": "", **verdict}
        pending = pending or {"accused": None, "text": "", "ready": False, "attached": [], "night": self.state.token}
        if attached:
            pending["attached"] = list(attached)
        if pending["accused"] is None:
            named = speech.accused_in(text)
            pending["accused"] = named[0] if len(named) == 1 else None
        else:
            # A name inside the reasoning ("Lucia saw him") does not replace the one already given. Only a
            # plain act of naming does; anything that merely sounds like a second name is asked about.
            strong, loose = speech.accused_in(text, strong=True), speech.accused_in(text, lone=False)
            if len(strong) == 1:
                pending["accused"] = strong[0]
            elif strong or any(n != pending["accused"] for n in loose):
                pending["accused"] = None
        pending["text"] = (pending["text"] + " " + text).strip()[-accusation.MAX_CHARS:]
        pending["ready"] = False
        self.pending_accusation = pending
        if not pending["accused"]:
            return {"step": "who", "say": speech.ui("accuse.spoken.who"), **self._pending_view()}
        name = speech.name_of(pending["accused"])
        if speech.reasoning_words(pending["text"]) < speech.WHY_WORDS:
            return {"step": "why", "say": speech.ui("accuse.spoken.why", name=name), **self._pending_view()}
        pending["ready"] = True
        last = bool(self.state.accusations)
        return {"step": "confirm", "say": speech.ui("accuse.spoken.confirm_last" if last else "accuse.spoken.confirm", name=name),
                **self._pending_view()}

    def _pending_view(self) -> dict:
        p = self.pending_accusation or {}
        return {"accused": p.get("accused"), "text": p.get("text", "")}

    def silence(self) -> dict:
        """Dawn, and the player will not name anyone: the night ends as "Not enough"."""
        before = len(self.state.accusations)
        self.pending_accusation = None
        verdict = accusation.silence(self.state)
        if len(self.state.accusations) != before:       # the night is over: its save goes (saves.py)
            self._changed()
        return verdict

    def grant(self, *item_ids: str) -> None:
        """Put items straight into the notebook (stubs for M4, test setup)."""
        for i in item_ids:
            self.state.add(i, "given")
