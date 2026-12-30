import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import App from '../src/App.vue'
import { NOTICE, type AnswerResponse, type Dashboard, type Hit } from '../src/api'

const hit = (n: number): Hit => ({
  score: 0.5,
  passage: {
    id: `p${n}`,
    page_id: `page${n}`,
    title: `Title ${n}`,
    heading: `Heading ${n}`,
    text: `Passage text ${n}`,
    url: `https://example.org/${n}`,
    publisher: 'Test publisher',
  },
})

const answer = (over: Partial<AnswerResponse> = {}): AnswerResponse => ({
  id: 1,
  question: 'A test question?',
  status: 'answered',
  answer: 'First claim [2]. Outside [9].',
  reason: null,
  sources: [hit(2)],
  found: [hit(1), hit(2), hit(3)],
  prompt_version: 'A',
  model: 'test-model',
  review_state: 'none',
  created_at: '2026-01-01T10:00:00Z',
  notice: NOTICE,
  ...over,
})

const emptyDashboard: Dashboard = {
  answers_total: 0,
  answered: 0,
  not_sure: 0,
  waiting_review: 0,
  approved: 0,
  corrected: 0,
  approved_rate: null,
  search_results: [],
  prompt_results: [],
  notice: NOTICE,
}

function mockFetch(reply: (url: string) => unknown) {
  const fn = vi.fn(async (url: string, _init?: RequestInit) => new Response(JSON.stringify(reply(url))))
  vi.stubGlobal('fetch', fn)
  return fn
}

let wrapper: ReturnType<typeof mount> | undefined

async function open(view: string) {
  location.hash = `#/${view}`
  wrapper = mount(App, { attachTo: document.body })
  await flushPromises()
  return wrapper
}

async function ask(reply: AnswerResponse) {
  const fetch = mockFetch(() => reply)
  const page = await open('ask')
  await page.get('#question').setValue('A test question?')
  await page.get('form').trigger('submit')
  await flushPromises()
  return { page, fetch }
}

afterEach(() => {
  wrapper?.unmount()
  vi.unstubAllGlobals()
})

describe('Ask', () => {
  it('maps marker [n] to found[n-1] and lists only cited sources', async () => {
    const { page, fetch } = await ask(answer())
    expect(JSON.parse(fetch.mock.calls[0]![1]!.body as string)).toEqual({
      question: 'A test question?',
      prompt_version: 'A',
    })
    const markers = page.findAll('a.marker')
    expect(markers.map((m) => m.text())).toEqual(['[2]'])
    expect(page.get('.answer-text').text()).toContain('Outside [9].')
    expect(page.findAll('.passage')).toHaveLength(1)
    const target = page.get(markers[0]!.attributes('href')!)
    expect(target.text()).toContain('Title 2')
    expect(target.get('a').attributes('rel')).toBe('noopener noreferrer')
    await markers[0]!.trigger('click')
    expect(document.activeElement).toBe(target.element)
    expect(location.hash).toBe('#/ask')
  })

  it('shows the not-sure state with its reason and the closest passages', async () => {
    const { page } = await ask(
      answer({ status: 'not_sure', reason: 'weak_match', answer: 'Hidden text', sources: [], review_state: 'waiting' }),
    )
    const box = page.get('.unsure')
    expect(box.text()).toContain("I'm not sure")
    expect(box.text()).toContain('did not match the question closely enough')
    expect(box.text()).toContain('saved for a person to review')
    expect(page.text()).toContain('Closest passages found')
    expect(page.findAll('.passage')).toHaveLength(3)
    expect(page.text()).not.toContain('Hidden text')
  })

  it('does not send a question that is too short', async () => {
    const fetch = mockFetch(() => answer())
    const page = await open('ask')
    await page.get('#question').setValue('  a ')
    await page.get('form').trigger('submit')
    expect(fetch).not.toHaveBeenCalled()
    expect(page.text()).toContain('3 to 300 characters')
  })

  it('renders API text as text', async () => {
    const { page } = await ask(answer({ answer: '<img src=x onerror=alert(1)>' }))
    expect(page.find('.result img').exists()).toBe(false)
    expect(page.get('.answer-text').text()).toBe('<img src=x onerror=alert(1)>')
  })
})

describe('every view', () => {
  it.each(['ask', 'review', 'dashboard'])('shows the notice on %s', async (view) => {
    mockFetch((url) => (url.startsWith('/answers') ? [] : emptyDashboard))
    const page = await open(view)
    expect(page.get('footer').text()).toBe(NOTICE)
  })
})

describe('Review', () => {
  it('needs text before a correction is sent', async () => {
    const waiting = answer({ review_state: 'waiting' })
    const fetch = mockFetch((url) =>
      url.endsWith('/review') ? { ...waiting, review_state: 'corrected' } : [waiting],
    )
    const page = await open('review')
    expect(fetch.mock.calls[0]![0]).toBe('/answers?review_state=waiting&limit=50')

    await page.get('button.correct').trigger('click')
    await page.get('textarea').setValue('   ')
    await page.get('.actions form').trigger('submit')
    expect(fetch).toHaveBeenCalledTimes(1)
    expect(page.text()).toContain('Write the corrected answer before saving.')

    await page.get('textarea').setValue(' Better text ')
    await page.get('.actions form').trigger('submit')
    await flushPromises()
    expect(fetch.mock.calls[1]![0]).toBe('/answers/1/review')
    expect(JSON.parse(fetch.mock.calls[1]![1]!.body as string)).toEqual({
      decision: 'corrected',
      corrected_answer: 'Better text',
      note: null,
    })
    expect(page.get('.tag').text()).toBe('Corrected')
  })

  it('labels approving a not-sure answer', async () => {
    mockFetch(() => [answer({ status: 'not_sure', reason: 'model_offline', review_state: 'waiting' })])
    const page = await open('review')
    expect(page.get('button.approve').text()).toBe('Approve: saying not sure was right')
  })
})

describe('Dashboard', () => {
  it('says there are no reviews when the approved rate is null', async () => {
    mockFetch(() => emptyDashboard)
    const page = await open('dashboard')
    expect(page.get('.rate').text()).toContain('No reviews yet')
    expect(page.get('.rate').text()).not.toContain('%')
    expect(page.text().match(/Not measured yet/g)).toHaveLength(2)
  })
})
