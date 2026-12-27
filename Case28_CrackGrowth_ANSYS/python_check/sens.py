import sys, json, crack2d as c
H, x0, da = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]); r = c.grow(H, da, 80, x0, 0); print(H, x0, da, 'end', r[-1], 'lowest', min((q['y'], q['x']) for q in r[:-1]), len(r)); json.dump(r, open('sens_%g_%g_%g.json' % (H, x0, da), 'w'), default=float)
