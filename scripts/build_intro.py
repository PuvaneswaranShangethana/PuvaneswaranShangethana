#!/usr/bin/env python3
"""Original compact animated intro with a simulated 3D glass crystal."""
from pathlib import Path
from html import escape
import math,sys,tempfile,subprocess
from concurrent.futures import ThreadPoolExecutor
from build_orbit import svg_header, finish, txt
A=Path(__file__).resolve().parents[1]/'assets'
W,H=1200,222
def intro(t=0,static=False):
    s=svg_header('Who am I? Shangethana Puvaneswaran',W,H)
    s.append('<path d="M-30 185Q340 -30 700 138T1240 78" fill="none" stroke="#ddc181" stroke-width="36" stroke-opacity=".085"/>')
    s.append('<rect x="17" y="17" width="1166" height="188" rx="23" fill="url(#glass)" stroke="url(#rim)"/>')
    question='Who am I?'
    # Quick typing animation, then hold the question. The name and role never disappear.
    n=len(question) if static else min(len(question),max(0,int(t/.075)))
    q=question[:n]
    s.append(txt(46,57,q,24,'#e7c78b',700,extra='letter-spacing=".6"'))
    # cursor position follows the typed text; after the typing it gently blinks
    widths={'W':22.7,'h':14.7,'o':14.7,' ':6.7,'a':13.4,'m':21.3,'I':6.7,'?':14.7}
    cursor=49+sum(widths.get(c,13) for c in q)
    if static or t<.8 or int(t*2)%2==0:
        s.append(f'<rect x="{cursor:.1f}" y="37" width="2.3" height="24" rx="1" fill="#83f4c1"/>')
    s.append(txt(46,115,'SHANGETHANA PUVANESWARAN',42,'#f9f7ef',700,extra='letter-spacing=".6"'))
    s.append(txt(48,151,'Aspiring AI Software Engineer  ·  Full-Stack Developer',21,'url(#prism)',700))
    s.append(txt(48,181,'Building beyond boundaries.',15,'#c5d1c9',400))
    # True 3D projection: rotating octahedron vertices projected with perspective.
    cx,cy=1060,111
    a=2*math.pi*t/5.6
    s.append(f'<ellipse cx="{cx}" cy="{cy+77}" rx="70" ry="11" fill="#040b0b" opacity=".46"/>')
    s.append(f'<circle cx="{cx}" cy="{cy}" r="94" fill="url(#mintglow)"/>')
    s.append(f'<ellipse cx="{cx}" cy="{cy}" rx="102" ry="35" fill="none" stroke="#edcc8c" stroke-width="1" stroke-opacity=".36" transform="rotate(-18 {cx} {cy})"/>')
    s.append(f'<ellipse cx="{cx}" cy="{cy}" rx="96" ry="30" fill="none" stroke="#79f0bd" stroke-opacity=".32" transform="rotate(36 {cx} {cy})"/>')
    verts=[(0,-73,0),(0,73,0),(59,0,0),(0,0,59),(-59,0,0),(0,0,-59)]
    # Rotate about y, then tilt about x.
    def project(v):
        x,y,z=v; x,z=x*math.cos(a)+z*math.sin(a),-x*math.sin(a)+z*math.cos(a)
        b=.20; y,z=y*math.cos(b)-z*math.sin(b),y*math.sin(b)+z*math.cos(b)
        f=285/(285-z)
        return cx+x*f,cy+y*f,z
    pts=[project(v) for v in verts]
    faces=[(0,2,3),(0,3,4),(0,4,5),(0,5,2),(1,3,2),(1,4,3),(1,5,4),(1,2,5)]
    colors=['#d8bc77','#8cf2bd','#d9f4d8','#497963','#35584b','#259579','#d1ad63','#3a7465']
    for i,f in sorted(enumerate(faces),key=lambda x:sum(pts[q][2] for q in x[1])/3):
        poly=' '.join(f'{pts[q][0]:.1f},{pts[q][1]:.1f}' for q in f)
        z=sum(pts[q][2] for q in f)/3; op=.30+.38*(z+55)/110
        s.append(f'<polygon points="{poly}" fill="{colors[i]}" fill-opacity="{max(.23,min(.74,op)):.2f}" stroke="#f4e7bc" stroke-opacity=".61" stroke-width="1.2" stroke-linejoin="round"/>')
    # Monogram rests in front of the moving crystal.
    s.append(f'<circle cx="{cx}" cy="{cy}" r="29" fill="#11201d" fill-opacity=".69" stroke="url(#rim)" stroke-width="1.5"/>')
    s.append(txt(cx,cy+8,'SP',25,'url(#prism)',700,'middle'))
    for i in range(3):
        x=cx+102*math.cos(a+i*2.1);y=cy+39*math.sin(a+i*2.1)
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="#83f5bf" opacity=".12"/><circle cx="{x:.1f}" cy="{y:.1f}" r="2.8" fill="#dcf9db"/>')
    return finish(s)
if __name__=='__main__':
    (A/'profile-cover.svg').write_text(intro(1.1,True),encoding='utf-8')
    if '--animate' in sys.argv:
        frames=56
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            for i in range(frames): (d/f'{i:03}.svg').write_text(intro(i/10),encoding='utf-8')
            def render(i):
                subprocess.run(['inkscape',str(d/f'{i:03}.svg'),'-w','1100','-o',str(d/f'{i:03}.png')],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            with ThreadPoolExecutor(max_workers=5) as ex:list(ex.map(render,range(frames)))
            subprocess.run(['ffmpeg','-v','error','-y','-framerate','10','-i',str(d/'%03d.png'),'-filter_complex','[0:v]split[a][b];[a]palettegen=max_colors=192:stats_mode=full[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle','-loop','0',str(A/'profile-intro.gif')],check=True)
