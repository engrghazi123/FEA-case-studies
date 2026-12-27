# -*- coding: utf-8 -*-
"""Writes RO_E_shapes.inp: whirl shapes along the shaft at 60,000 rpm (beam model, bearings as in the paper)"""
import make_rotor_files as M
s = M.modal('RO_E_shapes', 'Rotor, whirl shapes', 'beam', speeds=[60000]); a = s.index("*CFOPEN"); b = s.index('/SHOW,PNG')
out = "*DIM,V,ARRAY,57,5\n*VFILL,V(1,5),RAMP,1,1\n*VGET,XN,NODE,1,LOC,X\n*CFOPEN,RO_E_shapes,csv\n*DO,J,1,10\n  SET,1,J\n  *VGET,V(1,1),NODE,1,U,Y\n  *VGET,V(1,2),NODE,1,U,Z\n  SET,1,J,,1\n  *VGET,V(1,3),NODE,1,U,Y\n  *VGET,V(1,4),NODE,1,U,Z\n  *VWRITE,J,V(1,5),XN(1),V(1,1),V(1,3),V(1,2),V(1,4)\n(F5.0,',',F5.0,5(',',E14.6))\n*ENDDO\n*CFCLOS\n*CFOPEN,RO_E_shapes_RESULT,txt\n*VWRITE\n('done')\n*CFCLOS\n"
s = s[:a] + out + s[b:]; s = s.replace("*DIM,V,ARRAY", "*DIM,XN,ARRAY,57\n*DIM,V,ARRAY"); open('RO_E_shapes.inp', 'w').write(s)
