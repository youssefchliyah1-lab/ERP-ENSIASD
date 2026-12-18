import unittest, importlib.util
from pathlib import Path
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('validation',root/'addons/ensiasd_school/models/validation.py')
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)

E=[{'id':'E1','weight':50,'assessments':[('a',40),('b',60)]},
   {'id':'E2','weight':50,'assessments':[('c',40),('d',60)]}]
def normal(a,b):
    return {x:('present',n) for x,n in zip('abcd',[a,a,b,b])}
def results(values):
    return {i:('validated' if n>=12 else 'failed',n) for i,n in enumerate(values)}
class Rules(unittest.TestCase):
    def test_exact_threshold(self): self.assertEqual(v.calculate_module(E,normal(6,18))['status'],'validated')
    def test_low_element(self):
        s=v.calculate_module(E,normal(5,20))
        self.assertEqual(s['normal'],12.5);self.assertEqual(s['status'],'retake_pending')
        self.assertEqual(s['eligible_elements'],['E1'])
    def test_after_retake_initial_above_12(self):
        s=v.calculate_module(E,normal(5,20),{'E1':('scored',13)})
        self.assertEqual(s['final'],12.5);self.assertEqual(s['status'],'validated')
    def test_retake_cap(self):
        s=v.calculate_module(E,normal(9,10),{'E1':('scored',14),'E2':('scored',15)})
        self.assertEqual(s['final'],12);self.assertEqual(s['status'],'validated')
    def test_retake_no_penalty(self):
        s=v.calculate_module(E,normal(10,11),{'E1':('scored',8),'E2':('scored',8)})
        self.assertEqual(s['final'],10.5);self.assertEqual(s['status'],'failed')
    def test_unexcused(self):
        n=normal(8,8);n['a']=('unexcused',None)
        s=v.calculate_module(E,n);self.assertFalse(s['eligible']);self.assertEqual(s['status'],'failed');self.assertEqual(s['normal'],6.4)
    def test_excused(self):
        n=normal(12,14);n['a']=('excused',None)
        s=v.calculate_module(E,n,{'E1':('scored',13)})
        self.assertIsNone(s['normal']);self.assertEqual(s['final'],12);self.assertEqual(s['status'],'validated')
    def test_missing(self):
        n=normal(14,14);del n['a']
        s=v.calculate_module(E,n);self.assertEqual(s['status'],'pending');self.assertFalse(s['eligible'])
    def test_only_failed_elements_repeat(self):
        s=v.calculate_module(E,normal(10,16),{'E1':('scored',0)})
        # Normal is 13, min normal is 10: already valid; no retake.
        self.assertEqual(s['status'],'validated');self.assertFalse(s['eligible'])
    def test_eligible_one_element(self):
        s=v.calculate_module(E,normal(7,16),{'E1':('scored',15)})
        self.assertEqual(s['eligible_elements'],['E1']);self.assertEqual(s['elements_effective']['E2'],16)
    def test_missing_retakes(self):self.assertEqual(v.calculate_module(E,normal(10,10),{'E1':('scored',15)})['status'],'retake_pending')
    def test_no_show_known(self):
        s=v.calculate_module(E,normal(9,10),{'E1':('not_taken',None),'E2':('not_taken',None)})
        self.assertEqual(s['final'],9.5);self.assertEqual(s['status'],'failed')
    def test_year_three_failed(self):
        a=results([10,10,10]+[15]*7);self.assertEqual(v.period_result(a.keys(),a,'1')['decision'],'validated')
    def test_year_four_failed(self):
        a=results([10]*4+[17]*6);self.assertEqual(v.period_result(a.keys(),a,'2')['decision'],'failed')
    def test_year_minimum(self):
        a=results([7]+[16]*9);self.assertEqual(v.period_result(a.keys(),a,'1')['decision'],'failed')
    def test_s5_two_failed(self):
        a=results([10,10,16,16,16]);self.assertEqual(v.period_result(a.keys(),a,'3')['decision'],'validated')
    def test_s5_three_failed(self):
        a=results([10,10,10,17,17]);self.assertEqual(v.period_result(a.keys(),a,'3')['decision'],'failed')
    def test_missing_module(self):
        a=results([15,15]);self.assertEqual(v.period_result([0,1,2],a,'1')['decision'],'pending')
    def test_mean_exact(self):
        a=results([8,16]);self.assertEqual(v.period_result(a.keys(),a,'1')['decision'],'validated')
    def test_validation_depends_on_status_not_only_note(self):
        a={0:('failed',13),1:('validated',15),2:('failed',13),3:('failed',13)}
        self.assertEqual(v.period_result(a.keys(),a,'3')['decision'],'failed')
if __name__=='__main__':unittest.main(verbosity=2)
