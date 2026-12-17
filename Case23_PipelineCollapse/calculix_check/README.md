# L23 CalculiX pre-check (CalculiX 2.21, Claude's workspace, 15 Dec 2026)
Pipe R2 of Xu et al. 2022 (D 101.95, t 2.91, f0 0.216 %), the same mesh rules as pipe_collapse.py.
- ccx_LIN.inp: linear run (C3D8I, p = 1 MPa). Minor axis -9.13e-3 mm (inward), major axis +1.70e-3 mm (outward),
  45 deg point inward -> face P4 is the outer face and +P pushes inwards.
- q20.py writes q20_LBA.inp (C3D20R, 2 x 16 x 40): LBA eigenvalue 1 = 14.31 MPa, n = 2 (minor axis in, major out).
  CalculiX *BUCKLE treats the pressure as a dead load; for n = 2 that is 4/3 x the hydrostatic (follower) value
  (10.8 MPa with the mean diameter), so the result agrees. C3D8I in CalculiX gave false n = 4 modes at 0.81 MPa
  (C3D8 17.8, C3D8R 13.9 MPa), so CalculiX C3D8I is not used for buckling.
- q20_NL.inp: NLGEOM, Ramberg-Osgood (Xu eq 6), load control to 9.6 MPa: last converged 0.8123 x 9.6 = 7.80 MPa
  (test 8.55, Xu FE 8.65, DNV eq 5.11 7.80 MPa). Run time 6.7 min.
- (run 1 follow-up) LBA C3D20R, plane round-held ends, effect of the model length (eigenvalue x 3/4 / pel):
  R9 10 D 1.361, 10 D without the plane-end equations 1.093, 20 D 1.035; R2 1.088 / 1.047 / 1.030.
  -> the 10 D model with plane ends is too stiff for thin pipes; run 2 uses the test lengths / 20 D.
