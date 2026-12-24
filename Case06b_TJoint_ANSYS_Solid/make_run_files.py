# -*- coding: utf-8 -*-
"""Writes the ANSYS input for each variant (mesh from make_tjoint_mesh.py). Joint J2: beta 0.6, gamma 12, tau 0.5."""
import csv, math, sys
B, G, TAU, D = 0.6, 12.0, 0.5, 1000.0
RUNS = {'TJ_A_open_fillet': 'chord wall cut open under the brace, concave weld (copy of Case 06)',
        'TJ_B_intact_fillet': 'chord wall intact, concave weld radius t',
        'TJ_C_intact_flat': 'chord wall intact, flat weld, legs t',
        'TJ_D_intact_flat_fine': 'as C with a finer mesh (mesh check)'}
KEYS = ['chord_saddle', 'chord_crown', 'brace_saddle', 'brace_crown']
T = D / 2 / G; t = TAU * T; rm = B * D / 2 - t / 2; Rm = D / 2 - T / 2
a = .2 * math.sqrt(rm * t)
b = [math.pi * Rm / 36, .4 * (rm * t * Rm * T) ** .25, .65 * math.sqrt(rm * t), .65 * math.sqrt(rm * t)]
AL = 16.0
eft = [G * TAU ** 1.1 * (1.11 - 3 * (B - .52) ** 2), G ** .2 * TAU * (2.65 + 5 * (B - .65) ** 2) + TAU * B * (.25 * AL - 3),
       1.3 + G * TAU ** .52 * AL ** .1 * (.187 - 1.25 * B ** 1.1 * (B - .96)),
       3 + G ** 1.2 * (.12 * math.exp(-4 * B) + .011 * B * B - .045) + B * TAU * (.1 * AL - 1.2)]
force = math.pi * ((B * D / 2) ** 2 - (B * D / 2 - t) ** 2) / 4 * 100
for name, text in RUNS.items():
    rows, count = [], {}                          # corner nodes only: ANSYS stores no stress at midside nodes
    for r in csv.DictReader(open(name + '_lines.csv')):
        count[r['line']] = count.get(r['line'], 0) + 1
        if count[r['line']] % 2:
            rows.append(r)
    o = ['! %s: %s' % (name, text), '! Welded tubular T-joint, quarter model, axial pull 100 MPa on the brace. mm, N, MPa',
         '/NOPR', '/INPUT,%s,cdb' % name, '/GOPR', '/TITLE, Welded T-joint, brace pulled with 100 MPa',
         '/PREP7', 'MP,EX,1,210000', 'MP,PRXY,1,0.3',
         '! both chord ends fixed (the quarter model has one), two symmetry planes',
         'CMSEL,S,N_SYMX', 'D,ALL,UX,0', 'CMSEL,S,N_SYMZ', 'D,ALL,UZ,0', 'CMSEL,S,N_CEND', 'D,ALL,ALL,0',
         '! pull on the brace end: negative pressure', 'CMSEL,S,N_BTOP', 'SF,ALL,PRES,-100', 'ALLSEL', 'FINISH',
         '/SOLU', 'ANTYPE,STATIC']
    if name.endswith('fine'):
        o.append('EQSLV,PCG,1E-8')
    o += ['OUTRES,ALL,ALL', 'SOLVE', 'SAVE', 'FINISH', '/POST1', '/GRAPHICS,FULL', 'SET,LAST', 'RSYS,0',
          '*GET,nnod,NODE,0,COUNT', '*GET,nele,ELEM,0,COUNT',
          'CMSEL,S,N_CEND', 'FSUM', '*GET,ry,FSUM,0,ITEM,FY', 'ALLSEL', 'ry = ABS(ry)', 'fapp = %.3f' % force,
          '! read-out lines: line number, node, distance from the weld toe, max principal stress',
          'nl = %d' % len(rows), '*DIM,LN,ARRAY,nl,4']
    for i, r in enumerate(rows, 1):
        o += ['LN(%d,1) = %d' % (i, KEYS.index(r['line']) + 1), 'LN(%d,2) = %s' % (i, r['node']),
              'LN(%d,3) = %s' % (i, r['distance_from_toe_mm'])]
    o += ['*DO,i,1,nl', 'nd = LN(i,2)', '*GET,sp,NODE,nd,S,1', 'LN(i,4) = sp', '*ENDDO',
          '*CFOPEN,%s_lines_ansys,csv' % name, '*VWRITE,LN(1,1),LN(1,2),LN(1,3),LN(1,4)',
          "(F4.0,',',F9.0,',',F10.4,',',F12.4)", '*CFCLOS',
          '! hot-spot stress: straight line through the points a and b, back to the toe (DNV-RP-C203)',
          'pa = %.5f' % a, '*DIM,PB,ARRAY,4', '*DIM,EF,ARRAY,4', '*DIM,HS,ARRAY,4', '*DIM,RT,ARRAY,4']
    for k in range(4):
        o += ['PB(%d) = %.5f' % (k + 1, b[k]), 'EF(%d) = %.5f' % (k + 1, eft[k])]
    o += ['*DO,k,1,4', 'sa = 0', 'sb = 0', '*DO,i,1,nl-1', '*IF,LN(i,1),EQ,k,AND,LN(i+1,1),EQ,k,THEN',
          'd1 = LN(i,3)', 'd2 = LN(i+1,3)', 's1 = LN(i,4)', 's2 = LN(i+1,4)',
          '*IF,d1,LE,pa,AND,d2,GT,pa,THEN', 'sa = s1+(s2-s1)*(pa-d1)/(d2-d1)', '*ENDIF',
          '*IF,d1,LE,PB(k),AND,d2,GT,PB(k),THEN', 'sb = s1+(s2-s1)*(PB(k)-d1)/(d2-d1)', '*ENDIF', '*ENDIF', '*ENDDO',
          'HS(k) = (sa+(sa-sb)*pa/(PB(k)-pa))/100', 'RT(k) = HS(k)/EF(k)', '*ENDDO',
          '*CFOPEN,%s_RESULT,txt' % name, '*VWRITE,nnod,nele', "('Nodes, elements           ',F9.0,F9.0)",
          '*VWRITE,ry,fapp', "('Support force, applied (N)',F12.1,F12.1)", '*VWRITE',
          "('SCF at the weld toe:        ANSYS  Efthymiou  ratio')"]
    for k, lab in enumerate(['Chord saddle', 'Chord crown ', 'Brace saddle', 'Brace crown ']):
        o += ['vh = HS(%d)' % (k + 1), 've = EF(%d)' % (k + 1), 'vr = RT(%d)' % (k + 1), '*VWRITE,vh,ve,vr', "('  %s          ',F9.3,F9.3,F9.3)" % lab]
    o += ['*CFCLOS', '! pictures, all runs on the same colour scale 0-800 MPa',
          '/SHOW,PNG,,0', '/GFILE,1400', '/RGB,INDEX,100,100,100,0', '/RGB,INDEX,80,80,80,13', '/RGB,INDEX,60,60,60,14',
          '/RGB,INDEX,0,0,0,15', '/VIEW,1,1,0.8,1', '/ANG,1', '/AUTO,1', '/CONTOUR,1,8,0,100',
          'NSEL,S,LOC,Y,250,650', 'NSEL,R,LOC,X,0,460', 'NSEL,R,LOC,Z,0,460', 'ESLN,S,1', 'EPLOT', 'PLNSOL,S,1',
          'ALLSEL', '/SHOW,CLOSE', 'FINISH', '/EXIT,NOSAVE']
    open(name + '.inp', 'w', newline='\r\n').write('\n'.join(o) + '\n')
print('a', a, 'b', b, 'force', force, eft)
