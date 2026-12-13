function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function renderInlineMarkdown(text: string): string {
  return escapeHtml(text)
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+)`/g, '<code>$1</code>')
}

function normalizeStreamingMarkdown(text: string): string {
  return text
    .replace(/\r\n/g, '\n')
    // A real list marker is followed by whitespace. Requiring it keeps an
    // opening `**` after punctuation from being mistaken for a bullet.
    .replace(/([。！？；])(?=(?:\d+[.、]|[-*])\s+)/g, '$1\n')
    // The second `*` in a closing `**` is followed by whitespace too. Exclude
    // candidates preceded by `*` so bold text stays intact while inline list
    // markers such as `正文- 项目` can still be moved onto their own line.
    .replace(/([^\n*])((?:\d+[.、]|[-*])\s+)/g, '$1\n$2')
    .replace(/\n{3,}/g, '\n\n')
}

type ListKind = 'ul' | 'ol'

function listItem(line: string): { kind: ListKind; level: number; text: string } | null {
  const match = line.match(/^(\s*)(?:(\d+)[.、]|([-*]))\s+(.+)$/)
  if (!match) return null
  return {
    kind: match[2] ? 'ol' : 'ul',
    level: match[1].replace(/\t/g, '  ').length >= 2 ? 1 : 0,
    text: match[4],
  }
}

function renderList(lines: string[], start: number): { html: string; next: number } {
  const first = listItem(lines[start])!
  const tag = first.kind
  const items: string[] = []
  let index = start

  while (index < lines.length) {
    const current = listItem(lines[index])
    if (!current || current.level !== 0 || current.kind !== tag) break
    let content = renderInlineMarkdown(current.text)
    const nestedLines: string[] = []
    let lookahead = index + 1
    while (lookahead < lines.length) {
      const nested = listItem(lines[lookahead])
      if (!nested || nested.level !== 1) break
      nestedLines.push(lines[lookahead].replace(/^\s+/, ''))
      lookahead += 1
    }
    if (nestedLines.length) {
      const nestedKind = listItem(nestedLines[0])?.kind || 'ul'
      const nestedItems = nestedLines
        .map((line) => listItem(line))
        .filter((item): item is NonNullable<typeof item> => Boolean(item))
        .map((item) => `<li>${renderInlineMarkdown(item.text)}</li>`)
        .join('')
      content += `<${nestedKind} class="nested-list">${nestedItems}</${nestedKind}>`
    }
    items.push(`<li>${content}</li>`)
    index = lookahead
  }

  return { html: `<${tag}>${items.join('')}</${tag}>`, next: index }
}

export function formatChatMarkdown(text: string): string {
  const normalized = normalizeStreamingMarkdown(text.trim())
  if (!normalized) return ''
  const lines = normalized.split('\n')
  const blocks: string[] = []
  let paragraph: string[] = []

  const flushParagraph = () => {
    if (!paragraph.length) return
    blocks.push(`<p>${paragraph.map((line) => renderInlineMarkdown(line.trim())).join('<br>')}</p>`)
    paragraph = []
  }

  let index = 0
  while (index < lines.length) {
    const line = lines[index]
    if (!line.trim()) {
      flushParagraph()
      index += 1
      continue
    }
    const heading = line.trim().match(/^(#{1,3})\s+(.+)$/)
    if (heading) {
      flushParagraph()
      const level = Math.min(heading[1].length + 2, 5)
      blocks.push(`<h${level}>${renderInlineMarkdown(heading[2])}</h${level}>`)
      index += 1
      continue
    }
    const item = listItem(line)
    if (item && item.level === 0) {
      flushParagraph()
      const rendered = renderList(lines, index)
      blocks.push(rendered.html)
      index = rendered.next
      continue
    }
    paragraph.push(line)
    index += 1
  }
  flushParagraph()
  return blocks.join('')
}
