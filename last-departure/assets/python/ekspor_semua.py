import os
import runpy

import bpy
import bmesh  # noqa: F401  (dipakai monster.py)

FOLDER = os.path.dirname(os.path.abspath(__file__))
ASET = (
    "gerbang_tiket", "mesin_tiket", "bangku_stasiun", "a04_papan_petunjuk", "monster",
    "generator", "tuas_generator", "radio_komunikasi", "panel_pengendali", "pintu_kaca_peron",
)

for nama in ASET:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    runpy.run_path(os.path.join(FOLDER, nama + ".py"), run_name="__main__")
print("Selesai: 10 aset diekspor ke assets/exported/")
