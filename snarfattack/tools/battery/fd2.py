"""Compare the LifePower4 V2 images Z02T05 and Z02T06 function by function. See ../../battery-lp4v2-z02t05-z02t06.md."""
import struct,re,difflib,collections,pickle,sys,os
from capstone import *
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS)
B0=0x20000
HERE=os.path.dirname(os.path.abspath(__file__));PKL=os.path.join(HERE,'fd2.pkl')
try:raw={k:open(os.environ['LP4V2_'+k],'rb').read() for k in('T05','T06')}
except KeyError as e:sys.exit('set %s to the image file'%e)
def funcs(d):
    N=B0+len(d); W=lambda a:struct.unpack_from('<I',d,a-B0)[0]
    calls=collections.defaultdict(set); code={}
    work=[W(a)&~1 for a in range(B0+4,B0+0x1c0,4) if W(a)&1 and B0+0x100<W(a)<N]
    while work:
        f=work.pop()
        if f in code: continue
        st=[f];body={};code[f]=None
        while st:
            a=st.pop();lastcmp=None
            while a not in body and B0+0x100<=a<N-2:
                i=next(md.disasm(d[a-B0:a-B0+4],a),None)
                if not i: break
                m,o=i.mnemonic,i.op_str;t=o;v=None;nxt=a+i.size
                if m=='cmp' and '#' in o: lastcmp=int(o.split('#')[1],0)
                if m=='bl':
                    c=int(o[1:],0);calls[c].add((f,a));work.append(c);t='FN'
                elif re.match(r'b(eq|ne|cs|hs|lo|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)?(\.w)?$',m) or m in('cbz','cbnz'):
                    st.append(int(o.split('#')[1],0));t=o.split('#')[0]+'L'
                elif m.startswith('ldr') and '[pc' in o and '#' in o:
                    p=((a+4)&~3)+int(o.split('#')[1].rstrip(']'),0)
                    if p+4<=N:
                        v=W(p);ram=0x1fff8000<=v<0x20030000;rom=B0<=v<N
                        t=o.split(',')[0]+' ='+('RAM' if ram else 'ROM' if rom else hex(v))
                        if rom and v&1: work.append(v&~1)
                elif m in('tbb','tbh'):
                    n=(lastcmp or 0)+1;w=1 if m=='tbb' else 2
                    for k in range(n):
                        e=d[nxt-B0+k] if w==1 else struct.unpack_from('<H',d,nxt-B0+2*k)[0]
                        st.append(nxt+2*e)
                body[a]=(m+' '+t,m+' '+o+(' ; ='+hex(v) if v is not None else ''));a=nxt
                if m in('b','b.w','bx','tbb','tbh') or(m.startswith('pop') and 'pc' in o)or(m.startswith('ldr') and o.startswith('pc')):break
        code[f]=[(a,)+body[a] for a in sorted(body)]
    return code,calls
def load(): return pickle.load(open(PKL,'rb'))
if __name__=='__main__':
    print('bootloader part identical:',raw['T05'][:0x10000]==raw['T06'][:0x10000], sum(x!=y for x,y in zip(raw['T05'][:0x10000],raw['T06'][:0x10000])),'bytes differ')
    A=funcs(raw['T05'][0x10000:]);B=funcs(raw['T06'][0x10000:]);ca,cb=A[0],B[0]
    ia=collections.defaultdict(list);ib=collections.defaultdict(list)
    for f in sorted(ca):ia['\n'.join(x[1] for x in ca[f])].append(f)
    for f in sorted(cb):ib['\n'.join(x[1] for x in cb[f])].append(f)
    m={}
    for k in ia:
        if len(ia[k])==len(ib.get(k,[])):m.update(zip(ia[k],ib[k]))
    used=set(m.values());ra=[f for f in sorted(ca) if f not in m];rb=[f for f in sorted(cb) if f not in used];P=[]
    for x in ra:
        for y in rb:
            la,lb=len(ca[x]),len(cb[y])
            if min(la,lb)<4 or min(la,lb)/max(la,lb)<.3:continue
            s=difflib.SequenceMatcher(None,[i[1] for i in ca[x]],[i[1] for i in cb[y]],autojunk=False)
            if s.quick_ratio()>.5:
                r=s.ratio()
                if r>.5:P.append((r,x,y))
    ch={};uy=set()
    for r,x,y in sorted(P,reverse=True):
        if x not in ch and y not in uy:ch[x]=(y,r);uy.add(y)
    pickle.dump((A,B,m,ch),open(PKL,'wb'))
    print(len(ca),len(cb),'identical',len(m));print('CHANGED (T05 T06 ratio lenA lenB)')
    for x in sorted(ch):print(hex(x),hex(ch[x][0]),'%.2f'%ch[x][1],len(ca[x]),len(cb[ch[x][0]]))
    print('ONLY05',[(hex(f),len(ca[f])) for f in ra if f not in ch]);print('ONLY06',[(hex(f),len(cb[f])) for f in rb if f not in uy])
