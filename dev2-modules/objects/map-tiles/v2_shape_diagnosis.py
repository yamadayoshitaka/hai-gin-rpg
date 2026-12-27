#!/usr/bin/env python3
"""Fail-closed, candidate-specific shape-repair plans from recorded real-render review.
Rules are hypotheses, NOT AI vision judgments; new image inspection remains required.
"""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--backlog',type=Path,required=True)
p.add_argument('--lane',required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args()
b=json.loads(a.backlog.read_text())
rules={
 'terrain':(['increase_relief_and_erosion'],'flat low-relief terrain'),
 'relief':(['increase_relief_and_erosion'],'smooth featureless rock/valley forms'),
 'vegetation':(['replace_symbolic_primitives'],'symbolic plant or branch primitives'),
 'water':(['increase_relief_and_erosion'],'unnatural flat shoreline'),
 'road':(['increase_relief_and_erosion'],'uniform road and bank'),
 'transition':(['increase_relief_and_erosion'],'abrupt terrain boundaries'),
 'detail':(['replace_symbolic_primitives'],'placeholder landmark forms')}
assert a.lane in rules
actions,reason=rules[a.lane]
rows=[{'candidateId':x['proposedCandidateId'],'shapeActions':actions,'hypothesis':reason,
       'basis':'prior seven-lane real-render visual audit','aiImageInspected':False,
       'photorealApproved':False} for x in b['candidates'] if x['lane']==a.lane]
assert rows
a.output.parent.mkdir(parents=True,exist_ok=True)
a.output.write_text(json.dumps({'lane':a.lane,'candidates':rows,'photorealApproved':False,
 'status':'preliminary_geometry_repair_plan_requires_visual_review'},indent=2)+'\n')
print('SHAPE_REPAIR_PLAN',a.lane,len(rows))
