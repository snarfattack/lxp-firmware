"""Disassemble the LifePower4 V2 battery-management image S02T34 (PIC18). See ../../battery-lp4v2-s02t34.md.

    s02t34.py 4fac:5306     list code from 0x4FAC up to 0x5306
    s02t34.py =3400         where a 16-bit value is loaded as two literals (low byte first)
                            (can match two unrelated byte values, and misses byte-by-byte compares: read each hit)
    s02t34.py @84c          instructions that touch RAM 0x84C (bank tracked linearly, so check each hit)
    s02t34.py w:d9de:12     12 little-endian words from flash

Straight-line sweep up to 0xD880, where the tables start. It doesn't follow branches."""
import os,re,sys
CODE_END=0xd880
def load(path):
    mem={};base=0
    for l in open(path):
        l=l.strip()
        if not l.startswith(':'):continue
        b=bytes.fromhex(l[1:]);n,a,t=b[0],b[1]<<8|b[2],b[3];d=b[4:4+n]
        if t==4:base=(d[0]<<8|d[1])<<16
        elif t==0:
            for i,x in enumerate(d):mem[base+a+i]=x
    return bytes(mem.get(i,255) for i in range(0x10000))
ALU={0x04:'DECF',0x10:'IORWF',0x14:'ANDWF',0x18:'XORWF',0x1c:'COMF',0x20:'ADDWFC',0x24:'ADDWF',0x28:'INCF',0x2c:'DECFSZ',0x30:'RRCF',0x34:'RLCF',0x38:'SWAPF',
     0x3c:'INCFSZ',0x40:'RRNCF',0x44:'RLNCF',0x48:'INFSNZ',0x4c:'DCFSNZ',0x50:'MOVF',0x54:'SUBFWB',0x58:'SUBWFB',0x5c:'SUBWF'}
ONE={0x02:'MULWF',0x60:'CPFSLT',0x62:'CPFSEQ',0x64:'CPFSGT',0x66:'TSTFSZ',0x68:'SETF',0x6a:'CLRF',0x6c:'NEGF',0x6e:'MOVWF'}
BIT={0x70:'BTG',0x80:'BSF',0x90:'BCF',0xa0:'BTFSS',0xb0:'BTFSC'}
LIT={0x08:'SUBLW',0x09:'IORLW',0x0a:'XORLW',0x0b:'ANDLW',0x0c:'RETLW',0x0d:'MULLW',0x0e:'MOVLW',0x0f:'ADDLW'}
CC={0xe0:'BZ',0xe1:'BNZ',0xe2:'BC',0xe3:'BNC',0xe4:'BOV',0xe5:'BNOV',0xe6:'BN',0xe7:'BNN'}
MISC={0:'NOP',3:'SLEEP',4:'CLRWDT',5:'PUSH',6:'POP',7:'DAW',8:'TBLRD*',9:'TBLRD*+',0xa:'TBLRD*-',0xb:'TBLRD+*',0xc:'TBLWT*',0xd:'TBLWT*+',0xe:'TBLWT*-',0xf:'TBLWT+*',
      0x10:'RETFIE',0x11:'RETFIE 1',0x12:'RETURN',0x13:'RETURN 1',0xff:'RESET'}
def dis(W,a):
    w=W(a);h=w>>8;f=w&255;ac='AB'[h&1];s=lambda n,b:n-(1<<b) if n>>(b-1) else n
    if h&0xfc in ALU:return 2,'%s %02X,%s,%s'%(ALU[h&0xfc],f,'WF'[h>>1&1],ac)
    if h&0xfe in ONE:return 2,'%s %02X,%s'%(ONE[h&0xfe],f,ac)
    if h&0xf0 in BIT:return 2,'%s %02X,%d,%s'%(BIT[h&0xf0],f,h>>1&7,ac)
    if h in LIT:return 2,'%s %02X'%(LIT[h],f)
    if h==1:return 2,'MOVLB %X'%(f&15)
    if h&0xf0==0xc0:return 4,'MOVFF %03X,%03X'%(w&0xfff,W(a+2)&0xfff)
    if h&0xf8 in(0xd0,0xd8):return 2,'%s %05X'%('RCALL' if h&8 else 'BRA',a+2+2*s(w&0x7ff,11))
    if h in CC:return 2,'%s %05X'%(CC[h],a+2+2*s(f,8))
    if h in(0xec,0xed,0xef):return 4,'%s %05X'%('GOTO' if h==0xef else 'CALL',2*(f|(W(a+2)&0xfff)<<8))
    if h==0xee:return 4,'LFSR %d,%03X'%(f>>4&3,(f&15)<<8|W(a+2)&255)
    return 2,MISC.get(w,'.dw %04X'%w)
if __name__=='__main__':
    if len(sys.argv)<2:sys.exit(__doc__)
    try:fl=load(os.environ['LP4V2_S34'])
    except KeyError as e:sys.exit('set %s to the image file'%e)
    W=lambda a:fl[a]|fl[a+1]<<8
    L=[];a=0
    while a<CODE_END:
        n,t=dis(W,a);L.append((a,t));a+=n
    lit=lambda t:int(t[6:],16) if t.startswith('MOVLW') else None
    for q in sys.argv[1:]:
        print('####',q)
        if q.startswith('w:'):
            _,x,n=q.split(':');print([W(int(x,16)+2*i) for i in range(int(n))])
        elif q[0]=='=':
            v=int(q[1:],0)
            for i,(a,t) in enumerate(L):
                if lit(t)!=v&255:continue
                nx=next((lit(u) for _,u in L[i+1:i+5] if lit(u) is not None),None)
                if nx==v>>8:print('  %05X'%a)
        elif q[0]=='@':
            r=int(q[1:],16);bank=None
            for a,t in L:
                if t.startswith('MOVLB'):bank=int(t[6:],16)
                m=re.match(r'\w+ ([0-9A-F]{2}),(?:.*,)?B$',t)
                if (m and bank==r>>8 and int(m[1],16)==r&255) or (t.startswith('MOVFF') and '%03X'%r in t[6:].split(',')):print('  %05X %s'%(a,t))
        else:
            x,y=(int(v,16) for v in q.split(':'))
            for a,t in L:
                if x<=a<y:print('  %05X %s'%(a,t))
