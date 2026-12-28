# -*- coding: utf-8 -*-
# pylint: skip-file
# by Roman Golev

import Autodesk.Revit.DB as DB


def view_types(doc):
    """Return every view family type of the document."""
    return DB.FilteredElementCollector(doc).OfClass(DB.ViewFamilyType) \
        .ToElements()


def view_type_3d(doc):
    """Return the first 3D view family type of the document, or None."""
    for view_type in view_types(doc):
        if view_type.ViewFamily == DB.ViewFamily.ThreeDimensional:
            return view_type
    return None


def remove_view_template(view):
    """Clear the view template assigned to ``view``, if it has one."""
    parameter = view.get_Parameter(DB.BuiltInParameter.VIEW_TEMPLATE)
    if parameter is None or parameter.IsReadOnly:
        return False
    parameter.Set(DB.ElementId.InvalidElementId)
    return True


class View3DService(object):
    """Shared lookup and creation logic for services managing 3D views."""

    def __init__(self, document):
        self.document = document

    def views(self):
        """Return every non-template 3D view of the document."""
        return [
            view
            for view in DB.FilteredElementCollector(self.document)
            .OfClass(DB.View3D)
            if not view.IsTemplate
        ]

    def find_by_name(self, name):
        """Return every non-template 3D view named ``name``, ignoring case."""
        wanted = name.lower()
        return [view for view in self.views() if view.Name.lower() == wanted]

    def keep_single(self, matches):
        """Delete duplicate matches after the first and return the first."""
        keeper = matches[0]
        for duplicate in matches[1:]:
            self.document.Delete(duplicate.Id)
        return keeper

    def create_view(self, name, clear_template=False):
        """Create an isometric 3D view named ``name``."""
        view_type = view_type_3d(self.document)
        if view_type is None:
            raise Exception("3D ViewFamilyType not found")
        view = DB.View3D.CreateIsometric(self.document, view_type.Id)
        if clear_template:
            remove_view_template(view)
        view.Name = name
        return view
