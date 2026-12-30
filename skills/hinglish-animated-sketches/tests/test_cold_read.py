from pathlib import Path
from tempfile import TemporaryDirectory
import sys, unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import cold_read as c
class ColdRead(unittest.TestCase):
 def test_no_leaks(self):
  r='एक चाबी मिली। उसने अपनी जेब सिल दी।'.encode();h='उसने अपनी'
  self.assertNotIn('जेब',c.setup(r,h));p=c.collect(r,h,'R','no','चाबी रखना','ताला खोलना')
  self.assertNotIn(h,str(p));self.assertIn('जेब',c.reveal(r,h,p));self.assertNotIn('एक चाबी मिली',c.reveal(r,h,p))
  v=c.compare(r,p,'R','बन्द कर दी','मिली चाबी','कोई नहीं','मुस्कान');self.assertEqual(v['scope'][:10],'Text only.')
 def test_reader_saw_ending(self):
  r=b'The pilot sat down. A seatbelt buckled the plane to the seat.';a='A seatbelt'
  p=c.collect(r,a,'r','yes','rest','sleep');self.assertIn('not cold',p['eligibility'])
  with self.assertRaises(ValueError):c.compare(r,p,'OTHER','ok','a','b','c')
 def test_lock_rejects_stale_or_empty(self):
  r=b'A. B. C.';p=c.collect(r,'B.','r','unknown','a','b');self.assertIn('not cold',p['eligibility'])
  for rx,ax in [(b'Q. B. C.','B.'),(r,'C.')]:
   with self.assertRaises(ValueError):c.reveal(rx,ax,p)
  for ax in ['','A.','.', 'D.']:
   with self.assertRaises(ValueError):c.split_source(r,ax)
  with self.assertRaises(ValueError):c.collect(r,'B.','r','yes','','x')
 def test_nondestructive_writes(self):
  with TemporaryDirectory() as d:
   p=Path(d)/'one'/'name.txt';c.save(p,'old')
   with self.assertRaises(FileExistsError):c.save(p,'new')
   self.assertEqual(p.read_text(),'old')
