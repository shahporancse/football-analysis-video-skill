"""Free draft voices for the example: a narrator and a commentator, with word times. Writes voice.wav and voice.json next to this file.

    pip install kokoro-onnx; python voice.py <kokoro-v1.0.int8.onnx> <voices-v1.0.bin>      (both files: github.com/thewh1teagle/kokoro-onnx, releases)

Line times are exact; word times inside a line are estimated from the length of the words.
"""
import json, os, sys, numpy as np, wave
from kokoro_onnx import Kokoro
k = Kokoro(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])) if len(sys.argv) > 2 else sys.exit(__doc__)
os.chdir(os.path.dirname(os.path.abspath(__file__)))
N,C=('am_michael',1.12,'en-us'),('bm_george',1.24,'en-gb')
# shot, voice, line, silence after
LINES=[(1,N,"One foul here, and maybe Messi never scores.",.25),
(2,N,"Real Madrid had three chances to stop this goal. They missed all three.",.25),
(3,N,"Two two. Stoppage time. Madrid are down to ten men.",.1),
(3,C,"Here comes Sergi Roberto, from the edge of his own box!",.05),
(3,C,"He's past Modric!",.15),
(4,N,"Chance one. You're Marcelo. Pull his shirt, and the attack is over.",.3),
(5,N,"But you hold back. And he's gone.",.1),
(5,C,"He's past Marcelo!",.2),
(6,N,"Chance two. Roberto finds Gomes.",.1),
(7,N,"Gomes waits. And nobody tackles him.",.2),
(8,N,"Chance three. Alba runs outside, and the white shirts drop towards their goal.",.15),
(9,N,"So who is watching Messi?",.1),
(9,C,"Alba. Pulls it back.",.0),
(10,C,"Messi! Oh, it's Messi! In the very last seconds!",.2),
(11,N,"His five hundredth goal for Barcelona. With the last kick of the match.",.3),
(12,N,"Marcelo said it himself. One foul, and maybe they don't score.",.2),
(12,N,"So which chance would you take? One, two, or three?",.4)]
sr=24000; out=[]; t=0.0; rec=[]
SAY={'Two two.':'Two, two.'}
for s,(v,sp,la),l,gap in LINES:
    a,_=k.create(l.replace('Two two.','Two, two.'),voice=v,speed=sp,lang=la)
    e=np.abs(a)>.012; i=np.nonzero(e)[0]; a=a[max(0,i[0]-600):i[-1]+1800]
    d=len(a)/sr; ws=l.split(); L=[len(w)*.055+.11+(.22 if w[-1] in '.!?' else .1 if w[-1]==',' else 0) for w in ws]
    if ws[-1][-1] in '.!?': L[-1]-=.2
    f=d/sum(L); q=t; w2=[]
    for w,x in zip(ws,L): 
        p=(.22 if w[-1] in '.!?' else .1 if w[-1]==',' else 0)*f if w is not ws[-1] else 0
        w2.append((w,round(q,3),round(q+x*f-p,3))); q+=x*f
    rec.append(dict(shot=s,who='c' if v[0]=='b' else 'n',line=l,start=round(t,3),end=round(t+d,3),words=w2)); out+= [a*(1.0 if v[0]=='a' else .95),np.zeros(int(gap*sr))]; t+=d+int(gap*sr)/sr
a=np.concatenate(out); wave_=wave.open('voice.wav','wb'); wave_.setnchannels(1); wave_.setsampwidth(2); wave_.setframerate(sr); wave_.writeframes((np.clip(a/np.abs(a).max()*.9,-1,1)*32767).astype('<i2').tobytes()); wave_.close()
json.dump(rec,open('voice.json','w'),indent=1,ensure_ascii=False)
for r in rec: print(r['shot'],r['who'],r['start'],r['end'],r['line'])
print(t)
