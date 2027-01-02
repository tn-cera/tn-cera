"""Original Atlantis scenery, weekly scan, and daily contribution calendar."""
from __future__ import annotations
import calendar
import math
import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from generate_atlantis import Tower, Plan

GOLD, ICE, CYAN = "#ffd58a", "#ddffff", "#47ffef"
SHIFT = 9.85


def num(n: float) -> str:
    return f"{n:.3f}".rstrip("0").rstrip(".") or "0"


def move(x: float, y: float) -> str:
    return f"translate({num(x)}px,{num(y)}px)"


def rot(a: float) -> str:
    return f"rotate({num(a)}deg)"


def paint(color: str) -> str:
    return color if color.startswith("#") or color == "none" else f"url(#{color})"


def path(d: str, fill: str, edge: str = "", width: float = 1, extra: str = "") -> str:
    stroke = f' stroke="{paint(edge)}" stroke-width="{num(width)}"' if edge else ""
    return f'<path d="{d}" fill="{paint(fill)}"{stroke}{extra}/>'


def line(d: str, color: str, width: float = 1, extra: str = "") -> str:
    return path(d, "none", color, width, extra)


def group(content: str, transform: str = "", extra: str = "") -> str:
    tr = f' transform="{transform}"' if transform else ""
    return f"<g{tr}{extra}>{content}</g>"


def at(x: float, y: float, content: str, extra: str = "") -> str:
    return group(content, f"translate({num(x)} {num(y)})", extra)


def circle(x: float, y: float, r: float, color: str, extra: str = "") -> str:
    return f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="{paint(color)}"{extra}/>'


def use(name: str, x: float, y: float) -> str:
    return f'<use href="#{name}" x="{num(x)}" y="{num(y)}"/>'


class Tracks:
    """CSS animations are scoped to wrappers so each transform has one owner."""
    def __init__(self) -> None:
        self.rules: dict[str, str] = {}

    def track(self, frames: list, prop: str = "transform", duration: float = 16,
              easing: str = "ease-in-out") -> str:
        values = dict(frames)
        assert all(0 <= s <= duration for s in values)
        body = "".join(f"{num(100*t/duration)}%{{{prop}:{v}}}" for t, v in sorted(values.items()))
        seconds = f"{duration:.9f}".rstrip("0").rstrip(".")
        key = f"@keyframes NAME{{{body}}}.NAME{{animation:NAME {seconds}s {easing} -{SHIFT}s infinite}}"
        if key not in self.rules:
            self.rules[key] = f"k{len(self.rules)}"
        return f' class="{self.rules[key]}"'

    def fade(self, frames: list, duration: float = 16) -> str:
        return self.track(frames, "opacity", duration, "linear")

    def window(self, start: float, stop: float, attack: float = .1, decay: float = .22) -> str:
        return ' opacity="0"' + self.fade([(0, 0), (start, 0), (start+attack, 1),
                                         (stop, 1), (stop+decay, 0), (16, 0)])

    def css(self) -> str:
        rules = "".join(k.replace("NAME", value) for k, value in self.rules.items())
        return (f"<style>{rules}@media (prefers-reduced-motion:reduce)"
                "{*{animation:none!important}}</style>")


def rect(x,y,w,h,fill,r=0,extra=""):
    return (f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" '
            f'rx="{r}" fill="{paint(fill)}"{extra}/>')


def orb(x,y,rx,ry,fill,a=1):
    return (f'<ellipse cx="{num(x)}" cy="{num(y)}" rx="{num(rx)}" ry="{num(ry)}" '
            f'fill="{paint(fill)}" opacity="{num(a)}"/>')


def grad(name, colors, axis="v"):
    stops=colors.split()
    dims={"v":'x2="0" y2="1"', "h":'x2="1" y2="0"', "d":'x2=".8" y2="1"'}
    out=""
    for i,s in enumerate(stops):
        c,_,a=s.partition(":")
        out+=f'<stop offset="{num(i/(len(stops)-1))}" stop-color="#{c}" stop-opacity="{a or 1}"/>'
    if axis=="r":
        return f'<radialGradient id="{name}">{out}</radialGradient>'
    return f'<linearGradient id="{name}" {dims[axis]}>{out}</linearGradient>'


def definitions(dark):
    out=grad("ocean","056e91 024d7a 073967 042347 04132c" if dark else "149cb5 13769e 0c5485 0b3960 08243e")
    out+=grad("deep","07375b:0 042345:.55 04152a")
    out+=grad("bank","052939 0a213b 04132b 031025")
    out+=grad("aqua","acffff:.9 18fff3:.58 08e7f5:.15 00a3c4:0","r")
    out+=grad("haze","53fff6:.72 09d8e8:.43 09a2c7:.25 0a77a2:0","r")
    out+=grad("violet","ffebff d790ff:.65 9e5cff:.24 6d42eb:0","r")
    out+=grad("sun","ffffe4 ffc765:.65 ff8c00:.16 ff8000:0","r")
    out+=grad("shadow","01061a:.86 031426:.64 032139:0","r")
    out+=grad("rays","caffff:.94 a5ffff:.38 82faff:.14 49e7ff:0")
    out+=grad("light","ffffd0:.84 fff5a0:.38 fbd77b:.18 ffc166:0")
    out+=grad("veil","a8ffff:.9 f7fffc:.47 7cfff6:.13 0eb2ca:0")
    out+=grad("glass","d9fffb 69ffec 1acdda 0481a1 04527a 071f43","d")
    out+=grad("gold","7b4527 d49043 fff4af fdbe55 844024 482636","h")
    out+=grad("lip","fff3b0 e9ae60 a3592e 482331")
    out+=grad("cap","062445 147493 42eadf 126783 0c4166 071732","h")
    out+=grad("stone","092141 185c75 399baa 257389 194968 0c3256 071937","h")
    out+=grad("flute","0a314b 78d3cc 288995 164162 041934","h")
    out+=grad("marble","174a66 165274 0b3358 081e3b")
    out+=grad("spire","5effe7 3ac0ce 1b6799 14345b 091433")
    out+=grad("pane","fffddd 67ffe9 00d9dc 1285ba")
    out+=grad("amber","fff6bc ffd764 ffad13 f57806 af350f 632023")
    out+=grad("shell","fffbf4 ccf2f2 5594af 235070 06152d")
    out+=grad("cabin","befffe 36e3ec 0782bf 10417e 061938","d")
    out+=grad("tentacle","ffcfff e788ff 8356ed:.44 b36dff:0")
    out+=grad("coral","ffb96c fc6471 c13469 6c1657 211c4b")
    out+=grad("leaf","46ecbd 078d88 086260 03213a")
    out+=grad("reef","2bb49d 104d66 072245 041329")
    out+=grad("reef2","102c4d 04162d 031123")
    out+=grad("floor","206987 0e3354 071b33 031224")
    out+=grad("fade","061328:0 031024" if dark else "09253e:0 09253e")
    out+=grad("caption","03132a 071d34" if dark else "f5faff eaf4fa")
    out+=grad("lathe","a2fdf2 3d9ea9 21516b 0b304c")
    out+=grad("bluefan","c2ffff 3dd0ee 2675b9 18285a")
    out+='<clipPath id="edge">'+rect(0,0,1200,552,"#fff",18)+'</clipPath>'
    out+='<clipPath id="foundation">'+rect(-90,-260,180,267,"#fff")+'</clipPath>'
    out+='<clipPath id="dive">'+rect(0,0,1200,350,"#fff")+'</clipPath>'
    out+='<g id="fish">'+path("M-9 0Q0 -9 11 0Q2 6 -9 0L-15 4Q-13 0 -15 -5ZM-5 -2L-5 -6 2 -3Z","#042343")+'</g>'
    out+='<g id="bubble">'+circle(0,0,4,"none",' stroke="#8dfbff" stroke-width=".65" opacity=".72"')
    out+=line("M-2 -1Q-1 -3 1 -2",ICE,1.1)+'</g>'
    out+='<path id="star" d="M0 -8Q1 -1 7 0Q1 1 0 8Q-1 1 -7 0Q-1 -1 0 -8" fill="#f7ffff"/>'
    return out


def caustics(tr,rng):
    """A broken surface and shafts of refracted light with independent drift."""
    out=rect(0,0,1200,355,"ocean")
    out+=orb(495,73,609,335,"haze",.95)+orb(502,-5,438,130,"aqua",.96)
    out+=orb(808,182,559,232,"haze",.52)
    for i in range(3):
        rays=""
        for j in range(9):
            x=rng.randint(230,920)
            z=(x-671)*.52-rng.randint(70,176)
            w=rng.randint(4,58)
            rays+=path(f"M{x} -10h{w}l{int(z+w*.7)} 359h{-int(2.5*w)}Z","rays",extra=f' opacity="{rng.choice([.12,.16,.25,.32])}"')
        dx=(i+1)*13
        drift=tr.track([(0,move(-dx,0)),(6+i*2,move(dx,0)),(16,move(-dx,0))])
        out+=group(rays,extra=drift)
    foam=""
    for i in range(85):
        x=rng.randint(-125,1220)
        y=int(rng.random()**2*36)
        w=rng.randint(20,130)
        a=.08+rng.random()*.4*(1-y/40)
        foam+=path(f"M{x} {y}q{w//4} -5 {w//2} 0t{w//2} -3q{-w//3} 7 {-w//2} 4Z",
                   "#b0ffff",extra=f' opacity="{num(a)}"')
    out+=group(foam,extra=tr.track([(0,move(-14,-4)),(4,move(20,-2)),(8,move(-14,-4))],duration=8))
    # Fine caustic networks over the brighter part of the surface.
    for j in range(9):
        s=f"M-30 {rng.randrange(5,38)}"
        for i in range(18):
            s+=f"q{rng.randint(10,45)} {rng.randint(-10,8)} 72 {rng.randrange(-4,4)}"
        out+=line(s,"#b9ffff",rng.choice([.6,.8,1.2]),' opacity=".18"')
    for i in range(120):
        x,y=rng.randrange(1200),rng.randrange(320)
        out+=circle(x,y,rng.choice([.45,.6,.75,1,1.3]),ICE,f' opacity="{rng.choice([.14,.25,.33,.6])}"')
    return out


def horizon(rng):
    out=""
    # Atmospheric perspective separates temple ruins and the inhabited foreground.
    for row,color in enumerate(["#075884","#084675","#042751"]):
        ridge=""
        for i in range(46):
            x=rng.randrange(0,1200)
            w=rng.randint(9,40)
            y=rng.randint(125+row*27,270)
            ridge+=rect(x-w/2,y,w,327-y,color)
            ridge+=rect(x-w*.6,y+3,w*1.2,4,color)
            if rng.random()<.7:
                ridge+=path(f"M{x-w/2} {y}Q{x-w/2} {y-16} {x} {y-20}Q{x+w/2} {y-16} {x+w/2} {y}Z",color)
                ridge+=line(f"M{x} {y-39}v25",color,1.9)
        out+=group(ridge,extra=f' opacity="{[.31,.39,.55][row]}"')
    out+=orb(587,257,645,142,"haze",.65)
    for x,y,k in [(185,201,.72),(605,165,1),(1150,204,.83)]:
        ruins=''
        for j in (-3,-2,-1,0,1,2,3):
            ruins+=rect(j*18-5,0,10,113,"#06476a")+rect(j*18-7,0,14,7,"#06476a")
        ruins+=path("M-75 2L0 -34 75 2Z","#06476a")+line("M-69 3H70","#06476a",7)
        ruins+=line("M-55 -2L0 -26 55 -2Z","#73dbde",2.3,' opacity=".44"')
        out+=group(ruins,f"translate({x} {y}) scale({k})",' opacity=".51"')
    out+=path("M0 238L77 227 177 271 230 252 390 279 540 254 680 281 986 236 1200 213V345H0Z","deep")
    out+=orb(586,294,624,111,"haze",.46)
    return out


def school(tr,rng,x,y,n,scale,dir_,speed):
    contents=""
    for i in range(n):
        xx=rng.randint(-96,96)
        yy=int((1-abs(xx)/155)*rng.randint(-31,31))
        k=num(rng.uniform(.46,1.1))
        fish=group(use("fish",0,0),f"translate({xx} {yy}) rotate({rng.randrange(-10,10)}) scale({k})")
        contents+=group(fish,extra=tr.track([(0,move(1,-2)),(.4+i%4*.15,move(0,3)),(1,move(1,-2))],duration=1))
    return group(group(contents,f"translate({x} {y}) scale({scale*dir_} {scale})",' opacity=".65"'),
                extra=tr.track([(0,move(-speed,0)),(8,move(speed,17)),(16,move(-speed,0))]))


def manta(tr):
    # A distant ray banks with the current above the ruined pediment.
    wing=path("M-16 1Q-30 -13 -52 -17Q-80 -23 -86 -48C-52 -34 -22 -41 7 -9L19 -2Z","#032845")
    wing+=line("M-84 -45Q-54 -32 -26 -30","#74f4ff",1.5,' opacity=".68"')
    beat=tr.track([(0,"scaleY(.55)"),(1.1,"scaleY(1.14)"),(2.66,"scaleY(.16)"),(4,"scaleY(.55)")],duration=4)
    art=group(wing,extra=beat)
    art+=group(group(wing,extra=beat),"translate(7 2) scale(.69 -.76)")
    art+=path("M-33 2Q-8 -16 16 -7L29 -12 23 -4 15 0 26 7 12 5Q-2 17 -33 2Z","#032643")
    art+=line("M-17 3Q-66 20 -113 -2T-158 -8","#032643",2.5)
    return group(art,extra=tr.track([(0,move(-260,159)+rot(-6)),(4,move(-35,125)+rot(-4)),
        (8,move(241,89)+rot(-1)),(12,move(772,135)+rot(8)),(16,move(1390,83)+rot(-11))],easing="linear"))


def jelly(tr,x,y,k,mirror):
    strands=""
    for i in range(7):
        u=-18+6*i
        height=45+(i*13)%54
        d=f"M{u} 1q-9 15 1 29t-2 27q-9 12 7 {height-57}"
        strands+=line(d,"tentacle",1.55 if i%2 else 2.6)
    drift=tr.track([(0,rot(-8)),(.9,rot(6)),(2,rot(-8))],duration=2)
    art=group(strands,extra=drift)
    head=orb(0,-12,45,40,"violet",.64)
    head+=path("M-29 2C-29 -44 25 -46 29 2Q20 -3 15 3Q5 -2 -2 5Q-11 -2 -18 4Q-23 -1 -29 2Z","tentacle","#f5c6ff",1.75)
    head+=line("M-25 -4C-16 -41 21 -38 25 -3M-16 2Q-13 -27 2 -31Q15 -25 15 0","#fff0ff",1.5)
    head+=orb(0,2,29,5,"violet")+circle(-10,-23,3,ICE)+circle(-16,-19,1.4,ICE)
    art+=group(head,extra=tr.track([(0,"scale(1,1)"),(.62,"scale(.81,1.18)"),(2,"scale(1,1)")],duration=2))
    sail=tr.track([(0,move(0,7)),(3,move(mirror*15,-21)),(8,move(0,7))],duration=8)
    return at(x,y,group(group(art,f"rotate({mirror*13}) scale({k})"),extra=sail))


def plume(tr,rng,x,y,count,scale=1):
    out=""
    for j in range(count):
        u=rng.randint(-12,12)
        drift=tr.track([(0,move(u,0)),(1,move(u+11,-22)),(2,move(u+2,-58)),
                        (3,move(u+13,-110)),(4,move(u-1,-154))],duration=4,easing="linear")
        # Vary phase without introducing an endpoint jump.
        frag=group(use("bubble",0,0),f"scale({num(rng.uniform(.28,1.02))})")
        pop=tr.fade([(0,0),(.43,.85),(2.9,.7),(4,0)],4)
        delay=f' style="animation-delay:-{num(j*4/count+.18)}s"'
        out+=group(group(frag,extra=drift+delay),extra=pop+delay)
    return group(out,f"translate({x} {y}) scale({scale})")



def band(y,w,d=6,gilt=False):
    """Elliptical courses and undercuts give each cornice a curved front edge."""
    return (rect(-w,y,w*2,d,"gold" if gilt else "stone")
            +orb(0,y+d,w,w*.15,"gold" if gilt else "stone")
            +orb(0,y,w,w*.15,"lip" if gilt else "lathe")
            +line(f"M{-w} {y}q{w} {num(.31*w)} {2*w} 0",GOLD if gilt else "#88eef3",1.35))


def lancet(x,y,w,h,light):
    d=f"M{-w} {h}V{w}Q{-w} 1 0 {-w}Q{w} 1 {w} {w}V{h}Z"
    arch=path(d,light,"#001f37",2.1)
    arch+=line(f"M0 {-w}V{h}M{-w} {int(h*.48)}H{w}","#225369",1.15)
    return at(x,y,arch)


def palace(kind: int) -> str:
    """Architectural modules are authored in a 100 by 190 local coordinate system."""
    peak=kind==3
    body=rect(-33,-125,66,126,"stone")
    body+=path("M-32 -118L-42 -94V0H-32ZM32 -118L42 -94V0H32Z","cap")
    body+=rect(-28,-119,56,105,"marble")
    body+=band(-117,36,4,True)
    for j in (-2,-1,0,1,2):
        body+=lancet(j*11,-98+(2-abs(j))*1.5,4,24,"pane" if (j+kind)%3 else "glass")
    body+=band(-73,34,3,True)
    body+=band(-68,38,4)
    # Recessed portico and the two nested trims on the entrance.
    body+=path("M-23 -3V-39Q-23 -61 0 -62Q23 -61 23 -39V-3Z","#031a31","#68c9c7",2)
    body+=path("M-13 -1V-35Q-13 -47 0 -56Q13 -47 13 -35V-1Z","pane" if kind%2 else "glass",GOLD,1.6)
    body+=line("M0 -54V-4M-12 -31H12M-9 -44L0 -35 9 -44","#0c4a62",2.1)
    body+=orb(0,-20,28,40,"aqua",.52)
    for j in (-1,1):
        for x in (24,33):
            body+=rect(j*x-3.7,-64,7.4,59,"flute")
            body+=rect(j*x-5,-64,10,4,"lip")
            body+=rect(j*x-5,-12,10,7,"lip")
        body+=rect(j*30-3,-113,6,43,"flute")
        body+=path(f"M{j*40} -17L{j*40} -65 {j*46} -81 {j*49} -8Z","flute")
        body+=circle(j*40,-67,2.4,GOLD)
    body+=band(-126,41,5)+band(-132,42,4,True)
    if kind in (0,3):
        body+=path("M-37 -132C-37 -157 -16 -155 0 -178C16 -155 37 -157 37 -132Q0 -121 -37 -132Z",
                   "cap","#99ded2",1.6)
        for x in (-30,-17,0,17,30):
            body+=line(f"M0 -174Q{x} -152 {x} {-126-abs(x)//6}",GOLD if peak else "#71ebe1",1.6)
        body+=orb(-13,-149,10,4,"aqua",.54)
        body+=line("M0 -172V-188",GOLD,2.8)
        if peak:
            body+=path("M0 -212L-6 -197 -2 -200V-186Q-15 -187 -14 -197L-10 -194 -15 -207"
                       " -21 -194 -17 -197Q-17 -181 -2 -181V-171H2V-181Q17 -181 17 -197"
                       "L21 -194 15 -207 10 -194 14 -197Q15 -187 2 -186V-200L6 -197Z",
                       "lip","#673a27",.9)
        else:
            body+=circle(0,-186,4,GOLD)
    elif kind==1:
        body+=path("M-48 -130L0 -172 48 -130 0 -125Z","stone",GOLD,2.4)
        body+=path("M-31 -134L0 -163 31 -134Z","deep","#1ee3d3",2)
        body+=path("M0 -157L7 -145 0 -136 -7 -145Z","pane",GOLD,1.4)
        for x in (-40,0,40):
            y=-170 if not x else -135
            body+=path(f"M{x-4} {y}l4 -18 4 18Z","gold")
    else:
        body+=rect(-23,-156,46,26,"stone")
        for j in (-1,0,1):
            body+=lancet(j*14,-149,4,14,"pane")
        body+=band(-158,29,3,True)
        body+=path("M-26 -158L0 -185 26 -158 0 -153Z","glass",GOLD,1.8)
        body+=path("M0 -185L3 -153 25 -158Z","cap")
        body+=circle(0,-186,3,GOLD)
    body+=band(-8,47,4,True)+band(-3,50,7)
    return f'<g id="city{kind}">{body}</g>'


def bridge(span):
    w=span
    mid=w/2
    a=min(37,span*.32)
    color="#052944"
    ly=path(f"M0 0H{w}V56H{w-7}Q{w-4} {30-a} {mid} 9Q4 {30-a} 7 56H0Z","stone")
    ly+=line(f"M7 53Q4 {30-a} {mid} 9Q{w-4} {30-a} {w-7} 53","#36c8c7",1.6)
    ly+=rect(0,-5,w,6,"lip")
    ly+=line(f"M0 -14H{w}",color,3)
    for i in range(int(w//9)):
        ly+=rect(9*i,-14,3,10,"flute")
    ly+=rect(mid-2,-20,4,20,"gold")+circle(mid,-22,2,GOLD)+circle(mid,-22,10,"sun")
    return ly


def tower(tr,t,kind):
    # Keep measured heights visible before and after each short ascent.
    peak=t.peak
    x=t.x
    h=t.height
    width=t.width
    q=t.at
    dy=.44*h
    hover=tr.track([(0,move(0,dy)),(q-1.03,move(0,dy)),(q-.10,move(0,-4)),
                    (q+.3,move(0,0)),(13.05,move(0,0)),(15.6,move(0,dy)),(16,move(0,dy))])
    light="sun" if peak else "aqua"
    art=use(f"city{kind}",0,0)
    art+=group(orb(0,-94,48,78,light,.79)+orb(0,-19,37,35,light,.96)+
               line("M-29 -65V-14M29 -65V-14",GOLD if peak else CYAN,2),
               extra=tr.window(q-.42,q+.38,.36,.62))
    crown=-201 if peak else -184
    art+=orb(0,crown,30,30,light,.54)
    art+=group(orb(0,crown,58,54,light,.88)+use("star",0,crown),
               extra=tr.window(q-.43,q+.23,.36,.54))
    part=group(art,f"scale({num(width/100)} {num(h/190)})")
    static=group(group(part,extra=hover),extra=' clip-path="url(#foundation)"')
    # Arc-shaped sonar echo radiates from the illuminated rooftop.
    # Each echo train uses the week's highest daily contribution level.
    for i in range(t.level):
        start=q-.12+i*.17
        ring=circle(0,0,25,"none",f' stroke="{GOLD if peak else ICE}" stroke-width="1.6"')
        distance=num(min(2.5,.65+width/50))
        travel=tr.track([(0,"scale(.15)"),(start,"scale(.15)"),
                        (start+.96,f"scale({distance})"),(16,f"scale({distance})")])
        static+=group(group(group(ring,extra=travel),f"translate(0 {num(-h)}) scale(1 .38)"),
                      extra=tr.window(start,start+.29,.12,.67))
    if peak:
        static+=group(group(orb(0,-h,59,60,"sun",.45),
                      extra=tr.fade([(0,.32),(1,1),(2,.32)],2)),extra=hover)
    return at(x,299,static,f' data-week="{t.start}" data-total="{t.total}" data-level="{t.level}"')


def city(tr,p):
    out=path("M0 301Q177 275 298 296T545 299Q720 287 884 292T1200 298V354H0Z","floor")
    for i,t in enumerate(p.towers):
        if i:
            prev=p.towers[i-1]
            if t.x-prev.x>40:
                out+=at(prev.x,261,bridge(round(t.x-prev.x)))
        out+=orb(t.x,311,t.width*.79,11,"shadow",.93)
    for j,t in enumerate(p.towers):
        out+=tower(tr,t,3 if t.peak else (j+t.week)%3)
    # Terraformed steps, faint reflected light on the paving stones.
    for t in p.towers:
        w=t.width
        out+=orb(t.x,308,w*.62,10,"stone")
        out+=orb(t.x,307,w*.55,7,"lathe")
        out+=at(t.x,303,group(use("steps",0,0),f"scale({num(w/100)} 1)"))
        out+=orb(t.x,321,w*.63,27,"sun" if t.peak else "aqua",.3)
    if not p.towers:
        out+=orb(600,300,320,42,"haze",.65)
        out+=label(600,222,"The city sleeps",25,"#d7ffff","middle",600)
        out+=label(600,248,"An active week raises the first tower.",16,"#a3d5e9","middle")
    return out


def steps():
    out=""
    for i in range(6):
        w=16+i*4
        out+=rect(-w,i*4,w*2,4,"lathe")
        out+=line(f"M{-w} {i*4}H{w}","#7fd7d4",.8)
    return f'<g id="steps">{out}</g>'


def foliage(tr,rng,x,y,k,coral):
    # Branches are round-tipped and fork in a staggered fan.
    if coral:
        plant=""
        for i in range(5):
            hue=["#922e60","#be365e","#fe6966","#ee8663","#ec4b77"][i]
            dx=(i-2)*14
            h=rng.randint(37,68)
            plant+=line(f"M0 0Q{dx} -19 {dx} {-h}",hue,5)
            for j in (-1,1):
                m=dx+j*rng.randint(7,14)
                top=-h+rng.randint(-9,4)
                plant+=line(f"M{dx} {-h+19}Q{m} {-h+18} {m} {top}",hue,3.8)
                plant+=circle(m,top,2.3,"#ffb279")
            plant+=circle(dx,-h,2.8,"#ffbd86")
    else:
        plant=""
        for i in range(6):
            dx=(i-2)*12
            h=rng.randint(35,89)
            d=f"M0 0Q{dx-17} {-h*.46} {dx} {-h}Q{dx-2} {-h*.68} 5 0Z"
            plant+=path(d,"leaf" if i%2 else "bluefan")
            plant+=line(f"M0 0Q{dx-8} {-h*.53} {dx} {-h+6}","#8fffef",.75,' opacity=".55"')
    sway=tr.track([(0,rot(-5)),(1.5+rng.random(),rot(6)),(4,rot(-5))],duration=4)
    return group(group(plant,extra=sway),f"translate({x} {y}) scale({k})")


def reef(tr,rng):
    out=""
    for flip in (1,-1):
        edge=path("M0 75Q70 138 49 194L98 244 76 272 165 305 300 352H0Z","reef")
        edge+=path("M0 142L25 184 21 213 66 246 36 288 115 304 338 357H0Z","reef2")
        for x,y,k,c in [(18,233,1.16,0),(78,290,.91,1),(126,329,1.08,0),(180,346,.71,1),
                        (227,357,.66,0),(28,337,1.41,1),(93,352,1.19,0),(285,356,.43,0)]:
            edge+=foliage(tr,rng,x,y,k,c)
        for i in range(15):
            x=rng.randint(0,193)
            y=int(280+.37*x)+rng.randint(0,32)
            edge+=orb(x,y,rng.randint(9,29),rng.randint(10,26),"reef2")
            edge+=circle(x,y-9,rng.choice([1.6,2.3,3]),CYAN)+circle(x,y-9,9,"aqua",' opacity=".56"')
        out+=group(edge,"" if flip==1 else "translate(1200 0) scale(-1 1)")
    for i in range(30):
        x=rng.randrange(243,948)
        out+=orb(x,rng.randrange(337,357),rng.randint(12,39),rng.randint(6,18),"reef2")
    for x,k in [(342,.46),(396,.31),(725,.36),(864,.45)]:
        out+=foliage(tr,rng,x,357,k,x>765)
    return out+rect(0,321,1200,30,"fade")



def minisub(tr):
    """An articulated survey sub. The lens and the external scan beam share one origin."""
    wake=""
    for i in range(12):
        dx=-(i%4+1)*13
        y=(i*13)%19-6
        delay=f' style="animation-delay:-{num(i*1.71)}s"'
        drift=tr.track([(0,move(0,0)),(1,move(dx-23,y-7)),(2,move(dx-90,y-46))],duration=2,easing="linear")
        pop=tr.fade([(0,0),(.22,.8),(1,.62),(2,0)],2)
        bub=group(use("bubble",0,0),f"scale({num(.3+(i%3)*.24)})")
        wake+=at(-76,y,group(group(bub,extra=drift+delay),extra=pop+delay))
    art=wake+orb(-74,4,31,23,"aqua",.45)
    # Propeller, protective ring, rudder, trim and landing rails.
    art+=orb(-73,3,7,19,"deep")+rect(-77,0,24,6,"gold")
    blade=path("M-3 0Q-12 -19 2 -15Q6 -10 2 1Q10 17 -2 16Q-7 9 -3 0Z","shell")
    spin=tr.track([(0,"scaleY(1)"),(.055,"scaleY(.08)"),(.125,"scaleY(1)")],duration=.125)
    art+=at(-76,3,group(blade,extra=spin))
    art+=orb(-71,3,8,20,"none",1).replace('fill="none"','fill="none" stroke="#61a1bd" stroke-width="2"')
    art+=path("M-55 1L-68 -24 -55 -23 -31 -4 -32 10 -58 25 -66 24Z","amber","#051c36",2)
    art+=path("M-39 17L-30 31H-16L-11 20M15 17L20 30H30L34 19","none","#08213c",5)
    art+=line("M-43 32H35L42 29","#93bad0",4)
    art+=line("M-43 34H35L42 31","#153d59",2)
    art+=rect(-19,-33,29,17,"stone",4)+rect(-16,-36,23,6,"amber",2)
    art+=line("M-8 -36V-45Q-8 -49 -4 -49H4","#02142c",6)
    art+=line("M-9 -36V-46Q-9 -50 -4 -50H4","#80c7d5",2.4)
    art+=rect(1,-53,8,8,"gold",2)
    art+=circle(9,-49,2.6,"#ff905a")
    art+=group(circle(9,-49,10,"sun"),extra=tr.fade([(0,.1),(.34,1),(1,.1)],1))
    art+=path("M-66 -7Q-36 -29 -3 -28H21Q56 -26 62 -2Q61 20 29 26L-9 25Q-41 21 -65 10Z","amber","#06172d",2.5)
    art+=path("M-58 7Q-7 21 41 12L51 19Q32 29 -14 23Q-51 17 -58 7Z","deep")
    art+=path("M-54 -12Q-19 -27 22 -24L13 -19Q-23 -21 -54 -12Z","#fff5b3")
    art+=path("M-46 -18Q-31 -1 -42 17L-33 19Q-23 -3 -37 -21Z","shell","#473a30",1)
    art+=path("M-58 0H-18L-31 7 -63 5Z","amber","#803517",1.4)
    art+=rect(-19,-9,27,17,"#092442",5)
    for i in range(3):
        art+=rect(-15+7*i,-6,3.4,11,"#45fefa",1.3)
    art+=circle(36,-2,29,"shell",' stroke="#052343" stroke-width="2"')
    art+=circle(36,-2,25,"#031e3a")+circle(37,-3,21.4,"cabin")
    art+=path("M19 -7Q24 -25 43 -22Q57 -16 57 -3Q41 -15 19 -7Z","#a8fcff",'#8efffc',.5,' opacity=".53"')
    art+=line("M23 -13Q28 -21 42 -20",ICE,3.3)
    art+=orb(49,-11,2.7,3.3,ICE)
    art+=path("M20 8Q35 17 55 3Q49 16 37 18Q25 17 20 8","#044473")
    for i in range(10):
        theta=math.pi*i/5
        art+=circle(36+26.5*math.cos(theta),-2+26.5*math.sin(theta),1.3,GOLD)
    art+=circle(54,18,7,"gold")+circle(54,18,4,ICE)+circle(54,18,17,"sun")
    beam=path("M49 18L64 279 272 253 58 16Z","light",extra=' opacity=".77"')
    beam+=path("M52 18L112 270 190 270 56 19Z","veil",extra=' opacity=".48"')
    beam+=path("M55 18L121 238 163 268Z","light",extra=' opacity=".58"')
    light=tr.fade([(0,.73),(1,.94),(2,.73)],2)
    craft=group(beam,extra=light)+art
    # The hull pitches by a few degrees around its buoyancy centre.
    bob=tr.track([(0,move(0,-5)+rot(-3)),(2,move(0,6)+rot(2)),(4,move(0,-5)+rot(-3))],duration=4)
    diver=group(group(craft,extra=bob),extra=' transform="translate(550 75)"'+
                tr.track([(0,move(-190,75)),(16,move(1410,75))],easing="linear"))
    return group(diver,extra=tr.fade([(0,0),(.8,1),(14.5,1),(16,0)]))


def scout(tr):
    """A distant research sub cruises behind the temples on a return heading."""
    hull=path("M-57 1Q-51 -22 -13 -22Q28 -22 62 -2L53 8Q18 25 -30 18Q-57 14 -57 1Z","deep","#56d2d2",2)
    hull+=path("M-21 -20L-14 -33H6L15 -19M46 -9L68 -19V13L45 6Z","#044065","#78c6d2",2)
    hull+=line("M-7 -32V-44H-16","#03345c",5)
    for x in (-28,-11,6,23):
        hull+=circle(x,-2,5,"aqua")+circle(x,-2,2.4,ICE)
    hull+=line("M-44 8Q-14 18 24 9","#21c5c8",2)
    signal=tr.fade([(0,.4),(.76,1),(2,.4)],2)
    hull+=group(circle(-53,0,22,"sun")+circle(-53,0,4,ICE),extra=signal)
    hull=path("M-51 -2L-179 34 -136 78 -52 3Z","veil",extra=' opacity=".54"')+hull
    return group(group(hull,"scale(.43)",' opacity=".79"'),
                 extra=' transform="translate(825 137)"'+tr.track([
                    (0,move(1310,138)),(4,move(950,153)),(8,move(600,130)),
                    (12,move(256,156)),(16,move(-100,128))],easing="linear"))


def label(x,y,words,size,ink,align="start",weight=400,extra=""):
    return (f'<text x="{num(x)}" y="{num(y)}" text-anchor="{align}" fill="{ink}" '
            f'font-size="{size}" font-weight="{weight}"{extra}>{words}</text>')


def panel(tr,p,dark):
    bright="#e6ffff" if dark else "#08283e"
    dim="#9cb8cf" if dark else "#385a76"
    strong="#54eed5" if dark else "#007d79"
    accent=GOLD if dark else "#9f5309"
    rule="#193853" if dark else "#b6ced8"
    out=rect(0,350,1200,202,"caption")
    out+=line("M0 350H1200",rule,1.5)
    # A restrained trident wordmark separates scenery from exact data.
    trident=path("M0 -18L-5 -7 -1.6 -10V2Q-10 2 -10 -6L-7 -4 -12 -13 -16 -3 -13 -5"
                 "Q-13 5 -2 6V17H2V6Q13 5 13 -5L16 -3 12 -13 7 -4 10 -6Q10 2 1.6 2V-10L5 -7Z",accent)
    out+=at(51,380,trident)
    out+=label(80,387,"ATLANTIS",22,bright,"start",700,' letter-spacing="4"')
    out+=line("M258 368v24M869 368v24M36 408H1164",rule,1)
    for x,count,text in [(353,p.total,"contributions"),(582,p.active,"active day" if p.active==1 else "active days"),(758,len(p.towers),"tower" if len(p.towers)==1 else "towers")]:
        out+=label(x,387,f"{count:,}",23,strong,"end",700)+label(x+10,386,text,17,dim)
    # The live week label persists until the spot approaches the next crown.
    frames=[(0,1),(16,1)]
    if p.towers:
        first=p.towers[0].at
        last=p.towers[-1].at
        frames.extend([(first-.77,1),(first-.54,0),(last+.79,0),(last+1.05,1)])
    baseline=label(913,386,"Peak week",17,dim)+label(1154,387,f"{p.peak:,}",23,accent,"end",700)
    out+=group(baseline,extra=tr.fade(frames))
    color=(["#15334a","#105e70","#0c909a","#1acdac","#6af5cf"] if dark else
           ["#d3e4ee","#9fdfdd","#55bfb7","#139d99","#007371"])
    ox,oy=94,425
    pitch=20.25
    # Most tiles share one definition. Each date retains its original title.
    for r,day in ((1,"Mon"),(3,"Wed"),(5,"Fri")):
        out+=label(78,oy+r*14+10,day,13,dim,"end")
    calendar_svg=""
    for d in p.days:
        x=ox+pitch*d.week
        y=oy+14*d.row
        if d.date.day==1 and x<1130:
            calendar_svg+=label(x,541,calendar.month_abbr[d.date.month],13,dim)
        calendar_svg+=(f'<use href="#day{d.level}" x="{num(x)}" y="{y}"><title>'
                       f'{d.date}: {d.count} contributions</title></use>')
    for i,t in enumerate(p.towers):
        lo=(p.towers[i-1].at+t.at)/2 if i else t.at-.65
        hi=(t.at+p.towers[i+1].at)/2 if i+1<len(p.towers) else t.at+.91
        lo=min(t.at-.04,lo)
        hi=max(t.at+.04,hi)
        a=tr.window(lo-.036,hi-.036,.072,.072)
        out+=group(label(912,386,t.start.strftime("Week of %b %d"),17,dim)+
                   label(1154,387,f"{t.total:,}",23,accent,"end",700),extra=a)
        x=ox+t.week*pitch
        focus=rect(x-2.7,oy-4,21,102,"none",4,f' stroke="{accent}" stroke-width="1.8"')
        for d in p.days:
            if d.week==t.week and d.count:
                focus+=rect(x,oy+14*d.row,15.7,10.8,accent,2.5)
        calendar_svg+=group(focus,extra=a)
    out+=calendar_svg
    cells="".join(f'<g id="day{i}">'+rect(0,0,15.7,10.8,c,2.5)+'</g>' for i,c in enumerate(color))
    return cells,group(out,extra=' font-family="Segoe UI,Arial,sans-serif"')


def render(p:Plan,dark:bool,origin:str)->str:
    tr=Tracks()
    rng=random.Random(p.seed)
    bg=caustics(tr,rng)+horizon(rng)
    bg+=school(tr,rng,556,122,12,.75,-1,185)
    bg+=school(tr,rng,266,152,10,.59,1,102)
    bg+=school(tr,rng,933,74,9,.63,1,158)
    bg+=scout(tr)+manta(tr)
    centre=city(tr,p)
    life=jelly(tr,99,104,.92,1)+jelly(tr,162,133,.53,-1)
    life+=jelly(tr,1112,110,.79,-1)+jelly(tr,1154,146,.54,1)
    for x,y,s in [(123,289,.83),(321,324,.66),(673,302,.58),(997,328,.84),(1134,266,.87)]:
        life+=plume(tr,rng,x,y,7,s)
    art=group(bg+centre+life+minisub(tr)+reef(tr,rng),extra=' clip-path="url(#dive)"')
    cells,caption=panel(tr,p,dark)
    defs=definitions(dark)+cells+steps()+"".join(palace(i) for i in range(4))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 552" width="1200" height="552" '
            f'role="img" aria-labelledby="title desc" data-source="{origin}" '
            'stroke-linejoin="round" stroke-linecap="round">'
            f'<title id="title">Atlantis · {p.total:,} GitHub contributions</title>'
            f'<desc id="desc">{p.days[0].date} to {p.days[-1].date}. {p.active} active days, '
            f'{len(p.towers)} active weeks. Each tower represents an active week, with height scaled '
            f'by the square root of the week’s total. The submarine illuminates corresponding dates. '
            f'The peak week had {p.peak} contributions.</desc>'
            f'<defs>{defs}</defs>{tr.css()}<g clip-path="url(#edge)">{art}{caption}</g></svg>')
