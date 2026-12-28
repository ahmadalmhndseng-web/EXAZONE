"""Puts the Arabic fonts into arabic.js, so that they are there before a page measures its words."""
import base64
from pathlib import Path

H = Path(__file__).resolve().parent
F = {"sans": "cairo-var", "heavy": "cairo-900", "serif": "amiri-700", "accent": "aref-ruqaa-700", "hand": "lemonada-700"}
fonts = "{" + ",".join(f'{k}:"{base64.b64encode((H / "fonts" / f"{v}.woff2").read_bytes()).decode()}"' for k, v in F.items()) + "}"
(H / "arabic.js").write_text((H / "arabic.src.js").read_text(encoding="utf-8").replace("/*FONTS*/{}", fonts), encoding="utf-8")
