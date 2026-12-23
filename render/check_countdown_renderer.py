#!/usr/bin/env python3
"""Unit checks for countdown arithmetic, target timezone and preset registry."""
from countdown_render import ASPECTS, PRESETS, SCENES, analog_clock_seconds, analog_finish, analog_hand_angles, countdown_datetime, fit_target_font, format_countdown, japanese_date_label, parse_target_utc, remaining_at_frame, render_frame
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
    # Clock hands advance clockwise as the countdown elapses.
    at_start=analog_hand_angles(0)
    after_one_second=analog_hand_angles(1)
    assert all(after>before for before,after in zip(at_start,after_one_second))
    assert (analog_hand_angles(60)[2]-analog_hand_angles(59)[2])%360 > 0
    # The second hand overshoots its linear position slightly, then settles.
    assert analog_hand_angles(0.2)[2] > -90+6*0.2
    new_year_start_angles=analog_hand_angles(23*3600+59*60+30)
    assert abs(new_year_start_angles[0]-269.75)<1e-6, "Hour hand must show 23:59:30, not double-count minutes."
    assert abs(new_year_start_angles[1]-267.0)<1e-6, "Minute hand must show 23:59:30, not jump to midnight."
    assert parse_target_utc("2027-01-01T00:00:00+03:00").isoformat()=="2026-12-31T21:00:00+00:00"
    new_year_target=parse_target_utc("2027-01-01T00:00:00Z")
    assert analog_clock_seconds(new_year_target,60,60,"Europe/London")==23*3600+59*60
    assert analog_clock_seconds(new_year_target,120,120,"Europe/London")==23*3600+58*60
    assert analog_clock_seconds(new_year_target,30,30,"Europe/London")==23*3600+59*60+30
    analog_preview=render_frame(30,1280,720,"NEW YEAR","Reiwa 9 January 1 Friday 00:00","mmss",PRESETS["new-year-jihanki-clock"],PALETTES["amber"],None,True,30,new_year_target,"Europe/London")
    assert analog_preview.mode=="RGB" and analog_preview.size==(1280,720), "Analog preview should render a full-size RGB frame."
    finished=analog_finish(analog_preview)
    assert finished.size==analog_preview.size and finished.mode=="RGB", "Analog finishing pass must preserve frame dimensions and RGB output."
    intro_first=render_frame(30,1280,720,"NEW YEAR","令和9年1月1日（金曜日）","mmss",PRESETS["new-year-jihanki-clock"],PALETTES["amber"],None,True,30,new_year_target,"Europe/London",intro_progress=0.0)
    assert intro_first.tobytes()!=analog_preview.tobytes(), "JIHANKI intro should begin with a fade-in frame."
    intro_frame=render_frame(30,1280,720,"NEW YEAR","令和9年1月1日（金曜日）","mmss",PRESETS["new-year-jihanki-clock"],PALETTES["amber"],None,True,30,new_year_target,"Europe/London",intro_progress=.5)
    outro_frame=render_frame(0,1280,720,"NEW YEAR","令和9年1月1日（金曜日）","mmss",PRESETS["new-year-jihanki-clock"],PALETTES["amber"],None,True,30,new_year_target,"Europe/London",outro_progress=1.0)
    assert intro_frame.tobytes()!=analog_preview.tobytes(), "JIHANKI opening sequence must visibly animate."
    assert outro_frame.tobytes()!=analog_preview.tobytes(), "JIHANKI fireworks outro must visibly alter the final frame."
    outro_early=render_frame(0,1280,720,"NEW YEAR","令和9年1月1日（金曜日）","mmss",PRESETS["new-year-jihanki-clock"],PALETTES["amber"],None,True,60,new_year_target,"Europe/London",outro_progress=.15)
    outro_middle=render_frame(0,1280,720,"NEW YEAR","令和9年1月1日（金曜日）","mmss",PRESETS["new-year-jihanki-clock"],PALETTES["amber"],None,True,60,new_year_target,"Europe/London",outro_progress=.55)
    outro_late=render_frame(0,1280,720,"NEW YEAR","令和9年1月1日（金曜日）","mmss",PRESETS["new-year-jihanki-clock"],PALETTES["amber"],None,True,60,new_year_target,"Europe/London",outro_progress=.90)
    assert len({outro_early.tobytes(),outro_middle.tobytes(),outro_late.tobytes()})==3, "Fireworks should continue changing throughout the outro."

    assert analog_clock_seconds(new_year_target,60,1,"Europe/London")==23*3600+59*60+59
    assert analog_clock_seconds(new_year_target,60,0,"Europe/London")==0
    try: parse_target_utc("2027-01-01T00:00:00")
    except ValueError: pass
    else: raise AssertionError("Timezone-naive targets must be rejected.")
    assert {"signal-digital","jihanki-terminal","new-year-jihanki","split-flap","archive-timecode","analog-broadcast","analog-classic","new-year-jihanki-clock"} <= set(PRESETS)
    assert SCENES["new-year-2027"]["countdown_seconds"]==600
    assert PRESETS["new-year-jihanki-clock"]["intro_seconds"]==6 and PRESETS["new-year-jihanki-clock"]["outro_seconds"]==25
    assert japanese_date_label(new_year_target,"Europe/London")=="令和9年1月1日金曜日 00:00"
    before_midnight=countdown_datetime(new_year_target,60,1,"Europe/London")
    at_midnight=countdown_datetime(new_year_target,60,0,"Europe/London")
    assert japanese_date_label(before_midnight,"Europe/London")=="令和8年12月31日木曜日 23:59"
    assert japanese_date_label(at_midnight,"Europe/London")=="令和9年1月1日金曜日 00:00"
    date_before_frame=render_frame(1,1280,720,"NEW YEAR","令和9年1月1日金曜日 00:00","mmss",PRESETS["new-year-jihanki-clock"],PALETTES["amber"],None,True,60,new_year_target,"Europe/London")
    date_at_frame=render_frame(0,1280,720,"NEW YEAR","令和9年1月1日金曜日 00:00","mmss",PRESETS["new-year-jihanki-clock"],PALETTES["amber"],None,True,60,new_year_target,"Europe/London")
    assert date_before_frame.crop((100,560,1180,620)).tobytes()!=date_at_frame.crop((100,560,1180,620)).tobytes(), "Rendered Japanese date must change from 31 Dec to 1 Jan at countdown zero."
    assert ASPECTS["9:16"]==(1080,1920)
    nonbinary=PALETTES["nonbinary"]
    assert nonbinary["accent"]=="#FCF434" and nonbinary["paper"]=="#FFFFFF"
    assert nonbinary["secondary"]=="#B98AE0" and "flag_colors" not in nonbinary
    previews=[]
    for preset in PRESETS.values():
        image=render_frame(600,640,360,"TEST COUNTDOWN","01 JAN 2027 / 00:00","auto",preset,PALETTES[preset["palette"]],None,True)
        assert image.size==(640,360)
        previews.append(image.tobytes())
    assert len(set(previews))==len(previews), "Countdown presets must produce distinct rendered frames."
    jihanki=render_frame(60,640,360,"NEW YEAR 2027","令和9年1月1日（金曜日）午前0時00分","mmss",PRESETS["new-year-jihanki"],PALETTES["amber"],None,True)
    assert jihanki.size==(640,360)
    finale_plain=render_frame(0,640,360,"NEW YEAR 2027","01 JAN 2027 / 00:00","mmss",PRESETS["analog-classic"],PALETTES["mono"],None,True,60)
    finale_active=render_frame(0,640,360,"NEW YEAR 2027","01 JAN 2027 / 00:00","mmss",PRESETS["analog-classic"],PALETTES["mono"],None,True,60,finale_progress=.5)
    assert finale_plain.tobytes()!=finale_active.tobytes(), "Finale animation must alter the zero frame."
    for name in ("analog-broadcast","analog-classic","new-year-jihanki-clock"):
        clock=render_frame(60,640,360,"NEW YEAR 2027","令和9年1月1日（金曜日）午前0時00分","mmss",PRESETS[name],PALETTES[PRESETS[name]["palette"]],None,True,120)
        assert clock.size==(640,360) and clock.getbbox() is not None
    from PIL import Image, ImageDraw
    target="令和9年1月1日（金曜日）午前0時00分"
    target_draw=ImageDraw.Draw(Image.new("RGB",(1080,1920)))
    target_font=fit_target_font(target_draw,target,74,885,None,bold=True)
    assert target_draw.textbbox((0,0),target,font=target_font)[2] <= 885
    for aspect,(width,height) in ASPECTS.items():
        clock=render_frame(60,width,height,"NEW YEAR 2027",target,"mmss",PRESETS["new-year-jihanki-clock"],PALETTES["amber"],None,True,120)
        assert clock.size==(width,height), f"JIHANKI analog preview failed for {aspect}"
    print("countdown time math, timezone, presets and frame drawing: OK")


if __name__=="__main__":
    main()
