#!/usr/bin/env python3
"""Build the personal 3-track technology carousel, with static and SMIL variants."""
from pathlib import Path
from html import escape
from xml.etree import ElementTree as ET
import math,base64,sys,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT=Path(__file__).resolve().parents[1]
A=ROOT/'assets'
INK='#f5f1e7'
LAV='#e8c480'
TEAL='#73e3ba'
PINK='#90cce1'
# Personal technologies from the user's CV; no unverified technologies from the reference.
GROUPS=[
 ('LANGUAGES & FRONTEND',LAV,[('python','Python'),('csharp','C#'),('java','Java'),('javascript','JavaScript'),('dart','Dart'),('html5','HTML5'),('css3','CSS3'),('react','React'),('bootstrap','Bootstrap')]),
 ('FRAMEWORKS & DATA',TEAL,[('flutter','Flutter'),('fastapi','FastAPI'),('nodejs','Node.js'),('express','Express'),('mysql','MySQL'),('firebase','Firebase'),('sqlserver','SQL Server'),('dotnet','.NET'),('rest','REST API')]),
 ('AI, IOT & TOOLS',PINK,[('gemini','Gemini'),('scikit','Scikit-learn'),('esp32','ESP32'),('ble','BLE'),('git','Git'),('github','GitHub'),('vscode','VS Code'),('android','Android Studio'),('figma','Figma')])
]
W,H=1200,630
def txt(x,y,s,size=16,color=INK,weight=500,anchor='start',extra=''):
 return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}" {extra}>{escape(s)}</text>'
def svg_header(title,w=W,h=H):
 return [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title>',
 '''<defs>
 <linearGradient id="base" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#090f12"/><stop offset=".55" stop-color="#132320"/><stop offset="1" stop-color="#0b2729"/></linearGradient>
 <radialGradient id="glow"><stop stop-color="#d6a657" stop-opacity=".27"/><stop offset="1" stop-color="#d6a657" stop-opacity="0"/></radialGradient>
 <radialGradient id="mintglow"><stop stop-color="#29d39c" stop-opacity=".21"/><stop offset="1" stop-color="#29d39c" stop-opacity="0"/></radialGradient>
 <radialGradient id="marble" cx=".23" cy=".15" r=".98"><stop stop-color="#516657"/><stop offset=".36" stop-color="#253e39"/><stop offset=".8" stop-color="#142827"/><stop offset="1" stop-color="#0c191b"/></radialGradient>
 <linearGradient id="rim" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff3d4" stop-opacity=".86"/><stop offset=".35" stop-color="#dcbb80" stop-opacity=".28"/><stop offset=".75" stop-color="#72e5bb" stop-opacity=".24"/><stop offset="1" stop-color="#9bf6d3" stop-opacity=".76"/></linearGradient>
 <linearGradient id="prism" x2="1" y2="0"><stop stop-color="#f5d294"/><stop offset=".5" stop-color="#f5e6c4"/><stop offset="1" stop-color="#73ecc2"/></linearGradient>
 <linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#e8dcbd" stop-opacity=".19"/><stop offset=".55" stop-color="#b6cfbd" stop-opacity=".055"/><stop offset="1" stop-color="#adffe0" stop-opacity=".085"/></linearGradient>
 <linearGradient id="gold" x2="1" y2="1"><stop stop-color="#fff1b5"/><stop offset=".42" stop-color="#f4bd62"/><stop offset=".7" stop-color="#a87538"/><stop offset="1" stop-color="#ffe0a3"/></linearGradient>
 </defs>''',
 f'<defs><clipPath id="round"><rect width="{w}" height="{h}" rx="26"/></clipPath></defs><g clip-path="url(#round)"><rect width="{w}" height="{h}" rx="26" fill="url(#base)"/><ellipse cx="{w*.10}" cy="{h*.1}" rx="{w*.7}" ry="{h*.7}" fill="url(#glow)"/><ellipse cx="{w*.94}" cy="{h*.86}" rx="{w*.59}" ry="{h*.77}" fill="url(#mintglow)"/>',
 f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="25" fill="none" stroke="url(#rim)" stroke-width="1.4"/>']
def finish(s):return '\n'.join(s+['</g></svg>'])+'\n'
def source_icon_defs():
 out=[]
 for lanes in GROUPS:
  for key,label in lanes[2]:
   file=A/'tech'/f'{key}.svg'
   if file.exists():
    dat=base64.b64encode(file.read_bytes()).decode()
    out.append(f'<g id="sym-{key}"><image x="-21" y="-21" width="42" height="42" xlink:href="data:image/svg+xml;base64,{dat}"/></g>')
   else:
    # Simple purpose-built symbols with readable names, not invented brand logos.
    symbols={'sqlserver':'SQL','dotnet':'.NET','rest':'API','scikit':'ML','esp32':'µC','ble':'BLE','github':'GH','vscode':'&lt;/&gt;','android':'AD','figma':'Fi'}
    label=symbols.get(key,label[:3])
    if key=='ble':
     inner='<path d="M0-19V19L12 7-12-11M0-19L12-7-12 11" fill="none" stroke="#85c8ff" stroke-width="3.4" stroke-linejoin="round" stroke-linecap="round"/>'
    elif key=='figma':
     inner='<path d="M-8-19H0V-6H-8A6.5 6.5 0 0 1-8-19" fill="#f24e1e"/><path d="M0-19H8A6.5 6.5 0 0 1 8-6H0Z" fill="#ff7262"/><path d="M-8-6H0V7H-8A6.5 6.5 0 0 1-8-6" fill="#a259ff"/><circle cx="6.5" cy=".5" r="6.5" fill="#1abcfe"/><path d="M-8 7H0V14A6.5 6.5 0 1 1-8 7" fill="#0acf83"/>'
    elif key=='sqlserver':
     inner='<ellipse cx="0" cy="-12" rx="16" ry="7" fill="#e7c17e"/><path d="M-16-12V12Q0 25 16 12V-12M-16 0Q0 12 16 0" fill="none" stroke="#cfb881" stroke-width="3"/>'
    elif key=='android':
     inner='<path d="M-20 3A20 20 0 0 1 20 3ZM-12-12L-17-20M12-12L17-20" fill="#78e4a3" stroke="#78e4a3" stroke-width="2" stroke-linecap="round"/><circle cx="-8" cy="-4" r="2" fill="#152622"/><circle cx="8" cy="-4" r="2" fill="#152622"/>'
    else:
     inner=f'<text x="0" y="7" font-family="Arial,sans-serif" font-size="{22 if len(label)<=3 else 16}" font-weight="700" fill="#f2dcaa" text-anchor="middle">{label}</text>'
    out.append(f'<g id="sym-{key}">{inner}</g>')
 return '<defs>'+''.join(out)+'</defs>'
def orb_markup(key,label,color):
 return f'<ellipse cy="35" rx="26" ry="5" fill="#040908" opacity=".45"/><circle r="32" fill="url(#marble)" stroke="url(#rim)" stroke-width="1.5"/><ellipse cx="-10" cy="-19" rx="12" ry="5" transform="rotate(-29 -10 -19)" fill="#ffffff" opacity=".19"/><use href="#sym-{key}" xlink:href="#sym-{key}"/><rect x="-45" y="39" width="90" height="21" rx="10" fill="#101e1d" fill-opacity=".81" stroke="{color}" stroke-opacity=".25"/>{txt(0,54,label,12.5,"#f1f4ec",600,"middle")}'
# Each lane runs on an ellipse with depth-aware scale. Static transform ensures visible fallback.
def orbit_svg(animated=True,t=0.0):
 s=svg_header('Technology orbit: languages, frameworks, AI and tools');s.append(source_icon_defs())
 s.append(txt(35,41,'TECH STACK',22,INK,700,extra='letter-spacing="2"'))
 s.append(txt(1165,40,'27 TECHNOLOGIES',13,'#b9c9bf',600,'end',extra='letter-spacing="1.5"'))
 for row,(title,color,items) in enumerate(GROUPS):
  cy=134+row*184; cx=W/2; rx=485; ry=49
  s.append(f'<path d="M35 {cy-73}H1165" stroke="{color}" stroke-opacity=".17"/>')
  s.append(txt(36,cy-53,title,14,color,700,extra='letter-spacing="1.25"'))
  s.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{color}" fill-opacity=".034" stroke="{color}" stroke-opacity=".18" stroke-width="1.6"/><path d="M{cx-rx} {cy}A{rx} {ry} 0 0 0 {cx+rx} {cy}" fill="none" stroke="{color}" stroke-width="2.8" stroke-opacity=".5"/><ellipse cx="{cx}" cy="{cy}" rx="{rx-19}" ry="{ry-12}" stroke="#8fbaa3" stroke-opacity=".1" fill="none"/>')
  # Alternating directions. Separate back/front layers ensure front icons cover distant icons.
  duration=[36,42,48][row]; direction=1 if row!=1 else -1
  def pos(i,u):
   theta=2*math.pi*(i/len(items)+direction*u)+row*.25
   depth=(math.sin(theta)+1)/2
   return cx+rx*math.cos(theta),cy+ry*math.sin(theta),.64+.49*depth,.76+.24*depth,depth
  for front in (False,True):
   for i,(key,label) in enumerate(items):
    x,y,scale,opacity,depth=pos(i,t)
    vis=opacity if (depth>=.5)==front else 0
    if not animated and vis==0: continue
    s.append(f'<g transform="translate({x:.2f} {y:.2f})" opacity="{vis:.3f}">')
    if animated:
     # 120 interpolation samples, 36–48s loop. Translate and scale are separate.
     frames=[pos(i,k/120) for k in range(121)]
     coords=';'.join(f'{a:.2f} {b:.2f}' for a,b,*_ in frames)
     scales=';'.join(f'{c:.3f}' for _,_,c,_,_ in frames)
     ops=';'.join(f'{o:.3f}' if (d>=.5)==front else '0' for _,_,_,o,d in frames)
     s.append(f'<animateTransform attributeName="transform" type="translate" values="{coords}" dur="{duration}s" repeatCount="indefinite"/><animate attributeName="opacity" values="{ops}" calcMode="discrete" dur="{duration}s" repeatCount="indefinite"/>')
    s.append(f'<g transform="scale({scale:.3f})">')
    if animated:s.append(f'<animateTransform attributeName="transform" type="scale" values="{scales}" dur="{duration}s" repeatCount="indefinite"/>')
    s.append(orb_markup(key,label,color));s.append('</g></g>')
 return finish(s)
def cover():
 s=svg_header('Shangethana Puvaneswaran',1200,198)
 s.append('<path d="M0 165Q300 -15 620 120T1200 55" stroke="#e4c891" stroke-opacity=".13" stroke-width="35" fill="none"/><rect x="20" y="20" width="1160" height="158" rx="22" fill="url(#glass)" stroke="url(#rim)"/>')
 s.append(txt(49,74,'SHANGETHANA PUVANESWARAN',42,INK,700,extra='letter-spacing="1"'))
 s.append(txt(51,112,'Building beyond boundaries.',24,'url(#prism)',700))
 s.append(txt(51,148,'Aspiring AI Software Engineer  ·  Full-Stack Developer',17,'#c2d2c5'))
 s.append('<circle cx="1090" cy="99" r="56" fill="url(#marble)" stroke="url(#rim)" stroke-width="2"/>')
 s.append(txt(1090,115,'SP',43,'url(#prism)',700,'middle'))
 return finish(s)
if __name__=='__main__':
 (A/'tech-orbit.svg').write_text(orbit_svg(),encoding='utf-8')
 (A/'tech-orbit-static.svg').write_text(orbit_svg(False),encoding='utf-8')
 # Optional GIF fallback for viewers that do not animate SMIL in embedded SVG.
 if '--gif' in sys.argv:
  with tempfile.TemporaryDirectory() as td:
   d=Path(td); n=84
   for i in range(n): (d/f'{i:03}.svg').write_text(orbit_svg(False,i/n),encoding='utf-8')
   def render(i):
    subprocess.run(['inkscape',str(d/f'{i:03}.svg'),'-w','900','-o',str(d/f'{i:03}.png')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   with ThreadPoolExecutor(max_workers=5) as ex:list(ex.map(render,range(n)))
   subprocess.run(['ffmpeg','-v','error','-y','-framerate','10','-i',str(d/'%03d.png'),'-filter_complex','[0:v]split[a][b];[a]palettegen=max_colors=192:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle','-loop','0',str(A/'tech-orbit.gif')],check=True)
