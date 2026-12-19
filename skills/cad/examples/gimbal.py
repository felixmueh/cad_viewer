"""A two-joint gimbal of boxes and cylinders: the template for declaring an assembly's joints.

    cd skills/cad/examples
    ../scripts/ocpview.py gimbal --live                   # sliders, poses, collisions in the live viewer
    ../scripts/ocpview.py gimbal --pose reach -o x.png    # a picture at the pose "reach"
    ../scripts/ocpview.py gimbal --list                   # parts, joints and poses

Frame: z up, x to the right (the arm's reach), y to the back; origin at the middle of the base plate's
underside. A fixed base with a pillar; a pitch arm turning on the pillar's top (`pitch`); a lamp head under
the arm's tip turning on it (`yaw`, a child of `pitch`, so it rides on the arm); an idler on the pillar geared
to the arm at -2:1 (`idler`, a follower with no slider); a cable from the base up the pillar, right only as
built (`pose_dependent`).

The parts are built in one pose, the as-built one (every joint at its `at`); every other pose is a Pose, not
another function.
"""

from build123d import Box, Compound, Cylinder, Pos, Rot
from ocp_viewer import Joint, Pose

PITCH_AXIS_Z = 90  # mm, height of the pitch axis (the pillar's top)
YAW_AXIS_X = 55  # mm, the yaw axis's distance from the pitch axis, along the arm


def named(shape, label, color):
    shape.label, shape.color = label, color
    return shape


def assembly_parts():
    """The parts as built: the arm level (pitch 0), the head straight (yaw 0)."""
    base = named(Pos(0, 0, 5) * Box(110, 70, 10), "base plate", "#8a8f98")
    pillar = named(Pos(-6, 0, 50) * Box(12, 30, 80), "pillar", "#8a8f98")
    arm = Compound(label="pitch arm", children=[
        named(Pos(30, 0, PITCH_AXIS_Z) * Box(64, 20, 8), "beam", "#3f7fd0"),
        named(Pos(0, 0, PITCH_AXIS_Z) * (Rot(90, 0, 0) * Cylinder(9, 28)), "hub", "#3f7fd0"),
    ])
    # The neck stops 0.5 mm short of the beam: faces flush across two joints read as colliding once one turns.
    head = Compound(label="head", children=[
        named(Pos(YAW_AXIS_X, 0, 77.5) * Cylinder(8, 16), "neck", "#e0a030"),
        named(Pos(YAW_AXIS_X + 12, 0, 63.5) * Box(40, 18, 12), "lamp", "#e0a030"),
    ])
    idler = Compound(label="idler", children=[
        named(Pos(0, -21, 50) * (Rot(90, 0, 0) * Cylinder(10, 6)), "disc", "#50a050"),
        named(Pos(0, -21, 62) * Box(4, 6, 8), "tab", "#50a050"),
    ])
    cable = named(Pos(-15, 0, 50) * Cylinder(1.5, 80), "cable", "#202020")
    return [base, pillar, arm, head, idler, cable]


def assembly_joints():
    """The joints of assembly_parts(), its poses worth reviewing, and the parts right only as built."""
    joints = [
        # In a real module the limits come from your own sweep (the interference check at each step) and
        # limit_notes say what stops each end. Here the limit for lowering the arm (60) is wrong on purpose,
        # for trying the viewer's collision check: past about 40 degrees the lamp meets the base plate.
        Joint("pitch", parts=["pitch arm"], axis=(0, 1, 0), origin=(0, 0, PITCH_AXIS_Z), at=0,
              limits=(-60, 60), limit_notes=("arm-up stop", "cable wrap"), note="the arm on the pillar; + lowers it"),
        Joint("yaw", parent="pitch", parts=["head"], axis=(0, 0, 1), origin=(YAW_AXIS_X, 0, 0), at=0,
              limits=(-120, 120)),
        Joint("idler", parts=["idler"], axis=(0, 1, 0), origin=(0, 0, 50), at=0, limits=(-180, 180),
              follows=("pitch", -2), note="geared to the arm, -2:1"),
    ]
    poses = [
        Pose("reach", pitch=35, yaw=45, note="reading position"),
        Pose("stowed", pitch=-55, yaw=0, note="arm up, out of the way"),
        Pose("low", pitch=55, yaw=-30, note="as low as the limits allow: the lamp in the base plate"),
    ]
    return {"joints": joints, "poses": poses, "pose_dependent": ["cable"]}
