import unittest
from collections import Counter
from concept_library import definitions,select,ARCHITECTURE,OBJECTS
from building_layout import validate
from castle_design_validate import validate as castle_validate

class ConceptLibraryTests(unittest.TestCase):
    def test_all_candidates_and_distinct_ids(self):
        rows=list(definitions())
        self.assertEqual(len(rows),110)
        self.assertEqual(len({j["id"] for j,s in rows}),110)
        self.assertEqual(Counter(j["concept_group"] for j,s in rows),{k:10 for k in [*ARCHITECTURE,*OBJECTS]})
        for job,spec in rows:
            self.assertEqual(job["id"],spec["id"])
            if job["kind"]=="building":
                self.assertGreater(validate(spec)["openings"],0)
            elif job["kind"]=="castle_design":
                self.assertEqual(castle_validate(spec),[])
            else:
                self.assertIn(spec["family"],OBJECTS)
                self.assertIn(spec["index"],range(10))
    def test_target_group(self):
        self.assertEqual(len(select("concept-all")),110)
        self.assertEqual(len(select("concept-house")),10)
        self.assertEqual(len(select("concept-castle-04")),1)
        self.assertEqual(len(select("concept-garden")),10)
        self.assertEqual(select("concept-unknown"),[])
    def test_architecture_dimensions_and_profiles(self):
        for family in ARCHITECTURE:
            rows=select("concept-"+family)
            if family=="castle":
                self.assertEqual(len({(s["concept"]["spire_height"],s["concept"]["spire_sides"]) for _,s in rows}),10)
                self.assertEqual(len({str(s["floors"]) for _,s in rows}),1)
            else:
                self.assertEqual(len({(tuple(s["footprint"]),s["roofPitch"],s["windowSpacing"]) for _,s in rows}),10)

if __name__=="__main__":unittest.main()
