"""Shared screen constants and data loading."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
WIDTH, HEIGHT = 1280, 720
GROUND = 585
FPS = 60
GRAVITY = 2300.0  # pixels per second squared

def load_data(name):
    with (ROOT / "data" / name).open(encoding="utf-8") as file:
        return json.load(file)
