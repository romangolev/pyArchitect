# -*- coding: utf-8 -*-
# pylint: skip-file
# by Roman Golev

"""Join the geometry of two groups of elements where they really meet.

Pairs whose bounding boxes meet are joined, so elements that only touch (a
column on a footing, a wall under a floor) are joined too. Pairs that Revit then
reports as joined but not intersecting are unjoined again, so no warning stays.
"""

import Autodesk.Revit.DB as DB
from System.Collections.Generic import List

from core.selectionhelpers import id_value
from core.transaction import WrappedTransaction, WrappedTransactionGroup
from core.warningsuppressor import WarningSuppressor

TOUCH_TOLERANCE = 0.01


class DisjointJoins(WarningSuppressor):
    """Suppress warnings and remember the pairs Revit reports as disjoint."""

    def __init__(self):
        self.pairs = []

    def PreprocessFailures(self, failuresAccessor):
        disjoint = (DB.BuiltInFailures.JoinElementsFailures.JoiningDisjoint.Guid,
                    DB.BuiltInFailures.JoinElementsFailures.JoiningDisjointWarn.Guid)
        for failure in failuresAccessor.GetFailureMessages():
            if failure.GetFailureDefinitionId().Guid in disjoint:
                self.pairs.append(list(failure.GetFailingElementIds()))
        return WarningSuppressor.PreprocessFailures(self, failuresAccessor)


def join_intersecting(doc, firsts, seconds):
    """Join every element of `firsts` with the elements of `seconds` it touches.

    Runs its own transactions.

    Args:
        doc (DB.Document): the active document.
        firsts (list[DB.Element]): the first group.
        seconds (list[DB.Element]): the second group.

    Returns:
        (int): the number of pairs left joined.
    """
    disjoint = DisjointJoins()
    with WrappedTransactionGroup(doc, "Join Elements"):
        with WrappedTransaction(doc, "Join Elements", warning_suppressor=disjoint):
            count = join_all(doc, firsts, seconds)
        with WrappedTransaction(doc, "Unjoin", warning_suppressor=True):
            count -= unjoin_pairs(doc, disjoint.pairs)
    return count


def join_all(doc, firsts, seconds):
    """Join every element of `firsts` with the `seconds` near it; the count."""
    candidates = List[DB.ElementId]([second.Id for second in seconds])
    count = 0
    for first in firsts:
        for second in touching(doc, first, candidates):
            if id_value(second.Id) != id_value(first.Id) \
                    and join(doc, first, second):
                count += 1
    return count


def touching(doc, first, candidates):
    """Return the `candidates` whose bounding box meets the one of `first`."""
    box = first.get_BoundingBox(None)
    if not candidates.Count or box is None:
        return []
    near = DB.BoundingBoxIntersectsFilter(DB.Outline(box.Min, box.Max),
                                          TOUCH_TOLERANCE)
    return DB.FilteredElementCollector(doc, candidates) \
        .WherePasses(near).ToElements()


def join(doc, first, second):
    """Join two elements unless they are joined already; True when joined."""
    try:
        if DB.JoinGeometryUtils.AreElementsJoined(doc, first, second):
            return False
        DB.JoinGeometryUtils.JoinGeometry(doc, first, second)
        return True
    except Exception:
        return False


def unjoin_pairs(doc, pairs):
    """Unjoin each pair of element ids that is still joined; the count."""
    count = 0
    for ids in pairs:
        elements = [doc.GetElement(element_id) for element_id in ids]
        if len(elements) != 2:
            continue
        try:
            if DB.JoinGeometryUtils.AreElementsJoined(doc, *elements):
                DB.JoinGeometryUtils.UnjoinGeometry(doc, *elements)
                count += 1
        except Exception:
            pass
    return count
