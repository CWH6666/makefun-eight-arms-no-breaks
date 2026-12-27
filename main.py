"""Eight Arms, No Breaks. A little scanline print shop and a very busy kitchen."""

import math
import os
import random
import struct
import zlib
from functools import lru_cache
from pathlib import Path

SIZE, SS = 1200, 2
N = SIZE * SS
canvas = [bytearray(3 * N) for _ in range(N)]
INK = "110F20"
NAVY = "172C3C"
RED = "EF5648"
DARK = "A92E40"
PEACH = "FFAA87"
GOLD = "FFB63E"
CREAM = "FFF2D2"
GREEN = "76AD55"
WHITE = "FFFCED"
LIGHT = "FF8160"
RUST = "D33938"
LEMON = "FFDF74"
BRASS = "C96524"
STEEL = "7596A3"
ICE = "CBEBDF"
TAU = math.tau
sin, cos = math.sin, math.cos


def mix(a, b, t):
    return bytes(round(i + (j-i)*t) for i, j in zip(bytes.fromhex(a), bytes.fromhex(b))).hex()


def gradient(y0, y1, a, b):
    return lambda y: mix(a, b, max(0, min(1, (y-y0)/(y1-y0))))


@lru_cache(maxsize=512)
def blend_table(value, alpha):
    return bytes((v*(255-alpha)+value*alpha+127)//255 for v in range(256))


def span(y, left, right, color, alpha):
    x = max(0, round(left)) * 3
    end = min(N, round(right)) * 3
    if end <= x:
        return
    row = canvas[y]
    rgb = bytes.fromhex(color(y/SS) if callable(color) else color)
    if alpha == 255:
        row[x:end] = rgb * ((end-x)//3)
    else:
        for k, value in enumerate(rgb):
            row[x+k:end:3] = row[x+k:end:3].translate(blend_table(value, alpha))


def ellipse(x, y, rx, ry, c, alpha=255):
    x, y, rx, ry = x*SS, y*SS, rx*SS, ry*SS
    for j in range(max(0, round(y-ry)), min(N, round(y+ry))):
        half = rx * math.sqrt(max(0, 1-((j+.5-y)/ry)**2))
        span(j, x-half, x+half, c, alpha)


def dot(x, y, r, c, alpha=255):
    ellipse(x, y, r, r, c, alpha)


def poly(points, c, alpha=255):
    """Even-odd scan conversion. Sample at the center of each subpixel."""
    lo = max(0, round(min(p[1] for p in points)*SS))
    hi = min(N, round(max(p[1] for p in points)*SS))
    crossings = [[] for _ in range(hi-lo)]
    for (a, b), (x, y) in zip(points[-1:]+points[:-1], points):
        if b > y:
            a, b, x, y = x, y, a, b
        if b == y:
            continue
        m = (x-a)/(y-b)
        start = max(lo, round(b*SS))
        v = a*SS + (start+.5-b*SS)*m
        for j in range(start, min(hi, round(y*SS))):
            crossings[j-lo].append(v)
            v += m
    for j, xs in enumerate(crossings, lo):
        xs.sort()
        for i in range(1, len(xs), 2):
            span(j, xs[i-1], xs[i], c, alpha)


def rect(x, y, w, h, c):
    for j in range(max(round(y*SS), 0), min(round((y+h)*SS), N)):
        span(j, x*SS, (x+w)*SS, c, 255)


def path(start, *commands):
    """Flatten line, quadratic and cubic Bezier segments."""
    pts = [start]
    for cmd in commands:
        x, y = pts[-1]
        if len(cmd) == 2:
            pts.append(cmd)
            continue
        a, b, u, v = cmd[:4]
        if len(cmd) == 4:
            d, e = (2*a+u)/3, (2*b+v)/3
            a, b = (2*a+x)/3, (2*b+y)/3
        else:
            d, e, u, v = cmd[2:]
        n = max(10, int((math.hypot(x-a,y-b)+math.hypot(d-a,e-b)+math.hypot(u-d,v-e))/6))
        for i in range(1, n+1):
            t = i/n
            s = 1-t
            pts.append((s**3*x+3*s*t*(s*a+t*d)+t**3*u, s**3*y+3*s*t*(s*b+t*e)+t**3*v))
    return pts


def line(pts, width, c):
    r = width/2
    dot(*pts[0], r, c)
    for (a, b), (x, y) in zip(pts, pts[1:]):
        dx, dy = x-a, y-b
        length = math.hypot(dx, dy)
        if length:
            u, v = dy*r/length, -dx*r/length
            poly([(a+u,b+v), (x+u,y+v), (x-u,y-v), (a-u,b-v)], c)
            dot(x, y, r, c)


def shape(pts, c, w=6, edge=INK):
    poly(pts, c)
    if w:
        line(pts + [pts[0]], w, edge)


def arc(x, y, rx, ry, start=0, end=TAU, angle=0, n=48):
    pts = []
    for i in range(n+1):
        a = start + i*(end-start)/n
        u, v = rx*cos(a), ry*sin(a)
        pts.append((x+u*cos(angle)-v*sin(angle), y+v*cos(angle)+u*sin(angle)))
    return pts


def oval(x, y, rx, ry, angle, c, w=0, edge=INK):
    shape(arc(x,y,rx,ry,angle=angle), c, w, edge)


def glow(x, y, r, c):
    for i in range(42, 0, -1):
        dot(x, y, r*i/42, c, 1 + (42-i)//5)


def sparkle(x,y,r,c=CREAM):
    poly([(x,y-r), (x+r*.2,y-r*.2), (x+r*.74,y), (x+r*.2,y+r*.2),
          (x,y+r), (x-r*.2,y+r*.2), (x-r*.74,y), (x-r*.2,y-r*.2)], c)


def frames(pts):
    """Return distance and local unit normal along a stroke."""
    lengths = [0]
    for p, q in zip(pts, pts[1:]):
        lengths.append(lengths[-1]+math.dist(p,q))
    for i, (x,y) in enumerate(pts):
        a,b = pts[max(0,i-1)]
        u,v = pts[min(i+1,len(pts)-1)]
        length = math.hypot(u-a,v-b) or 1
        yield lengths[i]/lengths[-1], x, y, (b-v)/length, (u-a)/length


def ribbon(pts, width, c, alpha=255):
    left, right = [], []
    for t,x,y,u,v in frames(pts):
        r = width(t)
        left.append((x+u*r, y+v*r))
        right.append((x-u*r, y-v*r))
    poly(left+right[::-1], c, alpha)


def arm(pts, start, end, side, suckers, visible_from=0):
    """Taper a pair of offset contours, then print the ventral stripe and cups."""
    samples = [sample for sample in frames(pts) if sample[0]>=visible_from]
    def radius(t):
        return start+(end-start)*t**1.33
    def edge(f, extra=0):
        return [(x+u*side*f*(radius(t)+extra),
                 y+v*side*f*(radius(t)+extra)) for t,x,y,u,v in samples]
    for c,pad in ((INK,6), (DARK,0)):
        poly(edge(-1,pad)+edge(1,pad)[::-1], c)
        if not visible_from:
            dot(*pts[0], start+pad, c)
        dot(*pts[-1], end+pad, c)
    poly(edge(-1)+edge(.46)[::-1], RED)
    poly(edge(.28)+edge(.52)[::-1], RUST)
    dot(*pts[-1], end, RED)
    poly(edge(-.96)+edge(-.76)[::-1], LIGHT)
    highlight = [p for p,s in zip(edge(-.86),samples) if .47<s[0]<.66]
    if highlight:
        line(highlight, 4, PEACH)
    last_cup = None
    for i in range(suckers):
        dist = .10 + .84*(1-(1-i/max(1,suckers-1))**1.38)
        if dist<visible_from:
            continue
        t,x,y,u,v = min(samples, key=lambda s: abs(s[0]-dist))
        r = radius(t)
        x += side*u*r*.65
        y += side*v*r*.65
        if last_cup and math.dist(last_cup,(x,y))<r*.97:
            continue
        last_cup = x,y
        a = math.atan2(-u,v)
        oval(x,y,r*.34,r*.235,a,PEACH,2.5,"84243A")
        oval(x,y+1,r*.166,r*.106,a,"BD4447")
    dot(pts[-1][0]-end*.2,pts[-1][1]-end*.46,end*.22,LIGHT)


def steam(x,y,h,w,lean=0,alpha=145):
    pts = path((x,y), (x-w*1.1,y-h*.28,x+w*1.4,y-h*.37,x+lean*.5,y-h*.62),
               (x-w+lean,y-h*.78,x+lean-w*.22,y-h*.93,x+lean,y-h))
    ribbon(pts, lambda t:w*.39*sin(math.pi*t)**.8*(1.32-t*.7), WHITE, alpha)


def drop(x,y,r,angle=0,c="71DCE4"):
    def p(u,v):
        return (x+r*(u*cos(angle)-v*sin(angle)),y+r*(u*sin(angle)+v*cos(angle)))
    shape(path(p(0,-1.8), (*p(-.5,-1),*p(-1,.1),*p(-1,.45)),
               (*p(-1,1.76),*p(1,1.76),*p(1,.45)), (*p(1,-.2),*p(.4,-1.3),*p(0,-1.8))),
          c, min(4,r*.27))
    dot(*p(-.33,.33),r*.26,WHITE)


def lantern(x):
    glow(x,127,229,GOLD)
    rect(x-6,0,12,258,INK)
    for y in (17,219):
        rect(x-45,y,90,26,INK)
        rect(x-38,y+6,75,4,BRASS)
    ellipse(x,131,79,103,INK)
    for i in range(49):
        ellipse(x,131,73-i,97-i*1.1,mix("F06124","FFE68A", min(i/42,1)))
    for j in range(-5,6):
        y = 131 + j*16
        r = 73*math.sqrt(1-((y-131)/97)**2)
        line(path((x-r,y),(x,y+10,x+r,y)),2.7,"DA7427")
    # The lanterns and noren share a steaming bowl crest.
    crest(x,135,.85,"992832")
    dot(x,256,8,BRASS)
    poly([(x-5,264),(x+5,264),(x+10,299),(x-11,299)],RED)
    rect(x-7,270,14,4,GOLD)


def crest(x,y,s,c):
    line(arc(x,y,43*s,43*s),4*s,c)
    line([(x-29*s,y+4*s),(x+29*s,y+4*s)],4*s,c)
    poly(arc(x,y+8*s,27*s,14*s,0,math.pi),c)
    line([(x-10*s,y+25*s),(x+10*s,y+25*s)],4*s,c)
    for i in (-1,0,1):
        u = x+i*14*s
        line(path((u,y-4*s),(u-10*s,y-15*s,u+7*s,y-15*s,u,y-25*s)),4*s,c)


def ticket(x,y,tilt=0,scale=1):
    def p(u,v):
        return (x+(u*cos(tilt)-v*sin(tilt))*scale,y+(v*cos(tilt)+u*sin(tilt))*scale)
    shape([p(-40,0),p(40,0),p(40,117)]+[p(40-8*i,117-5*(i%2)) for i in range(1,11)],
          CREAM,4)
    line([p(-25,18),p(24,18)],6*scale,RED)
    for j in range(4):
        line([p(-25,33+j*13),p(6-j%2*9,33+j*13)],3.6*scale,NAVY)
        line([p(17,33+j*13),p(25,33+j*13)],3*scale,NAVY)
    line([p(-25,88),p(24,88)],2*scale,BRASS)
    line([p(4,99),p(24,99)],4*scale,RED)


def kitchen():
    rect(0,0,1200,1200,gradient(180,850,NAVY,"345562"))
    for x in range(0,1201,150):
        rect(x,130,6,755,"152838")
        rect(x+6,130,2,755,"345161")
    for y in (358,592,813):
        rect(0,y,1200,16,NAVY)
        rect(0,y,1200,3,"456573")
    # Dark split shop curtain with a repeating seigaiha hem.
    for x in (0,240,480,720,960):
        shape(path((x,-5),(x+235,-5),(x+230,134),(x+125,155,x+7,135)),
              gradient(0,140,"10182C","254B61"),6)
        for k in range(5):
            for r in (8,15,21):
                line(arc(x+31+k*43,120,r,r,math.pi,TAU),2.4,"477482")
        line(path((x+9,125),(x+125,144,x+228,124)),4,"79A3A1")
        poly([(x+10,0),(x+33,0),(x+18,120)],"132538")
    dot(600,61,57,"162B41")
    crest(600,61,1.13,"F9D799")
    line([(160,151),(1040,151)],17,INK)
    line([(160,148),(1040,148)],6,"95705A")
    for x,t in [(207,.06),(277,-.09),(810,.08),(877,-.04)]:
        ticket(x,153,t,.69)
        rect(x-10,142,20,20,"4D6472")
        rect(x-7,144,14,5,ICE)
    lantern(85)
    lantern(1115)
    rect(0,880,1200,320,gradient(880,1200,"9E4A36","EE9350"))
    rect(0,877,1200,10,INK)
    for y in (904,1004,1147):
        rect(0,y,1200,6,"672E2C")
        rect(0,y+6,1200,4,"F39A54")
    rng = random.Random(78)
    for _ in range(86):
        x,y = rng.randrange(-100,1200),rng.randrange(897,1200)
        ellipse(x,y,rng.randrange(10,102),rng.random()*2+.4,rng.choice(["9F4430","FFB065"]))


def stick(a,b,width=13,metal=False):
    x,y = a
    u,v = b
    def at(t):
        return (x+(u-x)*t,y+(v-y)*t)
    line([a,b],width+7,INK)
    line([a,b],width,STEEL if metal else "D78035")
    line([(x,y-width*.22),(u,v-width*.22)],width*.32,ICE if metal else LEMON)
    if not metal:
        line([a,at(.22)],width,"932636")
        for t in (.04,.08,.19):
            line([at(t),at(t+.012)],width,GOLD)


def lift():
    stick((61,312),(399,202))
    stick((73,344),(406,220))
    arm(path((460,432),(359,387,192,472,148,354),(122,284,188,246,208,293),
             (215,310,209,322,193,326)),50,15,-1,11)
    # Loops draped over both sticks, with a few longer, loose ends.
    for i in range(9):
        x = 269+12*i
        y = 251-i*4
        h = [164,194,203,181,226,216,198,179,215][i]
        pts = path((x-10,y+19),(x-17,y-16,x+6,y-22,x,y+18))
        for j in range(1,61):
            t = j/60
            pts.append((x-23*sin(t*3.1)+7*sin(t*12+i*.41)*sin(t*2.45),
                        y+18+t*h))
        if i in (1,4,7):
            a,b = pts[-1]
            pts += path((a,b),(a+16,b+20,a+26,b+8,a+20,b-11))[1:]
        line(pts,15,"933B20")
        line(pts,10,GOLD)
        line([(u-1.4,v) for u,v in pts],4.5,"FFEE92")
    for x,y,r in ((258,494,6),(325,518,7),(360,478,4)):
        drop(x,y,r,0,GOLD)
    for x,y,r in ((238,280,13),(238,306,5),(382,265,9)):
        sparkle(x,y,r)


def strainer():
    stick((281,561),(136,479),21,True)
    line([(281,561),(201,516)],17,"984C2C")
    arm(path((448,476),(368,631,264,475,225,508),(185,542,224,575,246,542)),
        43,14,-1,9)
    # Wire basket tilts left as the water flies out.
    def local(x,y):
        return (104+x*.936-y*.352,481+x*.352+y*.936)
    outline = [local(-76,0),local(76,0)]
    outline += [local(76*cos(t/32*math.pi),94*sin(t/32*math.pi)) for t in range(33)]
    shape(outline,"345164",9)
    for v in range(16,94,15):
        r = 74*math.sqrt(1-(v/94)**2)
        line(path(local(-r,v),(*local(0,v+19*(1-v/94)),*local(r,v))),3,STEEL)
    for j in range(-4,5):
        line([local(15*j*cos(t/16*math.pi/2),92*sin(t/16*math.pi/2)) for t in range(17)],3,ICE)
    oval(104,481,82,22,.36,INK,8)
    oval(104,481,81,20,.36,"253C4D",7,ICE)
    for i in range(4):
        line(path(local(-52+i*12,1),(*local(-37+i*11,-28),*local(-8+i*12,22),
                   *local(17+i*11,-5))),6,LEMON if i%2 else GOLD)
    for x,y,r,a in [(32,388,8,-.9),(81,418,6,.18),(20,539,6,-2.5),(98,593,7,3),(146,570,5,2.8)]:
        drop(x,y,r,a)
    for x,y in ((23,431),(140,582)):
        line(path((x,y),(x+20,y-19,x+46,y-17)),5,ICE)
        line([(x+21,y-25),(x+33,y-30)],4,STEEL)


def orders():
    ticket(928,150,-.206,1.13)
    arm(path((747,394),(874,330,1038,433,1062,298),(1073,232,998,197,960,239),
             (943,257,956,278,976,267)),46,14,1,11)
    for x,y,a,b in ((984,142,1003,116),(1000,153,1024,143),(970,131,971,113)):
        line([(x,y),(a,b)],6,LEMON)
    line(path((1099,337),(1095,360,1069,384)),5,PEACH)
    line([(1103,353),(1093,370)],4,GOLD)


def scallion(x,y,r,a):
    oval(x,y,r,r*.61,a,"BCDE6C",max(1.5,r*.21),"214836")
    oval(x,y,r*.74,r*.45,a,GREEN)
    oval(x,y,r*.50,r*.27,a,"224C38")


def sprinkle():
    arm(path((744,484),(928,539,1038,376,1121,465),(1181,534,1100,613,1039,545),
             (1013,515,991,515,973,540)),44,16,1,12)


def garnish():
    for i in range(15):
        t=i/14
        x=975-163*t+17*sin(21*t)
        y=569-42*t+260*t*t+10*sin(i*5)
        scallion(x,y,8+4*(i%3==0),i*1.3)
        if i%2:
            oval(x+24,y+13,9,4,i*.6,"BDE560",2,NAVY)
    sparkle(935,519,11)
    sparkle(1030,583,15,LEMON)


def chef():
    # Trailing ends of the knotted headband.
    shape(path((752,257),(782,158,821,139,889,106),(871,132),(879,155),
               (818,164,827,249,785,289)),CREAM,8)
    shape(path((779,255),(835,183,865,293,930,286),(906,302),(907,326),
               (838,333,839,275,789,292)),CREAM,8)
    poly(path((793,261),(858,237,841,316,901,313),(854,321,829,271,793,275)),"E3B884")
    oval(790,264,29,34,.4,WHITE,7)
    head = path((600,146),(731,146,816,253,819,382),
                (864,497,785,617,635,627),(473,650,349,558,379,403),
                (377,249,467,146,600,146))
    shape(head,DARK,12)
    poly(path((600,151),(724,151,796,255,800,391),(841,506,713,593,572,587),
              (455,582,373,499,383,401),(378,260,468,151,600,151)),RED)
    poly(path((393,351),(408,218,490,155,600,153),(687,151,744,210,765,249),
              (663,148,474,207,393,351)),LIGHT)
    oval(528,191,38,10,-.36,PEACH)
    dot(579,176,7,PEACH)
    for x,y,r in [(409,385,9),(429,365,6),(408,411,5),(787,373,7),(757,364,5),
                  (459,521,11),(484,539,6),(755,506,8)]:
        dot(x,y,r,"FF9368")
    # White hachimaki wrapped in an arch, with a red rising sun.
    band = path((375,282),(480,201,699,185,810,268),(831,325,824,366),
                (730,295,500,285,370,379),(363,329,375,282))
    shape(band,WHITE,9)
    poly(path((373,337),(460,269,687,252,820,339),(819,357),
              (706,283,499,288,374,370)),"EFD7B0")
    poly(path((379,285),(409,260,456,251),(407,273,374,313)),"EFD7B0")
    poly([(814,300),(763,274),(817,318)],"EFD7B0")
    dot(594,263,37,"E43832")
    # Oversized pupils under sloping, ink-brush eyebrows.
    for s in (-1,1):
        def p(u,v):
            return (600+s*u,v)
        oval(*p(98,419),57,63,s*.29,CREAM,8)
        oval(*p(87,425),34,45,s*.17,INK)
        oval(*p(89,448),20,14,s*.12,"513043")
        dot(*p(98,405),12,WHITE)
        dot(*p(75,433),5,WHITE)
        poly(path(p(28,389),(*p(51,376),*p(135,314),*p(168,342)),
                  (*p(150,346),*p(148,351)),p(172,349),
                  (*p(130,357),*p(93,390),*p(46,402)),(*p(31,402),*p(28,389))),INK)
        line([p(42,363),p(64,349)],5,DARK)
        oval(*p(145,480),29,14,-s*.13,"DA3844")
        for i in (-1,0,1):
            line([p(145+i*12-4,486),p(145+i*12+2,475)],4,PEACH)
    # A projecting siphon with pursed lips.
    oval(602,524,59,45,.22,DARK)
    oval(602,514,57,44,.22,INK)
    oval(603,514,51,38,.22,RED)
    oval(622,520,45,42,.15,LIGHT,7)
    ellipse(624,523,26,25,INK)
    line(arc(620,517,34,30,3.6,4.8),6,PEACH)
    drop(781,420,16,-.24,"76DED9")
    drop(837,365,10,.65)
    drop(855,390,6,1.03)


def teacup():
    steam(689,520,36,9,14,159)
    oval(659,603,36,10,0,ICE,5)
    shape(path((607,529),(609,565,616,595,646,600),(678,606,702,590,711,529)),
          "72C2AD",7)
    poly(path((613,540),(614,591,653,605,675,588),(690,580,692,561,694,541)),CREAM)
    line(path((617,565),(655,581,700,566)),5,"226E6C")
    ellipse(659,531,55,16,INK)
    ellipse(659,531,50,11,WHITE)
    ellipse(659,534,44,8,"578043")
    ellipse(647,531,21,2,"C3DC71")


def tea_arm(front=False):
    arm(path((724,563),(820,552,889,583,845,627),(811,664,699,680,659,623),
             (639,595,668,571,682,593)),38,12,-1,10,.57 if front else 0)


def ladle_arm():
    stick((170,620),(467,671),19,True)
    line([(173,620),(334,648)],20,"92412C")
    line([(173,615),(334,643)],4,"EF9650")
    arm(path((512,558),(418,568,399,711,294,696),(205,684,249,582,293,628),
             (301,636,300,649,292,656)),42,13,-1,9)


def ladle():
    shape(path((391,644),(377,721,497,753,530,678)),STEEL,8)
    poly(path((401,653),(391,699,463,743,508,696),(443,702,433,665,430,658)),NAVY)
    oval(460,659,75,23,.24,ICE,7)
    oval(460,660,66,16,.24,BRASS)
    oval(457,664,61,12,.24,GOLD)
    shape(path((473,666),(538,661,558,695,547,731),(540,757,573,766,564,795),
               (557,804,544,797),(547,762,506,746,522,706),(528,681,491,681,473,666)),GOLD,3,"A33C1B")
    line(path((464,663),(551,662,535,701,532,717),(529,747,550,752,552,777)),7,LEMON)
    for r in (22,41):
        line(arc(555,797,r,r*.23,-.68,3.64),4,LEMON)
    line(path((542,793),(530,771,525,785)),5,GOLD)
    drop(577,783,5,.6,GOLD)
    drop(567,715,6,.04,GOLD)


def pot():
    ellipse(600,1042,308,58,"612A29")
    ellipse(600,1031,262,52,INK)
    ellipse(600,1015,253,46,"3F5563")
    ellipse(600,1015,238,38,INK)
    for i in range(11):
        x = 430+i*34
        y = 1040-((600-x)/36)**2
        poly(path((x,y),(x-24,y,x-16,y-34,x+6,y-49),(x-2,y-21,x+32,y-7,x,y)),RED)
        oval(x,y-10,7,11,0,GOLD)
    glow(600,996,148,GOLD)
    for s in (-1,1):
        pts = path((600+s*275,856),(600+s*371,805,600+s*392,857),
                   (600+s*407,904,600+s*260,912))
        line(pts,39,INK)
        line(pts,21,"445A68")
        line([(x,y-6) for x,y in pts],5,STEEL)
    shape(path((301,782),(899,782),(865,936),(841,1043,365,1043,335,936)),
          gradient(815,1010,"202D3C","090E1A"),11)
    poly(path((345,830),(383,850),(407,968),(383,954)),"435261")
    poly(path((848,836),(818,849),(796,980),(822,960)),"344552")
    line(path((396,967),(517,1017,697,1015,804,968)),7,"AE4B2D")
    for i in (0,1):
        line(path((313,814+i*15),(427,909+i*15,796,905+i*15,888,814+i*15)),6,
             "425460" if i==0 else INK)
    for x in (440,760):
        dot(x,894,11,INK)
        dot(x,892,8,STEEL)
        dot(x-2,890,4,ICE)
    crest(600,932,1.04,"C17238")
    ellipse(600,788,310,82,INK)
    ellipse(600,785,301,73,"46586A")
    ellipse(600,780,301,71,ICE)
    ellipse(600,780,292,65,INK)
    ellipse(600,785,283,57,BRASS)
    ellipse(600,793,276,48,gradient(748,842,"FFCB41","F78223"))
    ellipse(603,785,251,36,GOLD)
    line(arc(607,785,223,29,.4,2.4),5,LEMON)
    line(arc(583,792,245,37,3.24,4.51),5,LEMON)
    rng = random.Random(12)
    for _ in range(64):
        t, r = rng.random()*TAU,math.sqrt(rng.random())
        x,y = 600+257*r*cos(t),790+39*r*sin(t)
        rad = rng.uniform(2,10)
        if rng.random()<.18:
            scallion(x,y,rad+3,t*.4)
        else:
            ellipse(x,y,rad,rad*.6,BRASS)
            ellipse(x,y-2,rad,rad*.55,LEMON)
            dot(x-rad*.33,y-rad*.4,rad*.24,WHITE)
    for x,y,r in [(393,764,15),(745,752,12),(664,789,18),(697,788,8),(410,750,6),(355,790,9)]:
        ellipse(x,y+2,r*1.4,r*.48,"E47316")
        dot(x,y,r,"F9A21C")
        line(arc(x,y,r,r,3.12,5.9),3,LEMON)
        oval(x-r*.32,y-r*.46,r*.3,r*.17,-.5,WHITE)


def egg(x,y,r,angle):
    oval(x,y+4,r,r*.76,angle,"C26A29",6)
    oval(x,y,r,r*.76,angle,CREAM,4,"7D391E")
    oval(x-3,y-4,r*.91,r*.66,angle,WHITE)
    oval(x+3,y+1,r*.54,r*.51,angle,"FF821A",3,"D35315")
    dot(x+1,y-1,r*.42,GOLD)
    oval(x-r*.17,y-r*.19,r*.2,r*.098,-.6,"FFEF9B")
    dot(x+r*.12,y-r*.29,r*.058,WHITE)


def egg_arm(front=False):
    arm(path((735,755),(897,798,947,611,1069,682),(1157,734,1102,826,1067,781),
             (1057,766,1066,744,1080,745)),49,13,1,11,.78 if front else 0)


def placing():
    stick((1169,690),(909,842),11)
    egg(934,861,54,-.43)
    stick((1183,739),(966,878),11)
    egg_arm(True)
    sparkle(863,868,17,LEMON)
    sparkle(1000,797,10)


def naruto(x,y,r):
    pts=[]
    for i in range(161):
        t = TAU*i/160
        u = r*(1+.06*sin(16*t))
        pts.append((x+u*cos(t),y+u*.78*sin(t)))
    shape(pts,WHITE,4,"9D4D39")
    line([(x+r*.006*i*cos(.119*i),y+r*.0047*i*sin(.119*i)) for i in range(108)],
         r*.15,"F36779")


def pork(x,y,r):
    oval(x,y,r,r*.73,.33,"9B3922",5,"51202A")
    oval(x,y,r*.91,r*.63,.33,"EE9455")
    line([(x+r*.007*i*cos(.135*i),y+r*.0047*i*sin(.135*i)) for i in range(110)],8,"FFCF8F")
    for i in range(5):
        line([(x-30+i*12,y-18+i*4),(x-37+i*12,y-7+i*4)],4,"A74628")


def bowl(x,y,s):
    """Glazed porcelain, a perspective key border, then all the toppings."""
    ellipse(x,y+177,234,36,"863C30")
    ellipse(x,y+174,171,30,"411D24")
    ellipse(x,y+171,103,24,INK)
    ellipse(x,y+166,95,21,"BB4631")
    ellipse(x,y+161,91,20,CREAM)
    shape(path((x-217,y),(x-207,y+101,x-107,y+174,x,y+174),
               (x+107,y+174,x+207,y+101,x+217,y)),"8FB2B0",9)
    poly(path((x-211,y+2),(x-171,y+212,x+161,y+207,x+211,y+2)),CREAM)
    poly(path((x-195,y+2),(x-142,y+191,x+85,y+202,x+153,y+8)),WHITE)
    def border(u,v):
        return (x+(214-v*.32)*sin(u),y+v+62*cos(u))
    def band(v):
        return [border((i-40)*.037,v) for i in range(81)]
    poly(band(14)+band(53)[::-1],"BF3430")
    for j in range(-7,8):
        pts = [border(j*.193+u*.0193,v) for u,v in
               ((-5,24),(3,24),(3,44),(-3,44),(-3,33),(0,33))]
        line(pts,4.5,CREAM)
    line(band(61),4,"C7422E")
    ellipse(x,y,225,74,INK)
    ellipse(x,y,217,67,WHITE)
    ellipse(x,y,207,59,"A55C37")
    ellipse(x,y+6,200,51,"F19122")
    ellipse(x,y+7,190,45,"FFC345")
    for j in range(6):
        pts = [(x-164+i*4,y-8+j*6+7*sin(i*.41+j*.8)+3*sin(i*.17)) for i in range(83)]
        line(pts,10,"D7641E")
        line(pts,6,"FFEA87")
    for j in range(2):
        u = x+s*(145-51*j)
        v = y-30
        dx = s*(38-22*j)
        h = 84+19*j
        shape([(u-34,v),(u+34,v),(u+dx+34,v-h+12*s),(u+dx-34,v-h-12*s)],
              "163838",6)
        for m in range(5):
            k = u-23+m*11
            line([(k,v-18),(k+dx*.84,v-h+18+3*sin(m))],3,"315345")
    pork(x+s*107,y-27,65)
    if s<0:
        egg(x+92,y-31,63,-.42)
    else:
        pork(x-51,y-38,55)
    naruto(x-40*s,y+16,39)
    rng = random.Random(37+s)
    for j in range(27):
        u = rng.uniform(-61,61)
        v = rng.uniform(-27,15)
        if j>19:
            u += 84 if u>0 else -84
            v = rng.uniform(2,25)
        scallion(x+s*32+u,y+v,rng.uniform(7,14),rng.uniform(-1,1))
    for _ in range(28):
        t = rng.random()*TAU
        oval(x+177*cos(t),y+40*sin(t),3.5,1.8,t*2,LEMON)


def serving_arm(front=False):
    arm(path((416,814),(286,859,177,678,101,768),(30,847,41,1041,122,1099),
             (180,1140,218,1075,173,1061)),54,15,-1,13,.47 if front else 0)


def serve():
    line(path((52,725),(94,690,135,698)),5,CREAM)
    line([(48,706),(72,691)],4,GOLD)
    bowl(287,981,-1)
    serving_arm(True)
    for x,y in [(22,1100),(39,1125),(104,1144)]:
        line([(x,y),(x+51,y+8)],5,LEMON)


def draw():
    kitchen()
    orders()
    lift()
    sprinkle()
    strainer()
    serving_arm()
    egg_arm()
    ladle_arm()
    tea_arm()
    chef()
    teacup()
    tea_arm(True)
    pot()
    garnish()
    ladle()
    for x,y,h,w,d in [(389,765,181,41,-9),(465,791,124,25,28),(616,775,168,47,-28),
                      (702,786,103,23,6),(763,781,172,38,6)]:
        steam(x,y,h,w,d)
    serve()
    bowl(923,975,1)
    placing()
    for x,y,h,w,d in [(191,910,94,19,8),(306,916,128,28,-7),(776,910,90,21,-6),
                      (1049,879,89,23,19)]:
        steam(x,y,h,w,d,164)
    for x,y,r in [(86,643,18),(139,615,8),(1136,636,12),(599,1074,13),
                  (525,1096,7),(1102,1129,19),(1122,1110,7)]:
        sparkle(x,y,r,LEMON)


def write_png(target):
    # Box-filter four samples into one pixel, with a fine seeded ink texture.
    raw = bytearray()
    grain = random.Random(27).randbytes(SIZE*SIZE)
    texture = [0,0,0,1,2,-1,-2,0]
    for y in range(SIZE):
        raw.append(0)
        a,b = canvas[y*2:y*2+2]
        for x in range(SIZE):
            noise = texture[grain[y*SIZE+x]&7]
            for j in range(6*x,6*x+3):
                v = ((a[j]+a[j+3]+b[j]+b[j+3]+2)>>2) + noise
                raw.append(255 if v>255 else v if v>0 else 0)
    def chunk(tag, data):
        return struct.pack(">I",len(data))+tag+data+struct.pack(">I",zlib.crc32(tag+data))
    ihdr = struct.pack(">IIBBBBB",SIZE,SIZE,8,2,0,0,0)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",ihdr)+
                       chunk(b"IDAT",zlib.compress(raw,6))+chunk(b"IEND",b""))
    print(f"{target}  {SIZE}x{SIZE}  {target.stat().st_size:,} bytes")


if __name__ == "__main__":
    draw()
    write_png(Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")) / "entry.png")
