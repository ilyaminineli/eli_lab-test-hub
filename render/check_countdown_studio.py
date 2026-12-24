#!/usr/bin/env python3
"""Static markup and JavaScript syntax checks for Countdown Studio."""
from __future__ import annotations
import shutil,subprocess,tempfile
from html.parser import HTMLParser
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"index.html").read_text(encoding="utf-8")
class Scripts(HTMLParser):
    def __init__(self):
        super().__init__();self.active=False;self.current=[];self.items=[]
    def handle_starttag(self,tag,attrs):
        if tag=="script" and not any(k=="src" for k,_ in attrs):self.active=True;self.current=[]
    def handle_data(self,data):
        if self.active:self.current.append(data)
    def handle_endtag(self,tag):
        if tag=="script" and self.active:self.items.append("".join(self.current));self.active=False
def main():
    needed=("countdownCanvas","countdownTarget","countdownLeadIn","countdownHold","countdownFormat","countdownPreset","countdownPalette","countdownExportCommand","countdownWebmExport","countdownWebmStatus")
    missing=[x for x in needed if 'id="'+x+'"' not in SOURCE]
    if missing:raise SystemExit("Missing Countdown controls: "+", ".join(missing))
    parser=Scripts();parser.feed(SOURCE)
    script=next((s for s in parser.items if "countdownCanvas" in s and "formatTime" in s),None)
    if not script:raise SystemExit("Countdown preview controller not found.")
    if "renderCountdownWebm" not in script or "captureStream(renderFps)" not in script:
        raise SystemExit("Countdown browser WebM renderer is missing or not frame-rate aware.")
    node=shutil.which("node")
    if node:
        with tempfile.NamedTemporaryFile("w",suffix=".js",encoding="utf-8",delete=False) as f:
            f.write(script);path=Path(f.name)
        try:
            result=subprocess.run([node,"--check",str(path)],capture_output=True,text=True)
            if result.returncode:raise SystemExit(result.stderr or "Countdown JavaScript syntax check failed.")
        finally:path.unlink(missing_ok=True)
    print("Countdown Studio controls and preview script: OK")
if __name__=="__main__":main()
