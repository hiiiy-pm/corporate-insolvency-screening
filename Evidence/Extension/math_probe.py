from pathlib import Path
from itertools import combinations, product
from random import Random
from fractions import Fraction as F
from scipy.optimize import linprog
import numpy as np
gen=Random(2026122902)
nchecks=ntrip=nprim=nx=0
for n,k in [(5,2),(6,3),(7,3),(8,4),(9,4)]:
 L=frozenset(range(k));S=[frozenset(p) for p in combinations(range(n),k)]
 for sample in range(40):
  roots=gen.sample(S,gen.randint(1,5))
  allowed={x for x in S if any(all(i<=j for i,j in zip(sorted(x),sorted(y)))for y in roots)}
  assert L in allowed
  def canon(T,d):
   h=max(len(T-L)-d,0)
   return (L-set(sorted(L-T,reverse=True)[:h]))|set(sorted(T-L)[:h])
  for T,d in product(S,range(k+1)):
   assert (canon(T,d) in allowed)==any(len(T-P)<=d for P in allowed);nchecks+=1
  w=[gen.randint(0,50)for i in range(n)]
  def score(T):return sum(w[j]for j in T)
  z=(max(map(score,S))+score(L)+1)//2
  triples=set((len(T-P),len(T-L),len(P-L))for T in S if score(T)>=z for P in allowed)
  true={v for v in triples if not any(u!=v and all(i<=j for i,j in zip(u,v)) for u in triples)}
  D=min(i for i,j,l in triples);R=min(j for i,j,l in triples);pred=set()
  for d in range(D,R+1):
   rd=min(j for i,j,l in triples if i<=d)
   assert rd==d+min(l for i,j,l in triples if i<=d)
   pred.add((d,rd,rd-d));nprim+=1
  assert true==pred;ntrip+=1
for case in range(120):
 n=7;k=3;I=range(n);allT=[frozenset(z) for z in combinations(I,k)]
 i=0;unit=[gen.randint(0,12)for _ in I];U=set(gen.sample(list(range(1,n)),4));J={0}|set(gen.sample(list(I),gen.randint(0,n)))
 fam=gen.sample(allT,15)
 def val(s):return sum(unit[j] for j in s)
 best=1e5;opt=1e5
 for T in fam:
  if i not in T:continue
  rivals=[S for S in fam if len(S-U)==len(T-U)]
  gap=max([0]+[F(val(S)-val(T),len((S^T)&J)) for S in rivals if i not in S])
  best=min(best,gap)
  A=[];b=[]
  for S in rivals:
   A.append([int(j in S)-int(j in T)for j in I]+[0]);b.append(val(T)-val(S))
  for j in J:
   for mult in [-1,1]:
    A.append([mult*int(h==j) for h in I]+[-1]);b.append(0)
  fit=linprog([0]*n+[1],A_ub=A,b_ub=b,bounds=[(None,None) if j in J else (0,0) for j in I]+[(0,None)],method='highs')
  if fit.success:opt=min(opt,fit.fun)
  nx+=1
 assert abs(best-opt)<1e-6,(best,opt)
print('canonical queries',nchecks,'frontiers',ntrip,'budgets',nprim,'inverse random cases',120,'all rivals LPs',nx)