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
            if header.split("|")[0].endswith("c"):
                key,title,topic,objects,icons,sections,question,setup,result,answer = header.split("|")
                steps = []
                for row in lines:
                    values, route, caption, spoken = row.split("|")
                    assert len(values.split()) == 3 and len(spoken) <= 54, (key, caption)
                    steps.append((route, caption, spoken, values.split()))
                assert key not in all_stories and len(steps) == 10 and len(sections.split()) == 5
                all_stories[key] = dict(title=title,topic=topic,objects=objects.split(),icons=icons.split(),
                    sections=sections.split(),question=question,steps=steps,number=int(key[:2]),
                    example=dict(setup=setup,result=result,answer=answer))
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
