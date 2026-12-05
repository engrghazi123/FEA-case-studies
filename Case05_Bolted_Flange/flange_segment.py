# -*- coding: utf-8 -*-
"""
Case 05 - Bolted L-flange (ring flange) of a monopile / transition piece: one-bolt SEGMENT model with contact and
bolt preload. The bolt force is followed while the tower-wall force Z goes up (tension) or down (compression), and is
compared with the Schmidt-Neuper hand method (trilinear load transfer function).

GEOMETRY (Madsen, Kragh-Poulsen, Thage & Andreassen, IOP Conf. Ser.: Mater. Sci. Eng. 276 (2017) 012034, Table 3):
    outer shell diameter 6 m, shell t_s = 80 mm, flange t_f = 180 mm, flange width 310 mm, a = 150 mm, b = 120 mm,
    140 bolts M64 10.9, grip 380 mm (2 flanges + 2 washers of 10 mm), washer diameter 115 mm, preload 1680 kN.
    Check: width = a + b + t_s/2 = 150 + 120 + 40 = 310 mm (as in the paper).
ASSUMED (not given in the paper): bolt hole 67 mm (bolt + 3 mm), shell length 800 mm above and below the flanges,
    elastic steel E = 210 GPa, nu = 0.3, friction 0.2 between the flanges (as in the paper).

MODEL (the script writes the input file itself, no CAE):
  - two identical flanges + shells, hexahedral C3D8I mesh in cylindrical coordinates, bolt hole cut out;
  - flange-to-flange contact: surface-to-surface, hard contact, friction 0.2, small sliding;
  - bolt = B31 beam (nominal shank area, d = 64 mm) from washer to washer, joined to each flange face over the washer
    area (distributing coupling to the element faces under the washer, outside the hole); preload with a PRE-TENSION SECTION: 1680 kN, then locked;
  - sides of the segment: no circumferential movement (cylindrical symmetry), bottom of the lower shell pinned;
  - load: uniform pressure on the top of the upper shell = segment wall force Z (tension or compression).
S4 GAP STUDY (added 1 Dec): a TAPERED GAP between the flanges before preload (flange tilt). The upper flange and
  shell are lifted by g(r), straight in the radius, 0 at one edge and GAP_MAX at the other:
    gap 'IN'  = open at the inner flange edge (r = R_IN), touching at the shell side;
    gap 'OUT' = open at the shell side (r = R_OUT), touching at the inner flange edge.
  GAP_MAX 1 and 2 mm (order of the usual flange flatness/tilt tolerances); tension only, normal mesh.
  The gap is open when the preload starts, so contact STABILIZATION is used in the preload step only.
  This is a sensitivity study: the trends are compared with the perfect flange, not with a published curve.
OUTPUT: bolt force (pretension-node reaction and beam section force) against Z -> results_flange/flange_curve_<job>.csv
RUN on the server: run_flange_ALL.bat (2 parts, 2 cores each, + watcher).  UNITS: mm, N, MPa.
"""
from __future__ import print_function
import os, sys, math, time, subprocess

# ---------------- data ----------------
R_OUT = 3000.0                 # outer radius of shell and flange
T_S, T_F = 80.0, 180.0
A_, B_ = 150.0, 120.0
R_BOLT = R_OUT - T_S / 2.0 - B_          # 2840
R_IN = R_BOLT - A_                       # 2690
N_BOLTS = 140
TH0 = 2.0 * math.pi / N_BOLTS            # segment angle
D_HOLE, D_WASH, T_WASH = 67.0, 115.0, 10.0
D_BOLT = 64.0
F_PRE = 1680.0e3
E, NU = 210000.0, 0.3
FRICTION = 0.2
L_SHELL = 800.0
ABQ = os.environ.get('ABQ_CMD', 'abaqus')
CPUS = int(os.environ.get('FLANGE_CPUS', '2'))
WORK = 'results_flange'
PART = os.environ.get('FLANGE_PART', '')
TAG = ('_' + PART) if PART else ''
LOGFILE = os.path.join(WORK, 'run_log%s.txt' % TAG)
# (job, segment wall force Z at the end of the load step (N), element size factor)
# (job, Z end, element size factor, gap max (mm), gap side)
RUNS = [('FL_TEST', 1500.0e3, 0.5, 0.0, ''),                # coarse quick test (20 mm elements), run alone first
        ('FL_TENSION', 1500.0e3, 1.0, 0.0, ''), ('FL_COMPRESSION', -1000.0e3, 1.0, 0.0, ''),
        ('FL_TENSION_fine', 1500.0e3, 1.5, 0.0, ''), ('FL_COMPRESSION_fine', -1000.0e3, 1.5, 0.0, ''),
        # S4: tapered gap (tension, normal mesh); FL_GAP_TEST = coarse quick test, run alone first
        ('FL_GAP_TEST', 1500.0e3, 0.5, 2.0, 'OUT'),
        ('FL_GAP_IN_1', 1500.0e3, 1.0, 1.0, 'IN'), ('FL_GAP_IN_2', 1500.0e3, 1.0, 2.0, 'IN'),
        ('FL_GAP_OUT_1', 1500.0e3, 1.0, 1.0, 'OUT'), ('FL_GAP_OUT_2', 1500.0e3, 1.0, 2.0, 'OUT')]
_sel = [x.strip() for x in os.environ.get('FLANGE_RUNS', '').split(',') if x.strip()]
RUNS = [r for r in RUNS if r[0] in _sel] if _sel else [r for r in RUNS if r[3] == 0.0 and r[0] != 'FL_TEST']


def log(msg):
    print(msg)
    sys.stdout.flush()
    with open(LOGFILE, 'a') as f:
        f.write(msg + '\n')


def lines8(ids):
    return [', '.join(str(x) for x in ids[k:k + 8]) for k in range(0, len(ids), 8)]


def graded(z0, length, h0, ratio, hmax):
    """z positions from z0 over length, first element h0, growing by ratio up to hmax (last one stretched)."""
    zs, h, z = [z0], h0, z0
    while z + h < z0 + length - 0.5 * h:
        z += h
        zs.append(z)
        h = min(h * ratio, hmax)
    zs.append(z0 + length)
    return zs


def gap_at(r, gap, side):
    """initial lift of the upper flange (mm) at radius r: straight in r, 0 at one edge, gap at the other"""
    if gap <= 0.0:
        return 0.0
    s = (R_OUT - r) / (R_OUT - R_IN) if side == 'IN' else (r - R_IN) / (R_OUT - R_IN)
    return gap * s


def write_inp(job, z_load, fine, gap=0.0, side=''):
    h = 10.0 / fine
    nr = int(round((R_OUT - R_IN) / h))                 # radial divisions (31 or 46 or ...)
    rs = [R_IN + (R_OUT - R_IN) * i / nr for i in range(nr + 1)]
    i_sh = min(range(nr + 1), key=lambda i: abs(rs[i] - (R_OUT - T_S)))
    rs[i_sh] = R_OUT - T_S                               # a grid line exactly at the inner face of the shell
    nt = int(round(R_BOLT * TH0 / h))
    ths = [-TH0 / 2 + TH0 * j / nt for j in range(nt + 1)]
    nzf = int(round(T_F / h))
    zf = [T_F * k / nzf for k in range(nzf + 1)]
    zs = graded(T_F, L_SHELL, h, 1.15, 60.0)
    zu = zf + zs[1:]                                     # upper part z (flange then shell)
    nid = {}
    nodes = []
    cnt = [0]

    def node(part, i, j, k, z):
        key = (part, i, j, k)
        if key not in nid:
            cnt[0] += 1
            nid[key] = cnt[0]
            r, th = rs[i], ths[j]
            if part == 'U':
                z += gap_at(r, gap, side)             # S4: lift the whole upper flange + shell (tapered gap)
            nodes.append((cnt[0], r * math.cos(th), r * math.sin(th), z))
        return nid[key]

    els, contact_u, contact_l, top_load, bot_fix = [], [], [], [], []
    wash_u, wash_l = set(), set()
    ne = [0]
    for part, sgn in (('U', 1.0), ('L', -1.0)):
        for k in range(len(zu) - 1):
            in_flange = k < nzf
            for i in range(nr):
                if not in_flange and i < i_sh:
                    continue
                for j in range(nt):
                    rc = 0.5 * (rs[i] + rs[i + 1]); tc = 0.5 * (ths[j] + ths[j + 1])
                    if in_flange and math.hypot(rc - R_BOLT, rc * tc) < D_HOLE / 2.0:
                        continue                         # bolt hole
                    z0, z1 = sgn * zu[k], sgn * zu[k + 1]
                    n = [node(part, i, j, k, z0), node(part, i + 1, j, k, z0), node(part, i + 1, j + 1, k, z0),
                         node(part, i, j + 1, k, z0), node(part, i, j, k + 1, z1), node(part, i + 1, j, k + 1, z1),
                         node(part, i + 1, j + 1, k + 1, z1), node(part, i, j + 1, k + 1, z1)]
                    if sgn < 0:                          # keep a right-handed node order
                        n = [n[0], n[3], n[2], n[1], n[4], n[7], n[6], n[5]]
                    ne[0] += 1
                    els.append((ne[0], n))
                    if k == 0:
                        (contact_u if part == 'U' else contact_l).append(ne[0])
                    if k == len(zu) - 2:
                        (top_load if part == 'U' else bot_fix).append(ne[0])
                    if k == nzf - 1 and math.hypot(rc - R_BOLT, rc * tc) <= D_WASH / 2.0:
                        (wash_u if part == 'U' else wash_l).add(ne[0])      # outer flange face under the washer
    # side nodes, bottom nodes
    side = sorted(n for (part, i, j, k), n in nid.items() if j in (0, nt))
    bottom = sorted(n for (part, i, j, k), n in nid.items() if part == 'L' and k == len(zu) - 1)
    # bolt: beam from z = -(t_f + t_wash) to +(t_f + t_wash), pretension in the middle
    zb = T_F + T_WASH
    nb = int(round(2 * zb / 10.0))
    bolt_nodes = []
    for m in range(nb + 1):
        cnt[0] += 1
        bolt_nodes.append(cnt[0])
        zz = -zb + 2 * zb * m / nb
        if zz > 0.0:
            zz += gap_at(R_BOLT, gap, side)          # upper half of the bolt follows the lifted flange
        nodes.append((cnt[0], R_BOLT, 0.0, zz))
    cnt[0] += 1
    pt_node = cnt[0]
    nodes.append((pt_node, R_BOLT + 200.0, 0.0, 0.0))
    bolt_els = []
    for m in range(nb):
        ne[0] += 1
        bolt_els.append((ne[0], bolt_nodes[m], bolt_nodes[m + 1]))
    pt_el = bolt_els[nb // 2][0]
    area_sh = (R_OUT ** 2 - (R_OUT - T_S) ** 2) * TH0 / 2.0
    p_load = -z_load / area_sh                           # tension Z > 0 -> negative pressure
    out = ['*Heading', '%s  L-flange segment, Z end = %.0f kN, element size %.2f mm, %d solid elements, gap %.1f mm %s'
           % (job, z_load / 1e3, h, len(els), gap, side),
           '*Preprint, echo=NO, model=NO, history=NO, contact=NO', '*Node']
    out += ['%d, %.6f, %.6f, %.6f' % t for t in nodes]
    out.append('*Element, type=C3D8I, elset=SOLID')
    out += ['%d, ' % e + ', '.join(str(x) for x in n) for e, n in els]
    out.append('*Element, type=B31, elset=BOLT')
    out += ['%d, %d, %d' % t for t in bolt_els]
    for name, ids in (('C_U', contact_u), ('C_L', contact_l), ('TOPLOAD', top_load)):
        out.append('*Elset, elset=%s' % name)
        out += lines8(ids)
    out.append('*Elset, elset=PT_EL')
    out.append(str(pt_el))
    for name, ids in (('WASH_U', sorted(wash_u)), ('WASH_L', sorted(wash_l))):
        out.append('*Elset, elset=%s' % name)
        out += lines8(ids)
    for name, ids in (('SIDE', side), ('BOTTOM', bottom)):
        out.append('*Nset, nset=%s' % name)
        out += lines8(ids)
    out += ['*Nset, nset=REF_U', str(bolt_nodes[-1]), '*Nset, nset=REF_L', str(bolt_nodes[0]),
            '*Nset, nset=PTNODE', str(pt_node)]
    out += ['*Transform, nset=SIDE, type=C', '0., 0., 0., 0., 0., 1.']
    out += ['*Material, name=STEEL', '*Elastic', '%g, %g' % (E, NU)]
    out += ['*Solid Section, elset=SOLID, material=STEEL', '*Beam Section, elset=BOLT, material=STEEL, section=CIRC',
            '%g' % (D_BOLT / 2.0), '1., 0., 0.']
    out += ['*Surface, type=ELEMENT, name=S_U', 'C_U, S1', '*Surface, type=ELEMENT, name=S_L', 'C_L, S1']
    out += ['*Surface, type=ELEMENT, name=W_U', 'WASH_U, S2', '*Surface, type=ELEMENT, name=W_L', 'WASH_L, S2']
    out += ['*Coupling, constraint name=CP_U, ref node=REF_U, surface=W_U', '*Distributing',
            '*Coupling, constraint name=CP_L, ref node=REF_L, surface=W_L', '*Distributing']
    out += ['*Surface Interaction, name=FRIC', '*Friction', '%g' % FRICTION, '*Surface Behavior, pressure-overclosure=HARD']
    out += ['*Contact Pair, interaction=FRIC, small sliding, type=SURFACE TO SURFACE', 'S_L, S_U']
    out += ['*Pre-tension Section, element=%d, node=%d' % (pt_el, pt_node)]
    # the washer couplings carry no rotation (solid elements), so the bolt could spin about its own axis: stop that
    out += ['*Boundary', 'SIDE, 2, 2', 'BOTTOM, 1, 3', 'REF_U, 6, 6', 'REF_L, 6, 6']
    out += ['*Step, name=PRELOAD, nlgeom=NO, inc=1000', '*Static', '0.1, 1., 1e-05, 0.5']
    if gap > 0.0:                                      # gap open at the start: damp the contact until it closes
        out += ['*Contact Controls, stabilize']
    out += ['*Cload', 'PTNODE, 1, %.1f' % F_PRE,
            '*Output, field, frequency=99999', '*Node Output', 'U, RF', '*Element Output', 'S', '*Contact Output', 'CSTRESS, CDISP',
            '*Output, history', '*Node Output, nset=PTNODE', 'RF1, U1', '*Element Output, elset=PT_EL', 'SF1, SM1, SM2',
            '*End Step']
    out += ['*Step, name=LOCK, nlgeom=NO', '*Static', '1., 1., 1e-05, 1.']
    if gap > 0.0:
        out += ['*Contact Controls, reset']
    out += ['*Cload, op=NEW', '*Boundary, fixed',
            'PTNODE, 1, 1', '*End Step']
    out += ['*Step, name=LOAD, nlgeom=NO, inc=1000', '*Static', '0.02, 1., 1e-06, 0.02',
            '*Dload', 'TOPLOAD, P2, %.6f' % p_load,
            '*Output, field, number interval=5', '*Node Output', 'U, RF', '*Element Output', 'S', '*Contact Output',
            'CSTRESS, CDISP',
            '*Output, history', '*Node Output, nset=PTNODE', 'RF1, U1', '*Element Output, elset=PT_EL', 'SF1, SM1, SM2',
            '*End Step']
    with open(job + '.inp', 'w') as fh:
        fh.write('\n'.join(out) + '\n')
    return len(els), h


def finished(job):
    if not os.path.exists(job + '.odb') or os.path.exists(job + '.lck'):
        return False
    for ext in ('.sta', '.msg'):
        if os.path.exists(job + ext):
            txt = open(job + ext).read().upper()
            if 'COMPLETED' in txt and 'NOT BEEN COMPLETED' not in txt and 'NOT COMPLETED' not in txt:
                return True
    return False


def run(job):
    if finished(job):
        log('   (%s already finished - results reused)' % job)
        return True, 0.0
    t0 = time.time()
    subprocess.call('%s job=%s cpus=%d interactive ask_delete=OFF' % (ABQ, job, CPUS), shell=True)
    return finished(job), time.time() - t0


def read_curve(job, z_load):
    """Bolt force vs wall force from the history output: (Z, bolt force from pretension reaction, beam SF1, SM1, SM2)."""
    from odbAccess import openOdb
    odb = openOdb(job + '.odb', readOnly=True)
    rows = []
    try:
        for sname in ('LOCK', 'LOAD'):
            if sname not in odb.steps.keys():
                continue
            st = odb.steps[sname]
            data = {}
            for key in st.historyRegions.keys():
                hr = st.historyRegions[key]
                for var in ('RF1', 'SF1', 'SM1', 'SM2'):
                    if var in hr.historyOutputs.keys():
                        data[var] = hr.historyOutputs[var].data
            for m in range(len(data.get('RF1', []))):
                t = data['RF1'][m][0]
                frac = t if sname == 'LOAD' else 0.0
                rows.append((frac * z_load, data['RF1'][m][1],
                             data['SF1'][m][1] if 'SF1' in data and m < len(data['SF1']) else float('nan'),
                             data['SM1'][m][1] if 'SM1' in data and m < len(data['SM1']) else float('nan'),
                             data['SM2'][m][1] if 'SM2' in data and m < len(data['SM2']) else float('nan')))
    finally:
        odb.close()
    return rows


def main():
    if not os.path.exists(WORK):
        os.makedirs(WORK)
    os.chdir(WORK)
    global LOGFILE
    LOGFILE = 'run_log%s.txt' % TAG
    log('=' * 100)
    log('Case 05 L-flange segment started %s  a = %g, b = %g, t_f = %g, t_s = %g, M64, preload %.0f kN, %d cores'
        % (time.strftime('%Y-%m-%d %H:%M'), A_, B_, T_F, T_S, F_PRE / 1e3, CPUS))
    for job, z_load, fine, gap, side in RUNS:
        nel, h = write_inp(job, z_load, fine, gap, side)
        log('-- %s: Z up to %.0f kN, element size %.2f mm, %d solid elements, gap %.1f mm %s'
            % (job, z_load / 1e3, h, nel, gap, side))
        ok, wall = run(job)
        if not ok:
            log('   FAILED or stopped (see %s.msg / %s.sta) after %.0f s - reading what is there' % (job, job, wall))
        if not os.path.exists(job + '.odb'):
            continue
        try:
            rows = read_curve(job, z_load)
        except Exception as exc:
            log('   could not read %s: %s' % (job, exc))
            continue
        with open('flange_curve_%s.csv' % job, 'w') as f:
            f.write('Z_kN,bolt_force_kN_reaction,bolt_force_kN_SF1,SM1_kNm,SM2_kNm\n')
            for z, rf, sf, m1, m2 in rows:
                f.write('%.3f,%.3f,%.3f,%.4f,%.4f\n' % (z / 1e3, abs(rf) / 1e3, sf / 1e3, m1 / 1e6, m2 / 1e6))
        if rows:
            log('   %d points; bolt force at start %.1f kN, at Z = %.0f kN: %.1f kN; %.0f s'
                % (len(rows), abs(rows[0][1]) / 1e3, rows[-1][0] / 1e3, abs(rows[-1][1]) / 1e3, wall))
    log('Finished %s' % time.strftime('%Y-%m-%d %H:%M'))


if __name__ == '__main__':
    main()
