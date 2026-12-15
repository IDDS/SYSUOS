"""Render original chapter animations and synchronize chapters, speech and subtitles."""
from pathlib import Path
import json, math, subprocess, sys, wave
from PIL import Image, ImageDraw
import board as b
import traces
import walkthroughs
import details
from board import text, line, WHITE, SOFT, G, DIM, SANS, KAI
from lesson import RATE, clip
from series import stories

ROOT=Path("media")
FPS=12

def caption(line):
    # Respect punctuation and cap both lines to fit small screens.
    if len(line)<=31:
        text(800,822,line,44,WHITE,SANS);return
    mid=min(range(1,len(line)),key=lambda k:abs(k-len(line)/2)+(0 if line[k-1] in "，。？、！" else 6))
    for y,part in [(794,line[:mid]),(853,line[mid:])]:
        assert b.label(part,40,WHITE,SANS).width<1540
        text(800,y,part,40,WHITE,SANS)

def frame(key,item,k,p,progress,poster=False):
    b.im=b.paper.copy();b.d=ImageDraw.Draw(b.im)
    said=item["steps"][k][2]
    if key=="01v":
        from hello_world import draw
        draw(k,item,p,progress,poster)
        if not poster:caption(said)
        return b.im
    if "columns" in item:
        from deep import draw
        draw(key,item,k,p,progress,poster)
        if not poster:caption(said)
        return b.im
    if key in details.DIAGRAMS or key[-1] in "fghijklmno":
        details.draw(key,item,k,p,progress,poster)
        if not poster:caption(said)
        return b.im
    text(148,50,"第 "+str(item["number"])+" 章",36,SOFT,SANS)
    line(256,32,256,69,DIM,2)
    section=item["sections"][k//2]
    if key=="06b" and k==3:section="短任务先"
    if key=="07a" and k==4:section="交错写回"
    text(558,50,section if not poster else item["topic"],40,WHITE)
    line(56,99,1544,99,DIM,2)
    if not poster:line(56,99,56+1488*progress,99,G,4)
    headline=item["title"]
    assert b.label(headline,60,WHITE,KAI).width<1500
    text(800,173,headline,60)
    if "lanes" in item:
        from compare import draw
        draw(item,k,p,poster)
    elif "icons" in item:
        from journeys import draw
        draw(item, k, p, poster)
    elif key in traces.SCENES:
        traces.draw(key,k,p,poster)
    else:
        walkthroughs.draw(key,k,p,poster)
    if poster:text(800,820,"   /   ".join(item["sections"]),39,SOFT)
    else:caption(said)
    return b.im

def clock(f):
    ms=round(f*1000/FPS)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}"

def render(key,item):
    ROOT.mkdir(exist_ok=True)
    out=ROOT/key
    raw=[clip(s[2]).read_bytes() for s in item["steps"]]
    lengths=[math.ceil(len(pcm)*FPS/(2*RATE))+6 for pcm in raw]
    start=0;captions=["WEBVTT\n"];chapters=[]
    with wave.open(key+".wav","wb") as audio:
        audio.setparams((1,2,RATE,0,"NONE","uncompressed"))
        for k,((_,state,said,*_),pcm,n) in enumerate(zip(item["steps"],raw,lengths)):
            stride=item.get("stride",2)
            if k%stride==0:chapters.append(dict(time=round(start/FPS,3),title=item["sections"][k//stride]))
            captions.append(f"{clock(start)} --> {clock(start+n)}\n{said}\n")
            start+=n
            audio.writeframes(pcm+bytes(n*RATE*2//FPS-len(pcm)))
    out.with_suffix(".vtt").write_text("\n".join(captions))
    from focus import POSTERS
    poster_step=item["example"]["pauseStep"]-1 if "columns" in item else POSTERS.get(key,5 if key[-1] in "fghijklmno" else 0)
    if key.endswith(("s","t","u")):poster_step=2
    if key=="01v":poster_step=27
    frame(key,item,poster_step,1,0,True).resize((800,450),Image.Resampling.LANCZOS).save(out.with_suffix(".webp"),quality=91)
    command=["ffmpeg","-v","error","-nostdin","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1600x900","-r",str(FPS),
             "-i","pipe:0","-i",key+".wav","-vf","scale=1280:720:flags=bicubic","-pix_fmt","yuv420p",
             "-c:v","libx264","-preset","veryfast","-crf","22","-g","72","-threads","3",
             "-c:a","aac","-b:a","80k","-movflags","+faststart",str(out.with_suffix(".mp4"))]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        pos=0
        for k,n in enumerate(lengths):
            for f in range(n):
                proc.stdin.write(frame(key,item,k,min(1,f/(.89*n)),(pos+f)/start).tobytes())
            pos+=n
        proc.stdin.close()
        if proc.wait():raise RuntimeError(key)
    Path(key+".wav").unlink()
    Path(key+".json").write_text(json.dumps(dict(id=key,duration=round(start/FPS,3),chapters=chapters,
        **{name:item[name] for name in ("title","topic","number","question")}),ensure_ascii=False))
    print(key,round(start/FPS,2),out.with_suffix(".mp4").stat().st_size,flush=True)

if __name__=="__main__":
    for key,item in stories().items():
        if not sys.argv[1:] or key[:2] in sys.argv[1:] or key in sys.argv[1:]:
            render(key,item)
