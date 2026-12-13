"""Short, deterministic study notes when generation is unavailable."""
import re
from pathlib import Path

from conversation import retrieval_query

ROOT = Path(__file__).parent
source = ROOT / "knowledge.tsv"
if not source.exists():
    source = ROOT.parents[1] / "frontend/src/features/course/knowledge.tsv"

topics = {}
for row in source.read_text(encoding="utf8").splitlines():
    name, chapter, _, _, explanation, question, _ = row.split("\t")
    topics[name] = (int(chapter), explanation, question)

aliases = {"操作系统": "系统概述", "缺页中断": "缺页异常", "轮转调度": "时间片轮转",
           "死锁条件": "死锁", "互斥量": "互斥锁", "process": "进程", "thread": "线程",
           "deadlock": "死锁", "semaphore": "信号量", "virtual memory": "虚拟内存",
           "page fault": "缺页异常", "system call": "系统调用", "file system": "文件系统"}
patterns = {key.casefold(): key for key in topics} | aliases
matcher = re.compile("|".join(map(re.escape, sorted(patterns, key=len, reverse=True))))


def notes(query, refs):
    question = retrieval_query(query.question, [t.question for t in query.history] or [query.previous])
    if refs and refs[0]["file"] == "书目信息" and refs[0]["category"] == "教材":
        return "\n\n".join(f"{r['text']} [{i}]" for i, r in enumerate(refs, 1) if r["file"] == "书目信息")
    if not query.category or query.category == "课件":
        names = list(dict.fromkeys(patterns[m.group()] for m in matcher.finditer(question.casefold())))
        if len(names) > 1 and "系统概述" in names:
            names.remove("系统概述")
        if query.chapter:
            names = [n for n in names if query.chapter.startswith(f"第 {topics[n][0]} 章 ")
                     and (topics[n][0] != 16 or ("安全" in query.chapter) == (n in {"访问控制", "最小权限"}))]
        if names:
            if "死锁" in names and re.search("条件|必要|四个|如何产生", question):
                body = ("死锁的四个必要条件是互斥、占有并等待、不可抢占和循环等待。破坏其中任意一个就能防止死锁。\n\n"
                        "例如，甲持有锁 A 等待锁 B，乙持有锁 B 等待锁 A。若所有线程都先拿 A 再拿 B，就能避免这个等待环。")
            elif {"进程","线程"} <= set(names):
                body = ("进程提供独立的地址空间和资源边界，线程是进程内的执行流。同一进程的线程共享堆和打开的文件，各自有栈、寄存器和程序计数器。\n\n"
                        "例如，编辑器的界面线程与自动保存线程能访问同一份文档，修改共享数据时需要同步。")
            else:
                body = "\n\n".join(f"**{name}**　{topics[name][1]}" for name in names[:2])
                body += "\n\n想一想，" + topics[names[0]][2]
            return "课程知识点讲解\n\n" + body
    for index, ref in enumerate(refs, 1):
        if ref["category"] not in {"课件", "教材", "教师补充", "辅助材料"}:
            continue
        text = re.sub(r"\s+", " ", ref["text"]).strip()
        if len(text) >= 20:
            return f"相关原文 [{index}]\n\n" + text[:230] + ("…" if len(text) > 230 else "")
    return ""
