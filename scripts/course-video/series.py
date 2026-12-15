"""Chapter stories. A cue names the active components, the on-screen state and the spoken line."""
from pathlib import Path
from lesson import synthesize
import sys
import asyncio

def stories():
    all_stories = {}
    for path in sorted(Path(__file__).parent.glob("part*.txt")):
        for block in path.read_text().strip().split("\n\n"):
            header, *lines = block.splitlines()
            if header.startswith('01v|'):
                key,title,topic,sections=header.split('|')
                steps=[('',*line.split('|')) for line in lines]
                assert len(steps)==40 and len(sections.split())==10
                question='write 返回 13，能确定屏幕已经画出整行文字吗？'
                answer='只能确认本次写调用成功接受了 13 个字节。终端模拟器还要读取并绘制，显示和进程退出可以交错。'
                quiz=dict(prompt=question,options=['已经全部显示','只能确认写入字节数'],correct=1,explanation=answer,throughStep=32)
                all_stories[key]=dict(title=title,topic=topic,number=1,steps=steps,sections=sections.split(),
                    stride=4,question=question,example=dict(setup='在交互式 Bash 里运行动态链接的 C 程序，标准输出连接伪终端。',answer=answer,pauseStep=28,quiz=quiz))
                continue
            if header.split("|")[0].endswith(("s","t","u")):
                key,title,topic,objects,icons,sections,prompt,a,b,correct,why=header.split("|")
                steps=[]
                for row in lines:
                    diagram,caption,spoken=row.split("|")
                    route,*values=diagram.split()
                    assert len(values)==3 and len(spoken)<=54, (key,caption)
                    steps.append((route,caption,spoken,values))
                assert len(steps)==6 and len(objects.split())==len(icons.split())==len(sections.split())==3
                assert key not in all_stories and correct in ("0","1")
                quiz=dict(prompt=prompt,options=[a,b],correct=int(correct),explanation=why,throughStep=6)
                all_stories[key]=dict(title=title,topic=topic,number=int(key[:2]),objects=objects.split(),
                    icons=icons.split(),sections=sections.split(),steps=steps,question=prompt,
                    example=dict(setup=steps[0][2],answer=why,pauseStep=4,quiz=quiz))
                continue
            if header.split("|")[0].endswith(("p", "q", "r")):
                key,title,topic,columns,sections,setup,question,answer = header.split("|")
                pause,end,prompt,a,b,correct,why = lines.pop(0).split("|")
                example = dict(setup=setup,answer=answer,pauseStep=int(pause),
                    quiz=dict(prompt=prompt,options=[a,b],correct=int(correct),explanation=why,throughStep=int(end)))
                steps = []
                for line in lines:
                    label,counts,scene,spoken = line.split("|")
                    values = list(map(int,counts.split()))
                    assert len(values)==4 and min(values)>=0 and len(scene.split())==3
                    steps.append((values,label,spoken,scene.split()))
                assert key not in all_stories and len(steps)==20 and len(sections.split())==5
                assert 1<int(pause)<int(end)<=20 and correct in ("0","1")
                all_stories[key]=dict(title=title,topic=topic,columns=columns.split(),stride=4,
                    steps=steps,sections=sections.split(),number=int(key[:2]),question=question,example=example)
                continue
            if header.split("|")[0].endswith(("d", "e")):
                key,title,topic,upper,lower,sections,question,setup,result,answer = header.split("|")
                steps = []
                for row in lines:
                    a,b,caption,spoken = row.split("|")
                    assert len(spoken)<=58 and max(len(a.split(",")),len(b.split(",")))<=12, (key,caption)
                    steps.append(("",caption,spoken,(a.split(","),b.split(","))))
                assert len(steps)==8 and len(sections.split())==4 and key not in all_stories
                all_stories[key]=dict(title=title,topic=topic,lanes=(upper,lower),sections=sections.split(),
                    question=question,steps=steps,number=int(key[:2]),example=dict(setup=setup,result=result,answer=answer))
                continue
            if header.split("|")[0].endswith(("c", "f", "g", *"hijklmno")):
                key,title,topic,objects,icons,sections,question,setup,result,answer,*track = header.split("|")
                example=dict(setup=setup,result=result,answer=answer)
                if key[-1] in "hijklmno":
                    pause,end,prompt,a,b,correct,why=lines.pop(0).split("|")
                    assert len(track)==1 and 1<int(pause)<int(end)<=10 and correct in ("0","1"),key
                    example.update(pauseStep=int(pause),quiz=dict(prompt=prompt,options=[a,b],
                        correct=int(correct),explanation=why,throughStep=int(end)))
                cells=[]
                steps = []
                for row in lines:
                    values, route, caption, spoken, *trace = row.split("|")
                    if track:
                        assert len(trace)==1 and len(trace[0].split())==len(track[0].split()), (key,caption)
                        cells.append(trace[0].split())
                    assert len(values.split()) == 3 and len(spoken) <= 54, (key, caption)
                    steps.append((route, caption, spoken, values.split()))
                assert key not in all_stories and len(steps) == 10 and len(sections.split()) == 5
                all_stories[key] = dict(title=title,topic=topic,objects=objects.split(),icons=icons.split(),
                    sections=sections.split(),question=question,steps=steps,number=int(key[:2]),
                    example=example)
                if track:
                    all_stories[key].update(headers=track[0].split(),cells=cells)
                continue
            key,title,topic,objects,sections,question = header.split("|")
            steps=[line.split("|") for line in lines]
            assert len(steps)==6 and len(objects.split())==3 and len(sections.split())==3 and key not in all_stories, key
            assert all(len(s)==3 and 8<=len(s[2])<=54 for s in steps),key
            all_stories[key]=dict(title=title,topic=topic,objects=objects.split(),sections=sections.split(),
                                  question=question,steps=steps,number=int(key[:2]))
    return all_stories

async def narrate():
    lines=[s[2] for key,item in stories().items() if not sys.argv[1:] or key in sys.argv[1:] or key[:2] in sys.argv[1:] for s in item["steps"]]
    await asyncio.gather(*(synthesize(lines[i::3]) for i in range(3)))

if __name__=="__main__":
    asyncio.run(narrate())
