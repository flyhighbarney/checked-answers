import type { AnswerResponse, Hit } from './api'

export type Segment = { text: string } | { marker: number }

/** Split an answer into text and [n] markers. Marker n means found[n-1]; others stay text. */
export function segments(answer: string, foundCount: number): Segment[] {
  const out: Segment[] = []
  let text = ''
  answer.split(/(\[\d+\])/).forEach((part, i) => {
    const n = i % 2 === 1 ? Number(part.slice(1, -1)) : 0
    if (n >= 1 && n <= foundCount) {
      if (text) out.push({ text })
      out.push({ marker: n })
      text = ''
    } else {
      text += part
    }
  })
  if (text) out.push({ text })
  return out
}

export interface Numbered {
  n: number
  hit: Hit
}

export const allFound = (a: AnswerResponse): Numbered[] => a.found.map((hit, i) => ({ n: i + 1, hit }))

/** The cited passages, keeping their found[] numbers so they match the markers. */
export function citedSources(a: AnswerResponse): Numbered[] {
  const ids = new Set(a.sources.map((s) => s.passage.id))
  const marked = new Set(
    segments(a.answer, a.found.length).flatMap((s) => ('marker' in s ? [s.marker] : [])),
  )
  return allFound(a).filter(({ n, hit }) => marked.has(n) || ids.has(hit.passage.id))
}

const REASONS: Record<string, string> = {
  weak_match: 'The pages in this collection did not match the question closely enough.',
  model_unsure: 'The model read the closest passages and could not answer from them.',
  bad_citation: 'The answer did not point to the passages correctly, so it is not shown as an answer.',
  model_offline: 'The model that writes answers could not be reached.',
}

export const reasonText = (reason: string | null) =>
  (reason && REASONS[reason]) || 'No reason was recorded.'

export function stateLabel(a: AnswerResponse): string {
  switch (a.review_state) {
    case 'waiting':
      return 'Waiting for review'
    case 'approved':
      return a.status === 'not_sure' ? 'Approved: saying not sure was right' : 'Approved'
    case 'corrected':
      return 'Corrected'
    default:
      return 'Not reviewed'
  }
}

export function formatDate(value: string): string {
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' })
}

export const percent = (share: number) => `${Math.round(share * 1000) / 10}%`

/** Only web links become links; anything else from the API is not clickable. */
export const safeUrl = (url: string) => (/^https?:\/\//i.test(url) ? url : null)
