#Menjalankan skrip aset sekaligus.
import os, runpy

folder = os.path.dirname(os.path.abspath(__file__))
for nama in ("generator", "tuas_generator", "radio_komunikasi", "panel_pengendali", "pintu_kaca_peron"):
    runpy.run_path(os.path.join(folder, nama + ".py"), run_name="__main__")
