"""Read-only, authenticated full-text retrieval for the private course preview."""
from contextlib import closing
import json
import re
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import accounts
from book_search import GROUPS
from reading import normalize

CATEGORY = "论文"
VENUES = {"atc":"USENIX ATC","osdi":"OSDI","nsdi":"NSDI","fast":"FAST","sosp":"SOSP","eurosys":"EuroSys"}
EXTRA = {"宏内核":"monolithic", "块设备":"block device", "固态硬盘":"ssd",
         "智能体":"agent", "大模型":"llm", "推理":"inference", "训练":"training",
         "性能":"performance", "实验":"evaluation", "局限":"limitations", "开销":"overhead",
         "沙箱":"sandbox", "网络":"network", "文件系统":"filesystem", "存储":"storage",
         "恢复":"recovery","崩溃":"crash","分布式":"distributed","持久化":"persistence",
         "数据中心":"datacenter","吞吐":"throughput","延迟":"latency","时延":"latency",
         "数据库":"database","隔离":"isolation","容错":"fault tolerance","优化":"optimization"}
STOP = set("a the and on for of in an is to this from by at has how why explain does what with paper pdf".split())


def tokens(text):
    text = text[:1200].casefold()
    if "微内核" in text:
        text = text.replace("微内核"," microkernel ")
    words = re.findall("[a-z][a-z0-9]{1,}",text)
    words += [w for k,v in EXTRA.items() if k in text for w in v.split()]
    for group in GROUPS:
        if any(not k.isascii() and k in text for k in group):
            words.extend(re.findall("[a-z][a-z0-9]+", " ".join(group)))
    return list(dict.fromkeys(w for w in words if w not in STOP))[:15]


class PaperIndex:
    def __init__(self, folder):
        self.folder = folder
        self.path = folder / "index.sqlite3"
        self.docs, self.vectors = {}, {}
        self.volumes = {}
        self.aliases = {}
        self.documents = set()
        self.identifiers = {}
        self.page_key = "document"
        self.pages = self.chunks = 0
        if not self.path.exists():
            return
        with self.open() as db:
            self.pages = db.execute("SELECT count(*) FROM pages").fetchone()[0]
            self.chunks = db.execute("SELECT count(*) FROM chunks").fetchone()[0]
            for row in db.execute("SELECT * FROM papers ORDER BY volume DESC,start"):
                doc = dict(row)
                code = doc['volume']
                if "document" not in doc:  # Original proceedings-only index
                    self.page_key = "volume"
                    doc["document"] = code
                self.documents.add(doc["document"])
                doc["edition"] = json.loads(doc.get("edition","null"))
                self.volumes[code] = VENUES[code[:-2]] + " 20" + code[-2:]
                self.vectors[doc['chapter']] = json.loads(doc.pop("vector"))
                for key in ("related","topics"):
                    doc[key] = json.loads(doc[key])
                doc["file"] = self.volumes[code]
                if doc["edition"]:
                    version = doc["edition"]["version"]
                    doc["file"] += " · arXiv " + version
                    for key in (version,version.split("v")[0],doc["url"].removeprefix("https://doi.org/")):
                        self.identifiers[key] = doc["chapter"]
                self.docs[doc["chapter"]] = doc
                alias = re.match(r"^([\w-]{4,32}):",doc["title"])
                if alias:
                    self.aliases.setdefault(alias[1].casefold(),[]).append(doc["chapter"])

    def open(self):
        db = sqlite3.connect(self.path.as_uri()+"?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        return closing(db)

    def source(self, chapter, page, body):
        doc = self.docs[chapter]
        return dict(category=CATEGORY, chapter=chapter, file=doc["file"], page=page, unit="页",
                    text=body, url=f"./api/papers/pdf/{doc['document']}#page={page}", note=doc["note"])

    def page(self, chapter, page):
        doc = self.docs.get(chapter)
        if not doc or not doc["start"] <= page <= doc["end"]:
            raise HTTPException(404,"该页不属于这篇论文")
        with self.open() as db:
            body = db.execute(f"SELECT body FROM pages WHERE {self.page_key}=? AND page=?",
                              (doc["document"], page)).fetchone()[0]
        return self.source(chapter,page,body)

    def reading(self, chapter, q, offset, featured):
        doc = self.docs[chapter]
        with self.open() as db:
            rows = db.execute(f"SELECT page,body FROM pages WHERE {self.page_key}=? AND page BETWEEN ? AND ? ORDER BY page",
                              (doc["document"],doc["start"],doc["end"])).fetchall()
        if q:
            rows = [r for r in rows if q in normalize(r["body"])]
        elif featured:
            rows = rows[:1]
        return {"total":len(rows), "items":[self.source(chapter,*r) for r in rows[offset:offset+6]]}

    def search(self, q, chapter="", volume="", browse=False):
        if not self.docs:
            return []
        eligible = {k:d for k,d in self.docs.items() if (not volume or d["volume"] == volume)
                    and (not chapter or k == chapter)}
        if browse:
            key = re.sub(r"^(?:https://doi\.org/|https://arxiv\.org/(?:abs|pdf)/|arxiv\s*:?\s*)","",q.casefold())
            if re.fullmatch(r"\d{4}\.\d{5}(?:v\d+)?|10\.1145/\d+\.\d+",key):
                k = self.identifiers.get(key)
                return [(k,eligible[k]["start"],"")] if k in eligible else []
        # Search document titles, authors and tags, and rank evidence on the actual page text.
        needle = normalize(q)
        exact = [k for k,d in eligible.items() if needle and
                 needle in normalize(" ".join([d["title"],d["authors"],d["file"],d["url"],*d["topics"]]))]
        if browse and needle:
            authors = [k for k,d in eligible.items() if any(normalize(author) == needle for author in d["authors"].split(", "))]
            if authors:
                return [(k,eligible[k]["start"],"") for k in authors]
        words = tokens(q)
        scores = {}
        if words:
            expression = " OR ".join('"'+w+'"' for w in words)
            sql = "SELECT chapter,page,body,rank FROM chunks WHERE chunks MATCH ?"
            params = [expression]
            if chapter:
                sql += " AND chapter=?"
                params.append(chapter)
            if volume:
                sql += " AND volume=?"
                params.append(volume)
            with self.open() as db:
                for k,p,body,rank in db.execute(sql+" ORDER BY rank LIMIT 240",params):
                    vec = self.vectors[k]
                    weight = sum(vec.get(w,0) for w in words) / len(words)**.5
                    score = -rank * (1 + weight)
                    if k in exact:
                        score *= 2
                    if (k,p) not in scores or scores[k,p][0] < score:
                        scores[k,p] = score,body
        if browse and not needle:
            return [(k,d["start"],"") for k,d in eligible.items()]
        result = []
        seen = set()
        for k in exact:
            if browse:
                result.append((k,eligible[k]["start"],""))
                seen.add(k)
        for (k,p),(_,text) in sorted(scores.items(),key=lambda pair:-pair[1][0]):
            if browse:
                if k not in seen:
                    result.append((k,p,text))
                    seen.add(k)
            else:
                result.append(self.source(k,p,text))
                if len(result)==6:
                    break
        if browse:
            return result
        if not result and exact and not chapter:
            return [self.page(k,eligible[k]["start"]) for k in exact[:3]]
        if not result and chapter:
            doc = self.docs[chapter]
            return [self.page(chapter,doc["start"])]
        return result

    def lookup(self, question, chapter, category, pin=""):
        if category == CATEGORY:
            page = re.search(r"PDF\s*第\s*(\d{1,6})\s*页",pin,re.I)
            if page and chapter:
                return [self.page(chapter,int(page[1]))]
            return self.search(question,chapter)
        if category or not self.docs:
            return None
        venue = re.search(r"(?i)(?<![a-z])(osdi|nsdi|fast|atc|sosp|eurosys)\s*['’]?(?:20)?(2[0-9])(?!\d)",question)
        code = venue[1].lower()+venue[2] if venue else ""
        ids = re.findall(r"(?<!\d)(?:\d{4}\.\d{5}(?:v\d+)?|10\.1145/\d+\.\d+)(?!\d)",question.casefold())
        candidates = [self.identifiers[key] for key in ids if key in self.identifiers]
        if ids and not candidates:
            return []
        if not candidates:
            candidates = [k for w in re.findall("[a-z0-9μ-]{4,}",question.casefold()) for k in self.aliases.get(w,[])]
        if not candidates and re.search("[A-Za-z]{4,}",question):
            candidates = [k for k,d in self.docs.items() if d["title"].casefold() in question.casefold()]
        named = list(dict.fromkeys(k for k in candidates if not code or self.docs[k]["volume"]==code))
        if (code and code not in self.volumes) or (ids and not named):
            return []
        if not (named or code or re.search("论文|文献|研究进展|研究成果",question)):
            return None
        if code:
            question = question.replace(venue[0],"")
        if named:
            refs = []
            for k in named[:3]:
                start = self.docs[k]["start"]
                refs.append(self.page(k,start))
                refs.extend([r for r in self.search(question,k) if r["page"] != start][:2])
            return refs
        return self.search(question,volume=code)


class Keywords(BaseModel):
    q: str = Field("",max_length=140)
    volume: str = Field("",max_length=12)
    offset: int = Field(0,ge=0)


def routes(index):
    router = APIRouter(prefix="/api/papers", dependencies=[Depends(accounts.current)])

    @router.get("/pdf/{code}")
    def original(code: str):
        if code not in index.documents:
            raise HTTPException(404,"未收录该 PDF")
        return FileResponse(index.folder/(code+".pdf"),media_type="application/pdf",
                            headers={"X-Content-Type-Options":"nosniff"})

    @router.post("/search")
    def search(query: Keywords):
        if query.volume and query.volume not in index.volumes:
            raise HTTPException(404,"未收录该论文集")
        found = index.search(query.q.strip(),volume=query.volume,browse=True)
        return dict(total=len(found),items=[{**index.docs[k],"page":p,"excerpt":text[:380]}
                    for k,p,text in found[query.offset:query.offset+12]])

    @router.get("/page")
    def read(chapter: str=Query(max_length=140),page:int=Query(ge=0)):
        doc = index.docs.get(chapter)
        if not doc:
            raise HTTPException(404,"未收录该论文")
        return dict(doc=doc,source=index.page(chapter,page or doc["start"]))

    return router
