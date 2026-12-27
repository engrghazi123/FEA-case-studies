# -*- coding: utf-8 -*-
"""Writes the ANSYS input (.inp), one job per shaking direction. Meshes: make_bracket_mesh.py (NAME.cdb, NAME_info.json).
Modal analysis (24 modes), then random vibration (PSD) with base excitation, GSFC-STD-7000B Table 2.4-3 (qualification)."""
import json
NMODE, ZETA = 24, 0.05
JOBS = [('SB_T_test', 'X'), ('SB_A_start', 'XYZ'), ('SB_B_light', 'XYZ'), ('SB_C_light_fine', 'XYZ')]
for name, dirs in JOBS:
    p = json.load(open(name + '_info.json'))
    for d in dirs:
        job = '%s_%s' % (name, d); i = 'XYZ'.index(d) + 1
        o = ['! %s: satellite bracket, shaken along %s. mm, N, t, MPa' % (job, d),
             '/NOPR', '/INPUT,%s,cdb' % name, '/GOPR', '/TITLE, Satellite bracket with 5 kg unit, shaken along %s' % d, '/PREP7',
             '! 1 = bracket, aluminium 7075-T7351; 2 = unit (stiff box, density gives 5 kg with its pads)',
             'MP,EX,1,71700', 'MP,PRXY,1,0.33', 'MP,DENS,1,2.81e-9', 'MP,EX,2,700000', 'MP,PRXY,2,0.3', 'MP,DENS,2,%.8e' % p['rho2'],
             'CMSEL,S,N_FIX', 'D,ALL,ALL,0', 'ALLSEL', '*GET,nnod,NODE,0,COUNT', '*GET,nele,ELEM,0,COUNT', 'FINISH',
             '! step 1: natural frequencies', '/SOLU', 'ANTYPE,MODAL', 'MODOPT,LANB,%d' % NMODE, 'MXPAND,%d,,,YES' % NMODE,
             'OUTRES,ALL,NONE', 'OUTRES,NSOL,ALL', 'OUTRES,RSOL,ALL', 'OUTRES,STRS,ALL', 'SAVE', 'SOLVE',
             '*DIM,MD,ARRAY,%d,5' % NMODE, '*DO,k,1,%d' % NMODE, 'MD(k,1) = k', '*GET,v1,MODE,k,FREQ', 'MD(k,2) = v1']
        for c, x in enumerate('XYZ', 3):
            o += ['*GET,v1,MODE,k,PFACT,,DIREC,%s' % x, 'MD(k,%d) = v1*v1*1000' % c]
        o += ['*ENDDO', 'FINISH',
              '! step 2: random vibration, base excitation (g2/Hz), damping 5 % (Q = 10)', '/SOLU', 'ANTYPE,SPECTR', 'SPOPT,PSD,%d,YES' % NMODE,
              'PSDUNIT,1,ACCG,9810', 'PSDFRQ,1,,20,50,800,2000', 'PSDVAL,1,0.026,0.16,0.16,0.026', 'DMPRAT,%g' % ZETA,
              'CMSEL,S,N_FIX', 'D,ALL,U%s,1.0' % d, 'ALLSEL', 'PFACT,1,BASE',
              'PSDRES,DISP,REL', 'PSDRES,VELO,ABS', 'PSDRES,ACEL,ABS', 'SAVE', 'SOLVE', 'FINISH',
              '! step 3: combine the modes with their correlation', '/SOLU', 'ANTYPE,SPECTR', 'PSDCOM,1.0E-8,%d' % NMODE, 'SOLVE', 'FINISH', 'SAVE',
              '! results: load step 3 = 1-sigma stress, load step 5 = 1-sigma absolute acceleration', '/POST1', '/GRAPHICS,FULL',
              'SET,3,1', 'ESEL,S,MAT,,1', 'CMSEL,S,N_CHK', 'NSORT,S,EQV,0,0', '*GET,smax,SORT,0,MAX', '*GET,nmax,SORT,0,IMAX', 's3 = 3*smax',
              'xx = NX(nmax)', 'yy = NY(nmax)', 'zz = NZ(nmax)', 'ALLSEL', 'NUSORT',
              'SET,5,1']
        for k, x in enumerate('XYZ', 1):
            o += ['*GET,a%d,NODE,%d,U,%s' % (k, p['ncg'], x), 'a%d = a%d/9810' % (k, k)]
        o += ['*CFOPEN,%s_RESULT,txt' % job, '*VWRITE,nnod,nele', "('Nodes, elements ',F9.0,F9.0)",
              '*VWRITE', "('Unit acceleration, g rms, along X, Y, Z')", '*VWRITE,a1,a2,a3', "(3F10.3)",
              '*VWRITE', "('Bracket: 3-sigma von Mises stress (MPa), node, x, y, z')", '*VWRITE,s3,nmax,xx,yy,zz', "(F10.2,F9.0,3F9.2)",
              '*VWRITE', "('Mode, frequency Hz, effective mass kg along X, Y, Z')", '*VWRITE,MD(1,1),MD(1,2),MD(1,3),MD(1,4),MD(1,5)', "(F5.0,F10.2,3F10.4)", '*CFCLOS',
              '! pictures: model, mode 1, 3-sigma von Mises stress of the bracket (0-240 MPa)',
              '/SHOW,PNG,,0', '/GFILE,1400', '/RGB,INDEX,100,100,100,0', '/RGB,INDEX,80,80,80,13', '/RGB,INDEX,60,60,60,14', '/RGB,INDEX,0,0,0,15',
              '/VUP,1,Z', '/VIEW,1,1,1.7,-0.8', '/NUMBER,1', '/PNUM,MAT,1', 'EPLOT', 'SET,1,1', 'PLNSOL,U,SUM', 'SET,3,1,3', 'ESEL,S,MAT,,1', 'NSLE',
              '/EDGE,1,0', '/DSCALE,1,OFF', '/CONTOUR,1,8,0,30', 'PLNSOL,S,EQV', 'ALLSEL', '/SHOW,CLOSE', 'FINISH',
              '! response spectrum of the unit acceleration', '/POST26', 'NUMVAR,20', 'STORE,PSD,10', 'NSOL,2,%d,U,%s,ACCUNIT' % (p['ncg'], d), 'RPSD,3,2,,3,1,RPSDUNIT',
              '*GET,ns,VARI,,NSETS', '*DIM,FQ,ARRAY,ns', '*DIM,PV,ARRAY,ns', 'VGET,FQ(1),1', 'VGET,PV(1),3', '*VOPER,PV(1),PV(1),DIV,9810*9810',
              '*CFOPEN,%s_spectrum,csv' % job, '*VWRITE', "('frequency_Hz,unit_acceleration_g2_per_Hz')", '*VWRITE,FQ(1),PV(1)', "(F10.3,',',E14.6)", '*CFCLOS',
              'FINISH', '/EXIT,NOSAVE']
        open(job + '.inp', 'w', newline='\r\n').write('\n'.join(o) + '\n')
        print(job, p['nodes'], 'nodes')
