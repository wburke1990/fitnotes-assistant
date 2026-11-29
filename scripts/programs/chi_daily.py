#!/usr/bin/env python3
"""Generate "CHI - Daily", a single routine for the CHICAGO home gym.

One workout, done ~6 days/week, TWO working sets of everything. Six exposures a
week at two sets each puts every movement at 12 sets/week on its own -- the
progression floor from scripts/programs/README.md -- without any one session
getting long.

Four supersets, in order:
  1. Snatch-grip RDL (155 x 8, Wednesday's ramp from chi_block) led by the
     quad/couch stretch, so a stretch bout lands between the ramp and each set.
  2. Side-lying hyper (adductors) + one-arm calf raise.
  3. Hyperextension: each set is 10/side one-legged THEN 10 round-back.
  4. Front rack split squat + tibialis -- STARTS NEXT WEEK.
Then an OPTIONAL side-lying lateral raise, one set, on its own after everything.

Two moves are FUTURE additions (side-lying external rotation in block 2, tucked
L-sit in block 3). A .fnw has no notes field, so they are left out of the
generated file by default and the "add later" cue lives in the companion note:
plans/chi/CHI - Daily notes.txt. Pass --include-future to emit them.

Recording follows chi_block's per-side convention: sided moves log TOTAL reps
across both sides as one set; weights are what is actually on the bar / in hand.

Usage:
    uv --directory scripts run python -m programs.chi_daily
"""

import argparse
from pathlib import Path
from typing import Any

from common import (
    build_superset,
    build_workout_from_supersets,
    load_exercise_mappings,
    write_workout_file,
)
from common.builders import SetConfig
from common.io import ExerciseMapping
from programs.chi_block import PLAN_PREFIX, Move, _build_move

PLAN_NAME = f"{PLAN_PREFIX} - Daily"
WORKING_SETS = 2


def _reps(name: str, reps: int, weight: float, count: int = WORKING_SETS) -> Move:
    """A normal reps/weight lift repeated `count` sets."""
    return Move(name, [SetConfig(reps=reps, weight=weight) for _ in range(count)])


# --- Block 1: hinge -----------------------------------------------------------
# Same lift, same 155 x 8 x 2, and the SAME ramp as chi_block's Wednesday RDL
# (the existing Chicago day with two working sets): 45x12, 95x12, 135x8. Logged
# as warm-up sets, so they add time but not volume.
RDL = Move(
    "Snatch-Grip Stiff-Legged RDL",
    [SetConfig(reps=8, weight=155) for _ in range(WORKING_SETS)],
    warmups=[
        SetConfig(reps=12, weight=45),
        SetConfig(reps=12, weight=95),
        SetConfig(reps=8, weight=135),
    ],
)
# Quad stretch, 2 min per side, 2 bouts per side. Each set is BOTH sides (2 reps
# x 120 s, the README's per-side hold pattern), so two sets give two bouts a
# side. It LEADS the block, as in chi_block: FitNotes shows warm-ups at the top
# of the RDL entry, so a stretch listed first lands between ramp and set 1.
QUAD_STRETCH = Move(
    "Couch Stretch",
    [SetConfig(reps=2, weight=120) for _ in range(WORKING_SETS)],
    secondary_focus="time",
)

# --- Block 2: adductors + calves (+ external rotation, later) -----------------
# One-legged side hyper on the 45-degree bench, 8/side = 16 total, bodyweight.
SIDE_HYPER = _reps("Side-Lying Hyperextension Adductor Raise", reps=16, weight=0)
# One 40 lb kettlebell, 35/side = 70 total.
CALF = _reps("Standing Calf Raise", reps=70, weight=40)
# FUTURE: 5 lb dumbbell, 20-25/side (logged 40 total), side-lying or seated
# elbow-on-knee.
EXTERNAL_ROTATION = _reps("Side-Lying External Rotation", reps=40, weight=5)

# --- Block 3: low back (+ L-sit, later) ---------------------------------------
# ONE entry, not two: a set is 10/side one-legged (20) followed straight on by
# 10 round-back, so 30 logged reps per set. Two entries would round-robin with
# rest between them and double-count the low back's sets.
HYPER = _reps("Hyperextension", reps=30, weight=0)
# FUTURE: tucked L-sit on the handstand bars. Start at 15 s, build to 30 s.
L_SIT = Move("L-Sit", [SetConfig(reps=15) for _ in range(WORKING_SETS)], focus="time")

# --- Block 4: STARTS NEXT WEEK ------------------------------------------------
# 70 lb on the barbell, 12/side = 24 total. Chicago's barbell split squat is
# "Front Rack Split Squat"; the "ATG Split Squat" entry is tagged Single Dumbbell
# and this gym's dumbbells stop at 25.
SPLIT_SQUAT = _reps("Front Rack Split Squat", reps=24, weight=70)
# Tib bar, 12.5 lb a side = 25 on the bar, one leg at a time, 35/side = 70
# total -- exactly how chi_block logs it.
TIB = _reps("Tibialis Raise", reps=70, weight=25)

# --- Optional finisher --------------------------------------------------------
# 15 lb x 20/side, one set, its own block so it lands after everything rather
# than round-robining into an earlier superset.
LATERAL_RAISE = _reps("Side Lying Lateral Raise", reps=40, weight=15, count=1)

FUTURE_MOVES = (EXTERNAL_ROTATION, L_SIT)


def blocks(*, include_future: bool = False) -> list[list[Move]]:
    """The ordered supersets; FUTURE moves are included only on request."""
    layout = [
        [QUAD_STRETCH, RDL],
        [SIDE_HYPER, CALF, EXTERNAL_ROTATION],
        [HYPER, L_SIT],
        [SPLIT_SQUAT, TIB],
        [LATERAL_RAISE],
    ]
    return [[m for m in block if include_future or m not in FUTURE_MOVES] for block in layout]


def build(mappings: ExerciseMapping, *, include_future: bool = False) -> dict[str, Any]:
    """Build the CHI - Daily workout dict."""
    supersets = [
        build_superset([_build_move(move, mappings) for move in block])
        for block in blocks(include_future=include_future)
    ]
    return build_workout_from_supersets(PLAN_NAME, supersets)


_DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent / "plans" / "chi"


def main() -> None:
    """Write CHI - Daily.fnw to plans/chi/."""
    parser = argparse.ArgumentParser(description="Generate the CHI daily routine")
    parser.add_argument("--output-dir", type=Path, default=_DEFAULT_OUTPUT_DIR)
    parser.add_argument(
        "--include-future",
        action="store_true",
        help="Also emit the add-later moves (external rotation, L-sit)",
    )
    args = parser.parse_args()

    workout = build(load_exercise_mappings(), include_future=args.include_future)
    output_path = args.output_dir / f"{PLAN_NAME}.fnw"
    write_workout_file(workout, output_path)
    print(f"Wrote {PLAN_NAME} -> {output_path}")


if __name__ == "__main__":
    main()
