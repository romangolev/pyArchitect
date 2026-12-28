# -*- coding: utf-8 -*-
# pylint: skip-file
# by Roman Golev

import clr
clr.AddReference("RevitAPI")
import Autodesk
import Autodesk.Revit.DB as DB
from Autodesk.Revit.UI import *
from Autodesk.Revit.DB import FilteredWorksetCollector
from pyrevit import forms
from core.views import view_type_3d
from tools.workset_views import WorksetViewService

doc = __revit__.ActiveUIDocument.Document # type: ignore
uidoc = __revit__.ActiveUIDocument  # type: ignore
uiapp = __revit__ # type: ignore
app = uiapp.Application
t = DB.Transaction(doc)

worksets = []

if doc.IsWorkshared == True:
    wsCollector = FilteredWorksetCollector(doc).ToWorksets()
    for workset in  wsCollector:
        if workset.Kind == DB.WorksetKind.UserWorkset:
            worksets.append(workset)
        else:
            pass
else:
    forms.alert("File is not workshared")

view_type = view_type_3d(doc)
if view_type is None:
    forms.alert("No 3D view type found in the project.", exitscript=True)
viewFamTypeId = view_type.Id

views3d = []
def create3D(worksets):
    return WorksetViewService(doc).reconcile(worksets)


def main():
    try:
        t.Start('Create 3D')
        create3D(worksets)
        t.Commit()
    except Exception as error:
        t.RollBack()
        t.Dispose()
        forms.alert("Error occured: {}".format(error))


if __name__ == '__main__':
    main()