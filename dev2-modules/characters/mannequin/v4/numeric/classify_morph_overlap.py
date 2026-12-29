"""Fail-closed triage of measured morph overlap pairs (never quality approval).

Input is the *aggregate* real-GLB audit JSON, not a GLB itself.
Group-name heuristics only determine inspection priority, not mesh defects.
"""
import argparse
import json
from collections import Counter
from pathlib import Path

FACIAL = frozenset(('eyes', 'nose', 'mouth', 'eyebrows', 'ears',
                    'chin', 'cheek', 'forehead'))
DISTAL = frozenset(('torso', 'hip', 'stomach', 'buttocks'))


def priority(left, right):
    if (left in FACIAL and right in DISTAL) or (right in FACIAL and left in DISTAL):
        return 'high_cross_anatomical_region'
    if left in FACIAL and right in FACIAL and left != right:
        return 'review_facial_cross_region'
    return 'review_expected_or_boundary'


def classify(report):
    if not isinstance(report, dict) or not isinstance(report.get('per_control'), dict):
        raise ValueError('per_control must be a mapping')
    controls = report['per_control']
    groups = report.get('overlap_pairs_by_group')
    pairs = report.get('top_overlap_pairs')
    total = report.get('overlap_pairs')
    if not isinstance(groups, dict) or not isinstance(pairs, list):
        raise ValueError('missing overlap summaries')
    if type(total) is not int or total < 0:
        raise ValueError('overlap_pairs must be a nonnegative integer')
    counts = Counter()
    for label, count in groups.items():
        parts = label.split('/')
        if len(parts) != 2 or not all(parts):
            raise ValueError('invalid group pair: ' + str(label))
        if type(count) is not int or count < 0:
            raise ValueError('invalid count for ' + label)
        counts[priority(*parts)] += count
    if sum(counts.values()) != total:
        raise ValueError('group counts do not match total overlap_pairs')
    rows = []
    for pair in pairs:
        names = pair.get('controls', [])
        if len(names) != 2 or any(name not in controls for name in names):
            raise ValueError('unknown control in top_overlap_pairs')
        if type(pair.get('shared_vertices')) is not int or pair['shared_vertices'] <= 0:
            raise ValueError('invalid shared vertex count')
        left, right = (controls[name].get('group') for name in names)
        if not isinstance(left, str) or not isinstance(right, str):
            raise ValueError('missing control group')
        rows.append({**pair, 'triage': priority(left, right)})
    return {'source_sha256': report.get('sha256'), 'total_overlap_pairs': total,
            'triage_counts': dict(counts), 'top_pairs_triage': rows,
            'approval': False, 'note': 'Group heuristic only; anatomical masks required.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(classify(json.loads(args.input.read_text(encoding='utf-8'))),
                                      ensure_ascii=False, indent=2), encoding='utf-8')
