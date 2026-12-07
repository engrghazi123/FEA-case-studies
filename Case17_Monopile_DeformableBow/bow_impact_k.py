# -*- coding: utf-8 -*-
"""
Case 17 (S18) - SHIP IMPACT on the IEA 15 MW monopile with a DEFORMABLE BOW ("shared energy"), LS-DYNA explicit.
Why: Case 13 step 2 used a RIGID ship (all the impact energy goes into the monopile; conservative for the monopile).
In a real collision the bow also crumples and takes part of the energy. DNV-RP-C204 calls this "shared-energy design".
This case asks: how much of the energy does the bow take, and how much smaller is the monopile dent?

MONOPILE: exactly the Case 13 step 2 model (monopile_impact_k.py): IEA-15-240-RWT monopile z = -30 ... +15 m, full shell
  model, S355 perfectly plastic, seabed fixed, stiff flange + tower beams + rotor/nacelle mass on top; no strain rate
  (Case 13c showed that strain rate makes the dent only 2-4 % smaller).
SHIP: supply vessel 5000 t + 10 % added mass (bow impact, DNV-OS-A101), 2 m/s (11 MJ) and 3 m/s (24.75 MJ), as Case 13.
BOW (simplified, my pick - not a real ship drawing):
  - plan view: a blunt wedge, flat stem 1.0 m wide, sides at 35 deg to the ship axis, 6 m long (back half-width 4.7 m);
  - height 5 m (= 0.5 D, as the Case 13 plate), centred at the impact height; 3 decks (bottom, middle, top);
  - steel plates only, no separate stiffeners: the stiffeners are "smeared" into the plate thickness, in two versions:
      SOFT  : side 12 mm, stem 15 mm, decks 10 mm
      STRONG: side 20 mm, stem 25 mm, decks 15 mm
  - ship steel NV-36 (my pick): f_y 355 MPa, f_u 490 MPa, uniform strain 15 %; true curve: linear to the true tensile
    strength, then Hollomon (as Case 12c); no fracture;
  - the back of the bow (6 m from the stem) is a RIGID bulkhead that carries the rest of the ship mass, only free to move
    along the ship axis (as the Case 13 plate);
  - RIGID version of the same wedge (all the bow rigid) as the reference: the difference to it is the effect of the
    bow crumpling;
  - contacts: bow - monopile (automatic surface to surface, friction 0.1) and the bow with itself (automatic single
    surface: the folds of the bow);
  - the narrow stem elements would set a small time step: mass scaling only where the time step is below 1.1e-5 s
    (DT2MS = -1.4e-5: target step 0.9 x 1.4e-5 = 1.26e-5 s, just below the monopile step of about 1.29e-5 s, so the monopile elements are not touched; the added mass is reported in glstat / d3hsp).
OUTPUT: glstat, matsum (internal energy of each part: monopile vs bow = the energy split), rcforc (contact force),
  nodout (monopile front + back node at the impact height, stem node, bulkhead node, tower base / top); d3plot 50 frames.
  DENT DEPTH = |u_x front| - |u_x back| of the monopile at the impact height. BOW CRUSH = |u_x bulkhead| - |u_x front|.
Units: tonne, mm, s, N, MPa.   Usage: python bow_impact_k.py  -> runs/<job>/<job>.k
"""
from __future__ import print_function
import os, math

E, NU, RHO = 210000.0, 0.3, 7.85e-9
E_TW, RHO_TW = 200000.0, 7.8e-9 * 1.07       # tower beams: IEA steel + 7 % outfitting
R = 5000.0
D = 2.0 * R
H_RULE = 0.172
FRIC = 0.1
GAP = 10.0
TP = 20.0                                    # rigid bulkhead plate thickness (contact / mass only), mm
M_RNA, M_TP = 1017.0, 100.0                  # tonne
Z_SEABED, Z_TOP_MP = -30000.0, 15000.0
MP_CANS = [(-30000, -25000, 55.341), (-25000, -20000, 53.449), (-20000, -15000, 51.509), (-15000, -10000, 49.527),
           (-10000, -5000, 47.517), (-5000, 0, 45.517), (0, 5000, 43.527), (5000, 10000, 42.242), (10000, 15000, 41.058)]
TW_CANS = [(15000, 28000, 10.0, 10.0, 39.496), (28000, 41000, 10.0, 9.926, 36.456), (41000, 54000, 9.926, 9.443, 33.779),
           (54000, 67000, 9.443, 8.833, 32.192), (67000, 80000, 8.833, 8.151, 30.708), (80000, 93000, 8.151, 7.39, 29.101),
           (93000, 106000, 7.39, 6.909, 27.213), (106000, 119000, 6.909, 6.748, 24.009),
           (119000, 132000, 6.748, 6.572, 20.826), (132000, 144386, 6.572, 6.5, 23.998)]
# bow (my picks)
BOW_L, BOW_H, STEM_W, BOW_ANGLE = 6000.0, 5000.0, 1000.0, 35.0
NS, NZ, NY = 40, 34, 24                      # elements: along the side, over the height, across stem / decks / bulkhead
BOW_T = {'SOFT': dict(side=12.0, stem=15.0, deck=10.0), 'STRONG': dict(side=20.0, stem=25.0, deck=15.0)}
SHIP_FY, SHIP_FU, SHIP_EU = 355.0, 490.0, 0.15
DT2MS = -1.4e-5


def fy_of(t):
    for tmax, f in ((16, 355.0), (40, 345.0), (63, 335.0), (80, 325.0), (100, 315.0), (150, 295.0)):
        if t <= tmax + 1e-9:
            return f
    raise ValueError('t > 150 mm')


def jobs():
    """Tuple: job, bow ('RIGID', 'SOFT', 'STRONG'), ship mass incl. added mass (t), speed (mm/s), impact z (mm), end (s)."""
    m = 5000.0 * 1.1
    return [('BOW_RIGID_11MJ', 'RIGID', m, 2000.0, 0.0, 1.5),
            ('BOW_SOFT_11MJ', 'SOFT', m, 2000.0, 0.0, 1.5),
            ('BOW_STRONG_11MJ', 'STRONG', m, 2000.0, 0.0, 1.5),
            ('BOW_SOFT_25MJ', 'SOFT', m, 3000.0, 0.0, 2.0),
            ('BOW_STRONG_25MJ', 'STRONG', m, 3000.0, 0.0, 2.0)]


def fmt(*v):
    """Comma-separated card; every number at most 10 characters (LS-DYNA limit for one item)."""
    out = []
    for x in v:
        if isinstance(x, float):
            s = '%.6g' % x
            p = 5
            while len(s) > 10 and p > 0:
                s = '%.*e' % (p, x)
                s = s.replace('e-0', 'e-').replace('e+0', 'e+')
                p -= 1
            out.append(s)
        else:
            out.append(str(x))
    return ', '.join(out)


def dnv_dent(t, fy, bd, energy):
    """Dent depth (mm) that absorbs 'energy' (N mm) on the DNV-RP-C204 (2010) Eq. 3.6 curve (k = 1)."""
    rc = fy * t * t / 4.0 * math.sqrt(D / t)
    c1 = 22.0 + 1.2 * bd
    c2 = 1.925 / (3.5 + bd)
    return D * (energy * (c2 + 1.0) / (rc * c1 * D)) ** (1.0 / (c2 + 1.0))


def ship_curve():
    """True stress - plastic strain of the bow steel: linear to the true tensile strength, then Hollomon (Case 12c)."""
    st = SHIP_FU * (1.0 + SHIP_EU)
    ep = math.log(1.0 + SHIP_EU) - st / E
    n = math.log(1.0 + SHIP_EU)
    eps = [0.0, ep, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0]
    sig = [SHIP_FY, st] + [st * (v / ep) ** n for v in eps[2:]]
    return eps, sig


def write_job(job, bow, mship, v0, zi, endtim, root):
    tmin = min(c[2] for c in MP_CANS)
    h0 = H_RULE * math.sqrt(R * tmin)
    nc = 2 * int(round(math.pi * R / h0))
    zs = [Z_SEABED]
    for zb, zt, t in MP_CANS:
        n = int(round((zt - zb) / h0))
        zs += [zb + (zt - zb) * i / float(n) for i in range(1, n + 1)]
    nrow = len(zs)
    B = BOW_H
    nodes, elems = [], []
    for j, z in enumerate(zs):
        for k in range(nc):
            a = 2.0 * math.pi * k / nc
            nodes.append((j * nc + k + 1, R * math.cos(a), R * math.sin(a), z))
    tube_parts = {}
    for j in range(nrow - 1):
        zm = 0.5 * (zs[j] + zs[j + 1])
        ci = max(i for i, c in enumerate(MP_CANS) if zm >= c[0])
        for k in range(nc):
            am = 2.0 * math.pi * (k + 0.5) / nc
            con = abs(zm - zi) <= 0.5 * B + 0.5 * D and math.cos(am) >= -0.2
            pid = (200 if con else 100) + ci + 1
            tube_parts[pid] = ci
            n1 = j * nc + k + 1
            n2 = j * nc + (k + 1) % nc + 1
            elems.append((j * nc + k + 1, pid, n1, n2, n2 + nc, n1 + nc))
    ntube = len(nodes)
    etube = len(elems)
    bottom = list(range(1, nc + 1))
    top_ring = list(range((nrow - 1) * nc + 1, nrow * nc + 1))
    jz = min(range(nrow), key=lambda j: abs(zs[j] - zi))
    front = jz * nc + 1
    back = jz * nc + nc // 2 + 1
    tz = min(c[2] for c in MP_CANS if c[0] <= zi < c[1] or c[1] == zi)

    # ---------------- bow: shared nodes through a coordinate key
    th = BOW_T.get(bow, dict(side=TP, stem=TP, deck=TP))
    x_tip = R + tz / 2.0 + GAP + th['stem'] / 2.0
    tana = math.tan(math.radians(BOW_ANGLE))
    key2id = {}

    def node(x, y, z):
        k = (round(x, 2), round(y, 2), round(z, 2))
        if k not in key2id:
            key2id[k] = len(nodes) + 1
            nodes.append((key2id[k], x, y, z))
        return key2id[k]

    def hw(i):
        return 0.5 * STEM_W + BOW_L * i / NS * tana

    def xs(i):
        return x_tip + BOW_L * i / NS

    zb_ = [zi - 0.5 * BOW_H + BOW_H * j / NZ for j in range(NZ + 1)]
    deck_j = [0, NZ // 2, NZ]
    eid = [etube]
    bow_el = {}

    def el(pid, n1, n2, n3, n4):
        eid[0] += 1
        elems.append((eid[0], pid, n1, n2, n3, n4))
        bow_el.setdefault(pid, []).append(eid[0])
    P_SIDE, P_STEM, P_DECK, P_BULK = (2, 2, 2, 2) if bow == 'RIGID' else (401, 402, 403, 2)
    for sgn in (-1.0, 1.0):                                          # side shells
        for i in range(NS):
            for j in range(NZ):
                el(P_SIDE, node(xs(i), sgn * hw(i), zb_[j]), node(xs(i + 1), sgn * hw(i + 1), zb_[j]),
                   node(xs(i + 1), sgn * hw(i + 1), zb_[j + 1]), node(xs(i), sgn * hw(i), zb_[j + 1]))
    ys = lambda i, k: -hw(i) + 2.0 * hw(i) * k / NY
    for k in range(NY):                                              # stem (flat front)
        for j in range(NZ):
            el(P_STEM, node(x_tip, ys(0, k), zb_[j]), node(x_tip, ys(0, k + 1), zb_[j]),
               node(x_tip, ys(0, k + 1), zb_[j + 1]), node(x_tip, ys(0, k), zb_[j + 1]))
    for j in deck_j:                                                 # decks
        for i in range(NS):
            for k in range(NY):
                el(P_DECK, node(xs(i), ys(i, k), zb_[j]), node(xs(i + 1), ys(i + 1, k), zb_[j]),
                   node(xs(i + 1), ys(i + 1, k + 1), zb_[j]), node(xs(i), ys(i, k + 1), zb_[j]))
    bulk_nodes = set()
    for k in range(NY):                                              # rigid bulkhead at the back (rest of the ship)
        for j in range(NZ):
            q = [node(xs(NS), ys(NS, k), zb_[j]), node(xs(NS), ys(NS, k + 1), zb_[j]),
                 node(xs(NS), ys(NS, k + 1), zb_[j + 1]), node(xs(NS), ys(NS, k), zb_[j + 1])]
            el(P_BULK, *q)
            bulk_nodes.update(q)
    stem_node = node(x_tip, 0.0, zi)
    bulk_node = node(xs(NS), 0.0, zi)
    bow_nodes = sorted(set(v for k_, v in key2id.items()))
    free_bow_nodes = [n for n in bow_nodes if n not in bulk_nodes]
    # bow mass (deformable parts, from the element areas) and the rigid part, so that the total = ship mass
    xyz = dict((n[0], n[1:]) for n in nodes)

    def quad_area(e):
        p = [xyz[v] for v in e[2:6]]
        d1 = [p[2][i] - p[0][i] for i in range(3)]
        d2 = [p[3][i] - p[1][i] for i in range(3)]
        c = (d1[1] * d2[2] - d1[2] * d2[1], d1[2] * d2[0] - d1[0] * d2[2], d1[0] * d2[1] - d1[1] * d2[0])
        return 0.5 * math.sqrt(c[0] ** 2 + c[1] ** 2 + c[2] ** 2)
    area = dict((pid, sum(quad_area(e) for e in elems[etube:] if e[1] == pid)) for pid in bow_el)
    if bow == 'RIGID':
        rho_rigid = mship / (area[2] * TP)
        m_bow = 0.0
    else:
        m_bow = RHO * (area[401] * th['side'] + area[402] * th['stem'] + area[403] * th['deck'])
        rho_rigid = (mship - m_bow) / (area[2] * TP)

    # ---------------- tower beams
    nb0 = len(nodes) + 1
    bnodes = [(nb0, 0.0, 0.0, Z_TOP_MP)]
    beams, bsec = [], []
    for ci, (zb, zt, d0, d1, t) in enumerate(TW_CANS):
        n = max(1, int(round((zt - zb) / 1000.0)))
        for i in range(1, n + 1):
            z = zb + (zt - zb) * i / float(n)
            bnodes.append((nb0 + len(bnodes), 0.0, 0.0, z))
            beams.append((len(beams) + 1, 300 + ci + 1, bnodes[-2][0], bnodes[-1][0]))
        bsec.append((300 + ci + 1, 0.5 * (d0 + d1) * 1000.0, t))
    ntop = bnodes[-1][0]
    nori = ntop + 1
    nodes += bnodes
    nodes.append((nori, 100000.0, 0.0, 0.0))
    energy = 0.5 * mship * v0 * v0
    fyi = fy_of(tz)
    hdt = endtim / 1000.0
    L_ = []
    A = L_.append
    A('*KEYWORD')
    A('*TITLE')
    A('%s  IEA 15 MW monopile + %s bow, ship %g t at %g m/s (%.2f MJ), impact z %g m'
      % (job, bow, mship, v0 / 1000.0, energy / 1e9, zi / 1000.0))
    A('$ monopile shells: %d around, %d rows (h about %.1f mm); bow shells: %d; back node %d, front node %d, stem node %d,'
      ' bulkhead node %d, tower base %d, tower top %d' % (nc, nrow - 1, h0, eid[0] - etube, back, front, stem_node,
                                                         bulk_node, nb0, ntop))
    A('$ bow mass (deformable) %.1f t, rigid part %.1f t; wall at impact %.3f mm, f_y %g; DNV Eq. 3.6 dent (B/D 0.5, all'
      ' energy in the monopile): %.0f mm' % (m_bow, mship - m_bow, tz, fyi, dnv_dent(tz, fyi, 0.5, energy)))
    A('*CONTROL_TERMINATION')
    A(fmt(endtim))
    A('*CONTROL_TIMESTEP')
    A('$ DT2MS < 0: mass scaling only for elements with a time step below |DT2MS| (the narrow stem elements)')
    A(fmt(0.0, 0.9, 0, 0.0, DT2MS if bow != 'RIGID' else 0.0))
    A('*CONTROL_ENERGY')
    A(fmt(2, 2, 2, 2))
    for kw in ('GLSTAT', 'MATSUM', 'RCFORC', 'NODOUT'):
        A('*DATABASE_' + kw)
        A(fmt(hdt, 3))
    A('*DATABASE_HISTORY_NODE')
    A(fmt(stem_node, back, front, bulk_node, nb0, ntop))
    A('*DATABASE_BINARY_D3PLOT')
    A(fmt(endtim / 50.0))
    # monopile
    A('*MAT_PIECEWISE_LINEAR_PLASTICITY')
    A(fmt(1, RHO, E, NU, fy_of(MP_CANS[-1][2]), 0.0))
    A(fmt(0.0, 0.0, 0, 0, 0.0))
    A('$ cards 3 and 4 (EPS, ES) empty: perfectly plastic with SIGY, ETAN = 0')
    A(fmt(0.0))
    A(fmt(0.0))
    assert len(set(fy_of(c[2]) for c in MP_CANS)) == 1
    A('*HOURGLASS')
    A(fmt(1, 4, 0.05))
    for ci, (zb, zt, t) in enumerate(MP_CANS):
        A('*SECTION_SHELL')
        A(fmt(ci + 1, 2, 0.833333, 5))
        A(fmt(t, t, t, t))
    for pid in sorted(tube_parts):
        ci = tube_parts[pid]
        A('*PART')
        A('monopile can %d (z %g..%g m; t %.3f mm)%s' % (ci + 1, MP_CANS[ci][0] / 1000.0, MP_CANS[ci][1] / 1000.0,
                                                         MP_CANS[ci][2], '; contact zone' if pid >= 200 else ''))
        A(fmt(pid, ci + 1, 1, 0, 1))
    # bow
    if bow != 'RIGID':
        eps, sig = ship_curve()
        A('*MAT_PIECEWISE_LINEAR_PLASTICITY')
        A('$ bow steel NV-36 (my pick): f_y %g, f_u %g MPa, uniform strain %g; true curve linear to the true UTS, then'
          ' Hollomon' % (SHIP_FY, SHIP_FU, SHIP_EU))
        A(fmt(4, RHO, E, NU, SHIP_FY, 0.0))
        A(fmt(0.0, 0.0, 0, 0, 0.0))
        A(fmt(*eps))
        A(fmt(*sig))
        for pid, nm, sid in ((401, 'side', 41), (402, 'stem', 42), (403, 'deck', 43)):
            A('*SECTION_SHELL')
            A(fmt(sid, 2, 0.833333, 5))
            A(fmt(th[nm], th[nm], th[nm], th[nm]))
            A('*PART')
            A('bow %s (%s, t %g mm)' % (nm, bow, th[nm]))
            A(fmt(pid, sid, 4, 0, 1))
    A('*PART')
    A('%s; mass %.1f t (rest of the ship)' % ('rigid bow (all of it)' if bow == 'RIGID' else 'rigid bulkhead at the back of the bow', mship - m_bow))
    A(fmt(2, 50, 2, 0, 0))
    A('*SECTION_SHELL')
    A(fmt(50, 2, 0.833333, 2))
    A(fmt(TP, TP, TP, TP))
    A('*MAT_RIGID')
    A('2, %s, %g, %g' % (('%.4e' % rho_rigid).replace('e-0', 'e-'), E, NU))
    A('$ CMO = 1: constraints in global axes; CON1 = 5: y and z fixed (x free); CON2 = 7: all rotations fixed')
    A(fmt(1.0, 5, 7))
    A(fmt(0.0))
    A('*INITIAL_VELOCITY_RIGID_BODY')
    A(fmt(2, -v0, 0.0, 0.0, 0.0, 0.0, 0.0))
    if bow != 'RIGID':
        A('*SET_NODE_LIST')
        A(fmt(20))
        for i in range(0, len(free_bow_nodes), 8):
            A(fmt(*free_bow_nodes[i:i + 8]))
        A('*INITIAL_VELOCITY')
        A('$ the deformable bow moves with the ship at the start')
        A(fmt(20, 0, 0))
        A(fmt(-v0, 0.0, 0.0, 0.0, 0.0, 0.0))
    # tower beams
    A('*MAT_ELASTIC')
    A(fmt(3, RHO_TW, E_TW, NU))
    for pid, dm, t in bsec:
        A('*SECTION_BEAM')
        A('$ Hughes-Liu, circular tube (CST = 1): outer / inner diameter')
        A(fmt(pid, 1, 0.833333, 2, 1))
        A(fmt(dm, dm, dm - 2.0 * t, dm - 2.0 * t))
        A('*PART')
        A('tower can %d (beam; D %.0f mm; t %.3f mm)' % (pid - 300, dm, t))
        A(fmt(pid, pid, 3))
    A('*ELEMENT_MASS')
    A('$ rotor + nacelle at the tower top, transition piece at the tower base')
    A(fmt(900001, ntop, M_RNA))
    A(fmt(900002, nb0, M_TP))
    A('*SET_NODE_LIST')
    A(fmt(10))
    lst = top_ring + [nb0]
    for i in range(0, len(lst), 8):
        A(fmt(*lst[i:i + 8]))
    A('*CONSTRAINED_NODAL_RIGID_BODY')
    A('$ stiff flange / transition piece at z = 15 m: top ring of the monopile + tower base node')
    A(fmt(1000, 0, 10))
    A('*SET_NODE_LIST')
    A(fmt(1))
    for i in range(0, len(bottom), 8):
        A(fmt(*bottom[i:i + 8]))
    A('$ seabed z = -30 m: fixed')
    A('*BOUNDARY_SPC_SET')
    A(fmt(1, 0, 1, 1, 1, 1, 1, 1))
    # contacts
    A('*SET_PART_LIST')
    A(fmt(5))
    cps = sorted(p for p in tube_parts if p >= 200)
    for i in range(0, len(cps), 8):
        A(fmt(*cps[i:i + 8]))
    A('*SET_PART_LIST')
    A(fmt(6))
    A(fmt(2) if bow == 'RIGID' else fmt(401, 402, 403, 2))
    A('*CONTACT_AUTOMATIC_SURFACE_TO_SURFACE_ID')
    A(fmt(1, 'monopile-bow'))
    A('$ SSID = part set 5 (monopile contact zone), MSID = part set 6 (bow)')
    A(fmt(5, 6, 2, 2))
    A(fmt(FRIC, FRIC))
    A(fmt(1.0, 1.0))
    if bow != 'RIGID':
        A('*SET_PART_LIST')
        A(fmt(7))
        A(fmt(401, 402, 403))
        A('*CONTACT_AUTOMATIC_SINGLE_SURFACE_ID')
        A(fmt(2, 'bow self contact (folds)'))
        A(fmt(7, 0, 2, 0))
        A(fmt(FRIC, FRIC))
        A(fmt(1.0, 1.0))
    A('*NODE')
    for nid, x, y, z in nodes:
        A('%8d%16.6f%16.6f%16.6f' % (nid, x, y, z))
    A('*ELEMENT_SHELL')
    for e in elems:
        A('%8d%8d%8d%8d%8d%8d' % e)
    A('*ELEMENT_BEAM')
    for eid_, pid, n1, n2 in beams:
        A('%8d%8d%8d%8d%8d' % (eid_, pid, n1, n2, nori))
    A('*END')
    d = os.path.join(root, job)
    if not os.path.isdir(d):
        os.makedirs(d)
    with open(os.path.join(d, job + '.k'), 'w') as f:
        f.write('\n'.join(L_) + '\n')
    return dict(job=job, nc=nc, nrow=nrow - 1, n_sh=etube, n_bow=eid[0] - etube, n_beam=len(beams), h=h0, t_imp=tz,
                fy=fyi, energy=energy, dnv=dnv_dent(tz, fyi, 0.5, energy), end=endtim, m_bow=m_bow,
                nodes=dict((n[0], n[1:]) for n in nodes), elems=elems)


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.join(here, 'runs')
    for j in jobs():
        r = write_job(j[0], j[1], j[2], j[3], j[4], j[5], root)
        print('%-16s monopile %d shells, bow %d shells (deformable bow mass %.1f t), %d beams; %.2f MJ; DNV dent (all'
              ' energy in the monopile) %.0f mm; end %g s' % (r['job'], r['n_sh'], r['n_bow'], r['m_bow'], r['n_beam'],
                                                               r['energy'] / 1e9, r['dnv'], r['end']))
