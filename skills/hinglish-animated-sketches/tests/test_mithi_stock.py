import hashlib, json, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from mithi_prepare import snapshot
from mithi_take import FRONT_SHA, clean_g2p_parts
class StockModelPrep(unittest.TestCase):
    def test_manifest_cost_and_frontend_pinned(self):
        source=json.loads((ROOT/'assets'/'mithi-edge-stock.manifest.json').read_text())
        self.assertEqual(next(x['sha256'] for x in source['assets'] if x['file']=='front.zip'),FRONT_SHA)
        with tempfile.TemporaryDirectory() as t:
            no=Path(t)/'empty';self.assertEqual(snapshot(no),(37_727_223,47_113_262))
            self.assertFalse(no.exists())
            with self.assertRaisesRegex(ValueError,'missing'):snapshot(no,verify=True)
    def test_g2p_preserves_ipa_punctuation_and_strips_only_annotations(self):
        self.assertEqual(clean_g2p_parts(["(hi)həloʊ,(en)", "kjuːɹ!", "(hi)kəɾ"]), "həloʊ, kjuːɹ! kəɾ")
        self.assertEqual(clean_g2p_parts([]), "")
        self.assertEqual(clean_g2p_parts(["aː", "nə?"]), "aː nə?")
    def test_existing_mismatch_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'bert.onnx').write_bytes(b'not weights')
            with mock.patch('urllib.request.urlopen',side_effect=AssertionError('network unexpectedly used')):
                with self.assertRaisesRegex(ValueError,'existing file differs'):snapshot(p,True)
            self.assertEqual((p/'bert.onnx').read_bytes(),b'not weights')
if __name__=='__main__':unittest.main()
