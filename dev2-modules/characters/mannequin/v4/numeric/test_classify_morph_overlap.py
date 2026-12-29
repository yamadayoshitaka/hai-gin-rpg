"""Offline regression tests for fail-closed anatomical overlap triage."""
import unittest
from copy import deepcopy
from classify_morph_overlap import classify, priority


def fixture():
    return {
        'sha256': 'example', 'overlap_pairs': 3,
        'per_control': {
            'eye': {'group': 'eyes'}, 'nose': {'group': 'nose'},
            'body': {'group': 'torso'}, 'body2': {'group': 'torso'}},
        'overlap_pairs_by_group': {'eyes/torso': 1, 'eyes/nose': 1, 'torso/torso': 1},
        'top_overlap_pairs': [
            {'controls': ['eye', 'body'], 'shared_vertices': 4},
            {'controls': ['eye', 'nose'], 'shared_vertices': 2},
            {'controls': ['body', 'body2'], 'shared_vertices': 10}],
    }


class TriageTests(unittest.TestCase):
    def test_priority_is_symmetric(self):
        self.assertEqual(priority('eyes', 'torso'), priority('torso', 'eyes'))

    def test_expected_counts_and_no_approval(self):
        result = classify(fixture())
        self.assertEqual(result['total_overlap_pairs'], 3)
        self.assertEqual(result['triage_counts'], {
            'high_cross_anatomical_region': 1,
            'review_facial_cross_region': 1,
            'review_expected_or_boundary': 1})
        self.assertFalse(result['approval'])

    def test_bad_group_count_rejected(self):
        data = fixture()
        data['overlap_pairs'] = 4
        with self.assertRaises(ValueError):
            classify(data)

    def test_unknown_control_rejected(self):
        data = fixture()
        data['top_overlap_pairs'][0]['controls'][0] = 'missing'
        with self.assertRaises(ValueError):
            classify(data)

    def test_bad_vertex_count_rejected(self):
        data = fixture()
        data['top_overlap_pairs'][0]['shared_vertices'] = 0
        with self.assertRaises(ValueError):
            classify(data)

    def test_invalid_group_pair_rejected(self):
        data = fixture()
        data['overlap_pairs_by_group']['invalid'] = 1
        with self.assertRaises(ValueError):
            classify(data)


if __name__ == '__main__':
    unittest.main()
