"""checks: the same rotor data but with a plain shaft (one diameter): beams and 3D solid must then agree. Also the stepped solid with more modes in the basis."""
import make_rotor_files as M, rotor_check as R
W = M.W if hasattr(M, 'W') else (lambda n, s: open(n+'.inp', 'w', newline='\r\n').write('/BATCH\n'*0+s))
S0 = R.SEC
R.SEC = [(a, 0, 3.04) for a, b, c in S0]
P = R.build(3, shear=True); print('own plain shaft', [round(v[0], 1) for v in R.whirl(P, 0)], [round(v[0], 1) for v in R.whirl(P, 1e5)])
W('RO_T5_plain_beam', M.modal('RO_T5_plain_beam', 'Plain shaft, beams', 'beam', speeds=[0, 100000]))
W('RO_T6_plain_solid', M.modal('RO_T6_plain_solid', 'Plain shaft, solid', 'solid', hx=.5, nc=4, speeds=[0, 100000], nm=6))
R.SEC = S0
W('RO_T7_solid_modes', M.modal('RO_T7_solid_modes', 'Rotor test, solid, 60 modes', 'solid', hx=.7, nc=4, speeds=[0, 100000], nm=6).replace('MODOPT,QRDAMP,20', 'MODOPT,QRDAMP,60'))
