# IK: the grabbed point follows the mouse

Status: open
Type: task
Blocked by: 05

Felix (2026-12-19), mode 2 of dragging: "I can click on IK, and then it kind of follows the point I have on the
joint. If I grab it in the center, it's also that, or something similar and sensible with IK." With IK on, the
point grabbed on a part follows the mouse (on a plane through the grab point facing the camera), solved over the
whole chain up to the ground (damped least squares on the joint values, limits as bounds, followers coupled).
Grabbing at a joint's centre (on its axis) moves that joint's origin instead. Not started: Felix said not yet.
