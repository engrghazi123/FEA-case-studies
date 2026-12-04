# -*- coding: utf-8 -*-
# Case 13c (S15) copy: same model as Case 13 step 2; only change: Cowper-Symonds strain rate on the monopile steel (jobs() below).
"""
Case 13 (S10, STEP 2) - SHIP IMPACT on the IEA 15 MW monopile, LS-DYNA explicit.
Why: the length study (S10b, S10c) showed that the dent from a given energy depends strongly on how far the stiff parts
are from the impact (plain tube 4 D long: dent close to DNV-RP-C204 Eq. 3.6; 16 D long: up to 2 x deeper). A real
monopile has the seabed 3 D below and the tower flange 1.5 D above the waterline, so step 2 models the real structure.

STRUCTURE (IEA-15-240-RWT, monopile version; geometry files from Case 03, data/):
  - monopile above the seabed: D = 10 m, z = -30 m (seabed) to +15 m, 9 cans of 5 m, wall 55.3 mm (bottom) to
    41.1 mm (top), FULL 360-degree shell model (no symmetry), shells ELFORM 2, 5 points through the thickness,
    hourglass type 4; element size h = 0.172 sqrt(R t_min) (same rule as step 1), mesh rows aligned with the can joints;
  - steel: perfectly plastic, f_y by plate thickness (EN 10025-2: 335 MPa for 40 < t <= 63 mm), as in step 1;
  - seabed z = -30 m: bottom ring fully fixed (no soil, my pick; as in Case 03 step 4 and the OpenFAST monopile model);
  - z = +15 m: the top ring and the tower-base node form one rigid body (stiff flange / transition piece, my pick);
    transition piece mass 100 t on it;
  - tower z = 15 ... 144.4 m: 10 cans as ELASTIC beam elements (Hughes-Liu, circular tube, mean D and t of each can,
    rho = 7800 x 1.07 kg/m3, E = 200 GPa), 1 m long; rotor + nacelle 1017 t as a point mass at the top
    (rotational inertia of the rotor and nacelle not included, my pick);
  - no gravity, no water (no hydrodynamic added mass on the monopile), no soil (my picks; written in the report).
SHIP (DNV-OS-A101, 2026, Sec. 4 [4.3]: supply vessel 5000 t displacement, 2 m/s; added mass 10 % bow / 40 % sideways):
  - RIGID flat plate (the ship does not deform: all the energy goes into the monopile, conservative for the monopile),
    0.5 D high and 1.2 D wide, centred at the impact height, mass = ship mass incl. added mass, starting speed v0 in -x;
    only free to move in x (CON1 = 5: y and z fixed, CON2 = 7: no rotation);
  - contact plate - monopile: automatic surface to surface, friction 0.1 (as step 1), with the front part of the
    monopile around the impact height.
OUTPUT: glstat, matsum, rcforc (contact force), nodout (plate node, back node, front node at the impact height, tower
  base node, tower top node); d3plot 50 frames. DENT DEPTH = plate movement - movement of the back of the monopile.
Units: tonne, mm, s, N, MPa.   Usage: python monopile_impact_k.py  -> runs/<job>/<job>.k for the jobs in jobs().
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
TP = 20.0
M_RNA, M_TP = 1017.0, 100.0                  # tonne
Z_SEABED, Z_TOP_MP = -30000.0, 15000.0
# monopile cans (z bottom, z top, t mm) and tower cans (z bottom, z top, D bottom m, D top m, t mm), from Case 03 data/
MP_CANS = [(-30000, -25000, 55.341), (-25000, -20000, 53.449), (-20000, -15000, 51.509), (-15000, -10000, 49.527),
           (-10000, -5000, 47.517), (-5000, 0, 45.517), (0, 5000, 43.527), (5000, 10000, 42.242), (10000, 15000, 41.058)]
TW_CANS = [(15000, 28000, 10.0, 10.0, 39.496), (28000, 41000, 10.0, 9.926, 36.456), (41000, 54000, 9.926, 9.443, 33.779),
           (54000, 67000, 9.443, 8.833, 32.192), (67000, 80000, 8.833, 8.151, 30.708), (80000, 93000, 8.151, 7.39, 29.101),
           (93000, 106000, 7.39, 6.909, 27.213), (106000, 119000, 6.909, 6.748, 24.009),
           (119000, 132000, 6.748, 6.572, 20.826), (132000, 144386, 6.572, 6.5, 23.998)]


def fy_of(t):
    for tmax, f in ((16, 355.0), (40, 345.0), (63, 335.0), (80, 325.0), (100, 315.0), (150, 295.0)):
        if t <= tmax + 1e-9:
            return f
    raise ValueError('t > 150 mm')


CS_C, CS_P = 0.0, 0.0      # Cowper-Symonds constants; set per job in __main__ (0 = no strain-rate effect)


def jobs():
    """Case 13c (S15): the step 2 ship impacts again, with a strain-rate effect on the steel (Cowper-Symonds).
    Tuple: job, ship mass incl. added mass (t), speed (mm/s), impact height z (mm), B / D, end time (s), C (1/s), P.
    C = 40.4 1/s, P = 5: the classic mild-steel values; C = 3200 1/s, P = 5: often used for higher-strength steel
    (smaller effect). The end time is 1.5 s (the deepest dent was at 0.85-0.87 s in Case 13; after about 1.2 s the
    energy balance drifted, so the end is not used)."""
    return [
        ('IMP_BOW_11MJ_C40', 5000.0 * 1.1, 2000.0, 0.0, 0.5, 1.5, 40.4, 5.0),
        ('IMP_BOW_11MJ_C3200', 5000.0 * 1.1, 2000.0, 0.0, 0.5, 1.5, 3200.0, 5.0),
        ('IMP_BOW_25MJ_C3200', 5000.0 * 1.1, 3000.0, 0.0, 0.5, 1.5, 3200.0, 5.0),
    ]


def fmt(*v):
    return ', '.join(('%.6g' % x) if isinstance(x, float) else str(x) for x in v)


def dnv_dent(t, fy, bd, energy):
    """Dent depth (mm) that absorbs 'energy' (N mm) on the DNV-RP-C204 (2010) Eq. 3.6 curve (k = 1)."""
    rc = fy * t * t / 4.0 * math.sqrt(D / t)
    c1 = 22.0 + 1.2 * bd
    c2 = 1.925 / (3.5 + bd)
    return D * (energy * (c2 + 1.0) / (rc * c1 * D)) ** (1.0 / (c2 + 1.0))


def write_job(job, mship, v0, zi, bd, endtim, root):
    tmin = min(c[2] for c in MP_CANS)
    h0 = H_RULE * math.sqrt(R * tmin)
    nc = 2 * int(round(math.pi * R / h0))           # elements around the full circumference (even: exact back node)
    # z rows aligned with the can joints
    zs = [Z_SEABED]
    for zb, zt, t in MP_CANS:
        n = int(round((zt - zb) / h0))
        zs += [zb + (zt - zb) * i / float(n) for i in range(1, n + 1)]
    nrow = len(zs)
    B = bd * D
    nodes, elems = [], []
    for j, z in enumerate(zs):
        for k in range(nc):
            a = 2.0 * math.pi * k / nc
            nodes.append((j * nc + k + 1, R * math.cos(a), R * math.sin(a), z))
    tube_parts = {}                                  # (can index, contact?) -> part id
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
    front = jz * nc + 1                              # x = +R at the impact height
    back = jz * nc + nc // 2 + 1                     # x = -R (nc is even -> exact)
    # rigid plate (ship): x = xp, y in [-0.6 D, 0.6 D], z in [zi - B/2, zi + B/2]
    tz = min(c[2] for c in MP_CANS if c[0] <= zi < c[1] or c[1] == zi)   # thinner wall if the impact is at a joint
    xp = R + tz / 2.0 + GAP + TP / 2.0
    py = int(round(1.2 * D / 200.0))
    pz = max(2, int(round(B / 100.0)))
    for j in range(pz + 1):
        z = zi - 0.5 * B + B * j / pz
        for k in range(py + 1):
            nodes.append((ntube + j * (py + 1) + k + 1, xp, -0.6 * D + 1.2 * D * k / py, z))
    for j in range(pz):
        for k in range(py):
            n1 = ntube + j * (py + 1) + k + 1
            elems.append((etube + j * py + k + 1, 2, n1 + (py + 1), n1 + (py + 1) + 1, n1 + 1, n1))
    pnode = ntube + (pz // 2) * (py + 1) + py // 2 + 1   # plate node at y = 0, z = zi
    rho_plate = mship / (1.2 * D * B * TP)
    # tower beams (1 m elements), node 0 at z = 15 m on the axis
    nb0 = len(nodes) + 1
    bnodes = [(nb0, 0.0, 0.0, Z_TOP_MP)]
    beams = []
    bsec = []
    for ci, (zb, zt, d0, d1, t) in enumerate(TW_CANS):
        n = max(1, int(round((zt - zb) / 1000.0)))
        for i in range(1, n + 1):
            z = zb + (zt - zb) * i / float(n)
            bnodes.append((nb0 + len(bnodes), 0.0, 0.0, z))
            beams.append((len(beams) + 1, 300 + ci + 1, bnodes[-2][0], bnodes[-1][0]))
        bsec.append((300 + ci + 1, 0.5 * (d0 + d1) * 1000.0, t))
    ntop = bnodes[-1][0]
    nori = ntop + 1                                  # orientation node for the beams (off the axis)
    nodes += bnodes
    nodes.append((nori, 100000.0, 0.0, 0.0))
    energy = 0.5 * mship * v0 * v0
    fyi = fy_of(tz)
    hdt = endtim / 1000.0
    L_ = []
    A = L_.append
    A('*KEYWORD')
    A('*TITLE')
    A('%s  IEA 15 MW monopile (full shell, z -30..15 m) + tower beams, rigid ship plate %g t at %g m/s (%.2f MJ), impact z %g m, B/D %g'
      % (job, mship, v0 / 1000.0, energy / 1e9, zi / 1000.0, bd))
    A('$ shells: %d around, %d rows (h about %.1f mm); plate node %d, back node %d, front node %d, tower base %d, tower top %d'
      % (nc, nrow - 1, h0, pnode, back, front, nb0, ntop))
    A('$ wall at the impact height %.3f mm (D/t %.0f), f_y %g MPa; DNV-RP-C204 Eq. 3.6 dent for this energy: %.0f mm'
      % (tz, D / tz, fyi, dnv_dent(tz, fyi, bd, energy)))
    A('$ dent depth = |u_x plate| - |u_x back|. Contact force from rcforc (full model, no factor).')
    A('*CONTROL_TERMINATION')
    A(fmt(endtim))
    A('*CONTROL_TIMESTEP')
    A(fmt(0.0, 0.9))
    A('*CONTROL_ENERGY')
    A(fmt(2, 2, 2, 2))
    for kw in ('GLSTAT', 'MATSUM', 'RCFORC', 'NODOUT'):
        A('*DATABASE_' + kw)
        A(fmt(hdt, 3))
    A('*DATABASE_HISTORY_NODE')
    A(fmt(pnode, back, front, nb0, ntop))
    A('*DATABASE_BINARY_D3PLOT')
    A(fmt(endtim / 50.0))
    # monopile shell parts: one section per can
    A('*MAT_PIECEWISE_LINEAR_PLASTICITY')
    A(fmt(1, RHO, E, NU, fy_of(MP_CANS[-1][2]), 0.0))
    if CS_C > 0:
        A('$ S15: Cowper-Symonds strain rate: yield x (1 + (rate / C)^(1/P)), C = %g 1/s, P = %g, VP = 1 (viscoplastic)' % (CS_C, CS_P))
        A(fmt(CS_C, CS_P, 0, 0, 1.0))
    else:
        A(fmt(0.0, 0.0, 0, 0, 0.0))
    A('$ cards 3 and 4 (EPS, ES) empty: perfectly plastic with SIGY, ETAN = 0')
    A(fmt(0.0))
    A(fmt(0.0))
    fys = set(fy_of(c[2]) for c in MP_CANS)
    assert len(fys) == 1, 'cans need different yield stresses - add materials'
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
    # rigid ship plate
    A('*PART')
    A('rigid plate (ship); mass %g t' % mship)
    A(fmt(2, 50, 2, 0, 0))
    A('*SECTION_SHELL')
    A(fmt(50, 2, 0.833333, 2))
    A(fmt(TP, TP, TP, TP))
    A('*MAT_RIGID')
    A('2, %s, %g, %g' % (('%.4e' % rho_plate).replace('e-0', 'e-'), E, NU))   # density field max 10 characters
    A('$ CMO = 1: constraints in global axes; CON1 = 5: y and z fixed (x free); CON2 = 7: all rotations fixed')
    A(fmt(1.0, 5, 7))
    A(fmt(0.0))
    A('*INITIAL_VELOCITY_RIGID_BODY')
    A(fmt(2, -v0, 0.0, 0.0, 0.0, 0.0, 0.0))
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
    # masses
    A('*ELEMENT_MASS')
    A('$ rotor + nacelle at the tower top, transition piece at the tower base')
    A(fmt(900001, ntop, M_RNA))
    A(fmt(900002, nb0, M_TP))
    # flange rigid body: top ring of the monopile + tower base node
    A('*SET_NODE_LIST')
    A(fmt(10))
    lst = top_ring + [nb0]
    for i in range(0, len(lst), 8):
        A(fmt(*lst[i:i + 8]))
    A('*CONSTRAINED_NODAL_RIGID_BODY')
    A('$ stiff flange / transition piece at z = 15 m: top ring of the monopile + tower base node')
    A(fmt(1000, 0, 10))
    # seabed
    A('*SET_NODE_LIST')
    A(fmt(1))
    for i in range(0, len(bottom), 8):
        A(fmt(*bottom[i:i + 8]))
    A('$ seabed z = -30 m: fixed')
    A('*BOUNDARY_SPC_SET')
    A(fmt(1, 0, 1, 1, 1, 1, 1, 1))
    # contact
    A('*SET_PART_LIST')
    A(fmt(5))
    cps = sorted(p for p in tube_parts if p >= 200)
    for i in range(0, len(cps), 8):
        A(fmt(*cps[i:i + 8]))
    A('*CONTACT_AUTOMATIC_SURFACE_TO_SURFACE')
    A('$ SSID = part set 5 (monopile contact zone, SSTYP = 2), MSID = part 2 (plate, MSTYP = 3)')
    A(fmt(5, 2, 2, 3))
    A(fmt(FRIC, FRIC))
    A('$ card 3: defaults')
    A(fmt(1.0, 1.0))
    A('*NODE')
    for nid, x, y, z in nodes:
        A('%8d%16.6f%16.6f%16.6f' % (nid, x, y, z))
    A('*ELEMENT_SHELL')
    for e in elems:
        A('%8d%8d%8d%8d%8d%8d' % e)
    A('*ELEMENT_BEAM')
    for eid, pid, n1, n2 in beams:
        A('%8d%8d%8d%8d%8d' % (eid, pid, n1, n2, nori))
    A('*END')
    d = os.path.join(root, job)
    if not os.path.isdir(d):
        os.makedirs(d)
    with open(os.path.join(d, job + '.k'), 'w') as f:
        f.write('\n'.join(L_) + '\n')
    return dict(job=job, nc=nc, nrow=nrow - 1, n_sh=etube, n_beam=len(beams), h=h0, t_imp=tz, fy=fyi, energy=energy,
                dnv=dnv_dent(tz, fyi, bd, energy), end=endtim, mass_plate=mship)


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.join(here, 'runs')
    for j in jobs():
        CS_C, CS_P = j[6], j[7]
        r = write_job(j[0], j[1], j[2], j[3], j[4], j[5], root)
        print('%-14s %d shells (%d x %d, h %.1f mm) + %d beams; ship %g t, %.2f MJ; wall at impact %.3f mm, fy %g; DNV dent %.0f mm; end %g s'
              % (r['job'], r['n_sh'], r['nc'], r['nrow'], r['h'], r['n_beam'], r['mass_plate'], r['energy'] / 1e9,
                 r['t_imp'], r['fy'], r['dnv'], r['end']))
