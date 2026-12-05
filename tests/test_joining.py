# -*- coding: utf-8 -*-
import unittest

import revit_stubs

revit_stubs.install()

from tools import joining

TOUCHING = joining.touching
JOIN = joining.join
UNJOIN_PAIRS = joining.unjoin_pairs


class Element(object):
    def __init__(self, element_id):
        self.Id = element_id


class JoinIntersectingTests(unittest.TestCase):

    def setUp(self):
        self.joined = []
        self.touching = {}
        self.seconds = []
        joining.touching = lambda doc, first, candidates: [
            s for s in self.seconds if s.Id in self.touching.get(first.Id, ())]
        joining.join = lambda doc, a, b: self.joined.append((a.Id, b.Id)) or True

    def join_intersecting(self, firsts, seconds):
        self.seconds = seconds
        return joining.join_intersecting(None, firsts, seconds)

    def test_only_elements_that_touch_are_joined(self):
        self.touching = {1: {2}}
        count = self.join_intersecting([Element(1)], [Element(2), Element(3)])
        self.assertEqual((count, self.joined), (1, [(1, 2)]))

    def test_an_element_in_both_groups_is_not_joined_to_itself(self):
        wall = Element(1)
        self.touching = {1: {1, 2}}
        self.join_intersecting([wall], [wall, Element(2)])
        self.assertEqual(self.joined, [(1, 2)])


class FakeJoinUtils(object):
    def __init__(self, joined=(), fail=()):
        self.joined = set(joined)
        self.fail = set(fail)

    def AreElementsJoined(self, doc, a, b):
        return frozenset((a.Id, b.Id)) in self.joined

    def JoinGeometry(self, doc, a, b):
        if a.Id in self.fail or b.Id in self.fail:
            raise ValueError("cannot join")
        self.joined.add(frozenset((a.Id, b.Id)))

    def UnjoinGeometry(self, doc, a, b):
        self.joined.discard(frozenset((a.Id, b.Id)))


class FakeDB(object):
    def __init__(self, utils):
        self.JoinGeometryUtils = utils


class Doc(object):
    def GetElement(self, element_id):
        return Element(element_id)


class BoxlessElement(Element):
    def get_BoundingBox(self, view):
        return None


class Candidates(object):
    Count = 2


class JoinHelpersTests(unittest.TestCase):

    def setUp(self):
        self.db = joining.DB
        self.utils = FakeJoinUtils(fail={9})
        joining.DB = FakeDB(self.utils)

    def tearDown(self):
        joining.DB = self.db

    def test_an_element_without_geometry_has_no_touching_candidates(self):
        self.assertEqual(TOUCHING(None, BoxlessElement(1), Candidates()), [])

    def test_an_element_revit_cannot_join_is_skipped_not_raised(self):
        self.assertFalse(JOIN(None, Element(9), Element(2)))
        self.assertTrue(JOIN(None, Element(1), Element(2)))

    def test_pairs_reported_disjoint_are_unjoined(self):
        JOIN(None, Element(1), Element(2))
        count = UNJOIN_PAIRS(Doc(), [[1, 2], [3, 4], [5]])
        self.assertEqual((count, self.utils.joined), (1, set()))


if __name__ == "__main__":
    unittest.main()
