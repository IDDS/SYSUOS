import re

def build_text_chunks(text: str, chunk_size: int = 500, overlap: int = 80) -> list[str]:
    cleaned = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if not cleaned:
        return []

    # PDF extraction emits real page markers. Never let overlap cross a page:
    # every derived chunk repeats the original marker, so late-page snippets
    # remain traceable without inventing page numbers for other file types.
    markers = list(re.finditer(r"【第([1-9]\d*)页】|【补充说明】", cleaned))
    if markers:
        page_chunks: list[str] = []
        if markers[0].start():
            page_chunks.extend(build_text_chunks(cleaned[:markers[0].start()], chunk_size, overlap))
        for number, marker in enumerate(markers):
            end = markers[number + 1].start() if number + 1 < len(markers) else len(cleaned)
            body = cleaned[marker.end():end].strip()
            prefix = marker.group(0) + "\n"
            available = max(1, chunk_size - len(prefix))
            start = 0
            while start < len(body):
                finish = min(len(body), start + available)
                # Prefer complete table rows/paragraphs. Very long rows still
                # need a bounded split; overlap preserves their nearby context.
                boundary = body.rfind("\n", start + available // 2, finish)
                if finish < len(body) and boundary > start:
                    finish = boundary
                page_chunks.append(prefix + body[start:finish].strip())
                if finish >= len(body):
                    break
                start = max(finish - min(overlap, available // 3), start + 1)
            if not body:
                page_chunks.append(marker.group(0))
        return page_chunks

    if len(cleaned) <= chunk_size:
        return [cleaned]
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = start + chunk_size
        chunks.append(cleaned[start:end])
        if end >= len(cleaned):
            break
        start = max(end - overlap, start + 1)
    return chunks
