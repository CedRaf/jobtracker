import type { Job } from '../data/types'

type Dated = Pick<Job, 'first_seen' | 'posted_at' | 'source' | 'external_id'>

const time = (value: string | null) => (value ? Date.parse(value) : null)

/** Earlier first; a missing date counts as older than any date. */
function compareDates(a: string | null, b: string | null) {
  const ta = time(a)
  const tb = time(b)
  if (ta === tb) return 0
  if (ta === null) return -1
  if (tb === null) return 1
  return ta - tb
}

/**
 * Oldest first by when the job was found. A scrape's jobs all share first_seen,
 * so ties go to the listing's post date, then the job's key. None of these
 * change when you edit a job, so starring it or adding a note never moves it.
 * Negate for newest first.
 */
export function compareFirstSeen(a: Dated, b: Dated) {
  return (
    compareDates(a.first_seen, b.first_seen) ||
    compareDates(a.posted_at, b.posted_at) ||
    a.source.localeCompare(b.source) ||
    a.external_id.localeCompare(b.external_id)
  )
}
