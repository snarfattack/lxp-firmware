import sys;sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from fd2 import *
A,B,m,ch=load();inv={**{v:k for k,v in m.items()},**{v[0]:k for k,v in ch.items()}}
def diff(x,y):
    a=[(i[1],hex(i[0])+' '+i[2]) for i in A[0][x]];b=[(i[1],hex(i[0])+' '+i[2]) for i in B[0][y]]
    s=difflib.SequenceMatcher(None,[i[0] for i in a],[i[0] for i in b],autojunk=False)
    for g in s.get_grouped_opcodes(4):
        print('  @@')
        for t,i,j,k,l in g:
            if t=='equal':
                for q in b[k:l]:print('    ',q[1])
            else:
                for q in a[i:j]:print('  5-',q[1])
                for q in b[k:l]:print('  6+',q[1])
for r in sys.argv[1:]:
    v,f=r.split(':');f=int(f,16)
    if v=='d':
        y=ch[f][0] if f in ch else m[f];print('#### T05',hex(f),'T06',hex(y),'callers5',[(hex(c[0]),hex(c[1])) for c in sorted(A[1][f])][:12],'callers6',[(hex(c[0]),hex(c[1])) for c in sorted(B[1][y])][:12]);diff(f,y)
    else:
        S=A if v=='5' else B
        print('#### T0'+v,hex(f),'same' if (f in m if v=='5' else f in m.values()) else '','other',hex((m.get(f) or ch.get(f,(0,))[0]) if v=='5' else inv.get(f,0)),'callers',[(hex(c[0]),hex(c[1])) for c in sorted(S[1][f])][:15])
        for a,t,o in S[0][f]:print('   ',hex(a),o)
