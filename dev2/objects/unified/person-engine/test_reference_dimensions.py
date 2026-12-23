import unittest
from multiview_dimensions import compare
def mask(w):
    return {'status':'diagnostic','boxPx':[0,0,w,99],'rows':[{'heightFraction':i/100,'widthPx':w} for i in range(101)]}
class Directions(unittest.TestCase):
    def test_legacy_side_is_not_four_direction(self):
        result=compare({f'outfit-{v}.png':mask(40) for v in ('front','side','back')})['outfit']
        self.assertFalse(result['fourDirectionComplete']);self.assertEqual(len(result['rows']),101)
    def test_four_distinct_directions(self):
        result=compare({f'{v}.png':mask(w) for v,w in [('front',40),('back',39),('left',22),('right',24)]})['outfit']
        self.assertTrue(result['fourDirectionComplete']);self.assertAlmostEqual(result['rows'][50]['depthOverHeight'],.23)
        self.assertAlmostEqual(result['rows'][50]['sideDisagreement'],.02)
    def test_missing_back_rejected(self):
        self.assertEqual(compare({'front.png':mask(40),'side.png':mask(22)})['outfit']['status'],'missing-mask')
if __name__=='__main__':unittest.main()
