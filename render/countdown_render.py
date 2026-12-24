#!/usr/bin/env python3
"""Deterministic ELI_LAB countdown renderer for New Year and YouTube countdowns."""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from studio_themes import PALETTES

ROOT=Path(__file__).resolve().parents[1]
PRESETS=json.loads((ROOT/"render"/"countdown_presets.json").read_text(encoding="utf-8"))["presets"]
SCENES=json.loads((ROOT/"render"/"countdown_scenes.json").read_text(encoding="utf-8"))["scenes"]
ASPECTS={"16:9":(1920,1080),"4:3":(1440,1080),"9:16":(1080,1920)}
FORMATS=("auto","mmss","hhmmss","ddhhmmss")


def format_countdown(seconds: int, mode: str="auto") -> str:
    value=max(0,int(seconds))
    if mode=="auto":
        mode="ddhhmmss" if value>=86400 else "hhmmss" if value>=3600 else "mmss"
    if mode=="mmss":
        return f"{value//60:02d}:{value%60:02d}"
    if mode=="hhmmss":
        h,rem=divmod(value,3600); m,s=divmod(rem,60)
        return f"{h:02d}:{m:02d}:{s:02d}"
    if mode=="ddhhmmss":
        d,rem=divmod(value,86400); h,rem=divmod(rem,3600); m,s=divmod(rem,60)
        return f"{d:02d}:{h:02d}:{m:02d}:{s:02d}"
    raise ValueError(f"Unsupported display format: {mode}")


def remaining_at_frame(frame: int, fps: int, countdown_seconds: int) -> int:
    if fps<1 or countdown_seconds<1: raise ValueError("FPS and duration must be positive.")
    return max(0,countdown_seconds-max(0,frame)//fps)


def parse_target_utc(value: str|None):
    if not value: return None
    try: dt=datetime.fromisoformat(value.strip().replace("Z","+00:00"))
    except ValueError as exc: raise ValueError("Target must be ISO-8601 with Z or an explicit offset.") from exc
    if dt.tzinfo is None: raise ValueError("Target datetime must include a timezone offset or Z.")
    return dt.astimezone(timezone.utc)


def slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+","-",value.lower()).strip("-")[:48] or "countdown"


def blend(a,b,t: float):
    def channels(value):
        if isinstance(value,str):
            return tuple(int(value.lstrip("#")[i:i+2],16) for i in (0,2,4))
        return tuple(int(component) for component in value)
    ca,cb=channels(a),channels(b)
    t=max(0.0,min(1.0,t))
    return tuple(round(ca[i]*(1-t)+cb[i]*t) for i in range(3))


def rgba(value: str,base: str):
    m=re.search(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,?\s*([\d.]*)",value)
    if not m: return tuple(int(base.lstrip("#")[i:i+2],16) for i in (0,2,4))
    color="#"+"".join(f"{int(m.group(i)):02x}" for i in (1,2,3))
    return blend(base,color,float(m.group(4) or 1))


def font_paths(custom: str|None,bold: bool):
    if custom: return [custom]
    win=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"
    if bold:
        files=[win/"consolab.ttf",win/"arialbd.ttf",Path("/System/Library/Fonts/Menlo.ttc"),
               Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"),Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc"),win/"YuGothB.ttc",win/"msgothic.ttc",
               Path("/usr/share/fonts/truetype/liberation2/LiberationMono-Bold.ttf")]
    else:
        files=[win/"consola.ttf",win/"lucon.ttf",win/"arial.ttf",Path("/System/Library/Fonts/Menlo.ttc"),
               Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"),win/"YuGothM.ttc",win/"msgothic.ttc",
               Path("/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf")]
    return [str(p) for p in files]


def font(size: int,custom: str|None=None,bold: bool=False):
    for path in font_paths(custom,bold):
        try: return ImageFont.truetype(path,max(10,int(size)))
        except OSError: pass
    raise RuntimeError("No monospaced font found. Install DejaVu Sans Mono or pass --font PATH.")


def fit_font(draw,text,size,max_width,custom,bold=True):
    current=max(16,int(size))
    while current>16:
        f=font(current,custom,bold)
        if draw.textbbox((0,0),text,font=f)[2]<=max_width: return f
        current-=4
    return font(16,custom,bold)


def fit_target_font(draw,text,size,max_width,custom,bold=True):
    """Fit target labels with a CJK-capable font before monospaced fallbacks."""
    if custom:
        return fit_font(draw,text,size,max_width,custom,bold)
    names = (
        ("NotoSansCJK-Bold.ttc", "NotoSansCJK-Regular.ttc") if bold
        else ("NotoSansCJK-Regular.ttc",)
    )
    roots = (
        Path("/usr/share/fonts/opentype/noto"),
        Path("/usr/share/fonts/truetype/noto"),
        Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts",
    )
    candidates = [root/name for root in roots for name in names]
    candidates += [Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"/name
                   for name in (("YuGothB.ttc","msgothic.ttc") if bold else ("YuGothM.ttc","msgothic.ttc"))]
    for path in candidates:
        if not path.exists():
            continue
        current=max(16,int(size))
        while current>=16:
            try:
                selected=ImageFont.truetype(str(path),current)
            except OSError:
                break
            if draw.textbbox((0,0),text,font=selected)[2] <= max_width:
                return selected
            current-=2
    return fit_font(draw,text,size,max_width,custom,bold)


def background(width,height,palette):
    image=Image.new("RGB",(width,height),palette["background"])
    d=ImageDraw.Draw(image); cx,cy=width//2,height//2; rx,ry=int(width*.72),int(height*.82)
    for i in range(72,0,-1):
        t=i/72
        d.ellipse((cx-int(rx*t),cy-int(ry*t),cx+int(rx*t),cy+int(ry*t)),
                  fill=blend(palette["background"],palette["glow"],1-t))
    grid=rgba(palette["grid"],palette["background"])
    reg=rgba(palette["register"],palette["background"])
    step=max(48,width//40)
    for x in range(0,width+1,step): d.line((x,0,x,height),fill=grid)
    for y in range(0,height+1,step): d.line((0,y,width,y),fill=grid)
    margin,tick=int(min(width,height)*.065),int(min(width,height)*.018)
    for x,dx in ((margin,1),(width-margin,-1)):
        for y,dy in ((margin,1),(height-margin,-1)):
            d.line((x,y,x+dx*tick,y),fill=reg,width=2)
            d.line((x,y,x,y+dy*tick),fill=reg,width=2)
    return image


def layout_frame(image,preset,palette):
    if preset["layout"]=="center": return
    d=ImageDraw.Draw(image); w,h=image.size
    x,y,right,bottom=int(w*.055),int(h*.06),int(w*.945),int(h*.94)
    col=rgba(palette["register"],palette["background"])
    d.rectangle((x,y,right,bottom),outline=col,width=2)
    if preset["layout"] in {"terminal","jihanki"}:
        d.line((x,int(h*.165),right,int(h*.165)),fill=col,width=2)
        d.line((x,int(h*.835),right,int(h*.835)),fill=col,width=2)
    else: d.line((x,int(h*.20),right,int(h*.20)),fill=col,width=2)


def crt_finish(image):
    w,h=image.size
    overlay=Image.new("RGBA",image.size,(0,0,0,0)); d=ImageDraw.Draw(overlay)
    for y in range(0,h,4): d.line((0,y,w,y),fill=(0,0,0,38))
    d.polygon(((int(w*.07),0),(int(w*.36),0),(int(w*.80),h),(int(w*.60),h)),fill=(255,255,255,8))
    return Image.alpha_composite(image.convert("RGBA"),overlay).convert("RGB")


def label(d,text,w,y,f,color,align="center"):
    if not text: return
    x=w//2 if align=="center" else int(w*.11) if align=="left" else int(w*.89)
    anchor="mm" if align=="center" else "lm" if align=="left" else "rm"
    d.text((x,y),text,font=f,fill=color,anchor=anchor)


def digital(d,w,h,text,palette,custom,layout):
    size,x,anchor=(int(h*.17),int(w*.11),"lm") if layout=="terminal" else (
        int(h*.155),int(w*.11),"lm") if layout=="archive" else (int(min(h*.205,w*.105)),w//2,"mm")
    f=fit_font(d,text,size,int(w*.78),custom)
    d.text((x,int(h*.49),),text,font=f,fill=palette["paper"],anchor=anchor,
           stroke_width=1,stroke_fill=palette["background"])
    reg=rgba(palette["register"],palette["background"])
    d.line((int(w*.12),int(h*.64),int(w*.88),int(h*.64)),fill=reg,width=2)
    d.line((int(w*.12),int(h*.64),int(w*.34),int(h*.64)),fill=palette["accent"],width=3)


def split_flap(d,w,h,text,palette,custom):
    sep_count=text.count(":"); digit_count=len(text)-sep_count
    cw=min(int(h*.118),int(w*.105)); ch=int(h*.205); colon=int(cw*.46); gap=max(4,int(cw*.055))
    total=digit_count*cw+sep_count*colon+(len(text)-1)*gap
    scale=min(1,w*.82/max(1,total)); cw,ch=int(cw*scale),int(ch*scale)
    colon,gap=int(colon*scale),max(2,int(gap*scale))
    total=digit_count*cw+sep_count*colon+(len(text)-1)*gap
    x=(w-total)//2; y=int(h*.39-ch/2)
    f=fit_font(d,"8",int(ch*.7),int(cw*.82),custom)
    base=blend(palette["background"],palette["glow"],.68)
    for char in text:
        if char==":":
            d.text((x+colon//2,y+ch//2),":",font=f,fill=palette["accent"],anchor="mm")
            x+=colon+gap; continue
        d.rounded_rectangle((x+4,y+6,x+cw+4,y+ch+6),radius=max(4,int(cw*.035)),fill=(0,0,0))
        d.rounded_rectangle((x,y,x+cw,y+ch),radius=max(4,int(cw*.035)),fill=base,
                            outline=rgba(palette["register"],palette["background"]),width=2)
        d.rectangle((x+2,y+2,x+cw-2,y+ch//2-2),fill=blend(base,palette["paper"],.045))
        d.line((x+2,y+ch//2,x+cw-2,y+ch//2),fill=palette["background"],width=max(3,int(ch*.025)))
        d.text((x+cw//2,y+ch//2),char,font=f,fill=palette["paper"],anchor="mm")
        x+=cw+gap


def draw_progress(image,remaining,total,preset,palette):
    d=ImageDraw.Draw(image); w,h=image.size
    progress=max(0.0,min(1.0,(total-remaining)/max(1,total)))
    x,right=int(w*.11),int(w*.89)
    y=int(h*(.92 if preset["display"]=="analog" else .89 if preset["layout"]=="jihanki" else .68))
    thick=max(4,int(h*.004)); end=max(x+1,x+int((right-x)*progress))
    track=rgba(palette["register"],palette["background"])
    d.rectangle((x,y,right,y+thick),fill=track)
    d.rectangle((x,y,end,y+thick),fill=palette["accent"])
    radius=max(4,thick*2)
    d.ellipse((end-radius,y+thick//2-radius,end+radius,y+thick//2+radius),fill=palette["accent"])
    f=font(max(12,int(h*.009)))
    d.text((right,y-int(h*.012)),f"{round(progress*100):03d}%",font=f,fill=palette["paper"],anchor="rb")


def analog_hand_angles(elapsed_seconds: float):
    """Return hour, minute and second hand angles in clockwise screen degrees."""
    elapsed=max(0.0,float(elapsed_seconds))
    seconds=elapsed%60
    minutes=(elapsed/60)%60
    hours=(elapsed/3600)%12
    phase=elapsed%1.0
    response=1-math.exp(-9*phase)*(math.cos(14*phase)+(9/14)*math.sin(14*phase))
    impulse=math.exp(-9*phase)*math.sin(14*phase)
    second=(math.floor(elapsed)%60+response)*6
    return (
        hours*30-90+impulse*.025,
        minutes*6-90+impulse*.12,
        second-90,
    )


def analog_clock_seconds(target_utc, countdown_seconds: int, remaining: float, timezone_name: str="UTC") -> float:
    """Return local wall-clock seconds at this countdown frame."""
    if target_utc is None:
        return max(0.0, float(countdown_seconds)-float(remaining))
    zone=ZoneInfo(timezone_name)
    elapsed=max(0.0,min(float(countdown_seconds),float(countdown_seconds)-float(remaining)))
    moment=(target_utc-timedelta(seconds=countdown_seconds)+timedelta(seconds=elapsed)).astimezone(zone)
    return moment.hour*3600+moment.minute*60+moment.second+moment.microsecond/1_000_000


def countdown_datetime(target_datetime,countdown_seconds,remaining,timezone_name="UTC"):
    """Return the simulated local datetime at this countdown frame, including era rollover."""
    if target_datetime is None:
        return None
    elapsed=max(0.0,min(float(countdown_seconds),float(countdown_seconds)-float(remaining)))
    return (target_datetime-timedelta(seconds=float(countdown_seconds)-elapsed)).astimezone(ZoneInfo(timezone_name))


def japanese_date_label(target_datetime,timezone_name="UTC"):
    """Format the target date with the Japanese era and weekday for JIHANKI."""
    if target_datetime is None:
        return ""
    local=target_datetime.astimezone(ZoneInfo(timezone_name))
    day=local.date()
    if day>=datetime(2019,5,1).date():
        era="令和"; era_year=local.year-2018
    elif day>=datetime(1989,1,8).date():
        era="平成"; era_year=local.year-1988
    elif day>=datetime(1926,12,25).date():
        era="昭和"; era_year=local.year-1925
    else:
        era="西暦"; era_year=local.year
    year_text="元年" if era_year==1 and era!="西暦" else f"{era_year}年"
    weekdays=("月曜日","火曜日","水曜日","木曜日","金曜日","土曜日","日曜日")
    return f"{era}{year_text}{local.month}月{local.day}日{weekdays[local.weekday()]} {local.hour:02d}:{local.minute:02d}"


def draw_analog(d,w,h,remaining,total,palette,layout="center",clock_seconds=None):
    cy_ratio=.52 if layout=="jihanki" else .485
    radius_ratio=.17 if layout=="jihanki" else .205
    cx,cy=w//2,int(h*cy_ratio); r=min(int(h*radius_ratio),int(w*.22))
    elapsed=max(0.0,min(1.0,(total-remaining)/max(1,total)))
    d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=rgba(palette["register"],palette["background"]),width=max(3,int(h*.003)))
    d.arc((cx-r-int(h*.012),cy-r-int(h*.012),cx+r+int(h*.012),cy+r+int(h*.012)),
          -90,int(-90+360*elapsed),fill=palette["accent"],width=max(5,int(h*.006)))
    d.ellipse((cx-int(r*.91),cy-int(r*.91),cx+int(r*.91),cy+int(r*.91)),fill=palette["shade"])
    for i in range(60):
        a=math.radians(i*6-90); major=i%5==0
        ro=r*(.84 if major else .88); ri=r*(.73 if major else .82)
        d.line((cx+math.cos(a)*ri,cy+math.sin(a)*ri,cx+math.cos(a)*ro,cy+math.sin(a)*ro),
               fill=palette["paper"] if major else palette["secondary"],width=max(1,int(h*(.003 if major else .0012))))
    f=font(max(16,int(r*.13)),bold=True)
    for i in range(1,13):
        a=math.radians(i*30-90); d.text((cx+math.cos(a)*r*.63,cy+math.sin(a)*r*.63),str(i),font=f,fill=palette["paper"],anchor="mm")
    # Countdown hands still sweep clockwise: their positions follow elapsed time,
    # not the decreasing remaining-time value.
    angles=analog_hand_angles(total-remaining if clock_seconds is None else clock_seconds)
    hands=[(angles[0],r*.43,max(5,int(h*.008)),palette["paper"]),
           (angles[1],r*.62,max(4,int(h*.005)),palette["accent"]),
           (angles[2],r*.76,max(2,int(h*.002)),palette["secondary"])]
    for angle,length,width,color in hands:
        a=math.radians(angle); d.line((cx-math.cos(a)*r*.10,cy-math.sin(a)*r*.10,cx+math.cos(a)*length,cy+math.sin(a)*length),fill=color,width=width)
    d.ellipse((cx-int(h*.008),cy-int(h*.008),cx+int(h*.008),cy+int(h*.008)),fill=palette["accent"])



def analog_finish(image):
    """Apply a restrained broadcast-film finishing pass to analog clock frames."""
    w,h=image.size
    source=image.convert("RGB")
    luminance=source.convert("L").point(lambda value: max(0,min(150,(value-155)*2)))
    halo=Image.new("RGBA",(w,h),(255,174,92,0))
    halo.putalpha(luminance.filter(ImageFilter.GaussianBlur(max(4,int(min(w,h)*.018)))))
    image=Image.alpha_composite(source.convert("RGBA"),halo).convert("RGB")
    nw,nh=max(1,w//4),max(1,h//4)
    grain=Image.effect_noise((nw,nh),38).resize((w,h),Image.Resampling.BILINEAR).convert("RGB")
    image=Image.blend(image,grain,.035)
    scan=Image.new("RGBA",(w,h),(0,0,0,0)); sd=ImageDraw.Draw(scan)
    for y in range(1,h,4): sd.line((0,y,w,y),fill=(0,0,0,24),width=1)
    image=Image.alpha_composite(image.convert("RGBA"),scan).convert("RGB")
    vw,vh=max(1,w//8),max(1,h//8)
    mask=Image.new("L",(vw,vh),0); px=mask.load()
    for y in range(vh):
        for x in range(vw):
            dx=(x-vw*.5)/(vw*.5);dy=(y-vh*.48)/(vh*.52)
            distance=min(1.0,math.sqrt(dx*dx+dy*dy))
            px[x,y]=int(125*max(0.0,(distance-.48)/.52)**1.8)
    mask=mask.resize((w,h),Image.Resampling.BILINEAR)
    dark=Image.new("RGB",(w,h),(0,0,0))
    image=Image.composite(dark,image,mask)
    # Fine film-gate apertures and registration ticks echo the browser JIHANKI treatment.
    detail=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(detail)
    for i in range(12):
        y=int(h*(.085+i*.075)); aperture=max(5,int(w*.012))
        d.rectangle((int(w*.012),y-8, int(w*.024),y+8),fill=(7,9,7,205),outline=(220,211,190,70),width=1)
        d.rectangle((int(w*.976),y-8, int(w*.988),y+8),fill=(7,9,7,205),outline=(220,211,190,70),width=1)
    for i in range(13):
        x=int(w*(.14+i*.06)); length=max(3,int(h*(.010 if i%3==0 else .005)))
        d.line((x,int(h*.045),x,int(h*.045)+length),fill=(210,198,168,95),width=1)
        d.line((x,int(h*.955),x,int(h*.955)-length),fill=(210,198,168,95),width=1)
    return Image.alpha_composite(image.convert("RGBA"),detail).convert("RGB")


def jihanki_sequence_overlay(image,mode,progress,target_label="",custom=None):
    """Animate the JIHANKI opening and layered, long-form analog fireworks outro."""
    p=max(0.0,min(1.0,float(progress)))
    if p<=0 and mode!="intro": return image
    w,h=image.size
    overlay=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(overlay)
    accent=(255,184,92); paper=(238,224,194); secondary=(185,138,224)
    cx,cy=w//2,int(h*.52)
    ease=1-(1-p)**3
    if mode=="intro":
        fade=int(115*math.sin(math.pi*p))
        for ring in range(3):
            radius=int(min(w,h)*(.12+.18*ease+ring*.035))
            d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),outline=(*accent,max(0,fade-ring*22)),width=max(2,int(h*.003)))
        beam_y=int(h*(.22+.50*p))
        d.line((int(w*.12),beam_y,int(w*.88),beam_y),fill=(*accent,int(175*math.sin(math.pi*p))),width=max(2,int(h*.003)))
        title_font=fit_target_font(d,"新年",max(16,int(h*.024)),int(w*.78),custom,bold=True)
        d.text((cx,int(h*.285)),"新年",font=title_font,fill=(*paper,int(230*math.sin(math.pi*p))),anchor="mm")
        if p<.22:
            dark=Image.new("RGB",(w,h),(0,0,0))
            image=Image.blend(dark,image,0.55+0.45*(p/.22))
    elif mode=="outro":
        # Eighteen staggered shells build across the full 24-second finale.
        bursts=((.13,.32,.00,.78),(.84,.29,.055,.82),(.32,.68,.12,.68),(.70,.66,.18,.88),
                (.48,.22,.25,.76),(.09,.55,.31,.66),(.91,.50,.37,.78),(.27,.39,.43,.92),
                (.73,.37,.49,.82),(.50,.72,.55,.74),(.17,.22,.61,.92),(.82,.72,.66,.88),
                (.40,.28,.70,1.02),(.62,.57,.74,.98),(.22,.70,.79,.94),(.79,.20,.83,1.04),
                (.50,.36,.88,1.55),(.50,.36,.91,1.22))
        unit=min(w,h)
        for index,(bx,by,delay,scale) in enumerate(bursts):
            finale=index>=16
            span=.30 if finale else .16
            age=(p-delay)/span
            if age<0 or age>1: continue
            envelope=math.sin(math.pi*age)**.72
            radius=unit*(.025+(.30 if finale else .235)*math.sin(math.pi*age*.72))*scale
            fx,fy=w*bx,h*by; rotation=index*.173
            ring_color=paper if finale else accent
            d.ellipse((fx-radius*.78,fy-radius*.78,fx+radius*.78,fy+radius*.78),
                      outline=(*ring_color,int(255*envelope*(.24 if finale else .16))),
                      width=max(2,int(unit*(.016 if finale else .012))))
            d.ellipse((fx-radius*.12,fy-radius*.12,fx+radius*.12,fy+radius*.12),
                      outline=(*paper,int(255*envelope*.48)),width=max(1,int(unit*.002)))
            rays=72 if finale else 44
            for ray in range(rays):
                angle=ray*math.tau/rays+rotation
                variation=.78+((ray*17+index*11)%13)/28
                inner=radius*(.10+(ray%4)*.018); outer=radius*variation
                color=paper if finale or ray%7==0 else secondary if ray%3==0 else accent
                alpha=int(255*envelope*(.68 if finale else (.34+(ray%5)*.075)))
                d.line((fx+math.cos(angle)*inner,fy+math.sin(angle)*inner,
                        fx+math.cos(angle)*outer,fy+math.sin(angle)*outer),
                       fill=(*color,alpha),width=max(1,int(unit*(.0028 if finale else (.0032 if ray%7==0 else .0018)))))
                dot=max(1,int(unit*.0025)); ox,oy=fx+math.cos(angle)*outer,fy+math.sin(angle)*outer
                d.ellipse((ox-dot,oy-dot,ox+dot,oy+dot),fill=(*paper,int(255*envelope*.72)))
            count=20 if finale else 9
            for ember in range(count):
                angle=ember*math.tau/count+rotation+.12
                fall=age*unit*(.14 if finale else .10)*(.6+(ember%4)*.16)
                ex=fx+math.cos(angle)*radius*.42+math.sin(angle)*fall
                ey=fy+math.sin(angle)*radius*.42+fall
                dot=max(1,int(unit*.0022)); alpha=int(255*envelope*.58)
                ember_color=paper if ember%3==0 else accent
                d.ellipse((ex-dot,ey-dot,ex+dot,ey+dot),fill=(*ember_color,alpha))
        greeting="あけましておめでとうございます"
        greeting_font=fit_target_font(d,greeting,max(13,int(h*.016)),int(w*.72),custom,bold=True)
        d.text((cx,int(h*.90)),greeting,font=greeting_font,fill=(*paper,int(220*math.sin(math.pi*p))),anchor="mm")
    return Image.alpha_composite(image.convert("RGBA"),overlay).convert("RGB")


def render_frame(remaining,w,h,label_text,target_label,fmt,preset,palette,custom,show_target,countdown_total=None,target_datetime=None,timezone_name="UTC",finale_progress=0.0,intro_progress=-1.0,outro_progress=0.0):
    image=background(w,h,palette); layout_frame(image,preset,palette)
    if preset["layout"]=="jihanki" and preset["display"]=="analog" and (outro_progress>0 or finale_progress>0):
        image=jihanki_sequence_overlay(image,"outro",max(outro_progress,finale_progress),target_label,custom)
        d=ImageDraw.Draw(image)
    d=ImageDraw.Draw(image)
    small=font(max(12,int(min(w,h)*.012)),custom)
    tiny=font(max(10,int(min(w,h)*.009)),custom)
    title=(label_text or "COUNTDOWN").strip().upper()
    if preset["layout"]=="jihanki":
        d.rounded_rectangle((int(w*.075),int(h*.075),int(w*.925),int(h*.925)),
            radius=max(12,int(min(w,h)*.018)),fill=blend(palette["background"],palette["glow"],.18),
            outline=rgba(palette["register"],palette["background"]),width=max(2,int(w*.0012)))
        d.rounded_rectangle((int(w*.105),int(h*.12),int(w*.895),int(h*.245)),
            radius=max(8,int(h*.012)),fill="#080808",
            outline=rgba(palette["register"],palette["background"]),width=2)
        label(d,"新年",w,int(h*.165),tiny,palette["accent"])
        label(d,title,w,int(h*.31),small,palette["paper"])
    elif preset["layout"]=="terminal":
        label(d,"ELI_LAB / TEMPORAL SIGNAL",w,int(h*.115),tiny,palette["secondary"],"left")
        label(d,title,w,int(h*.22),small,palette["accent"],"left")
    elif preset["layout"]=="archive":
        label(d,"TEMPORAL ARCHIVE / COUNTDOWN",w,int(h*.135),tiny,palette["secondary"],"left")
        label(d,title,w,int(h*.26),small,palette["paper"],"left")
    else: label(d,title,w,int(h*.22),small,palette["secondary"])
    text=format_countdown(math.ceil(remaining),fmt)
    if preset["display"]=="analog":
        clock_seconds=analog_clock_seconds(target_datetime,countdown_total or max(1,remaining),remaining,timezone_name)
        draw_analog(d,w,h,remaining,countdown_total or max(1,remaining),palette,preset["layout"],clock_seconds)
    elif preset["display"]=="flap": split_flap(d,w,h,text,palette,custom)
    else: digital(d,w,h,text,palette,custom,preset["layout"])
    if preset["display"]=="analog":
        clock_moment=countdown_datetime(target_datetime,countdown_total or max(1,remaining),remaining,timezone_name)
        date_text=japanese_date_label(clock_moment,timezone_name) if preset["layout"]=="jihanki" and show_target and clock_moment else (
            f"{int(analog_clock_seconds(target_datetime,countdown_total or max(1,remaining),remaining,timezone_name))//3600:02d}:"
            f"{(int(analog_clock_seconds(target_datetime,countdown_total or max(1,remaining),remaining,timezone_name))%3600)//60:02d}")
        date_font=fit_target_font(d,date_text,max(20,int(h*.032)),int(w*.82),custom,bold=True)
        d.text((w//2,int(h*.82)),date_text,font=date_font,fill=palette["paper"],anchor="mm")
    elif show_target and target_label:
        target_font=fit_target_font(d,target_label,int(h*.039),int(w*.82),custom,bold=True)
        d.text((int(w*.11) if preset["layout"]=="archive" else w//2,int(h*.80)),target_label,
               font=target_font,fill=palette["paper"],anchor="lm" if preset["layout"]=="archive" else "mm")
    if preset["layout"]=="terminal": label(d,"T-MINUS / ZERO HOLD",w,int(h*.89),tiny,palette["secondary"],"left")
    if preset["layout"]=="jihanki":
        label(d,"2027 / NEW YEAR SIGNAL",w,int(h*.885),tiny,palette["secondary"])
        d.line((int(w*.34),int(h*.905),int(w*.66),int(h*.905)),
            fill=rgba(palette["register"],palette["background"]),width=2)
    if preset["layout"]=="archive": label(d,"FRAME-LOCKED SEQUENCE / 001",w,int(h*.89),tiny,palette["accent"],"left")
    if preset["screen_profile"]=="crt": image=crt_finish(image)
    draw_progress(image,remaining,countdown_total if countdown_total is not None else max(1,remaining),preset,palette)
    if preset["display"]=="analog": image=analog_finish(image)
    if finale_progress>0:
        progress=max(0.0,min(1.0,float(finale_progress)))
        overlay=Image.new("RGBA",image.size,(0,0,0,0)); fx=ImageDraw.Draw(overlay)
        cx,cy=w//2,int(h*(.52 if preset["layout"]=="jihanki" else .485))
        radius=int(min(w,h)*(.055+.25*progress))
        alpha=int(190*(1-progress))
        accent=tuple(int(palette["accent"].lstrip("#")[i:i+2],16) for i in (0,2,4))
        paper=tuple(int(palette["paper"].lstrip("#")[i:i+2],16) for i in (0,2,4))
        fx.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),outline=(*accent,alpha),width=max(2,int(min(w,h)*.004)))
        if preset["layout"] not in {"jihanki","archive","terminal"}:
            fx.text((w//2,int(h*.87)),"TARGET REACHED",font=font(max(12,int(h*.016)),custom,bold=True),
                    fill=(*paper,int(255*(1-progress))),anchor="mm")
        image=Image.alpha_composite(image.convert("RGBA"),overlay).convert("RGB")
    if intro_progress>=0 and preset["layout"]=="jihanki":
        image=jihanki_sequence_overlay(image,"intro",intro_progress,target_label,custom)
    return image


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",choices=tuple(SCENES),default="new-year-2027")
    p.add_argument("--preset",choices=tuple(PRESETS),default=None)
    p.add_argument("--label",default=None)
    p.add_argument("--target-utc",default=None)
    p.add_argument("--target-label",default=None)
    p.add_argument("--timezone",default="UTC",help="IANA timezone used by the target datetime and analog clock.")
    p.add_argument("--countdown-seconds",type=int,default=None)
    p.add_argument("--hold-seconds",type=int,default=None)
    p.add_argument("--intro-seconds",type=int,default=None,help="Opening sequence duration (0-60 seconds).")
    p.add_argument("--outro-seconds",type=int,default=None,help="Closing sequence duration (0-60 seconds).")
    p.add_argument("--format",dest="display_format",choices=FORMATS,default=None)
    p.add_argument("--aspect",choices=tuple(ASPECTS),default=None)
    p.add_argument("--palette",choices=tuple(PALETTES),default=None)
    p.add_argument("--fps",type=int,choices=(24,25,30,50,60),default=None)
    p.add_argument("--width",type=int,default=None); p.add_argument("--height",type=int,default=None)
    p.add_argument("--font",default=None); p.add_argument("--hide-target",action="store_true")
    p.add_argument("--output",type=Path,default=ROOT/"renders"/"countdowns")
    p.add_argument("--preview-only",action="store_true")
    a=p.parse_args()
    base=SCENES[a.scene]; preset_name=a.preset or base["preset"]; preset=PRESETS[preset_name]
    palette_name=a.palette or preset["palette"]; palette=PALETTES[palette_name]
    seconds=a.countdown_seconds if a.countdown_seconds is not None else base["countdown_seconds"]
    hold=a.hold_seconds if a.hold_seconds is not None else base["hold_seconds"]
    intro_seconds=a.intro_seconds if a.intro_seconds is not None else preset.get("intro_seconds",0)
    outro_seconds=a.outro_seconds if a.outro_seconds is not None else preset.get("outro_seconds",0)
    if not 1<=seconds<=86400: raise ValueError("Countdown duration must be 1 second to 24 hours.")
    if not 1<=hold<=120: raise ValueError("Zero hold must be 1 to 120 seconds.")
    if not 0<=intro_seconds<=60 or not 0<=outro_seconds<=60: raise ValueError("Intro and outro must be 0 to 60 seconds.")
    fps=a.fps if a.fps is not None else base["fps"]
    aspect=a.aspect or base["aspect"]; w,h=ASPECTS[aspect]
    w=a.width if a.width is not None else w; h=a.height if a.height is not None else h
    if w<640 or h<360 or w%2 or h%2: raise ValueError("Dimensions must be even and at least 640x360.")
    custom=a.font; font(max(16,int(min(w,h)*.02)),custom)
    target=parse_target_utc(a.target_utc or base.get("target_utc"))
    ZoneInfo(a.timezone)  # Fail early for unknown timezone identifiers.
    title=(a.label if a.label is not None else base["label"]).strip() or "COUNTDOWN"
    target_text=a.target_label if a.target_label is not None else base.get("target_label")
    fmt=a.display_format or preset["display_format"]
    total=seconds+hold+intro_seconds+outro_seconds; frames=total*fps
    stem=f"{slug(a.scene)}-{seconds}s-{preset_name}-{palette_name}"
    a.output.mkdir(parents=True,exist_ok=True)
    if a.preview_only:
        for suffix,value in (("start",seconds),("middle",seconds//2),("zero",0)):
            img=render_frame(value,w,h,title,target_text,fmt,preset,palette,custom,not a.hide_target,seconds,target,a.timezone,1.0 if suffix=="zero" else 0.0)
            path=a.output/f"{stem}-{suffix}.png"; img.save(path,optimize=True); print(path)
        return
    ffmpeg=shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
    out=a.output/f"{stem}.mp4"; spec_path=a.output/f"{stem}-spec.json"
    animation_seconds=min(1.2,float(hold)); animation_frames=max(1,round(animation_seconds*fps))
    intro_frames=intro_seconds*fps; outro_frames=outro_seconds*fps
    if preset["display"]=="analog":
        command=[ffmpeg,"-y","-hide_banner","-loglevel","error",
            "-f","rawvideo","-pixel_format","rgb24","-video_size",f"{w}x{h}","-framerate",str(fps),"-i","pipe:0",
            "-frames:v",str(frames),"-an","-c:v","libx264","-preset","medium","-crf","17","-profile:v","high",
            "-pix_fmt","yuv420p","-color_range","tv","-movflags","+faststart",str(out)]
        process=subprocess.Popen(command,stdin=subprocess.PIPE)
        try:
            for frame_index in range(frames):
                intro_progress=0.0; outro_progress=0.0; finale_progress=0.0
                if frame_index<intro_frames:
                    remaining=float(seconds)
                    intro_progress=frame_index/max(1,intro_frames-1)
                elif frame_index<intro_frames+seconds*fps:
                    countdown_frame=frame_index-intro_frames
                    remaining=max(0.0,seconds-countdown_frame/fps)
                elif frame_index<intro_frames+seconds*fps+hold*fps:
                    hold_frame=frame_index-intro_frames-seconds*fps
                    remaining=0
                    finale_progress=hold_frame/max(1,animation_frames-1) if hold_frame<animation_frames else 0.0
                else:
                    remaining=0
                    outro_frame=frame_index-intro_frames-seconds*fps-hold*fps
                    outro_progress=outro_frame/max(1,outro_frames-1)
                image=render_frame(remaining,w,h,title,target_text,fmt,preset,palette,custom,not a.hide_target,seconds,target,a.timezone,finale_progress,intro_progress,outro_progress)
                process.stdin.write(image.convert("RGB").tobytes())
            process.stdin.close()
            if process.wait()!=0: raise subprocess.CalledProcessError(process.returncode,command)
        except Exception:
            if process.stdin and not process.stdin.closed: process.stdin.close()
            process.kill(); process.wait()
            raise
    else:
        with tempfile.TemporaryDirectory(prefix=".countdown-frames-",dir=a.output) as tmp:
            folder=Path(tmp); concat=folder/"sequence.txt"; entries=[]
            for frame_index in range(intro_frames):
                progress=frame_index/max(1,intro_frames-1)
                image_path=folder/f"intro-{frame_index:06d}.png"
                render_frame(seconds,w,h,title,target_text,fmt,preset,palette,custom,not a.hide_target,seconds,target,a.timezone,intro_progress=progress).save(image_path,optimize=True)
                entries.append((image_path,1/fps))
            for value in range(seconds,0,-1):
                image_path=folder/f"frame-{value:06d}.png"
                render_frame(value,w,h,title,target_text,fmt,preset,palette,custom,not a.hide_target,seconds,target,a.timezone).save(image_path,optimize=True)
                entries.append((image_path,1))
            for frame_index in range(animation_frames):
                progress=frame_index/max(1,animation_frames-1)
                image_path=folder/f"finale-{frame_index:06d}.png"
                render_frame(0,w,h,title,target_text,fmt,preset,palette,custom,not a.hide_target,seconds,target,a.timezone,progress).save(image_path,optimize=True)
                entries.append((image_path,1/fps))
            remaining_hold=max(0.0,hold-animation_frames/fps)
            if remaining_hold>0:
                zero=folder/"frame-zero.png"
                render_frame(0,w,h,title,target_text,fmt,preset,palette,custom,not a.hide_target,seconds,target,a.timezone).save(zero,optimize=True)
                entries.append((zero,remaining_hold))
            for frame_index in range(animation_frames):
                progress=frame_index/max(1,animation_frames-1)
                image_path=folder/f"finale-{frame_index:06d}.png"
                render_frame(0,w,h,title,target_text,fmt,preset,palette,custom,not a.hide_target,seconds,target,a.timezone,progress).save(image_path,optimize=True)
                entries.append((image_path,1/fps))
            remaining_hold=max(0.0,hold-animation_frames/fps)
            if remaining_hold>0:
                zero=folder/"frame-zero.png"
                render_frame(0,w,h,title,target_text,fmt,preset,palette,custom,not a.hide_target,seconds,target,a.timezone).save(zero,optimize=True)
                entries.append((zero,remaining_hold))
            for frame_index in range(outro_frames):
                progress=frame_index/max(1,outro_frames-1)
                image_path=folder/f"outro-{frame_index:06d}.png"
                render_frame(0,w,h,title,target_text,fmt,preset,palette,custom,not a.hide_target,seconds,target,a.timezone,outro_progress=progress).save(image_path,optimize=True)
                entries.append((image_path,1/fps))
            with concat.open("w",encoding="utf-8") as stream:
                for image_path,duration in entries:
                    path=str(image_path.resolve()).replace("\\","/").replace("'","'\\''")
                    stream.write(f"file '{path}'\nduration {duration}\n")
                path=str(entries[-1][0].resolve()).replace("\\","/").replace("'","'\\''")
                stream.write(f"file '{path}'\n")
            subprocess.run([ffmpeg,"-y","-hide_banner","-loglevel","error",
                "-f","concat","-safe","0","-i",str(concat),
                "-vf",f"fps={fps},format=yuv420p","-frames:v",str(frames),
                "-an","-c:v","libx264","-preset","medium","-crf","17","-profile:v","high",
                "-pix_fmt","yuv420p","-color_range","tv","-movflags","+faststart",str(out)],check=True)
    start=target-timedelta(seconds=seconds) if target else None
    spec={"scene":a.scene,"label":title,"target_utc":target.isoformat().replace("+00:00","Z") if target else None,
          "target_label":target_text,"countdown_seconds":seconds,"zero_hold_seconds":hold,
          "intro_seconds":intro_seconds,"outro_seconds":outro_seconds,"clip_duration_seconds":total,"render_start_utc":start.isoformat().replace("+00:00","Z") if start else None,
          "countdown_mode":"deterministic-fixed-sequence","display_format":fmt,"preset":preset_name,
          "display":preset["display"],"layout":preset["layout"],"screen_profile":preset["screen_profile"],
          "aspect":aspect,"palette":palette_name,"width":w,"height":h,"fps":fps,"frames":frames,
          "codec":"H.264 / yuv420p","audio":"none","file":out.name}
    spec_path.write_text(json.dumps(spec,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Rendered {out} ({frames} frames / {total}s)")


if __name__=="__main__":
    try: main()
    except Exception as exc:
        print(f"ERROR: {exc}",file=sys.stderr); raise
