"""Triage measured V4 morph overlaps by anatomical control group; not approval."""
import json
import argparse
from collections import Counter
from pathlib import Path

FACIAL = {'eyes', 'nose', 'mouth', 'eyebrows', 'ears', 'chin', 'cheek', 'forehead'}
DISTAL = {'torso', 'hip', 'stomach', 'buttocks'}

def classify(report):
    controls = report['per_control']
    rows = []
    for pair in report['top_overlap_pairs']:
        left, right = pair['controls']
        a, b = controls[left]['group'], controls[right]['group']
        if (a in FACIAL and b in DISTAL) or (b in FACIAL and a in DISTAL):
            risk = 'high_cross_anatomical_region'
        elif a in FACIAL and b in FACIAL and a != b:
            risk = 'review_facial_cross_region'
        else:
            risk = 'review_expected_or_boundary'
        rows.append({**pair, 'triage': risk})
    counts = Counter()
    for groups, n in report['overlap_pairs_by_group'].items():
        a, b = groups.split('/')
        if (a in FACIAL and b in DISTAL) or (b in FACIAL and a in DISTAL):
            counts['high_cross_anatomical_region'] += n
        elif a in FACIAL and b in FACIAL and a != b:
            counts['review_facial_cross_region'] += n
        else:
            counts['review_expected_or_boundary'] += n
    return {'source_sha256': report['sha256'], 'total_overlap_pairs': report['overlap_pairs'],
            'triage_counts': dict(counts), 'top_pairs_triage': rows, 'approval': False,
            'note': 'Group heuristic only; anatomical masks required before defect verdict.'}

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input')
    parser.add_argument('output')
    args = parser.parse_args()
    Path(args.output).write_text(json.dumps(classify(json.loads(Path(args.input).read_text())),
                                           ensure_ascii=False, indent=2), encoding='utf-8')
