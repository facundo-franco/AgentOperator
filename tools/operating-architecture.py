"""Draws the operating architecture (wide, tall and a preview without annotations) and the method.

    pip install numpy pillow scipy fonttools brotli
    python3 tools/operating-architecture.py PORTRAIT.jpg PLEX_MONO.woff2

PORTRAIT is an 800 x 800 photograph on a plain gray ground. It is redrawn as engraved
lines, so the files hold no bitmap. Lettering is stored as outlines, so they need no font.
Not deployed: see .vercelignore.
"""
import math, sys, os
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.varLib import instancer

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
IVORY, INK, TEAL, GRAY, RULE = '#F4F1EA', '#161519', '#0A6575', '#605E5F', '#D6D4CE'
rng = np.random.default_rng(7)
def n(v):
    s = '%.1f' % v
    return s[:-2] if s.endswith('.0') else s

# ---------- lettering ----------
EDGE, QUIET = [2400], [False]
BOXES, SEEN = [], []      # where lettering falls: a first pass records it, a second keeps lines out
def clear(pts, pad=9):
    p = np.asarray(pts)
    if p[:, 0].max() > EDGE[0]-20 or p[:, 0].min() < 20: return False
    return not any(((p[:, 0] > a-pad) & (p[:, 0] < c+pad) & (p[:, 1] > b-pad) & (p[:, 1] < d+pad)).any() for a, b, c, d in BOXES)
class Face:
    def __init__(self, font, key):
        self.font, self.key = font, key
        self.gs, self.cmap, self.upm = font.getGlyphSet(), font.getBestCmap(), font['head'].unitsPerEm
        self.used = {}
    def width(self, s, size, track=0):
        return sum(self.gs[self.cmap[ord(c)]].width for c in s) * size / self.upm + track * size * (len(s) - 1)
    def draw(self, s, x, y, size, fill, anchor='start', track=0, halo=7):
        w = self.width(s, size, track)
        x -= {'start': 0, 'middle': w / 2, 'end': w}[anchor]
        k, uses, cx = size / self.upm, [], 0
        SEEN.append((x, y-size*.78, x+w, y+size*.24))
        for c in s:
            g = self.cmap[ord(c)]
            if c != ' ':
                if g not in self.used:
                    p = SVGPathPen(self.gs, ntos=lambda v: str(round(v))); self.gs[g].draw(TransformPen(p, (1, 0, 0, -1, 0, 0)))
                    self.used[g] = (self.key + str(len(self.used)), p.getCommands())
                uses.append(f'<use href="#{self.used[g][0]}" x="{round(cx)}"/>')
            cx += self.gs[g].width + track * self.upm
        t = f'transform="translate({n(x)} {n(y)}) scale({k:.4f})"'
        body = ''.join(uses)
        h = f'<g {t} fill="{IVORY}" stroke="{IVORY}" stroke-width="{halo / k:.0f}" stroke-linejoin="round">{body}</g>' if halo else ''
        return h + f'<g {t} fill="{fill}">{body}</g>'
    def defs(self):
        return ''.join(f'<path id="{i}" d="{d}"/>' for i, d in self.used.values())

# ---------- geometry ----------
def bez(p0, p1, p2, p3, m=60):
    t = np.linspace(0, 1, m)[:, None]
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))
    return (1-t)**3*p0 + 3*(1-t)**2*t*p1 + 3*(1-t)*t*t*p2 + t**3*p3
def norm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def normals(p):
    d = norm(np.gradient(p, axis=0)); return np.stack([-d[:, 1], d[:, 0]], 1)
def smooth(p):
    """Points to a smooth cubic path, thinned."""
    p = np.asarray(p, float)
    if len(p) > 14: p = p[np.unique(np.linspace(0, len(p)-1, max(8, len(p)//6)).round().astype(int))]
    d = f'M{n(p[0][0])} {n(p[0][1])}'
    q = np.vstack([p[0], p, p[-1]])
    for i in range(1, len(q)-2):
        a, b = q[i] + (q[i+1]-q[i-1])/6, q[i+1] - (q[i+2]-q[i])/6
        d += f'C{n(a[0])} {n(a[1])} {n(b[0])} {n(b[1])} {n(q[i+1][0])} {n(q[i+1][1])}'
    return d
def line(d, c=INK, w=1.2, dash=None, op=None, extra=''):
    return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w:g}"' + (f' stroke-dasharray="{dash}"' if dash else '') + (f' stroke-opacity="{op}"' if op else '') + f' stroke-linecap="round"{extra}/>'
def dot(x, y, r, fill=INK, stroke=None, w=1.4):
    return f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{fill}"' + (f' stroke="{stroke}" stroke-width="{w:g}"' if stroke else '') + '/>'
def arrow(p, at=1.0, c=INK, s=13):
    i = max(1, min(len(p)-1, int(at*(len(p)-1)))); q = p[i]; j = max(0, i-2)
    d = norm(p[i]-p[j]); m = np.array([-d[1], d[0]])
    a, b, e = q - d*s + m*s*.34, q - d*s - m*s*.34, q - d*s*.72
    return f'<path d="M{n(q[0])} {n(q[1])}L{n(a[0])} {n(a[1])}L{n(e[0])} {n(e[1])}L{n(b[0])} {n(b[1])}Z" fill="{c}"/>'

# ---------- Platonic solids, engraved ----------
P = (1+5**.5)/2
def solid_def(kind):
    s = [-1, 1]
    if kind == 'tetra': v = [(1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1)]
    if kind == 'cube': v = [(a,b,c) for a in s for b in s for c in s]
    if kind == 'octa': v = [(a,0,0) for a in s]+[(0,a,0) for a in s]+[(0,0,a) for a in s]
    if kind == 'icosa': v = [q for a in s for b in s for q in ((0,a,b*P),(a,b*P,0),(b*P,0,a))]
    if kind == 'dodeca': v = [(a,b,c) for a in s for b in s for c in s]+[q for a in s for b in s for q in ((0,a/P,b*P),(a/P,b*P,0),(b*P,0,a/P))]
    v = np.array(v, float); v /= np.linalg.norm(v[0])
    from scipy.spatial import ConvexHull
    groups = {}
    for sx, eq in zip(*(lambda h: (h.simplices, h.equations))(ConvexHull(v))): groups.setdefault(tuple(np.round(eq, 4)), set()).update(sx)
    faces = []
    for eq, idx in groups.items():
        nn, idx = np.array(eq[:3]), list(idx); c = v[idx].mean(0); u = norm(v[idx[0]]-c); w = np.cross(nn, u)
        idx.sort(key=lambda i: math.atan2((v[i]-c)@w, (v[i]-c)@u)); faces.append((nn, idx))
    return v, faces
SOLIDS = {k: solid_def(k) for k in ('tetra','cube','octa','icosa','dodeca')}
def rot(a, b, c):
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]]) @ np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]]) @ np.array([[cc,-sc,0],[sc,cc,0],[0,0,1]])
def tetra_view():
    v, faces = SOLIDS['tetra']; best = (0, None); g = np.random.default_rng(3)
    for _ in range(4000):
        a = g.uniform(-3.14, 3.14, 3); q = v@rot(*a).T; xy = q[:, :2]; ar = []
        for nn, i in faces:
            if (nn@rot(*a).T)[2] > .05: p = xy[i]; ar.append(abs(np.cross(np.r_[p[1]-p[0], 0], np.r_[p[2]-p[0], 0])[2]))
        o = np.sort(q[:, 1]); up = o[-1]-o[-2] > .85 and abs(xy[np.argmax(q[:, 1]), 0]) < .22
        if len(ar) == 2 and up and min(ar)/max(ar) > .4 and sum(ar) > best[0]: best = (sum(ar), a)
    return best[1]
TETRA = tetra_view()
def hatch(poly, ang, gap):
    d = np.array([math.cos(ang), math.sin(ang)]); m = np.array([-d[1], d[0]]); s = poly@m; out = ''
    for h in np.arange(s.min()+gap*.7, s.max(), gap):
        xs = []
        for i in range(len(poly)):
            a, b, sa, sb = poly[i], poly[(i+1) % len(poly)], s[i], s[(i+1) % len(poly)]
            if (sa-h)*(sb-h) < 0: xs.append(a+(b-a)*(h-sa)/(sb-sa))
        if len(xs) == 2: out += f'M{n(xs[0][0])} {n(xs[0][1])}L{n(xs[1][0])} {n(xs[1][1])}'
    return out
def solid(kind, x, y, r, seed=0, col=INK, ghost=False, w=1.7):
    v, faces = SOLIDS[kind]; g = np.random.default_rng(seed+11)
    a, b, c = (.42+g.uniform(-.2,.2), .55+g.uniform(-.4,.4), g.uniform(-.3,.3)) if kind != 'tetra' else TETRA
    R = rot(a, b, c); q = v@R.T
    xy = q[:, :2]*[1, -1]*r+[x, y]; L = norm(np.array([-.5, .75, .6])); back = ''; front = ''; H = ''; out = ''
    order = sorted(faces, key=lambda f: (f[0]@R.T)[2]); sil = ''
    for nn, idx in order:
        m = nn@R.T; poly = xy[idx]; d = 'M'+'L'.join(f'{n(a)} {n(b)}' for a, b in poly)+'Z'
        if m[2] <= 0: back += d; continue
        front += d
        if ghost: continue
        lum = max(0, m@L); e = xy[idx[1]]-xy[idx[0]]; ang = math.atan2(e[1], e[0])
        if lum < .93: H += hatch(poly, ang, max(2.6, r*(.06+.13*lum)))
        if lum < .38: H += hatch(poly, ang+1.05, max(3, r*.1))
    if ghost: return f'<g fill="none" stroke="{col}" stroke-linejoin="round"><path d="{back}" stroke-width="{w*.5:.2g}" stroke-dasharray="2 4"/><path d="{front}" fill="{IVORY}" fill-opacity=".6" stroke-width="{w*.75:.2g}" stroke-dasharray="5 4"/></g>'
    return f'<g stroke="{col}" stroke-linejoin="round" fill="none"><path d="{front}" fill="{IVORY}" stroke-width="{w:g}"/><path d="{H}" stroke-width="{max(.55, w*.42):.2g}"/></g>'

# ---------- the portrait, as engraved lines ----------
def portrait(path, cx, cy, R, rows):
    im = np.asarray(Image.open(path).convert('RGB').resize((800, 800)), float)/255
    lum = im@[.3, .59, .11]; sat = im.max(2)-im.min(2)
    mask = nd.binary_opening((sat > .085) | (lum < .4), iterations=3); lab, k = nd.label(mask)
    mask = nd.binary_fill_holes(nd.binary_closing(lab == 1+np.argmax(nd.sum(mask, lab, range(1, k+1))), iterations=7))
    soft = np.clip(nd.gaussian_filter(mask.astype(float), 1.6)*2-1, 0, 1)
    detail = np.clip(lum+1.0*(lum-nd.gaussian_filter(lum, 12)), 0, 1)
    lo, hi = np.percentile(detail[mask], [3, 96]); tone = np.clip((detail-lo)/(hi-lo), 0, 1)
    edge = np.clip(nd.gaussian_filter((mask ^ nd.binary_erosion(mask, iterations=4)).astype(float), 1.2)*1.3, 0, 1)
    dark = np.clip(np.maximum(nd.gaussian_filter(.13+.87*(1-tone**1.15), 1.2)*soft, edge*.62), 0, 1)
    ccx, ccy, cr = 410, 330, 285                     # head and shoulders within the photograph
    s = R/cr; gap = 2*R/rows; d = ''
    for i in range(rows):
        y0 = -R+gap*(i+.5); half = math.sqrt(max(0, (R-1)**2-y0*y0)); xs = np.arange(-half, half, 2.4)
        if len(xs) < 4: continue
        ys = y0+3.2*np.sin(xs/R*2.6+.5)*(1-(y0/R)**2)  # a slight swell, as a burin follows form
        px, py = xs/s+ccx, ys/s+ccy
        k = nd.map_coordinates(dark, [py, px], order=1, mode='nearest')
        th = np.where(k > .05, .22+k*1.0*gap, 0)
        on = th > 0; edges = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0]))
        for a, b in zip(edges[::2], edges[1::2]):
            if b-a < 3: continue
            up = [(xs[j]+cx, ys[j]+cy-th[j]/2) for j in range(a, b)]; dn = [(xs[j]+cx, ys[j]+cy+th[j]/2) for j in range(b-1, a-1, -1)]
            pts, o = up+dn, None
            for j, (u, v) in enumerate(pts):
                u, v = round(u*10), round(v*10)
                if o is None: d += f'M{u/10:g} {v/10:g}l'
                else: d += (f'{(u-o[0])/10:g} {(v-o[1])/10:g} ')
                o = (u, v)
            d = d.rstrip()+'z'
    return f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="{IVORY}"/><path d="{d}" fill="{INK}"/>'

def ring(cx, cy, r, ticks=120, c=INK):
    d = ''
    for i in range(ticks):
        a = i/ticks*math.tau; L = 14 if i % 10 == 0 else 6
        d += f'M{n(cx+r*math.cos(a))} {n(cy+r*math.sin(a))}L{n(cx+(r+L)*math.cos(a))} {n(cy+(r+L)*math.sin(a))}'
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c}" stroke-width="1.3"/>'+line(d, c, .9)

# ---------- limbs ----------
def limb(hub, hr, end, er, bend, wide, sa, planned=False, ribs=True):
    """A tapering bundle: strands that leave the hub together and close on the solid."""
    hub, end = np.array(hub, float), np.array(end, float); L = np.linalg.norm(end-hub)
    d0 = np.array([math.cos(sa), math.sin(sa)]); u = norm(end-hub); m = np.array([-u[1], u[0]])
    p = bez(hub+d0*hr, hub+d0*(hr+L*.36), end-u*L*.34+m*bend*L, end-norm(u-m*bend*1.7)*er, 90)
    nn = normals(p); t = np.linspace(0, 1, 90)
    prof = wide*(1-t)**.85*(.55+.45*np.cos(t*2.2)**2)+3.2*(1-t**8)
    o = ''
    if planned:
        return line(smooth(p), GRAY, 1.5, '3 7')+arrow(p, .97, GRAY), p, nn, prof
    body = np.vstack([p+nn*prof[:, None], (p-nn*prof[:, None])[::-1]])
    o += f'<path d="{smooth(p+nn*prof[:, None])}L{smooth((p-nn*prof[:, None])[::-1])[1:]}Z" fill="{IVORY}"/>'
    if ribs:                                          # cross-contours on the shaded side
        r1 = r2 = ''; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; pos = 6
        side = 1 if nn[45][1] > 0 else -1
        while pos < s[-1]*.93:
            i = min(89, int(np.searchsorted(s, pos))); w = prof[i]; q, a, tn = p[i], nn[i]*side, norm(p[min(89, i+1)]-p[max(0, i-1)])
            e, f = q+a*w, q+a*w*(.12 if (int(pos/5) % 2) else -.18); c = (e+f)/2+tn*w*.42
            r1 += f'M{n(e[0])} {n(e[1])}Q{n(c[0])} {n(c[1])} {n(f[0])} {n(f[1])}'; pos += 3.6+w*.16
        o += line(r1, INK, .6, op=.75)
    for k, w in ((1, 1.7), (.46, .8), (0, .8), (-.5, .8), (-1, 1.5)): o += line(smooth(p+nn*(prof*k)[:, None]), INK, w)
    return o, p, nn, prof
def spiral(q, d, size, turn, c=INK, w=1):
    """A tendril: straight at first, then closing on itself."""
    a = math.atan2(d[1], d[0]); pts = [np.array(q, float)]; L = 40
    for i in range(L):
        a += turn*(.015+.30*(i/L)**2.1); pts.append(pts[-1]+np.array([math.cos(a), math.sin(a)])*size/17*(1.35-i/L))
    pts = np.array(pts); return line(smooth(pts), c, w), pts
def tendrils(p, nn, prof, seed, size, count):
    g = np.random.default_rng(seed); o = ''
    for j in range(count):
        i = int(89*(.30+.58*(j+.5)/count)); sd = 1 if j % 2 else -1
        t = norm(p[min(89, i+2)]-p[i-2]); d = norm(t*.85+nn[i]*sd*.7)
        ln, pts = spiral(p[i]+nn[i]*sd*prof[i], d, size*g.uniform(.7, 1.15), sd, INK, 1.05)
        if not clear(pts): continue
        o += ln
        e = pts[-1]
        o += dot(*pts[int(20)], 3.2, IVORY, INK, 1.1) if j % 3 else dot(*pts[16], 2.6)
        o += dot(e[0], e[1], 2.2)
    return o

PLEX = FR = None
def label(x, y, lines, anchor, size, lead=1.34, first=INK, rest=GRAY, sub=.76, track=.02):
    o = ''; yy = y
    for i, s in enumerate(lines):
        z = size if i == 0 else size*sub
        o += PLEX.draw(s, x, yy, z, first if i == 0 else rest, anchor, track); yy += size*sub*lead+(size*(1-sub)*.9 if i == 0 else 0)
    return o

def write(name, W, H, body, title, desc, box=None):
    x, y, w, h = box or (0, 0, W, H)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">'
           f'<title id="t">{title}</title><desc id="d">{desc}</desc><defs>{PLEX.defs()}{FR.defs()}</defs>'
           f'<rect width="{W}" height="{H}" fill="{IVORY}"/>{body}</svg>\n')
    if QUIET[0]: return
    open(os.path.join(ROOT, 'images', name), 'w', encoding='utf-8').write(svg); print(name, len(svg)//1024, 'KB')

TITLE = 'The operating architecture of Agent Operator'
DESC = ('Facundo Franco, the human operator, is at the top. Lines lead to ChatGPT, a strategic reasoning partner, and through Claude Code, the execution layer, '
        'to two branching networks: ScoutHalo, the primary venture, and KYRON ONE, the secondary venture, in development. Teal lines carry the work back for final verification.')

def fan(a, b, bend, m=60):
    a, b = np.array(a, float), np.array(b, float); u = b-a; k = np.array([-u[1], u[0]])*bend
    return bez(a, a+u*.35+k, a+u*.7+k*.6, b, m)

# ScoutHalo: solid, leaves (first item is the limb's name)
SCOUT = [
 ('search', 'dodeca', ['Search and ranking', 'Query understanding', 'Multi-source retrieval', 'Fixed checks on results']),
 ('location', 'octa', ['Location intelligence', 'Fit for the need', 'Visual evidence']),
 ('geo', 'icosa', ['Geographic reasoning', 'Verified coordinates', 'Search area', 'Maps']),
 ('evidence', 'cube', ['Evidence', 'and verification', 'Confirmed', 'Not confirmed', 'Unsupported: removed']),
 ('places', 'dodeca', ['Place database', 'One record per place', 'In development']),
 ('data', 'octa', ['Data acquisition', 'and infrastructure', 'Scheduled jobs', 'Freshness and coverage']),
 ('saved', 'tetra', ['Saved places', 'and collections', 'Plans']),
 ('product', 'icosa', ['Product and interface', 'Web, desktop to phone', 'Design decisions']),
 ('auth', 'cube', ['Accounts and payments', 'Sign-in and sync', 'Subscriptions']),
 ('testing', 'octa', ['Testing and production', 'Unit and end-to-end', 'Search evaluations', 'Deployment']),
 ('marketing', 'tetra', ['Marketing', 'and distribution']),
]
KYRON = [
 ('sources', 'octa', ['Sourced evidence', 'Official figures']),
 ('library', 'dodeca', ['Private Library', 'Files, passages']),
 ('engine', 'icosa', ['Forecast engine', 'Fixed rules']),
 ('sealed', 'cube', ['Sealed forecasts', 'Scored on outcomes']),
 ('access', 'tetra', ['Private access', 'By invitation']),
 ('controls', 'octa', ['Research controls', 'Signals tested apart']),
]

def scene(o, cfg):
    """Shared drawing for both formats."""
    S, OP, R = cfg['type'], cfg['operator'], cfg['R']
    hx, hy = cfg['scout']; kx, ky = cfg['kyron']; gx, gy = cfg['gpt']; ag = cfg['agents']; u = cfg.get('u', 1)
    back, mid, top = [], [], []
    # measured ground: faint concentric arcs behind the primary network
    for r in cfg['ground']: back.append(f'<circle cx="{hx}" cy="{hy}" r="{r}" fill="none" stroke="{RULE}" stroke-width="1.2"' + (' stroke-dasharray="2 9"' if r % 20 else '') + '/>')
    for r in cfg['kground']: back.append(f'<circle cx="{kx}" cy="{ky}" r="{r}" fill="none" stroke="{RULE}" stroke-width="1.2"/>')
    # operator to agents to ventures
    for i, (x, y, kind) in enumerate(ag):
        a0 = math.radians(cfg['fanout'][i]); s0 = (OP[0]+(R+34)*math.cos(a0), OP[1]+(R+34)*math.sin(a0))
        for k in (-1, 0, 1):
            p = bez(s0, (s0[0]+math.cos(a0)*120*u+k*9, s0[1]+math.sin(a0)*120*u), (x+k*16, y-150*u), (x+k*7, y-cfg['ar']*.8)); mid.append(line(smooth(p), INK, 1.7 if k == 0 else .8))
        mid.append(arrow(p*0+bez(s0, (s0[0]+math.cos(a0)*120*u, s0[1]+math.sin(a0)*120*u), (x, y-150*u), (x, y-cfg['ar']*1.02)), 1, INK, 16))
        for j, (tx, ty, tr, n2) in enumerate([(hx, hy, cfg['hr'], cfg['toScout'][i]), (kx, ky, cfg['khr'], cfg['toKyron'][i])]):
            for k in range(n2):
                a = math.radians(-90+(i-2)*15*(1 if j == 0 else .8)+(k-(n2-1)/2)*7); e = (tx+tr*1.04*math.cos(a), ty+tr*1.04*math.sin(a))
                q = bez((x+(k-(n2-1)/2)*8, y+cfg['ar']*.8), (x+(k-(n2-1)/2)*20, y+150*u), (e[0]+math.cos(a)*150*u, e[1]+math.sin(a)*150*u), e)
                mid.append(line(smooth(q), INK, 1.5 if k == 0 else .85)); 
                if k == 0: mid.append(arrow(q, 1, INK, 14))
                if k == n2-1 and n2 > 1: mid.append(dot(*q[34], 3.4, IVORY, INK, 1.2))
        top.append(f'<circle cx="{x}" cy="{y}" r="{cfg["ar"]*1.42:.0f}" fill="{IVORY}" stroke="{RULE}" stroke-width="1.2"/>'+solid(kind, x, y, cfg['ar'], i))
    for x, y, kind in cfg['ghosts']:
        p = bez((OP[0]+(R+34)*math.cos(.93), OP[1]+(R+34)*math.sin(.93)), (OP[0]+R*1.6, OP[1]+R*1.35), (x, y-130*u), (x, y-cfg['ar'])); back.append(line(smooth(p), GRAY, 1, '3 7')); top.append(solid(kind, x, y, cfg['ar']*.72, 5, GRAY, True))
    # reasoning partner: a two-way loop
    gr = cfg['gr']
    for r, ds in ((gr*1.35, None), (gr*1.62, '2 8'), (gr*1.95, None)): back.append(f'<circle cx="{gx}" cy="{gy}" r="{r:.0f}" fill="none" stroke="{RULE if ds is None else GRAY}" stroke-width="1.2"' + (f' stroke-dasharray="{ds}"' if ds else '') + '/>')
    for k in (0, 1, 2):
        a = bez((OP[0]-(R+34)*math.cos(cfg['ask']+k*.05), OP[1]+(R+34)*math.sin(cfg['ask']+k*.05)), (OP[0]-R-150*u, OP[1]+R*cfg['askdrop']+k*12), (gx+30*k, gy-gr-170*u), (gx+10+k*8, gy-gr*1.05)); mid.append(line(smooth(a), INK, 1.6 if k == 0 else .8))
        if k == 0: mid.append(arrow(a, 1, INK, 16))
    b = bez((gx+gr*1.02, gy-gr*.3), (gx+gr*2.6, gy-gr*.9), (OP[0]-R*.95, OP[1]+R*1.75), (OP[0]-(R+34)*math.cos(cfg['answer']), OP[1]+(R+34)*math.sin(cfg['answer']))); mid += [line(smooth(b), TEAL, 1.9), arrow(b, 1, TEAL, 16)]
    top.append(solid('icosa', gx, gy, gr, 3, w=2))
    for i, a in enumerate(cfg['gdots']):
        a = math.radians(a); q = (gx+gr*1.62*math.cos(a), gy+gr*1.62*math.sin(a)); top.append(dot(*q, 6, IVORY, INK, 1.6)); back.append(line(f'M{n(gx+gr*math.cos(a))} {n(gy+gr*math.sin(a))}L{n(q[0])} {n(q[1])}', INK, 1))
    # ventures
    ends = {}
    for hub, hr, items, pos, wide, er, seed in ((( hx, hy), cfg['hr'], SCOUT, cfg['send'], cfg['wide'], cfg['er'], 0), ((kx, ky), cfg['khr'], KYRON, cfg['kend'], cfg['kwide'], cfg['ker'], 60)):
        for j, (key, kind, txt) in enumerate(items):
            x, y, bend, anchor, lx, ly, sa = pos[key]
            g, p, nn, pr = limb(hub, hr*.86, (x, y), er*1.12, bend, wide, math.radians(sa)); mid.append(g)
            mid.append(tendrils(p, nn, pr, seed+j, cfg['curl']*(1 if seed == 0 else .66), cfg['tn'] if seed == 0 else max(2, cfg['tn']-3)))
            # work returns along the limb, in teal
            rt = p[::-1]+nn[::-1]*(-(pr[::-1])*1-7-10*np.sin(np.linspace(0, math.pi, 90)))[:, None]; mid += [line(smooth(rt[4:82]), TEAL, 1.5), arrow(rt, .5, TEAL, 12)]
            # tendrils beyond the solid
            out = norm(np.array([x-hub[0], y-hub[1]], float)); mm = np.array([-out[1], out[0]])
            for sd, sz in ((1, 1), (-1, .8), (.35, .62)):
                if cfg.get('quiet') and abs(sd) < 1: continue
                l, pts = spiral(np.array([x, y])+norm(out+mm*sd*.8)*er*1.05, norm(out+mm*sd*.8), cfg['curl']*.8*sz, 1 if sd > 0 else -1)
                if not clear(pts): continue
                back.append(l); back.append(dot(*pts[-1], 2.4))
            top.append(solid(kind, x, y, er, seed+j)); ends[key] = np.array([x, y], float)
            two = len(txt) > 1 and txt[1][:4] == 'and '
            ls = [txt[0]]+([txt[1]] if two else []); rest = txt[2 if two else 1:]
            if cfg.get('split') and not two and seed == 0 and len(txt[0]) > 13: ls = txt[0].split(' ', 1)
            yy = ly
            if cfg.get('bare'): continue
            for s in ls: top.append(PLEX.draw(s, lx, yy, S, INK, anchor, .01)); yy += S*1.2
            if cfg['leaves']:
                yy += S*.06
                for s in rest: top.append(PLEX.draw(s, lx, yy, S*.76, TEAL if s == 'In development' else GRAY, anchor, .01)); yy += S*1.0
        # the hub itself
        top.append(f'<circle cx="{hub[0]}" cy="{hub[1]}" r="{hr*1.12:.0f}" fill="{IVORY}" stroke="{INK}" stroke-width="1.5"/>'+ring(hub[0], hub[1], hr*1.12, 90 if seed == 0 else 60)+solid('dodeca' if seed == 0 else 'icosa', hub[0], hub[1], hr*.9, 2 if seed == 0 else 8, w=2.3 if seed == 0 else 1.9))
    # checks between neighboring systems
    for a, b2, bd in cfg['cross']:
        p = fan(ends[a], ends[b2], bd); q = p[10:-9]; back += [line(smooth(q), TEAL, 1.3, '7 6'), arrow(q, 1, TEAL, 12)]
    # everything returns to the operator
    for pts, dash in cfg['returns']:
        p = bez(*pts, 100); back.append(line(smooth(p), TEAL, 2.4 if not dash else 1.8, dash)); back += [arrow(p, 1, TEAL, 20), arrow(p, .55, TEAL, 17)]
        if not dash: back.append(line(smooth(p+normals(p)*7), TEAL, .8))
    for pts in cfg.get('sends', []):
        for k in (-1, 0, 1): back.append(line(smooth(bez(*[(a+k*7, b) for a, b in pts], 100)), INK, 1.6 if k == 0 else .8))
        back += [arrow(bez(*pts, 100), 1, INK, 16), arrow(bez(*pts, 100), .5, INK, 14)]
    # the operator
    top += [f'<circle cx="{OP[0]}" cy="{OP[1]}" r="{R+30}" fill="{IVORY}"/>', portrait(sys.argv[1], OP[0], OP[1], R, cfg['rows']), f'<circle cx="{OP[0]}" cy="{OP[1]}" r="{R+4}" fill="none" stroke="{INK}" stroke-width="2"/>', ring(OP[0], OP[1], R+16, 180, TEAL)]
    o += back+mid+top

def wide(preview=False):
    W, H, S = 2400, 2600, 27; o = []; EDGE[0] = W
    OP, R = (1200, 330), 200
    send = {  # x, y, bend, anchor, label x, label y, angle at the hub
     'search': (430, 1235, .16, 'start', 90, 1085, 205), 'location': (318, 1530, -.16, 'start', 90, 1642, 178), 'geo': (330, 1868, .15, 'start', 90, 1990, 155),
     'evidence': (550, 2130, -.15, 'middle', 470, 2255, 132), 'places': (800, 2330, .13, 'middle', 800, 2450, 112), 'data': (1040, 2120, -.13, 'middle', 1030, 2235, 90),
     'saved': (1330, 2330, .12, 'middle', 1330, 2450, 66), 'product': (1510, 2090, -.15, 'middle', 1550, 2215, 47), 'auth': (1610, 1830, .15, 'middle', 1625, 1945, 24),
     'testing': (1590, 1545, -.16, 'middle', 1600, 1655, 2), 'marketing': (1470, 1265, .14, 'start', 1545, 1262, 336)}
    kend = {'sources': (1840, 1450, -.14, 'start', 1672, 1540, 182), 'library': (1850, 1800, .14, 'middle', 1845, 1888, 140), 'engine': (2065, 1950, -.12, 'middle', 2065, 2045, 95),
     'sealed': (2275, 1800, .12, 'end', 2345, 1890, 50), 'access': (2300, 1490, -.14, 'end', 2385, 1584, 352), 'controls': (2240, 1255, .12, 'end', 2285, 1160, 318)}
    cfg = dict(type=S, operator=OP, R=R, rows=112, scout=(960, 1580), hr=118, kyron=(2045, 1530), khr=70, gpt=(430, 720), gr=78, gdots=[200, 160, 122, 58], ask=.72, askdrop=1.05, answer=.92,
      agents=[(850, 900, 'tetra'), (1040, 960, 'cube'), (1240, 975, 'octa'), (1440, 960, 'icosa'), (1630, 900, 'dodeca')], ar=48, fanout=[113, 102, 90, 78, 66],
      toScout=[4, 4, 4, 2, 1], toKyron=[0, 0, 1, 2, 3], ghosts=[(1765, 775, 'octa'), (1850, 655, 'cube')], send=send, kend=kend, wide=30, kwide=15, er=44, ker=30, curl=105, tn=6, leaves=True, bare=preview,
      ground=[300, 470, 660], kground=[170, 290],
      cross=[('search', 'location', .25), ('geo', 'evidence', .25), ('evidence', 'places', .25), ('data', 'places', .3), ('saved', 'product', -.4), ('testing', 'marketing', .22),
             ('library', 'engine', -.25), ('engine', 'sealed', -.3), ('controls', 'access', -.2)],
      returns=[(((880, 1475), (650, 1160), (690, 760), (1097, 543)), None), (((2128, 1482), (2460, 1130), (2470, 420), (1444, 352)), None), (((1083, 535), (640, 700), (560, 1150), (850, 1500)), '2 9')])
    scene(o, cfg)
    if preview:       # for small sizes: every line of the drawing, and only the four names, set larger
        for t, x, y, z, an in (('ChatGPT', 90, 545, 92, 'start'), ('Claude Code', 1850, 850, 92, 'start'), ('ScoutHalo', 960, 1868, 128, 'middle'), ('KYRON ONE', 2045, 1712, 84, 'middle')):
            o.append(FR.draw(t, x, y, z, INK, an, -.02, halo=20))
        return write('operating-architecture-preview.svg', W, H, ''.join(o), TITLE, DESC, (60, 88, 2330, 2404))
    A = lambda *a, **k: o.append(PLEX.draw(*a, **k))
    left = [(205, 'Product vision', 'and strategy'), (318, 'Creative direction', 'and taste'), (431, 'Architectural', 'decisions')]
    right = [(205, 'Delegation', 'and orchestration'), (318, 'Quality standards', 'and final verification'), (431, 'Execution', 'and accountability')]
    for side, items in ((-1, left), (1, right)):
        for y, a, b in items:
            ang = math.asin(max(-1, min(1, (y-8-OP[1])/(R+34)*.8))); q = (OP[0]+side*(R+34)*math.cos(ang), OP[1]+(R+34)*math.sin(ang)); x = OP[0]+side*330
            o += [line(f'M{n(q[0])} {n(q[1])}L{x-side*26} {y-8}L{x-side*10} {y-8}', INK, 1), dot(q[0], q[1], 4)]
            A(a, x, y, S, INK, 'end' if side < 0 else 'start', .01); A(b, x, y+31, S, INK, 'end' if side < 0 else 'start', .01)
    A('THE HUMAN OPERATOR DECIDES', 1200, 58, 24, TEAL, 'middle', .16)
    o.append(FR.draw('ChatGPT', 90, 520, 62, INK, 'start', -.01)); A('Strategic reasoning partner', 90, 560, 21, GRAY, 'start', .01)
    A('Research', 262, 684, 22, INK, 'end', .01); A('Exploration', 262, 772, 22, INK, 'end', .01); A('Strategy', 335, 874, 22, INK, 'middle', .01); A('Decisions', 530, 874, 22, INK, 'middle', .01)
    o.append(FR.draw('Claude Code', 1935, 790, 62, INK, 'start', -.01)); A('Execution layer', 1937, 832, 21, GRAY, 'start', .01); A('Up to five sessions at', 1937, 864, 21, GRAY, 'start', .01); A('once, occasionally seven', 1937, 892, 21, GRAY, 'start', .01)
    o.append(FR.draw('ScoutHalo', 960, 1836, 88, INK, 'middle', -.02, halo=18)); A('PRIMARY VENTURE', 960, 1874, 21, TEAL, 'middle', .14)
    o.append(FR.draw('KYRON ONE', 2045, 1690, 52, INK, 'middle', -.01, halo=14)); A('IN DEVELOPMENT', 2045, 1722, 19, TEAL, 'middle', .12)
    o.append(line('M1800 2205H2345', INK, 1.2)); y = 2252
    for i, t in enumerate(['Direction and delegation', 'Work returned and verified', 'Falls short: goes round again', 'An area of work, not a', 'Extra sessions, when needed']):
        yy = y+i*46+(26 if i > 3 else 0); p = np.array([[1802+j*3, yy-8] for j in range(28)], float)
        if i < 3: c = INK if i == 0 else TEAL; o += [line(smooth(p), c, 1.9, '2 9' if i == 2 else None), arrow(p, 1, c, 14)]
        if i == 3: o.append(solid('icosa', 1842, yy+4, 20, 1, w=1.1)); A('permanently assigned agent', 1910, yy+27, 21, GRAY, 'start', 0)
        if i == 4: o.append(solid('octa', 1842, yy-6, 20, 5, GRAY, True, 1.3))
        A(t, 1910, yy, 21, GRAY, 'start', 0)
    write('operating-architecture.svg', W, H, ''.join(o), TITLE, DESC)

def tall():
    W, H, S = 1080, 3300, 33; o = []; EDGE[0] = W
    OP, R = (540, 520), 200
    send = {'search': (235, 1720, .16, 'start', 105, 1610, 205), 'location': (185, 1970, -.16, 'start', 105, 2070, 178), 'geo': (215, 2235, .15, 'start', 105, 2335, 150),
     'evidence': (330, 2465, -.12, 'start', 105, 2560, 122), 'places': (480, 2400, .08, 'middle', 482, 2494, 106), 'data': (615, 2610, -.06, 'middle', 495, 2702, 86),
     'saved': (765, 2450, .1, 'end', 975, 2548, 64), 'product': (885, 2235, -.12, 'end', 975, 2335, 38), 'auth': (900, 1980, .14, 'end', 975, 2078, 12),
     'testing': (890, 1725, -.14, 'end', 975, 1822, 345), 'marketing': (800, 1600, .14, 'end', 1000, 1498, 318)}
    kend = {'sources': (290, 2905, -.12, 'start', 60, 2990, 195), 'library': (320, 3110, .14, 'start', 60, 3200, 150), 'engine': (540, 3165, -.08, 'middle', 540, 3255, 90),
     'sealed': (770, 3110, .12, 'end', 1035, 3200, 35), 'access': (830, 2960, -.14, 'end', 1035, 3045, 5), 'controls': (760, 2810, .12, 'end', 1020, 2782, 325)}
    cfg = dict(type=S, operator=OP, R=R, rows=88, scout=(545, 1970), hr=92, kyron=(540, 2965), khr=54, gpt=(190, 1070), gr=62, gdots=[200, 160, 60, 20], u=.8, ask=.62, askdrop=1.0, answer=.95, split=True,
      agents=[(320, 1390, 'tetra'), (435, 1420, 'cube'), (550, 1430, 'octa'), (665, 1420, 'icosa'), (780, 1390, 'dodeca')], ar=35, fanout=[114, 102, 90, 78, 66],
      toScout=[3, 3, 3, 3, 3], toKyron=[0]*5, ghosts=[], send=send, kend=kend, wide=22, kwide=11, er=36, ker=25, curl=72, tn=5, leaves=False, quiet=True,
      ground=[210, 330], kground=[130, 220], cross=[('search', 'location', .2), ('location', 'geo', .2), ('product', 'auth', .25), ('auth', 'testing', .2), ('library', 'engine', .25), ('engine', 'sealed', .25)],
      sends=[((285, 1400), (-150, 1410), (-60, 3110), (482, 2968))],
      returns=[(((598, 2950), (1250, 2850), (1150, 700), (776, 520)), None), (((640, 1935), (820, 1880), (1062, 2010), (1067, 1690)), None)])
    scene(o, cfg)
    A = lambda *a, **k: o.append(PLEX.draw(*a, **k))
    A('THE HUMAN OPERATOR DECIDES', 540, 60, 28, TEAL, 'middle', .12)
    for i, (a, b) in enumerate([('Vision and strategy', 'Delegation'), ('Creative direction', 'Final verification'), ('Architecture', 'Accountability')]):
        A(a, 50, 132+i*44, 31, INK, 'start', 0); A(b, 1035, 132+i*44, 31, INK, 'end', 0)
    o.append(FR.draw('ChatGPT', 45, 1245, 62, INK, 'start', -.01)); A('Reasoning partner', 45, 1287, 28, GRAY, 'start', 0)
    o.append(FR.draw('Claude Code', 1020, 1180, 54, INK, 'end', -.01)); A('Execution layer', 1020, 1220, 28, GRAY, 'end', 0)
    o.append(FR.draw('ScoutHalo', 545, 2195, 84, INK, 'middle', -.02, halo=18)); A('PRIMARY VENTURE', 545, 2236, 27, TEAL, 'middle', .1)
    o.append(FR.draw('KYRON ONE', 540, 3092, 54, INK, 'middle', -.01, halo=14)); A('IN DEVELOPMENT', 540, 3126, 25, TEAL, 'middle', .08)
    A('In development', 482, 2566, 24, TEAL, 'middle', 0)
    write('operating-architecture-tall.svg', W, H, ''.join(o), TITLE, DESC)

METHOD = ('One line leaves an intended form, drawn in dashes, and divides among five geometric solids held inside one measured ring. The five lines meet again at two gauges, review and test, '
          'and end in a finished solid of the intended form. A dotted teal line returns from the gauges to the solids. A solid teal line returns from the finished form to the start.')
def method(tall=False):
    """The seven steps as one passage: a form is intended, divided, held together, checked and made."""
    o, back, mid, top = [], [], [], []
    W, H = (900, 2130) if tall else (2200, 960)
    m = (lambda a, b: (450+(b-450)*.86, 90+a*.89)) if tall else (lambda a, b: (a, b))
    rot90 = lambda *ps: [m(*p) for p in ps]
    first, ringc, rr, rev, tst, last = m(190, 450), m(880, 450), 350, m(1395, 450), m(1600, 450), m(1975, 450)
    if tall: rr = 300
    kinds = ['tetra', 'cube', 'octa', 'dodeca', 'icosa']; ys = [246, 348, 450, 552, 654]; xs = [905, 850, 905, 850, 905]
    pts = [m(x, y) for x, y in zip(xs, ys)]
    for r0 in (rr-26, rr*.62): back.append(f'<circle cx="{n(ringc[0])}" cy="{n(ringc[1])}" r="{n(r0)}" fill="none" stroke="{RULE}" stroke-width="1.2"/>')
    back.append(ring(ringc[0], ringc[1], rr, 180, GRAY))
    for i, (p, k) in enumerate(zip(pts, kinds)):
        a, y = xs[i], ys[i]; d = i-2
        for j in (-1, 0, 1):
            q = bez(*rot90((282, 450+d*5+j*1.5), (500, 450+d*8), (610, y+j*9), (a-46, y+j*7))); mid.append(line(smooth(q), INK, 1.6 if j == 0 else .8))
            q = bez(*rot90((a+46, y+j*7), (1140, y+j*9), (1160, 450+d*8), (1338, 450+d*6+j*1.5))); mid.append(line(smooth(q), INK, 1.6 if j == 0 else .8))
            if j == 0: mid += [arrow(q, .3, INK, 13)]
        mid.append(arrow(bez(*rot90((282, 450+d*5), (500, 450+d*8), (610, y), (a-46, y))), 1, INK, 15))
        top.append(solid(k, p[0], p[1], 46, i, w=1.8))
    # the intended form, and the finished one
    top += [solid('icosa', *first, 84, 3, INK, True, 2.2), solid('icosa', *last, 112, 3, w=2.3)]
    for r0, ds in ((112, '2 8'),): back.append(f'<circle cx="{n(first[0])}" cy="{n(first[1])}" r="{r0}" fill="none" stroke="{GRAY}" stroke-width="1.2" stroke-dasharray="{ds}"/>')
    back.append(ring(last[0], last[1], 146, 120, TEAL))
    for c, r0, t in ((rev, 50, 60), (tst, 50, 60)): top += [f'<circle cx="{n(c[0])}" cy="{n(c[1])}" r="{r0+14}" fill="{IVORY}"/>', ring(c[0], c[1], r0, t, TEAL)]
    # review: a hand-ruled reading of lines; test: a true angle
    top.append(line(''.join('M%s %sL%s %s' % (n(rev[0]-w0), n(rev[1]+dy), n(rev[0]+w0), n(rev[1]+dy)) for dy, w0 in ((-20, 24), (-10, 30), (0, 32), (10, 30), (20, 24))), INK, 1.2))
    top.append(solid('icosa', tst[0], tst[1], 30, 3, w=1.3))
    for a, b in ((1462, 1534), (1668, 1824)):
        for j in (-6, 0, 6): mid.append(line(smooth(bez(*rot90((a, 450+j), (a+20, 450+j), (b-20, 450+j), (b, 450+j)))), INK, 1.6 if j == 0 else .8))
        mid.append(arrow(bez(*rot90((a, 450), (a+20, 450), (b-20, 450), (b, 450))), 1, INK, 16))
    q = bez(*rot90((1575, 520), (1500, 860), (1050, 960), (968, 748)), 100); back += [line(smooth(q), TEAL, 2, '2 9'), arrow(q, 1, TEAL, 17)]
    q = bez(*rot90((1960, 292), (1840, -40), (330, -60), (196, 326)), 120)
    if tall: q = bez((last[0]-150, last[1]-20), (-70, 1500), (-70, 420), (first[0]-120, first[1]+14), 120)
    back += [line(smooth(q), TEAL, 2.3), line(smooth(q+normals(q)*7), TEAL, .8), arrow(q, 1, TEAL, 19), arrow(q, .5, TEAL, 16)]
    o += back+mid+top
    def L(num, name, x, y, an='middle'):
        z = 40 if tall else 36
        o.append(PLEX.draw(num, x, y, 26 if tall else 22, TEAL, an, .06)); o.append(FR.draw(name, x, y+z*1.12, z, INK, an, -.005, halo=10))
    if tall:
        L('1', 'Define', 640, first[1]-12, 'start'); L('2', 'Assign', 640, 455, 'start'); L('3', 'Hold the structure', 400, 1200, 'end')
        L('4', 'Run in', 270, 510, 'end'); o.append(FR.draw('parallel', 270, 598, 40, INK, 'end', -.005, halo=10))
        L('5', 'Review', 560, rev[1]-14, 'start'); L('6', 'Test', 560, tst[1]-14, 'start'); L('7', 'Ship and answer for it', 450, last[1]+195)
    else:
        L('1', 'Define', 190, 600); L('2', 'Assign', 400, 296); L('3', 'Hold the structure', 880, 848); L('4', 'Run in parallel', 880, 142)
        L('5', 'Review', 1395, 340); L('6', 'Test', 1600, 340); L('7', 'Ship and answer for it', 1975, 640)
    write('operating-method-tall.svg' if tall else 'operating-method.svg', W, H, ''.join(o), 'The method in seven steps', METHOD)

def faces():
    global PLEX, FR
    PLEX = Face(TTFont(sys.argv[2]), 'p')
    f = TTFont(os.path.join(ROOT, 'fonts', 'fraunces-normal.woff2')); ax = {a.axisTag: (300 if a.axisTag == 'wght' else a.maxValue if a.axisTag == 'opsz' else a.defaultValue) for a in f['fvar'].axes}
    FR = Face(instancer.instantiateVariableFont(f, ax), 'f')
if __name__ == '__main__':
    for draw in (wide, tall, lambda: wide(True), method, lambda: method(True)):
        BOXES.clear()
        faces(); SEEN.clear(); QUIET[0] = True; draw(); QUIET[0] = False; BOXES[:] = SEEN
        faces(); draw()
