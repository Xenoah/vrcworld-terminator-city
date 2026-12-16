"""Search exact planar duplicates in the static canonical batches."""
from pathlib import Path
import json,sys
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from runtime import read
def inspect(buf,b,path):
    report=[]
    for meta in b['mesh']:
        m=meta['mat']['id']
        (v,n,c,uv),t=read(buf,meta,False)
        _,idx,count=np.unique(np.sort(t,axis=1),axis=0,return_index=True,return_counts=True)
        dup=int(np.sum(count-1))
        if dup:
            tri=t[idx[count>1]]
            report.append([path,m,dup,v[tri[0]].mean(0).round(3).tolist()])
    for kid in b['kids']:report+=inspect(buf,kid,path+'/'+kid['name'])
    return report
if __name__=='__main__':
    s=(root/'working/world.bin').read_bytes()
    doc=json.loads((root/'working/world.json').read_text())
    data=[q for b in doc['nodes'] for q in inspect(s,b,b['name'])]
    print(sum(q[2] for q in data),'identical triangles');print(*data[:42],sep='\n')
