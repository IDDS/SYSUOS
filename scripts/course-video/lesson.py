"""Original course narration, one synchronized board cue per utterance."""
from pathlib import Path
import asyncio
import hashlib
import json
import subprocess
import wave

FPS = 20
RATE = 24000
LINES = [
    "程序只想读一个字节，为什么有时候，电脑得先搬来四千零九十六个字节？",
    "我们跟着这一条读指令，看看它在什么地方停下，又是怎么继续的。",
    "看图时，黄色虚线表示谁在指挥，绿色实线表示数据在移动。",
    "假设每页有四千零九十六个字节。把虚拟内存想成一本书，每页里的字节从零开始编号。",
    "现在，程序要读第五号虚拟页里，偏移量为十二的那一个字节。",
    "把页号乘以页大小，再加十二，就是程序看到的虚拟地址，二万零四百九十二。",
    "页号用来找位置。等会儿换到物理内存，页内偏移还是十二。",
    "处理器先翻译地址。假设快表里没找到这条映射，硬件就去查页表。",
    "查到五号虚拟页。咦，存在位是零，页表给不出能用的物理页框。",
    "这时，处理器触发缺页异常，保存现场，把控制权交给操作系统内核。",
    "内核先查，这个地址属于进程吗？允许读吗？如果没有权限，就要报告访问错误。",
    "这里允许读。我们假设它对应一个文件，所需的那一页还没进内存。",
    "内核找到空闲的三号页框。先把它留给这次读入。",
    "内核向存储设备发出读请求。这个进程要等一会儿，处理器可以先运行别的进程。",
    "看绿色箭头。设备通过直接内存访问，把文件里的整页数据，搬到三号页框。",
    "搬完以后，设备发出完成中断。注意，通知走的是黄线，数据已经在内存里了。",
    "内核记录映射。虚拟页五，对应物理页框三。存在位改成一。",
    "等这个进程再次得到处理器，刚才那条没有完成的读指令，会重新执行。",
    "再查页表。这次，页号五换成了页框号三。还记得偏移量是多少吗？",
    "还是十二。用三乘以四千零九十六，再加十二，得到物理地址，一万二千三百。",
    "在这个位置，我们放了一个数，四十二。现在把这一个字节，读回处理器的寄存器。",
    "所以，设备搬了整整一页，指令最终只取了一个字节。这两个动作的单位不同。",
    "想一想，如果马上再读同一个地址，页还在内存里，映射也没变，还要读磁盘吗？",
    "不用。地址仍然指向三号页框，直接从内存读就行。这次没有缺页。",
    "那是不是每次缺页都要读磁盘呢？也不一定。",
    "比如第一次读取一页全新的匿名内存，系统可以映射一个全零页，读到的就是零。",
    "记住这两条线。控制流告诉你谁接手，数据流告诉你搬了什么、搬到了哪里。",
]
CHAPTERS = [(0,"一个字节的旅程"), (3,"拆开虚拟地址"), (7,"谁来处理缺页"), (11,"一整页怎样进内存"),
            (16,"重试与读回结果"), (22,"再读一次会怎样")]
VOICE = "zh-CN-XiaoxiaoNeural"
CACHE = Path("clips")


def clip(text):
    key = hashlib.sha256((VOICE+text).encode()).hexdigest()[:16]
    return CACHE / (key+".pcm")


async def synthesize(lines=None):
    import edge_tts
    CACHE.mkdir(exist_ok=True)
    for i, line in enumerate(LINES if lines is None else lines):
        path = clip(line)
        if path.exists():
            continue
        for attempt in range(4):
            try:
                await asyncio.wait_for(edge_tts.Communicate(line,VOICE).save(str(path.with_suffix(".mp3"))),35)
                raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(path.with_suffix(".mp3")),
                                               "-ar",str(RATE),"-ac","1","-f","s16le","-"])
                if len(raw) < RATE*2:
                    raise ValueError()
                path.write_bytes(raw)
                print(i,round(len(raw)/2/RATE,2),flush=True)
                break
            except Exception as exc:
                if attempt == 3:
                    raise RuntimeError(f"Speech unavailable at cue {i} ({type(exc).__name__})") from None
                await asyncio.sleep(1+attempt*2)


def clock(frame):
    ms = frame*1000//FPS
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}"


def display_line(cue):
    for phrase, number in [("一万二千三百","12300"),("二万零四百九十二","20492"),("四千零九十六","4096"),
                           ("四十二","42"),("十二","12"),("第五号","第 5 号"),("三号","3 号"),("五号","5 号")]:
        cue = cue.replace(phrase, number)
    return cue


def assemble():
    timeline, captions, start = [], ["WEBVTT\n"], 0
    with wave.open("narration.wav","wb") as out:
        out.setparams((1,2,RATE,0,"NONE","uncompressed"))
        for i, line in enumerate(LINES):
            pcm = clip(line).read_bytes()
            length = len(pcm)//(RATE*2//FPS)+10
            if i in (18,22,24): length += 29
            if i == len(LINES)-1: length += 28
            out.writeframes(pcm + bytes(length*RATE*2//FPS-len(pcm)))
            timeline.append((start,length))
            captions.append(f"{clock(start)} --> {clock(start+length)}\n{display_line(line)}\n")
            start += length
    Path("fault.vtt").write_text("\n".join(captions))
    Path("timeline.json").write_text(json.dumps(timeline))
    Path("fault.json").write_text(json.dumps(dict(duration=start/FPS,
           chapters=[dict(time=timeline[i][0]/FPS,title=t) for i,t in CHAPTERS]),ensure_ascii=False,indent=2))
    print("duration", start/FPS)


if __name__ == "__main__":
    asyncio.run(synthesize())
    assemble()
