import unittest,tempfile,sys
from pathlib import Path
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from studio_cache import shot_key
class PerformanceDependency(unittest.TestCase):
 def test_only_referenced_score_invalidates(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); (p/'open.png').write_bytes(b'open');(p/'closed.png').write_bytes(b'closed')
   film={'_project_dir':d,'props':{'tin':{'image':'open.png','variants':{'closed':'closed.png'}}},'performances':{'grasp':{'start':1},'elsewhere':{'start':3}}}
   hero={'start':0,'end':1,'performance':'grasp','items':{'tin':{}}};idle={'start':0,'end':1}
   key=lambda sh:shot_key(film,sh,[],[0.],0,1,640,360,'test',None)
   old0,old1=key(hero),key(idle)
   film['performances']['elsewhere']['start']=4
   self.assertEqual(key(hero),old0);self.assertEqual(key(idle),old1)
   (p/'closed.png').write_bytes(b'new-paint')
   self.assertNotEqual(key(hero),old0);self.assertEqual(key(idle),old1)
   mid=key(hero);film['performances']['grasp']['start']=2
   self.assertNotEqual(key(hero),mid);self.assertEqual(key(idle),old1)
   with self.assertRaisesRegex(ValueError,'unresolved performance'):
    key({**hero,'performance':'absent'})
if __name__=='__main__':unittest.main()
