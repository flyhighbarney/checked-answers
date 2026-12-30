// Mirrors checked_answers/schemas.py and docs/API.md. Change those first, never only this.

export const NOTICE = 'General information, not medical advice. Do not enter personal health details.'

export interface Passage {
  id: string
  page_id: string
  title: string
  heading: string
  text: string
  url: string
  publisher: string
}

export interface Hit {
  passage: Passage
  score: number
}

export interface SearchRequest {
  question: string
  top_k?: number
  method?: 'meaning' | 'keyword'
}

export interface SearchResponse {
  hits: Hit[]
  method: string
  notice: string
}

export type PromptVersion = 'A' | 'B'

export interface AnswerRequest {
  question: string
  prompt_version?: PromptVersion
}

export type Status = 'answered' | 'not_sure'
export type ReviewState = 'none' | 'waiting' | 'approved' | 'corrected'

export interface AnswerResponse {
  id: number
  question: string
  status: Status
  answer: string
  reason: string | null
  sources: Hit[]
  found: Hit[]
  prompt_version: string
  model: string
  review_state: ReviewState
  created_at: string
  notice: string
}

export interface ReviewRequest {
  decision: 'approved' | 'corrected'
  corrected_answer?: string | null
  note?: string | null
}

export interface Decision {
  id: number
  answer_id: number
  decision: string
  corrected_answer: string | null
  note: string | null
  created_at: string
}

export interface SearchMethodResult {
  name: string
  hit_at_1: number
  hit_at_5: number
  mrr: number
}

export interface PromptResult {
  prompt_version: string
  questions: number
  answered: number
  right: number
  right_rate: number
}

export interface Dashboard {
  answers_total: number
  answered: number
  not_sure: number
  waiting_review: number
  approved: number
  corrected: number
  approved_rate: number | null
  search_results: SearchMethodResult[]
  prompt_results: PromptResult[]
  notice: string
}

async function request<T>(url: string, body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(
      url,
      body === undefined
        ? undefined
        : {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
          },
    )
  } catch {
    throw new Error('Cannot reach the server. Check that it is running, then try again.')
  }
  if (!response.ok) {
    throw new Error(`The server returned an error (${response.status}). ${await detailOf(response)}`.trim())
  }
  try {
    return (await response.json()) as T
  } catch {
    throw new Error('The server sent a reply this page could not read.')
  }
}

/** FastAPI errors: {detail: string} or, for 422, {detail: [{msg}]}. */
async function detailOf(response: Response): Promise<string> {
  try {
    const { detail } = await response.json()
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) return detail.map((d) => String(d?.msg ?? '')).join(' ')
  } catch {
    // no JSON body
  }
  return ''
}

export const askQuestion = (body: AnswerRequest) => request<AnswerResponse>('/answer', body)

export const listAnswers = (waitingOnly: boolean, limit = 50) =>
  request<AnswerResponse[]>(`/answers?${waitingOnly ? 'review_state=waiting&' : ''}limit=${limit}`)

export const reviewAnswer = (id: number, body: ReviewRequest) =>
  request<AnswerResponse>(`/answers/${id}/review`, body)

export const listDecisions = (id: number) => request<Decision[]>(`/answers/${id}/decisions`)

export const getDashboard = () => request<Dashboard>('/dashboard')

export const errorText = (e: unknown) => (e instanceof Error ? e.message : 'Something went wrong.')
