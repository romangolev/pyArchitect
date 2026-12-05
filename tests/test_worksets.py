# -*- coding: utf-8 -*-
import unittest

import revit_stubs

revit_stubs.install()

import tools.worksets as ws


class SubTransaction(object):
    log = []

    def __init__(self, doc):
        pass

    def Start(self):
        pass

    def Commit(self):
        SubTransaction.log.append("commit")

    def RollBack(self):
        SubTransaction.log.append("rollback")


class FakeDB(object):
    SubTransaction = SubTransaction


class ApplyOneTests(unittest.TestCase):

    def setUp(self):
        self.db = ws.DB
        ws.DB = FakeDB()
        SubTransaction.log = []

    def tearDown(self):
        ws.DB = self.db

    def test_an_applied_fix_is_committed(self):
        self.assertIsNone(ws.apply_one(None, None, lambda doc, fix: None))
        self.assertEqual(SubTransaction.log, ["commit"])

    def test_a_skipped_fix_is_rolled_back_with_its_reason(self):
        reason = ws.apply_one(None, None, lambda doc, fix: u"busy")
        self.assertEqual((reason, SubTransaction.log), (u"busy", ["rollback"]))

    def test_a_revit_error_is_rolled_back_and_reported(self):
        def fail(doc, fix):
            raise ValueError(u"boom")
        reason = ws.apply_one(None, None, fail)
        self.assertEqual(reason, ws.S("skip.revit_error", u"boom"))
        self.assertEqual(SubTransaction.log, ["rollback"])


if __name__ == "__main__":
    unittest.main()
