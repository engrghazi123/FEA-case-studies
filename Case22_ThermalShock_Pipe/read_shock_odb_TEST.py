# Case 22 (S21) - diagnostic: open SHOCK_N60.odb and print what it contains (run: abaqus python read_shock_odb_TEST.py)
from __future__ import print_function
import os
from odbAccess import openOdb
os.chdir('results_shock')
odb = openOdb('SHOCK_N60.odb', readOnly=True)
print('steps:', list(odb.steps.keys()))
st = odb.steps[list(odb.steps.keys())[0]]
print('frames:', len(st.frames), [round(f.frameValue, 3) for f in st.frames][:20])
fr = st.frames[-1]
print('field outputs:', list(fr.fieldOutputs.keys()))
for k in fr.fieldOutputs.keys():
    fo = fr.fieldOutputs[k]
    v = fo.values[0]
    print(k, 'n values', len(fo.values), 'position', v.position, 'node', getattr(v, 'nodeLabel', None), 'data', v.data)
odb.close()
