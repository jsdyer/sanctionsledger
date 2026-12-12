import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import world

class AggregateWorld(unittest.TestCase):
    def test_membership_counts_quoted_fields_and_no_individual_output(self):
        content=b'id,schema,name,dataset\nA,Person,Secret,"one;one;two"\nB,Vessel,Private,two\nC,Thing,Unused,"""three;optional"";one"\nD,Company,Private,excluded\n'
        total,matched,counts,pairs=world.aggregate(content,{'one':'a','two':'b','three;optional':'c'})
        self.assertEqual((total,matched),(4,3))
        self.assertEqual(counts['a'],{0:1,4:1})
        self.assertEqual(counts['b'],{0:1,2:1})
        self.assertEqual(pairs,{('a','b'):{0:1},('a','c'):{4:1}})
        self.assertNotIn('Secret',repr((counts,pairs)))

    def test_duplicates_and_invalid_headers_fail_closed(self):
        with self.assertRaises(ValueError):
            world.aggregate(b'id,wrong,dataset\na,b,c\n',{})
        with self.assertRaises(ValueError):
            world.aggregate(b'id,schema,dataset\na,b,c\na,b,c\n',{})

    def test_bad_checksum_and_regressions_are_rejected(self):
        with patch('world.catalogue',return_value=({'version':'A'},{'url':'url','size':2,'checksum':'00'}, {}, {})):
            with self.assertRaisesRegex(ValueError,'checksum'):
                world.capture({},lambda u,size:b'ab')
            with self.assertRaisesRegex(ValueError,'older'):
                world.update({'editions':[{'version':'B'}]},{})

    def test_same_day_and_same_checksum_never_duplicate_a_sample(self):
        previous={'version':'a','checksum':'h','exported':'2026-12-01T02:00:00Z'}
        prior={'editions':[previous],'sources':{}}
        with patch('world.catalogue',return_value=({'version':'b','last_export':'2026-12-01T06:00:00'},{'checksum':'h'}, {}, {})):
            result=world.update(prior,{},lambda *a:self.fail('Unexpected download'))
        self.assertEqual(len(result['editions']),1)
        self.assertEqual(result['editions'][0]['version'],'b')

    def test_saved_comparisons_consistent_with_counts(self):
        data=json.loads(world.OUTPUT.read_bytes())
        self.assertEqual(data['categories'],list(world.CATEGORIES))
        self.assertGreater(len(data['editions']),1)
        dates=[e['exported'][:10] for e in data['editions']]
        self.assertEqual(sorted(set(dates)),dates)
        for source in data['sources'].values():
            self.assertEqual(set(source),{'jurisdiction','publisher','title'})
        for e in data['editions']:
            self.assertEqual(set(e),{'version','exported','checksum','rows','covered','counts','shared'})
            self.assertGreaterEqual(e['rows'],e['covered'])
            self.assertGreaterEqual(e['covered'],e['rows']*.90)
            counts=list(e['counts'].values())
            for sid,values in e['counts'].items():
                self.assertIn(sid,data['sources'])
                self.assertEqual(len(values),len(world.CATEGORIES))
                self.assertTrue(all(type(v) is int and v>=0 for v in values))
            for a,b,*shared in e['shared']:
                self.assertTrue(0<=a<b<len(counts))
                self.assertEqual(len(shared),len(world.CATEGORIES))
                self.assertTrue(all(type(v) is int and 0<=v<=min(counts[a][k],counts[b][k]) for k,v in enumerate(shared)))
