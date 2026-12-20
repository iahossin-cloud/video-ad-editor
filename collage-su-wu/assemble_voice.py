import json, subprocess, numpy as np, wave
SR=48000; F=1.235; LEAD=0.15
raw=subprocess.run(["ffmpeg","-v","error","-i","src/voice.m4a","-f","s16le","-ac","1","-ar",str(SR),"-"],capture_output=True).stdout
x=np.frombuffer(raw,np.int16).astype(np.float32)
v=json.load(open("voice_segs.json")); total=v["total"]
out=np.zeros(int((total+0.5)*SR),np.float32)
fade=int(0.012*SR)
for a,b,t in v["segs"]:
    s=x[int(a*SR):int(b*SR)].copy()
    s[:fade]*=np.linspace(0,1,fade); s[-fade:]*=np.linspace(1,0,fade)
    i=int(t*SR); out[i:i+len(s)]+=s
out=np.clip(out,-32768,32767).astype(np.int16)
with wave.open("work_voice_tight.wav","wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(out.tobytes())
subprocess.run(["ffmpeg","-y","-v","error","-i","work_voice_tight.wav","-af",
  f"atempo={F},highpass=f=70,adelay={int(LEAD*1000)},loudnorm=I=-16:TP=-1.5:LRA=9,apad=whole_dur=30","-t","30","-ar","48000","voice_final.wav"],check=True)
w=json.load(open("words_tight.json"))
for d in w: d["start"]=round(d["start"]/F+LEAD,3); d["end"]=round(d["end"]/F+LEAD,3)
json.dump(w,open("words.json","w"),ensure_ascii=False,indent=0)
print("voice ends at", round(total/F+LEAD,2))
print(' '.join(f"{d['w']}@{d['start']}" for d in w))
