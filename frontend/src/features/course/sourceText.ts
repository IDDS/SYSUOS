import type {Source} from './useCourse'

// PDF slides wrap bullet text to fit narrow columns. Keep headings and code on separate lines.
export function displayText(source:Source){
  if(source.category!=='课件'||!source.file.toLowerCase().endsWith('.pdf'))return source.text
  const lines=source.text.split(/\r?\n/)
  if(lines.length>1 && lines[0].trim()===String(source.page))lines.shift()
  const result:string[]=[]
  for(const raw of lines){
    const line=raw.trim().replace(/^(?:[•Ø]|v\s)\s*/, '• ')
    const last=result.at(-1)
    if(last?.startsWith('• ') && /[\p{Script=Han},，、]$/u.test(last) && /^\p{Script=Han}/u.test(line)){
      result[result.length-1]+=line
    }else result.push(line)
  }
  return result.join('\n').trim() || source.text
}
