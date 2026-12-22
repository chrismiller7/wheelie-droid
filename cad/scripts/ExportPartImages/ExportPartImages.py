"""Fusion script: save a picture of each printed part for the README.

Opens every .f3d in cad/f3d/ as a temporary document, shows it in the
top-right isometric view and writes docs/images/parts/<Part>.png.
The temporary documents are closed without saving.

Run it from Fusion: Utilities > Add-Ins > Scripts and Add-Ins, click +
next to "My Scripts", pick this folder, then Run.
"""

import os
import traceback

import adsk.core
import adsk.fusion

WIDTH, HEIGHT = 800, 600

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
F3D_DIR = os.path.join(REPO, "cad", "f3d")
OUT_DIR = os.path.join(REPO, "docs", "images", "parts")


def save_view(app, path):
    viewport = app.activeViewport
    camera = viewport.camera
    camera.viewOrientation = adsk.core.ViewOrientations.IsoTopRightViewOrientation
    camera.isFitView = True
    camera.isSmoothTransition = False
    viewport.camera = camera
    viewport.refresh()
    adsk.doEvents()

    # Newer Fusion versions can save with a transparent background
    if hasattr(viewport, "saveAsImageFileWithOptions"):
        options = adsk.core.SaveImageFileOptions.create(path)
        options.width, options.height = WIDTH, HEIGHT
        options.isAntiAliased = True
        options.isBackgroundTransparent = True
        return viewport.saveAsImageFileWithOptions(options)
    return viewport.saveAsImageFile(path, WIDTH, HEIGHT)


def run(context):
    app = adsk.core.Application.get()
    ui = app.userInterface
    try:
        os.makedirs(OUT_DIR, exist_ok=True)
        names = sorted(f for f in os.listdir(F3D_DIR) if f.lower().endswith(".f3d"))
        saved, failed = [], []

        for filename in names:
            part = os.path.splitext(filename)[0]
            options = app.importManager.createFusionArchiveImportOptions(
                os.path.join(F3D_DIR, filename))
            doc = app.importManager.importToNewDocument(options)
            try:
                design = adsk.fusion.Design.cast(app.activeProduct)
                root = design.rootComponent
                root.isOriginFolderLightBulbOn = False
                root.isSketchFolderLightBulbOn = False
                root.isConstructionFolderLightBulbOn = False
                adsk.doEvents()
                if save_view(app, os.path.join(OUT_DIR, part + ".png")):
                    saved.append(part)
                else:
                    failed.append(part)
            finally:
                doc.close(False)

        message = "Saved {} pictures to:\n{}".format(len(saved), OUT_DIR)
        if failed:
            message += "\n\nFailed: " + ", ".join(failed)
        ui.messageBox(message, "Export part images")
    except Exception:
        ui.messageBox("Failed:\n{}".format(traceback.format_exc()))
