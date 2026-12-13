"""Read only the approved course index. This module never opens user-supplied paths."""
import re
from collections import defaultdict


def documents(records):
    groups = defaultdict(list)
    for record in records:
        groups[(record["category"], record["chapter"])].append(record)
    return groups


def clean(text):
    return re.sub(r"(?<=[一-鿿])\n(?=[一-鿿])", "", text.replace("\x02", "").replace("Ø ", "• "))


def normalize(text):
    return "".join(text.casefold().split())


def preview(rows):
    category = rows[0]["category"]
    if category in {"高校导读","教师补充"}:
        return rows
    if category == "题库":
        start = next((i for i,r in enumerate(rows) if re.match(r"^1[.、．]",r["text"])), 0)
        return rows[start:start+14]
    if category == "教材":
        if rows[0]["chapter"] == "Think OS":
            for row in rows:
                start = row["text"].find("One of the most important goals")
                end = row["text"].find("A process is a software object", start)
                if 0 <= start < end:
                    return [{**row, "text": " ".join(row["text"][start:end].split())}]
        # Show a short passage about processes, avoiding title pages and contents.
        pool = [r for r in rows if len(r["text"]) > 280 and
                re.search(r"process is |processes are |fork\(\)|进程是",r["text"],re.I)]
        first = next((r for r in pool if re.search(r"A process is the unit|process is simply a running|When a process is not executing|具体而言，进程是",r["text"],re.I)), None)
        if first:
            m=re.search(r"A process is the unit|(?:As we said above, )?a process is simply a running|When a process is not executing|具体而言，进程是",first["text"],re.I)
            part=first["text"][m.start():]
            return [{**first,"text":part[:350]+("…" if len(part)>350 else "")}]
        return [(pool or rows)[0]]
    start={"第 3 章 · 中断和异常":13,"第 4 章 · 进程-part1":15,"第 7 章 · 同步":8,
           "第 15 章 · 典型文件系统":8,"第 1 章 · 计算机系统概述":48,"第 11 章 · 大容量存储":7,
           "第 6 章 · CPU调度":6,"OS-Lab-2026":8,"Study-Guide":2}
    choices = [r for r in rows if r["page"]>=start.get(r["chapter"],4) and len(r["text"])>=72
               and not re.search(r"[\x00-\x09\x0b-\x1f\x80-\x9f\ue000-\uf8ff]|Figure [0-9]",r["text"])
               and not
               re.search(r"目标|提纲|目录|@|学号|姓名|班级", r["text"])]
    return (choices or rows[2:] or rows)[:8]


def excerpt(r):
    text=r["text"]
    if r["category"]=="课件":
        text=text.removeprefix(str(r["page"])+"\n")
        text=re.sub(r"(?m)^[vØ] *","• ",text)
    return {**r,"text":clean(text) or r["text"]}
