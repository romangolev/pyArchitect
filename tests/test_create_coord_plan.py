# -*- coding: utf-8 -*-
import unittest

import revit_stubs

script = revit_stubs.load_script(
    "pyArchitect.tab", "Coordination.panel", "CreateCoordPlan.pushbutton",
    "script.py")

FLOOR_PLAN = "FloorPlan"


class Name(object):
    def __init__(self, value):
        self.value = value

    def AsString(self):
        return self.value


class ViewType(object):
    def __init__(self, name, family=FLOOR_PLAN):
        self.name = name
        self.ViewFamily = family

    @property
    def Name(self):
        raise AttributeError("Name")

    def get_Parameter(self, key):
        return Name(self.name)


class Collector(object):
    def __init__(self, types):
        self.types = types

    def ToElements(self):
        return self.types


class ViewFamily(object):
    FloorPlan = FLOOR_PLAN


class FindViewTypeTests(unittest.TestCase):

    def setUp(self):
        script["DB"].ViewFamily = ViewFamily

    def tearDown(self):
        del script["DB"].ViewFamily

    def test_finds_the_coordination_plan_type_without_reading_name(self):
        wanted = ViewType(u"Coordination Plan")
        found = script["find_viewtype"](Collector([ViewType(u"Plan"), wanted]))
        self.assertIs(found, wanted)

    def test_reuses_the_suffixed_type_when_the_base_name_is_another_family(self):
        suffixed = ViewType(u"Coordination Plan 2")
        types = [ViewType(u"Coordination Plan", "ThreeDimensional"), suffixed]
        self.assertIs(script["find_viewtype"](Collector(types)), suffixed)

    def test_no_coordination_type_gives_none(self):
        self.assertIsNone(script["find_viewtype"](Collector([ViewType(u"Plan")])))


if __name__ == "__main__":
    unittest.main()
