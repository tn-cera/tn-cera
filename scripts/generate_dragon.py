"""Original animated contribution dragon. Standard-library only."""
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
                 "User-Agent": "profile-contribution-dragon"},
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError("GitHub GraphQL reported an error: " + str(result["errors"]))
    return result["data"]["user"]["contributionsCollection"]["contributionCalendar"]

import math
import bisect

HEAD = """
<g stroke-linejoin="round" stroke-linecap="round">
  <!-- Swept silver antlers -->
  <path d="M-5 -14 Q-18 -29 -17 -43 L-9 -37 -7 -48 -2 -34 6 -40 2 -23 M15 -15 Q13 -29 25 -41 L28 -30 37 -35 30 -24 41 -24 22 -13" fill="#b4ddf5" stroke="#355d86" stroke-width="1.4"/>
  <!-- Spiked mane and ears -->
  <path d="M-21 4 L-43 0 -32 -8 -45 -18 -26 -16 -32 -30 -16 -22 -11 -34 1 -21 13 -25 22 -13 14 10 2 25 -13 18 -30 25 -22 12Z" fill="#174a9c" stroke="#65c8ff" stroke-width="1.4"/>
  <path d="M-13 -13 Q-28 -29 -29 -10 Q-22 4 -8 2" fill="#2988d2" stroke="#a2e6ff" stroke-width="1.2"/>
  <path d="M-24 -9 -16 -3" stroke="#a2e6ff" stroke-width="2"/>
  <!-- Sculpted brow and long snout -->
  <path d="M-16 -10 Q-6 -25 10 -18 L19 -10 Q31 -6 42 -7 Q50 -6 52 3 L49 10 Q32 12 19 8 L6 14 Q-10 16 -18 7Z" fill="url(#head)" stroke="#0b3769" stroke-width="2"/>
  <path d="M-10 -9 Q0 -18 13 -10 L20 -5 6 -6 -2 -1Z" fill="#73d4ff" stroke="#d4f5ff" stroke-width=".7"/>
  <path d="M2 -8 Q9 -11 16 -5 Q9 1 3 -3Z" fill="#eafcff" stroke="#061225" stroke-width="1"/>
  <path d="M10 -8 9 -3" stroke="#062033" stroke-width="2.2"/>
  <path d="M36 1 Q43 -3 47 1" fill="none" stroke="#062044" stroke-width="2.8"/>
  <path d="M23 3 Q32 7 46 5" fill="none" stroke="#d1f5ff" stroke-width="1.1"/>
  <!-- Open jaw, fangs and articulated beard -->
  <path d="M-2 7 Q11 13 23 10 L47 10 39 20 23 24 10 20 1 17Z" fill="#071523" stroke="#4fbeff" stroke-width="1.7"/>
  <path d="M26 10 29 18 34 10 M40 11 43 14 45 10 M15 12 18 18 21 12" fill="#eafcff"/>
  <path d="M-4 13 Q8 20 22 23 L40 19 27 28 14 29 3 24 -8 30 -4 21 -18 25 -9 15Z" fill="#2868b4" stroke="#a4e9ff" stroke-width="1.1"/>
  <path d="M14 25 Q8 40 -4 44 Q6 34 2 29" fill="#45bafa" stroke="#204c99" stroke-width="1"/>
  <!-- Two flowing whiskers, visibly independent of the body -->
  <path d="M43 7 C64 2 67 -16 90 -18 S112 -8 104 1" fill="none" stroke="#92defe" stroke-width="2.1">
    <animate attributeName="d" dur="1.7s" repeatCount="indefinite" values="M43 7 C64 2 67 -16 90 -18 S112 -8 104 1;M43 7 C64 1 76 -33 96 -25 S112 -1 107 9;M43 7 C64 2 67 -16 90 -18 S112 -8 104 1"/>
  </path>
  <path d="M47 11 C62 19 72 30 94 25 S109 16 116 22" fill="none" stroke="#389df1" stroke-width="2">
    <animate attributeName="d" dur="1.7s" repeatCount="indefinite" values="M47 11 C62 19 72 30 94 25 S109 16 116 22;M47 11 C63 16 73 39 93 37 S111 28 116 29;M47 11 C62 19 72 30 94 25 S109 16 116 22"/>
  </path>
</g>
"""


# A calendar-native micro-dragon: all action targets are real dates.
LEFT, TOP, STEP, CELL = 78, 112, 18, 15
VISIT = 1.85
TAU = math.tau

def f(x): return f"{x:.2f}"
def pt(p): return " ".join(map(f,p))
def smooth(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)
def tier(n): return 0 if n==0 else 1 if n<=2 else 2 if n<=5 else 3
def center(d): return LEFT+d["col"]*STEP+CELL/2,TOP+d["weekday"]*STEP+CELL/2

def curve(points):
    out="M"+pt(points[0])
    for i in range(len(points)-1):
        a,b,c,d=points[max(0,i-1)],points[i],points[i+1],points[min(len(points)-1,i+2)]
        p=(b[0]+(c[0]-a[0])/6,b[1]+(c[1]-a[1])/6)
        q=(c[0]-(d[0]-b[0])/6,c[1]-(d[1]-b[1])/6)
        out+=" C"+pt(p)+" "+pt(q)+" "+pt(c)
    return out

def anim(attr,values,dur,keys=None,kind=None):
    name="animateTransform" if kind else "animate"
    extra=(f' type="{kind}"' if kind else "")+(f' keyTimes="{";".join(f"{v:.6f}" for v in keys)}"' if keys else "")
    return f'<{name} attributeName="{attr}" values="{";".join(map(str,values))}" dur="{dur:.3f}s" repeatCount="indefinite"{extra}/>'

def path_anim(paths,attrs,dur):
    return f'<path d="{paths[0]}" {attrs}>{anim("d",paths,dur)}</path>'

def select_scenes(days,nweeks):
    active=[d for d in days if d["contributionCount"]>0]
    scenes=[]
    # Three local hunting areas, in non-linear order. No end-to-end sweep.
    spans=[(nweeks//3,2*nweeks//3),(2*nweeks//3,nweeks),(0,nweeks//3)]
    for lo,hi in spans:
        zone=[d for d in active if lo<=d["col"]<hi]
        if not zone: continue
        # Choose a compact hotspot with diversity of real contribution levels.
        windows=[[d for d in zone if s<=d["col"]<s+8] for s in range(lo,max(lo+1,hi-7))]
        pool=max(windows,key=lambda w:(len({tier(d["contributionCount"]) for d in w}),min(len(w),6),len({d["weekday"] for d in w}),sum(d["contributionCount"] for d in w)))
        if not pool: continue
        first=min(pool,key=lambda d:abs(d["weekday"]-3)+.08*d["col"])
        route=[first]; used={tier(first["contributionCount"])}
        while len(route)<min(5,len(pool)):
            prev=route[-1]
            def score(d):
                distance=math.hypot(d["col"]-prev["col"],d["weekday"]-prev["weekday"])
                return abs(distance-3.0) - (4 if tier(d["contributionCount"]) not in used else 0) - (1.4 if d["weekday"]!=prev["weekday"] else 0) - (.8 if d["col"]!=prev["col"] else 0)
            nxt=min((d for d in pool if d not in route),key=score)
            route.append(nxt);used.add(tier(nxt["contributionCount"]))
        scenes.append(route)
    return scenes

def cubic(a,b,c,d,u):
    v=1-u
    return tuple(v*v*v*a[i]+3*v*v*u*b[i]+3*v*u*u*c[i]+u*u*u*d[i] for i in range(2))

def scene_motion(route):
    # Mouth rests 13 px left of a date cell. Travel is curved and multi-directional.
    stands=[(center(d)[0]-13,center(d)[1]) for d in route]
    start=(max(72,stands[0][0]-38),stands[0][1]+(28 if stands[0][1]<TOP+54 else -28))
    def motion(t):
        t=max(0,min(len(route)*VISIT-.00001,t))
        i=min(len(route)-1,int(t/VISIT))
        local=t-i*VISIT
        a=start if i==0 else stands[i-1]
        d=stands[i]
        if local>=1.06: return d
        u=smooth(local/1.06)
        dx,dy=d[0]-a[0],d[1]-a[1]
        # Enter the cell from the left, but bend vertically en route.
        b=(a[0]+max(-25,min(22,dx*.32)),a[1]+dy*.65+(12 if abs(dy)<8 and i%2==0 else -12 if abs(dy)<8 else 0))
        c=(d[0]-18,d[1])
        x,y=cubic(a,b,c,d,u)
        return max(23,min(1065,x)),max(92,min(252,y))
    return motion

def build_frames(scenes):
    frames=[]; events=[]; D=0
    fps=12
    # The tail samples a path by arc length, not merely an offset from the head.
    for route in scenes:
        motion=scene_motion(route)
        active=len(route)*VISIT
        scene_len=active+.65
        start=motion(0)
        dense=[(start[0]-30+j,start[1]) for j in range(31)]
        distances=[float(j) for j in range(31)]
        dense_times=[-1+j/30 for j in range(31)]
        for j in range(1,math.ceil(active*72)+1):
            t=min(active,j/72);p=motion(t);prev=dense[-1]
            distances.append(distances[-1]+math.dist(prev,p));dense.append(p);dense_times.append(t)
        for j in range(math.ceil(scene_len*fps)):
            t=j/fps; now=min(active,t)
            index=bisect.bisect_right(dense_times,now)-1
            h=motion(now); cumulative=distances[index]
            # During stops the body holds its shape and gently ripples.
            body=[h]
            for k in range(1,9):
                target=max(0,cumulative-k*3.10)
                idx=max(1,bisect.bisect_left(distances,target,0,index+1))
                a,b=dense[idx-1],dense[idx]
                ratio=(target-distances[idx-1])/max(.000001,distances[idx]-distances[idx-1])
                ratio=max(0,min(1,ratio))
                x=a[0]+(b[0]-a[0])*ratio;y=a[1]+(b[1]-a[1])*ratio
                dx,dy=b[0]-a[0],b[1]-a[1];norm=math.hypot(dx,dy) or 1
                wiggle=1.6*math.sin(TAU*(k/8-now*1.9))*min(1,k/3)
                body.append((x-dy/norm*wiggle,y+dx/norm*wiggle))
            # Face along trajectory while running; face target during attack.
            local=now%VISIT
            on_stop=local>=1.06 or now>=active-.001
            before=motion(max(0,now-.035));after=motion(min(active,now+.035))
            if on_stop or math.dist(before,after)<.001: angle=0
            else: angle=math.degrees(math.atan2(after[1]-before[1],after[0]-before[0]))
            if frames:
                prev=frames[-1][2]
                angle=prev+((angle-prev+180)%360-180)
            alpha=smooth(t/.23)*(1-smooth((t-active)/.43))
            frames.append((body,h,angle,alpha))
        for i,d in enumerate(route):
            events.append((D+i*VISIT+1.06,d))
        D+=math.ceil(scene_len*fps)/fps
    if not frames:
        # No made-up attacks or contributions on an empty calendar.
        return [],[],1
    frames.append((frames[0][0],frames[0][1],frames[-1][2]+((frames[0][2]-frames[-1][2]+180)%360-180),0))
    return frames,events,D

def effect(out,t,d,D,dark):
    x,y=center(d); n=d["contributionCount"]; level=tier(n)
    # A short, localized attack. No other dates are reclassified or altered.
    dur=[0,.48,.67,.78][level]
    a,b,c,e=t/D,(t+.08)/D,(t+dur*.55)/D,(t+dur)/D
    keys=[0,a,b,c,e,1]
    color=["","#8bf3cc","#51ccff","#e6f9ff"][level]
    out.append(f'<g class="motion" transform="translate({f(x)} {f(y)})" opacity="0">{anim("opacity",[0,0,1,.85,0,0],D,keys)}')
    out.append(f'<rect x="-7.5" y="-7.5" width="15" height="15" rx="3" fill="{color}" stroke="{color}"/>')
    if level==1:
        # Small: a quick mouth spark and four tiny star-shaped particles.
        out.append('<path d="M-10 0 -4 -2 0 0 -4 2Z" fill="#ecfff8"/>')
        for angle in range(0,360,90):
            out.append(f'<g transform="rotate({angle})"><path d="M0 -5 1.5 -10 0 -15 -1.5 -10Z" fill="#abffe3">{anim("transform",["0 0","0 0","0 -3","0 -6","0 -7","0 -7"],D,keys,"translate")}</path></g>')
    elif level==2:
        # Medium: charge an orb and send two orbiting arcs into the date.
        out.append(f'<circle r="11" fill="url(#aura)"/><g>{anim("transform",[0,0,50,240,360,360],D,keys,"rotate")}<path d="M-12 0 A12 12 0 0 1 0 -12 M12 0 A12 12 0 0 1 0 12" fill="none" stroke="#53d6ff" stroke-width="2.7" stroke-linecap="round"/><circle cx="0" cy="-12" r="2.8" fill="#fff"/><circle cx="0" cy="12" r="2.8" fill="#b3f4ff"/></g>')
        out.append(f'<circle r="3" fill="none" stroke="#84e8ff" stroke-width="1.5">{anim("r",[3,3,8,16,22,22],D,keys)}</circle>')
    else:
        # High: concentrated jagged plasma blast, shockwaves, eight streaks.
        out.append('<path d="M-16 -2 -11 -5 -10 -1 -4 -6 0 -2 5 -5 2 0 5 5 0 3 -6 7 -10 2 -16 2Z" fill="#bdf5ff" stroke="#2f94ff" stroke-width="1"/>')
        out.append(f'<circle r="12" fill="url(#aura)">{anim("r",[3,3,25,39,46,46],D,keys)}</circle>')
        star=" ".join(pt((math.cos(k*math.pi/8)*(23 if k%2==0 else 8),math.sin(k*math.pi/8)*(23 if k%2==0 else 8))) for k in range(16))
        out.append(f'<polygon points="{star}" fill="#36a9ff" stroke="#d6f8ff" stroke-width="1.2" opacity=".8">{anim("transform",[.15,.15,1,.8,.25,.25],D,keys,"scale")}</polygon><circle r="6" fill="#fff"/>')
        for r,k in [(29,1),(43,.7)]:
            out.append(f'<circle r="2" fill="none" stroke="#7addff" stroke-width="{k*2}">{anim("r",[2,2,8,r*.65,r,r],D,keys)}</circle>')
        for angle in range(0,360,45):
            out.append(f'<g transform="rotate({angle})"><path d="M0 -8 1.5 -13 0 -18 -1.5 -13Z" fill="#eafcff">{anim("transform",["0 0","0 0","0 -1","0 -15","0 -25","0 -25"],D,keys,"translate")}</path></g>')
    out.append('</g>')
    # Real selected date and count displayed in an uncluttered status line.
    label=escape(f'{d["date"]}  ·  {n} contribution'+('s' if n!=1 else '')+'  ·  '+['','Spark','Energy coil','Plasma blast'][level])
    out.append(f'<text class="motion" x="550" y="74" fill="{color if dark else ["","#087b56","#076e9c","#174cad"][level]}" font-size="12" font-weight="600" text-anchor="middle" font-family="Arial" opacity="0">{label}{anim("opacity",[0,0,1,1,0,0],D,keys)}</text>')

def render(data,dark=True,demo=False):
    weeks=data["weeks"]
    if not 1<=len(weeks)<=54: raise ValueError("Unexpected calendar size")
    days=[dict(d,col=i) for i,w in enumerate(weeks) for d in w["contributionDays"]]
    if not days: raise ValueError("Empty calendar")
    scenes=select_scenes(days,len(weeks));frames,events,D=build_frames(scenes)
    bg="#081321" if dark else "#f2f7ff"
    ink="#e2f0ff" if dark else "#142c4d"
    muted="#8fa8c6" if dark else "#425d7c"
    palette=["#182b41","#1b476f","#236fbd","#36b9f6","#a0ebff"] if dark else ["#dce8f5","#b7d8fa","#71aceb","#3176d0","#17498e"]
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="303" viewBox="0 0 1100 303" role="img" aria-labelledby="title desc">',
    '<title id="title">Contribution dragon</title><desc id="desc">A little serpentine dragon runs between real contribution dates. One or two contributions trigger a spark, three to five trigger an energy coil, six or more trigger a plasma blast. The calendar below preserves real daily contribution counts.</desc>',
    '<defs><linearGradient id="head" x2=".2" y2="1"><stop stop-color="#b6ecff"/><stop offset=".35" stop-color="#46b5ef"/><stop offset="1" stop-color="#174cad"/></linearGradient><radialGradient id="aura"><stop stop-color="#bff5ff" stop-opacity=".95"/><stop offset=".45" stop-color="#43bfff" stop-opacity=".52"/><stop offset="1" stop-color="#2aaaff" stop-opacity="0"/></radialGradient><style>@media(prefers-reduced-motion:reduce){.motion{display:none}}</style></defs>',
    f'<rect x="1" y="1" width="1098" height="301" rx="14" fill="{bg}" stroke="{("#2b4564" if dark else "#bfd5ee")}"/>',
    f'<g font-family="Arial,sans-serif"><text x="24" y="34" fill="{ink}" font-size="22" font-weight="700">Contribution activity</text><text x="24" y="54" fill="{muted}" font-size="11">{"Sample data / animation preview" if demo else "GitHub contribution calendar · past year"}</text><text x="1075" y="34" text-anchor="end" fill="{("#6ad6ff" if dark else "#215ebc")}" font-size="24" font-weight="700">{data["totalContributions"]:,}</text><text x="1075" y="53" text-anchor="end" fill="{muted}" font-size="11">contributions</text></g>']
    months=set()
    for i,w in enumerate(weeks):
        for d in w["contributionDays"]:
            dt=date.fromisoformat(d["date"]);key=(dt.year,dt.month)
            if key not in months:
                months.add(key)
                if i!=0 or dt.day<=7:
                    out.append(f'<text x="{LEFT+i*STEP}" y="100" fill="{muted}" font-size="11" font-family="Arial">{calendar.month_abbr[dt.month]}</text>')
    for r,label in [(1,"Mon"),(3,"Wed"),(5,"Fri")]:
        out.append(f'<text x="{LEFT-10}" y="{TOP+r*STEP+11}" text-anchor="end" fill="{muted}" font-size="11" font-family="Arial">{label}</text>')
    peak=max(d["contributionCount"] for d in days)
    for d in days:
        n=d["contributionCount"]; level=0 if not n else min(4,max(1,(n*4+max(1,peak)-1)//max(1,peak)))
        x,y=center(d)
        out.append(f'<rect x="{f(x-CELL/2)}" y="{f(y-CELL/2)}" width="{CELL}" height="{CELL}" rx="3" fill="{palette[level]}"><title>{escape(d["date"])}: {n} contributions</title></rect>')
    for t,d in events: effect(out,t,d,D,dark)
    if frames:
        bodies=[b for b,h,a,o in frames];pos=[pt(h) for b,h,a,o in frames];angles=[f(a) for b,h,a,o in frames];opacity=[f(o) for b,h,a,o in frames]
        paths=[curve(b[:6]) for b in bodies]
        tails=[curve(b[5:]) for b in bodies]
        out.append(f'<g class="motion" opacity="0">{anim("opacity",opacity,D)}')
        # Compact, independently flexing 25px serpentine body and tapering tail.
        out.append(path_anim(tails,'fill="none" stroke="#071a38" stroke-width="4.5" stroke-linecap="round"',D))
        out.append(path_anim(tails,'fill="none" stroke="#55b9f2" stroke-width="2.8" stroke-linecap="round"',D))
        out.append(path_anim(paths,'fill="none" stroke="#071a38" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"',D))
        out.append(path_anim(paths,'fill="none" stroke="#318bdc" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"',D))
        out.append(path_anim(paths,'fill="none" stroke="#9deaff" stroke-width="1.5" stroke-dasharray="1 3" stroke-linecap="round"',D))
        # Small visible legs on the animated body; each based on the local tangent.
        for idx,side in [(2,1),(3,-1),(5,1),(6,-1)]:
            legs=[]
            for b in bodies:
                x,y=b[idx];dx=b[idx-1][0]-x;dy=b[idx-1][1]-y;norm=math.hypot(dx,dy) or 1
                tx,ty=dx/norm,dy/norm;nx,ny=-ty*side,tx*side
                a=(x+nx*2.7,y+ny*2.7);k=(x+nx*4.8-tx*1.5,y+ny*4.8-ty*1.5);z=(x+nx*6.2+tx*2,y+ny*6.2+ty*2)
                legs.append("M"+pt(a)+" Q"+pt(k)+" "+pt(z)+" l"+pt((tx*2,ty*2)))
            out.append(path_anim(legs,'fill="none" stroke="#a2eaff" stroke-width="1.15" stroke-linecap="round"',D))
        out.append(f'<g transform="translate({pos[0]})">{anim("transform",pos,D,kind="translate")}<g transform="rotate({angles[0]})">{anim("transform",angles,D,kind="rotate")}<g transform="scale(.25)">{HEAD}</g></g></g></g>')
    # Legends communicate count thresholds separately from the heatmap.
    out.append(f'<g font-family="Arial" font-size="11" fill="{muted}"><text x="24" y="275">Less</text>')
    for i,col in enumerate(palette): out.append(f'<rect x="{60+i*17}" y="264" width="12" height="12" rx="3" fill="{col}"/>')
    out.append('<text x="150" y="275">More</text>')
    for x,col,label in [(420,"#8bf3cc" if dark else "#087b56","1–2 · Spark"),(600,"#51ccff" if dark else "#076e9c","3–5 · Coil"),(780,"#e6f9ff" if dark else "#174cad","6+ · Blast")]:
        out.append(f'<circle cx="{x}" cy="271" r="4" fill="{col}"/><text x="{x+10}" y="275">{label}</text>')
    out.append('</g></svg>')
    return "\n".join(out)

if __name__=="__main__":
    data=fetch()
    Path("dist").mkdir(exist_ok=True)
    for filename,dark in [("dragon.svg",False),("dragon-dark.svg",True)]:
        Path("dist",filename).write_text(render(data,dark),encoding="utf-8")
