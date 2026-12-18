"""Tests of ocpview's pure parts; the rest needs a viewer and a browser.

  python3 -B -m unittest discover -s .agentic/skills/cad/scripts      # from the home repo
"""
import unittest

import ocpview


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
        self.assertEqual(ocpview._transparency("axis", self.LABELS), {"see_through": ["axis/belt", "axis/pulley"]})

    def test_a_glob_that_matches_no_part_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "carirage"):
            ocpview._transparency("carirage", self.LABELS)


if __name__ == "__main__":
    unittest.main()
