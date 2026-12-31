#!/usr/bin/env python3
"""Refresh original GitHub profile graphs and milestone trophies from GitHub's API."""
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
import json
import math
import os
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

ASSETS = Path(__file__).resolve().parents[1] / "assets"
CALENDAR_QUERY = """
query($login:String!, $from:DateTime!, $to:DateTime!) {
  user(login:$login) {
    followers { totalCount }
    contributionsCollection(from:$from,to:$to) {
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""
PALETTE=['#27352b','#3f7959','#46a779','#80d2a1','#bdf6c1']
LANG_COLORS=['#e8c480','#73dfb5','#a1d8df','#a9bce9','#ffcd87','#b4cc9d','#8faca0']
INK='#f8f6ed'
MUTED='#c1d0c4'

def request(url,token, payload=None):
    body=None if payload is None else json.dumps(payload).encode()
    req=Request(url,data=body,headers={
        'Authorization': 'Bearer '+token,
        'Accept': 'application/vnd.github+json',
        'Content-Type': 'application/json',
        'User-Agent': 'Beyond-Boundaries-Profile',
    })
    with urlopen(req,timeout=45) as response:
        return json.load(response)

def fetch():
    owner=os.environ['PROFILE_OWNER']
    token=os.environ['GH_TOKEN']
    now=datetime.now(timezone.utc)
    result=request('https://api.github.com/graphql',token,{
        'query':CALENDAR_QUERY,
        'variables':{'login':owner,'from':(now-timedelta(days=364)).isoformat(),'to':now.isoformat()}
    })
    if result.get('errors') or not result.get('data',{}).get('user'):
        raise RuntimeError('GitHub contribution query did not return user activity')
    user=result['data']['user']
    repos=[]
    page=1
    while True:
        batch=request(f'https://api.github.com/users/{quote(owner,safe="")}/repos?type=owner&per_page=100&page={page}',token)
        if not isinstance(batch,list):
            raise RuntimeError('GitHub public repositories response is invalid')
        repos.extend(r for r in batch if not r['fork'] and not r['private'])
        if len(batch)<100:
            break
        page+=1
    langs=Counter()
    for repo in repos:
        name=quote(repo['name'],safe='')
        data=request(f'https://api.github.com/repos/{quote(owner,safe="")}/{name}/languages',token)
        if not isinstance(data,dict) or any(not isinstance(v,int) for v in data.values()):
            raise RuntimeError('GitHub language response is invalid')
        langs.update(data)
    calendar=user['contributionsCollection']['contributionCalendar']
    return {
        'repos':len(repos),'followers':user['followers']['totalCount'],'stars':sum(r['stargazers_count'] for r in repos),
        'contributions':calendar['totalContributions'],'weeks':calendar['weeks'],
        'languages':dict(langs),'refreshed':now.date().isoformat(),
    }

def text(x,y,value,size=14,color=INK,weight=400,anchor='start'):
    return f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial,sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>'

def start(w,h,title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img">',f'<title>{escape(title)}</title>',
    """<defs>
    <linearGradient id="base" x2="1" y2="1"><stop stop-color="#090f12"/><stop offset=".54" stop-color="#132320"/><stop offset="1" stop-color="#0b2729"/></linearGradient>
    <radialGradient id="violet"><stop stop-color="#b08b4e" stop-opacity=".6"/><stop offset="1" stop-color="#b08b4e" stop-opacity="0"/></radialGradient>
    <radialGradient id="cyan"><stop stop-color="#2ace95" stop-opacity=".38"/><stop offset="1" stop-color="#2ace95" stop-opacity="0"/></radialGradient>
    <linearGradient id="glass" x1="0" y1="0" x2=".85" y2="1"><stop stop-color="#f5e9c7" stop-opacity=".20"/><stop offset=".48" stop-color="#c8dcb4" stop-opacity=".07"/><stop offset="1" stop-color="#d5fff0" stop-opacity=".035"/></linearGradient>
    <linearGradient id="edge" x2="1" y2="1"><stop stop-color="#e9d4a4" stop-opacity=".7"/><stop offset=".5" stop-color="#e8c480" stop-opacity=".19"/><stop offset="1" stop-color="#a1f5cd" stop-opacity=".5"/></linearGradient>
    <linearGradient id="bar" x1="0" y1="1" x2="0" y2="0"><stop stop-color="#e8c480"/><stop offset="1" stop-color="#83e9b5"/></linearGradient>
    </defs>""",
    f'<defs><clipPath id="panelclip"><rect width="{w}" height="{h}" rx="30"/></clipPath></defs><g clip-path="url(#panelclip)"><rect width="{w}" height="{h}" rx="30" fill="url(#base)"/>',
    f'<ellipse cx="{w*.2}" cy="{h*.1}" rx="{w*.55}" ry="{h*.9}" fill="url(#violet)"/>',
    f'<ellipse cx="{w*.93}" cy="{h*.94}" rx="{w*.47}" ry="{h*.85}" fill="url(#cyan)"/>',
    f'<rect x=".8" y=".8" width="{w-1.6}" height="{h-1.6}" rx="29" fill="none" stroke="url(#edge)" stroke-width="1.5"/>']

def finish(s):
    return '\n'.join(s+['</g></svg>'])+'\n'

def stat_card(data=None):
    s=start(1200,318,'GitHub statistics and activity calendar')
    for i,(key,label) in enumerate([('repos','PUBLIC REPOS'),('followers','FOLLOWERS'),('stars','TOTAL STARS'),('contributions','CONTRIBUTIONS / YEAR')]):
        x=25+i*288
        s.append(f'<rect x="{x}" y="17" width="271" height="87" rx="12" fill="url(#glass)" stroke="url(#edge)"/>')
        s.append(text(x+15,43,label,13,MUTED,700))
        s.append(text(x+14,85,f"{data[key]:,}" if data is not None else '—',36,'#e6d09a',700))
    s.append(text(28,140,'Contribution calendar · trailing year',17,INK,700))
    if data is not None:
        weeks=data['weeks'][-54:]
        for col,week in enumerate(weeks):
            for day in week['contributionDays']:
                date=datetime.fromisoformat(day['date'])
                row=(date.weekday()+1)%7
                c=day['contributionCount']
                level=0 if c==0 else 1 if c<=2 else 2 if c<=5 else 3 if c<=9 else 4
                x=28+col*21.1; y=155+row*17
                s.append(f'<rect x="{x:.1f}" y="{y}" width="17.5" height="14" rx="2" fill="{PALETTE[level]}"><title>{escape(day["date"])}: {c} contributions</title></rect>')
        note=f'Updated {data["refreshed"]} UTC · GitHub-reported metrics · original public repositories'
    else:
        # Empty outlined grid is a placeholder, not a claim of zero contributions.
        for c in range(53):
            for r in range(7):
                s.append(f'<rect x="{28+c*21.1:.1f}" y="{155+r*17}" width="17.5" height="14" rx="2" fill="none" stroke="#4b665b"/>')
        s.append(f'<rect x="438" y="194" width="324" height="42" rx="8" fill="#203c31" stroke="#789b72"/>')
        s.append(text(600,220,'Awaiting first refresh',17,'#e7e0c6',700,'middle'))
        note='Run the GitHub Actions workflow to load your real statistics.'
    s.append(text(28,298,note,12,MUTED))
    return finish(s)

def graph_card(data=None):
    s=start(1200,284,'Weekly contribution graph and repository languages')
    s.append(f'<rect x="20" y="17" width="567" height="248" rx="13" fill="url(#glass)" stroke="url(#edge)"/>')
    s.append(f'<rect x="613" y="17" width="567" height="248" rx="13" fill="url(#glass)" stroke="url(#edge)"/>')
    s.append(text(40,45,'Weekly contribution activity',19,INK,700))
    s.append(text(633,45,'Top repository languages',19,INK,700))
    if data is not None and data['weeks']:
        weeks=data['weeks'][-12:]
        counts=[sum(day['contributionCount'] for day in w['contributionDays']) for w in weeks]
        y_top=67;y_base=202
        step=max(1,math.ceil(max(counts)/4))
        maxval=step*4
        for tick in range(5):
            y=y_base-tick*(y_base-y_top)/4
            s.append(f'<line x1="72" x2="565" y1="{y}" y2="{y}" stroke="#4e6f61" stroke-opacity=".6"/>')
            s.append(text(62,y+4,tick*step,11,MUTED,400,'end'))
        for i,(week,c) in enumerate(zip(weeks,counts)):
            bx=81+i*39.8
            h=c/maxval*(y_base-y_top)
            s.append(f'<rect x="{bx:.1f}" y="{y_base-h:.1f}" width="27" height="{h:.1f}" rx="3" fill="url(#bar)"><title>{escape(week["contributionDays"][0]["date"])}: {c} contributions</title></rect>')
        first=weeks[0]['contributionDays'][0]['date'][5:]
        last=weeks[-1]['contributionDays'][-1]['date'][5:]
        s.append(text(81,226,first,11,MUTED))
        s.append(text(555,226,last,11,MUTED,400,'end'))
        s.append(text(40,247,'Last 12 weeks · latest week may be partial',12,MUTED))
    else:
        for y in [82,115,148,181,214]:
            s.append(f'<line x1="40" x2="567" y1="{y}" y2="{y}" stroke="#4e6f61" stroke-opacity=".55"/>')
        s.append(text(303,146,'Awaiting activity data',17,MUTED,700,'middle'))
    if data is not None and sum(data['languages'].values())>0:
        ordered=sorted(data['languages'].items(),key=lambda a:(-a[1],a[0]))
        total=sum(v for _,v in ordered)
        shown=ordered[:5]
        other=sum(v for _,v in ordered[5:])
        if other:
            shown.append(('Other',other))
        x=634
        for i,(label,n) in enumerate(shown):
            w=n/total*524
            s.append(f'<rect x="{x:.2f}" y="66" width="{w:.2f}" height="18" fill="{LANG_COLORS[i]}"><title>{escape(label)}: {n/total:.1%}</title></rect>')
            x+=w
        for i,(label,n) in enumerate(shown):
            col=i%2; row=i//2
            tx=634+col*264;ty=112+row*35
            s.append(f'<circle cx="{tx+6}" cy="{ty-5}" r="5" fill="{LANG_COLORS[i]}"/>')
            s.append(text(tx+17,ty,label[:22],14,INK,700))
            s.append(text(tx+236,ty,f'{n/total:.1%}',14,MUTED,400,'end'))
        s.append(text(634,247,'Share of detected language bytes · original public repos',12,MUTED))
    else:
        s.append(f'<rect x="634" y="66" width="524" height="18" rx="3" fill="none" stroke="#91ac92" stroke-dasharray="4 6"/>')
        s.append(text(896,146,'No language data' if data is not None else 'Awaiting language data',17,MUTED,700,'middle'))
    return finish(s)

def trophy_card(data=None):
    s=start(1200,205,'GitHub milestone trophies calculated from your activity; custom, not official awards')
    s.append("""<defs>
      <linearGradient id="goldMetal" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff4b9"/><stop offset=".29" stop-color="#f4c66f"/><stop offset=".54" stop-color="#b27627"/><stop offset=".76" stop-color="#facd73"/><stop offset="1" stop-color="#fff1b7"/></linearGradient>
      <linearGradient id="silverMetal" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#f7f9ff"/><stop offset=".35" stop-color="#b6c5e4"/><stop offset=".58" stop-color="#657794"/><stop offset="1" stop-color="#dae9ff"/></linearGradient>
      <linearGradient id="bronzeMetal" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffe1c4"/><stop offset=".31" stop-color="#d8a47d"/><stop offset=".63" stop-color="#9b593d"/><stop offset="1" stop-color="#ebbf97"/></linearGradient>
      <linearGradient id="lockedMetal" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ced9c8"/><stop offset=".4" stop-color="#81948b"/><stop offset=".72" stop-color="#41524f"/><stop offset="1" stop-color="#b2c5b4"/></linearGradient>
      <linearGradient id="pedestal" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#4c6255"/><stop offset=".6" stop-color="#162d25"/><stop offset="1" stop-color="#3c5d50"/></linearGradient>
    </defs>""")
    milestones=[
      ('REPOSITORY BUILDER','repos',[1,5,10],'repos'),
      ('CONTRIBUTOR','contributions',[10,100,500],'contributions / year'),
      ('STAR COLLECTOR','stars',[1,10,50],'stars'),
      ('COMMUNITY','followers',[1,10,50],'followers')
    ]
    colors={'GOLD':'#ffda96','SILVER':'#c6ddf9','BRONZE':'#eead84','LOCKED':'#b7c8bf','PENDING':'#b7c8bf'}
    metal={'GOLD':'goldMetal','SILVER':'silverMetal','BRONZE':'bronzeMetal','LOCKED':'lockedMetal','PENDING':'lockedMetal'}
    for i,(label,key,limits,unit) in enumerate(milestones):
        val=data[key] if data is not None else None
        level=sum(val>=limit for limit in limits) if val is not None else 0
        rank=('LOCKED','BRONZE','SILVER','GOLD')[level] if data is not None else 'PENDING'
        color=colors[rank]; grad=metal[rank];x=18+i*293;cx=x+141
        s.append(f'<rect x="{x}" y="14" width="282" height="176" rx="24" fill="url(#glass)" stroke="url(#edge)"/>')
        # sculpted 3D cup, specular edge highlight, side facets, shadow and pedestal
        s.append(f'<g transform="translate({cx} 64)"><circle r="41" fill="{color}" opacity=".13"/><circle r="39" fill="none" stroke="{color}" stroke-opacity=".27"/><ellipse cx="0" cy="44" rx="35" ry="7" fill="#050c0b" opacity=".45"/>')
        s.append(f'<path d="M-16-23H-31V-13Q-32 4-15 10M16-23H31V-13Q32 4 15 10" fill="none" stroke="url(#{grad})" stroke-width="5" stroke-linejoin="round"/>')
        s.append(f'<path d="M-21-26L21-26L17-1Q15 16 0 23Q-15 16-17-1Z" fill="url(#{grad})" stroke="{color}" stroke-opacity=".8" stroke-width="1.3"/><path d="M-18-21L-14-3Q-12 10-3 17L-5-17Z" fill="#fffaf2" opacity=".27"/><path d="M9-23H19L15 0Q11 14 0 21L6 8Z" fill="#10241e" opacity=".20"/><ellipse cy="-26" rx="21" ry="4" fill="url(#{grad})" stroke="{color}" stroke-opacity=".7"/>')
        s.append(f'<path d="M-4 19H4V34H-4Z" fill="url(#{grad})"/><path d="M-17 33H17L24 41H-24Z" fill="url(#{grad})" stroke="{color}" stroke-opacity=".65"/><path d="M-24 41H24V47H-24Z" fill="url(#pedestal)"/><path d="M0-13L4-5L13-4L6 2L8 11L0 6L-8 11L-6 2L-13-4L-4-5Z" fill="#13261f" opacity=".40"/></g>')
        s.append(text(cx,126,label,15,INK,700,'middle'))
        status=rank if val is not None else 'AWAITING SYNC'
        s.append(text(cx,148,status,13,color,700,'middle'))
        detail=f'{limits[level-1]:,}+ {unit}' if level else f'{limits[0]:,}+ {unit} to unlock'
        s.append(text(cx,171,detail,12,MUTED,400,'middle'))
    return finish(s)

def build(data=None, directory=ASSETS):
    # Validate all outputs before writing any files.
    outputs={'activity.svg':stat_card(data),'graphs.svg':graph_card(data),'github-trophies.svg':trophy_card(data)}
    for value in outputs.values():
        ET.fromstring(value)
    for name,value in outputs.items():
        (directory/name).write_text(value,encoding='utf-8')

if __name__=='__main__':
    build(fetch())
    print('Updated GitHub statistics, graphs and milestone trophies.')
