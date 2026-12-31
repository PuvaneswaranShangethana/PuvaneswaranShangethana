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
PALETTE=['#243550','#2d526e','#3586a0','#50becb','#99eee1']
LANG_COLORS=['#71dce9','#aa9af6','#7fe2bc','#8abaff','#f6c67e','#e3a3da','#7e91b4']
INK='#eff5ff'
MUTED='#a9b9d1'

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
    '<defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="#0d192c"/><stop offset="1" stop-color="#1b2542"/></linearGradient></defs>',
    f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="20" fill="url(#g)" stroke="#3c5579" stroke-width="1.5"/>']

def finish(s):
    return '\n'.join(s+['</svg>'])+'\n'

def stat_card(data=None):
    s=start(1200,318,'GitHub statistics and activity calendar')
    for i,(key,label) in enumerate([('repos','PUBLIC REPOS'),('followers','FOLLOWERS'),('stars','TOTAL STARS'),('contributions','CONTRIBUTIONS / YEAR')]):
        x=25+i*288
        s.append(f'<rect x="{x}" y="17" width="271" height="87" rx="12" fill="#152740" stroke="#344e6c"/>')
        s.append(text(x+15,43,label,13,MUTED,700))
        s.append(text(x+14,85,f"{data[key]:,}" if data is not None else '—',36,'#85e4f0',700))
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
                s.append(f'<rect x="{28+c*21.1:.1f}" y="{155+r*17}" width="17.5" height="14" rx="2" fill="none" stroke="#30435e"/>')
        s.append(f'<rect x="438" y="194" width="324" height="42" rx="8" fill="#14263e" stroke="#4b6588"/>')
        s.append(text(600,220,'Awaiting first refresh',17,'#bad3e7',700,'middle'))
        note='Run the GitHub Actions workflow to load your real statistics.'
    s.append(text(28,298,note,12,MUTED))
    return finish(s)

def graph_card(data=None):
    s=start(1200,284,'Weekly contribution graph and repository languages')
    s.append(f'<rect x="20" y="17" width="567" height="248" rx="13" fill="#122238" stroke="#354e70"/>')
    s.append(f'<rect x="613" y="17" width="567" height="248" rx="13" fill="#122238" stroke="#354e70"/>')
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
            s.append(f'<line x1="72" x2="565" y1="{y}" y2="{y}" stroke="#35506b" stroke-opacity=".6"/>')
            s.append(text(62,y+4,tick*step,11,MUTED,400,'end'))
        for i,(week,c) in enumerate(zip(weeks,counts)):
            bx=81+i*39.8
            h=c/maxval*(y_base-y_top)
            s.append(f'<rect x="{bx:.1f}" y="{y_base-h:.1f}" width="27" height="{h:.1f}" rx="3" fill="#73dce7"><title>{escape(week["contributionDays"][0]["date"])}: {c} contributions</title></rect>')
        first=weeks[0]['contributionDays'][0]['date'][5:]
        last=weeks[-1]['contributionDays'][-1]['date'][5:]
        s.append(text(81,226,first,11,MUTED))
        s.append(text(555,226,last,11,MUTED,400,'end'))
        s.append(text(40,247,'Last 12 weeks · latest week may be partial',12,MUTED))
    else:
        for y in [82,115,148,181,214]:
            s.append(f'<line x1="40" x2="567" y1="{y}" y2="{y}" stroke="#35506b" stroke-opacity=".55"/>')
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
        s.append(f'<rect x="634" y="66" width="524" height="18" rx="3" fill="none" stroke="#526788" stroke-dasharray="4 6"/>')
        s.append(text(896,146,'No language data' if data is not None else 'Awaiting language data',17,MUTED,700,'middle'))
    return finish(s)

def trophy_card(data=None):
    s=start(1200,166,'Custom GitHub milestone trophies; not official GitHub achievements')
    milestones=[('First repo','repos',1),('10+ stars','stars',10),('100+ contributions','contributions',100),('10+ followers','followers',10)]
    for i,(title,key,target) in enumerate(milestones):
        x=23+i*293;cx=x+135
        earned=data is not None and data[key]>=target
        color='#f1c57f' if earned else '#8698b6'
        status='EARNED' if earned else 'NOT YET' if data is not None else 'PENDING'
        s.append(f'<rect x="{x}" y="13" width="270" height="116" rx="12" fill="#15243a" stroke="#344d6d"/>')
        s.append(f'<path d="M{cx-14} 21h28v17q0 14-14 17-14-3-14-17z" fill="{color}"/><path d="M{cx-14} 25h-9v6q0 12 13 12m24-18h9v6q0 12-13 12m-10 12v8m-9 0h18" fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round"/>')
        s.append(text(cx,86,title,16,INK,700,'middle'))
        s.append(text(cx,108,status,11,color,700,'middle'))
    s.append(text(600,150,'Personal GitHub milestones · contributions measured over the trailing year',12,MUTED,400,'middle'))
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
    print('Updated GitHub statistics, graphs and custom milestones.')
