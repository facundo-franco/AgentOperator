"""Draws the Journal's plates: one engraved scientific instrument for each article, and one for the Journal itself.

    pip install numpy scipy
    python3 tools/journal-plates.py            # all plates, to images/journal/
    python3 tools/journal-plates.py bell-jar   # one plate

Each plate is a function that returns SVG on a 1600 x 900 ivory ground, in ink and teal. Teal is kept for
what the person does or decides. To add a plate, write a function and put it in PLATES.
Not deployed: see .vercelignore.
"""
import math, os, sys
import numpy as np
from scipy.spatial import ConvexHull

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'images', 'journal')
IVORY, INK, TEAL, GRAY, RULE = '#F4F1EA', '#161519', '#0A6575', '#605E5F', '#D6D4CE'
TAU = math.tau

def n(v):
    s = f'{v:.1f}'
    return s[:-2] if s.endswith('.0') else s
def pts(p, close=False): return 'M' + 'L'.join(f'{n(x)} {n(y)}' for x, y in p) + ('Z' if close else '')
def path(d, c=INK, w=1.6, fill='none', dash=None, op=None):
    return (f'<path d="{d}" fill="{fill}" stroke="{c}" stroke-width="{w:g}" stroke-linecap="round" stroke-linejoin="round"'
            + (f' stroke-dasharray="{dash}"' if dash else '') + (f' stroke-opacity="{op}"' if op else '') + '/>')
def dot(x, y, r, fill=INK, c=None, w=1.6):
    return f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{fill}"' + (f' stroke="{c}" stroke-width="{w:g}"' if c else '') + '/>'
def seg(*q): return ''.join(f'M{n(a)} {n(b)}L{n(c)} {n(d)}' for a, b, c, d in q)
def bez(a, b, c, d, m=60):
    t = np.linspace(0, 1, m)[:, None]; a, b, c, d = (np.array(q, float) for q in (a, b, c, d))
    return (1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d
def cubic(a, b, c, d): return f'M{n(a[0])} {n(a[1])}C{n(b[0])} {n(b[1])} {n(c[0])} {n(c[1])} {n(d[0])} {n(d[1])}'
def arrow(p, q, c=INK, s=14):
    p, q = np.array(p, float), np.array(q, float); d = (q-p)/np.linalg.norm(q-p); m = np.array([-d[1], d[0]])
    return f'<path d="{pts([q, q-d*s+m*s*.34, q-d*s*.72, q-d*s-m*s*.34], True)}" fill="{c}"/>'
def ellipse(cx, cy, rx, ry, a=0, t0=0, t1=TAU, m=120):
    t = np.linspace(t0, t1, m); x, y = rx*np.cos(t), ry*np.sin(t)
    return np.stack([cx+x*math.cos(a)-y*math.sin(a), cy+x*math.sin(a)+y*math.cos(a)], 1)
def ticks(cx, cy, r, a0, a1, count, c=INK, w=1, small=8, big=17, every=5, inward=False):
    s = -1 if inward else 1; q = []
    for i in range(count+1):
        a = a0+(a1-a0)*i/count; L = big if i % every == 0 else small
        q.append((cx+r*math.cos(a), cy+r*math.sin(a), cx+(r+s*L)*math.cos(a), cy+(r+s*L)*math.sin(a)))
    return path(seg(*q), c, w)
def ground(cx, y, half, shade=True, off=60):
    o = path(seg((cx-half, y, cx+half, y)), INK, 1.4)
    if shade:
        q = []
        for i in range(9):
            k = 1-(i/9)**1.6; q.append((cx+off-170*k, y+8+i*5.5, cx+off+230*k, y+8+i*5.5))
        o += path(seg(*q), INK, 1)
    return o

# ---------- Platonic solids, engraved: the same family as the operating architecture ----------
P = (1+5**.5)/2
def _solid(kind):
    s = (-1, 1)
    v = {'tetra': [(1,1,1), (1,-1,-1), (-1,1,-1), (-1,-1,1)],
         'cube': [(a,b,c) for a in s for b in s for c in s],
         'octa': [(a,0,0) for a in s]+[(0,a,0) for a in s]+[(0,0,a) for a in s],
         'icosa': [q for a in s for b in s for q in ((0,a,b*P), (a,b*P,0), (b*P,0,a))],
         'dodeca': [(a,b,c) for a in s for b in s for c in s]+[q for a in s for b in s for q in ((0,a/P,b*P), (a/P,b*P,0), (b*P,0,a/P))]}[kind]
    v = np.array(v, float); v /= np.linalg.norm(v[0]); hull = ConvexHull(v); groups = {}
    for sx, eq in zip(hull.simplices, hull.equations): groups.setdefault(tuple(np.round(eq, 4)), set()).update(sx)
    faces = []
    for eq, idx in groups.items():
        m, idx = np.array(eq[:3]), list(idx); c = v[idx].mean(0); u = v[idx[0]]-c; u /= np.linalg.norm(u); w = np.cross(m, u)
        idx.sort(key=lambda i: math.atan2((v[i]-c)@w, (v[i]-c)@u)); faces.append((m, idx))
    return v, faces
SOLIDS = {k: _solid(k) for k in ('tetra', 'cube', 'octa', 'icosa', 'dodeca')}
VIEW = {'tetra': (-.32, .5, 0), 'cube': (.5, .72, 0), 'octa': (.3, .42, .1), 'icosa': (.35, .3, .12), 'dodeca': (.42, .5, .15)}
def rot(a, b, c):
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[cc,-sc,0],[sc,cc,0],[0,0,1]]) @ np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]]) @ np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]])
def hatch(poly, ang, gap):
    poly = np.asarray(poly, float); d = np.array([math.cos(ang), math.sin(ang)]); m = np.array([-d[1], d[0]]); s = poly@m; q = []
    for h in np.arange(s.min()+gap*.7, s.max(), gap):
        x = []
        for i in range(len(poly)):
            j = (i+1) % len(poly)
            if (s[i]-h)*(s[j]-h) < 0: x.append(poly[i]+(poly[j]-poly[i])*(h-s[i])/(s[j]-s[i]))
        if len(x) == 2: q.append((*x[0], *x[1]))
    return seg(*q)
def solid(kind, x, y, r, tilt=0, col=INK, outline=False, w=2):
    """Shaded by default; `outline` gives the finished, checked form: edges only, hidden ones dotted."""
    v, faces = SOLIDS[kind]
    if kind == 'tetra':   # an upright pyramid
        v = np.array([(0, 1, 0), (-.94, -.42, .3), (.28, -.42, .9), (.82, -.42, -.5)]); c = v.mean(0)
        faces = []
        for i in ((0,1,2), (0,2,3), (0,3,1), (1,3,2)):
            m = np.cross(v[i[1]]-v[i[0]], v[i[2]]-v[i[0]]); m /= np.linalg.norm(m); faces.append((m if m@(v[i[0]]-c) > 0 else -m, list(i)))
        R = rot(.12, 0, tilt)
    else:
        a, b, c = VIEW[kind]; R = rot(a, b, c+tilt)
    q = v@R.T; xy = q[:, :2]*[1, -1]*r+[x, y]; L = np.array([-.5, .75, .6]); L = L/np.linalg.norm(L); front = back = H = ''
    for m, idx in faces:
        m = R@m; poly = xy[idx]; d = pts(poly, True)
        if m[2] <= .001: back += d; continue
        front += d
        if outline: continue
        lum = max(0, m@L); e = poly[1]-poly[0]; ang = math.atan2(e[1], e[0])
        if lum < .9: H += hatch(poly, ang, max(3.2, r*(.05+.13*lum)))
        if lum < .4: H += hatch(poly, ang+1.05, max(3.4, r*.085))
    if outline: return path(front, col, w, IVORY)+path(back, col, w*.55, dash='1.5 5')
    return path(front, col, w, IVORY)+path(H, col, max(.8, w*.5))
def seal(kind, x, y, r):
    """A finished piece of work: checked, in teal, inside its own circle."""
    return dot(x, y, r*1.5, IVORY, TEAL, 1.4)+solid(kind, x, y, r, col=TEAL, outline=True, w=2)
def cylinder(x0, x1, y0, y1, gap=5):
    """A turned column: vertical lines close up toward the shaded side."""
    q = []; k = 0
    while True:
        x = x1-gap*k*(1+k*.10); k += 1
        if x < x0+(x1-x0)*.42: break
        q.append((x, y0, x, y1))
    return path(pts([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], True), INK, 1.8, IVORY)+path(seg(*q[1:]), INK, 1)
def disc(cx, cy, rx, ry, h, w=2):
    """A plate seen a little from above, its edge engraved."""
    lo = ellipse(cx, cy+h, rx, ry, 0, 0, math.pi); q = []
    for a in np.linspace(.04, math.pi*.62, int(rx/5)): q.append((cx+rx*math.cos(a), cy+ry*math.sin(a), cx+rx*math.cos(a), cy+h+ry*math.sin(a)))
    return (path(pts(np.vstack([[(cx+rx, cy)], lo, [(cx-rx, cy)]])), INK, w, IVORY)+path(seg(*q), INK, .95)
            + path(pts(ellipse(cx, cy, rx, ry), True), INK, w, IVORY))

# ---------- the plates ----------
def bell_jar():
    """An agent kept inside a sealed vessel; one valve, worked by hand, lets checked work out."""
    cx, top, side, base, a = 740, 150, 350, 668, 205; o = ''
    for r in (300, 372): o += path(pts(ellipse(cx, 470, r, r, 0, math.pi*.93, math.pi*2.07)), RULE, 1.3, dash='2 9' if r > 300 else None)
    # what arrives from outside meets the glass and stops
    for y0, y1, bend in ((250, 330, -60), (420, 440, -20), (600, 560, 40)):
        end = (cx-a-16, y1); p = bez((190, y0), (300, y0+bend), (400, y1+bend*.3), end); o += path(pts(p[:-5]), GRAY, 1.6, dash='2 8')+arrow(p[-9], p[-3], GRAY)
        o += dot(190, y0, 6, IVORY, GRAY)
    o += ground(cx+40, 790, 470, off=120)
    o += disc(cx, 744, 292, 40, 34)+disc(cx, 690, 252, 33, 42)
    o += path(pts(ellipse(cx, base, a, 25), True), INK, 1.4, IVORY)
    # glass
    def profile(k, m=70):
        aa = a*k; t = np.linspace(math.pi, TAU, m); dome = np.stack([cx+aa*np.cos(t), side+(side-top)*(.985 if k < 1 else 1)*k*np.sin(t)], 1)
        return np.vstack([[(cx-aa, base)], dome, [(cx+aa, base)]])
    # stand and agent
    o += path(pts([(cx-7, 668), (cx-7, 575), (cx+7, 575), (cx+7, 668)]), INK, 1.6, IVORY)+path(seg((cx+3, 577, cx+3, 667), (cx, 577, cx, 667)), INK, .9)
    o += path(pts(ellipse(cx, 668, 62, 9), True), INK, 1.6, IVORY)+path(pts(ellipse(cx, 575, 44, 7), True), INK, 1.6, IVORY)
    o += solid('icosa', cx, 462, 110, w=2.4)
    for i, (r, t) in enumerate(((142, .3), (158, 2.6), (150, 4.1))): o += path(pts(ellipse(cx, 462, r, r*.34, -.35, t, t+2.4)), INK, 1.1)+dot(*ellipse(cx, 462, r, r*.34, -.35, t, t+2.4)[-1], 4.5)
    o += path(pts(profile(1)), INK, 2.4)+path(pts(profile(.965)), INK, 1)
    q = ''
    for i in range(9): k = .945-i*.021; g = profile(k); q += pts(g[int(44+i*1.6):-1-int(1)])+f'L{n(cx+a*k)} {n(base-30-i*34)}'
    o += path(q, INK, .95)
    o += path(pts(profile(.89)[8:30]), INK, 1)+path(pts(profile(.86)[13:25]), INK, 1)
    o += path(pts(ellipse(cx, base, a, 25, 0, 0, math.pi)), INK, 2.4)
    o += path(pts([(cx-11, top+1), (cx-9, top-16), (cx+9, top-16), (cx+11, top+1)]), INK, 2, IVORY)+dot(cx, top-34, 21, IVORY, INK, 2.2)+path(hatch(ellipse(cx+2, top-33, 16, 16, 0, -1.1, 1.9, 20), .9, 4), INK, 1)
    # the valve
    y = 711; o += path(pts([(cx+248, y-11), (1235, y-11), (1235, y+11), (cx+248, y+11)]), INK, 2, IVORY)+path(seg((cx+249, y+4, 1235, y+4), (cx+249, y+7.5, 1235, y+7.5)), INK, 1)
    o += path(pts([(1224, y-19), (1240, y-19), (1240, y+19), (1224, y+19)], True), INK, 2, IVORY)
    vx = 1116; o += ticks(vx, y, 78, math.pi*1.12, math.pi*1.88, 20, TEAL, 1.2, 7, 14)+path(pts(ellipse(vx, y, 78, 78, 0, math.pi*1.12, math.pi*1.88)), TEAL, 1.4)
    o += dot(vx, y, 31, IVORY, TEAL, 2.6)+dot(vx, y, 22, IVORY, TEAL, 1.2)
    o += f'<g transform="rotate(28 {vx} {y})">'+path(pts([(vx-5, y-22), (vx-7, y-96), (vx+7, y-96), (vx+5, y-22)], True), TEAL, 2, IVORY)+dot(vx, y-106, 13, TEAL)+'</g>'+dot(vx, y, 6, TEAL)
    end = (1400, 471); o += path(cubic((1240, y), (1330, y), (1400, 660), (1400, 566)), TEAL, 2.4)+arrow((1400, 580), (1400, 556), TEAL, 16)+seal('icosa', 1400, 478, 48)
    # the scale beside the jar
    x = cx-a-0; return o

def balance():
    """Many small, checkable things on one side; one thing that cannot be undone on the other."""
    cx, py, L, tilt = 800, 225, 400, .075; o = ''
    o += path(pts(ellipse(cx, py, 520, 520, 0, .22, math.pi-.22)), RULE, 1.3)+path(pts(ellipse(cx, py, 455, 455, 0, .2, math.pi-.2)), RULE, 1.3, dash='2 9')
    o += ground(cx, 806, 480, off=60)+disc(cx, 766, 178, 24, 28)+disc(cx, 738, 122, 16, 20)
    o += cylinder(cx-15, cx+15, 262, 738, 3)
    for y, r in ((700, 25), (470, 22), (300, 21)): o += path(pts([(cx-r, y-8), (cx+r, y-8), (cx+r, y+8), (cx-r, y+8)], True), INK, 1.8, IVORY)+path(seg(*[(cx+r-k*4, y-8, cx+r-k*4, y+8) for k in range(1, 6)]), INK, 1)
    # the graduated arc and the pointer: where the judgment is read
    r = 205; a0, a1 = math.pi/2-.62, math.pi/2+.62
    o += path(pts(ellipse(cx, py, r, r, 0, a0, a1)), TEAL, 2)+ticks(cx, py, r, a0, a1, 40, TEAL, 1.2, 8, 17)
    a = math.pi/2-tilt*2.1; tip = (cx+(r-8)*math.cos(a), py+(r-8)*math.sin(a))
    ends = []
    for s in (-1, 1): ends.append((cx+s*L*math.cos(tilt), py-s*L*math.sin(tilt)))
    d = np.array([math.cos(tilt), -math.sin(tilt)]); m = np.array([-d[1], d[0]]); C = np.array([cx, py])
    up = [C+d*t*L-m*(7+23*(1-abs(t))**1.5) for t in np.linspace(-1, 1, 41)]; dn = [C+d*t*L+m*(6+9*(1-abs(t))) for t in np.linspace(1, -1, 41)]
    o += path(pts(up+dn, True), INK, 2.2, IVORY)
    o += path(seg(*[(*(C+d*t*L+m*(1+(3+7*(1-abs(t))))), *(C+d*t*L+m*(5+8*(1-abs(t))))) for t in np.linspace(-.97, .97, 150)]), INK, .9)
    o += path(pts([C+d*t*L*.93-m*(1.5+15*(1-abs(t))**1.5) for t in np.linspace(-1, 1, 41)]), INK, 1)
    o += path(pts([(cx-5, py+20), tip, (cx+5, py+20)]), TEAL, 1.6, TEAL)
    o += dot(cx, py, 27, IVORY, INK, 2.2)+dot(cx, py, 17, IVORY, TEAL, 2)+dot(cx, py, 6, TEAL)
    pans = []
    for (x, y), drop in zip(ends, (330, 330)):
        o += dot(x, y, 9, IVORY, INK, 2); b = y+drop; w = 138
        o += path(seg((x, y+9, x-w+3, b), (x, y+9, x+w-3, b), (x, y+9, x+18, b+15)), INK, 1.3); pans.append((x, b))
        bowl = np.vstack([ellipse(x, b, w, 62, 0, 0, math.pi)]); o += path(pts(bowl), INK, 2.2, IVORY)
        for k in range(1, 9): o += path(pts(ellipse(x, b, w-k*1.2, 62-k*5.6, 0, .15+k*.02, 1.75-k*.12)), INK, .95)
        o += path(pts(ellipse(x, b, w, 17), True), INK, 2, IVORY)
    (x, y), (u, v) = pans
    for kind, dx, dy, r in (('cube', -62, -30, 31), ('octa', 64, -34, 36), ('cube', 24, -84, 27), ('tetra', -24, -88, 31), ('octa', -4, -26, 33), ('tetra', 2, -140, 27)): o += solid(kind, x+dx, y+dy, r, dx*.004, w=1.9)
    for k in (-1, 1): o += path(pts(ellipse(x, y, 138, 17, 0, .05, math.pi-.05)), INK, 2)
    o += solid('dodeca', u, v-72, 84, w=2.4)+path(pts(ellipse(u, v, 138, 17, 0, .05, math.pi-.05)), INK, 2)
    return o

def loom():
    """Five strands of work, one reed that sets their order, one thread that holds the cloth together."""
    o = ''; rows = (170, 300, 430, 560, 690); kinds = ('dodeca', 'cube', 'icosa', 'octa', 'tetra'); X = 790
    lanes = np.linspace(236, 624, 25).reshape(5, 5)
    o += path(pts(ellipse(1010, 430, 390, 390, 0, -1.5, 1.5)), RULE, 1.3, dash='2 9')
    for i, y in enumerate(rows):
        for k in range(5): o += path(cubic((330, y+(k-2)*5), (520, y+(k-2)*5), (590, lanes[i][k]), (X-20, lanes[i][k])), INK, 1.7 if k == 2 else 1)
        o += f'<circle cx="290" cy="{y}" r="66" fill="{IVORY}"/>'+solid(kinds[i], 290, y, 54, w=2.2)
    # cloth
    x0, x1, dx = X+22, 1214, 11.6; cols = np.arange(x0+18, x1-6, dx)
    flat = lanes.ravel(); o += path(seg(*[(X+10, y, x1, y) for y in flat]), INK, 1.5)
    q = ''
    for c, x in enumerate(cols):
        for r in range(0, 24):
            if (c+r) % 2 == 0: q += seg((x, flat[r]-1, x, flat[min(24, r+1)]-(7 if r < 24 else 0)))
    o += path(q, TEAL, 2.5)
    sel = ''
    for c in range(len(cols)-1):
        y = flat[-1]+4 if c % 2 == 0 else flat[0]-4; s = 1 if c % 2 == 0 else -1
        sel += f'M{n(cols[c])} {n(y)}C{n(cols[c])} {n(y+s*13)} {n(cols[c+1])} {n(y+s*13)} {n(cols[c+1])} {n(y)}'
    o += path(sel, TEAL, 1.8)
    # reed: its frame and teeth
    for yy in (190, 646): o += path(pts([(X-24, yy), (X+24, yy), (X+24, yy+26), (X-24, yy+26)], True), INK, 2.2, IVORY)+path(seg(*[(X-24, yy+26-k*3.6, X+24, yy+26-k*3.6) for k in range(1, 4)]), INK, .9)
    gap = [(flat[i]+flat[i+1])/2 for i in range(24)]
    for y in [224]+gap+[637]: o += path(pts([(X-14, y-2.6), (X+14, y-2.6), (X+14, y+2.6), (X-14, y+2.6)], True), INK, 1.2, IVORY)
    o += path(seg((X-17, 216, X-17, 646), (X+17, 216, X+17, 646)), INK, 2)
    # cloth beam
    o += cylinder(1214, 1282, 176, 684, 3.4)
    for yy in (148, 684): o += path(pts([(1200, yy), (1296, yy), (1296, yy+28), (1200, yy+28)], True), INK, 2.2, IVORY)+path(seg(*[(1296-k*(3+k*.35), yy, 1296-k*(3+k*.35), yy+28) for k in range(1, 11)]), INK, .95)
    # shuttle, carrying the one thread that crosses all the others
    sx, sy = 1010, 768; x = cols[0]
    o += path(cubic((x, flat[-1]+2), (x, 720), (x+10, sy), (sx-124, sy)), TEAL, 2.4)
    top = bez((sx-128, sy), (sx-70, sy-36), (sx+70, sy-36), (sx+128, sy)); bot = bez((sx+128, sy), (sx+70, sy+36), (sx-70, sy+36), (sx-128, sy))
    o += path(pts(np.vstack([top, bot]), True), TEAL, 2.4, IVORY)
    o += path(pts([(sx-54, sy-11), (sx+54, sy-11), (sx+54, sy+11), (sx-54, sy+11)], True), TEAL, 1.6, IVORY)+path(seg(*[(sx-48+k*6, sy-10, sx-44+k*6, sy+10) for k in range(16)]), TEAL, 1.2)
    for k in range(1, 5): o += path(pts(bez((sx+122-k*8, sy+k*.6), (sx+68, sy+34-k*4), (sx-10, sy+32-k*3), (sx-60+k*16, sy+20-k*.6))), TEAL, .95)
    # rule along the finished cloth
    q = [(1330, 200+i*11.5, 1330+(20 if i % 5 == 0 else 10), 200+i*11.5) for i in range(41)]; o += path(seg((1330, 200, 1330, 660), *q), INK, 1.2)
    return o

def hourglass():
    """Work is plentiful above. It still passes through one narrow place."""
    cx, t, b, my = 800, 150, 742, 446; o = ''; R = 208; neck = 17
    def half(y):
        u = (y-my)/(my-t-10); u = min(1, abs(u)); return neck+(R-neck)*(1-(1-u)**2.1)**.72 if u > 0 else neck
    o += path(pts(ellipse(cx, my, 420, 420, 0, -.62, .62)), RULE, 1.3)+path(pts(ellipse(cx, my, 420, 420, 0, math.pi-.62, math.pi+.62)), RULE, 1.3)
    o += ground(cx, 812, 440, off=90)
    for x in (cx-246, cx+246): o += cylinder(x-10, x+10, t+20, b+10, 2.6)
    o += disc(cx, b+18, 296, 36, 30)
    ys = np.linspace(t+14, b+4, 160); prof = np.array([half(y) for y in ys])
    glass = np.vstack([np.stack([cx-prof, ys], 1), np.stack([cx+prof, ys], 1)[::-1]]); o += path(pts(glass, True), 'none', 0, IVORY)
    # abundant, unfinished work
    g = np.random.default_rng(4); kinds = ('cube', 'octa', 'cube', 'tetra', 'icosa'); placed = []
    for y in np.arange(392, 236, -31):
        w = half(y)-24; k = max(1, int(w*2//36))
        for i in range(k):
            x = cx+(i-(k-1)/2)*(36.5); placed.append((x+g.uniform(-3, 3), y+g.uniform(-4, 4)))
    for i, (x, y) in enumerate(placed): o += solid(kinds[int(g.integers(5))], x, y, 20.5, g.uniform(-.5, .5), w=1.4)
    # the narrow place, and what came through
    o += path(seg((cx, my-22, cx, 640)), TEAL, 1.8, dash='2 8')
    o += solid('cube', cx, my+6, 12, col=TEAL, outline=True, w=1.6)
    for kind, x, y, r in (('dodeca', cx-62, 696, 42), ('icosa', cx+34, 694, 44)): o += solid(kind, x, y, r, col=TEAL, outline=True, w=2)
    # glass: outline, thickness, shading on the right
    for s in (-1, 1): o += path(pts(np.stack([cx+s*prof, ys], 1)), INK, 2.4)
    o += path(pts(np.stack([cx-prof*.955, ys], 1)[3:62]), INK, 1)+path(pts(np.stack([cx-prof*.955, ys], 1)[98:-3]), INK, 1)
    for i in range(1, 9):
        k = 1-i*.026
        o += path(pts(np.stack([cx+prof*k, ys], 1)[4+i*3:66-i*4]), INK, .95)+path(pts(np.stack([cx+prof*k, ys], 1)[94+i*4:-2-i*3]), INK, .95)
    o += path(pts(ellipse(cx, b+4, R, 22, 0, 0, math.pi)), INK, 2)
    # a graduated collar: the person who reviews
    o += path(pts(ellipse(cx, my, 78, 15, 0, 0, TAU), True), TEAL, 2.4)+path(pts(ellipse(cx, my, 92, 19, 0, 0, TAU), True), TEAL, 1.2)
    q = [(*ellipse(cx, my, 78, 15, 0, a, a, 1)[0], *ellipse(cx, my, 92, 19, 0, a, a, 1)[0]) for a in np.linspace(0, TAU, 49)]; o += path(seg(*q), TEAL, 1.1)
    for s in (-1, 1): o += path(seg((cx+s*92, my, cx+s*236, my)), TEAL, 2)+dot(cx+s*92, my, 5, TEAL)
    o += disc(cx, t-14, 296, 36, 30)
    for x in (cx-246, cx+246): o += dot(x, t-20, 12, IVORY, INK, 2)+path(hatch(ellipse(x+1, t-20, 9, 9, 0, -1, 2, 14), .9, 3), INK, .9)
    return o

def kite():
    """It flies on its own in the wind, and the line stays in hand."""
    o = ''; k = np.array([1090., 235.]); reel = np.array([430., 690.])
    # wind
    for i in range(9):
        y = 95+i*62; a = 26-2*i; x = np.linspace(170, 1470, 160); yy = y+a*np.sin((x-170)/250+i*.35); d = np.hypot(x-k[0], (yy-k[1])*1.05)
        push = 150*np.exp(-(d/150)**2)*np.sign(yy-k[1]+.01); p = np.stack([x, yy+push*.75], 1); keep = np.hypot(p[:, 0]-k[0], p[:, 1]-k[1]) > 158
        run = []
        for q, ok in zip(p, keep):
            if ok: run.append(q)
            elif run: o += path(pts(run), RULE if i % 2 else '#BDB9AF', 1.3); run = []
        if len(run) > 1: o += path(pts(run), RULE if i % 2 else '#BDB9AF', 1.3)
    o += ground(700, 786, 560, off=-190)
    # line, in teal, with its measured arc
    p = bez(reel+[10, -8], (700, 700), (980, 470), k+[0, 96], 90); o += path(pts(p), TEAL, 2.6)
    for i in range(6, 86, 4):
        d = p[i+1]-p[i-1]; d /= np.linalg.norm(d); m = np.array([-d[1], d[0]]); L = 15 if (i-6) % 20 == 0 else 8; o += path(seg((*(p[i]+m*3), *(p[i]+m*L))), TEAL, 1.2)
    # kite: an octahedral box, with its tail
    o += path(seg((*(k+[-112, 0]), *(k+[0, 98])), (*(k+[112, 0]), *(k+[0, 98]))), INK, 1.1)
    tail = bez(k+[30, 118], k+[130, 230], k+[60, 330], k+[230, 420], 80); o += path(pts(tail), INK, 1.5)
    for i, kind in ((26, 'cube'), (47, 'tetra'), (66, 'octa')): o += f'<circle cx="{n(tail[i][0])}" cy="{n(tail[i][1])}" r="31" fill="{IVORY}"/>'+solid(kind, *tail[i], 25, .3, w=1.8)
    o += dot(*tail[-1], 5)
    o += solid('octa', *k, 128, w=2.6)
    # reel and its stand
    r = 72; x, y = reel
    o += path(pts([(x-9, y), (x-66, 786), (x-46, 786), (x+2, y+14)], True), INK, 2, IVORY)+path(pts([(x+9, y), (x+66, 786), (x+46, 786), (x-2, y+14)], True), INK, 2, IVORY)
    o += path(seg(*[(x+20+j*4.6, y+34+j*8, x+32+j*4.2, y+34+j*8) for j in range(9)]), INK, 1)
    o += dot(x, y, r, IVORY, INK, 2.4)+dot(x, y, r-9, IVORY, INK, 1.2)
    for j in range(10): o += f'<circle cx="{x}" cy="{y}" r="{r-14-j*3}" fill="none" stroke="{TEAL}" stroke-width="1.5"/>'
    for j in range(6): a = j*TAU/6+.2; o += path(seg((x+26*math.cos(a), y+26*math.sin(a), x+(r-9)*math.cos(a), y+(r-9)*math.sin(a))), INK, 2)
    o += dot(x, y, 26, IVORY, INK, 2)+dot(x, y, 7, TEAL)
    a = -2.35; hx, hy = x+(r-2)*math.cos(a), y+(r-2)*math.sin(a); o += path(seg((x, y, x-104, y-46)), TEAL, 5)+path(pts([(x-124, y-84), (x-104, y-88), (x-94, y-40), (x-114, y-36)], True), TEAL, 2, IVORY)+path(seg(*[(x-122+j*2.2, y-76+j*9.5, x-103+j*2.2, y-80+j*9.5) for j in range(5)]), TEAL, 1.2)
    return o

def armillary():
    """The Journal's own plate: an instrument for observing, with seven marks for seven subjects."""
    cx, cy, R = 800, 400, 272; o = ''
    o += path(pts(ellipse(cx, cy, 356, 356)), RULE, 1.3, dash='2 9')
    o += ground(cx, 822, 440, off=80)+disc(cx, 786, 150, 20, 26)+disc(cx, 762, 96, 13, 18)
    o += cylinder(cx-11, cx+11, 676, 762, 2.6)
    def band(rx, ry, a, w, c=INK, lo=0, hi=TAU, tick=0, sw=2):
        e, f = ellipse(cx, cy, rx, ry, a, lo, hi, 140), ellipse(cx, cy, rx-w, max(2, ry-w*(ry/rx)-1), a, lo, hi, 140)
        s = path(pts(np.vstack([e, f[::-1]]), True), 'none', 0, IVORY)+path(pts(e), c, sw)+path(pts(f), c, sw*.6)
        if tick:
            i = np.linspace(0, 139, tick).astype(int); s += path(seg(*[(*e[j], *(f[j] if q % 5 == 0 else e[j]*.45+f[j]*.55)) for q, j in enumerate(i)]), c, 1)
        return s
    rings = ((R-22, 84, -.42, 20, INK, 73), (R-22, 96, .72, 16, INK, 0), (R-26, 70, -1.18, 14, INK, 61))
    for rx, ry, a, w, c, tk in rings: o += band(rx, ry, a, w, c, math.pi, TAU, tk//2, 1.6)
    o += path(seg((cx-math.sin(.41)*330, cy+math.cos(.41)*330-0, cx+math.sin(.41)*330, cy-math.cos(.41)*330)), INK, 2)
    o += f'<circle cx="{cx}" cy="{cy}" r="92" fill="{IVORY}"/>'+solid('icosa', cx, cy, 84, w=2.4)
    for rx, ry, a, w, c, tk in rings: o += band(rx, ry, a, w, c, 0, math.pi, tk//2, 2.2)
    o += dot(cx, cy, R+14, 'none', INK, 2.6)+dot(cx, cy, R-6, 'none', INK, 1.4)+ticks(cx, cy, R-6, 0, TAU, 180, INK, .95, 8, 20, 15)
    for i in range(7):
        a = math.pi*(1.5+(i-3)*.145); o += dot(cx+(R+4)*math.cos(a), cy+(R+4)*math.sin(a), 11, IVORY, TEAL, 2.4)+dot(cx+(R+4)*math.cos(a), cy+(R+4)*math.sin(a), 4.5, TEAL)
    # the sight: a teal rule across the instrument
    a = -.3; u = np.array([math.cos(a), math.sin(a)]); C = np.array([cx, cy]); m = np.array([-u[1], u[0]])
    for s in (-1, 1):
        p, q = C+u*s*98, C+u*s*(R+72); o += path(seg((*p, *q)), TEAL, 2.4)+path(seg((*(q-m*17), *(q+m*17))), TEAL, 2.4)+dot(*(C+u*s*(R+72)), 5.5, IVORY, TEAL, 2)
    return o

def orrery():
    """Small worlds that turn by themselves. The crank, and the dial with its seven marks, are a person's."""
    cx, cy, k = 800, 372, .30; o = ''
    o += path(pts(ellipse(cx, 392, 372, 372, 0, math.pi*1.04, math.pi*1.96)), RULE, 1.3, dash='2 9')
    o += ground(cx, 828, 470, off=110)+disc(cx, 790, 300, 36, 26)+disc(cx, 764, 262, 31, 14)
    def ring(r, lo, hi, tick):   # a flat graduated ring, seen a little from above
        w = 17; e, f = ellipse(cx, cy, r, r*k, 0, lo, hi, 160), ellipse(cx, cy, r-w, (r-w)*k-1, 0, lo, hi, 160)
        s = path(pts(np.vstack([e, f[::-1]]), True), 'none', 0, IVORY)+path(pts(e), INK, 2.1)+path(pts(f), INK, 1.2)
        q = [(*e[j], *(f[j] if i % 5 == 0 else e[j]*.5+f[j]*.5)) for i, j in enumerate(np.linspace(0, 159, tick).astype(int))]
        s += path(seg(*q), INK, .95)
        if hi <= math.pi+.01: s += path(pts(e+[0, 7]), INK, 1.3)   # the rim nearest the eye has thickness
        return s
    rings = ((500, 91), (366, 71), (232, 46))
    worlds = [(500, 3.52, 'icosa', 47), (500, 5.30, 'cube', 33), (500, .80, 'dodeca', 56), (500, 2.36, 'octa', 40),
              (366, 4.30, 'octa', 27), (366, 5.98, 'icosa', 33), (366, 1.72, 'cube', 37), (232, 3.40, 'tetra', 30), (232, .30, 'cube', 25)]
    def world(r, a, kind, z):
        x, y = cx+(r-8)*math.cos(a), cy+(r-8)*k*math.sin(a); up = z*1.55
        return (path(seg((x, y, x, y-up+z*.5)), INK, 3)+path(pts(ellipse(x, y, 9, 4), True), INK, 1.6, IVORY)+solid(kind, x, y-up, z, .3*math.sin(a*3), w=1.9))
    for r, t in rings: o += ring(r, math.pi, TAU, t)
    for q in sorted((q for q in worlds if math.sin(q[1]) < 0), key=lambda q: q[0]*math.sin(q[1])): o += world(*q)
    # the drum that holds the works
    def drum(y0, y1, a):
        b = ellipse(cx, y1, a, a*.13, 0, 0, math.pi); s = path(pts(np.vstack([[(cx+a, y0)], b, [(cx-a, y0)]]), True), INK, 2, IVORY); q = []
        for i in range(1, 60):
            t = i*.021*(1+i*.028)
            if t > 1.28: break
            q.append((cx+a*math.cos(t), y0+a*.13*math.sin(t), cx+a*math.cos(t), y1+a*.13*math.sin(t)))
        return s+path(seg(*q), INK, .95)+path(pts(ellipse(cx, y0, a, a*.13), True), INK, 2, IVORY)
    o += drum(604, 742, 206)
    g = [(*ellipse(cx, 604, 150, 19, 0, a, a, 1)[0], *ellipse(cx, 604, 172, 22, 0, a, a, 1)[0]) for a in np.linspace(0, TAU, 73)]
    o += path(pts(ellipse(cx, 604, 150, 19), True), INK, 1.2)+path(seg(*g), INK, 1.3)
    o += cylinder(cx-34, cx+34, 540, 600, 2.6)+path(pts(ellipse(cx, 600, 34, 6, 0, 0, math.pi)), INK, 1.8, IVORY)+cylinder(cx-15, cx+15, 250, 540, 2.3)
    for y, a in ((540, 48), (478, 27)): o += disc(cx, y, a, a*.16, 9, 1.7)
    for r, t in rings[::-1]:   # arms from the column out to each ring
        for a in (.96, 2.74): o += path(seg((cx, cy+34, cx+(r-9)*math.cos(a), cy+(r-9)*k*math.sin(a)+3)), INK, 1.5)
    o += disc(cx, cy+28, 34, 7, 12, 1.7)
    for r, t in rings[::-1]: o += ring(r, 0, math.pi, t)
    # what they turn around
    o += solid('dodeca', cx, 196, 74, w=2.4)
    for q in sorted((q for q in worlds if math.sin(q[1]) >= 0), key=lambda q: q[0]*math.sin(q[1])): o += world(*q)
    # the dial: seven marks and one hand
    dx, dy = cx, 686; o += dot(dx, dy, 62, IVORY, TEAL, 2.6)+dot(dx, dy, 53, 'none', TEAL, 1.1)
    for i in range(7):
        a = math.pi*(1.5+(i-3)*.235); o += dot(dx+39*math.cos(a), dy+39*math.sin(a), 5.4, IVORY, TEAL, 2)
    a = math.pi*(1.5-3*.235); o += path(seg((dx-14*math.cos(a), dy-14*math.sin(a), dx+29*math.cos(a), dy+29*math.sin(a))), TEAL, 3)+dot(dx, dy, 5.5, TEAL)
    # the crank
    o += path(pts([(1004, 677), (1100, 677), (1100, 693), (1004, 693)], True), TEAL, 2.2, IVORY)+path(seg((1008, 688, 1096, 688), (1008, 684, 1096, 684)), TEAL, 1)
    o += path(pts([(1096, 568), (1114, 568), (1118, 700), (1092, 700)], True), TEAL, 2.2, IVORY)+dot(1105, 685, 13, IVORY, TEAL, 2.2)+dot(1105, 685, 4, TEAL)
    o += path(pts([(1114, 565), (1128, 558), (1180, 555), (1192, 565), (1192, 583), (1180, 593), (1128, 590), (1114, 583)], True), TEAL, 2.2, IVORY)
    o += path(seg((1128, 584, 1184, 586), (1128, 579, 1188, 580), (1128, 573, 1190, 574)), TEAL, 1.1)
    p = ellipse(1105, 685, 172, 172, 0, -.42, .42); o += path(pts(p), TEAL, 1.6, dash='2 8')+arrow(p[-8], p[-1], TEAL)
    return o

PLATES = {
    'armillary': (armillary, 'Engraving-style drawing of an armillary sphere: graduated rings around a solid, seven teal marks along the outer ring and a teal sighting rule across it.'),
    'bell-jar': (bell_jar, 'Engraving-style drawing of a many-sided solid sealed inside a bell jar. Dotted lines from outside stop at the glass. A single teal valve, with a graduated scale, leads to a finished solid.'),
    'balance': (balance, 'Engraving-style drawing of a balance. One pan holds six small solids, the other a single large one. The pointer and its graduated scale are teal.'),
    'loom': (loom, 'Engraving-style drawing of a loom. Threads from five different solids pass through one comb and are woven into a single cloth by one teal thread and its shuttle.'),
    'hourglass': (hourglass, 'Engraving-style drawing of an hourglass. A crowd of small solids fills the upper bulb. A graduated teal collar rings the narrow neck, and only two finished solids have reached the bottom.'),
    'kite': (kite, 'Engraving-style drawing of a many-sided kite with a tail of small solids flying in the wind, held by a measured teal line that runs down to a hand reel on the ground.'),
    'orrery': (orrery, 'Engraving-style drawing of an orrery. Nine small solids stand on three graduated rings that turn around a larger one. The hand crank that drives them, and a dial with seven marks, are teal.'),
}
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for name in sys.argv[1:] or PLATES:
        draw, alt = PLATES[name]
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" width="1600" height="900" role="img" aria-labelledby="t"><title id="t">{alt}</title>'
               f'<rect width="1600" height="900" fill="{IVORY}"/>{draw()}</svg>\n')
        with open(os.path.join(OUT, name+'.svg'), 'w', encoding='utf-8') as f: f.write(svg)
        print(name, len(svg)//1024, 'KB')
