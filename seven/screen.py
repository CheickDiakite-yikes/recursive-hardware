"""Exploratory only. Run python3 -B -m seven.screen with Z3 4.15.5 available.

Only the first twelve patterns per size are queried. Eight-second timeouts
are unresolved. No theorem relies on these results.
"""
from itertools import combinations,combinations_with_replacement,permutations
from bridge.stage_solver import formula
import subprocess,sys,time
def graphs(n,k):
 seen=set()
 for number in range(min(n,k*(k-1)//2),-1,-1):
  for edges in combinations(combinations(range(k),2),number):
   for loop in combinations_with_replacement(range(k),n-number):
    graph=tuple(sorted(edges+tuple((a,a)for a in loop)))
    if len(set(sum(graph,())))!=k or graph in seen:continue
    seen.update(tuple(sorted(tuple(sorted((p[a],p[b]))) for a,b in graph)) for p in permutations(range(k)))
    yield graph
for k in (4,5):
 for i,e in enumerate(graphs(7,k)):
  if i>=12:break
  st=time.time()
  s='\n'.join(formula(e,False))+'\n'
  z=subprocess.run(['z3','-T:8','-in'],input=s+'(get-value (d0 d1 d2 d3 d4 d5 d6 b0 b1 b2 b3 b4 b5 b6))\n',text=True,capture_output=True)
  print(k,i,round(time.time()-st,2),e,z.stdout.splitlines()[0],flush=True)
  if z.stdout.startswith('sat'):
   print(z.stdout);sys.exit()
