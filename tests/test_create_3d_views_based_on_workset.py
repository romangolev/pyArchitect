# -*- coding: utf-8 -*-
import unittest

import revit_stubs

revit_stubs.install()

import core.views as views
import tools.workset_views as ws_views


class ViewFamily(object):
    ThreeDimensional = "ThreeDimensional"


class ViewFamilyType(object):
    Id = "3d-type-id"
    ViewFamily = ViewFamily.ThreeDimensional


original_view_type_3d = views.view_type_3d
views.view_type_3d = lambda doc: ViewFamilyType()
try:
    script = revit_stubs.load_script(
        "pyArchitect.tab", "Coordination.panel", "coord1.stack",
        "Create3DViewsBasedOnWorkset.pushbutton", "script.py")
finally:
    views.view_type_3d = original_view_type_3d


class Workset(object):
    def __init__(self, workset_id, name):
        self.Id = workset_id
        self.Name = name


class Parameter(object):
    IsReadOnly = False

    def __init__(self, events):
        self.events = events

    def Set(self, value):
        self.events.append(("template", value))


class View(object):
    IsTemplate = False

    def __init__(self, view_id, name=None, fail_visibility=False):
        self.Id = view_id
        self.Name = name
        self.events = []
        self.fail_visibility = fail_visibility

    def get_Parameter(self, key):
        return Parameter(self.events)

    def SetWorksetVisibility(self, workset_id, visibility):
        if self.fail_visibility:
            raise ValueError("locked by template")
        self.events.append(("visibility", workset_id, visibility))


class View3D(object):
    created = []
    fail_visibility = False

    @classmethod
    def CreateIsometric(cls, doc, view_type_id):
        view = View("new-{}".format(len(cls.created) + 1),
                    fail_visibility=cls.fail_visibility)
        cls.created.append((doc, view_type_id, view))
        doc.views.append(view)
        return view


class Collector(object):
    def __init__(self, items):
        self.items = list(items)

    def __iter__(self):
        return iter(self.items)

    def ToElements(self):
        return self.items


class FilteredElementCollector(object):
    def __init__(self, doc):
        self.doc = doc

    def OfClass(self, cls):
        if cls is View3D:
            return Collector(self.doc.views)
        if cls is ViewFamilyType:
            return Collector([ViewFamilyType()])
        return Collector([])


class BuiltInParameter(object):
    VIEW_TEMPLATE = "VIEW_TEMPLATE"


class ElementId(object):
    InvalidElementId = "invalid"


class WorksetVisibility(object):
    Visible = "Visible"
    Hidden = "Hidden"


class FakeDB(object):
    View3D = View3D
    ViewFamilyType = ViewFamilyType
    ViewFamily = ViewFamily
    FilteredElementCollector = FilteredElementCollector
    BuiltInParameter = BuiltInParameter
    ElementId = ElementId
    WorksetVisibility = WorksetVisibility


class Document(object):
    def __init__(self, existing=None):
        self.views = list(existing or [])
        self.deleted = []

    def Delete(self, element_id):
        self.deleted.append(element_id)
        self.views = [view for view in self.views if view.Id != element_id]


class Create3DViewsTests(unittest.TestCase):

    def setUp(self):
        self.db = views.DB
        self.ws_db = ws_views.DB
        self.script_doc = script["doc"]
        self.create3d = script["create3D"]

        views.DB = FakeDB
        ws_views.DB = FakeDB
        script["doc"] = Document()
        View3D.created = []
        View3D.fail_visibility = False

    def tearDown(self):
        views.DB = self.db
        ws_views.DB = self.ws_db
        script["doc"] = self.script_doc
        script["create3D"] = self.create3d
        View3D.fail_visibility = False

    def test_template_is_cleared_before_workset_visibility(self):
        self.create3d([Workset("ws1", "A"), Workset("ws2", "B")])

        self.assertEqual(len(View3D.created), 2)
        first = View3D.created[0][2]
        second = View3D.created[1][2]
        self.assertEqual(
            first.events[:3],
            [
                ("template", "invalid"),
                ("visibility", "ws1", "Visible"),
                ("visibility", "ws2", "Hidden"),
            ],
        )
        self.assertEqual(first.Name, "A")
        self.assertEqual(
            second.events[:3],
            [
                ("template", "invalid"),
                ("visibility", "ws1", "Hidden"),
                ("visibility", "ws2", "Visible"),
            ],
        )
        self.assertEqual(second.Name, "B")

    def test_an_existing_matching_view_is_reused_and_updated(self):
        existing = View("existing", name="A")
        duplicate = View("duplicate", name="A")
        script["doc"] = Document([existing, duplicate])

        self.create3d([Workset("ws1", "A"), Workset("ws2", "B")])

        self.assertEqual(script["doc"].deleted, ["duplicate"])
        self.assertEqual(
            existing.events[:3],
            [
                ("template", "invalid"),
                ("visibility", "ws1", "Visible"),
                ("visibility", "ws2", "Hidden"),
            ],
        )
        self.assertEqual(len(View3D.created), 1)
        self.assertEqual(View3D.created[0][2].Name, "B")

    def test_matching_view_name_ignores_case(self):
        existing = View("existing", name="a")
        script["doc"] = Document([existing])

        self.create3d([Workset("ws1", "A")])

        self.assertEqual(len(View3D.created), 0)
        self.assertEqual(
            existing.events,
            [
                ("template", "invalid"),
                ("visibility", "ws1", "Visible"),
            ],
        )

    def test_failure_is_reported_instead_of_swallowed(self):
        View3D.fail_visibility = True
        with self.assertRaises(ValueError):
            self.create3d([Workset("ws1", "A")])

    def test_main_alerts_with_the_error(self):
        alerts = []

        class Forms(object):
            @staticmethod
            def alert(message, **kwargs):
                alerts.append(message)

        class Transaction(object):
            def __init__(self):
                self.events = []

            def Start(self, name):
                self.events.append("start")

            def Commit(self):
                self.events.append("commit")

            def RollBack(self):
                self.events.append("rollback")

            def Dispose(self):
                self.events.append("dispose")

        def fail(worksets):
            raise ValueError("boom")

        forms_before = script["forms"]
        transaction_before = script["t"]
        create_before = script["create3D"]
        transaction = Transaction()
        script["forms"] = Forms
        script["t"] = transaction
        script["create3D"] = fail
        try:
            script["main"]()
        finally:
            script["forms"] = forms_before
            script["t"] = transaction_before
            script["create3D"] = create_before

        self.assertEqual(transaction.events, ["start", "rollback", "dispose"])
        self.assertEqual(alerts, ["Error occured: boom"])


if __name__ == "__main__":
    unittest.main()
