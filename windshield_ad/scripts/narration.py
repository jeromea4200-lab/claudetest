# Generates narration with voice 29E, sentence by sentence, and writes timing json.
import sys,json,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
tts,out=sys.argv[1],sys.argv[2]
k=Kokoro(tts+"/kokoro-v1.0.onnx",tts+"/voices-v1.0.bin")
g=k.get_voice_style
voice=g("am_onyx")*.45+g("am_adam")*.40+g("am_fenrir")*.15
SPEED=1.16
# (spoken text, caption chunks [words], pause after in s)
S=[("Scraping ice off your windshield every morning is a waste of time.",["Scraping ice off","your windshield","every morning is","a waste","of time"],0.12),
("Most people scrape it, or let the car run till it melts.",["Most people","scrape it","or let the","car run till","it melts"],0.15),
("But the ice forms overnight, when bare glass gets colder than the air.",["But the ice","forms overnight","when bare glass","gets colder than","the air"],0.15),
("An old towel under the wipers keeps it off.",["An old towel","under the wipers","keeps it off"],0.12),
("Watch what happens with a cover made for it.",["Watch what happens","with a cover","made for it"],0.12),
("Magnets hold it to the car.",["Magnets hold it","to the car"],0.08),
("Flaps shut inside the doors.",["Flaps shut inside","the doors"],0.08),
("It even comes with mirror covers.",["It even comes","with mirror covers"],0.12),
("The ice forms on the cover, not the glass.",["The ice forms","on the cover","not the glass"],0.12),
("In the morning, just take it off and go.",["In the morning","just take it","off and go"],0.12),
("No scraping. No idling.",["No scraping","no idling"],0.12),
("It's linked on this video.",["It's linked on","this video"],0.6)]
sr=24000; full=[]; t=0.0; words=[]
for text,chunks,pause in S:
    a,sr=k.create(text,voice=voice,speed=SPEED,lang="en-us")
    # trim leading/trailing silence
    env=np.abs(a)>0.01; idx=np.where(env)[0]; a=a[max(0,idx[0]-120):idx[-1]+600]
    dur=len(a)/sr
    # find internal pauses (>=90ms below threshold) to anchor commas/periods
    fr=int(0.01*sr); en=np.array([np.abs(a[i:i+fr]).max() for i in range(0,len(a)-fr,fr)])
    sil=en<0.015; gaps=[];run=0
    for i,s in enumerate(sil):
        if s: run+=1
        else:
            if run>=9: gaps.append(((i-run)*0.01,i*0.01))
            run=0
    ws=[w for c in chunks for w in c.split()]
    # weight words by vowel-ish length
    def wt(w): return max(1.0,len(w.strip(".,?'"))*0.9)+0.6
    # split by speech segments: punctuation positions in sentence map to gaps
    segs=[];cur=[]
    for w in text.split():
        cur.append(w)
        if w[-1] in ",." and cur: segs.append(cur);cur=[]
    if cur: segs.append(cur)
    bounds=[0.0]+[x for g_ in gaps[:len(segs)-1] for x in g_]+[dur]
    spans=[(bounds[2*i],bounds[2*i+1]) for i in range(len(segs))] if len(gaps)>=len(segs)-1 else [(0,dur)]
    if len(spans)!=len(segs): segs=[[w for s_ in segs for w in s_]]
    wi=0
    for seg,(s0,s1) in zip(segs,spans):
        tot=sum(wt(w) for w in seg); c=s0
        for w in seg:
            d=(s1-s0)*wt(w)/tot; words.append({"w":ws[wi],"t0":round(t+c,3),"t1":round(t+c+d,3)}); c+=d; wi+=1
    full.append(a); full.append(np.zeros(int(pause*sr),np.float32)); t+=dur+pause
audio=np.concatenate(full)
sf.write(out+"/narration_raw.wav",audio,sr)
# chunk timing
caps=[];wi=0
for text,chunks,_ in S:
    for c in chunks:
        n=len(c.split()); ww=words[wi:wi+n]; wi+=n
        caps.append({"text":c,"words":ww,"t0":ww[0]["t0"],"t1":ww[-1]["t1"]})
json.dump({"duration":round(len(audio)/sr,3),"captions":caps},open(out+"/timing.json","w"),indent=1)
print(len(audio)/sr, len(caps))
