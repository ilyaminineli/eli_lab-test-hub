#!/usr/bin/env python3
"""Unit checks for countdown arithmetic, target timezone and preset registry."""
from countdown_render import ASPECTS, PRESETS, SCENES, format_countdown, parse_target_utc, remaining_at_frame, render_frame
from studio_themes import PALETTES


def main():
    assert format_countdown(0)=="00:00"
    assert format_countdown(600)=="10:00"
    assert format_countdown(3600)=="01:00:00"
    assert format_countdown(90061)=="01:01:01:01"
    assert format_countdown(125,"hhmmss")=="00:02:05"
    assert remaining_at_frame(0,30,600)==600
    assert remaining_at_frame(29,30,600)==600
    assert remaining_at_frame(30,30,600)==599
    assert remaining_at_frame(18000,30,600)==0
    assert parse_target_utc("2027-01-01T00:00:00+03:00").isoformat()=="2026-12-31T21:00:00+00:00"
    try: parse_target_utc("2027-01-01T00:00:00")
    except ValueError: pass
    else: raise AssertionError("Timezone-naive targets must be rejected.")
    assert set(PRESETS)=={"signal-digital","jihanki-terminal","split-flap","archive-timecode"}
    assert SCENES["new-year-2027"]["countdown_seconds"]==600
    assert ASPECTS["9:16"]==(1080,1920)
    expected=["#FCF434","#FFFFFF","#9C59D1","#2C2C2C"]
    nonbinary=PALETTES["nonbinary"]
    assert nonbinary["flag_colors"]==expected
    mark=render_frame(10,640,360,"NONBINARY","TARGET","auto",PRESETS["signal-digital"],nonbinary,None,True)
    mark_x,mark_y=round(640*.055),round(360*.91)
    mark_h=max(8,round(360*.014))
    for index,color in enumerate(expected):
        top=round(index*mark_h/4);bottom=round((index+1)*mark_h/4)
        sample_y=mark_y+(top+bottom-1)//2
        sample=mark.getpixel((mark_x+1,sample_y))
        expected_rgb=tuple(int(color[i:i+2],16) for i in (1,3,5))
        assert sample==expected_rgb, (color,sample,expected_rgb)
    previews=[]
    for preset in PRESETS.values():
        image=render_frame(600,640,360,"TEST COUNTDOWN","01 JAN 2027 / 00:00","auto",preset,PALETTES[preset["palette"]],None,True)
        assert image.size==(640,360)
        previews.append(image.tobytes())
    assert len(set(previews))==len(previews), "Countdown presets must produce distinct rendered frames."
    print("countdown time math, timezone, presets and frame drawing: OK")


if __name__=="__main__":
    main()
