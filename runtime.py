"""Read the active per-user installation selected by Setup.cmd."""
import json, os
from pathlib import Path
import imageio_ffmpeg as ff

CODE = Path(__file__).resolve().parent
config = Path(os.getenv("STORYLIGHT_CONFIG") or Path(os.environ["LOCALAPPDATA"])/"StorylightBeta/settings.json")
settings = json.loads(config.read_text(encoding="utf8"))
BASE = Path(settings["storage"]).resolve()
BLENDER = Path(settings["blender"])
FF = ff.get_ffmpeg_exe()
