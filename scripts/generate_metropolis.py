"""Data-driven isometric contribution city. Standard-library only."""
import calendar
import json
import os
from datetime import date, timedelta
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount } }
      }
    }
  }
}
"""

def fetch():
    request = Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {
            "login": os.environ["GITHUB_REPOSITORY_OWNER"]}}).encode(),
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Content-Type": "application/json",
                 "User-Agent": "profile-contribution-city"},
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("GitHub GraphQL reported an error: " + str(result["errors"]))
    return result["data"]["user"]["contributionsCollection"]["contributionCalendar"]

import argparse
import math
from collections import defaultdict

W,H=1100,466
DURATION=16.0
MAX_TOWERS=14

def num(v): return f'{v:.2f}'
def pts(p): return ' '.join(f'{x:.2f},{y:.2f}' for x,y in p)
def poly(p,fill,stroke='none',sw=.8,extra=''):
    return f'<polygon points="{pts(p)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>'
def path(d,stroke,sw=1,fill='none',extra=''):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>'
def circle(x,y,r,fill,extra=''):
    return f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="{fill}" {extra}/>'
def anim(attr,values,keys,dur=DURATION,kind=None):
    if len(values)!=len(keys) or any(k2<=k1 for k1,k2 in zip(keys,keys[1:])):
        raise ValueError(f'Invalid animation keyframes: {attr} {keys}')
    tag='animateTransform' if kind else 'animate'
    opt=f' type="{kind}"' if kind else ''
    return f'<{tag} attributeName="{attr}" values="{";".join(map(str,values))}" keyTimes="{";".join(f"{x/dur:.6f}" for x in keys)}" dur="{dur:g}s" repeatCount="indefinite"{opt}/>'
def opacity_window(begin,peak,end):
    return anim('opacity',[0,0,1,0,0],[0,begin,peak,end,DURATION])
def smooth(v):
    v=max(0,min(1,v));return v*v*(3-2*v)

def from_flat_days(raw):
    weeks=defaultdict(list)
    for d in sorted(raw,key=lambda x:x['date']):
        day=date.fromisoformat(d['date'])
        wd=(day.weekday()+1)%7
        weeks[day-timedelta(days=wd)].append(dict(d,weekday=wd))
    return {'totalContributions':sum(d['contributionCount'] for d in raw),
            'weeks':[{'contributionDays':days} for _,days in sorted(weeks.items())]}

def normalize(data):
    weeks=data['weeks']
    if not 1<=len(weeks)<=54:raise ValueError('Unexpected number of GitHub calendar weeks')
    seen=set(); normalized=[];active_days=0;total=0
    for i,w in enumerate(weeks):
        raw=w['contributionDays']
        if not raw:continue
        days=[]
        for d in raw:
            dt=date.fromisoformat(d['date']);weekday=d['weekday'];c=d['contributionCount']
            if type(c) is not int or c<0 or weekday!=(dt.weekday()+1)%7 or dt in seen:
                raise ValueError('Invalid GitHub contribution day')
            seen.add(dt);active_days+=bool(c);total+=c
            days.append(dict(d,dt=dt))
        start=min(d['dt']-timedelta(days=d['weekday']) for d in days)
        if any(d['dt']-timedelta(days=d['weekday'])!=start for d in days):raise ValueError('Mixed week dates')
        normalized.append(dict(index=i,start=start,days=days,count=sum(d['contributionCount'] for d in days)))
    if not normalized:raise ValueError('No calendar dates returned')
    if total!=data['totalContributions']:
        raise ValueError('GitHub calendar total does not match sum of daily contributions')
    return normalized,total,active_days

def tower_layout(towers,peak):
    # Staggered, back-to-front districts; only active weeks occupy towers.
    n=len(towers)
    if not n:return []
    cols=(n+1)//2 if n>6 else n
    rows=2 if n>6 else 1
    spacing=min(165,890/max(cols,1))
    size=min(62,spacing*.31)
    out=[]
    for j,w in enumerate(towers):
        row,col=divmod(j,cols)
        amount=min(cols,n-row*cols)
        x=550+(col-(amount-1)/2)*spacing+(row-.5)*spacing*.46 if rows==2 else 550+(col-(amount-1)/2)*spacing
        y=(218+row*70 if rows==2 else 275)-col*3.5
        h=math.sqrt(w['count']/max(1,peak))
        out.append(dict(w,x=x,y=y,h=h,size=size,row=row))
    # A single square-root height scale keeps low-activity weeks legible while
    # ensuring every count label stays below the header on any district row.
    scale=min(146,min((b['y']-113)/max(b['h'],.001) for b in out))
    for b in out:b['h']=max(4,b['h']*scale)
    return out

def palette(dark):
    if dark:return dict(bg='#07121f',bg2='#0e2440',panel='#10243c',border='#2c4a6c',ink='#e8f4ff',muted='#93b0cc',accent='#75dcff',grid='#264766',grid2='#16324d',tile='#142941',tileedge='#335b7e',roof='#83d7ff',roofedge='#c1efff',front='#1a508a',side='#143763',win='#9ee9ff',heat=['#162a42','#215582','#3087c9','#4ac8f7','#a6edff'])
    return dict(bg='#f2f8ff',bg2='#dceafd',panel='#e7f0fb',border='#b3cee9',ink='#183554',muted='#4f6b8b',accent='#1559b6',grid='#a7c7e6',grid2='#c6dbef',tile='#dcebf8',tileedge='#88add3',roof='#a7ddff',roofedge='#eaf7ff',front='#347bbb',side='#205492',win='#d8f7ff',heat=['#d6e4f2','#b5d5f4','#72b1eb','#3276d0','#174a91'])

def build_tower(b,p,peak):
    n,h,s=b['count'],b['h'],b['size']
    # Rectangular isometric base (local coordinates), with chamfered corner.
    a=(-s*.61,-s*.13);bb=(s*.25,-s*.29);c=(s*.70,-s*.05);d=(-s*.12,s*.14)
    upper=[(x,y-h) for x,y in (a,bb,c,d)]
    A,B,C,E=upper
    parts=[poly([a,bb,c,d],p['tile'],p['tileedge']),
           poly([A,E,d,a],p['side'],p['border']),
           poly([E,C,c,d],'url(#front)',p['border']),
           poly([B,C,c,bb],p['front'],p['border']),
           poly(upper,'url(#roof)',p['roofedge'],1.1)]
    # Roof bevels, lit corners and solar fins give every building architecture,
    # while its unmodified main height conveys the real count.
    parts.append(path(f'M{num(A[0])} {num(A[1]+1)} L{num(E[0])} {num(E[1]+1)} L{num(C[0])} {num(C[1]+1)}',p['roofedge'],1.35,extra='opacity=".85"'))
    parts.append(path(f'M{num(E[0])} {num(E[1]+3)} L{num(d[0])} {num(d[1]-1)}',p['roofedge'],.7,extra='opacity=".5"'))
    if n<max(8,peak*.64):
        for k in range(3):
            u=-s*.32+k*s*.16
            panel=[(u,-h-s*.13),(u+s*.11,-h-s*.15),(u+s*.19,-h-s*.09),(u+s*.08,-h-s*.07)]
            parts.append(poly(panel,p['side'],p['front'],.5))
        parts.append(circle(s*.34,-h-s*.08,1.5,p['accent']))
    # Thin architectural bands and luminous window rows. Height tracks real total.
    floors=max(1,int(h/10))
    for k in range(1,floors+1):
        z=min(h-3,k*9)
        if z<=0:continue
        parts.append(path(f'M{num(d[0]+1)} {num(d[1]-z)} L{num(c[0]-1)} {num(c[1]-z)}',p['roofedge'],.45,extra='opacity=".35"'))
        for j in range(4):
            u=(j+.45)/4.5;x=d[0]+(c[0]-d[0])*u;y=d[1]+(c[1]-d[1])*u-z+3
            parts.append(path(f'M{num(x)} {num(y)} l{num(s*.08)} {num(-s*.018)}',p['win'],1.3,extra=f'opacity="{.72 if (j+k+b["index"])%3 else .32}" stroke-linecap="round"'))
    # Rooftop structure uses the actual weekly tier, not invented height.
    if n>=max(8,peak*.64) and h>20:
        r=[(-s*.28,-s*.12-h),(s*.07,-s*.20-h),(s*.27,-s*.10-h),(-s*.08,-s*.02-h)]
        roof=[(x,y-6) for x,y in r]
        parts.extend([poly([r[0],r[3],roof[3],roof[0]],p['side'],p['border']),
                      poly([r[3],r[2],roof[2],roof[3]],p['front'],p['border']),
                      poly(roof,p['roof'],'#a3e4ff')])
        parts.append(path(f'M0 {num(-h-7)} V{num(-h-17)}',p['accent'],1.1))
        parts.append(circle(0,-h-17,1.7,p['accent']))
    # Count plaque on each tower, visible above its roof.
    label_y=-h-29 if n>=max(8,peak*.64) else -h-s*.28-8
    parts.append(f'<text x="0" y="{num(label_y)}" dominant-baseline="middle" fill="{p["accent"]}" text-anchor="middle" font-family="Arial" font-size="12" font-weight="700">{n}</text>')
    return ''.join(parts)

def base_platform(b,p):
    x,y,s=b['x'],b['y'],b['size']
    a=(x-s*.92,y-s*.20);bb=(x+s*.38,y-s*.46);c=(x+s*1.06,y-s*.02);d=(x-s*.22,y+s*.25)
    bottom=[(u,v+5) for u,v in (a,bb,c,d)]
    return poly([a,d,bottom[3],bottom[0]],p['side'],p['border'])+poly([d,c,bottom[2],bottom[3]],p['front'],p['border'])+poly([a,bb,c,d],p['tile'],p['tileedge'],1.1)

def route_schedule(towers):
    # Two independently moving drones take one district each and visit every displayed tower.
    return [row for n in [0,1] if (row:=[b for b in towers if b['row']==n])]

def create_drone(route,p,offset):
    # Timeline begins after construction. The two drones land above roofs at different times.
    n=len(route)
    start=3.2+offset;finish=14.8-offset*.3
    slot=(finish-start)/n
    key=[0,start-.45,start]; first=route[0]
    initial=(first['x']-25,first['y']-first['h']-17)
    positions=[initial,initial,initial]
    attacks=[]
    for i,b in enumerate(route):
        t=start+i*slot
        px,py=b['x']+6,b['y']-b['h']-15
        before=t+slot*.48;after=t+slot*.83
        prev=positions[-1]
        # A mid-route raised arc gives flight rather than rigid straight tweening.
        key.extend([t+slot*.24,before,after])
        positions.extend([((prev[0]+px)/2,min(prev[1],py)-12),(px,py),(px,py)])
        attacks.append((b,before,after))
    last=positions[-1];key.extend([finish,15.5,16.0]);positions.extend([(last[0]+18,last[1]-14),(last[0]+18,last[1]-14),initial])
    v=[' '.join(map(num,xy)) for xy in positions]
    startfade=start-.45
    ship=f'<g class="motion" opacity="0" transform="translate({v[0]})">{anim("transform",v,key,kind="translate")}{anim("opacity",[0,0,1,1,0,0],[0,startfade,start,finish,15.5,16])}'
    ship+='<ellipse cx="0" cy="1" rx="15" ry="10" fill="url(#aura)" opacity=".5"/>'
    ship+='<path d="M-13 0 -7 -4 -2 -4 0 -7 2 -4 7 -4 13 0 7 3 -7 3Z" fill="#12365f" stroke="#91e5ff" stroke-width="1.15" stroke-linejoin="round"/><path d="M-7 -1 0 -5 7 -1 0 1Z" fill="#a8e9ff"/><path d="M-11 2 -8 4 M11 2 8 4" stroke="#55d5ff" stroke-width="1.7" stroke-linecap="round"/>'
    ship+='<circle cx="-8" cy="4" r="2.6" fill="#5ddfff"><animate attributeName="opacity" values=".35;1;.35" dur=".5s" repeatCount="indefinite"/></circle><circle cx="8" cy="4" r="2.6" fill="#5ddfff"><animate attributeName="opacity" values="1;.35;1" dur=".5s" repeatCount="indefinite"/></circle></g>'
    return ship,attacks

def scan_effect(b,start,end,p):
    x,y,h=b['x'],b['y'],b['h'];n=b['count']
    mid=start+(end-start)*.35
    # Actual contribution intensity affects the size of the ring and beam.
    strength=1 if n<4 else 2 if n<10 else 3
    radius=[0,18,26,43][strength]
    out=[f'<g class="motion" transform="translate({num(x+6)} {num(y-h-2)})" opacity="0">{opacity_window(start,mid,end)}',
         f'<path d="M-1 -15 L{-radius*.36} 1 {radius*.36} 1 1 -15Z" fill="#44caff" opacity=".35"/>',
         circle(0,0,radius,'url(#aura)'),
         f'<ellipse rx="3" ry="2" fill="none" stroke="#7fe6ff" stroke-width="1.4">{anim("rx",[3,3,radius,radius],[0,start,end,DURATION])}{anim("ry",[2,2,radius*.41,radius*.41],[0,start,end,DURATION])}</ellipse>']
    if strength==3:
        for j in range(6):
            a=j*math.tau/6;dx=math.cos(a)*radius;dy=math.sin(a)*radius*.5
            out.append(path(f'M{num(dx*.38)} {num(dy*.38)} L{num(dx)} {num(dy)}','#d9faff',1.1))
    if strength>=2:
        out.append(f'<ellipse rx="4" ry="2" fill="none" stroke="#b8f3ff" stroke-width="1.1" opacity=".85">{anim("rx",[4,4,radius*.7,radius*.7],[0,start,end,DURATION])}{anim("ry",[2,2,radius*.29,radius*.29],[0,start,end,DURATION])}</ellipse>')
    out.append('</g>')
    return ''.join(out)

def render(data,dark=True,snapshot=False):
    weeks,total,active_days=normalize(data);p=palette(dark)
    active=[w for w in weeks if w['count']]
    peak=max((w['count'] for w in active),default=0)
    towers=tower_layout(active[-MAX_TOWERS:],peak)
    count_msg=f'{len(active)} active weeks · {"all active weeks shown" if len(active)<=MAX_TOWERS else "14 most recent active weeks shown"}'
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="title desc">',
         '<title id="title">Contribution city</title><desc id="desc">Each building represents an active GitHub week. Its height uses a square-root scale of contribution counts. Two drones visit the towers and illuminate the matching actual dates on the yearly calendar.</desc>',
         f'<defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="{p["bg"]}"/><stop offset="1" stop-color="{p["bg2"]}"/></linearGradient><linearGradient id="front" x2="0" y2="1"><stop stop-color="{p["front"]}"/><stop offset="1" stop-color="{p["side"]}"/></linearGradient><linearGradient id="roof"><stop stop-color="{p["roofedge"]}"/><stop offset="1" stop-color="{p["roof"]}"/></linearGradient><radialGradient id="aura"><stop stop-color="#dcf9ff" stop-opacity=".76"/><stop offset=".32" stop-color="#55caff" stop-opacity=".46"/><stop offset="1" stop-color="#2b8dff" stop-opacity="0"/></radialGradient><linearGradient id="divider"><stop stop-color="{p["grid"]}" stop-opacity="0"/><stop offset=".5" stop-color="{p["tileedge"]}"/><stop offset="1" stop-color="{p["grid"]}" stop-opacity="0"/></linearGradient><style>.still{{display:none}}@media(prefers-reduced-motion:reduce){{.motion{{display:none}}.still{{display:inline}}}}</style></defs>',
         f'<rect x="1" y="1" width="1098" height="464" rx="17" fill="url(#bg)" stroke="{p["border"]}"/>',
         f'<g font-family="Arial,sans-serif"><text x="26" y="34" font-size="24" font-weight="700" fill="{p["ink"]}">Contribution city</text><text x="27" y="54" font-size="11" fill="{p["muted"]}">{count_msg}</text>']
    for x,v,lab in [(786,total,'Contributions'),(932,active_days,'Active days'),(1073,peak,'Peak week')]:
        out.append(f'<text x="{x}" y="34" fill="{p["accent"]}" font-size="23" font-weight="700" text-anchor="end">{v:,}</text><text x="{x}" y="53" fill="{p["muted"]}" font-size="11" text-anchor="end">{lab}</text>')
    out.append('</g><rect x="26" y="66" width="1048" height="1" fill="url(#divider)"/>')
    # Subtle topographic city field: grid lines are decoration, not measured data.
    for j in range(17):
        x=72+j*62
        out.append(path(f'M{x} 305 l146 -133',p['grid2'],.7,extra='opacity=".57"'))
    for j in range(10):
        y=194+j*13
        out.append(path(f'M42 {y} l1016 -36',p['grid2'],.65,extra='opacity=".65"'))
    # A city avenue with traveling road lights, separate from the true skyline data.
    if towers:
        xmin=min(b['x'] for b in towers)-65;xmax=max(b['x'] for b in towers)+65
        xmin=max(45,xmin);xmax=min(1055,xmax)
        for y in [244,319]:
            out.append(path(f'M{num(xmin)} {y} H{num(xmax)}',p['tileedge'],9,extra='opacity=".23" stroke-linecap="round"'))
            out.append(path(f'M{num(xmin)} {y} H{num(xmax)}',p['grid'],5,extra='stroke-linecap="round"'))
            out.append(path(f'M{num(xmin)} {y} H{num(xmax)}',p['roofedge'],.7,extra='stroke-dasharray="6 8" opacity=".52"'))
        # Small road transports visibly move in opposite directions, no fake metric.
        for y,reverse in [(244,False),(319,True)]:
            a,b=(xmax,xmin) if reverse else (xmin,xmax)
            out.append(f'<g class="motion" transform="translate({num(a)} {y})" opacity="0">{anim("transform",[f"{num(a)} {y}",f"{num(a)} {y}",f"{num(b)} {y}",f"{num(b)} {y}"],[0,2,14.5,16],kind="translate")}{anim("opacity",[0,0,1,1,0,0],[0,2,2.35,14.1,14.6,16])}<rect x="-9" y="-3" width="18" height="6" rx="2" fill="{p["front"]}" stroke="{p["roofedge"]}" stroke-width=".9"/><rect x="-4" y="-2.1" width="8" height="4.2" rx="1" fill="{p["accent"]}"/><path d="M-10 -1h-2 M10 -1h2" stroke="{p["roofedge"]}" stroke-width="1.6"/></g>')
        # The bases, buildings, labels are explicitly chronological within each row.
        for b in sorted(towers,key=lambda z:z['y']):
            out.append(base_platform(b,p))
            content=build_tower(b,p,peak)
            delay=.25+(b['index']%7)*.19
            out.append(f'<g transform="translate({num(b["x"])} {num(b["y"])})"><g class="motion">{anim("transform",["1 .04","1 .04","1 1","1 1","1 .04"],[0,delay,delay+1.35,15.45,16],kind="scale")}{content}</g><g class="still">{content}</g></g>')
            out.append(f'<text x="{num(b["x"])}" y="{num(b["y"]+b["size"]*.26+10)}" fill="{p["muted"]}" text-anchor="middle" font-family="Arial" font-size="10">{b["start"].strftime("%b %d")}</text>')
        attacks=[]
        drones=[]
        for i,route in enumerate(route_schedule(towers)):
            ship,visits=create_drone(route,p,i*.28);drones.append(ship);attacks.extend(visits)
        for b,start,end in attacks:
            out.append(scan_effect(b,start,end,p))
            x,y,h,s=b['x'],b['y'],b['h'],b['size']
            out.append(f'<g class="motion" opacity="0">{opacity_window(start,start+(end-start)*.35,end)}')
            out.append(path(f'M{num(x-s*.12)} {num(y+s*.14-h)} V{num(y+s*.14)} L{num(x+s*.7)} {num(y-s*.05)}', '#6ee5ff', 2.0,extra='stroke-linecap="round"'))
            out.append('</g>')
        out.extend(drones)
    else:
        attacks=[]
        out.append(f'<text x="550" y="200" fill="{p["muted"]}" text-anchor="middle" font-family="Arial" font-size="17">Your city begins with your first contribution.</text>')
    # Full calendar stays truthful, even when inactive weeks are omitted from city skyline.
    out.append(f'<rect x="25" y="333" width="1050" height="1" fill="url(#divider)"/>')
    gl,gy,step,cell=91,355,17.9,12.5
    months=set();peak_day=max(d['contributionCount'] for w in weeks for d in w['days'])
    for w in weeks:
        i=w['index']
        for d in w['days']:
            key=(d['dt'].year,d['dt'].month)
            if key not in months:
                months.add(key)
                if i!=0 or d['dt'].day<=7:out.append(f'<text x="{num(gl+i*step)}" y="347" fill="{p["muted"]}" font-family="Arial" font-size="10">{calendar.month_abbr[d["dt"].month]}</text>')
            n=d['contributionCount'];level=0 if n==0 else min(4,max(1, math.ceil(n*4/max(1,peak_day))))
            x=gl+i*step;y=gy+d['weekday']*13.3
            out.append(f'<rect x="{num(x)}" y="{num(y)}" width="{cell}" height="10.5" rx="2.5" fill="{p["heat"][level]}"><title>{d["date"]}: {n} contributions</title></rect>')
    for r,label in [(1,'Mon'),(3,'Wed'),(5,'Fri')]:
        out.append(f'<text x="79" y="{num(gy+r*13.3+8.4)}" fill="{p["muted"]}" text-anchor="end" font-size="10" font-family="Arial">{label}</text>')
    # A drone roof scan reveals precisely the active days for that building's week.
    for b,start,end in attacks:
        mid=start+(end-start)*.3
        # A projected link connects the drone's weekly scan to its real calendar column.
        cx=gl+b['index']*step+cell/2; bx=b['x']; by=b['y']+b['size']*.27+14
        r=1.5 if b['count']<10 else 2.2
        link=f'M{num(bx)} {num(by)} V328 H{num(cx)} V351'
        out.append(f'<g class="motion" opacity="0">{opacity_window(start,mid,end)}{path(link,"#3b9dff",4,extra='opacity=".22"')}')
        out.append(f'<path d="{link}" fill="none" stroke="#6fe2ff" stroke-width="{r}" stroke-dasharray="3 7" stroke-linecap="round">{anim("stroke-dashoffset",[0,0,-40,-40],[0,start,end,DURATION])}</path></g>')
        for d in b['days']:
            if not d['contributionCount']:continue
            x=gl+b['index']*step;y=gy+d['weekday']*13.3
            out.append(f'<rect class="motion" x="{num(x)}" y="{num(y)}" width="{cell}" height="10.5" rx="2.5" fill="#d4f5ff" stroke="#36b8f2" opacity="0">{anim("opacity",[0,0,1,.38,.38,0],[0,start,mid,end,15.45,16])}</rect>')
    out.append(f'<g font-family="Arial" font-size="10" fill="{p["muted"]}"><text x="26" y="453">Less</text>')
    for i,col in enumerate(p['heat']):
        out.append(f'<rect x="{58+i*15}" y="444" width="10" height="10" rx="2" fill="{col}"/>')
    out.append(f'<text x="139" y="453">More</text><text x="550" y="453" text-anchor="middle">Square-root tower height · actual weekly counts shown</text><text x="1074" y="453" text-anchor="end">{"Published calendar snapshot" if snapshot else "GitHub contribution calendar · past year"}</text></g></svg>')
    return '\n'.join(out)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--input',type=Path,help='Offline GitHub contribution-calendar JSON, or list of daily counts')
    parser.add_argument('--out',type=Path,default=Path('dist'))
    args=parser.parse_args()
    raw=json.loads(args.input.read_text()) if args.input else fetch()
    data=from_flat_days(raw) if isinstance(raw,list) else raw
    args.out.mkdir(parents=True,exist_ok=True)
    for filename,dark in [('metropolis.svg',False),('metropolis-dark.svg',True)]:
        (args.out/filename).write_text(render(data,dark,snapshot=bool(args.input)),encoding='utf-8')

if __name__=='__main__':main()
