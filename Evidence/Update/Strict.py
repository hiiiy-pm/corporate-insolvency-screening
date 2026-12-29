"""Read an improvement test from Audit.py in a fresh interpreter."""
import sys,json
from ortools.sat.python import cp_model
checks=json.load(sys.stdin)
m=cp_model.CpModel()
x=[m.new_bool_var('')for _ in checks[0][0]]
for coeff,op,rhs in checks:
 lhs=cp_model.LinearExpr.weighted_sum(x,coeff)
 m.add(lhs==rhs if op=='=' else lhs<=rhs if op=='<=' else lhs>=rhs)
s=cp_model.CpSolver()
s.parameters.num_search_workers=1
s.parameters.max_time_in_seconds=60
assert m.validate()==''
state=s.solve(m)
print(s.status_name(state))
