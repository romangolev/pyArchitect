# -*- coding: utf-8 -*-
"""Create or update one 3D view per workset."""

import Autodesk.Revit.DB as DB

import core.views as views
if not hasattr(views, "View3DService"):
    try:
        reload(views)
    except NameError:
        import importlib
        importlib.reload(views)
from core.views import View3DService, remove_view_template


class WorksetViewService(View3DService):
    """Reconcile a 3D view for every user workset."""

    def reconcile(self, worksets):
        results = []
        for workset in worksets:
            matches = self.find_by_name(workset.Name)
            if matches:
                view = self.keep_single(matches)
                remove_view_template(view)
                status = "UPDATED"
            else:
                view = self.create_view(workset.Name, clear_template=True)
                status = "CREATED"
            self.apply_visibility(view, workset, worksets)
            results.append((view, status))
        return results

    @staticmethod
    def apply_visibility(view, visible_workset, worksets):
        for workset in worksets:
            if workset.Name == visible_workset.Name:
                visibility = DB.WorksetVisibility.Visible
            else:
                visibility = DB.WorksetVisibility.Hidden
            view.SetWorksetVisibility(workset.Id, visibility)
