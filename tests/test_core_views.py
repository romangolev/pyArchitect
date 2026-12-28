# -*- coding: utf-8 -*-
import unittest

import revit_stubs

class ViewFamily(object):
    ThreeDimensional = "ThreeDimensional"


revit_stubs.install()
revit_stubs.stub("Autodesk.Revit.DB", ViewFamily=ViewFamily)

from core import views


class ViewType(object):
    def __init__(self, family):
        self.ViewFamily = family


class ViewType3DTests(unittest.TestCase):

    def test_the_first_3d_type_is_returned(self):
        wanted = ViewType(ViewFamily.ThreeDimensional)
        views.view_types = lambda doc: [ViewType("Section"), wanted]
        self.assertIs(views.view_type_3d(None), wanted)

    def test_none_when_the_model_has_no_3d_type(self):
        views.view_types = lambda doc: [ViewType("Section")]
        self.assertIsNone(views.view_type_3d(None))


class FakeBuiltInParameter(object):
    VIEW_TEMPLATE = "VIEW_TEMPLATE"


class FakeElementId(object):
    InvalidElementId = "invalid"


class FakeDB(object):
    BuiltInParameter = FakeBuiltInParameter
    ElementId = FakeElementId


class Parameter(object):
    def __init__(self, read_only=False, error=None):
        self.IsReadOnly = read_only
        self.error = error
        self.values = []

    def Set(self, value):
        if self.error is not None:
            raise self.error
        self.values.append(value)


class TemplateView(object):
    def __init__(self, parameter):
        self.parameter = parameter

    def get_Parameter(self, key):
        return self.parameter


class RemoveViewTemplateTests(unittest.TestCase):

    def setUp(self):
        self.db = views.DB
        views.DB = FakeDB

    def tearDown(self):
        views.DB = self.db

    def test_removes_the_assigned_template(self):
        parameter = Parameter()
        self.assertTrue(views.remove_view_template(TemplateView(parameter)))
        self.assertEqual(parameter.values, [FakeElementId.InvalidElementId])

    def test_ignores_a_missing_template_parameter(self):
        self.assertFalse(views.remove_view_template(TemplateView(None)))

    def test_ignores_a_read_only_template_parameter(self):
        parameter = Parameter(read_only=True)
        self.assertFalse(views.remove_view_template(TemplateView(parameter)))
        self.assertEqual(parameter.values, [])

    def test_does_not_swallow_a_failed_clear(self):
        parameter = Parameter(error=ValueError("locked"))
        with self.assertRaises(ValueError):
            views.remove_view_template(TemplateView(parameter))


if __name__ == "__main__":
    unittest.main()
