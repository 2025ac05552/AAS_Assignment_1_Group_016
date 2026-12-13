import sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from planning.plan_generator import ordered_modules
from scheduling.schedule_generator import weekly_capacity

class PlanningLogicTests(unittest.TestCase):
    def test_prerequisite_is_before_dependent(self):
        catalogue=[{'module_id':'A','skills':['A'],'prerequisites':[],'duration_hours':1},{'module_id':'B','skills':['B'],'prerequisites':['A'],'duration_hours':1}]
        ordered,uncovered=ordered_modules(['B'],catalogue)
        self.assertEqual([x['module_id'] for x in ordered],['A','B'])
        self.assertEqual(uncovered,[])
    def test_unknown_skill_is_reported(self):
        ordered,uncovered=ordered_modules(['Unknown'],[])
        self.assertEqual(ordered,[])
        self.assertEqual(uncovered,['Unknown'])
    def test_prerequisites_are_not_counted_as_skill_coverage(self):
        catalogue=[
            {'module_id':'PRE','skills':['Linux'],'prerequisites':[],'duration_hours':1},
            {'module_id':'TARGET','skills':['Kubernetes'],'prerequisites':['PRE'],'duration_hours':1}
        ]
        ordered, uncovered=ordered_modules(['Kubernetes','Docker'],catalogue)
        self.assertEqual([x['module_id'] for x in ordered],['PRE','TARGET'])
        self.assertEqual(uncovered,['Docker'])

    def test_skill_matching_is_case_insensitive_but_not_semantically_broad(self):
        catalogue=[{'module_id':'API','skills':['REST APIs'],'prerequisites':[],'duration_hours':1}]
        ordered, uncovered=ordered_modules(['rest apis','Microservices'],catalogue)
        self.assertEqual([x['module_id'] for x in ordered],['API'])
        self.assertEqual(uncovered,['Microservices'])

    def test_leave_reduces_week_capacity(self):
        schedules=[{'employee_id':'E1','effective_from':'2026-12-01','available_learning_hours_per_week':10,'working_days':['Monday','Tuesday','Wednesday','Thursday','Friday']}]
        leaves=[{'employee_id':'E1','approval_status':'approved','start_date':'2026-12-14','end_date':'2026-12-14'}]
        cap,parts=weekly_capacity('E1',__import__('datetime').date(2026,12,14),schedules,leaves,[],True)
        self.assertEqual(cap,8)
        self.assertEqual(parts['leave_reduction'],2)
    def test_workload_event_reduces_capacity_and_never_goes_negative(self):
        schedules=[{'employee_id':'E1','effective_from':'2026-12-01','available_learning_hours_per_week':3,'working_days':['Monday','Tuesday','Wednesday','Thursday','Friday']}]
        events=[{'employee_id':'E1','start_date':'2027-01-04','end_date':'2027-01-08','learning_capacity_change_hours':-5}]
        cap,parts=weekly_capacity('E1',__import__('datetime').date(2027,1,4),schedules,[],events,True)
        self.assertEqual(cap,0)
        self.assertEqual(parts['event_adjustment'],-5)

    def test_unapproved_leave_does_not_reduce_capacity(self):
        schedules=[{'employee_id':'E1','effective_from':'2026-12-01','available_learning_hours_per_week':10,'working_days':['Monday','Tuesday','Wednesday','Thursday','Friday']}]
        leaves=[{'employee_id':'E1','approval_status':'pending','start_date':'2026-12-14','end_date':'2026-12-14'}]
        cap,_=weekly_capacity('E1',__import__('datetime').date(2026,12,14),schedules,leaves,[],True)
        self.assertEqual(cap,10)

if __name__=='__main__': unittest.main()
