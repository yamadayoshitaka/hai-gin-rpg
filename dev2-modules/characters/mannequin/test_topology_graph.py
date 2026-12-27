import unittest
from body_parameters import profile
from topology_base import graph,validate_graph
class TopologyGraphTests(unittest.TestCase):
 def test_connected_for_both_sexes(self):
  for sex in ("female","male"):
   nodes,edges=graph(profile(sex))
   self.assertEqual(validate_graph(nodes,edges)["components"],1)
   self.assertIn("shoulder.L",nodes)
   self.assertIn("ankle.R",nodes)
 def test_detect_disconnected(self):
  nodes,edges=graph(profile("female"))
  with self.assertRaises(ValueError):validate_graph(nodes,edges[:-1])
if __name__=="__main__":unittest.main()
