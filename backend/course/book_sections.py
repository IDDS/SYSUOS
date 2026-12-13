"""Reassemble sections only from contiguous, already indexed textbook records."""
from collections import defaultdict
from hashlib import sha256
import re

from reading import excerpt


HEADING = re.compile(r"(?m)^(\d{1,2})\.(\d{1,2})[ \t]+([A-Z][^\n]{1,95})$")


def _ranges(text, unit, file):
    if unit == "片段":
        yield 0, len(text), file
        return
    headings = [h for h in HEADING.finditer(text)
                if not re.search(r"(?:\.\s*){3}|\s\d+\s*$", h[3])]
    for start, end in zip(headings, headings[1:]):
        # Do not guess where a chapter ends. Skip page headers, contents and exercise lists.
        if start[1] != end[1] or int(end[2]) != int(start[2])+1:
            continue
        if end.start()-start.start() < 450 or re.search(r"(?im)^(?:exercises|practice exercises|problems)\s*$",
                                                        text[start.end():end.start()]):
            continue
        yield start.start(), end.start(), start[0].strip()


def _join(rows):
    parts, spans = [], []
    previous = ""
    offset = 0
    for key, row in rows:
        text = row["text"]
        if previous:
            same_page = row["unit"] == "片段" or row["page"] == spans[-1][1]["page"]
            overlap = 0
            if same_page:
                # The two indexers use 60 and 90 characters of overlap, with whitespace stripped.
                overlap = next((n for n in range(min(90,len(previous),len(text)), 19, -1)
                                if previous.endswith(text[:n])), 0)
            if not overlap:
                parts.append("\n")
                offset += 1
            else:
                text = text[overlap:]
        parts.append(text)
        spans.append((key, row, offset, offset+len(text)))
        offset += len(text)
        previous = row["text"]
    return "".join(parts), spans


def book_sections(entries):
    files = defaultdict(list)
    for key, row in entries.items():
        files[row["chapter"], row["file"], row.get("url","").split("#")[0]].append((key,row))
    sections, links = {}, {}
    for rows in files.values():
        first = rows[0][1]
        text, spans = _join(rows)
        for start, end, title in _ranges(text, first["unit"], first["file"]):
            included = [(key, row, left, right) for key,row,left,right in spans if left < end and right > start]
            if not included:
                continue
            pages = [row["page"] for _,row,_,_ in included]
            if any(b-a not in (0,1) for a,b in zip(pages,pages[1:])):
                continue
            source = included[0][1]
            body = text[start:end].strip()
            if not body or len(body) > 120_000:
                continue
            digest = sha256((included[0][0]+body).encode()).hexdigest()[:24]
            sid = "section-" + digest
            unit = source["unit"] if pages[0] == pages[-1] else f"–{pages[-1]} {source['unit']}"
            sections[sid] = dict(excerpt({**source, "text":body}), unit=unit, section_title=title, passage_id=sid)
            for key, _, left, right in included:
                # Avoid advertising a different section for hits on a boundary.
                if left >= start and right <= end:
                    links[key] = sid
    return sections, links
