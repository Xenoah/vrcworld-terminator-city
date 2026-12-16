"""Measure pixel regression between two directly rendered sets at identical poses."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image
a=argparse.ArgumentParser();a.add_argument('baseline',type=Path);a.add_argument('candidate',type=Path);s=a.parse_args()
measure=[]
for shot in sorted(s.candidate.glob('shot*.png')):
    ref=s.baseline/shot.name
    before=np.asarray(Image.open(ref).convert('RGB'),dtype=float);after=np.asarray(Image.open(shot).convert('RGB'),dtype=float)
    d=np.abs(before-after)
    measure.append(dict(file=ref.name,width=d.shape[1],height=d.shape[0],mean_absolute_error_255=round(float(d.mean()),5),
      max_absolute_error_255=int(d.max()),fraction_changed_over_4_255=round(float((d.max(axis=2)>4).mean()),7)))
assert measure
print(json.dumps(measure,indent=2))
