"""The light and the air of the night (tools/suspect_brain/atmosphere.py, data/night/atmosphere.json,
tools/unreal/night/; guide docs/NIGHT_LIGHT.md).

What these prove: the data is whole and agrees with the level's build scripts at 23:10, with the clock
and with the story's captions; every hour stays inside the performance budget; the helper sends each
change once, through the real server; the editor script tags what the rows name (against the stand-in
for Unreal in tests/rooms/fake_unreal.py); and the game's graph reads every row with enough fields.
What they do not prove: how any of it looks or sounds, or that the graph compiles in Unreal 5.9."""
import json
import math
import re
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from tools.suspect_brain import Engine, atmosphere as air, clock, server
from tools.suspect_brain.providers import make
from tools.suspect_brain.state import GameState

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "rooms"))
import fake_unreal as fu          # noqa: E402
import test_rooms as rooms        # noqa: E402

NIGHT_SCRIPT = str(ROOT / "tools" / "unreal" / "night" / "place_night.py")
EVERY_FIVE = range(0, clock.NIGHT + 1, 5)
T = clock.minutes_at


def data():
    return air.load()


def level(installed="all", audio=True):
    """A fresh stand-in level with everything the build scripts make, and (if audio) the sound that
    place_audio.py and import_audio.py would have put in it."""
    w, _ = rooms.build(installed)
    w = _copy(w)
    if audio:
        u = fu.make(w)
        for label in ("Amb_Sea", "Amb_Wind", "SFX_Lamp_Moths"):
            a = u.get_editor_subsystem(u.EditorActorSubsystem).spawn_actor_from_class(u.AmbientSound, fu.Vector(0, 0, 0))
            a.set_actor_label(label)
            a.set_folder_path("Audio" if label.startswith("Amb_") else "Audio/Sourced")
        for s in air._named(data()["spots"]).values():
            for sound in s["sounds"]:
                w.created.add("/Game/Nocturne/Audio/%s/%s" % (s["folder"], sound))
        a = u.get_editor_subsystem(u.EditorActorSubsystem).spawn_actor_from_class(u.StaticMeshActor, fu.Vector(0, 0, -200))
        a.set_actor_label("Stars")                  # the star dome of tools/unreal/beauty_pass.py
        a.set_folder_path("Beauty/Sky")
    return w


def _copy(w):
    import copy
    c = fu.World(w.installed)
    c.created = set(w.created)
    c.actors = [copy.copy(a) for a in w.actors]
    for a in c.actors:
        a.props = dict(a.props)
        a.loc, a.scale, a.rot = copy.copy(a.loc), copy.copy(a.scale), copy.copy(a.rot)
        a.static_mesh_component = copy.copy(a.static_mesh_component)
        a.static_mesh_component.props = dict(a.static_mesh_component.props)
        a.light_component = a.point_light_component = a.component = a.audio_component = a.static_mesh_component
    return c


def place(w):
    return json.loads(fu.run(w, [NIGHT_SCRIPT], {"SAVE": False, "REPO": str(ROOT)}))


def tags(w):
    out = {}
    for a in w.actors:
        for t in a.tags:
            out.setdefault(str(t), []).append(a)
    return out


class TheData(unittest.TestCase):
    def test_every_curve_runs_forward_through_the_night(self):
        for name, points in data()["curves"].items():
            times = [m for m, _ in points]
            self.assertEqual(times, sorted(set(times)), name)
            self.assertTrue(0 <= times[0] and times[-1] <= clock.NIGHT, name)
            kinds = {type(v) for _, v in points}
            self.assertEqual(len(kinds), 1, name)
            for _, v in points:
                for x in (v if isinstance(v, tuple) else (v,)):
                    self.assertTrue(math.isfinite(x), name)

    def test_colours_are_read_as_linear_light(self):
        self.assertEqual(air.linear("#000000"), (0.0, 0.0, 0.0))
        self.assertEqual(air.linear("#FFFFFF"), (1.0, 1.0, 1.0))
        self.assertAlmostEqual(air.linear("#808080")[0], 0.2158, places=3)

    def test_the_night_opens_exactly_as_the_level_is_built(self):
        b = data()["built"]
        self.assertEqual(air.at("moon_pitch", 0), b["moon"]["pitch"])
        self.assertEqual(air.at("moon_yaw", 0), b["moon"]["yaw"])
        self.assertEqual(air.at("moon_lux", 0), b["moon"]["lux"])
        for got, want in zip(air.at("moon_colour", 0), b["moon"]["colour_linear"]):
            self.assertAlmostEqual(got, want, delta=0.01)
        self.assertEqual(air.at("fog_density", 0), b["fog_density"])
        self.assertEqual(air.at("sea_tint", 0), air.linear(b["sea_tint"]))
        self.assertEqual(air.at("sky_tint", 0), (1.0, 1.0, 1.0))
        self.assertEqual((air.at("grade_deep", 0), air.at("grade_grey", 0)), (0.0, 0.0))
        for bed in air._named(data()["beds"]).values():
            self.assertEqual(air.at(bed["level"], 0), 1.0)
        for c in air.candles(0):
            self.assertTrue(c["lit"])
            self.assertEqual((c["burned"], c["wax_down"], c["flame_down"], c["flame"]), (0.0, 0.0, 0.0, 1.0))
        self.assertEqual(air.glows(0), {k: v["cd"] for k, v in air._named(data()["candles"]["lights"]).items()})

    def test_built_is_what_the_build_scripts_make(self):
        w, _ = rooms.build("all")
        by = {a.label: a for a in w.actors}
        b = data()["built"]
        moon = by["Moon"]
        self.assertEqual((moon.rot.pitch, moon.rot.yaw, moon.light_component.intensity), (b["moon"]["pitch"], b["moon"]["yaw"], b["moon"]["lux"]))
        self.assertEqual(by["HeightFog"].component.props["fog_density"], b["fog_density"])
        listed = {**air._named(data()["steady"]), **air._named(data()["candles"]["lights"])}
        in_level = {a.label: a for a in w.actors if a.kind in ("PointLight", "SpotLight")}     # a shaded lamp's key is a spot (D52)
        self.assertEqual(set(in_level), set(listed), "a light was added or removed: list it in data/night/atmosphere.json")
        for label, light in listed.items():
            self.assertEqual(bool(in_level[label].point_light_component.props.get("cast_shadows")), light["shadows"], label)
        for label, light in air._named(data()["candles"]["lights"]).items():
            self.assertAlmostEqual(in_level[label].point_light_component.intensity, light["cd"], places=3, msg=label)
        for c in data()["candles"]["list"]:
            wax = by[c["wax"]]
            self.assertAlmostEqual(wax.scale.z, c["scale_z"], places=3, msg=c["id"])
            # a taper is modelled 12 cm tall and scaled; a cylinder is 100 cm tall and scaled
            self.assertAlmostEqual(c["length_cm"], c["scale_z"] * (12.0 if c["pivot"] == "base" else 100.0), places=2, msg=c["id"])
            for f in c["flames"]:
                self.assertTrue(f in by, f)
            self.assertTrue(c["light"] in in_level, c["id"])

    def test_the_sea_material_has_the_colour_the_night_starts_from(self):
        kit = (ROOT / "tools" / "unreal" / "create_materials.py").read_text(encoding="utf-8")
        self.assertIn("'MI_Sea_Night':        ('%s'" % data()["built"]["sea_tint"], kit)
        self.assertIn("'Tint'", kit)                 # the parameter the game sets


class TheMoon(unittest.TestCase):
    def test_it_moves_too_little_at_a_time_to_see_or_to_cost(self):
        limit = data()["budget"]["moon_step_degrees"]
        most = max(clock.COST.values())
        for m in range(0, clock.NIGHT - most + 1):
            a, b = air.to_moon(m), air.to_moon(m + most)
            angle = math.degrees(math.acos(min(1.0, sum(x * y for x, y in zip(a, b)))))
            self.assertLessEqual(angle, limit, clock.hhmm(m))

    def test_it_crosses_the_south_and_never_sets(self):
        az = [(air.at("moon_yaw", m) + 180.0) % 360.0 for m in EVERY_FIVE]
        self.assertEqual(az, sorted(az))                         # south-east to south-west, never back
        self.assertLess(az[0], 90.0)
        self.assertGreater(az[-1], 90.0)
        for m in EVERY_FIVE:
            self.assertTrue(20.0 <= -air.at("moon_pitch", m) <= 45.0)
            self.assertGreater(air.to_moon(m)[1], 0.5)           # always over the sea, south of the house
        self.assertAlmostEqual(max(-air.at("moon_pitch", m) for m in EVERY_FIVE), -air.at("moon_pitch", T("02:00")))

    def test_its_patch_stays_on_the_study_floor_and_crosses_it(self):
        for m in EVERY_FIVE:
            for x, y in air.moon_patch(m):
                self.assertTrue(630 <= x <= 1400 and -200 <= y <= 400, "%s: (%d, %d)" % (clock.hhmm(m), x, y))
        first, last = air.moon_patch(0), air.moon_patch(clock.LAST_CALL)
        self.assertLess(first[3][0], 932)                        # reaching west of the doors at 23:10 ...
        self.assertGreater(last[2][0], 1088)                     # ... and east of them by six

    def test_the_first_patch_is_the_one_the_room_plan_draws(self):
        tx, ty, tz = air.to_moon(0)
        for got, want in zip((tx, ty, tz), rooms.TO_MOON):
            self.assertAlmostEqual(got, want)

    def test_the_things_the_story_needs_moonlit_stay_moonlit_all_night(self):
        w, _ = rooms.build("all")
        bench = rooms.marks(w)["Mark_Lucia_2249"]
        eye = (bench.loc.x, bench.loc.y, 112.0)
        keep = rooms.TO_MOON
        try:
            for t in ("23:10", "00:00", "01:00", "02:00", "03:00", "04:00", "05:00", "06:00"):
                rooms.TO_MOON = air.to_moon(T(t))
                far = tuple(eye[k] + rooms.TO_MOON[k] * 2500.0 for k in range(3))
                hit = rooms.first_hit(w, eye, far, skip=lambda a: rooms.soft(a) and "Crown" not in a.label)
                self.assertIsNone(hit, "Lucia's bench is out of the moon at %s: %s" % (t, hit))
                # some part of the study floor inside the doors is in the moon
                quad = air.moon_patch(T(t))
                cx, cy = sum(p[0] for p in quad) / 4.0, sum(p[1] for p in quad) / 4.0
                lit = any(rooms._moonlit_in_study(w, cx + dx, cy + dy, 1.0) for dx in (-40, 0, 40) for dy in (-40, 0, 40))
                self.assertTrue(lit, "no moon on the study floor at " + t)
        finally:
            rooms.TO_MOON = keep


class TheCandles(unittest.TestCase):
    def test_they_only_burn_down(self):
        before = air.candles(0)
        for m in range(1, clock.NIGHT + 1):
            now = air.candles(m)
            for a, b in zip(before, now):
                self.assertGreaterEqual(b["burned"], a["burned"])
                self.assertLessEqual(b["flame"], a["flame"])
                self.assertFalse(b["lit"] and not a["lit"], "a dead candle relit")
            before = now

    def test_a_stub_is_always_left_in_the_holder(self):
        for c, spec in zip(air.candles(clock.NIGHT), data()["candles"]["list"]):
            left = spec["length_cm"] * (1.0 - c["burned"])
            self.assertGreaterEqual(left, 1.0, spec["id"])
            self.assertAlmostEqual(c["flame_down"], spec["length_cm"] - left)
            if spec["pivot"] == "centre":       # held by its middle: half the loss is taken off each end, so it is lowered by half
                self.assertAlmostEqual(c["wax_down"], c["flame_down"] / 2.0)
            else:
                self.assertEqual(c["wax_down"], 0.0)

    def test_a_flame_gutters_and_its_light_goes_with_it(self):
        c = next(x for x in data()["candles"]["list"] if x["id"] == "mantel_n_short")
        out, gutter = c["out"], data()["candles"]["gutter_minutes"]
        full = data()["candles"]["lights"]["Candles_Mantel_N"]["cd"]
        self.assertAlmostEqual(air.glows(out - gutter)["Candles_Mantel_N"], full)
        self.assertAlmostEqual(air.glows(out - gutter / 2.0)["Candles_Mantel_N"], full * 2.5 / 3.0)
        self.assertAlmostEqual(air.glows(out)["Candles_Mantel_N"], full * 2.0 / 3.0)
        self.assertTrue(air.candles(out - 1)[2]["lit"])
        self.assertFalse(air.candles(out)[2]["lit"])

    def test_the_candle_light_never_grows(self):
        before = air.glows(0)
        for m in range(1, clock.NIGHT + 1):
            now = air.glows(m)
            for k in now:
                self.assertLessEqual(now[k], before[k] + 1e-9)
            before = now

    def test_the_interview_places_keep_their_light_until_the_last_call(self):
        # the card table candle is Enzo's key light, and each mantel group keeps one flame: no parlor light dies in play
        for m in range(0, clock.LAST_CALL + 1):
            g = air.glows(m)
            for label, light in air._named(data()["candles"]["lights"]).items():
                if light["room"] == "parlor":
                    self.assertGreater(g[label], 0.0, label)
        self.assertEqual(air.glows(clock.LAST_CALL)["Candle_CardTable"], data()["candles"]["lights"]["Candle_CardTable"]["cd"])

    def test_by_four_the_lamps_look_tired(self):
        # the 04:00 caption (scenes.json, HOUR_0400)
        self.assertLess(sum(c["lit"] for c in air.candles(T("04:00"))), len(air.candles(0)))
        self.assertGreater(min(c["burned"] for c in air.candles(T("04:00"))), 0.4)


class TheBudget(unittest.TestCase):
    """docs/PERF_BUDGET.md section 2 and docs/LIGHTING.md, at every hour."""

    def test_no_hour_has_more_lights_than_ten_past_eleven(self):
        start = air.lights_lit(0)
        for m in EVERY_FIVE:
            self.assertLessEqual(set(air.lights_lit(m)), set(start))

    def test_shadow_casting_lights_stay_inside_the_budget(self):
        b = data()["budget"]
        for m in EVERY_FIVE:
            lit = air.lights_lit(m)
            per_room = {}
            for v in lit.values():
                per_room[v["room"]] = per_room.get(v["room"], 0) + v["shadows"]
            self.assertLessEqual(max(per_room.values()), b["shadow_lights_per_room"], clock.hhmm(m))
            self.assertLessEqual(air.worst_view(m), b["shadow_lights_in_view"], clock.hhmm(m))
            plain = sum(1 for v in lit.values() if not v["shadows"] and v["room"] in ("parlor", "terrace"))
            self.assertLessEqual(plain, b["plain_lights_in_view"], clock.hhmm(m))
        self.assertLess(air.worst_view(T("05:00")), air.worst_view(0))          # the night gets cheaper, never dearer

    def test_the_editor_script_adds_no_light_and_moves_nothing(self):
        w = level()
        before = {id(a): (a.kind, a.loc.x, a.loc.y, a.loc.z, a.scale.z, a.hidden, a.static_mesh_component.intensity) for a in w.actors}
        fog = next(a for a in w.actors if a.label == "HeightFog")
        fog_before = dict(fog.component.props)
        place(w)
        self.assertEqual(fog.component.props, fog_before)          # the fog's colour is never written
        new = [a for a in w.actors if id(a) not in before]
        self.assertEqual({a.kind for a in new}, {"PostProcessVolume", "AmbientSound"})
        for a in w.actors:
            if id(a) in before:
                self.assertEqual(before[id(a)], (a.kind, a.loc.x, a.loc.y, a.loc.z, a.scale.z, a.hidden, a.static_mesh_component.intensity), a.label)

    def test_the_grades_leave_exposure_alone_and_sit_under_the_rooms(self):
        for tag, g in air._named(data()["grades"]).items():
            self.assertFalse([k for k in g if "exposure" in k], tag)
            self.assertLess(g["priority"], 1.0)
            self.assertGreater(g["priority"], 0.0)
        w = level()
        place(w)
        for tag, g in air._named(data()["grades"]).items():
            (v,) = tags(w)[tag]
            self.assertEqual((v.props["unbound"], v.props["blend_weight"], v.props["priority"]), (True, 0.0, g["priority"]))

    def test_an_answer_is_small(self):
        most = data()["budget"]["rows_per_answer"]
        self.assertLessEqual(len(air.rows(0)), most)
        s, mem = GameState(), air.Memory(seed=1, now=lambda: 0.0)
        mem.due(s)
        sizes = []
        while s.clock < clock.LAST_CALL:
            s.clock += 2                                   # a question
            sizes.append(len(mem.due(s)))
        self.assertLessEqual(max(sizes), 20)
        self.assertLess(sum(sizes) / len(sizes), 6)
        self.assertLessEqual(sorted(sizes)[len(sizes) // 2], 2)        # most answers carry the moon and little else


class TheHours(unittest.TestCase):
    """The air against the clock and the captions the detective writes (scenes.json, NIGHT_HOURS)."""

    def test_the_grey_comes_with_its_caption_and_not_before(self):
        self.assertEqual(air.at("grade_grey", T("05:00")), 0.0)
        self.assertGreater(air.at("grade_grey", T("05:15")), 0.0)        # "A grey line where the sea ends."
        self.assertGreaterEqual(air.at("grade_grey", T("05:45")), 0.9)   # "The sky is going pale over Capri."
        self.assertEqual(air.at("grade_grey", T("06:00")), 1.0)          # "The parlor in grey light"
        self.assertEqual(air.at("grade_deep", T("05:45")), 0.0)
        self.assertEqual(max(EVERY_FIVE, key=lambda m: air.at("grade_deep", m)), T("04:00"))
        captions = {c["id"]: c["at"] for c in clock.hour_captions()}
        self.assertEqual(captions["HOUR_0515"], T("05:15"))

    def test_sea_and_fog_pale_toward_dawn(self):
        def lum(c):
            return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
        late = [T(t) for t in ("05:00", "05:15", "05:30", "05:45", "06:00", "06:10")]
        for name in ("sea_tint",):
            values = [lum(air.at(name, m)) for m in late]
            self.assertEqual(values, sorted(values), name)
        self.assertGreater(air.at("fog_density", T("05:45")), air.at("fog_density", 0))
        self.assertLess(air.at("moon_lux", T("06:00")), air.at("moon_lux", T("05:00")))
        sea = air.at("sea_tint", T("02:00"))
        self.assertGreater(sea[2], 2 * sea[0])                          # by night the sea is ultramarine (STYLE.md, Look A)

    def test_the_grey_before_dawn_lifts_and_does_not_darken(self):
        # The PC saw 05:45 read darker than 23:10 with a black sky: the moon, the sky's only light, was being
        # dimmed, and the grey grade only took colour out. So: the sky itself brightens from five, the moon
        # is not dimmed below what the sky needs, and the grey grade has a lift of its own.
        self.assertEqual(air.dome(0), (1.0, 1.0, 1.0))                  # 23:10 is the level as built
        self.assertEqual(tuple(data()["built"]["dome"]), air.dome(0))
        for m in EVERY_FIVE:
            if m <= T("05:00"):
                self.assertEqual(air.dome(m), (1.0, 1.0, 1.0), clock.hhmm(m))
        late = [T(t) for t in ("05:00", "05:15", "05:30", "05:45", "06:00", "06:10")]
        gains = [air.at("dome_gain", m) for m in late]
        self.assertEqual(gains, sorted(gains))
        self.assertGreaterEqual(air.at("dome_gain", T("05:45")), 3.0)
        r, g, b = air.dome(T("05:45"))
        self.assertTrue(r > g > b)                                      # toward grey: a moonlit sky is blue, so blue is raised least
        self.assertLessEqual(r, 8.0)
        for m in late:                                                  # sky brightness follows the moon's strength times the dome
            self.assertGreaterEqual(air.at("moon_lux", m), 1.0, clock.hhmm(m))
            self.assertGreater(air.at("moon_lux", m) * min(air.dome(m)), 0.9 * air.at("moon_lux", 0), clock.hhmm(m))
        grey = data()["grades"]["NIGHT_GRADE_GREY"]
        self.assertTrue(all(1.05 < x <= 1.3 for x in grey["color_gain"][:3]))
        self.assertTrue(all(0.0 < x <= 0.03 for x in grey["color_offset"][:3]))
        self.assertNotIn("auto_exposure_bias", grey)                    # exposure stays locked per room (STYLE.md section 2)
        self.assertNotIn("color_gain", data()["grades"]["NIGHT_GRADE_DEEP"])
        graph = (ROOT / "tools" / "unreal" / "night" / "bp_gamemode_night.dsl").read_text(encoding="utf-8")
        self.assertIn("SkyAtmosphereComponent.SetSkyLuminanceFactor", graph)
        self.assertIn('"dome"', graph)

    def test_no_light_is_ever_red(self):
        # STYLE.md: red is the scarf, the lipstick and the bougainvillea. LIGHTING.md: no red light, ever.
        for m in EVERY_FIVE:
            for name in ("moon_colour", "sky_tint", "sea_tint"):
                r, g, b = air.at(name, m)
                self.assertLessEqual(r, 1.12 * max(g, b), "%s at %s" % (name, clock.hhmm(m)))

    def test_the_sky_light_is_left_to_the_clock_and_the_dawn_to_its_sequences(self):
        kinds = {r[0] for r in air.rows(T("05:45"))}
        self.assertEqual(kinds, {"moon", "glow", "candle", "grade", "fog", "skytint", "dome", "sea", "bed", "show"})
        graph = (ROOT / "tools" / "unreal" / "night" / "bp_gamemode_night.dsl").read_text(encoding="utf-8")
        self.assertNotIn("SkyLightComponent.SetIntensity", graph)       # ApplyNight's (bp_gamemode_clock.dsl)
        self.assertNotIn("Dawn_Sun", graph)
        self.assertNotIn("NIGHT_CRICKETS", json.dumps(air.rows(200)))
        s = GameState()
        s.clock = 400.0
        s.accusations.append({"outcome": "truth"})
        self.assertTrue(s.case_closed)
        self.assertNotIn("fog_colour", data()["curves"])                # the fog's colour is the sky's own doing

    def test_the_endings_do_not_play_under_the_nights_grade(self):
        # the dawn sequences key the sun, the moon and the sky light and nothing else (build_sequences.py)
        seq = (ROOT / "tools" / "unreal" / "build_sequences.py").read_text(encoding="utf-8")
        self.assertNotIn("blend_weight", seq.lower())
        for verdict_at in ("04:00", "06:00"):
            s, mem = GameState(), air.Memory(seed=1, now=lambda: 0.0)
            s.clock = float(T(verdict_at))
            before = {air._key(r): r for r in mem.due(s)}
            self.assertGreater(float(before[("grade", "NIGHT_GRADE_DEEP" if verdict_at == "04:00" else "NIGHT_GRADE_GREY")][2]), 0.9)
            s.accusations.append({"outcome": "truth"})
            last = mem.due(s)
            got = {air._key(r): r for r in last}
            for grade in ("NIGHT_GRADE_DEEP", "NIGHT_GRADE_GREY"):      # as the game now stands (a grade already off is not sent again)
                self.assertEqual(mem.sent[("grade", grade)][2], "0")
            self.assertIn("grade", {r[0] for r in last})
            self.assertLessEqual({r[0] for r in last}, {"grade", "fog", "skytint", "dome", "sea", "bed", "show"})   # no moon, no candle
            launch = {air._key(r): r for r in air.rows(clock.NIGHT)}
            for key, row in got.items():
                if key[0] != "grade":
                    self.assertEqual(row, launch[key])
            if verdict_at == "04:00":
                self.assertEqual(got[("show", "NIGHT_SHOW_LAMPARE")][2], 0)     # no fishing lamps in the dawn shots
                self.assertEqual(got[("show", "NIGHT_SHOW_STARS")][2], 0)       # and no stars in a dawn sky
            self.assertEqual(mem.due(s), [])                            # once, then the dawn has the light
            self.assertEqual(mem.due(s, walking=True), [])

    def test_the_sounds_follow_the_story(self):
        self.assertGreater(air.at("sea_sound", T("03:00")), air.at("sea_sound", T("01:00")))   # "The sea is louder for it."
        self.assertLess(clock.air(T("03:00"))[0], clock.air(T("01:00"))[0])
        self.assertIsNotNone(air.spot_wait("cicada", T("00:59")))
        self.assertIsNone(air.spot_wait("cicada", T("01:00")))           # STYLE.md 7: cicadas fading after midnight
        self.assertGreater(air.spot_wait("cicada", T("00:30"))[0], air.spot_wait("cicada", 0)[0])
        self.assertIsNone(air.spot_wait("ice", T("01:30")))              # the ice has melted
        self.assertEqual(air.spot_wait("ice", 0), (40.0, 110.0))         # AUDIO_MAP.md
        self.assertEqual(air.spot_wait("shutter", 0), (90.0, 240.0))
        self.assertIsNone(air.spot_wait("shutter", T("04:30")))          # no wind, no knock
        self.assertIsNotNone(air.spot_wait("shutter", T("06:00")))       # the dawn air
        self.assertLess(air.spot_wait("settle", T("04:00"))[1], air.spot_wait("settle", 0)[1])
        self.assertEqual(air.at("moths", T("05:45")), 0.0)
        self.assertFalse(air.at("fishing_lamps", T("05:00")) >= 0.5)     # gone home before the grey
        self.assertTrue(air.at("fishing_lamps", T("04:00")) >= 0.5)

    def test_every_now_and_then_sound_is_in_the_sound_list(self):
        manifest = json.loads((ROOT / "tools" / "unreal" / "audio_manifest.json").read_text(encoding="utf-8"))
        known = {s["name"]: s for s in manifest["sounds"]}
        for name, s in air._named(data()["spots"]).items():
            for sound in s["sounds"]:
                if sound.startswith("SFX_House_Settle"):
                    continue            # cut by hand from SFX_Door_Creaks_RAW (AUDIO_MAP.md): silent until then
                self.assertIn(sound, known, name)
                self.assertEqual(known[sound]["folder"], s["folder"], sound)
        self.assertIn("SFX_Door_Creaks_RAW", known)


class TheGuide(unittest.TestCase):
    def test_the_table_in_the_guide_is_the_data(self):
        guide = (ROOT / "docs" / "NIGHT_LIGHT.md").read_text(encoding="utf-8")
        self.assertIn(air.markdown(), guide, "run python -m tools.suspect_brain.atmosphere and paste the table into docs/NIGHT_LIGHT.md section 2")

    def test_the_times_the_guide_gives_for_the_candles_are_the_data(self):
        guide = (ROOT / "docs" / "NIGHT_LIGHT.md").read_text(encoding="utf-8")
        for c in data()["candles"]["list"]:
            if c["out"] is not None:
                self.assertIn(clock.hhmm(c["out"]), guide, c["id"])
        self.assertTrue((ROOT / "docs" / "rooms" / "night_hours.png").exists())


class WhatIsSent(unittest.TestCase):
    def setUp(self):
        self.t = 0.0
        self.mem = air.Memory(seed=7, now=lambda: self.t)
        self.s = GameState()

    def test_everything_once_then_only_what_changes(self):
        first = self.mem.due(self.s)
        self.assertEqual(first, air.rows(0))
        self.assertEqual(self.mem.due(self.s), [])
        self.s.clock = 2.0
        second = self.mem.due(self.s)
        self.assertIn("moon", {r[0] for r in second})
        self.assertLess(len(second), len(first))
        self.assertEqual(self.mem.due(self.s), [])

    def test_a_candle_is_told_how_much_further_to_go_down(self):
        down = {}
        self.mem.due(self.s)
        for minute in list(range(3, clock.LAST_CALL, 3)) + [clock.LAST_CALL]:
            self.s.clock = float(minute)
            for r in self.mem.due(self.s):
                if r[0] == "candle":
                    self.assertGreaterEqual(float(r[3]), 0.0)
                    self.assertGreaterEqual(float(r[4]), 0.0)
                    down[r[1]] = (down.get(r[1], (0, 0))[0] + float(r[3]), down.get(r[1], (0, 0))[1] + float(r[4]))
        for c in air.candles(clock.LAST_CALL):
            self.assertAlmostEqual(down[c["index"]][0], c["wax_down"], delta=0.051)
            self.assertAlmostEqual(down[c["index"]][1], c["flame_down"], delta=0.051)

    def test_fresh_sends_the_whole_hour_from_where_the_level_starts(self):
        self.s.clock = 300.0
        self.mem.due(self.s)
        self.assertEqual(self.mem.due(self.s), [])
        again = self.mem.due(self.s, fresh=True)
        self.assertEqual(again, air.rows(300))              # the whole distance again: the level is as built
        self.assertEqual([r[5] for r in again if r[0] == "candle"].count(0), 1)

    def test_a_continued_night_is_sent_whole(self):
        e = Engine(make("mock"))
        e.state.clock = 250.0
        self.assertEqual(len(air.memory(e).due(e.state)), len(air.rows(250)))
        self.assertEqual(air.memory(e).due(e.state, walking=False), [])
        air.forget(e)
        self.assertEqual(len(air.memory(e).due(e.state, walking=False)), len(air.rows(250)))

    def test_now_and_then_sounds_come_in_their_own_time(self):
        self.mem.due(self.s)                                  # the first asking only sets the waits
        heard = []
        for second in range(2, 3600, 2):                      # an hour of real time standing on the terrace at 23:10
            self.t = float(second)
            heard += [(second, r[1], r[2]) for r in self.mem.due(self.s) if r[0] == "spot"]
        names = {tag.rsplit("_", 1)[0] for _, tag, _ in heard}
        self.assertEqual(names, {"NIGHT_SPOT_SHUTTER", "NIGHT_SPOT_DOOR_CREAK", "NIGHT_SPOT_ICE", "NIGHT_SPOT_CICADA", "NIGHT_SPOT_SETTLE"})
        ice = [t for t, tag, _ in heard if tag.startswith("NIGHT_SPOT_ICE")]
        for a, b in zip(ice, ice[1:]):
            self.assertTrue(40 <= b - a <= 112)
        self.assertGreater(len({tag for _, tag, _ in heard if "SHUTTER" in tag}), 1)      # not the same knock every time
        valid = {air.spot_tag(n, k) for n, s in air._named(data()["spots"]).items() for k in range(len(s["sounds"]))}
        self.assertLessEqual({tag for _, tag, _ in heard}, valid)

    def test_none_while_the_player_is_busy_and_none_at_the_wrong_hour(self):
        self.mem.due(self.s)
        self.t = 100000.0
        self.assertEqual([r for r in self.mem.due(self.s, walking=False) if r[0] == "spot"], [])
        self.s.clock = float(T("04:30"))
        self.mem.due(self.s)
        got = []
        for second in range(0, 4000, 2):
            self.t = 100000.0 + second
            got += [r[1] for r in self.mem.due(self.s) if r[0] == "spot"]
        self.assertTrue(got)
        self.assertEqual({g.rsplit("_", 1)[0] for g in got}, {"NIGHT_SPOT_SETTLE"})          # dead calm, the ice melted, the cicadas asleep

    def test_a_missing_or_damaged_data_file_never_stops_the_clock(self):
        keep_data, keep_path = air._DATA, air.DATA
        try:
            for bad in ("", "{", '{"curves": {}}'):
                with tempfile.TemporaryDirectory() as tmp:
                    air._DATA, air.DATA = None, Path(tmp) / "atmosphere.json"
                    if bad:
                        air.DATA.write_text(bad, encoding="utf-8")
                    self.assertEqual(air.Memory(seed=1).due(GameState()), [])
        finally:
            air._DATA, air.DATA = keep_data, keep_path
        self.assertTrue(air.Memory(seed=1).due(GameState()))

    def test_a_long_talk_does_not_end_with_every_sound_at_once(self):
        self.mem.due(self.s)
        for second in range(2, 20, 2):
            self.t = float(second)
            self.mem.due(self.s)
        owed = dict(self.mem.next)
        for second in range(20, 1200, 2):                     # twenty minutes in an interview
            self.t = float(second)
            self.assertEqual([r for r in self.mem.due(self.s, walking=False) if r[0] == "spot"], [])
        self.t = 1200.0
        self.assertEqual([r for r in self.mem.due(self.s) if r[0] == "spot"], [])
        for name, when in owed.items():
            self.assertAlmostEqual(self.mem.next[name], when + 1200.0 - 18.0)

    def test_a_data_file_tuned_wrong_by_hand_never_stops_the_clock_or_loses_a_row(self):
        import copy
        good = air.load()
        try:
            for breakage in (lambda d: d.__setitem__("spots", []), lambda d: d.__setitem__("beds", [1]),
                             lambda d: d["spots"]["ice"].__setitem__("sounds", []), lambda d: d["curves"].pop("wind")):
                bad = copy.deepcopy(good)
                breakage(bad)
                mem = air.Memory(seed=1, now=lambda: 1e6)
                mem.next = {"ice": 0.0, "shutter": 0.0}
                air._DATA = bad
                self.assertEqual(mem.due(GameState()), [])
                self.assertEqual((mem.sent, mem.down), ({}, {}))      # nothing was marked as sent
                air._DATA = good
                self.assertEqual([r for r in mem.due(GameState()) if r[0] != "spot"], air.rows(0))
        finally:
            air._DATA = good

    def test_no_field_can_break_the_line(self):
        for m in (0, 133, 300, 420):
            for row in air.rows(m):
                for f in row:
                    self.assertNotRegex(str(f), r"[<>\s]")


class Door(unittest.TestCase):
    """Through the real server, as the game asks."""

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        old = (server.PROVIDER, server.GAMES, server.SAVES)
        server.PROVIDER, server.GAMES = make("mock"), {}
        self.addCleanup(lambda: setattr(server, "PROVIDER", old[0]) or setattr(server, "GAMES", old[1])
                        or setattr(server, "SAVES", old[2]))
        server.start_saving(Path(d.name) / "Nocturne" / "save.json")
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        self.url = f"http://127.0.0.1:{httpd.server_port}"

    def ask(self, query):
        with urllib.request.urlopen(urllib.request.Request(self.url + "/bp/clock?" + query, data=b""), timeout=5) as r:
            return [row.split("<t>") for row in r.read().decode().split("<br>")]

    def test_before_a_night_exists_the_level_is_left_as_built(self):
        self.assertEqual([r[0] for r in self.ask("game=g&x=0&y=0&walking=1&fresh=1")], ["clock"])

    def test_the_hour_rides_on_the_clocks_answer(self):
        e = server.game("g")
        e.observe("C01")                                        # a first look: two minutes, and now there is a night
        rows = self.ask("game=g&x=0&y=0&walking=1&fresh=1")
        self.assertEqual(rows[0][0], "clock")
        sent = [r for r in rows if r[0] not in ("clock", "chime", "strike", "caption")]
        self.assertEqual([tuple(r) for r in sent], [tuple(str(f) for f in row) for row in air.rows(e.state.clock)])
        again = self.ask("game=g&x=0&y=0&walking=1&fresh=0")
        self.assertEqual([r[0] for r in again if r[0] != "spot"], ["clock"])
        e.state.clock = 200.0
        kinds = {r[0] for r in self.ask("game=g&x=0&y=0&walking=0")}
        self.assertIn("moon", kinds)                            # the light follows in an interview too; only spots wait
        self.assertEqual(len([r for r in self.ask("game=g&x=0&y=0&fresh=1") if r[0] == "candle"]), len(data()["candles"]["list"]))

    def test_nothing_is_sent_over_a_suspects_answer(self):
        e = server.game("g")
        e.observe("C01")
        e.state.clock = 200.0
        got = []
        t = threading.Thread(target=lambda: (e.busy.acquire(), got.append(self.ask("game=g&x=0&y=0&fresh=1")), e.busy.release()))
        # the lock is re-entrant per thread, so hold it from a second thread while the request comes in on a third
        hold, go = threading.Event(), threading.Event()

        def answering():
            with e.busy:
                hold.set()
                go.wait(5)
        a = threading.Thread(target=answering)
        a.start()
        hold.wait(5)
        rows = self.ask("game=g&x=0&y=0&fresh=1")
        go.set()
        a.join()
        del t, got
        self.assertEqual([r[0] for r in rows], ["clock"])
        self.assertIn("moon", {r[0] for r in self.ask("game=g&x=0&y=0&fresh=1")})


class TheEditorScript(unittest.TestCase):
    def test_it_tags_everything_the_rows_name(self):
        w = level()
        report = place(w)
        self.assertEqual(report["problems"], [])
        have = tags(w)
        for m in (0, T("03:00"), T("06:00")):
            for row in air.rows(m):
                if row[0] in ("glow", "grade", "bed", "show"):
                    self.assertIn(row[1], have, row)
                if row[0] == "candle":
                    self.assertEqual(len(have["NIGHT_WAX_%d" % row[1]]), 1)
                    flames = sorted(a.label for a in have["NIGHT_FLAME_%d" % row[1]])
                    bead = data()["candles"]["list"][row[1]]["flames"][0]
                    self.assertIn(flames, ([bead], [bead, bead + "_VFX"]))           # the bead, and its Vefects twin where one was made
        self.assertEqual([a.label for a in have["NIGHT_MOON"]], ["Moon"])
        self.assertEqual(sorted(a.label for a in have["NIGHT_SEA"]), ["Sea", "Sea_Far"])
        for name, s in air._named(data()["spots"]).items():
            for k in range(len(s["sounds"])):
                (a,) = have[air.spot_tag(name, k)]
                self.assertEqual((a.loc.x, a.loc.y, a.loc.z), tuple(s["at"]))
                self.assertIs(a.audio_component.props["auto_activate"], False)
        for a in have["NIGHT_SHOW_LAMPARE"]:
            self.assertTrue(a.label.startswith("Lampara_"))
        self.assertEqual(len(have["NIGHT_SHOW_LAMPARE"]), 18)
        self.assertEqual([a.label for a in have["NIGHT_SHOW_STARS"]], ["Stars"])

    def test_the_stars_are_out_all_night_and_gone_before_the_grey_and_a_level_without_them_is_no_problem(self):
        self.assertTrue(air.at("stars", 0) >= 0.5 and air.at("stars", T("05:15")) >= 0.5)
        self.assertFalse(air.at("stars", T("05:30")) >= 0.5)
        report = place(level(audio=False))
        self.assertFalse([p for p in report["problems"] if "Stars" in p], "the star dome is optional: the pass may not have run")

    def test_what_the_hour_moves_is_made_movable_and_nothing_else(self):
        w = level()
        already = {a.label for a in w.actors if "mobility" in a.static_mesh_component.props}
        place(w)
        moved = {a.label for a in w.actors if "mobility" in a.static_mesh_component.props} - already
        want = {"Moon"} | {c["wax"] for c in data()["candles"]["list"]} | {f for c in data()["candles"]["list"] for f in c["flames"]}
        self.assertEqual(moved, want)

    def test_running_it_again_changes_nothing(self):
        w = level()
        one = place(w)
        n = len(w.actors)
        two = place(w)
        self.assertEqual((one["made"], sorted(one["tagged"])), (two["made"], sorted(two["tagged"])))
        self.assertEqual(len(w.actors), n)
        for a in w.actors:
            self.assertEqual(len(a.tags), len(set(str(t) for t in a.tags)), a.label)

    def test_it_keeps_the_clocks_own_tags(self):
        w = level()
        a = next(x for x in w.actors if x.label == "Amb_Sea")
        a.props["tags"] = [fu.Name("NIGHT_CRICKETS"), fu.Name("NIGHT_BED_OLD")]
        place(w)
        self.assertEqual(sorted(str(t) for t in a.tags), ["NIGHT_BED_SEA", "NIGHT_CRICKETS"])

    def test_a_bare_level_is_reported_not_crashed(self):
        w = level("none", audio=False)
        report = place(w)
        text = " ".join(report["problems"])
        for missing in ("NIGHT_BED_SEA", "SFX_Ice_Settle", "SFX_House_Settle_01"):
            self.assertIn(missing, text)

    def test_in_the_wrong_level_it_makes_and_saves_nothing(self):
        w = fu.World("none")
        report = json.loads(fu.run(w, [NIGHT_SCRIPT], {"SAVE": True, "REPO": str(ROOT)}))
        self.assertEqual(len(report["problems"]), 1)
        self.assertIn("Moon not found", report["problems"][0])
        self.assertEqual((report["made"], report["tagged"], w.actors, w.saved), ([], [], [], 0))

    def test_candles_that_are_not_the_modelled_ones_are_left_alone(self):
        w, _ = rooms.build("all", {"NO_PROP_MESHES": True})       # the mantel tapers are plain cylinders
        w = _copy(w)
        report = place(w)
        have = tags(w)
        for i, c in enumerate(data()["candles"]["list"]):
            if c["id"].startswith("mantel"):
                self.assertNotIn("NIGHT_WAX_%d" % i, have)
                self.assertNotIn("NIGHT_FLAME_%d" % i, have)
                self.assertIn(c["wax"] + " has height scale", " ".join(report["problems"]))
            else:
                self.assertIn("NIGHT_WAX_%d" % i, have)

    def test_a_level_tuned_by_hand_is_noticed(self):
        w = level()
        by = {a.label: a for a in w.actors}
        by["Moon"].rot.yaw = -100.0
        by["Candle_CardTable"].point_light_component.intensity = 9.0
        by["Mantel_Candle_N_0"].scale.z = 0.12
        text = " ".join(place(w)["problems"])
        for word in ("Moon stands at", "Candle_CardTable is 9.00 cd", "Mantel_Candle_N_0 has height scale"):
            self.assertIn(word, text)
        self.assertEqual(by["Mantel_Candle_N_0"].tags, [])


class TheGraph(unittest.TestCase):
    def code(self, *parts):
        return (ROOT / "tools" / "unreal").joinpath(*parts).read_text(encoding="utf-8")

    def test_every_row_is_read_with_enough_fields(self):
        graph = self.code("night", "bp_gamemode_night.dsl")
        self.assertIn('(event `NightRow`', graph)
        self.assertIn('(params (Fields :type "Array of String"))', graph)
        blocks = re.split(r'\n  \(if \(and \(`KismetStringLibrary.EqualEqual_StrStr` nk "', graph)[1:]
        read = {b.split('"')[0]: b for b in blocks}
        s = GameState()
        s.clock = 300.0
        mem = air.Memory(seed=3, now=lambda: 1e9)
        mem.due(s)
        mem.next = {k: 0.0 for k in mem.next}
        rows = air.rows(300) + [r for r in mem.due(s) if r[0] == "spot"]
        self.assertEqual({r[0] for r in rows}, set(read))
        for row in rows:
            block = read[row[0]]
            self.assertIn("(> nn %d)" % (len(row) - 1), block, row[0])
            used = [int(i) for i in re.findall(r"Array_Get` Fields (\d)", block)]
            self.assertEqual(sorted(set(used)), list(range(1, len(row))), row[0])

    def test_the_graph_is_balanced_and_binds_each_name_once(self):
        graph = "\n".join(l.split(";")[0] for l in self.code("night", "bp_gamemode_night.dsl").splitlines())
        self.assertEqual(graph.count("("), graph.count(")"))
        names = re.findall(r"\((?:bind|for) \(?(\w+)", graph)
        self.assertEqual(len(names), len(set(names)))

    def test_the_graph_uses_the_tags_the_script_sets(self):
        graph = self.code("night", "bp_gamemode_night.dsl")
        for tag in ("NIGHT_MOON", "NIGHT_SEA", "NIGHT_WAX_", "NIGHT_FLAME_"):
            self.assertIn('"%s"' % tag, graph)
            self.assertIn(tag, self.code("night", "place_night.py"))
        self.assertIn('"Tint"', graph)

    def test_the_detective_hands_every_row_over_and_says_when_the_level_is_fresh(self):
        det = self.code("clock", "bp_detective_clock.dsl")
        ask = det.split("(event `AskClock`")[1].split("(event ")[0]
        on = det.split("(event `OnClock`")[1].split("(event ")[0]
        self.assertIn('"&fresh=") (`KismetMathLibrary.SelectString` "0" "1" (`self.bNightSeen`))', ask)
        self.assertEqual(ask.count("(") + 1, ask.count(")"))       # the event's own bracket is before the split
        self.assertEqual(ask.count("Concat_StrStr"), 10)
        self.assertIn('(if (`KismetStringLibrary.Contains` Response "<br>moon<t>" false false)\n      (set `self.bNightSeen` true))', on)
        self.assertIn("BP_NocturneGameMode.NightRow` ogm of)", on)
        self.assertEqual(on.count("(") + 1, on.count(")"))
        apply = self.code("clock", "apply_clock.ps1")
        self.assertIn("@($DET,'bNightSeen','Boolean')", apply)
        order = re.search(r"\$order = @\((.*)\)", apply).group(1)
        self.assertLess(order.index("bp_gamemode_clock"), order.index("bp_gamemode_night"))
        self.assertLess(order.index("bp_gamemode_night"), order.index("bp_detective_clock"))
        self.assertTrue((ROOT / "tools" / "unreal" / "night" / "bp_gamemode_night.dsl").exists())
        # a game mode graph that was refused stops the detective's graph being written over a working clock
        self.assertIn("$failed = $true", apply)
        self.assertIn("if($failed -and $o[1] -eq $DET)", apply)


if __name__ == "__main__":
    unittest.main()
