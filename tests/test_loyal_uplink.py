# SPDX-License-Identifier: GPL-3.0-only
from fractions import Fraction
import json
import unittest

from references.loyal_swarm import uplink as u


def flow(loads,rate):
    """Standalone reference. Advance all remaining clients by one completion event."""
    active = list(map(Fraction,loads))
    elapsed = 0
    while active:
        share = min(Fraction(u.PORT,len(active)),Fraction(rate))
        step = min(x/share for x in active)
        elapsed += step
        active = [x-step*share for x in active if x>step*share]
    return elapsed*rate*u.PORT


class UplinkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((u.p.seek.EVIDENCE/'swarm/uplink.json').read_bytes())

    def test_equal_shares_and_partial_saturation(self):
        for loads in ([5],[5,7],[3,3,7],[3,5,7,9],[5,5,5,5]):
            for rate in (1,249,250,251,333,334,500,700,1000):
                self.assertEqual(u.shared_cost(loads,rate),flow(loads,rate))
            self.assertEqual(u.shared_cost(loads,250),max(loads)*u.PORT)
            self.assertEqual(u.shared_cost(loads,1000),sum(loads)*u.PORT)
        self.assertEqual(u.sensitivity([1,1,1,1],2)['first_nonwinning_mbps'],500)
        self.assertIsNone(u.sensitivity([1,1,1,1],5)['first_nonwinning_mbps'])
        for loads,rate in (([],100),([1]*5,100),([0],1),([True],1),([1],0),([2],1001)):
            with self.assertRaises(ValueError):
                u.shared_cost(loads,rate)

    def test_native_baselines(self):
        self.assertEqual(self.doc['inputs'],{**u.p.PINS,**u.PINS})
        self.assertFalse(self.doc['console_qualified'])
        self.assertEqual(self.doc['rates_mbps'],list(u.RATES))
        for panel,name in zip(self.doc['panels'],u.p.NAMES,strict=True):
            self.assertEqual(panel['name'],name)
            self.assertEqual(self.doc['raw_receipts'][name],u.r.RECEIPTS[name])
            ref, = (d for d in u.p.pin('residency/replay.json')['panels'] if d['name']==name)
            self.assertEqual(panel['accepted_chain_sha256'],ref['accepted_chain_sha256'])
            serial,wave,page,cases = u.sources(name)
            for key,n in [('first_four',4),('full',len(cases))]:
                sample = panel[key]
                jobs = serial['jobs'][:n]
                self.assertEqual(sample['jobs'],n)
                self.assertEqual(sample['predictions'],sum(j['output'] for j in jobs))
                self.assertEqual(sample['executed_feedback'],sum(j['executed'] for j in jobs))
                self.assertEqual(sample['exact'],sum(j['grade']=='pass' for j in jobs))
                self.assertEqual(sample['correct_declines'],sum(j['grade']=='pass' and not c.tool
                                 for j,c in zip(jobs,cases[:n],strict=True)))
                for label,doc,plan in [('wave',wave,'grouped'),('serial',serial,'release')]:
                    actual = sample['routes'][label]['lanes'][0]
                    total = doc['prefix_expert_bytes']+sum(j['decode']['expert_bytes'] for j in doc['jobs'][:n])
                    if label=='wave':
                        total += sum(g['suffixes']['expert_bytes'] for g in wave['groups'][:n//4])
                    else:
                        total += sum(j['prefill']['expert_bytes'] for j in jobs)
                    self.assertEqual(actual['logical'],total)
                    if key=='full':
                        self.assertEqual(actual['order_sha256'],page[plan]['reference']['u32_misses_sha256'])
                        self.assertEqual(actual['page_cold'],page[plan]['fixed_slots'][0]['missed_bytes'])

    def test_conservation_and_partition(self):
        for panel in self.doc['panels']:
            for key in ('first_four','full'):
                sample = panel[key]
                routes = sample['routes']
                base = routes['wave']['lanes'][0]
                self.assertEqual(set(routes),{k for k,_,_ in u.designs(sample['jobs'])})
                for label,grouped,count in u.designs(sample['jobs']):
                    lanes = routes[label]['lanes']
                    self.assertEqual(routes[label]['grouped'],grouped)
                    self.assertEqual(len(lanes),count)
                    assigned = []
                    for row in lanes:
                        assigned.extend(range(row['start'],row['start']+row['jobs']))
                        self.assertEqual(row['prefix'],base['prefix'])
                        self.assertEqual(row['logical']%u.r.SLOT,0)
                        self.assertLessEqual(row['compulsory'],row['page_lru'])
                        self.assertLessEqual(row['page_lru'],row['page_cold'])
                    self.assertEqual(assigned,list(range(sample['jobs'])))
                    self.assertEqual(routes[label]['model'],u.model(lanes,base))
                for profile in ('logical','page_lru'):
                    self.assertEqual(sample['minima'][profile],u.bands(routes,profile))
            first = panel['full']['routes']['one_wave_each']['lanes'][0]
            self.assertEqual(first,panel['first_four']['routes']['wave']['lanes'][0])


if __name__=='__main__':
    unittest.main()
