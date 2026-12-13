"""Build the private paper index from the approved, unchanged proceedings and preprint PDFs."""
import gzip
import hashlib
import json
import math
import os
import re
import sqlite3
import subprocess
import unicodedata
from collections import Counter
from pathlib import Path

import pymupdf
from book_search import GROUPS
from chunking import build_text_chunks

ROOT = Path(__file__).parent
FOLDER = ROOT / "proceedings"


def norm(s):
    return re.sub("[^a-z0-9]", "", unicodedata.normalize("NFKD", s).lower())


def extract(raw):
    text = unicodedata.normalize("NFKC", raw).replace("\x00", "")
    text = re.sub(r"(?m)^.*(?:USENIX Association|USENIX (?:Symposium|Conference|Annual Technical Conference)).*$", "", text)
    text = re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", text)
    return re.sub(r"(?<![.!?])\n(?=[a-z])", " ", text).strip()


def scanned_columns(page):
    # Some two-column pages contain only a machine-readable footer.
    w,h = page.rect.width, page.rect.height
    columns = []
    for left,right in [(0,w/2),(w/2,w)]:
        image = page.get_pixmap(matrix=pymupdf.Matrix(4,4),clip=(left,0,right,h-53))
        text = subprocess.run([os.environ.get("TESSERACT","tesseract"),"stdin","stdout",
                               "-l","eng","--psm","6"],input=image.tobytes("png"),
                              check=True,timeout=45,stdout=subprocess.PIPE).stdout.decode()
        columns.append(text)
    return extract("\n".join(columns))

def features(title, pages):
    # Weight the first page and title more than repeated terms in the body.
    words = Counter(re.findall("[a-z][a-z0-9]{2,}", (pages[0] * 3 + " ".join(pages)).lower()))
    for w in re.findall("[a-z][a-z0-9]{2,}", title.lower()):
        words[w] += 120
    return words


def add_vectors(db, corpus):
    df = Counter(w for words in corpus.values() for w in words)
    vectors = {}
    for key, terms in corpus.items():
        weights = Counter({w: (1 + math.log(n)) * math.log((len(corpus)+1)/(df[w]+1))
                           for w, n in terms.items() if df[w] > 1 and n > 1})
        top = weights.most_common(120)
        length = math.sqrt(sum(v*v for _, v in top)) or 1
        vectors[key] = {w: round(v/length, 6) for w, v in top}
    for key, vec in vectors.items():
        scores = Counter({other: sum(v*vec.get(w, 0) for w, v in b.items())
                          for other, b in vectors.items() if other != key})
        related = [k for k, score in scores.most_common(4) if score >= .07]
        db.execute("UPDATE papers SET vector=?,related=? WHERE chapter=?",
                   (json.dumps(vec), json.dumps(related), key))


def documents(entries):
    for code, spec in json.loads((ROOT/"paper_volumes.json").read_text()).items():
        if not re.fullmatch(r"(?:osdi|nsdi|fast|atc)\d\d",code):
            raise ValueError(code)
        yield code, code, spec, spec["papers"], None
    for spec in json.loads((ROOT/"paper_preprints.json").read_text()):
        item = entries[spec["doi"]]
        title = spec["title"].removesuffix(" (Extended Version)").removesuffix(" [Technical Report]")
        authors = {norm(a) for a in spec["authors"].split(", ")} - {""}
        if (norm(title) != norm(item["title"]) or
                authors.isdisjoint(norm(a) for a in item["authors"].split(", ")) or
                item["venue"] not in {"SOSP","EuroSys"} or
                not re.fullmatch(r"https://doi\.org/10\.1145/\d+\.\d+", spec["doi"]) or
                not re.fullmatch(r"\d{4}\.\d{5}v[1-9]\d*", spec["version"]) or
                not re.fullmatch(r"https://creativecommons\.org/licenses/by(?:-sa)?/4\.0/",spec["license"])):
            raise ValueError(spec["doi"])
        code = item["venue"].lower() + str(item["year"])[-2:]
        edition = {k:spec[k] for k in ("title","authors","version","license")}
        note = "作者预印本，正文和页码可能与会议版不同。"
        yield "arxiv-"+spec["version"], code, spec, [(spec["doi"],1,spec["pages"],spec["title"],note)], edition


def build():
    os.umask(0o077)
    with gzip.open(ROOT/"dist/lessons/bibliography.json.gz") as f:
        entries = {r["url"]:r for r in json.load(f)}
    part = FOLDER / ("index-" + str(os.getpid()) + ".tmp")
    db = sqlite3.connect(part)
    db.executescript("""
        CREATE TABLE papers(chapter TEXT PRIMARY KEY,volume TEXT,start INTEGER,end INTEGER,
          title TEXT,authors TEXT,url TEXT UNIQUE,note TEXT,topics TEXT,related TEXT,vector TEXT,
          document TEXT NOT NULL,edition TEXT);
        CREATE TABLE pages(document TEXT,page INTEGER,body TEXT, PRIMARY KEY(document,page));
        CREATE VIRTUAL TABLE chunks USING fts5(chapter UNINDEXED,volume UNINDEXED,page UNINDEXED,
          body,tokenize='porter unicode61');
    """)
    corpus = {}
    for document, code, spec, articles, edition in documents(entries):
        file = FOLDER / (document+".pdf")
        with file.open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest() != spec["sha256"]:
                raise ValueError(f"Unverified edition: {file.name}")
        with pymupdf.open(file) as doc:
            if edition:
                version = edition["version"]
                if len(doc) != spec["pages"] or not re.search(re.escape(version)+r"(?!\d)", doc[0].get_text() + doc.get_xml_metadata()):
                    raise ValueError(f"Wrong version: {document}")
            previous = 0
            for slug, first, last, expected, note in articles:
                url = slug if edition else f"https://www.usenix.org/conference/{code}/presentation/{slug}"
                item = entries[url]
                title = item["title"]
                chapter = title if len(title) <= 140 else title[:125] + "… " + code + "-" + str(first)
                if not previous < first <= last <= len(doc):
                    raise ValueError((code, first, last))
                previous = last
                pages = [extract(doc[i].get_text()) for i in range(first-1,last)]
                if norm(expected or title) not in norm(pages[0][:1100]):
                    raise ValueError((code, first, title))
                overview = (title + "\n" + pages[0][:2300]).lower()
                topics = [g[0] for g in GROUPS if any(t.isascii() and len(t)>2 and
                          re.search(r"\b"+re.escape(t)+r"s?\b", overview) for t in g)]
                db.execute("INSERT INTO papers VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (chapter,code,first,last,title,item["authors"],url,note,
                            json.dumps(topics[:8],ensure_ascii=False),"[]","{}",document,
                            json.dumps(edition,ensure_ascii=False)))
                for p, text in enumerate(pages,first):
                    if not text:
                        text = scanned_columns(doc[p-1])
                        print("OCR",code,p,len(text),flush=True)
                    if not text:
                        raise ValueError(f"No text at {code} {p}")
                    db.execute("INSERT INTO pages VALUES(?,?,?)",(document,p,text))
                    db.executemany("INSERT INTO chunks VALUES(?,?,?,?)",
                                   [(chapter,code,p,c) for c in build_text_chunks(text,1450,160)])
                corpus[chapter] = features(title,pages)
        print(document, len(articles), flush=True)
    add_vectors(db,corpus)
    db.execute("INSERT INTO chunks(chunks) VALUES('optimize')")
    db.commit()
    print("papers, pages, chunks",*(db.execute("SELECT count(*) FROM "+table).fetchone()[0]
                                     for table in ("papers","pages","chunks")))
    db.close()
    part.replace(FOLDER/"index.sqlite3")


if __name__ == "__main__":
    build()
