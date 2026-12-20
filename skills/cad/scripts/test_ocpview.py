"""Tests of ocpview's pure parts; the rest needs a viewer and a browser.

  python3 -B -m unittest discover -s .agentic/skills/cad/scripts      # from the home repo

Run with the CAD venv's python (build123d). The joints tests need an ocp_viewer with joints (ocp_viewer.Joint) and
skip without one; so do the choices tests (ocp_viewer.Choice, which came after joints).
"""
import subprocess
import sys
import types
import unittest
from pathlib import Path

import ocpview

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
try:
    from ocp_viewer import Joint, Pose
except ImportError:
    Joint = Pose = None
needs_joints = unittest.skipIf(Joint is None, "this venv's ocp_viewer has no joints")
try:
    from ocp_viewer import Choice
except ImportError:
    Choice = None
needs_choices = unittest.skipIf(Choice is None, "this venv's ocp_viewer has no choices")
needs_on = unittest.skipIf(not ocpview._viewer_has_on() if Joint is not None else True,
                           "this venv's ocp_viewer cannot attach annotations to parts")


class PackageImportTest(unittest.TestCase):
    """A scene in a folder with __init__.py is imported as a package module, so a design's variants can share
    `common.py` by relative import, and two designs can each have one."""

    def setUp(self):
        import os, tempfile
        self.cwd = os.getcwd()
        self.root = Path(tempfile.mkdtemp())
        for design, size in (("wrist", 1), ("neck", 2)):
            d = self.root / "head" / design
            d.mkdir(parents=True)
            (d / "__init__.py").write_text("")
            (d / "common.py").write_text(f"SIZE = {size}\n")
            (d / "variant.py").write_text("from .common import SIZE\n\ndef parts():\n    return SIZE\n")
        (self.root / "head" / "flat.py").write_text("import sys\n\ndef parts():\n    return sys.path[0]\n")

    def tearDown(self):
        import os, shutil
        os.chdir(self.cwd)
        shutil.rmtree(self.root)

    def build(self, service, folder, spec):
        import importlib
        return service._build(str(self.root / folder), spec, importlib)[0]

    def test_each_design_gets_its_own_common_module(self):
        service = ocpview._Service()
        self.assertEqual(self.build(service, "head/wrist", "variant:parts"), 1)
        self.assertEqual(self.build(service, "head/neck", "variant:parts"), 2)
        self.assertEqual(self.build(service, "head/wrist", "variant:parts"), 1)

    def test_the_folder_above_the_packages_is_the_import_base(self):
        self.assertEqual(ocpview._import_base(str(self.root / "head" / "wrist")),
                         (str(self.root / "head"), "wrist."))
        self.assertEqual(ocpview._import_base(str(self.root / "head")), (str(self.root / "head"), ""))

    def test_a_folder_without_init_is_imported_as_before(self):
        self.assertEqual(self.build(ocpview._Service(), "head", "flat:parts"), str(self.root / "head"))


class TabLinkTest(unittest.TestCase):
    def test_a_shown_tab_is_named_by_project_and_tab(self):
        self.assertEqual(ocpview._tab_link(3940, project="lamp", tab="main"),
                         "http://127.0.0.1:3940/go?project=lamp&tab=main")

    def test_the_project_none_is_left_out(self):
        self.assertEqual(ocpview._tab_link(3940, tab="Downloads"), "http://127.0.0.1:3940/go?tab=Downloads")

    def test_values_are_url_encoded(self):
        self.assertEqual(ocpview._tab_link(3940, project="my lamp", tab="wt: A&B #2"),
                         "http://127.0.0.1:3940/go?project=my+lamp&tab=wt%3A+A%26B+%232")

    def test_a_file_tab_is_named_by_its_path(self):
        self.assertEqual(ocpview._tab_link(3940, file="/home/me/projects/lamp/the assembly.step"),
                         "http://127.0.0.1:3940/go?file=/home/me/projects/lamp/the+assembly.step")

    def test_a_recipe_is_added_to_a_shown_tab_s_link_and_stays_readable(self):
        recipe = [("worktree", "wide"), ("from", "cad/shade:exploded"), ("transparent", "glass*,base"), ("cut", "y=0")]
        self.assertEqual(ocpview._tab_link(3940, project="lamp", tab="wide: shade", recipe=recipe),
                         "http://127.0.0.1:3940/go?project=lamp&tab=wide%3A+shade"
                         "&worktree=wide&from=cad/shade:exploded&transparent=glass%2A,base&cut=y=0")


class RecipeTest(unittest.TestCase):
    """What a --live call's link says about where its scene comes from, in a projects folder with the project
    `lamp` (a main checkout and the worktree `wide`)."""

    @classmethod
    def setUpClass(cls):
        import tempfile
        cls.tmp = tempfile.TemporaryDirectory()
        cls.projects = Path(cls.tmp.name).resolve() / "projects"
        cls.lamp = cls.projects / "lamp"
        (cls.lamp / "cad" / "out").mkdir(parents=True)
        git = ["git", "-C", str(cls.lamp), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run([*git, "init", "-q"], check=True)
        subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", "start"], check=True)
        subprocess.run([*git, "worktree", "add", "-q", ".worktrees/wide", "-b", "wide"], check=True)
        (cls.lamp / ".worktrees" / "wide" / "cad").mkdir()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def recipe(self, folder, inputs, **options):
        return ocpview._recipe(folder, inputs, options, projects=self.projects)

    def test_a_module_is_named_from_the_checkout_s_root(self):
        self.assertEqual(self.recipe(self.lamp / "cad", ["shade:exploded"]), [("from", "cad/shade:exploded")])
        self.assertEqual(self.recipe(self.lamp, ["shade"]), [("from", "shade")])

    def test_a_worktree_is_named(self):
        self.assertEqual(self.recipe(self.lamp / ".worktrees" / "wide" / "cad", ["shade"]),
                         [("worktree", "wide"), ("from", "cad/shade")])

    def test_a_file_is_named_by_its_path_in_the_checkout(self):
        self.assertEqual(self.recipe(self.lamp / "cad", ["out/body.glb"]), [("from", "cad/out/body.glb")])

    def test_the_scene_options_given_follow_in_order_and_the_default_view_is_left_out(self):
        self.assertEqual(
            self.recipe(self.lamp / "cad", ["shade"], view="iso-right", pose="pitch=30", transparent="",
                        dim=["0,0,0:1,0,0", "0,0,0:0,1,0"], cut=None),
            [("from", "cad/shade"), ("dim", "0,0,0:1,0,0"), ("dim", "0,0,0:0,1,0"), ("transparent", ""),
             ("pose", "pitch=30")])
        self.assertEqual(self.recipe(self.lamp / "cad", ["shade"], view="top"), [("from", "cad/shade"), ("view", "top")])

    def test_what_a_link_cannot_say_has_no_recipe(self):
        cad = self.lamp / "cad"
        self.assertIsNone(self.recipe(cad, ["shade", "base"]), "several inputs")
        self.assertIsNone(self.recipe(cad, ["../../elsewhere/body.glb"]), "a file outside the checkout")
        self.assertIsNone(self.recipe(cad, ["parts.shade"]), "a module the viewer would not take")
        self.assertIsNone(self.recipe(self.projects, ["shade"]), "outside Git")
        self.assertIsNone(ocpview._recipe(cad, ["shade"], {}, projects=self.projects.parent),
                          "a project that is not in the projects folder")


class TransparencyTest(unittest.TestCase):
    LABELS = ["rail", "carriage", "axis/belt", "axis/pulley"]

    def test_true_is_the_viewer_s_transparency_for_all_parts(self):
        self.assertEqual(ocpview._transparency(True, self.LABELS), {"transparent": True})

    def test_none_changes_nothing(self):
        self.assertEqual(ocpview._transparency(None, self.LABELS), {})

    def test_globs_name_the_parts_that_start_see_through(self):
        self.assertEqual(ocpview._transparency("car*", self.LABELS), {"see_through": ["carriage"]})
        self.assertEqual(ocpview._transparency(["rail", "carriage"], self.LABELS),
                         {"see_through": ["rail", "carriage"]})

    def test_a_compound_s_label_takes_its_children_as_only_and_hide_do(self):
        self.assertEqual(ocpview._transparency("axis", self.LABELS),
                         {"see_through": ["axis\u2215belt", "axis\u2215pulley"]})

    def test_a_glob_that_matches_no_part_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "carirage"):
            ocpview._transparency("carirage", self.LABELS)


class ShownNameTest(unittest.TestCase):
    """The viewer splits tree paths at `/`, so a child's label `parent/child` is shown with a division slash."""

    def test_a_child_s_slash_is_shown_as_a_division_slash(self):
        self.assertEqual(ocpview._shown("bearing_L/0"), "bearing_L\u22150")
        self.assertEqual(ocpview._shown("rail"), "rail")

    def test_find_takes_a_viewer_path_with_the_shown_name_back_to_the_part(self):
        from build123d import Box, Compound
        bearing = Compound(children=[Box(1, 1, 1), Box(2, 2, 2)])
        line = "[lamp] /Group/bearing_L\u22151 face#0 Plane centre=(0,0,1) normal=(0,0,1) area=4"
        face = ocpview.find([("bearing_L", bearing, None)], line)
        self.assertAlmostEqual(face.area, 4.0, places=3)


@needs_on
class AttachedTest(unittest.TestCase):
    """Annotations that ride on a part (`on=`): the glob goes to the viewer as the exact name of the part it
    matches, as joints' globs do."""

    labels = ["base", "arm/link", "arm/pin", "head[1]"]

    def test_a_label_on_a_compound_s_label_rides_on_its_first_child(self):
        from ocp_viewer import Label
        (label,) = ocpview._attached([Label((0, 0, 0), "arm", on="arm")], self.labels)
        self.assertEqual(label.on, "arm\u2215link")

    def test_a_dimension_s_ends_are_matched_each(self):
        from ocp_viewer import Dim
        (dim,) = ocpview._attached([Dim((0, 0, 0), (1, 0, 0), on=(None, "head*"))], self.labels)
        self.assertEqual(dim.on, [None, "head[[]1]"])

    def test_one_annotation_without_a_list_stays_one(self):
        from ocp_viewer import Highlight
        pair = ((0, 0, 0), (1, 0, 0))
        self.assertIs(ocpview._attached(pair, self.labels), pair)
        self.assertEqual(ocpview._attached(Highlight("edge", on="base"), self.labels).on, "base")

    def test_a_glob_that_names_no_part_is_an_error(self):
        from ocp_viewer import Label
        with self.assertRaisesRegex(ValueError, "on='amr': no part is named so"):
            ocpview._attached([Label((0, 0, 0), "arm", on="amr")], self.labels)

    def test_a_label_s_point_may_say_its_side_and_its_part(self):
        self.assertEqual(ocpview._label_point("1,2,3,left@arm"), ((1.0, 2.0, 3.0), "left", "arm"))
        self.assertEqual(ocpview._label_point("1,2,3@arm"), ((1.0, 2.0, 3.0), None, "arm"))
        self.assertEqual(ocpview._label_point("1,2,3"), ((1.0, 2.0, 3.0), None, None))

    def test_a_point_may_name_the_part_it_rides_on(self):
        self.assertEqual(ocpview._point_on("1,2,3@arm"), ((1.0, 2.0, 3.0), "arm"))
        self.assertEqual(ocpview._point_on("1,2,3"), ((1.0, 2.0, 3.0), None))


class PoseArgTest(unittest.TestCase):
    def test_a_word_is_a_pose_s_name(self):
        self.assertEqual(ocpview._pose_arg("too close"), "too close")

    def test_joint_values_are_numbers_by_joint(self):
        self.assertEqual(ocpview._pose_arg("pitch=80, yaw=-12.5"), {"pitch": 80.0, "yaw": -12.5})

    def test_a_value_that_is_no_number_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "yaw=up"):
            ocpview._pose_arg("pitch=80,yaw=up")

    def test_the_command_line_refuses_it_before_building_anything(self):
        r = subprocess.run([sys.executable, ocpview.__file__, "nonexistent_module", "--pose", "pitch=x", "-o", "x.png"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("pitch=x", r.stderr)


class ExplainTest(unittest.TestCase):
    """A module's explanation as a function of the pose (`assembly_explain(pose)`), at the pose it is shown at."""

    def test_assembly_explain_goes_with_every_function_unless_one_has_its_own(self):
        own = lambda pose: {}
        module = types.SimpleNamespace(assembly_explain=print, assembly_reach_explain=own)
        self.assertIs(ocpview._explainer_of(module, "assembly_parts"), print)
        self.assertIs(ocpview._explainer_of(module, "assembly_reach"), own)
        self.assertIs(ocpview._explainer_of(module, "assembly_low"), print)
        self.assertIsNone(ocpview._explainer_of(types.SimpleNamespace(), "assembly_parts"))

    @needs_choices
    def test_the_pose_is_as_built_with_the_shown_pose_over_it(self):
        joints = {"joints": [Joint("pitch", "arm", (0, 1, 0), (0, 0, 0), at=10, limits=(-60, 60)),
                             Joint("yaw", "head", (0, 0, 1), (0, 0, 0), at=0, limits=(-90, 90))],
                  "poses": [Pose("reach", pitch=50)], "pose_dependent": [],
                  "choices": [Choice("head", ["short", "long"], at="short")]}
        built = {"values": {"pitch": 10, "yaw": 0}, "choices": {"head": "short"}}
        self.assertEqual(ocpview._built_pose(joints), built)
        self.assertEqual(ocpview._built_pose(joints, "reach")["values"], {"pitch": 50, "yaw": 0})
        self.assertEqual(ocpview._built_pose(joints, {"yaw": 30})["values"], {"pitch": 10, "yaw": 30})
        self.assertEqual(ocpview._built_pose(joints, "saved in the tab"), built)
        self.assertEqual(ocpview._built_pose(None), {"values": {}, "choices": {}})

    def test_the_inputs_explanations_are_merged(self):
        first = lambda pose: {"labels": [("at", f"pitch {pose['values']['pitch']}")], "caption": "one"}
        second = lambda pose: {"labels": ("at", "two"), "dims": [("a", "b")], "caption": "two"}
        merged = ocpview._explained([first, second], {"values": {"pitch": 5}, "choices": {}})
        self.assertEqual(merged, {"labels": [("at", "pitch 5"), ("at", "two")], "dims": [("a", "b")],
                                  "caption": "two"})

    def test_another_key_is_an_error_naming_the_right_ones(self):
        with self.assertRaisesRegex(ValueError, "labels, dims, highlight, caption, hud, drawings"):
            ocpview._explained([lambda pose: {"label": []}], {"values": {}, "choices": {}})


class JointsOfTest(unittest.TestCase):
    """Which function's joints ocpview takes: `<function>_joints()`, else `assembly_joints()`."""

    SPEC = {"joints": ["j"], "poses": ["p"], "pose_dependent": "cable*"}

    def test_assembly_joints_goes_with_every_function(self):
        module = types.SimpleNamespace(assembly_joints=lambda: self.SPEC)
        for function in ("assembly_parts", "assembly_reach"):
            self.assertEqual(ocpview._joints_of(module, function),
                             {"joints": ["j"], "poses": ["p"], "pose_dependent": ["cable*"], "choices": []})

    def test_a_function_built_at_another_pose_has_joints_of_its_own(self):
        module = types.SimpleNamespace(assembly_joints=lambda: self.SPEC,
                                       assembly_uplight_joints=lambda: {"joints": ["up"]})
        self.assertEqual(ocpview._joints_of(module, "assembly_uplight"),
                         {"joints": ["up"], "poses": [], "pose_dependent": [], "choices": []})
        self.assertEqual(ocpview._joints_of(module, "assembly_parts")["joints"], ["j"])

    def test_a_module_without_joints_has_none(self):
        self.assertIsNone(ocpview._joints_of(types.SimpleNamespace(), "assembly_parts"))

    def test_another_return_shape_is_an_error_naming_the_right_one(self):
        for wrong in (["j"], {"poses": ["p"]}, {"joints": ["j"], "options": ["c"]}):
            module = types.SimpleNamespace(assembly_joints=lambda wrong=wrong: wrong)
            with self.assertRaisesRegex(ValueError, "'joints': \\[Joint.*'choices': \\[Choice"):
                ocpview._joints_of(module, "assembly_parts")

    def test_choices_come_with_the_joints_or_alone(self):
        module = types.SimpleNamespace(assembly_joints=lambda: {"joints": ["j"], "choices": "c"})
        self.assertEqual(ocpview._joints_of(module, "assembly_parts"),
                         {"joints": ["j"], "poses": [], "pose_dependent": [], "choices": ["c"]})
        module = types.SimpleNamespace(assembly_joints=lambda: {"choices": ["c", "d"]})
        self.assertEqual(ocpview._joints_of(module, "assembly_parts"),
                         {"joints": [], "poses": [], "pose_dependent": [], "choices": ["c", "d"]})

    def test_several_inputs_choices_are_merged_as_their_joints_are(self):
        one = {"joints": ["j"], "poses": [], "pose_dependent": [], "choices": ["c"]}
        other = {"joints": [], "poses": ["p"], "pose_dependent": [], "choices": ["d"]}
        self.assertEqual(ocpview._merge_joints([one, None, other]),
                         {"joints": ["j"], "poses": ["p"], "pose_dependent": [], "choices": ["c", "d"]})


@needs_joints
class MechanismTest(unittest.TestCase):
    """The joints of a module, on ocpview's flat part names."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(EXAMPLES))
        import gimbal
        cls.spec = ocpview._joints_of(gimbal, "assembly_parts")
        cls.labels = [label for label, _, _ in ocpview._parts(gimbal.assembly_parts())]

    def test_a_compound_s_label_takes_its_children_by_their_shown_names(self):
        kw = ocpview._mechanism(self.spec, self.labels, self.labels, "reach")
        self.assertEqual({j.name: j.parts for j in kw["joints"]},
                         {"pitch": ["pitch arm\u2215beam", "pitch arm\u2215hub"],
                          "yaw": ["head\u2215neck", "head\u2215lamp"], "idler": ["idler\u2215disc", "idler\u2215tab"]})
        self.assertEqual(kw["pose_dependent"], ["cable"])
        self.assertEqual(kw["pose"], "reach")
        self.assertEqual([p.name for p in kw["poses"]], ["reach", "stowed", "low"])

    def test_show_accepts_what_it_makes(self):
        from ocp_viewer.mechanism import check_mechanism
        kw = ocpview._mechanism(self.spec, self.labels, self.labels, {"pitch": 30, "yaw": -20})
        check_mechanism(kw["joints"], kw["poses"], kw["pose"], kw["pose_dependent"])

    def test_a_glob_that_names_no_part_is_an_error(self):
        spec = dict(self.spec, joints=[Joint("arm", parts=["pitch arn"], axis=(0, 1, 0), origin=(0, 0, 0), at=0,
                                             limits=(-1, 1))])
        with self.assertRaisesRegex(ValueError, "pitch arn"):
            ocpview._mechanism(spec, self.labels, self.labels)

    def test_a_joint_whose_parts_are_hidden_is_left_out_with_its_pose_values(self):
        shown = [label for label in self.labels if not label.startswith("idler")]
        spec = dict(self.spec)
        joints = [j for j in self.spec["joints"] if j.name != "idler"]
        spec["joints"] = joints + [Joint("spin", parts=["idler"], axis=(0, 1, 0), origin=(0, 0, 50), at=0,
                                         limits=(-90, 90))]
        spec["poses"] = [Pose("p", pitch=10, spin=45)]
        kw = ocpview._mechanism(spec, self.labels, shown, {"pitch": 5, "spin": 20})
        self.assertEqual([j.name for j in kw["joints"]], ["pitch", "yaw"])
        self.assertEqual(kw["poses"][0].values, {"pitch": 10})
        self.assertEqual(kw["pose"], {"pitch": 5})

    def test_hiding_the_parts_a_shown_joint_hangs_on_is_an_error(self):
        shown = [label for label in self.labels if not label.startswith("pitch arm")]
        with self.assertRaisesRegex(ValueError, "'pitch'.*'yaw'.*--focus"):
            ocpview._mechanism(self.spec, self.labels, shown)

    def _two_way_idler(self):
        """The gimbal with its idler sliding two ways: "along" has no part of its own, "across" hangs on it."""
        joints = [j for j in self.spec["joints"] if j.name != "idler"]
        joints += [Joint("along", parts=[], axis=(1, 0, 0), origin=None, at=0, limits=(-5, 5), kind="prismatic"),
                   Joint("across", parent="along", parts=["idler"], axis=(0, 0, 1), origin=None, at=0, limits=(-5, 5),
                         kind="prismatic")]
        return dict(self.spec, joints=joints, poses=[Pose("aside", along=4, across=-3)])

    def test_a_joint_without_parts_carries_the_joints_on_it(self):
        from ocp_viewer.mechanism import check_mechanism
        items = ocpview._parts(sys.modules["gimbal"].assembly_parts())
        kw = ocpview._mechanism(self._two_way_idler(), self.labels, self.labels, "aside")
        self.assertEqual({j.name: j.parts for j in kw["joints"]}["along"], [])
        check_mechanism(kw["joints"], kw["poses"], kw["pose"], kw.get("pose_dependent"))
        posed = dict(zip(self.labels, ocpview._posed(items, kw)))
        built = dict((label, shape) for label, shape, _ in items)
        moved = posed["idler/tab"].bounding_box().min - built["idler/tab"].bounding_box().min
        self.assertEqual((round(moved.X, 6), round(moved.Y, 6), round(moved.Z, 6)), (4, 0, -3))

    def test_a_joint_without_parts_goes_with_the_hidden_joints_on_it(self):
        shown = [label for label in self.labels if not label.startswith("idler")]
        kw = ocpview._mechanism(self._two_way_idler(), self.labels, shown, {"pitch": 5, "along": 2, "across": 1})
        self.assertEqual([j.name for j in kw["joints"]], ["pitch", "yaw"])
        self.assertEqual(kw["poses"][0].values, {})
        self.assertEqual(kw["pose"], {"pitch": 5})

    def test_a_joint_without_parts_that_carries_no_joint_is_an_error(self):
        spec = self._two_way_idler()
        spec["joints"] = [j for j in spec["joints"] if j.name != "across"]
        with self.assertRaisesRegex(ValueError, "'along' has no parts and is no joint's parent"):
            ocpview._mechanism(dict(spec, poses=[]), self.labels, self.labels)

    def _idler_by_function(self):
        """The gimbal with its idler's turn a function of pitch and yaw."""
        joints = [j for j in self.spec["joints"] if j.name != "idler"]
        idler = next(j for j in self.spec["joints"] if j.name == "idler")
        import dataclasses
        joints.append(dataclasses.replace(idler, follows=(("pitch", "yaw"), lambda pitch, yaw: -2 * pitch + yaw)))
        return dict(self.spec, joints=joints)

    def test_a_follower_by_a_function_is_posed_by_its_function(self):
        from ocp_viewer.mechanism import check_mechanism
        items = ocpview._parts(sys.modules["gimbal"].assembly_parts())
        kw = ocpview._mechanism(self._idler_by_function(), self.labels, self.labels, {"pitch": -40, "yaw": 100})
        check_mechanism(kw["joints"], kw["poses"], kw["pose"], kw.get("pose_dependent"))
        posed = dict(zip(self.labels, ocpview._posed(items, kw)))
        # 80 + 100 = 180 degrees about z=50: the tab (z 58..66) points down
        self.assertAlmostEqual(posed["idler/tab"].bounding_box().min.Z, 50 - 16, places=3)

    def test_hiding_a_leader_of_a_follower_by_a_function_is_an_error(self):
        shown = [label for label in self.labels if not label.startswith("head")]
        with self.assertRaisesRegex(ValueError, "'yaw'.*'idler'.*--focus"):
            ocpview._mechanism(self._idler_by_function(), self.labels, shown)

    def test_a_hidden_pose_dependent_part_is_left_out(self):
        shown = [label for label in self.labels if label != "cable"]
        self.assertNotIn("pose_dependent", ocpview._mechanism(self.spec, self.labels, shown))

    def test_a_name_with_glob_characters_names_only_its_part(self):
        labels = ["bolt [M3]", "bolt M"]
        spec = {"joints": [Joint("turn", parts=["bolt ?M3?"], axis=(0, 0, 1), origin=(0, 0, 0), at=0,
                                 limits=(-1, 1))], "poses": [], "pose_dependent": []}
        parts = ocpview._mechanism(spec, labels, labels)["joints"][0].parts
        self.assertEqual(parts, ["bolt [[]M3]"])
        import fnmatch
        self.assertEqual([n for n in labels if fnmatch.fnmatchcase(n, parts[0])], ["bolt [M3]"])

    def test_a_picture_is_framed_on_the_parts_where_the_page_draws_them(self):
        import dataclasses
        items = ocpview._parts(sys.modules["gimbal"].assembly_parts())
        pitch, *others = self.spec["joints"]
        spec = dict(self.spec, joints=[dataclasses.replace(pitch, limits=(-90, 90)), *others])
        kw = ocpview._mechanism(spec, self.labels, self.labels, {"pitch": -90, "yaw": 90})
        posed = dict(zip(self.labels, ocpview._posed(items, kw)))
        beam, lamp, tab = (posed[n].bounding_box() for n in ("pitch arm/beam", "head/lamp", "idler/tab"))
        # The arm straight up: -90 about +y lifts its tip (x 62) above the pitch axis (z 90)
        self.assertAlmostEqual(beam.max.Z, 90 + 62, places=3)
        # The lamp (x 47..87, y -9..9, z 57.5..69.5) turns 90 about the yaw axis x=55 first (x 46..64,
        # y -8..32), then rides up with the arm: x = 90 - z, z = 90 + x
        self.assertAlmostEqual(lamp.min.X, 90 - 69.5, places=3)
        self.assertAlmostEqual(lamp.max.Y, 32, places=3)
        self.assertAlmostEqual(lamp.max.Z, 90 + 64, places=3)
        # The idler follows -2:1, so 180 degrees about z=50: its tab (z 58..66) points down
        self.assertAlmostEqual(tab.min.Z, 50 - 16, places=3)
        self.assertIs(posed["base plate"], items[0][1])

    def test_without_a_pose_the_parts_are_framed_as_built(self):
        items = ocpview._parts(sys.modules["gimbal"].assembly_parts())
        kw = ocpview._mechanism(self.spec, self.labels, self.labels)
        self.assertEqual(ocpview._posed(items, kw), [shape for _, shape, _ in items])


@needs_choices
class ChoicesTest(unittest.TestCase):
    """A module's choices, which ocpview passes on to the viewer as they are."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(EXAMPLES))
        import gimbal
        cls.joints = ocpview._joints_of(gimbal, "assembly_parts")
        cls.labels = [label for label, _, _ in ocpview._parts(gimbal.assembly_parts())]
        cls.choices = [Choice("head", ["short", "long"], at="short", note="the lamp's length"),
                       Choice("idler side", ["left", "right", "none"], at="left")]

    def test_choices_go_to_show_beside_the_joints(self):
        from ocp_viewer.mechanism import check_mechanism
        kw = ocpview._mechanism(dict(self.joints, choices=self.choices), self.labels, self.labels, "reach")
        self.assertEqual(kw["choices"], self.choices)
        self.assertEqual([j.name for j in kw["joints"]], ["pitch", "yaw", "idler"])
        mechanism = check_mechanism(kw["joints"], kw["poses"], kw["pose"], kw["pose_dependent"], kw["choices"])
        self.assertEqual([c["name"] for c in mechanism["choices"]], ["head", "idler side"])

    def test_choices_alone_need_no_joints(self):
        from ocp_viewer.mechanism import check_mechanism
        spec = {"joints": [], "poses": [], "pose_dependent": ["cable"], "choices": self.choices}
        kw = ocpview._mechanism(spec, self.labels, self.labels)
        self.assertEqual(kw, {"choices": self.choices, "pose_dependent": ["cable"]})
        check_mechanism(None, pose_dependent=kw["pose_dependent"], choices=kw["choices"])
        # Framed as built: there is no pose without joints.
        items = ocpview._parts(sys.modules["gimbal"].assembly_parts())
        self.assertEqual(ocpview._posed(items, kw), [shape for _, shape, _ in items])

    def test_choices_stay_when_every_joint_s_parts_are_hidden(self):
        shown = [label for label in self.labels if label in ("base plate", "pillar")]
        kw = ocpview._mechanism(dict(self.joints, choices=self.choices), self.labels, shown)
        self.assertEqual(kw, {"choices": self.choices})

    def test_list_prints_them_after_the_joints_and_poses(self):
        items = ocpview._parts(sys.modules["gimbal"].assembly_parts())
        lines = ocpview._listing(items, dict(self.joints, choices=self.choices))
        self.assertTrue(lines[0].startswith("base plate"))
        self.assertIn("joint yaw (revolute, under pitch): at 0, limits -120..120; parts head/neck, head/lamp",
                      lines)
        self.assertEqual(lines[-3:], ["pose low: pitch=55 yaw=-30",
                                      "choice head: at short, options short, long",
                                      "choice idler side: at left, options left, right, none"])

    def test_a_spec_without_choices_gives_none(self):
        kw = ocpview._mechanism(self.joints, self.labels, self.labels)
        self.assertNotIn("choices", kw)
        spec = {key: value for key, value in self.joints.items() if key != "choices"}   # as shot() callers may give
        self.assertNotIn("choices", ocpview._mechanism(spec, self.labels, self.labels))


@needs_joints
class SavedPoseTest(unittest.TestCase):
    """A configuration the user saved, as the headless viewer gets it (it does not know the live tab's)."""

    SAVED = [{"name": "too close", "values": {"pitch": 75, "idler": 3, "old joint": 5}, "note": None, "time": 0}]

    def setUp(self):
        self.JOINTS = [Joint("pitch", parts=["arm"], axis=(0, 1, 0), origin=(0, 0, 0), at=0, limits=(-40, 60)),
                       Joint("idler", parts=["idler"], axis=(0, 1, 0), origin=(0, 0, 0), at=0, limits=(-90, 90),
                             follows=("pitch", -2))]

    def test_values_fit_the_joints_as_the_page_fits_them(self):
        self.assertEqual(ocpview._saved_values("too close", self.SAVED, self.JOINTS), {"pitch": 60})

    def test_an_unknown_name_has_no_values(self):
        self.assertIsNone(ocpview._saved_values("far", self.SAVED, self.JOINTS))

    def test_an_agent_s_pose_and_joint_values_need_no_viewer(self):
        for pose in ("task", {"pitch": 10}):
            kw = {"joints": self.JOINTS, "poses": [Pose("task", pitch=20)], "pose": pose}
            self.assertEqual(ocpview._resolve_saved_pose(kw, "lamp", "main"), (kw, {}))


if __name__ == "__main__":
    unittest.main()
