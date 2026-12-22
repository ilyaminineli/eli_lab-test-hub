#!/usr/bin/env python3
"""Deterministic bilingual title renderer for ELI_LAB event graphics.

Requires Python 3.10+, Playwright Chromium and FFmpeg.
Example: python render/title_render.py --scene new-year-address-2027
"""
from __future__ import annotations
import argparse, json, shutil, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
SCENES = {
    "new-year-address-2027": {
        "title_ru": "Новогоднее Обращение",
        "title_en": "New Year Address",
        "year": "2027",
        "eyebrow_ru": "ОБРАЩЕНИЕ • 31 ДЕКАБРЯ",
        "eyebrow_en": "NEW YEAR BROADCAST • DECEMBER 31",
        "accent": "#d6f36a",
        "paper": "#edf1eb",
        "background": "#090b0a",
        "duration": 8.0,
        "motion": "signal-reveal"
    }
}
def page_html(scene: dict, width: int, height: int, fps: int) -> str:
    payload = json.dumps(scene, ensure_ascii=False)
    template = r"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<style>
*{box-sizing:border-box}html,body{margin:0;width:100%;height:100%;overflow:hidden;background:__BG__}
canvas{width:100vw;height:100vh;display:block}
</style></head><body><canvas id="frame" width="__W__" height="__H__"></canvas>
<script>
const S=__SCENE__,W=__W__,H=__H__,FPS=__FPS__,canvas=document.querySelector('#frame');
const c=canvas.getContext('2d',{alpha:false});
const clamp=v=>Math.max(0,Math.min(1,v));
const smooth=v=>{v=clamp(v);return v*v*(3-2*v)};
const cubic=v=>1-Math.pow(1-clamp(v),3);
function textFit(str,max,font,weight='600'){
  c.font=weight+' '+max+'px '+font;
  let size=max;while(c.measureText(str).width>W*.78&&size>20){size-=2;c.font=weight+' '+size+'px '+font}
  return size;
}
function background(t){
 c.fillStyle=S.background;c.fillRect(0,0,W,H);
 const glow=c.createRadialGradient(W*.5,H*.48,0,W*.5,H*.48,Math.max(W,H)*.72);
 glow.addColorStop(0,'#17201a');glow.addColorStop(.58,'#101511');glow.addColorStop(1,S.background);
 c.fillStyle=glow;c.fillRect(0,0,W,H);
 c.save();c.lineWidth=1;c.strokeStyle='rgba(160,178,164,.065)';
 const step=Math.round(W/40);
 for(let x=0;x<=W;x+=step){c.beginPath();c.moveTo(x+.5,0);c.lineTo(x+.5,H);c.stroke()}
 for(let y=0;y<=H;y+=step){c.beginPath();c.moveTo(0,y+.5);c.lineTo(W,y+.5);c.stroke()}
 c.restore();
 // Registration axes and corner marks
 c.save();c.strokeStyle='rgba(160,178,164,.22)';c.lineWidth=1;
 const m=Math.min(W,H)*.075,L=Math.min(W,H)*.018;
 for(const [x,dir] of [[m,1],[W-m,-1]])for(const [y,dy] of [[m,1],[H-m,-1]]){
   c.beginPath();c.moveTo(x,y);c.lineTo(x+dir*L,y);c.moveTo(x,y);c.lineTo(x,y+dy*L);c.stroke();
 }
 c.restore();
 // Quiet horizontal signal line
 c.save();c.strokeStyle='rgba(214,243,106,.10)';c.beginPath();c.moveTo(W*.11,H*.5+.5);c.lineTo(W*.89,H*.5+.5);c.stroke();c.restore();
}
function rule(y,alpha,t){
 c.save();const g=c.createLinearGradient(W*.16,0,W*.84,0);
 g.addColorStop(0,'rgba(214,243,106,0)');g.addColorStop(.5,'rgba(214,243,106,'+alpha+')');g.addColorStop(1,'rgba(214,243,106,0)');
 c.fillStyle=g;c.fillRect(W*.16,y,W*.68,2);c.restore();
}
function draw(t){
 background(t);
 const enter=cubic((t-.06)/.72);
 const exit=1-smooth((t-.84)/.13);
 const master=enter*exit;
 const center=H*.50;
 // Upper label: tracked typographic metadata
 const meta=S.eyebrow_ru;
 c.save();c.globalAlpha=.72*master;c.textAlign='center';c.textBaseline='middle';
 c.fillStyle=S.accent;c.font='500 '+Math.max(12,W*.009)+'px Arial,sans-serif';
 c.letterSpacing=Math.max(2,W*.002)+'px';
 c.fillText(meta,W*.5,center-H*.245);
 c.restore();
 // Main Russian title, revealed by a fine scanning mask
 const ruSize=textFit(S.title_ru,W*.072,'Arial, "DejaVu Sans", sans-serif','600');
 c.save();c.globalAlpha=master;c.textAlign='center';c.textBaseline='middle';
 c.font='600 '+ruSize+'px Arial, "DejaVu Sans", sans-serif';c.fillStyle=S.paper;
 c.save();c.beginPath();c.rect(W*.08,center-H*.145,W*.84,H*.115*smooth((t-.17)/.55));c.clip();
 c.fillText(S.title_ru,W*.5,center-H*.085);c.restore();c.restore();
 // English secondary line enters with a controlled vertical offset
 const enIn=smooth((t-.48)/.48);
 c.save();c.globalAlpha=.76*enIn*exit;c.textAlign='center';c.textBaseline='middle';
 const enSize=textFit(S.title_en,W*.028,'Arial, sans-serif','400');
 c.font='400 '+enSize+'px Arial,sans-serif';c.fillStyle='rgba(237,241,235,.78)';
 c.fillText(S.title_en,W*.5,center+H*.035+(1-enIn)*H*.018);c.restore();
 // Accent separator grows outward from registration point
 const line=smooth((t-.38)/.52),lineY=center+H*.105;
 c.save();c.globalAlpha=master;c.fillStyle=S.accent;c.fillRect(W*.5-W*.28*line,lineY, W*.56*line,2);c.restore();
 // Year locks in below the rule with subtle split registration
 const yearIn=cubic((t-.78)/.56);
 c.save();c.globalAlpha=yearIn*exit;c.textAlign='center';c.textBaseline='middle';
 const yearSize=Math.min(W*.055,H*.11);
 c.font='500 '+yearSize+'px Arial,sans-serif';
 c.fillStyle=S.accent;c.fillText(S.year,W*.5,center+H*.205+(1-yearIn)*H*.025);
 c.restore();
 // Timecode-style footer, minimal and safe area aware
 c.save();c.globalAlpha=.34*master;c.fillStyle=S.paper;c.font='11px Arial,sans-serif';
 c.textAlign='left';c.fillText('ELI_LAB / EVENT TITLE SYSTEM',W*.11,H*.91);
 c.textAlign='right';c.fillText('NY 2027     •     001',W*.89,H*.91);c.restore();
 // Small signal point
 const pulse=.5+.5*Math.sin(t*2*Math.PI);
 c.save();c.globalAlpha=.5*master;c.fillStyle=S.accent;c.beginPath();c.arc(W*.5,H*.79,2+1.2*pulse,0,Math.PI*2);c.fill();c.restore();
}
window.record=async function(duration){
 const mime=MediaRecorder.isTypeSupported('video/webm;codecs=vp9')?'video/webm;codecs=vp9':'video/webm;codecs=vp8';
 const stream=canvas.captureStream(FPS),rec=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:24000000}),chunks=[];
 rec.ondataavailable=e=>{if(e.data&&e.data.size)chunks.push(e.data)};
 const stopped=new Promise((resolve,reject)=>{rec.onstop=resolve;rec.onerror=e=>reject(e.error||Error('Recorder failed'))});
 rec.start(250);const start=performance.now();
 await new Promise(resolve=>{function tick(now){const sec=(now-start)/1000;draw(Math.min(1,sec/duration));if(sec>=duration){rec.stop();resolve()}else requestAnimationFrame(tick)}draw(0);requestAnimationFrame(tick)});
 await stopped;stream.getTracks().forEach(x=>x.stop());
 const bytes=new Uint8Array(await new Blob(chunks,{type:mime}).arrayBuffer());let binary='';
 for(let i=0;i<bytes.length;i+=32768)binary+=String.fromCharCode(...bytes.subarray(i,Math.min(i+32768,bytes.length)));
 return {base64:btoa(binary),size:bytes.length};
};
draw(0);
</script></body></html>"""
    return (template.replace("__W__",str(width)).replace("__H__",str(height))
        .replace("__FPS__",str(fps)).replace("__BG__",scene["background"])
        .replace("__SCENE__",payload))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",choices=SCENES,default="new-year-address-2027")
    p.add_argument("--width",type=int,default=1920);p.add_argument("--height",type=int,default=1080)
    p.add_argument("--fps",type=int,default=30);p.add_argument("--duration",type=float,default=None)
    p.add_argument("--output",type=Path,default=ROOT/"renders"/"titles")
    p.add_argument("--preview-only",action="store_true")
    a=p.parse_args();scene=SCENES[a.scene];duration=a.duration or scene["duration"]
    ffmpeg = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
    if not ffmpeg and not a.preview_only:raise RuntimeError("FFmpeg executable not found. Install imageio-ffmpeg from requirements.")
    if a.width<640 or a.height<360 or a.width%2 or a.height%2:raise ValueError("Dimensions must be even and at least 640x360.")
    if not 1<=a.fps<=60 or not 3<=duration<=30:raise ValueError("FPS 1–60; duration 3–30 seconds.")
    a.output.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=shutil.which("chromium") or shutil.which("chromium-browser"),args=["--no-sandbox","--disable-dev-shm-usage"])
        page=browser.new_page(viewport={"width":a.width,"height":a.height},device_scale_factor=1)
        page.set_content(page_html(scene,a.width,a.height,a.fps),wait_until="load")
        page.evaluate("document.fonts.ready")
        if a.preview_only:
            page.screenshot(path=str(a.output/(a.scene+"-preview.png")))
            browser.close();print("Preview rendered.");return
        print(f"Rendering {a.scene}: {a.width}x{a.height} @ {a.fps} fps, {duration}s",flush=True)
        result=page.evaluate("async d=>await window.record(d)",duration);browser.close()
    webm=a.output/("."+a.scene+".webm");webm.write_bytes(__import__("base64").b64decode(result["base64"]))
    target=a.output/(a.scene+".mp4")
    subprocess.run([ffmpeg,"-y","-hide_banner","-loglevel","error","-i",str(webm),"-an",
      "-vf",f"fps={a.fps},tpad=stop_mode=clone:stop_duration={1/a.fps},format=yuv420p","-frames:v",str(round(a.fps*duration)),
      "-c:v","libx264","-preset","medium","-crf","17","-profile:v","high","-movflags","+faststart",str(target)],check=True)
    webm.unlink(missing_ok=True)
    spec={"scene":a.scene,"title_ru":scene["title_ru"],"title_en":scene["title_en"],"year":scene["year"],
      "width":a.width,"height":a.height,"fps":a.fps,"duration_seconds":duration,
      "frames":round(a.fps*duration),"codec":"H.264 / yuv420p","audio":"none","file":target.name}
    (a.output/(a.scene+"-spec.json")).write_text(json.dumps(spec,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Rendered {target} ({target.stat().st_size/1048576:.2f} MiB)")
if __name__=="__main__":
    try:main()
    except Exception as e:print("ERROR:",e,file=sys.stderr);raise
