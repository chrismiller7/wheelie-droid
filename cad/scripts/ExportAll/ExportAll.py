"""Fusion script: re-export everything the repo keeps from the droid model.

Run it with the "droid" design open and active:
Utilities > Add-Ins > Scripts and Add-Ins, click + next to "My Scripts",
pick this folder (cad/scripts/ExportAll), then Run.

It writes, relative to the repo root (three folders up from this file):
  cad/stl/<Part>.stl              9 printable parts, in print orientation
                                  (Z up, flat on the bed at Z = 0, centred)
  cad/f3d/<Part>.f3d              9 printable parts
  cad/Wheelie_Droid_assembly.f3d  the whole robot, REF parts included
  docs/images/droid_*.png         5 overview pictures of the whole robot
  docs/images/parts/<Part>.png    one picture per printable part

REF_ parts are never exported on their own. The design itself is not
changed or saved: visibility and the camera are put back afterwards.
docs/images/ports_labeled.png has hand-placed labels, so it is not touched.
"""

import math
import os
import struct
import traceback

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

# Printable parts, and which model axis points up on the print bed.
# The model is Y-up (front = +X). These are the lowest-overhang poses
# (45 deg rule): Head and Rear Leg print upside down, arms on their outer faces.
PRINT_UP = {
    "Torso": "+Y",
    "Torso Lid": "-Y",
    "Head": "-Y",
    "Neck Shell": "+Y",
    "Neck Coupler": "+Y",
    "Neck Servo Mount": "+Y",
    "Arm Left": "+Z",
    "Arm Right": "-Z",
    "Rear Leg": "-Y",
}

# Rotations that turn the chosen model axis into +Z (all proper rotations).
ROTATE = {
    "+Y": lambda x, y, z: (x, -z, y),
    "-Y": lambda x, y, z: (x, z, -y),
    "+Z": lambda x, y, z: (x, y, z),
    "-Z": lambda x, y, z: (x, -y, -z),
}

# Overview pictures: name -> camera eye direction from the model centre.
OVERVIEWS = {
    "droid_iso_front_right": (1.0, 0.8, 1.0),
    "droid_iso_rear_left": (-1.0, 0.8, -1.0),
    "droid_face": (1.0, 0.0, 0.0),
    "droid_side": (0.0, 0.0, 1.0),
    "droid_top": (0.0, 1.0, 0.0),
}

WIDTH, HEIGHT = 1200, 900


def file_name(component_name):
    return component_name.replace("(", "").replace(")", "").strip().replace(" ", "_")


def write_stl(occurrence, up, path):
    """Mesh the part, rotate it into print pose, drop it on the bed, write binary STL (mm)."""
    rotate = ROTATE[up]
    triangles = []
    for body in occurrence.bRepBodies:
        calc = body.meshManager.createMeshCalculator()
        calc.setQuality(adsk.fusion.TriangleMeshQualityOptions.VeryHighQualityTriangleMesh)
        mesh = calc.calculate()
        c = mesh.nodeCoordinatesAsDouble
        idx = mesh.nodeIndices
        pts = [rotate(c[3 * i] * 10, c[3 * i + 1] * 10, c[3 * i + 2] * 10) for i in range(len(c) // 3)]
        for i in range(0, len(idx), 3):
            triangles.append((pts[idx[i]], pts[idx[i + 1]], pts[idx[i + 2]]))

    xs = [p[0] for t in triangles for p in t]
    ys = [p[1] for t in triangles for p in t]
    zs = [p[2] for t in triangles for p in t]
    ox, oy, oz = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)

    with open(path, "wb") as fh:
        fh.write(b"wheelie droid print orientation".ljust(80, b" "))
        fh.write(struct.pack("<I", len(triangles)))
        for t in triangles:
            p = [(v[0] - ox, v[1] - oy, v[2] - oz) for v in t]
            e1 = [p[1][i] - p[0][i] for i in range(3)]
            e2 = [p[2][i] - p[0][i] for i in range(3)]
            n = (e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0])
            length = math.sqrt(sum(v * v for v in n)) or 1.0
            fh.write(struct.pack("<12fH", n[0] / length, n[1] / length, n[2] / length, *p[0], *p[1], *p[2], 0))
    return (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))


def aim(viewport, target, direction, distance):
    camera = viewport.camera
    camera.isSmoothTransition = False
    # Straight-on views (face, side, top) look best without perspective
    straight = sum(1 for v in direction if v != 0) == 1
    camera.cameraType = (adsk.core.CameraTypes.OrthographicCameraType if straight
                         else adsk.core.CameraTypes.PerspectiveCameraType)
    camera.target = target
    camera.eye = adsk.core.Point3D.create(target.x + direction[0] * distance,
                                          target.y + direction[1] * distance,
                                          target.z + direction[2] * distance)
    # Looking straight down: put the front (+X) to the right of the picture
    if direction == (0.0, 1.0, 0.0):
        camera.upVector = adsk.core.Vector3D.create(0, 0, -1)
    else:
        camera.upVector = adsk.core.Vector3D.create(0, 1, 0)
    viewport.camera = camera
    viewport.fit()
    adsk.doEvents()


def centre(box):
    return adsk.core.Point3D.create((box.minPoint.x + box.maxPoint.x) / 2,
                                    (box.minPoint.y + box.maxPoint.y) / 2,
                                    (box.minPoint.z + box.maxPoint.z) / 2)


def export_all(app):
    design = adsk.fusion.Design.cast(app.activeProduct)
    if design is None:
        raise RuntimeError("Open the droid design first.")
    root = design.rootComponent
    occurrences = list(root.allOccurrences)
    by_name = {o.component.name: o for o in occurrences}
    missing = [n for n in PRINT_UP if n not in by_name]
    if missing:
        raise RuntimeError("Parts not found in this design: " + ", ".join(missing))

    stl_dir = os.path.join(REPO, "cad", "stl")
    f3d_dir = os.path.join(REPO, "cad", "f3d")
    img_dir = os.path.join(REPO, "docs", "images")
    parts_dir = os.path.join(img_dir, "parts")
    for d in (stl_dir, f3d_dir, parts_dir):
        os.makedirs(d, exist_ok=True)

    report = []
    export = design.exportManager

    # 1. STLs (print orientation) and per-part f3d files
    for name, up in PRINT_UP.items():
        occ = by_name[name]
        size = write_stl(occ, up, os.path.join(stl_dir, file_name(name) + ".stl"))
        export.execute(export.createFusionArchiveExportOptions(
            os.path.join(f3d_dir, file_name(name) + ".f3d"), occ.component))
        report.append("{}: {:.0f} x {:.0f} x {:.0f} mm".format(name, *size))

    # 2. Whole-robot assembly, REF parts included
    export.execute(export.createFusionArchiveExportOptions(
        os.path.join(REPO, "cad", "Wheelie_Droid_assembly.f3d"), root))

    # 3. Pictures. Hide sketches, planes and origins, remember what to put back.
    components = [root] + [o.component for o in occurrences]
    shown = {o.fullPathName: o.isLightBulbOn for o in occurrences}
    folders = {c.name: (c.isSketchFolderLightBulbOn, c.isConstructionFolderLightBulbOn,
                        c.isOriginFolderLightBulbOn) for c in components}
    sketches = [s for c in components for s in c.sketches if s.isLightBulbOn]
    viewport = app.activeViewport
    old_camera = viewport.camera
    app.userInterface.activeSelections.clear()
    try:
        for s in sketches:
            s.isLightBulbOn = False
        for c in components:
            c.isSketchFolderLightBulbOn = False
            c.isConstructionFolderLightBulbOn = False
            c.isOriginFolderLightBulbOn = False

        # Overview pictures with every part showing
        for o in occurrences:
            o.isLightBulbOn = True
        middle = centre(root.boundingBox)
        for picture, direction in OVERVIEWS.items():
            aim(viewport, middle, direction, 60)
            viewport.saveAsImageFile(os.path.join(img_dir, picture + ".png"), WIDTH, HEIGHT)

        # One picture per printable part, shown on its own
        for name in PRINT_UP:
            for o in occurrences:
                o.isLightBulbOn = (o.component.name == name)
            occ = by_name[name]
            side = -1.0 if name == "Arm Left" else 1.0   # look at the outside of each arm
            aim(viewport, centre(occ.boundingBox), (1.0, 0.8, side), 60)
            viewport.saveAsImageFile(os.path.join(parts_dir, file_name(name) + ".png"), WIDTH, HEIGHT)
    finally:
        for o in occurrences:
            o.isLightBulbOn = shown[o.fullPathName]
        for c in components:
            c.isSketchFolderLightBulbOn, c.isConstructionFolderLightBulbOn, c.isOriginFolderLightBulbOn = folders[c.name]
        for s in sketches:
            s.isLightBulbOn = True
        old_camera.isSmoothTransition = False
        viewport.camera = old_camera

    return report


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        report = export_all(app)
        ui.messageBox("Exported to {}\n\n9 STLs (print orientation), 9 part f3d files, "
                      "the assembly f3d, 5 overview pictures and 9 part pictures.\n\n{}"
                      .format(REPO, "\n".join(report)), "Wheelie droid export")
    except Exception:
        ui.messageBox("Export failed:\n{}".format(traceback.format_exc()), "Wheelie droid export")
