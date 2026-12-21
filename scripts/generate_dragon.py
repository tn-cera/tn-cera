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

DURATION = 18
N = 96
TAU = math.tau

def smooth(x):
    x = max(0, min(1, x))
    return x*x*(3-2*x)

def bump(t, center, radius):
    return 1-smooth(abs(t-center)/radius)

def smil(attribute, values, extra=""):
    return f'<animate attributeName="{attribute}" values="{";".join(map(str,values))}" dur="{DURATION}s" repeatCount="indefinite" {extra}/>'

def f(v):
    return f"{v:.1f}"

def point(p):
    return " ".join(map(f,p))

def curve(points):
    # Catmull-Rom converted to cubic Beziers, with identical topology every frame.
    out = "M"+point(points[0])
    for i in range(len(points)-1):
        a,b,c,d=points[max(0,i-1)],points[i],points[i+1],points[min(len(points)-1,i+2)]
        p=(b[0]+(c[0]-a[0])/6,b[1]+(c[1]-a[1])/6)
        q=(c[0]-(d[0]-b[0])/6,c[1]-(d[1]-b[1])/6)
        out+=" C"+point(p)+" "+point(q)+" "+point(c)
    return out

def path_anim(paths, attrs):
    return f'<path d="{paths[0]}" {attrs}>{smil("d",paths)}</path>'

def transform_anim(values, kind="translate"):
    return f'<animateTransform attributeName="transform" type="{kind}" values="{";".join(values)}" dur="{DURATION}s" repeatCount="indefinite"/>'

def frame(t, targets):
    centers = [.15,.46,.77]
    # Three stops: coil/charge, fire, then surge toward the next group of weeks.
    x = targets[0]
    for i in range(2):
        x += (targets[i+1]-targets[i])*smooth((t-(centers[i]+.085))/.14)
    x += (targets[0]-targets[-1])*smooth((t-.94)/.045)
    x += 12*math.sin(TAU*t*3)
    charge = max(bump(t,c-.04,.11) for c in centers)
    blast = max(bump(t,c+.015,.064) for c in centers)
    y = 119+10*math.sin(TAU*t*3) + 25*blast
    bend = charge*.8
    pts=[]
    for j in range(31):
        u=j/30
        # A traveling sine wave blended into a compact, rotating coil.
        a = -u*TAU*1.55 + .38*math.sin(TAU*t*2)
        rx,ry=110*(1-.82*u),56*(1-.60*u)
        coil_x=-110+rx*math.cos(a)
        coil_y=ry*math.sin(a)
        coil_x-=(-110+110*math.cos(.38*math.sin(TAU*t*2)))
        coil_y-=56*math.sin(.38*math.sin(TAU*t*2))
        wave_x=-285*u
        wave_y=44*math.sin(u*TAU*1.38-t*TAU*3)-44*math.sin(-t*TAU*3)
        # Prevent the body from obscuring the title or crossing card boundaries.
        px=x+(1-bend)*wave_x+bend*coil_x
        py=y+(1-bend)*wave_y+bend*coil_y
        pts.append((px, max(70,min(194,py))))
    return x,y,charge,blast,pts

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

def render(data, dark=True, demo=False):
    weeks=data["weeks"]
    if not 1 <= len(weeks) <= 54:
        raise ValueError("Unexpected number of contribution weeks")
    days=[d for w in weeks for d in w["contributionDays"]]
    if not days: raise ValueError("Empty contribution calendar")
    width,height=1100,385
    left,top,step,cell=104,226,17,13
    last=left+(len(weeks)-1)*step+cell/2
    # Positions are pulled in at the ends to keep the complete head and tail visible.
    targets=[max(320,min(900,left+(last-left)*r-35)) for r in (.19,.5,.82)]
    times=[i/N for i in range(N+1)]
    frames=[frame(t,targets) for t in times]
    bg="#08111e" if dark else "#f1f7ff"
    ink="#e1efff" if dark else "#122a48"
    muted="#8ea7c6" if dark else "#496789"
    palette=["#192b42","#17456c","#226cca","#36bafa","#9ceafe"] if dark else ["#dce8f6","#b4d7fa","#6caaf1","#3275d7","#173f90"]
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
    '<title id="title">Contribution dragon</title><desc id="desc">A blue celestial dragon coils, gathers a glowing pearl, breathes energy, and ignites waves across the actual contribution calendar.</desc>',
    '<defs><linearGradient id="back" x2="0" y2="1"><stop stop-color="'+bg+'"/><stop offset="1" stop-color="'+("#0c1b30" if dark else "#e1edfc")+'"/></linearGradient>',
    '<linearGradient id="head" x2=".2" y2="1"><stop stop-color="#b6ecff"/><stop offset=".35" stop-color="#46b5ef"/><stop offset="1" stop-color="#174cad"/></linearGradient>',
    '<linearGradient id="body" x2=".2" y2="1"><stop stop-color="#60d6ff"/><stop offset=".45" stop-color="#247acb"/><stop offset="1" stop-color="#102b71"/></linearGradient>',
    '<radialGradient id="aura"><stop stop-color="#67dfff" stop-opacity=".85"/><stop offset="1" stop-color="#2aaaff" stop-opacity="0"/></radialGradient>',
    '<linearGradient id="fire" x2="0" y2="1"><stop stop-color="#f1ffff"/><stop offset=".24" stop-color="#8beaff"/><stop offset=".6" stop-color="#2a8dff" stop-opacity=".85"/><stop offset="1" stop-color="#1a50c7" stop-opacity="0"/></linearGradient>',
    '<style>@media(prefers-reduced-motion:reduce){.motion{display:none}}</style></defs>',
    f'<rect x="1" y="1" width="1098" height="383" rx="16" fill="url(#back)" stroke="{("#284464" if dark else "#bad3ec")}"/>',
    f'<g font-family="Arial,sans-serif"><text x="26" y="34" fill="{ink}" font-size="21" font-weight="700">Contribution activity</text><text x="26" y="53" fill="{muted}" font-size="11">{"Sample data / animation preview" if demo else "GitHub contribution calendar · past year"}</text><text x="1073" y="33" text-anchor="end" fill="{("#60d6ff" if dark else "#1d58b7")}" font-size="25" font-weight="700">{data["totalContributions"]:,}</text><text x="1073" y="52" text-anchor="end" fill="{muted}" font-size="11">contributions</text></g>']
    # Sparse stylized cloud curls, not decorative text.
    for x,y,s in [(49,108,1),(720,93,.8),(1000,148,.75),(420,181,.5)]:
        out.append(f'<path transform="translate({x} {y}) scale({s})" d="M-18 10 H61 Q77 -1 62 -8 Q53 -10 47 -3 Q35 -25 19 -13 Q10 -13 4 0 Q-17 -5 -18 10Z" fill="none" stroke="{muted}" opacity=".12"/>')
    months=set(); peak=max(d["contributionCount"] for d in days)
    for i,w in enumerate(weeks):
        for d in w["contributionDays"]:
            dt=date.fromisoformat(d["date"]); key=(dt.year,dt.month)
            if key not in months:
                months.add(key)
                if i!=0 or dt.day<=7: out.append(f'<text x="{left+i*step}" y="216" fill="{muted}" font-family="Arial" font-size="10">{calendar.month_abbr[dt.month]}</text>')
    for r,label in [(1,"Mon"),(3,"Wed"),(5,"Fri")]:
        out.append(f'<text x="{left-12}" y="{top+r*step+10}" fill="{muted}" font-family="Arial" text-anchor="end" font-size="11">{label}</text>')
    centers=[.15,.46,.77]
    for i,w in enumerate(weeks):
        for d in w["contributionDays"]:
            count=d["contributionCount"]; level=0 if not count else min(4,max(1,(count*4+max(1,peak)-1)//max(1,peak)))
            x,y=left+i*step,top+d["weekday"]*step
            label=escape(f'{d["date"]}: {count} contributions')
            out.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{palette[level]}"><title>{label}</title></rect>')
            if count:
                region=min(2,int(3*i/max(1,len(weeks))))
                impact=centers[region]+.035+abs(x-(targets[region]+45))*.00028+d["weekday"]*.0048
                a,b,c=max(.001,impact-.009),impact,min(.95,impact+.028)
                out.append(f'<rect class="motion" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="#c1f4ff" stroke="#40c8ff" opacity="0"><animate attributeName="opacity" values="0;0;1;.43;.20;0" keyTimes="0;{a:.5f};{b:.5f};{c:.5f};.96;1" dur="{DURATION}s" repeatCount="indefinite"/></rect>')
    # Three outward shockwaves, expanding along the calendar as occupied cells flash.
    for cx,center in zip(targets,centers):
        at=center+.035
        out.append(f'<g class="motion" opacity="0" transform="translate({cx+45} {top+32})"><animate attributeName="opacity" values="0;0;.9;0;0" keyTimes="0;{at:.4f};{at+.018:.4f};{at+.11:.4f};1" dur="{DURATION}s" repeatCount="indefinite"/><ellipse rx="3" ry="3" fill="none" stroke="#65dfff" stroke-width="2"><animate attributeName="rx" values="3;3;245;245" keyTimes="0;{at:.4f};{at+.11:.4f};1" dur="{DURATION}s" repeatCount="indefinite"/><animate attributeName="ry" values="3;3;55;55" keyTimes="0;{at:.4f};{at+.11:.4f};1" dur="{DURATION}s" repeatCount="indefinite"/></ellipse></g>')
    out.append('<g class="motion">')
    # Fade the reset to avoid teleporting across the card.
    out.append(f'<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;.88;.95;.985;1" dur="{DURATION}s" repeatCount="indefinite"/>')
    body=[curve(fr[4]) for fr in frames]
    # Multi-layer continuous spine; dashed diamonds evoke overlapping scales.
    out.append(path_anim(body,'fill="none" stroke="#061a3a" stroke-width="27" stroke-linecap="round" stroke-linejoin="round"'))
    out.append(path_anim(body,'fill="none" stroke="url(#body)" stroke-width="21" stroke-linecap="round" stroke-linejoin="round"'))
    out.append(path_anim(body,'fill="none" stroke="#b5e9ff" stroke-opacity=".60" stroke-width="4" stroke-dasharray="1 7" stroke-linecap="round"'))
    # Ribs and dorsal ridges follow the deforming flexible spine.
    ridges=[]; scales=[]
    for _,_,_,_,pts in frames:
        rd=[]; sc=[]
        for i in range(1,29):
            x,y=pts[i]; dx=pts[i+1][0]-pts[i-1][0]; dy=pts[i+1][1]-pts[i-1][1]; norm=math.hypot(dx,dy) or 1
            tx,ty=dx/norm,dy/norm; nx,ny=-ty,tx
            rr=10-3*i/30
            if i%2==1:
                rd.append("M"+point((x+nx*rr,y+ny*rr))+" L"+point((x+nx*(rr+8)+tx*4,y+ny*(rr+8)+ty*4))+" L"+point((x+nx*rr-tx*7,y+ny*rr-ty*7))+" Z")
            sc.append("M"+point((x-nx*7-tx*3,y-ny*7-ty*3))+" Q"+point((x+tx*5,y+ty*5))+" "+point((x+nx*7-tx*3,y+ny*7-ty*3)))
        ridges.append(" ".join(rd)); scales.append(" ".join(sc))
    out.append(path_anim(ridges,'fill="#419fe5" stroke="#8edcff" stroke-width=".8"'))
    out.append(path_anim(scales,'fill="none" stroke="#11376f" stroke-opacity=".85" stroke-width="1.2"'))
    # Four individually articulated legs and talons.
    for i,side in [(5,1),(9,-1),(17,1),(21,-1)]:
        vals=[]
        for t,fr in zip(times,frames):
            x,y=fr[4][i]; swing=6*math.sin(TAU*(3*t+i/8))
            vals.append(f"M{f(x)} {f(y)} Q{f(x-5)} {f(y+side*13)} {f(x+4+swing)} {f(y+side*18)} L{f(x+16+swing)} {f(y+side*27)} m-1 -2 l8 1 m-8 -1 l5 6 m-5 -6 l-3 6")
        out.append(path_anim(vals,'fill="none" stroke="#071a37" stroke-width="8" stroke-linecap="round"'))
        out.append(path_anim(vals,'fill="none" stroke="#6acaff" stroke-width="3.4" stroke-linecap="round"'))
    # Tail tuft tapers away from the final body point.
    tail=[]
    for fr in frames:
        x,y=fr[4][-1]; a,b=fr[4][-2]; dx=x-a;dy=y-b; n=math.hypot(dx,dy) or 1; tx,ty=dx/n,dy/n; nx,ny=-ty,tx
        tail.append("M"+point((x+nx*8,y+ny*8))+" Q"+point((x+tx*19+nx*12,y+ty*19+ny*12))+" "+point((x+tx*36,y+ty*36))+" Q"+point((x+tx*14-nx*12,y+ty*14-ny*12))+" "+point((x-nx*8,y-ny*8))+" Z")
    out.append(path_anim(tail,'fill="#2689ce" stroke="#9ae6ff" stroke-width="1.5"'))
    headpos=[point((fr[0],fr[1])) for fr in frames]
    out.append(f'<g transform="translate({headpos[0]})">{transform_anim(headpos)}')
    # The pearl swells and spins as the dragon coils, then discharges into the grid.
    pearls=[f(fr[2]*(1-fr[3])*.95) for fr in frames]
    out.append(f'<g transform="translate(66 28)" opacity="{pearls[0]}">{smil("opacity",pearls)}<circle r="33" fill="url(#aura)"/><circle r="10" fill="#aaf4ff" stroke="#fff" stroke-width="1.2"/><ellipse rx="17" ry="7" fill="none" stroke="#60ddff" stroke-width="1.8"><animateTransform attributeName="transform" type="rotate" values="0;360" dur=".8s" repeatCount="indefinite"/></ellipse><circle cx="3" cy="-3" r="3" fill="#fff"/></g>')
    # Mouth ray tracks dragon. Its endpoint reaches the calendar rather than floating in space.
    blast=[f(fr[3]) for fr in frames]
    firepaths=[]; cores=[]
    for t,fr in zip(times,frames):
        x,y,ch,b,pts=fr; h=top+24-y; w=18+17*b; flutter=8*math.sin(t*TAU*13)
        firepaths.append(f"M43 14 C{f(21+flutter)} {f(h*.35)} {f(53-w)} {f(h*.38)} {f(31+flutter)} {f(h*.57)} Q{f(8+w*.2)} {f(h*.75)} {f(27-w*.2)} {f(h*.95)} Q{f(38+flutter)} {f(h*.82)} 45 {f(h+14)} Q{f(57+w*.6)} {f(h*.89)} {f(50+w)} {f(h*.74)} Q{f(65+w)} {f(h*.6)} {f(55+flutter)} {f(h*.42)} Q{f(63-flutter)} {f(h*.25)} 48 14Z")
        cores.append(f"M44 15 Q{f(27+flutter/2)} {f(h*.4)} 44 {f(h*.53)} Q{f(22+flutter)} {f(h*.72)} 45 {f(h+3)} Q{f(66+flutter/2)} {f(h*.72)} 52 {f(h*.51)} Q{f(62-flutter/2)} {f(h*.31)} 48 15Z")
    out.append(f'<g opacity="{blast[0]}">{smil("opacity",blast)}')
    out.append(path_anim(firepaths,'fill="url(#fire)"'))
    out.append(path_anim(cores,'fill="#e8ffff" opacity=".85"'))
    for j in range(9):
        dx=(j%3-1)*15; delay=j*.08
        out.append(f'<circle cx="{48+dx}" cy="22" r="{1.5+j%3*.5}" fill="#b3f4ff"><animate attributeName="cy" values="22;110" begin="{delay}s" dur=".7s" repeatCount="indefinite"/><animate attributeName="cx" values="48;{48+dx*2}" begin="{delay}s" dur=".7s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;0" begin="{delay}s" dur=".7s" repeatCount="indefinite"/></circle>')
    out.append('</g>'+HEAD+'</g></g>')
    out.append(f'<g font-family="Arial" font-size="11" fill="{muted}"><text x="26" y="363">Less</text>')
    for i,col in enumerate(palette):
        out.append(f'<rect x="{63+i*18}" y="352" width="13" height="13" rx="3" fill="{col}"/>')
    out.append(f'<text x="158" y="363">More</text><text x="1073" y="363" text-anchor="end">{"Preview only" if demo else "Daily contribution data"}</text></g></svg>')
    return "\n".join(out)

if __name__ == "__main__":
    data=fetch()
    Path("dist").mkdir(exist_ok=True)
    for filename,dark in [("dragon.svg",False),("dragon-dark.svg",True)]:
        Path("dist",filename).write_text(render(data,dark), encoding="utf-8")
