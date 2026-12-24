# -*- coding: utf-8 -*-
"""Writes the ANSYS input (.inp) for every run. The meshes come from make_flange_mesh.py (NAME.cdb, NAME_info.json).
Half model: every force in the input is half of the segment force; the result tables give full segment values."""
import json, math
RUNS = {'FL_T_test': (None, [560, 1500], 'quick test'),
        'FL_A_tension': (None, None, 'wall pulled, 0 to 1500 kN'),
        'FL_B_compression': (None, [-200, -400, -600, -800, -1000], 'wall pushed, 0 to -1000 kN'),
        'FL_C_tension_fine': (None, [300, 560, 944.6, 1200, 1500], 'as A with a finer mesh (mesh check)'),
        'FL_D_tension_gap2': (None, None, 'as A, 2 mm tapered gap, open at the shell side')}
FULL = [100, 200, 300, 400, 500, 560, 600, 700, 800, 900, 944.6, 1000, 1100, 1200, 1300, 1400, 1500]
F_PRE = 1680.0e3
AREA = math.pi / 140 / 2 * (3000.0 ** 2 - 2920.0 ** 2)          # wall area of the half segment
for name, (_, Zs, text) in RUNS.items():
    Zs = Zs or FULL
    p = json.load(open(name + '_info.json'))
    n, ne = p['nodes'], p['elements']
    o = ['! %s: %s' % (name, text),
         '! Bolted L-flange, half of one bolt segment, solid bolt, frictional contact, preload 1680 kN. mm, N, MPa',
         '/NOPR', '/INPUT,%s,cdb' % name, '/GOPR', '/TITLE, Bolted L-flange with solid bolt', '/PREP7',
         'MP,EX,1,210000', 'MP,PRXY,1,0.3', 'MP,EX,2,210000', 'MP,PRXY,2,0.3', 'MP,MU,3,0.2',
         '! contact: augmented Lagrange, friction 0.2',
         'ET,2,170', 'ET,3,174', 'KEYOPT,3,2,0', 'KEYOPT,3,4,0', 'KEYOPT,3,10,2', 'KEYOPT,3,12,0', 'ALLSEL']
    for r, (con, tar, what) in enumerate((('N_FU', 'N_FL', 'upper flange on lower flange'),
                                          ('N_WU', 'N_SU', 'upper washer on flange'),
                                          ('N_WL', 'N_SL', 'lower washer on flange')), 11):
        o += ['! ' + what, 'R,%d' % r, 'RMODIF,%d,10,0.001' % r, 'REAL,%d' % r, 'MAT,3']
        for typ, s in ((3, con), (2, tar)):
            part = "'B'" if s in ('N_WU', 'N_WL') else ''
            o += ['TYPE,%d' % typ, 'ESEL,S,TYPE,,1', 'ESEL,R,MAT,,%d' % (2 if part else 1), 'CMSEL,S,%s' % s, 'ESLN,R,0', 'ESURF', 'ALLSEL']
    o += ['! soft springs (100 N/mm) to ground: they only stop free movement before the contact closes',
          'ET,4,14', 'KEYOPT,4,2,1', 'ET,5,14', 'KEYOPT,5,2,3', 'R,21,100']
    k = n + 10
    for nd, typ in ((p['TOP'], 5), (p['HEAD'], 4), (p['HEAD'], 5), (p['NUT'], 4), (p['NUT'], 5)):
        k += 1
        o += ['*GET,xx,NODE,%d,LOC,X' % nd, '*GET,yy,NODE,%d,LOC,Y' % nd, '*GET,zz,NODE,%d,LOC,Z' % nd,
              'N,%d,xx,yy,zz' % k, 'TYPE,%d' % typ, 'REAL,21', 'E,%d,%d' % (nd, k), 'D,%d,ALL,0' % k]
    pt = n + 1
    o += ['ALLSEL', '! cut the bolt at z = 0 and put in the preload section (preload node %d)' % pt,
          'ESEL,S,MAT,,2', 'ESEL,R,TYPE,,1', 'NSLE', 'PSMESH,1,BOLT,%d,ALL,,0,Z,0' % pt, 'ALLSEL',
          '! symmetry planes: y = 0 (bolt axis) and the side of the segment (no hoop movement); lower shell end fixed',
          'CSYS,1', 'CMSEL,S,N_SIDE', 'NROTAT,ALL', 'D,ALL,UY,0', 'CSYS,0', 'CMSEL,S,N_SYM', 'D,ALL,UY,0',
          'CMSEL,S,N_BOT', 'D,ALL,ALL,0', 'ALLSEL', '*GET,nnod,NODE,0,COUNT', '*GET,nele,ELEM,0,COUNT', 'FINISH',
          '/SOLU', 'ANTYPE,STATIC', 'NLGEOM,OFF', 'AUTOTS,ON', 'KBC,0', 'EQSLV,SPARSE', 'OUTRES,ALL,LAST',
          '! preload: 1 = pull the bolt 0.5 mm shorter (closes all contacts), 2 = preload force, 3 = lock the length',
          'SLOAD,1,PL01,LOCK,DISP,0.5,1,2', 'SLOAD,1,PL02,,FORC,%.1f,2,3' % (F_PRE / 2)]
    for t in (1, 2, 3):
        o += ['TIME,%d' % t, 'NSUBST,%s' % ('5,100,1' if t < 3 else '1,20,1'), 'SOLVE']
    o += ['! wall force in steps']
    for i, z in enumerate(Zs, 4):
        o += ['TIME,%d' % i, 'NSUBST,2,50,1', 'CMSEL,S,N_TOP', 'SF,ALL,PRES,%.6f' % (-z * 1e3 / 2 / AREA), 'ALLSEL', 'SOLVE']
    nr = len(Zs) + 2
    o += ['SAVE', 'FINISH', '/POST1', 'RSYS,0', '*DIM,TB,ARRAY,%d,8' % nr, 'TB(1,1) = 0', 'TB(2,1) = 0']
    o += ['TB(%d,1) = %g' % (i, z) for i, z in enumerate(Zs, 3)]
    o += ['*DO,i,1,%d' % nr, 'ls = i+1', 'SET,ls,LAST',
          '! bolt force and bending from the forces in the bolt shank, at mid grip and at both flange faces']
    for q, (z0, lo, hi) in enumerate(((0, 0, 60), (180, 100, 180), (-180, -180, -100))):
        gz = p.get('zup', 180) if z0 > 0 else z0
        hi = gz if z0 > 0 else hi
        o += ['ESEL,S,MAT,,2', 'ESEL,R,TYPE,,1', 'ESEL,R,CENT,Z,%g,%g' % (lo, hi), 'NSLE,S', 'NSEL,R,LOC,Z,%.6f,%.6f' % (gz - .01, gz + .01),
              'SPOINT,,2840,0,%.6f' % gz, 'FSUM', '*GET,fz,FSUM,0,ITEM,FZ', '*GET,my,FSUM,0,ITEM,MY',
              'TB(i,%d) = 2*ABS(fz)/1000' % (2 if q == 0 else 8), 'TB(i,%d) = -2*ABS(fz)*my/fz/1.0e6' % (3 + q)]
    o += ['ALLSEL', '! bolt force from the preload node, opening of the flange faces at the outer and inner edge',
          '*GET,rf,NODE,%d,RF,FX' % pt, 'TB(i,8) = 2*ABS(rf)/1000']
    for col, a, b in ((6, 'OUT_U', 'OUT_L'), (7, 'IN_U', 'IN_L')):
        o += ['*GET,u1,NODE,%d,U,Z' % p[a], '*GET,u2,NODE,%d,U,Z' % p[b], 'TB(i,%d) = u1-u2' % col]
    o += ['*ENDDO', '*CFOPEN,%s_RESULT,txt' % name, '*VWRITE,nnod,nele', "('Nodes, elements ',F9.0,F9.0)", '*VWRITE',
          "('Z kN, bolt kN, M mid kNm, M upper, M lower, gap outer mm, gap inner, bolt check kN')",
          '*VWRITE,TB(1,1),TB(1,2),TB(1,3),TB(1,4),TB(1,5),TB(1,6),TB(1,7),TB(1,8)',
          "(F9.1,',',F10.2,',',F9.4,',',F9.4,',',F9.4,',',F9.4,',',F9.4,',',F10.2)", '*CFCLOS',
          '! pictures at the last load, von Mises 0-400 MPa, movement x 30 (as in Case 05)',
          '/SHOW,PNG,,0', '/GFILE,1400', '/RGB,INDEX,100,100,100,0', '/RGB,INDEX,80,80,80,13', '/RGB,INDEX,60,60,60,14',
          '/RGB,INDEX,0,0,0,15', 'SET,LAST', '/VIEW,1,0,-1,0', '/DSCALE,1,30', '/CONTOUR,1,8,0,50',
          'ESEL,S,TYPE,,1', 'NSLE', 'NSEL,R,LOC,Z,-420,420', 'ESLN,R,1', 'EPLOT', 'PLNSOL,S,EQV',
          'ESEL,S,TYPE,,1', 'ESEL,R,MAT,,2', 'NSLE', '/CONTOUR,1,8,400,100', 'PLNSOL,S,Z', 'ALLSEL',
          '/SHOW,CLOSE', 'FINISH', '/EXIT,NOSAVE']
    open(name + '.inp', 'w', newline='\r\n').write('\n'.join(o) + '\n')
    print(name, n, ne, len(Zs), 'load points')
