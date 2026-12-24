#!/usr/bin/env python3
"""Render the unified ELI_LAB identity animation as a silent WebM master."""
from __future__ import annotations
import argparse
import base64
import json
import shutil
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "assets" / "logo" / "parts"
SOURCE = ROOT / "assets" / "logo" / "source" / "eli_lab-logo.svg"
OUTPUT_NAME = "eli-lab-logo-identity.webm"

def load_parts() -> list[str]:
    parts = []
    for index in range(6):
        path = PARTS / f"{index}.svg"
        if not path.exists():
            raise FileNotFoundError(path)
        root = ET.parse(path).getroot()
        node = next((item for item in root.iter() if item.tag.rsplit("}", 1)[-1] == "path"), None)
        if node is None or not node.attrib.get("d"):
            raise ValueError(f"No path data in {path}")
        parts.append(node.attrib["d"])
    source = ET.parse(SOURCE).getroot()
    original = [item.attrib.get("d") for item in source.iter() if item.tag.rsplit("}", 1)[-1] == "path"]
    if original != parts:
        raise ValueError("The six component paths do not match the combined source logo.")
    return parts

def make_page(paths: list[str], width: int, height: int, fps: int) -> str:
    html = r"""<!doctype html>
<html><head><meta charset="utf-8"><style>
*{box-sizing:border-box}html,body{margin:0;width:100%;height:100%;overflow:hidden;background:#090b0a}
canvas{display:block;width:100vw;height:100vh}
</style></head><body><canvas id="out" width="__W__" height="__H__"></canvas><script>
const DATA=__PATHS__,W=__W__,H=__H__,FPS=__FPS__;
const OFF=[[-210,132],[185,-142],[-250,-20],[168,120],[-112,185],[0,-210]];
const canvas=document.getElementById('out'),c=canvas.getContext('2d',{alpha:false});
const paths=DATA.map(d=>new Path2D(d));
const clamp=v=>Math.max(0,Math.min(1,v));
const smooth=v=>{v=clamp(v);return v*v*(3-2*v)};
const ease=v=>1-Math.pow(1-clamp(v),3);
const noise=document.createElement('canvas');noise.width=320;noise.height=180;
const nc=noise.getContext('2d'),nd=nc.createImageData(320,180);
let seed=271828;
for(let i=0;i<nd.data.length;i+=4){seed=(seed*16807)%2147483647;const n=seed%256;nd.data[i]=n;nd.data[i+1]=n;nd.data[i+2]=n;nd.data[i+3]=38}
nc.putImageData(nd,0,0);
function draw(t){
  const bg=c.createRadialGradient(W*.5,H*.46,H*.04,W*.5,H*.5,W*.72);
  bg.addColorStop(0,'#17201a');bg.addColorStop(.58,'#101511');bg.addColorStop(1,'#090b0a');
  c.fillStyle=bg;c.fillRect(0,0,W,H);
  c.save();c.strokeStyle='rgba(145,163,147,.055)';c.lineWidth=1;
  for(let x=0;x<=W;x+=48){c.beginPath();c.moveTo(x+.5,0);c.lineTo(x+.5,H);c.stroke()}
  for(let y=0;y<=H;y+=48){c.beginPath();c.moveTo(0,y+.5);c.lineTo(W,y+.5);c.stroke()}
  c.restore();
  const scale=W*.71/1375.25,x0=(W-1375.25*scale)/2,y0=(H-745.83*scale)/2;
  const exposure=Math.max(0,1-Math.abs(t-2.45)/.55);
  c.save();c.translate(x0+Math.sin(t*Math.PI/3)*.7,y0+Math.cos(t*Math.PI/3)*.45);c.scale(scale,scale);
  paths.forEach((path,i)=>{
    const u=smooth((t-(.12+i*.105))/1.65),x=OFF[i][0]*(1-ease(u)),y=OFF[i][1]*(1-ease(u));
    c.save();c.translate(x,y);
    if(u<.98){c.globalAlpha=.22+.78*ease(u);c.strokeStyle='#a3c7bb';c.lineWidth=2.2;c.stroke(path)}
    c.globalAlpha=.35+.65*ease(u);c.fillStyle='#edf1eb';c.shadowColor='#d6f36a';c.shadowBlur=exposure*8;c.fill(path);
    c.restore();
  });
  c.restore();
  if(exposure>0){
    const y=H*(.18+.64*smooth((t-1.95)/1.0)),g=c.createLinearGradient(W*.12,0,W*.88,0);
    g.addColorStop(0,'rgba(214,243,106,0)');g.addColorStop(.5,'rgba(214,243,106,'+(exposure*.32)+')');g.addColorStop(1,'rgba(214,243,106,0)');
    c.fillStyle=g;c.fillRect(W*.12,y,W*.76,2);
  }
  c.save();c.globalAlpha=.13;c.globalCompositeOperation='screen';c.drawImage(noise,0,0,W,H);c.restore();
  c.save();c.strokeStyle='rgba(185,201,181,.2)';c.lineWidth=1;c.strokeRect(18.5,18.5,W-37,H-37);
  c.strokeStyle='rgba(163,199,187,.22)';
  for(const x of [24,W-24])for(let y=34;y<H-24;y+=Math.round(H/14)){c.beginPath();c.moveTo(x,y);c.lineTo(x+(x<W/2?18:-18),y);c.stroke()}
  c.fillStyle='#dce8dc';c.globalAlpha=.16;
  for(let i=0;i<8;i++){const x=W*(.11+((i*37)%79)/100)+Math.sin(t*1.7+i)*4,y=H*((i*29%89)/100);c.beginPath();c.arc(x,y,1+(i%3)*.35,0,Math.PI*2);c.fill()}
  c.strokeStyle='rgba(163,199,187,.18)';c.globalAlpha=1;
  const scan=H*(.12+.76*((t/8)%1));c.beginPath();c.moveTo(W*.08,scan);c.lineTo(W*.92,scan);c.stroke();c.restore();
}
window.recordClip=async function(duration){
  const mime=['video/webm;codecs=vp9','video/webm;codecs=vp8','video/webm'].find(type=>MediaRecorder.isTypeSupported(type));
  if(!mime)throw new Error('This Chromium build has no WebM MediaRecorder.');
  const stream=canvas.captureStream(FPS),chunks=[],rec=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:18000000});
  rec.ondataavailable=e=>{if(e.data&&e.data.size)chunks.push(e.data)};
  const stopped=new Promise((resolve,reject)=>{rec.onstop=resolve;rec.onerror=e=>reject(e.error||new Error('WebM recorder failed'))});
  rec.start(250);const start=performance.now();
  await new Promise(resolve=>{function tick(now){const t=(now-start)/1000;draw(Math.min(t,duration));if(t>=duration){rec.stop();resolve()}else requestAnimationFrame(tick)}draw(0);requestAnimationFrame(tick)});
  await stopped;stream.getTracks().forEach(track=>track.stop());
  const blob=new Blob(chunks,{type:mime});
  if(!blob.size)throw new Error('The WebM output is empty.');
  const bytes=new Uint8Array(await blob.arrayBuffer());let binary='';
  for(let i=0;i<bytes.length;i+=32768)binary+=String.fromCharCode(...bytes.subarray(i,Math.min(i+32768,bytes.length)));
  return {base64:btoa(binary),size:blob.size,mime};
};
draw(0);
</script></body></html>"""
    return (html.replace("__W__", str(width)).replace("__H__", str(height))
            .replace("__FPS__", str(fps)).replace("__PATHS__", json.dumps(paths)))

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "renders")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--duration", type=float, default=8.0)
    args = parser.parse_args()
    if args.width < 640 or args.height < 360 or args.width % 2 or args.height % 2:
        raise ValueError("Use even dimensions of at least 640x360.")
    if not 1 <= args.fps <= 60:
        raise ValueError("FPS must be between 1 and 60.")
    if not 3 <= args.duration <= 30:
        raise ValueError("Duration must be between 3 and 30 seconds.")
    if not shutil.which("chromium") and not shutil.which("chromium-browser"):
        raise RuntimeError("Install Chromium or run playwright install chromium.")
    paths = load_parts()
    args.output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        executable = shutil.which("chromium") or shutil.which("chromium-browser")
        browser = playwright.chromium.launch(executable_path=executable, args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = browser.new_page(viewport={"width": args.width, "height": args.height}, device_scale_factor=1)
        page.set_content(make_page(paths, args.width, args.height, args.fps), wait_until="load")
        result = page.evaluate("duration => window.recordClip(duration)", args.duration)
        browser.close()
    target = args.output / OUTPUT_NAME
    target.write_bytes(base64.b64decode(result["base64"]))
    if not target.exists() or not target.stat().st_size:
        raise RuntimeError("WebM render produced an empty file.")
    spec = {
        "project": "ELI_LAB Identity Motion",
        "format": result["mime"],
        "width": args.width,
        "height": args.height,
        "fps": args.fps,
        "duration_seconds": args.duration,
        "frame_count": round(args.fps * args.duration),
        "audio": "none",
        "source": "six source SVG parts verified against combined original logo",
        "render": OUTPUT_NAME,
    }
    (args.output / "render-spec.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(f"Rendered {target} ({target.stat().st_size / 1048576:.2f} MiB)")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
