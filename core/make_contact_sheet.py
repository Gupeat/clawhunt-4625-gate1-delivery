"""CPU-only 3x3 contact sheet of nine key frozen stills. No external fonts/assets; Pillow default font."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[2]
P=ROOT/"deliverables/08_preview"
picks=[("S01_f001_first.png","S01 | f001 | first / bay"),("S01_f118_A_grab_contact.png","S01 | f118 | A catches one-handed"),("S01_f231_A_solo_present.png","S01 | f231 | A presents / open-hand guide"),("S02_f354_burst_peak.png","S02 | f354 | burst / recoil peak"),("S02_f424_C_dive_reach.png","S02 | f424 | C dive reach"),("S02_f446_C_catch_contact.png","S02 | f446 | C catch contact"),("S03_f481_first.png","S03 | f481 | C carries / turns"),("S03_f580_locked.png","S03 | f580 | reverse push / locked"),("S03_f720_end_green.png","S03 | f720 | green wave / resolve")]
sheet=Image.new("RGB",(1920,1080),(8,16,24)); d=ImageDraw.Draw(sheet,"RGBA"); font=ImageFont.load_default(size=21)
for i,(fn,label) in enumerate(picks):
    im=Image.open(P/fn).convert("RGB"); assert im.size==(640,360), (fn,im.size)
    x=(i%3)*640; y=(i//3)*360; sheet.paste(im,(x,y)); d=ImageDraw.Draw(sheet,"RGBA")
    tw=d.textlength(label,font=font); bx=x+14; by=y+360-48
    d.rounded_rectangle((bx,by,bx+tw+26,by+36),radius=9,fill=(4,12,21,208)); d.text((bx+13,by+6),label,font=font,fill=(239,246,250,255))
out=P/"Gate1_contact_sheet_3x3.png"; sheet.save(out,optimize=True); print("CONTACT_SHEET",out.name,sheet.size,out.stat().st_size)
