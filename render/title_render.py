#!/usr/bin/env python3
"""Bilingual title compositor with the ELI_LAB SVG motion system."""
from __future__ import annotations

import argparse
import base64
import json
import re
from datetime import date as Date
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

import imageio_ffmpeg
from playwright.sync_api import sync_playwright
from svg_presets import SVG_MOTION_PRESETS
from studio_themes import PALETTES

ROOT = Path(__file__).resolve().parents[1]
BUILTIN_SVG = ROOT / "assets" / "logo" / "source" / "eli_lab-logo.svg"
PRESET_FILE = ROOT / "render" / "title_presets.json"
TITLE_PRESETS = json.loads(PRESET_FILE.read_text(encoding="utf-8"))["presets"]



SCENES = {
    "new-year-address-2027": {
        "title_ru": "Новогоднее Обращение",
        "title_en": "New Year Address",
        "year": "2027",
        "date_iso": "2026-12-31",
        "preset": "broadcast-slate",
        "aspect": "16:9",
        "palette": "signal",
        "duration": 8.0,
        "fps": 30
    }
}

def format_reiwa_date(value: str) -> str:
    """Format an ISO calendar date as Japanese Reiwa-era notation."""
    try:
        selected = Date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("Date must be a valid ISO date (YYYY-MM-DD).") from exc
    if selected < Date(2019, 5, 1):
        raise ValueError("The date picker supports Reiwa-era dates from 2019-05-01 onward.")
    era_year = selected.year - 2018
    year_label = "元" if era_year == 1 else str(era_year)
    return f"令和{year_label}年{selected.month}月{selected.day}日"


BLOCKED_TAGS = {
    "script", "foreignobject", "iframe", "object", "embed",
    "audio", "video", "canvas"
}


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def sanitize_svg(source: str, accent: str) -> str:
    """Reject non-SVG input and strip active content/external references."""
    try:
        root = ET.fromstring(source)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid SVG/XML: {exc}") from exc
    if _local_name(root.tag) != "svg":
        raise ValueError("The uploaded document must have an <svg> root element.")

    parents = {child: parent for parent in root.iter() for child in parent}
    for element in list(root.iter()):
        if element is not root and _local_name(element.tag) in BLOCKED_TAGS:
            parent = parents.get(element)
            if parent is not None:
                parent.remove(element)
            continue
        for key in list(element.attrib):
            name = key.rsplit("}", 1)[-1].lower()
            value = element.attrib[key].strip()
            low = value.lower()
            if name.startswith("on") or "javascript:" in low:
                del element.attrib[key]
                continue
            if name in {"href", "src"} and value and not (
                value.startswith("#") or value.startswith("data:image/")
            ):
                del element.attrib[key]
                continue
            if "url(" in low and not re.search(r"url\(\s*['\"]?#", low):
                del element.attrib[key]
                continue
            if name == "style" and ("@import" in low or "expression(" in low):
                del element.attrib[key]

    for style_node in list(root.iter()):
        if _local_name(style_node.tag) == "style":
            css = style_node.text or ""
            if "@import" in css.lower() or re.search(r"url\(\s*['\"]?(?!#|data:image/)", css.lower()):
                style_node.text = ""

    # The source logo uses default black fills. Inherit the active palette accent
    # where no explicit colour is supplied, while preserving authored colours.
    if not root.attrib.get("fill"):
        root.set("fill", accent)
    root.set("preserveAspectRatio", "xMidYMid meet")
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    return ET.tostring(root, encoding="unicode")


def load_svg_argument(value: str | None, accent: str) -> tuple[str, str]:
    if not value or value.lower() in {"none", "off"}:
        return "", "none"
    if value.lower() in {"eli_lab", "eli-lab", "logo"}:
        path = BUILTIN_SVG
        label = "eli_lab"
    else:
        path = Path(value).expanduser().resolve()
        label = "custom"
    if not path.is_file():
        raise FileNotFoundError(f"SVG file not found: {path}")
    source = path.read_text(encoding="utf-8-sig")
    return sanitize_svg(source, accent), label


def page_html(scene: dict, svg_markup: str, width: int, height: int, fps: int) -> str:
    payload = json.dumps(scene, ensure_ascii=False).replace("</", "<" + chr(92) + "/")
    svg_payload = json.dumps(svg_markup, ensure_ascii=False).replace("</", "<" + chr(92) + "/")
    template = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
*{box-sizing:border-box}
html,body{margin:0;width:100%;height:100%;overflow:hidden;background:__BG__}
canvas{display:block;width:100vw;height:100vh}
</style>
</head>
<body>
<canvas id="frame" width="__W__" height="__H__"></canvas>
<script>
const S=__SCENE__, SVG_MARKUP=__SVG__, W=__W__, H=__H__, FPS=__FPS__;
const P=S.palette_values, L=S.title_layout||'center', canvas=document.getElementById('frame');
const c=canvas.getContext('2d',{alpha:false});
const filmNoise=document.createElement('canvas');filmNoise.width=320;filmNoise.height=180;
const filmCtx=filmNoise.getContext('2d'),filmData=filmCtx.createImageData(320,180);
let filmSeed=271828;
for(let i=0;i<filmData.data.length;i+=4){filmSeed=(filmSeed*16807)%2147483647;const n=filmSeed%256;filmData.data[i]=n;filmData.data[i+1]=n;filmData.data[i+2]=n;filmData.data[i+3]=255}
filmCtx.putImageData(filmData,0,0);
const filmPattern=c.createPattern(filmNoise,'repeat');
const clamp=v=>Math.max(0,Math.min(1,v));
const smooth=v=>{v=clamp(v);return v*v*(3-2*v)};
const out=v=>1-Math.pow(1-clamp(v),3);
const back=v=>{v=clamp(v);const k=1.35;return 1+(k+1)*Math.pow(v-1,3)+k*Math.pow(v-1,2)};
const svgImage=new Image();
window.svgReady=!SVG_MARKUP;
if(SVG_MARKUP){
  const blob=new Blob([SVG_MARKUP],{type:'image/svg+xml;charset=utf-8'});
  const url=URL.createObjectURL(blob);
  svgImage.onload=()=>{window.svgReady=true;URL.revokeObjectURL(url)};
  svgImage.onerror=()=>{window.svgReady=true;window.svgLoadError='SVG could not be decoded';URL.revokeObjectURL(url)};
  svgImage.src=url;
}
function background(){
  c.fillStyle=P.background;c.fillRect(0,0,W,H);
  const g=c.createRadialGradient(W*.5,H*.48,0,W*.5,H*.48,Math.max(W,H)*.72);
  g.addColorStop(0,P.glow);g.addColorStop(.58,P.shade);g.addColorStop(1,P.background);
  c.fillStyle=g;c.fillRect(0,0,W,H);
  c.save();c.lineWidth=1;c.strokeStyle=P.grid;
  const step=Math.max(32,Math.round(W/40));
  for(let x=0;x<=W;x+=step){c.beginPath();c.moveTo(x+.5,0);c.lineTo(x+.5,H);c.stroke()}
  for(let y=0;y<=H;y+=step){c.beginPath();c.moveTo(0,y+.5);c.lineTo(W,y+.5);c.stroke()}
  c.restore();
  c.save();c.strokeStyle=P.register;c.lineWidth=1;
  const m=Math.min(W,H)*.065,L=Math.min(W,H)*.018;
  for(const [x,dx] of [[m,1],[W-m,-1]])for(const [y,dy] of [[m,1],[H-m,-1]]){
    c.beginPath();c.moveTo(x,y);c.lineTo(x+dx*L,y);c.moveTo(x,y);c.lineTo(x,y+dy*L);c.stroke();
  }
  c.restore();
}
function fitText(text,maxSize,maxWidth,family,weight){
  let size=maxSize;
  c.font=weight+' '+size+'px '+family;
  while(c.measureText(text).width>maxWidth&&size>20){
    size-=2;c.font=weight+' '+size+'px '+family;
  }
  return size;
}
function drawArtwork(sec){
  if(!SVG_MARKUP||!window.svgReady||!svgImage.naturalWidth)return;
  const motion=S.svg_motion,scale=S.svg_scale||.78;
  const ratio=svgImage.naturalWidth/svgImage.naturalHeight;
  const boxW=W*(L==='terminal'?.22:L==='archive'?.24:.34)*scale,boxH=H*.19*scale;
  let w=boxW,h=w/ratio;
  if(h>boxH){h=boxH;w=h*ratio}
  const x=L==='terminal'?W*.76-w/2:L==='archive'?W*.14:(W-w)/2,y=H*.205+(boxH-h)/2;
  const progress=clamp((sec-.08)/1.25);
  const settled=smooth(progress);
  const drawImage=(dx=0,dy=0,sx=1,sy=1,alpha=1)=>{
    c.save();c.globalAlpha=alpha;
    const cx=x+w/2,cy=y+h/2;
    c.translate(cx+dx,cy+dy);c.scale(sx,sy);
    c.drawImage(svgImage,-w/2,-h/2,w,h);c.restore();
  };
  if(motion==='lock'){
    const e=back(progress);
    drawImage(0,-H*.055*(1-e),.82+.18*e,.82+.18*e,out(progress));
  }else if(motion==='trace'){
    c.save();c.beginPath();c.rect(x,y,w*settled,h);c.clip();drawImage();c.restore();
    if(progress<1){
      const sx=x+w*settled;
      const g=c.createLinearGradient(sx-20,0,sx+20,0);
      g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(.5,P.accent);g.addColorStop(1,'rgba(0,0,0,0)');
      c.fillStyle=g;c.fillRect(sx-20,y-5,40,h+10);
    }
  }else if(motion==='phase'){
    drawImage(-W*.012,0,1,1,.25*(1-settled));
    drawImage(W*.012,0,1,1,.20*(1-settled));
    drawImage(0,0,1,1,out(progress));
  }else if(motion==='drift'){
    const bob=Math.sin(sec*Math.PI*2/5)*H*.006;
    drawImage(0,bob,1+.008*Math.sin(sec*Math.PI*2/5),1+.008*Math.sin(sec*Math.PI*2/5),1);
  }else if(motion==='orbit'){
    c.save();c.strokeStyle=P.orbit;c.lineWidth=1;
    [1.15,1.38,1.62].forEach((factor,i)=>{
      const rx=w*.5*factor,ry=h*.5*factor;
      const start=sec*(i%2?-.55:.45)+i*1.3;
      c.beginPath();c.ellipse(W*.5,y+h*.5,rx,ry,start,start,start+Math.PI*(1.0+i*.12));c.stroke();
    });
    c.restore();
    drawImage(0,0,.92+.08*settled,.92+.08*settled,out(progress));
  }else if(motion==='comet'){
    c.save();c.beginPath();c.rect(x,y,w*settled,h);c.clip();drawImage();c.restore();
    if(progress<1){
      const sx=x+w*settled;
      const g=c.createLinearGradient(sx-48,0,sx+48,0);
      g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(.5,P.accent);g.addColorStop(1,'rgba(0,0,0,0)');
      c.save();c.shadowColor=P.accent;c.shadowBlur=20;c.fillStyle=g;c.fillRect(sx-48,y-6,96,h+12);c.restore();
    }
  }else if(motion==='raster'){
    c.save();c.beginPath();c.rect(x,y,w,h*settled);c.clip();drawImage();c.restore();
    if(progress<1){
      const sy=y+h*settled;
      c.save();c.fillStyle=P.accent;c.globalAlpha=.75;c.fillRect(x,sy-1,w,2);
      c.strokeStyle=P.orbit;c.lineWidth=1;
      for(let yy=y;yy<sy;yy+=5){c.globalAlpha=.12;c.beginPath();c.moveTo(x,yy);c.lineTo(x+w,yy);c.stroke()}
      c.restore();
    }
  }else if(motion==='fragment'){
    const cols=4,rows=4,gap=2;
    const order=[0,5,10,15,3,6,9,12,1,4,11,14,2,7,8,13];
    for(let n=0;n<order.length;n++){
      const cell=order[n],col=cell%cols,row=Math.floor(cell/cols);
      const local=clamp((progress-n*.038)/.58);
      if(local<=0)continue;
      const cw=w/cols,ch=h/rows,dx=x+col*cw,dy=y+row*ch;
      c.save();c.beginPath();c.rect(dx,dy,cw-gap,ch-gap);c.clip();
      c.globalAlpha=out(local);c.translate(dx+cw/2,dy+ch/2);
      const s=.72+.28*out(local);c.scale(s,s);
      c.drawImage(svgImage,-cw/2,-ch/2,cw,ch);c.restore();
    }
  }else if(motion==='cascade'){
    const strips=6,stripW=w/strips;
    for(let i=0;i<strips;i++){
      const local=clamp((progress-i*.09)/.52);
      if(local<=0)continue;
      c.save();c.beginPath();c.rect(x+i*stripW,y,stripW,h);c.clip();
      c.globalAlpha=out(local);c.translate(0,(1-out(local))*H*.025);
      c.drawImage(svgImage,x,y,w,h);c.restore();
    }
  }
}
function drawFrame(layout){
  if(layout==='center')return;
  c.save();c.strokeStyle=P.register;c.lineWidth=1;
  const x=W*.055,y=H*.06,w=W*.89,h=H*.88;
  c.strokeRect(x,y,w,h);
  c.beginPath();
  if(layout==='terminal'){
    c.moveTo(x,y+H*.105);c.lineTo(x+w,y+H*.105);
    c.moveTo(x,y+h-H*.105);c.lineTo(x+w,y+h-H*.105);
  }else{
    c.moveTo(x,y+H*.15);c.lineTo(x+w,y+H*.15);
  }
  const k=Math.min(W,H)*.018;
  for(const [cx,cy,sx,sy] of [[x,y,1,1],[x+w,y,-1,1],[x,y+h,1,-1],[x+w,y+h,-1,-1]]){
    c.moveTo(cx,cy+sy*k);c.lineTo(cx,cy);c.lineTo(cx+sx*k,cy);
  }
  c.stroke();c.restore();
}
function drawScreenFinish(sec){
  c.save();
  if(S.screen_profile==='crt'){
    c.fillStyle='rgba(0,0,0,.13)';
    for(let y=0;y<H;y+=4)c.fillRect(0,y,W,1);
    const reflection=c.createLinearGradient(W*.08,0,W*.82,H);
    reflection.addColorStop(0,'rgba(255,255,255,.035)');reflection.addColorStop(.32,'rgba(255,255,255,.006)');reflection.addColorStop(1,'rgba(255,255,255,0)');
    c.fillStyle=reflection;c.fillRect(0,0,W,H);
    const vignette=c.createRadialGradient(W*.5,H*.48,Math.min(W,H)*.18,W*.5,H*.48,Math.max(W,H)*.76);
    vignette.addColorStop(0,'rgba(0,0,0,0)');vignette.addColorStop(1,'rgba(0,0,0,.36)');c.fillStyle=vignette;c.fillRect(0,0,W,H);
  }
  const phase=(sec%S.duration)/S.duration;
  c.strokeStyle='rgba(190,205,190,.20)';c.lineWidth=1;c.strokeRect(W*.025,H*.025,W*.95,H*.95);
  c.strokeStyle='rgba(190,205,190,.34)';
  for(const [x,y,sx,sy] of [[W*.025,H*.025,1,1],[W*.975,H*.025,-1,1],[W*.025,H*.975,1,-1],[W*.975,H*.975,-1,-1]]){c.beginPath();c.moveTo(x+sx*25,y);c.lineTo(x,y);c.lineTo(x,y+sy*25);c.stroke()}
  c.globalCompositeOperation='soft-light';c.globalAlpha=.052;c.fillStyle=filmPattern;c.fillRect(0,0,W,H);
  c.globalCompositeOperation='screen';
  for(let i=0;i<22;i++){const x=(i*317+phase*(1+(i%4))*W)%W,y=(i*197+phase*(1+(i%3))*H)%H;c.globalAlpha=.07+(i%4)*.018;c.fillStyle='#e9eee6';c.fillRect(x,y,1+(i%2),1+(i%2))}
  for(let i=0;i<3;i++){const x=(i*631+phase*(i+1)*W)%W;c.globalAlpha=.045;c.fillStyle='#e8e9df';c.fillRect(x,0,1,H)}
  const leak=c.createRadialGradient(W*.02,H*.08,0,W*.02,H*.08,W*.72),leakAlpha=.025+.018*(.5+.5*Math.sin(phase*Math.PI*2));
  leak.addColorStop(0,'rgba(211,151,101,'+leakAlpha+')');leak.addColorStop(1,'rgba(211,151,101,0)');
  c.globalAlpha=1;c.fillStyle=leak;c.fillRect(0,0,W,H)
  // Film transport: perforations, frame ticks and a travelling exposure line.
  c.globalCompositeOperation='source-over';
  for(let i=0;i<12;i++){
    const y=H*(.085+i*.075);c.globalAlpha=.17;c.fillStyle='#080a08';
    c.fillRect(W*.012,y-8,W*.012,16);c.fillRect(W*.976,y-8,W*.012,16);
    c.strokeStyle='rgba(220,222,210,.22)';c.lineWidth=1;
    c.strokeRect(W*.012,y-8,W*.012,16);c.strokeRect(W*.976,y-8,W*.012,16);
  }
  c.globalAlpha=.22;c.strokeStyle='rgba(221,224,212,.42)';c.lineWidth=1;
  for(let i=0;i<17;i++){
    const x=W*(.12+i*.047);c.beginPath();c.moveTo(x,H*.026);c.lineTo(x,H*(i%4===0?.041:.033));c.moveTo(x,H*.974);c.lineTo(x,H*(i%4===0?.959:.967));c.stroke();
  }
  const scanY=H*(.12+.76*phase);c.globalAlpha=.12;c.fillStyle='#e6d5ad';c.fillRect(W*.035,scanY,W*.93,1);
  c.globalAlpha=.045+.035*(.5+.5*Math.sin(phase*Math.PI*2));c.fillStyle='#e6b66d';c.fillRect(0,0,W,H)
  c.restore();
}

function draw(sec){
  const phase=(sec%S.duration)/S.duration;
  c.save();c.translate(Math.sin(phase*Math.PI*2)*1.2,Math.cos(phase*Math.PI*2)*.75);
  background();
  drawFrame(L);
  const enter=out((sec-.05)/.7),leave=1-smooth((sec-(S.duration-.8))/.8);
  const alpha=enter*leave,hasSvg=!!SVG_MARKUP;
  const centered=L==='center',titleX=centered?W*.5:W*.13;
  const titleAlign=centered?'center':'left',titleMaxWidth=centered?W*.84:W*.68;
  const titleLeft=centered?W*.08:W*.13;
  const titleY=hasSvg?H*(centered?.555:.57):H*(centered?.445:.47);
  const dateX=L==='archive'?W*.86:(centered?W*.5:W*.13);
  const dateAlign=L==='archive'?'right':titleAlign;
  const yearX=centered?W*.5:W*.86,yearAlign=centered?'center':'right';
  if(hasSvg)drawArtwork(sec);
  c.save();c.globalAlpha=.78*alpha;c.fillStyle=P.accent;c.textAlign=dateAlign;c.textBaseline='middle';
  c.font='500 '+Math.min(W*.014,H*.024)+'px "Noto Sans JP","Yu Gothic",sans-serif';
  c.fillText(S.date,dateX,H*.135);c.restore();
  const ru=S.title_ru||' ';
  const ruSize=fitText(ru,Math.min(W*.061,H*.122),titleMaxWidth,'"Space Grotesk","Noto Sans",Arial,sans-serif','600');
  const titleMotion=S.title_motion||'signal',reveal=smooth((sec-.16)/1.15);
  c.save();c.textAlign=titleAlign;c.textBaseline='middle';c.font='600 '+ruSize+'px "Space Grotesk","Noto Sans",Arial,sans-serif';
  if(titleMotion==='trace'){
    c.save();c.globalAlpha=.8*alpha*(1-smooth((sec-1.7)/.4));c.strokeStyle=P.accent;c.lineWidth=2;
    const width=c.measureText(ru).width;c.setLineDash([width,width]);c.lineDashOffset=width*(1-out((sec-.1)/1.5));
    c.strokeText(ru,titleX,H*(hasSvg?.57:.47),titleMaxWidth);c.restore();
    c.save();c.globalAlpha=alpha*smooth((sec-1.35)/.45);c.fillStyle=P.paper;c.fillText(ru,titleX,H*(hasSvg?.57:.47),titleMaxWidth);c.restore();
  }else if(titleMotion==='raster'){
    const scan=smooth((sec-.08)/1.65),ty=H*(hasSvg? .57:.47);
    c.save();c.globalAlpha=alpha;c.beginPath();c.rect(titleLeft,ty-H*.08,titleMaxWidth,H*.16*scan);c.clip();c.fillStyle=P.paper;c.fillText(ru,titleX,ty,titleMaxWidth);c.restore();
    if(scan<1){c.fillStyle=P.accent;c.globalAlpha=.8;c.fillRect(titleLeft,ty-H*.08+H*.16*scan,titleMaxWidth,2)}
  }else if(titleMotion==='orbit'){
    c.save();c.globalAlpha=alpha*reveal;c.translate(titleX,H*(hasSvg?.57:.47));c.rotate((1-reveal)*-.04);c.fillStyle=P.paper;c.fillText(ru,0,0,titleMaxWidth);c.restore();
  }else{
    const ty=H*(hasSvg?.57:.47);
    c.save();c.globalAlpha=alpha;c.beginPath();c.rect(titleLeft,ty-H*.075,titleMaxWidth,H*.15*smooth((sec-.15)/.8));c.clip();
    c.fillStyle=P.paper;c.fillText(ru,titleX,ty,titleMaxWidth);c.restore();
  }
  c.restore();
  const enIn=smooth((sec-.58)/.76);
  c.save();c.globalAlpha=.82*enIn*leave;c.fillStyle=P.secondary;c.textAlign=titleAlign;c.textBaseline='middle';
  const enSize=fitText(S.title_en,Math.min(W*.023,H*.046),titleMaxWidth,'"Space Grotesk",Arial,sans-serif','400');
  c.font='400 '+enSize+'px "Space Grotesk",Arial,sans-serif';
  c.fillText(S.title_en||' ',titleX,titleY+H*.105,titleMaxWidth);c.restore();
  const line=smooth((sec-.48)/.9),lineStart=centered?W*.22:W*.13,lineWidth=W*.56;
  c.save();c.globalAlpha=alpha;c.fillStyle=P.accent;c.fillRect(lineStart,titleY+H*.17,lineWidth*line,2);c.restore();
  const yearIn=out((sec-1.0)/.8);
  c.save();c.globalAlpha=yearIn*leave;c.fillStyle=P.accent;c.textAlign=yearAlign;c.textBaseline='middle';
  c.font='500 '+Math.min(W*.054,H*.098)+'px "DM Mono",monospace';
  c.fillText(S.year,yearX,titleY+H*.265+(1-yearIn)*H*.025);c.restore();
  drawScreenFinish(sec);
  c.restore();
}
window.record=async function(duration,fps){
  const mime=MediaRecorder.isTypeSupported('video/webm;codecs=vp9')?'video/webm;codecs=vp9':'video/webm;codecs=vp8';
  let stream=canvas.captureStream(0),track=stream.getVideoTracks()[0];
  if(!track||!track.requestFrame){stream.getTracks().forEach(t=>t.stop());stream=canvas.captureStream(fps);track=null}
  const rec=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:24000000}),chunks=[];
  rec.ondataavailable=e=>{if(e.data&&e.data.size)chunks.push(e.data)};
  const stopped=new Promise((resolve,reject)=>{rec.onstop=resolve;rec.onerror=e=>reject(e.error||Error('Recorder failed'))});
  rec.start(250);
  const frames=Math.round(duration*fps);
  for(let frame=0;frame<frames;frame++){
    draw(frame/fps);if(track)track.requestFrame();
    await new Promise(resolve=>setTimeout(resolve,1000/fps));
  }
  if(rec.state!=='inactive')rec.stop();
  await stopped;stream.getTracks().forEach(t=>t.stop());
  const blob=new Blob(chunks,{type:mime}),bytes=new Uint8Array(await blob.arrayBuffer());let binary='';
  for(let i=0;i<bytes.length;i+=32768)binary+=String.fromCharCode(...bytes.subarray(i,Math.min(bytes.length,i+32768)));
  return {base64:btoa(binary),size:blob.size,frames};
};
draw(0);
</script>
</body></html>"""
    return (template.replace("__W__", str(width)).replace("__H__", str(height))
            .replace("__FPS__", str(fps)).replace("__BG__", scene["palette_values"]["background"])
            .replace("__SCENE__", payload).replace("__SVG__", svg_payload))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", choices=SCENES, default="new-year-address-2027")
    parser.add_argument("--preset", choices=tuple(TITLE_PRESETS), default=None, help="Composition and display recipe.")
    parser.add_argument("--aspect", choices=("16:9", "4:3"), default=None)
    parser.add_argument("--palette", choices=tuple(PALETTES), default=None)
    parser.add_argument("--svg", default=None, help="SVG file path, 'eli_lab', or 'none'. Defaults to the built-in logo.")
    parser.add_argument("--svg-motion", choices=SVG_MOTION_PRESETS, default=None)
    parser.add_argument("--svg-scale", type=float, default=None)
    parser.add_argument("--title-motion", choices=("signal", "trace", "raster", "orbit"), default=None)
    parser.add_argument("--title-ru", default=None, help="Russian title text.")
    parser.add_argument("--title-en", default=None, help="English title text.")
    parser.add_argument("--year", default=None, help="Prominent Gregorian title year.")
    parser.add_argument("--date-iso", default=None, help="Calendar input (YYYY-MM-DD), formatted to Japanese Reiwa notation.")
    parser.add_argument("--date", default=None, help="Legacy direct Japanese-era date override.")
    parser.add_argument("--width", type=int, default=None)
    parser.add_argument("--height", type=int, default=None)
    parser.add_argument("--fps", type=int, default=None)
    parser.add_argument("--duration", type=float, default=None)
    parser.add_argument("--output", type=Path, default=ROOT / "renders" / "titles")
    parser.add_argument("--preview-only", action="store_true")
    args = parser.parse_args()

    base = SCENES[args.scene]
    preset_name = args.preset or base.get("preset", "broadcast-slate")
    preset = TITLE_PRESETS[preset_name]
    aspect = args.aspect or base["aspect"]
    default_w, default_h = (1440, 1080) if aspect == "4:3" else (1920, 1080)
    width = args.width if args.width is not None else default_w
    height = args.height if args.height is not None else default_h
    fps = args.fps if args.fps is not None else base["fps"]
    duration = args.duration if args.duration is not None else base["duration"]
    if width < 640 or height < 360 or width % 2 or height % 2:
        raise ValueError("Dimensions must be even and at least 640x360.")
    if not 1 <= fps <= 60 or not 3 <= duration <= 30:
        raise ValueError("FPS must be 1–60 and duration 3–30 seconds.")

    svg_scale = args.svg_scale if args.svg_scale is not None else preset["svg_scale"]
    if not 0.1 <= svg_scale <= 1.5:
        raise ValueError("SVG scale must be between 0.1 and 1.5.")
    palette_name = args.palette or preset["palette"]
    palette = PALETTES[palette_name]
    svg_source = args.svg if args.svg is not None else preset["svg_source"]
    svg_markup, svg_label = load_svg_argument(svg_source, palette["accent"])
    svg_motion = args.svg_motion or preset["svg_motion"]
    title_motion = args.title_motion or preset["title_motion"]
    date_iso = args.date_iso or base["date_iso"]
    date_label = args.date if args.date is not None else format_reiwa_date(date_iso)
    scene = {
        "title_ru": args.title_ru if args.title_ru is not None else base["title_ru"],
        "title_en": args.title_en if args.title_en is not None else base["title_en"],
        "year": args.year if args.year is not None else base["year"],
        "date": date_label, "date_iso": date_iso,
        "duration": duration,
        "title_motion": title_motion, "svg_motion": svg_motion,
        "svg_scale": svg_scale, "palette": palette_name, "palette_values": palette,
        "title_layout": preset["layout"], "screen_profile": preset["screen_profile"],
        "preset": preset_name
    }

    # Distinguish aspect, palette and artwork variations in output filenames.
    suffix = ("-4x3" if aspect == "4:3" else "")
    if palette_name != "signal":
        suffix += "-" + palette_name
    if preset_name != "broadcast-slate":
        suffix += "-" + preset_name
    if svg_label != "none":
        suffix += "-" + ("eli-lab" if svg_label == "eli_lab" else "custom-svg")
    stem = args.scene + suffix
    args.output.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.set_content(page_html(scene, svg_markup, width, height, fps), wait_until="load")
        page.wait_for_function("window.svgReady === true", timeout=15000)
        page.evaluate("document.fonts.ready")
        if args.preview_only:
            target = args.output / (stem + "-preview.png")
            page.screenshot(path=str(target))
            browser.close()
            print(f"Preview rendered: {target}")
            return
        print(f"Rendering {stem}: {width}x{height}, {fps} fps, {duration}s", flush=True)
        result = page.evaluate("async a => await window.record(a[0],a[1])", [duration, fps])
        browser.close()

    webm = args.output / ("." + stem + ".webm")
    webm.write_bytes(base64.b64decode(result["base64"]))
    target = args.output / (stem + ".mp4")
    ffmpeg = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run([
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(webm), "-an",
        "-vf", f"scale=iw:ih:in_range=pc:out_range=tv,format=yuv420p,tpad=stop_mode=clone:stop_duration={1/fps},fps={fps}",
        "-frames:v", str(round(fps * duration)),
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high",
        "-pix_fmt", "yuv420p", "-color_range", "tv", "-movflags", "+faststart", str(target)
    ], check=True)
    webm.unlink(missing_ok=True)
    spec = {
        "scene": args.scene, "title_ru": scene["title_ru"], "title_en": scene["title_en"],
        "year": scene["year"], "date": scene["date"], "date_iso": date_iso,
        "preset": preset_name, "title_layout": preset["layout"],
        "screen_profile": preset["screen_profile"], "aspect": aspect, "palette": palette_name,
        "svg_source": svg_label, "svg_motion": svg_motion if svg_label != "none" else None,
        "svg_scale": svg_scale if svg_label != "none" else None,
        "width": width, "height": height, "fps": fps, "duration_seconds": duration,
        "frames": round(fps * duration), "codec": "H.264 / yuv420p", "audio": "none", "file": target.name
    }
    (args.output / (stem + "-spec.json")).write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Rendered {target} ({target.stat().st_size/1048576:.2f} MiB)")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
