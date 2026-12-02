import { describe, expect, it } from 'vitest'
import { compareFirstSeen } from './jobOrder'

const job = (external_id: string, first_seen: string, posted_at: string | null, source = 'jobstreet') =>
  ({ source, external_id, first_seen, posted_at }) as Parameters<typeof compareFirstSeen>[0]

const ids = (jobs: Parameters<typeof compareFirstSeen>[0][]) => jobs.map((j) => j.external_id)
const newestFirst = (jobs: Parameters<typeof compareFirstSeen>[0][]) =>
  ids([...jobs].sort((a, b) => -compareFirstSeen(a, b)))

describe('compareFirstSeen', () => {
  it('orders by when the job was found', () => {
    const jobs = [job('a', '2026-11-01T00:00:00Z', null), job('b', '2026-11-02T00:00:00Z', null)]
    expect(newestFirst(jobs)).toEqual(['b', 'a'])
  })

  it('breaks a scrape batch tie on the post date, newest first, undated last', () => {
    const found = '2026-11-02T00:00:00Z'
    const jobs = [
      job('old', found, '2026-10-01T00:00:00Z'),
      job('undated', found, null),
      job('new', found, '2026-10-20T00:00:00Z'),
    ]
    expect(newestFirst(jobs)).toEqual(['new', 'old', 'undated'])
  })

  it('then on the job key, so the order is the same whatever order the jobs arrive in', () => {
    const found = '2026-11-02T00:00:00Z'
    const posted = '2026-10-20T00:00:00Z'
    const jobs = [job('1', found, posted), job('3', found, posted), job('2', found, posted)]
    expect(newestFirst(jobs)).toEqual(['3', '2', '1'])
    expect(newestFirst([...jobs].reverse())).toEqual(['3', '2', '1'])
  })
})
