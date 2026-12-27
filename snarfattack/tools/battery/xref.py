import sys;sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from fd2 import *
A,B,m,ch=load()
for q in sys.argv[1:]:
    v,x=q.split(':');c=(A if v=='5' else B)[0];print(q,[(hex(f),hex(a),o.split(' ;')[0][:28], next((i[2] for i in b if a<i[0]<=a+6 and '[r' in i[2]),'')) for f,b in sorted(c.items()) for a,t,o in b if o.endswith('='+x)][:40])
