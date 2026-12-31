"""Create original visual assets; icons are from the licensed local Devicon collection."""
from pathlib import Path
from xml.etree import ElementTree as ET
from html import escape
import base64
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'
PANEL='#0e1b2e'
EDGE='#3a5274'
INK='#eaf2ff'
MUTED='#a9b9d1'
ACCENT='#75e0e7'
PURPLE='#ab99f5'
def txt(x,y,text,size=14,color=INK,weight=400,anchor='start'):
    return f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(text)}</text>'
def bg(w,h):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" role="img">','<defs><linearGradient id="p" x2="1" y2="1"><stop stop-color="#0a1829"/><stop offset="1" stop-color="#1b2442"/></linearGradient></defs>',f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="20" fill="url(#p)" stroke="{EDGE}" stroke-width="1.5"/>']
def icon_svg(name, x,y,size):
    path=ASSETS/'tech'/f'{name}.svg'
    # Embedded data URI keeps every icon self-contained when served as an image.
    value=base64.b64encode(path.read_bytes()).decode()
    return f'<image x="{x}" y="{y}" width="{size}" height="{size}" xlink:href="data:image/svg+xml;base64,{value}" />'
def stack():
    rows=[
        ('AI & Backend',ACCENT,[('python','Python'),('fastapi','FastAPI'),('nodejs','Node.js'),(None,'Gemini AI')]),
        ('Web & UI',PURPLE,[('react','React'),('javascript','JavaScript'),('html5','HTML5'),('css3','CSS3')]),
        ('Mobile & IoT','#7ff2cf',[('flutter','Flutter'),('dart','Dart'),(None,'ESP32'),(None,'BLE')]),
        ('Data & Desktop','#83b8ff',[('csharp','C#'),('java','Java'),('mysql','MySQL'),('firebase','Firebase')]),
        ('Engineering','#f2c47c',[('git','Git'),(None,'OOP'),(None,'REST'),(None,'Testing')]),
    ]
    s=bg(1200,302)
    for idx,(label,color,entries) in enumerate(rows):
        y=20+idx*53
        s.append(f'<rect x="20" y="{y}" width="1160" height="46" rx="9" fill="#111f34" stroke="#2b415d"/>')
        s.append(f'<rect x="29" y="{y+10}" width="3" height="26" rx="2" fill="{color}"/>')
        s.append(txt(44,y+29,label,17,color,700))
        for j,(name,display) in enumerate(entries):
            x=264+j*226
            if name:
                s.append(icon_svg(name,x,y+8,31))
                s.append(txt(x+44,y+29,display,16,INK,500))
            else:
                s.append(f'<rect x="{x}" y="{y+10}" width="31" height="27" rx="7" fill="{color}" fill-opacity=".14" stroke="{color}" stroke-opacity=".5"/>')
                symbol= {'Gemini AI':'AI','ESP32':'µC','BLE':'BT','OOP':'{}','REST':'↔','Testing':'✓'}.get(display,'+')
                s.append(txt(x+15.5,y+29,symbol,13,color,700,'middle'))
                s.append(txt(x+44,y+29,display,16,INK,500))
    s.append('</svg>')
    return '\n'.join(s)
def trophy(cx,y,accent):
    return f'''<circle cx="{cx}" cy="{y+36}" r="36" fill="{accent}" fill-opacity=".10" stroke="{accent}" stroke-opacity=".44"/>
    <path d="M{cx-15} {y+17}h30v15c0 10-6 17-15 18-9-1-15-8-15-18z" fill="{accent}" fill-opacity=".86"/>
    <path d="M{cx-15} {y+22}h-9v6c0 8 5 13 12 13m27-19h9v6c0 8-5 13-12 13" fill="none" stroke="{accent}" stroke-width="3" stroke-linejoin="round"/>
    <path d="M{cx} {y+50}v10m-10 1h20" stroke="{accent}" stroke-width="4" stroke-linecap="round"/>
    <path d="M{cx} {y+24}l3 5 6 1-4 4 1 6-6-3-5 3 1-6-5-4 6-1z" fill="#102035"/>'''
def achievements():
    cards=[('HND MERIT','Pearson BTEC','#f5bf73'),('7 DISTINCTIONS','HND modules','#82def0'),('FYP COMPLETED','Academic implementation','#b3a1fa'),('PORTFOLIO LIVE','Vercel deployment','#7ce8b5')]
    s=bg(1200,168)
    for i,(title,sub,accent) in enumerate(cards):
        x=22+i*294;cx=x+137
        s.append(f'<rect x="{x}" y="12" width="274" height="144" rx="14" fill="#122238" stroke="#364d69"/>')
        s.append(trophy(cx,20,accent))
        s.append(txt(cx,112,title,17,accent,700,'middle'))
        s.append(txt(cx,136,sub,13,MUTED,400,'middle'))
    s.append('</svg>')
    return '\n'.join(s)
if __name__=='__main__':
    for name,content in [('tech-stack.svg',stack()),('achievements.svg',achievements())]:
        ET.fromstring(content)
        (ASSETS/name).write_text(content,encoding='utf-8')
