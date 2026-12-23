"""Rules with made-up detections: exact times, no camera, no models. Frame 1000x600, pond in the middle."""
import numpy as np
import pytest

from pond_guard.config import ConfigFile
from pond_guard.rules import Rules
from pond_guard.motion import Blob

W, H = 1000, 600
WATER = np.zeros((H, W), np.uint8)
WATER[180:420, 300:700] = 255


@pytest.fixture
def rules(tmp_path):
    return Rules(ConfigFile(tmp_path / "config.json").data["rules"], WATER, W, H)


def person(x, feet_y, posture="up"):
    """Standing 60x180, sitting 90x110 or lying 180x60, with matching shoulders, hips and ankles."""
    w, h = {"up": (60, 180), "sit": (90, 110), "flat": (180, 60)}[posture]
    x0, y0 = x - w / 2, feet_y - h
    points = [[0, 0, 0]] * 17
    if posture == "flat":
        spots = {5: (x0 + 40, feet_y - 30), 11: (x0 + 100, feet_y - 30), 15: (x0 + 170, feet_y - 20)}
    else:
        spots = {5: (x, y0 + h * 0.2), 11: (x, y0 + h * 0.55), 15: (x, feet_y - 4)}
    for i, (px, py) in spots.items():
        points[i] = points[i + 1] = [px, py, 0.9]
    return {"bbox": [x0, y0, w, h], "confidence": 0.9, "keypoints": points}


def play(rules, script, step=0.15):
    """script: (from, to, function of time -> people)."""
    out, t = [], script[0][0]
    while t <= script[-1][1]:
        people = next(f for a, b, f in script if a <= t <= b)(t)
        out += rules.on_people(t, people)
        t = round(t + step, 3)
    return out


def types(events):
    return [e.type for e in events]


def test_fall_alerts_once_after_three_seconds(rules):
    events = play(rules, [(0, 2, lambda t: [person(-150, 400)]), (2, 9, lambda t: [person(-130, 400, "flat")])])
    assert types(events) == ["person_fall"]
    assert 5 <= events[0].t <= 5.6 and events[0].level == "urgent"


def test_fall_counts_even_if_the_model_loses_the_person(rules):
    events = play(rules, [(0, 2, lambda t: [person(-150, 400)]), (2, 2.6, lambda t: [person(-130, 400, "flat")]),
                          (2.6, 8, lambda t: [])])
    assert types(events) == ["person_fall"]


def test_one_look_at_the_fallen_person_is_enough(rules):
    events = play(rules, [(0, 2, lambda t: [person(-150, 400)]), (2, 2.1, lambda t: [person(-130, 400, "flat")]),
                          (2.1, 8, lambda t: [])])
    assert types(events) == ["person_fall"]


def test_leaning_back_without_the_hips_dropping_is_not_a_fall(rules):
    lying = person(150, 330, "flat")                    # hips stay at the height they had when standing
    assert play(rules, [(0, 2, lambda t: [person(-150, 400)]), (2, 9, lambda t: [lying])]) == []


def test_getting_up_cancels(rules):
    assert play(rules, [(0, 2, lambda t: [person(-150, 400)]), (2, 3.5, lambda t: [person(150, 400, "flat")]),
                        (3.5, 9, lambda t: [person(-150, 400)])]) == []


def test_sitting_down_is_not_a_fall(rules):
    assert play(rules, [(0, 2, lambda t: [person(-150, 400)]), (2, 9, lambda t: [person(150, 400, "sit")])]) == []


def test_lying_down_slowly_is_not_a_fall(rules):
    assert play(rules, [(0, 2, lambda t: [person(-150, 400)]), (2, 5, lambda t: [person(150, 400, "sit")]),
                        (5, 12, lambda t: [person(150, 400, "flat")])]) == []


def test_person_entering_water_alerts_at_once(rules):
    events = play(rules, [(0, 4, lambda t: [person(200 + 60 * t, 400)])])       # edge at x=300, t=1.67
    assert types(events) == ["person_in_water"]
    assert events[0].t < 2.2 and events[0].level == "urgent"


def test_fall_on_the_bank_is_its_own_event_and_faster(rules):
    events = play(rules, [(0, 2, lambda t: [person(150, 500)]), (2, 9, lambda t: [person(170, 500, "flat")])])
    assert types(events) == ["person_fall_pond"]
    assert 3 <= events[0].t <= 3.6 and events[0].level == "urgent"


def test_fall_on_the_bank_then_into_the_water_alerts_twice(rules):
    events = play(rules, [(0, 2, lambda t: [person(200, 500)]), (2, 4, lambda t: [person(220, 500, "flat")]),
                          (4, 6, lambda t: [person(400, 400, "flat")])])
    assert types(events) == ["person_fall_pond", "person_in_water"]


def test_falling_in_head_first_with_the_feet_on_the_bank(rules):
    lying = person(700, 400, "flat")                    # shoulders and hips over the water, ankles past the edge
    lying["keypoints"][5] = lying["keypoints"][6] = [600, 370, 0.9]
    lying["keypoints"][11] = lying["keypoints"][12] = [670, 370, 0.9]
    events = play(rules, [(0, 2, lambda t: [person(740, 400)]), (2, 6, lambda t: [lying])])
    assert types(events) == ["person_in_water"]


def test_someone_in_the_water_hides_it_but_still_counts(rules):
    hole = WATER.copy()
    hole[200:400, 420:480] = 0                          # the water model leaves out the person
    rules.set_water(hole)
    assert types(play(rules, [(0, 1, lambda t: [person(450, 380)])])) == ["person_in_water"]


def test_feet_outside_the_picture_are_not_guessed(rules):
    rules.set_water(np.full((H, W), 255, np.uint8))
    close = person(500, H)
    close["keypoints"][15] = close["keypoints"][16] = [0, 0, 0]
    assert play(rules, [(0, 3, lambda t: [close])]) == []


def test_without_a_pond_only_falls_are_reported(rules):
    rules.set_water(None)
    events = play(rules, [(0, 2, lambda t: [person(450, 380)]), (2, 9, lambda t: [person(470, 380, "flat")])])
    assert types(events) == ["person_fall"]


def look(x):
    return [{"class_name": "dog", "confidence": 0.9, "bbox": [x, 260, 60, 40]}]


def test_dog_walking_into_the_water_counts_but_one_already_swimming_does_not(rules):
    assert [e for i in range(20) for e in rules.on_objects(i * 0.15, look(450))] == []
    events = [e for i in range(20) for e in rules.on_objects(60 + i * 0.15, look(150 + 20 * i))]
    assert types(events) == ["animal_in_water"]


def test_dog_and_ball_on_the_bank_are_ignored(rules):
    seen = [{"class_name": n, "confidence": 0.9, "bbox": [200, 400, 60, 40]} for n in ("dog", "sports ball")]
    assert [e for i in range(40) for e in rules.on_objects(i * 0.15, seen)] == []


def test_standing_at_the_near_edge_is_dry(rules):
    assert play(rules, [(0, 5, lambda t: [person(500, 440)])]) == []            # body over the water, feet on the bank


def test_person_lost_at_the_edge_with_a_splash(rules):
    out = play(rules, [(0, 1, lambda t: [person(280, 400)])])
    rules.last_splash = 1.1
    out += play(rules, [(1.1, 2, lambda t: [])])
    assert types(out) == ["person_in_water"]


def test_maintenance_silences_water_but_not_falls(rules):
    rules.maintenance_until = 100
    assert play(rules, [(0, 4, lambda t: [person(200 + 60 * t, 400)])]) == []
    events = play(rules, [(20, 22, lambda t: [person(-150, 400)]), (22, 27, lambda t: [person(-130, 400, "flat")])])
    assert types(events) == ["person_fall"]


def fly(rules, path, until, size=30, activity=0.5, people=None, objects=None):
    """Move one blob along path(t) -> (x, y) or None, at 25 frames per second."""
    out = []
    for n in range(int(until * 25)):
        t = n / 25
        spot = path(t)
        blobs = [Blob(spot[0] - size / 2, spot[1] - size, size, size, size * size * 0.8)] if spot else []
        if n % 4 == 0:
            if people is not None:
                out += rules.on_people(t, people)
            if objects is not None:
                out += rules.on_objects(t, objects(t))
        level = activity(t) if callable(activity) else activity
        out += rules.on_motion(t, blobs, lambda x, y, r: level)
    return out


def into(t):
    return (150 + 500 * t, 250 + 150 * t) if t < 0.6 else None                  # reaches the water at t=0.3


def test_small_object_is_a_normal_alert(rules):
    events = fly(rules, into, 2)
    assert types(events) == ["object_in_water"] and events[0].level == "normal"


def test_large_unknown_object_is_urgent(rules):
    events = fly(rules, into, 2, size=90)
    assert types(events) == ["unknown_in_water"] and events[0].level == "urgent"


def test_no_splash_no_alert(rules):
    assert fly(rules, into, 2, activity=0.02) == []


def test_slow_leaf_is_ignored(rules):
    assert fly(rules, lambda t: (200 + 60 * t, 300), 5, size=16) == []


def test_named_animal_is_a_normal_alert(rules):
    def cat(t):
        x, y = into(min(t, 0.59))
        return [{"bbox": [x - 40, y - 50, 80, 50], "confidence": 0.8, "class_name": "cat"}]
    events = fly(rules, into, 2, size=90, objects=cat)
    assert types(events) == ["animal_in_water"] and events[0].level == "normal"


def test_a_duck_already_swimming_does_not_hide_an_unknown_object(rules):
    duck = {"bbox": [340, 320, 50, 40], "confidence": 0.8, "class_name": "bird"}
    assert "unknown_in_water" in types(fly(rules, lambda t: into(t - 2) if t >= 2 else None, 4, size=90, objects=lambda t: [duck]))


def test_movement_of_a_person_on_the_bank_is_not_an_object(rules):
    big = {"bbox": [280, 250, 160, 200], "confidence": 0.9, "keypoints": [[0, 0, 0]] * 17}
    assert "object_in_water" not in types(fly(rules, into, 2, people=[big]))


def out_of_water(t):
    return (600 + 500 * t, 350) if t < 0.36 else None                           # leaves at t=0.2, lands at x=780


def test_fish_left_on_the_bank(rules):
    events = fly(rules, out_of_water, 7, size=20, activity=0.05)
    assert types(events) == ["fish_out"] and events[0].t < 1.2


def test_fish_on_the_rim_counts(rules):
    path = lambda t: (600 + 500 * t, 350) if t < 0.22 else (708, 350)           # 8 px past the edge
    assert types(fly(rules, path, 3, size=20, activity=0.05)) == ["fish_out"]


def test_fish_far_from_the_pond_counts(rules):
    path = lambda t: (600 + 700 * t, 350) if t < 0.5 else (950, 350)
    assert types(fly(rules, path, 3, size=20, activity=0.05)) == ["fish_out"]


def test_fish_jumping_over_the_edge_and_back_is_ignored(rules):
    path = lambda t: (600 + 500 * t, 350) if t < 0.3 else (750 - 500 * (t - 0.3), 350) if t < 0.6 else None
    assert fly(rules, path, 3, size=20, activity=lambda t: 0.05 if t < 0.5 else 0) == []


def test_fish_flapping_where_it_landed(rules):
    def path(t):
        return (600 + 500 * t, 350) if t < 0.36 else (780 + 4 * (int(t * 25) % 2), 350)
    assert types(fly(rules, path, 7, size=20, activity=0.05)) == ["fish_out"]


def fish(x, y, confidence=0.6):
    return [{"kind": "fish", "name": "catfish", "confidence": confidence, "bbox": [x, y, 80, 30]}]


def spot(rules, things, looks=8):
    rules.on_things(-2, [])
    return types([e for i in range(looks) for e in rules.on_things(i * 0.15, things)])


def test_a_fish_seen_out_of_the_water_alerts_without_any_motion(rules):
    assert spot(rules, fish(100, 480)) == ["fish_out"]
    assert rules.on_things(0.3, fish(100, 480)) == []           # once


def test_a_fish_on_a_narrow_rim_with_water_on_two_sides(rules):
    rim = WATER.copy()
    rim[:, 100:] = 255
    rim[400:, :] = 0
    rules.set_water(rim)
    assert spot(rules, fish(300, 378)) == ["fish_out"]


def test_a_fish_in_the_water_or_only_guessed_is_fine(rules):
    hole = WATER.copy()
    hole[290:330, 495:585] = 0                                  # the water model leaves out the fish itself
    rules.set_water(hole)
    assert spot(rules, fish(500, 295)) == [] and spot(rules, fish(100, 480, 0.2)) == []


def test_a_child_mistaken_for_a_fish_is_not_a_fish(rules):
    baby = {"kind": "child", "name": "baby", "confidence": 0.2, "bbox": [90, 470, 100, 60]}
    rules.on_things(-2, [])
    rules.on_things(0, [baby])
    assert types([e for i in range(1, 6) for e in rules.on_things(i * 0.15, fish(100, 480))]) == []


def test_fish_over_a_bottom_that_shows_through_did_not_jump(rules):
    assert [e for i in range(40) for e in rules.on_things(i * 0.15, fish(100, 480))] == []


def test_a_turtle_is_neither_a_fish_nor_a_person(rules):
    turtle = {"kind": "other", "name": "turtle", "confidence": 0.6, "bbox": [100, 480, 80, 30]}
    rules.on_things(0, [turtle])
    wrong = fish(100, 480) + [{"kind": "person", "name": "baby", "confidence": 0.6, "bbox": [100, 480, 80, 30]}]
    assert [e for i in range(1, 10) for e in rules.on_things(1 + i * 0.15, wrong)] == []


def child(x, feet_y, confidence=0.6):
    return {"kind": "child", "name": "toddler", "confidence": confidence, "bbox": [x - 25, feet_y - 80, 50, 80]}


def adult(x, feet_y):
    return {"kind": "person", "name": "person", "confidence": 0.8, "bbox": [x - 30, feet_y - 180, 60, 180]}


def test_a_child_alone_near_the_water_is_urgent(rules):
    events = [e for i in range(10) for e in rules.on_things(i * 0.15, [child(220, 400)])]
    assert types(events) == ["child_near_water"] and events[0].level == "urgent" and events[0].t < 0.5


def test_a_child_with_an_adult_beside_them_is_only_a_notice(rules):
    events = [e for i in range(10) for e in rules.on_things(i * 0.15, [child(220, 400), adult(150, 420)])]
    assert types(events) == ["child_near_water"] and events[0].level == "normal"


def test_a_child_or_adult_away_from_the_water_is_fine(rules):
    assert [e for i in range(10) for e in rules.on_things(i * 0.15, [child(60, 580), adult(200, 430)])] == []


def test_anyone_at_the_edge_is_noticed_once_per_visit(rules):
    def visit(start, seconds=6):
        return [e for i in range(int(seconds / 0.15)) for e in rules.on_things(start + i * 0.15, [adult(270, 400)])]
    first = visit(0)
    assert types(first) == ["person_at_edge"] and first[0].level == "normal" and first[0].t < 1.2
    assert visit(10) == [] and types(visit(60)) == ["person_at_edge"]


def rough(rules, *parts):
    """parts: (from, to, share of the water that moves)"""
    return [e for a, b, share in parts for i in range(round((b - a) / 0.125)) for e in rules.on_waves(a + i * 0.125, share)]


def test_thrashing_that_nobody_can_see_is_an_incident_that_does_not_end(rules):
    rules.on_things(0, [adult(60, 580)])
    events = rough(rules, (0, 8, 0.45))
    assert types(events) == ["struggle_in_water"] and events[0].level == "urgent" and events[0].t < 3.5
    rough(rules, (8, 90, 0.05))
    assert rules.incident.since == events[0].t and rules.incident.box is None


def test_a_calm_pond_that_is_suddenly_rough_does_not_wait(rules):
    rules.on_things(0, [adult(60, 580)])
    events = rough(rules, (0, 10, 0.12), (10, 12, 0.5))
    assert types(events) == ["struggle_in_water"] and events[0].t <= 10.8


def test_fish_and_a_noisy_waterfall_are_not_thrashing(rules):
    rules.on_things(0, [adult(60, 580)])
    assert rough(rules, (0, 20, 0.33)) == []
    rules.usual.extend([0.33] * 60)
    assert rough(rules, (20, 40, 0.42)) == []


def test_rain_with_nobody_around_is_only_a_notice(rules):
    assert [(e.type, e.level) for e in rough(rules, (0, 10, 0.45))] == [("water_rough", "normal")]
    assert rules.incident is None


def test_the_incident_keeps_the_newest_place(rules):
    events = play(rules, [(0, 2, lambda t: [person(500, 380)])])
    assert "person_in_water" in types(events)
    play(rules, [(40, 41, lambda t: [person(560, 380)])])
    assert rules.incident.since < 1 and rules.incident.box[0] == person(560, 380)["bbox"][0]


def test_someone_who_vanishes_at_the_edge_without_a_splash(rules):
    events = play(rules, [(0, 2, lambda t: [person(280, 400)]), (2, 9, lambda t: [])])
    assert types(events) == ["person_vanished"] and 4.8 <= events[0].t <= 5.4


def test_walking_away_or_still_seen_by_name_is_not_vanishing(rules):
    away = [(0, 3, lambda t: [person(280 - 80 * t, 400)]), (3, 9, lambda t: [])]
    assert play(rules, away) == []
    out = []
    rules.cfg = {**rules.cfg, "edge_notice": False}
    for i in range(60):
        t = 20 + i * 0.15
        out += rules.on_people(t, [person(280, 400)] if i < 15 else []) + rules.on_things(t, [adult(280, 400)])
    assert out == []


def test_lying_by_the_water_is_reported_even_when_the_fall_was_not_seen(rules):
    events = play(rules, [(0, 14, lambda t: [person(200, 500, "flat")])])
    assert types(events) == ["person_down"] and 10 <= events[0].t <= 10.6


def test_a_child_floating_is_found_by_name(rules):
    baby = [{"kind": "child", "name": "baby", "confidence": 0.5, "bbox": [450, 280, 90, 50]}]
    assert spot(rules, baby) == ["person_in_water"]


def test_nothing_left_on_the_bank(rules):
    assert fly(rules, out_of_water, 7, size=20, activity=lambda t: 0.05 if t < 0.5 else 0) == []
