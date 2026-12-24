#!/usr/bin/env python3
"""Frame-controlled ELI_LAB SVG motion renderer."""
from __future__ import annotations
import argparse, base64, json, shutil, subprocess, sys
from pathlib import Path
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
from svg_presets import SVG_MOTION_PRESETS

ROOT = Path(__file__).resolve().parents[1]
PARTS = ROOT / "assets" / "logo" / "parts"
NAMES = {
    "lock": "01-vector-lock.mp4",
    "trace": "02-trace-reveal.mp4",
    "phase": "03-phase-shift.mp4",
    "drift": "04-signal-drift.mp4",
    "orbit": "05-orbit-trace.mp4",
    "comet": "06-comet-trace.mp4",
    "raster": "07-raster-etch.mp4",
    "fragment": "08-fragment-pulse.mp4",
    "cascade": "09-cascade-trace.mp4",
}
NEW_MODES = ["orbit", "comet", "raster", "fragment", "cascade"]

def load_parts():
    parts = []
    for i in range(6):
        path = PARTS / f"{i}.svg"
        if not path.exists():
            raise FileNotFoundError(path)
        root = ET.parse(path).getroot()
        node = next((e for e in root.iter() if e.tag.rsplit("}", 1)[-1] == "path"), None)
        if node is None or not node.attrib.get("d"):
            raise ValueError(f"No path data in {path}")
        parts.append(node.attrib["d"])
    source = ET.parse(ROOT / "assets/logo/source/eli_lab-logo.svg").getroot()
    original = [e.attrib.get("d") for e in source.iter() if e.tag.rsplit("}", 1)[-1] == "path"]
    if original != parts:
        raise ValueError("Component geometry does not match the combined source logo.")
    return parts

def make_page(paths, width, height, fps):
    html = r"""<!doctype html><html><head><meta charset="utf-8"><style>
    *{box-sizing:border-box}html,body{margin:0;width:100%;height:100%;overflow:hidden;background:#090b0a}
    canvas{display:block;width:100vw;height:100vh}
    </style></head><body><canvas id="out" width="__W__" height="__H__"></canvas><script>
    const DATA=__PATHS__, W=__W__, H=__H__, FPS=__FPS__;
    const OFF=[[-178,132],[178,-132],[-230,-18],[155,112],[-88,168],[0,-190]];
    const canvas=document.getElementById('out'), c=canvas.getContext('2d',{alpha:false,desynchronized:true});
    const paths=DATA.map(d=>new Path2D(d));
    const meas=document.createElementNS('http://www.w3.org/2000/svg','svg');
    meas.style.cssText='position:absolute;left:-100px;top:-100px;visibility:hidden';
    const lengths=DATA.map(d=>{const p=document.createElementNS('http://www.w3.org/2000/svg','path');p.setAttribute('d',d);meas.appendChild(p);return p});
    document.body.appendChild(meas); const lens=lengths.map(p=>p.getTotalLength());
    const clamp=x=>Math.max(0,Math.min(1,x));
    const smooth=x=>{x=clamp(x);return x*x*(3-2*x)};
    const out=x=>1-Math.pow(1-clamp(x),3);
    const back=x=>{x=clamp(x);const k=1.35;return 1+(k+1)*Math.pow(x-1,3)+k*Math.pow(x-1,2)};
    const bgCanvas=document.createElement('canvas');bgCanvas.width=W;bgCanvas.height=H;
    const b=bgCanvas.getContext('2d',{alpha:false});
    function buildBackground(){
      const g=b.createRadialGradient(W*.5,H*.48,H*.04,W*.5,H*.48,W*.62);
      g.addColorStop(0,'#17201a');g.addColorStop(.53,'#101511');g.addColorStop(1,'#090b0a');
      b.fillStyle=g;b.fillRect(0,0,W,H);
      b.save();b.strokeStyle='rgba(145,163,147,.07)';b.lineWidth=1;
      for(let x=0;x<=W;x+=48){b.beginPath();b.moveTo(x+.5,0);b.lineTo(x+.5,H);b.stroke()}
      for(let y=0;y<=H;y+=48){b.beginPath();b.moveTo(0,y+.5);b.lineTo(W,y+.5);b.stroke()}
      b.restore();
      const glow=b.createRadialGradient(W*.5,H*.5,0,W*.5,H*.5,W*.32);
      glow.addColorStop(0,'rgba(214,243,106,.045)');glow.addColorStop(1,'rgba(214,243,106,0)');
      b.fillStyle=glow;b.fillRect(0,0,W,H);
      b.save();b.strokeStyle='rgba(156,175,159,.085)';b.lineWidth=1;b.beginPath();
      b.moveTo(W*.14,H*.5);b.lineTo(W*.86,H*.5);b.moveTo(W*.5,H*.13);b.lineTo(W*.5,H*.87);b.stroke();
      b.strokeStyle='rgba(160,176,161,.07)';b.beginPath();b.arc(W*.5,H*.5,Math.min(W,H)*.32,0,Math.PI*2);b.stroke();
      b.setLineDash([2,11]);b.strokeStyle='rgba(160,176,161,.05)';b.beginPath();b.arc(W*.5,H*.5,Math.min(W,H)*.25,0,Math.PI*2);b.stroke();b.restore();
    }
    buildBackground();
    const filmCanvas=document.createElement('canvas');filmCanvas.width=320;filmCanvas.height=180;
    const filmContext=filmCanvas.getContext('2d'),filmImage=filmContext.createImageData(320,180);
    let filmSeed=271828;
    for(let i=0;i<filmImage.data.length;i+=4){filmSeed=(filmSeed*16807)%2147483647;const n=filmSeed%256;filmImage.data[i]=n;filmImage.data[i+1]=n;filmImage.data[i+2]=n;filmImage.data[i+3]=34;}
    filmContext.putImageData(filmImage,0,0);
    function background(){c.drawImage(bgCanvas,0,0)}
    function drawFilmFinish(t){
      c.save();c.globalAlpha=.12;c.globalCompositeOperation='screen';c.drawImage(filmCanvas,0,0,W,H);c.restore();
      c.save();c.strokeStyle='rgba(185,201,181,.22)';c.lineWidth=1;c.strokeRect(18.5,18.5,W-37,H-37);
      c.strokeStyle='rgba(214,243,106,.2)';c.lineWidth=1;
      const tick=18;
      for(const x of [24,W-24])for(let y=34;y<H-24;y+=Math.round(H/14)){c.beginPath();c.moveTo(x,y);c.lineTo(x+(x< W/2?tick:-tick),y);c.stroke()}
      c.fillStyle='rgba(214,243,106,.12)';
      for(let y=48;y<H-36;y+=Math.max(34,Math.round(H/12))){
        c.fillRect(8,y,9,Math.max(9,H*.012));c.fillRect(W-17,y,9,Math.max(9,H*.012));
      }
      c.strokeStyle='rgba(214,243,106,.12)';c.lineWidth=1;
      const scanY=H*(.12+.76*((t*1.35)%1));c.beginPath();c.moveTo(W*.08,scanY);c.lineTo(W*.92,scanY);c.stroke();
      c.strokeStyle='rgba(225,233,221,.12)';
      for(let i=0;i<3;i++){const x=W*(.17+i*.31)+Math.sin(t*5+i*2.4)*7;c.beginPath();c.moveTo(x,0);c.lineTo(x+Math.sin(i+t)*2,H);c.stroke()}
      for(let i=0;i<9;i++){const x=W*(.09+((i*37)%83)/100)+Math.sin(t*2+i)*5,y=H*((i*29%91)/100);c.globalAlpha=.16+.08*Math.sin(t*4+i);c.fillStyle='#dce8dc';c.beginPath();c.arc(x,y,1+(i%3)*.45,0,Math.PI*2);c.fill()}
      c.restore();
    }
    function strokePartial(i,u,color='#d6f36a',width=2.1,glow=0){
      u=clamp(u);if(u<=0)return;
      c.save();c.strokeStyle=color;c.lineWidth=width;c.lineCap='round';c.lineJoin='round';c.globalAlpha=Math.min(1,u*1.8);
      if(glow){c.shadowColor=color;c.shadowBlur=glow}
      c.setLineDash([lens[i],lens[i]]);c.lineDashOffset=lens[i]*(1-out(u));c.stroke(paths[i]);c.restore();
    }
    function pathHead(i,u,color='#eff9b3',radius=5){
      if(u<=0||u>=1)return;
      const pt=lengths[i].getPointAtLength(lens[i]*clamp(u));
      c.save();const grad=c.createRadialGradient(pt.x,pt.y,0,pt.x,pt.y,radius*3.4);
      grad.addColorStop(0,color);grad.addColorStop(.22,'rgba(214,243,106,.72)');grad.addColorStop(1,'rgba(214,243,106,0)');
      c.fillStyle=grad;c.beginPath();c.arc(pt.x,pt.y,radius*3.4,0,Math.PI*2);c.fill();
      c.fillStyle='#f8ffe2';c.beginPath();c.arc(pt.x,pt.y,radius*.48,0,Math.PI*2);c.fill();c.restore();
    }
    function drawOrbits(t){
      c.save();c.translate(687.6,372.9);c.strokeStyle='rgba(214,243,106,.19)';c.lineWidth=1.2;
      for(let j=0;j<3;j++){
        const r=[310,365,420][j],start=t*(j%2?-.8:.65)+j*1.6;
        c.beginPath();c.arc(0,0,r,start,start+Math.PI*(1.05+j*.12));c.stroke();
        for(let k=0;k<12;k++){const a=start+k*Math.PI/6,inner=r-((k%3===0)?12:5);c.beginPath();c.moveTo(Math.cos(a)*inner,Math.sin(a)*inner);c.lineTo(Math.cos(a)*r,Math.sin(a)*r);c.stroke()}
        const a=start+Math.PI*(1.05+j*.12);c.fillStyle=j===1?'#d6f36a':'#a3c7bb';c.beginPath();c.arc(Math.cos(a)*r,Math.sin(a)*r,4+j,0,Math.PI*2);c.fill();
      }
      c.restore();
    }
    function draw(mode,t){
      background();const scale=W*.705/1375.25,x0=(W-1375.25*scale)/2,y0=(H-745.83*scale)/2;
      c.save();c.translate(x0+Math.sin(t*Math.PI*6)*.75,y0+Math.cos(t*Math.PI*4)*.55);c.scale(scale,scale);
      const states=paths.map((p,i)=>{let x=0,y=0,a=1,tr=0,dash=lens[i];
        if(mode==='lock'){const u=clamp((t-(.075+i*.036))/.47),e=back(u);x=OFF[i][0]*(1-e);y=OFF[i][1]*(1-e);a=out(u);if(u>0&&u<1){x+=Math.sin(u*Math.PI)*2.5;y-=Math.sin(u*Math.PI)*1.8}}
        else if(mode==='trace'){const u=clamp((t-(.075+i*.018))/.53);a=smooth((t-.62)/.12);tr=u>0?1-smooth((t-.56)/.12):0;dash=lens[i]*(1-out(u))}
        else if(mode==='phase'){a=smooth((t-.24)/.32)*(.84+.16*Math.sin(t*195+i*3.1))}
        else if(mode==='drift'){const p=t*Math.PI*2+i*.47;x=Math.sin(p)*3.2;y=Math.cos(p)*2.4;a=.96+.04*Math.sin(t*Math.PI*2)}
        return {x,y,a,tr,dash};
      });
      if(mode==='phase'){
        const life=Math.sin(Math.PI*clamp((t-.08)/.69)),strength=Math.max(0,life)*(.7+.3*Math.sin(t*90)),decay=1-smooth((t-.53)/.25);
        c.save();c.translate(30*(1-smooth(t/.62)),0);c.globalAlpha=strength*.82*decay;c.strokeStyle='#a3c7bb';c.lineWidth=3.0;paths.forEach(p=>c.stroke(p));c.restore();
        c.save();c.translate(-26*(1-smooth(t/.62)),0);c.globalAlpha=strength*.65*decay;c.strokeStyle='#cf9a91';c.lineWidth=3.0;paths.forEach(p=>c.stroke(p));c.restore();
      }
      if(mode==='trace'){
        c.save();c.strokeStyle='#d6f36a';c.lineWidth=2.1;c.lineCap='round';c.lineJoin='round';
        states.forEach((s,i)=>{c.globalAlpha=s.tr;c.setLineDash([lens[i]]);c.lineDashOffset=s.dash;c.stroke(paths[i])});c.restore();
      }
      if(mode==='orbit'){
        drawOrbits(t);
        paths.forEach((p,i)=>{
          const u=clamp((t-(.025+i*.04))/.38);
          strokePartial(i,u,'#d6f36a',2.15,8);pathHead(i,u,'#eff9b3',3.5);
          const f=smooth((t-(.53+i*.025))/.13);if(f){c.save();c.globalAlpha=f;c.fillStyle='#edf1eb';c.fill(p);c.restore()}
        });
      }
      else if(mode==='comet'){
        paths.forEach((p,i)=>{
          const u=clamp((t-(.02+i*.035))/.45);
          strokePartial(i,u,'rgba(214,243,106,.25)',10,16);
          strokePartial(i,u,'#d6f36a',2.4,9);pathHead(i,u,'#efffbd',7.5);
          const f=smooth((t-.68)/.13);if(f){c.save();c.globalAlpha=f;c.fillStyle='#edf1eb';c.fill(p);c.restore()}
        });
      }
      else if(mode==='raster'){
        const progress=smooth((t-.03)/.74),scanY=745.83*progress;
        c.save();c.strokeStyle='rgba(214,243,106,.34)';c.lineWidth=1;
        for(let y=0;y<scanY;y+=5){c.globalAlpha=.12;c.beginPath();c.moveTo(-40,y);c.lineTo(1420,y);c.stroke()}c.restore();
        paths.forEach((p,i)=>{const u=clamp((t-(.02+i*.015))/.7);strokePartial(i,u,'rgba(214,243,106,.75)',1.5,0)});
        c.save();c.beginPath();c.rect(-10,0,1395,scanY);c.clip();c.fillStyle='#edf1eb';paths.forEach(p=>c.fill(p));c.restore();
        if(progress<1){const g=c.createLinearGradient(0,scanY-18,0,scanY+18);g.addColorStop(0,'rgba(214,243,106,0)');g.addColorStop(.5,'rgba(214,243,106,.9)');g.addColorStop(1,'rgba(214,243,106,0)');c.fillStyle=g;c.fillRect(-30,scanY-18,1435,36)}
      }
      else if(mode==='fragment'){
        paths.forEach((p,i)=>{
          const u=clamp((t-(.02+i*.028))/.48),compress=smooth(u/.82);
          if(u<.86){c.save();c.strokeStyle='#d6f36a';c.lineWidth=2.1;c.lineCap='round';c.lineJoin='round';c.globalAlpha=.9;
            const dash=14+compress*35,gap=Math.max(.4,17*(1-compress));c.setLineDash([dash,gap]);c.lineDashOffset=-t*(110+i*15);c.stroke(p);c.restore();}
          else{c.save();c.strokeStyle='#d6f36a';c.lineWidth=2.1;c.setLineDash([lens[i],lens[i]]);c.lineDashOffset=lens[i]*(1-out((u-.86)/.14));c.stroke(p);c.restore()}
          if(u>.88){c.save();c.globalAlpha=smooth((u-.88)/.12);c.fillStyle='#edf1eb';c.fill(p);c.restore()}
        });
      }
      else if(mode==='cascade'){
        const order=[5,2,4,0,1,3];
        order.forEach((idx,slot)=>{
          const delay=.02+slot*.09,u=clamp((t-delay)/.23);
          strokePartial(idx,u,'#d6f36a',2.3,5);
          if(u>.78){c.save();c.globalAlpha=smooth((u-.78)/.22);c.fillStyle='#edf1eb';c.fill(paths[idx]);c.restore()}
          if(u>0&&u<.96)pathHead(idx,u,'#f5ffcf',3.2);
        });
      }
      if(!['orbit','comet','raster','fragment','cascade'].includes(mode))       c.fillStyle='#edf1eb';states.forEach((s,i)=>{c.save();c.translate(s.x,s.y);c.globalAlpha=s.a;c.fill(paths[i]);c.restore()});
      c.restore();
      let ba=0,by=0;
      if(mode==='trace'){ba=.8*(1-smooth((t-.84)/.08));by=H*(.11+.76*clamp((t-.1)/.82))}
      if(mode==='phase'){ba=.45*(1-smooth((t-.52)/.11));by=H*(.22+.55*clamp(t/.75))}
      if(mode==='raster'){ba=.8*(1-smooth((t-.72)/.1));by=H*(.13+.74*smooth((t-.03)/.74))}
      if(mode==='comet'){const p=c.createRadialGradient(W*.5,H*.5,0,W*.5,H*.5,Math.min(W,H)*.32);p.addColorStop(0,'rgba(214,243,106,.06)');p.addColorStop(1,'rgba(214,243,106,0)');c.fillStyle=p;c.fillRect(0,0,W,H)}
      if(ba>0){const g=c.createLinearGradient(W*.08,0,W*.92,0);g.addColorStop(0,'rgba(214,243,106,0)');g.addColorStop(.5,'rgba(214,243,106,'+(ba*.9)+')');g.addColorStop(1,'rgba(214,243,106,0)');c.fillStyle=g;c.fillRect(W*.08,by,W*.84,2)}
      drawFilmFinish(t);
    }
    window.recordClip=async function(mode,duration){
      const mime=MediaRecorder.isTypeSupported('video/webm;codecs=vp9')?'video/webm;codecs=vp9':'video/webm;codecs=vp8';
      if(!MediaRecorder.isTypeSupported(mime))throw new Error('WebM MediaRecorder is not supported in this browser.');
      const stream=canvas.captureStream(FPS),rec=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:22000000}),chunks=[];
      rec.ondataavailable=e=>{if(e.data&&e.data.size)chunks.push(e.data)};
      const stopped=new Promise((resolve,reject)=>{rec.onstop=resolve;rec.onerror=e=>reject(e.error||new Error('Recorder failed'))});
      rec.start(250);const start=performance.now();
      await new Promise(resolve=>{function tick(now){const elapsed=(now-start)/1000;draw(mode,clamp(elapsed/duration));if(elapsed>=duration){rec.stop();resolve()}else requestAnimationFrame(tick)}draw(mode,0);requestAnimationFrame(tick)});
      await stopped;stream.getTracks().forEach(t=>t.stop());
      const blob=new Blob(chunks,{type:mime}),buf=await blob.arrayBuffer(),bytes=new Uint8Array(buf);let binary='',step=32768;
      for(let i=0;i<bytes.length;i+=step)binary+=String.fromCharCode(...bytes.subarray(i,Math.min(i+step,bytes.length)));
      return {base64:btoa(binary),size:blob.size};
    };
    draw('lock',0);
    </script></body></html>"""
    return (html.replace("__W__", str(width)).replace("__H__", str(height))
            .replace("__FPS__", str(fps)).replace("__PATHS__", json.dumps(paths)))

def render_one(page, mode, output, width, height, fps, duration):
    print(f"Rendering {mode} ({width}x{height}, {fps} fps, {duration}s)…", flush=True)
    result = page.evaluate("async a => await window.recordClip(a[0],a[1])", [mode, duration])
    temp = output / ("." + mode + ".webm")
    temp.write_bytes(base64.b64decode(result["base64"]))
    target = output / NAMES[mode]
    subprocess.run([
        "ffmpeg","-y","-hide_banner","-loglevel","error","-i",str(temp),
        "-an","-vf",f"scale=iw:ih:in_range=pc:out_range=tv,format=yuv420p,tpad=stop_mode=clone:stop_duration=0.25,fps={fps}",
        "-frames:v",str(int(round(fps*duration))),"-c:v","libx264","-preset","medium","-crf","17",
        "-pix_fmt","yuv420p","-color_range","tv","-profile:v","high","-r",str(fps),"-movflags","+faststart",str(target)
    ],check=True)
    temp.unlink(missing_ok=True)
    print(f"  wrote {target} ({target.stat().st_size/1048576:.2f} MiB)",flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=["all","new",*SVG_MOTION_PRESETS],default="new")
    p.add_argument("--output",type=Path,default=ROOT/"renders")
    p.add_argument("--width",type=int,default=1920);p.add_argument("--height",type=int,default=1080)
    p.add_argument("--fps",type=int,default=30);p.add_argument("--duration",type=float,default=6.0)
    a=p.parse_args()
    if not shutil.which("ffmpeg"):raise RuntimeError("FFmpeg must be installed and available on PATH.")
    if a.width<640 or a.height<360 or a.width%2 or a.height%2:raise ValueError("Use even dimensions of at least 640x360.")
    if not 1<=a.fps<=60:raise ValueError("FPS must be between 1 and 60.")
    if not 3<=a.duration<=30:raise ValueError("Duration must be between 3 and 30 seconds.")
    paths=load_parts();modes=list(NAMES) if a.mode=="all" else NEW_MODES if a.mode=="new" else [a.mode];a.output.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        exe=shutil.which("chromium") or shutil.which("chromium-browser")
        browser=pw.chromium.launch(headless=True,executable_path=exe,args=["--no-sandbox","--disable-dev-shm-usage"])
        page=browser.new_page(viewport={"width":a.width,"height":a.height},device_scale_factor=1)
        page.set_content(make_page(paths,a.width,a.height,a.fps),wait_until="load")
        for mode in modes:render_one(page,mode,a.output,a.width,a.height,a.fps,a.duration)
        browser.close()
    spec={"project":"ELI_LAB Motion Identity Study 003 — Trace Variations","format":"MP4 / H.264 / yuv420p",
          "width":a.width,"height":a.height,"fps":a.fps,"duration_seconds":a.duration,
          "frame_count":int(round(a.fps*a.duration)),"audio":"none","background":"#0B0D0C",
          "source":"six source SVG parts verified against combined original logo",
          "renders":[NAMES[m] for m in modes]}
    (a.output/"render-spec.json").write_text(json.dumps(spec,indent=2)+"\n",encoding="utf-8")
    print("Render complete.")

if __name__=="__main__":
    try:main()
    except Exception as exc:
        print(f"ERROR: {exc}",file=sys.stderr);raise
