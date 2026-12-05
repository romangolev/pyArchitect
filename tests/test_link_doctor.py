# -*- coding: utf-8 -*-
import unittest

import revit_stubs

revit_stubs.install()

import tools.link_doctor as ld


class Element(object):
    def __init__(self, element_id, workset):
        self.Id = element_id
        self.WorksetId = workset


class Link(object):
    def __init__(self, file_name, worksets):
        self.file_name = file_name
        self.target = ld.file2ws_name(file_name)
        self._elements = [Element(file_name + str(i), ws)
                          for i, ws in enumerate(worksets)]

    def elements(self):
        return self._elements

    def element_ids(self):
        return set(e.Id for e in self._elements)


class Workset(object):
    def __init__(self, key, name):
        self.Id = key
        self.Name = name


class Table(object):
    def __init__(self, worksets):
        self.worksets = worksets

    def GetWorkset(self, key):
        return self.worksets[key]


class Doc(object):
    def __init__(self, worksets):
        self.table = Table(worksets)

    def GetWorksetTable(self):
        return self.table


def diagnose(names, links, contents=None):
    worksets = dict((key, Workset(key, name)) for key, name in names.items())
    if contents is None:
        contents = {}
        for link in links:
            for e in link.elements():
                contents.setdefault(e.WorksetId, set()).add(e.Id)
    ld.user_worksets = lambda doc: worksets
    ld.workset_contents = lambda doc, key: set(contents.get(key, ()))
    ld.can_delete_worksets = lambda: True
    fixes, _ = ld._diagnose_worksets(Doc(worksets), links)
    return worksets, fixes


def kinds(fixes):
    return [(f.kind, f.name) for f in fixes]


class DiagnoseWorksetsTests(unittest.TestCase):

    def test_a_stale_link_workset_is_renamed_for_its_link(self):
        _, fixes = diagnose({1: u"Workset1", 2: u"##_RVT_OLD"},
                            [Link(u"A.rvt", [2, 2])])
        self.assertEqual(kinds(fixes), [("rename", u"##_RVT_A")])

    def test_a_link_on_a_legacy_workset_is_left_alone(self):
        _, fixes = diagnose({1: u"Workset1", 2: u"00_Links"},
                            [Link(u"A.rvt", [2, 2])])
        self.assertEqual(fixes, [])

    def test_a_shared_link_workset_is_deleted_once_its_links_move_off(self):
        _, fixes = diagnose({1: u"Workset1", 2: u"##_RVT_SHARED"},
                            [Link(u"A.rvt", [2, 2]), Link(u"B.rvt", [2, 2])])
        self.assertEqual(kinds(fixes), [("move", u"##_RVT_A"),
                                        ("move", u"##_RVT_B"),
                                        ("delete", u"##_RVT_SHARED")])

    def test_an_unticked_rename_leaves_the_emptied_workset_to_be_deleted(self):
        worksets, fixes = diagnose({1: u"Workset1", 2: u"##_RVT_OLD"},
                                   [Link(u"A.rvt", [2, 1])],
                                   contents={2: {u"A.rvt0"}})
        self.assertEqual(kinds(fixes), [("rename", u"##_RVT_A"),
                                        ("move", u"##_RVT_A")])
        move = fixes[1]
        self.assertEqual(move.workset_id, 2)
        ld.workset_contents = lambda doc, key: set()
        extra = ld._leftover_deletes(Doc(worksets), [move], [])
        self.assertEqual(kinds(extra), [("delete", u"##_RVT_OLD")])


if __name__ == "__main__":
    unittest.main()
