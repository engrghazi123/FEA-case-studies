# -*- coding: utf-8 -*-
"""
Case 18 (S19) - DROPPED OBJECT on a horizontal steel tube (a brace or a deck leg), LS-DYNA explicit.
Why: objects dropped from a crane (containers, pipes) are a design case for offshore structures. The dent in the tube is
checked against the same design curve for local denting of tubes as in Case 13, DNV-RP-C204 (October 2010) Eq. (3.6):
    R / R_c = c1 (w_d / D)^c2,  R_c = f_y t^2 / 4 sqrt(D / t),  c1 = 22 + 1.2 B/D,  c2 = 1.925 / (3.5 + B/D)
and the energy is the area under this curve. Case 13 checked it for very large, thin tubes (D = 10 m, D/t 80-240) hit
by a flat plate; this case checks a brace-size tube (D = 1 m, D/t 40 and 80) hit by two object shapes:
  - BOX : the flat bottom of a container, contact width B = 1.0 D along the tube (B/D = 1);
  - PIPE: a pipe of 0.5 m diameter falling ACROSS the tube (a line contact: B/D = 0 in the formula, my reading).
MODEL (same method as Case 13 step 1):
  - tube D = 1000 mm (mid-surface R = 500 mm), t = 25 mm (D/t 40) or 12.5 mm (D/t 80), S355 with f_y by thickness
    (EN 10025-2), perfectly plastic (as Case 13), no strain rate;
  - length L = 4 D, both ends fully fixed (local denting, as Case 13 step 1); one check with L = 12 D (a brace length:
    the tube also bends as a beam);
  - QUARTER MODEL: symmetry planes y = 0 and z = L/2; forces x 4 = whole tube; object mass / 4 in the model;
  - shells ELFORM 2, 5 points through the thickness, hourglass type 4, h = 0.172 sqrt(R t) (as Case 13);
  - object: RIGID, with its mass and the impact speed sqrt(2 E / m); only free to move towards the tube (as Case 13);
    gravity is not modelled (it adds less than 1 % of the energy during the short impact, my estimate);
  - contact object - tube: automatic surface to surface, friction 0.1.
  - Objects (my picks): container 10 t (BOX), pipe 5 t (PIPE); impact energies 0.1 / 0.25 / 0.5 MJ for D/t 40 and
    0.05 / 0.1 / 0.2 MJ for D/t 80 (drop heights 1 to 10 m).
OUTPUT: glstat, matsum, rcforc (x 4), nodout (object node, tube back node, tube front node); d3plot 25 frames.
  DENT DEPTH = |u_x object| - |u_x back of the tube| (largest value), compared with the DNV dent for the same energy.
Units: tonne, mm, s, N, MPa.   Usage: python dropped_object_k.py  -> runs/<job>/<job>.k
"""
from __future__ import print_function
import os, math

E, NU, RHO = 210000.0, 0.3, 7.85e-9
D = 1000.0
R = 0.5 * D
H_RULE = 0.172
FRIC = 0.1
GAP = 5.0
TP = 10.0                  # rigid object shell thickness (contact only), mm
R_PIPE = 250.0             # falling pipe radius, mm


def fy_of(t):
    for tmax, f in ((16, 355.0), (40, 345.0), (63, 335.0), (80, 325.0), (100, 315.0), (150, 295.0)):
        if t <= tmax + 1e-9:
            return f
    raise ValueError('t > 150 mm')


def dnv_dent(t, fy, bd, energy):
    """Dent depth (mm) that absorbs 'energy' (N mm) on the DNV-RP-C204 (2010) Eq. 3.6 curve (k = 1)."""
    rc = fy * t * t / 4.0 * math.sqrt(D / t)
    c1 = 22.0 + 1.2 * bd
    c2 = 1.925 / (3.5 + bd)
    return D * (energy * (c2 + 1.0) / (rc * c1 * D)) ** (1.0 / (c2 + 1.0))


OBJ = {'BOX': dict(mass=10.0, bd=1.0), 'PIPE': dict(mass=5.0, bd=0.0)}


def jobs():
    """Tuple: job, D/t, object, energy (MJ), L / D."""
    out = []
    for dt, energies in ((40, (0.1, 0.25, 0.5)), (80, (0.05, 0.1, 0.2))):
        for obj in ('BOX', 'PIPE'):
            for en in energies:
                out.append(('DO_DT%d_%s_%sMJ' % (dt, obj, ('%g' % en).replace('.', 'p')), dt, obj, en, 4.0))
    out.append(('DO_DT40_PIPE_0p25MJ_L12', 40, 'PIPE', 0.25, 12.0))
    out.append(('DO_DT80_PIPE_0p1MJ_L12', 80, 'PIPE', 0.1, 12.0))
    return out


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


def write_job(job, dt, obj, energy_mj, l_over_d, root):
    L = l_over_d * D
    t = D / dt
    fy = fy_of(t)
    h = H_RULE * math.sqrt(R * t)
    m = OBJ[obj]['mass']
    bd = OBJ[obj]['bd']
    energy = energy_mj * 1e9
    v0 = math.sqrt(2.0 * energy / m)
    w_dnv = dnv_dent(t, fy, bd, energy)
    endtim = max(0.05, 10.0 * w_dnv / v0)   # the object stops after about 2 w / v; large margin (the FE dent can be deeper)
    nc = int(round(math.pi * R / h))
    nz = int(round(0.5 * L / h))
    ncn = nc + 1
    nodes = []
    for j in range(nz + 1):
        z = 0.5 * L * j / nz
        for k in range(ncn):
            a = math.pi * k / nc
            y = 0.0 if k in (0, nc) else R * math.sin(a)
            nodes.append((j * ncn + k + 1, R * math.cos(a), y, z))
    zc = 0.5 * L - (0.5 * max(bd * D, 2 * R_PIPE) + 0.5 * D)
    elems = []
    for j in range(nz):
        for k in range(nc):
            n1 = j * ncn + k + 1
            zm = 0.5 * L * (j + 0.5) / nz
            am = math.pi * (k + 0.5) / nc
            pid = 1 if (zm >= zc and am <= 0.5 * math.pi + 0.2) else 3
            elems.append((j * nc + k + 1, pid, n1, n1 + 1, n1 + 1 + ncn, n1 + ncn))
    ntube, etube = len(nodes), len(elems)
    back = nz * ncn + nc + 1
    front = nz * ncn + 1
    bottom = list(range(1, ncn + 1))
    top = list(range(nz * ncn + 1, (nz + 1) * ncn + 1))
    sym_y = [j * ncn + 1 for j in range(nz + 1)] + [j * ncn + ncn for j in range(nz + 1)]
    # rigid object (quarter: y >= 0, z <= L/2)
    py = 30
    if obj == 'BOX':
        xp = R + t / 2.0 + GAP + TP / 2.0
        pz = 25
        for j in range(pz + 1):
            z = 0.5 * L - 0.5 * D * bd + 0.5 * D * bd * j / pz
            for k in range(py + 1):
                nodes.append((ntube + j * (py + 1) + k + 1, xp, 0.6 * D * k / py, z))
        onode = ntube + pz * (py + 1) + 1
        area = 0.5 * bd * D * 0.6 * D
    else:
        xc = R + t / 2.0 + GAP + TP / 2.0 + R_PIPE     # pipe axis (along y) at x = xc, z = L/2
        pz = 24                                         # around a quarter of the pipe: angle 180 .. 270 deg
        for j in range(pz + 1):
            ph = math.pi + 0.5 * math.pi * j / pz
            x, z = xc + R_PIPE * math.cos(ph), 0.5 * L + R_PIPE * math.sin(ph)
            for k in range(py + 1):
                nodes.append((ntube + j * (py + 1) + k + 1, x, 0.6 * D * k / py, z))
        onode = ntube + 1                               # pipe line closest to the tube, y = 0, z = L/2
        area = 0.5 * math.pi * R_PIPE * 0.6 * D
    for j in range(pz):
        for k in range(py):
            n1 = ntube + j * (py + 1) + k + 1
            elems.append((etube + j * py + k + 1, 2, n1, n1 + 1, n1 + 1 + (py + 1), n1 + (py + 1)))
    rho_obj = 0.25 * m / (area * TP)
    hdt = endtim / 1000.0
    L_ = []
    A = L_.append
    A('*KEYWORD')
    A('*TITLE')
    A('%s  QUARTER model, tube D %g, D/t %d (t %.2f, fy %g), L %g mm; rigid %s %g t at %.2f m/s (%.3f MJ)'
      % (job, D, dt, t, fy, L, obj, m, v0 / 1000.0, energy_mj))
    A('$ object node %d, back node %d, front node %d; whole-tube force = 4 x rcforc; DNV Eq. 3.6 dent (B/D %g): %.0f mm'
      % (onode, back, front, bd, w_dnv))
    A('$ equivalent drop height %.2f m (no gravity in the model)' % (v0 * v0 / 2.0 / 9810.0 / 1000.0))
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
    A(fmt(onode, back, front))
    A('*DATABASE_BINARY_D3PLOT')
    A(fmt(endtim / 25.0))
    for pid, title in ((1, 'tube near the object (contact part)'), (3, 'tube, rest')):
        A('*PART')
        A(title)
        A(fmt(pid, 1, 1, 0, 1))
    A('*SECTION_SHELL')
    A(fmt(1, 2, 0.833333, 5))
    A(fmt(t, t, t, t))
    A('*HOURGLASS')
    A(fmt(1, 4, 0.05))
    A('*MAT_PIECEWISE_LINEAR_PLASTICITY')
    A(fmt(1, RHO, E, NU, fy, 0.0))
    A(fmt(0.0, 0.0, 0, 0, 0.0))
    A('$ cards 3 and 4 (EPS, ES) empty: perfectly plastic with SIGY, ETAN = 0')
    A(fmt(0.0))
    A(fmt(0.0))
    A('*PART')
    A('rigid object (%s), quarter mass %.3f t' % (obj, 0.25 * m))
    A(fmt(2, 2, 2, 0, 0))
    A('*SECTION_SHELL')
    A(fmt(2, 2, 0.833333, 2))
    A(fmt(TP, TP, TP, TP))
    A('*MAT_RIGID')
    A('2, %s, %g, %g' % (('%.4e' % rho_obj).replace('e-0', 'e-'), E, NU))
    A('$ CMO = 1: constraints in global axes; CON1 = 5: y and z fixed (x free); CON2 = 7: all rotations fixed')
    A(fmt(1.0, 5, 7))
    A(fmt(0.0))
    A('*INITIAL_VELOCITY_RIGID_BODY')
    A(fmt(2, -v0, 0.0, 0.0, 0.0, 0.0, 0.0))
    A('*CONTACT_AUTOMATIC_SURFACE_TO_SURFACE')
    A('$ SSID = part 1 (tube near the object), MSID = part 2 (object), SSTYP = 3, MSTYP = 3 (part ids)')
    A(fmt(1, 2, 3, 3))
    A(fmt(FRIC, FRIC))
    A(fmt(1.0, 1.0))
    for sid, lst in ((1, bottom), (2, top), (3, sym_y)):
        A('*SET_NODE_LIST')
        A(fmt(sid))
        for i in range(0, len(lst), 8):
            A(fmt(*lst[i:i + 8]))
    A('$ end z = 0: fixed')
    A('*BOUNDARY_SPC_SET')
    A(fmt(1, 0, 1, 1, 1, 1, 1, 1))
    A('$ symmetry plane z = L/2: u_z, rot_x, rot_y = 0')
    A('*BOUNDARY_SPC_SET')
    A(fmt(2, 0, 0, 0, 1, 1, 1, 0))
    A('$ symmetry plane y = 0: u_y, rot_x, rot_z = 0')
    A('*BOUNDARY_SPC_SET')
    A(fmt(3, 0, 0, 1, 0, 1, 0, 1))
    A('*NODE')
    for nid, x, y, z in nodes:
        A('%8d%16.6f%16.6f%16.6f' % (nid, x, y, z))
    A('*ELEMENT_SHELL')
    for e in elems:
        A('%8d%8d%8d%8d%8d%8d' % e)
    A('*END')
    d = os.path.join(root, job)
    if not os.path.isdir(d):
        os.makedirs(d)
    with open(os.path.join(d, job + '.k'), 'w') as f:
        f.write('\n'.join(L_) + '\n')
    return dict(job=job, h=h, t=t, fy=fy, n_el=len(elems), v0=v0, w_dnv=w_dnv, end=endtim, nodes=nodes, elems=elems,
                etube=etube)


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.join(here, 'runs')
    for j in jobs():
        r = write_job(j[0], j[1], j[2], j[3], j[4], root)
        print('%-26s h %5.1f t %5.2f fy %g  %6d shells  v0 %5.2f m/s  DNV dent %4.0f mm (w/D %.3f)  end %.3f s'
              % (r['job'], r['h'], r['t'], r['fy'], r['n_el'], r['v0'] / 1000.0, r['w_dnv'], r['w_dnv'] / D, r['end']))
