# -*- coding: utf-8 -*-
# pylint: skip-file
# by Roman Golev

import Autodesk.Revit.DB as DB
from core.selectionhelpers import CustomISelectionFilterByIdInclude, ID_WALLS, \
    get_selection_basic
from core.unitsconverter import UnitConverter

doc = __revit__.ActiveUIDocument.Document           # type: ignore
uidoc = __revit__.ActiveUIDocument                  # type: ignore
uiapp = __revit__                                   # type: ignore


def is_solid(item):
    return isinstance(item, DB.Solid)


def is_instance(item):
    return isinstance(item, DB.GeometryInstance)


def solids(geometry):
    """Yield the solids of `geometry`, including those of family instances."""
    for item in geometry:
        if is_solid(item):
            yield item
        elif is_instance(item):
            for solid in solids(item.GetInstanceGeometry()):
                yield solid


def element_volume(element):
    """Return the volume of `element` in m³, from its geometry when needed."""
    computed = element.get_Parameter(DB.BuiltInParameter.HOST_VOLUME_COMPUTED)
    volume = computed.AsDouble() if computed is not None else 0
    if not volume:
        volume = sum(solid.Volume
                     for solid in solids(element.get_Geometry(DB.Options())))
    return UnitConverter.convertDoubleToM3(uiapp, volume)


def main():
    selection = get_selection_basic(
        uidoc, CustomISelectionFilterByIdInclude(ID_WALLS))
    volumes = []
    for item in selection:
        element = doc.GetElement(item)
        try:
            volume = element_volume(element)
        except Exception:
            print("Couldn't get the volume of element {}".format(element.Id))
            continue
        volumes.append(volume)
        print(volume)
    print("Summary : {}".format(sum(volumes)) + " m³")


if __name__ == '__main__':
    main()
