"""Tests for the CHI - Daily (Chicago home gym) routine generator."""

from common.calculations import calculate_weekly_volume
from common.io import load_exercise_mappings
from programs import chi_block
from programs.chi_daily import FUTURE_MOVES, PLAN_NAME, WORKING_SETS, build

MAPPINGS = load_exercise_mappings()
SESSIONS_PER_WEEK = 6


def _supersets(workout):
    return [ss for block in workout["Data"][0]["Workouts"] for ss in block["SuperSets"]]


def _names(workout):
    return [[ex["Definition"]["Name"] for ex in ss["Exercises"]] for ss in _supersets(workout)]


def _find(workout, name):
    return next(
        ex
        for ss in _supersets(workout)
        for ex in ss["Exercises"]
        if ex["Definition"]["Name"] == name
    )


def test_plan_name():
    assert build(MAPPINGS)["Data"][0]["Name"] == "CHI - Daily" == PLAN_NAME


def test_block_order_without_future_moves():
    assert _names(build(MAPPINGS)) == [
        ["Couch Stretch", "Snatch-Grip Stiff-Legged RDL"],
        ["Side-Lying Hyperextension Adductor Raise", "Standing Calf Raise"],
        ["Hyperextension"],
        ["Front Rack Split Squat", "Tibialis Raise"],
        ["Side Lying Lateral Raise"],
    ]


def test_future_moves_slot_into_their_supersets():
    names = _names(build(MAPPINGS, include_future=True))
    assert names[1][-1] == "Side-Lying External Rotation"
    assert names[2] == ["Hyperextension", "L-Sit"]
    assert {m.name for m in FUTURE_MOVES} == {"Side-Lying External Rotation", "L-Sit"}


def test_each_superset_is_its_own_block():
    for workout in (build(MAPPINGS), build(MAPPINGS, include_future=True)):
        assert all(len(b["SuperSets"]) == 1 for b in workout["Data"][0]["Workouts"])


def test_two_working_sets_of_everything_but_the_optional_raise():
    workout = build(MAPPINGS, include_future=True)
    for ss in _supersets(workout):
        for ex in ss["Exercises"]:
            expected = 1 if ex["Definition"]["Name"] == "Side Lying Lateral Raise" else WORKING_SETS
            assert len(ex["SetDetails"]) == expected, ex["Definition"]["Name"]


def test_rdl_matches_the_existing_two_set_chicago_rdl():
    rdl = _find(build(MAPPINGS), "Snatch-Grip Stiff-Legged RDL")
    assert [(s["Primary"], s["Secondary"]) for s in rdl["SetDetails"]] == [(8, 155)] * 2
    ramp = [(s["Primary"], s["Secondary"]) for s in rdl["WarmupSetDetails"]]
    assert ramp == [(12, 45), (12, 95), (8, 135)]
    assert ramp == [(w.reps, w.weight) for w in chi_block._RDL_LIGHT.warmups]


def test_stretch_is_two_sides_of_two_minutes_per_set():
    stretch = _find(build(MAPPINGS), "Couch Stretch")
    assert stretch["Definition"]["SecondaryFocusId"] == 3
    assert all((s["Primary"], s["Secondary"]) == (2, 120) for s in stretch["SetDetails"])


def test_l_sit_is_timed():
    l_sit = _find(build(MAPPINGS, include_future=True), "L-Sit")
    assert l_sit["Definition"]["PrimaryFocusId"] == 3
    assert all(s["Primary"] == 15 for s in l_sit["SetDetails"])


def test_prescribed_loads():
    workout = build(MAPPINGS, include_future=True)
    expected = {
        "Side-Lying Hyperextension Adductor Raise": (16, 0),
        "Standing Calf Raise": (70, 40),
        "Side-Lying External Rotation": (40, 5),
        "Hyperextension": (30, 0),
        "Front Rack Split Squat": (24, 70),
        "Tibialis Raise": (70, 25),
        "Side Lying Lateral Raise": (40, 15),
    }
    for name, load in expected.items():
        sets = _find(workout, name)["SetDetails"]
        assert all((s["Primary"], s["Secondary"]) == load for s in sets), name


def test_six_sessions_reach_the_progression_floor_for_primaries():
    # Two sets x six days = 12/wk for each primary muscle.
    volume = calculate_weekly_volume([build(MAPPINGS)] * SESSIONS_PER_WEEK)
    for muscle in ("Hamstrings", "Adductors", "Calves", "Back (Lower)", "Quadriceps", "Tibialis"):
        assert volume[muscle] >= 12, muscle
