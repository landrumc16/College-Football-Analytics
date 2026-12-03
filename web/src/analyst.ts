// V10 M9 (unit-tested): natural-language questions for the Structured Football Analyst. A fixed grammar maps a typed
// question to one supported intent and its schools (names and verified aliases from the shared school search); the
// answer comes only from briefing.answer over published evidence. Nothing is generated: anything outside the grammar is
// declined with the supported forms.
import { answer, type Answer, type QuestionId, type Snapshot, type Sources } from './briefing'
import { normalize, SCHOOL_ALIASES } from './schoolSearch'

export type Parsed = { intent: QuestionId | null; teams: string[]; usedFavorite: boolean; declined: string | null }

/** Aliases that name more than one school in the list (e.g. "Miami"), found in the text. */
export function ambiguous(text: string, schools: string[]): string[][] {
  const q = ` ${normalize(text)} `
  return Object.entries(SCHOOL_ALIASES).map(([alias, names]) => [alias, names.filter(n => schools.includes(n))] as const)
    .filter(([alias, names]) => names.length > 1 && q.includes(` ${normalize(alias)} `)).map(([, names]) => names)
}

/** Ordered: the first matching rule wins, so specific forms come before general ones. */
const RULES: [QuestionId, RegExp][] = [
  ['changes', /\b(since (my|the) last visit|what( s| is| has|s) (new|changed)|changed since|any changes|what changed)\b/],
  ['reliability', /\b(accura\w*|reliab\w*|track record|how often (is|are) (the |your )?(model|forecasts?|predictions?) right|brier|trust (the |your )?(model|forecasts?|predictions?)|calibrat\w*)\b/],
  ['playoff', /\b(playoffs?|cfp|bracket|make the field|in the field|seed(ed|ing)?|first round bye|bye|clinch\w*|eliminat\w*|at large|automatic bid|national (title|championship)|conference (title|championship)|win the (big ten|big 12|sec|acc)|title (game|chances?)|get in|results? (that )?help\w*|root for|cheer for|what needs to happen)\b/],
  ['history', /\b(histor\w*|past teams?|similar|resembl\w*|comparable|compare to (past|previous)|remind\w* (me|you) of|which (old|earlier|previous) team)\b/],
  ['personnel', /\b(coach\w*|quarterbacks?|qb|roster|injur\w*|personnel|transfers?|retention|starters?|suspend\w*|availability|depth chart)\b/],
  ['momentum', /\b(momentum|form|trend\w*|hot|cold|lately|recent(ly)?|improv\w*|declin\w*|getting (better|worse)|last (few|four|three) games)\b/],
  ['weaknesses', /\b(weak\w*|vulnerab\w*|concerns?|problems?|worst|struggl\w*|holes?|liabilit\w*)\b/],
  ['strengths', /\b(strengths|best at|good at|excel\w*|what do(es)? (they|it|\w+( \w+)?) do (best|well)|advantages?)\b/],
  ['record', /\b(record|lucky|misleading|deserv\w*|overrated|underrated|fluke|flatter\w*)\b/],
  ['next', /\b(next (game|week|opponent)|this week|who do(es)? (they|it) play|upcoming|play next|win (on|this|next) (saturday|friday|week)|chances? (to|of) win(ning)? (the |their )?next)\b/],
  ['strength', /\b(how good|how strong|really good|rating|power rank\w*|best team|strength|how do(es)? .* rank|where do(es)? .* rank)\b/],
]
const MATCHUP = /\b(match(es)? up|matchup|vs\.?|versus|against|beat|play(ing)?|would win|who wins|head to head)\b/
const DECLINE: [RegExp, string][] = [
  [/\b(bet|bets|betting|bettors?|wager\w*|gambl\w*|parlays?|lock of the week|cover (the )?spread|against the spread)\b/, 'Betting advice is not provided. Market Analysis compares a market price with the model without recommending a wager.'],
  [/\b(weather|tickets?|tv|channel|kickoff time|stream\w*)\b/, 'Broadcast, ticket and weather details are not in the published analytics.'],
]

/** Schools named in the text, longest name first; aliases only for schools in the list. */
export function findSchools(text: string, schools: string[]): string[] {
  const q = ` ${normalize(text)} `
  const hits: { school: string; at: number; len: number }[] = []
  const taken: [number, number][] = []
  // The first occurrence that no longer name has claimed: in "Texas Tech ... Texas", "Texas" is the second mention.
  const claim = (school: string, phrase: string) => {
    for (let at = q.indexOf(` ${phrase} `); at >= 0; at = q.indexOf(` ${phrase} `, at + 1)) {
      if (taken.some(([s, e]) => at < e && at + phrase.length + 1 > s)) continue
      taken.push([at, at + phrase.length + 1]); hits.push({ school, at, len: phrase.length })
      return
    }
  }
  for (const school of [...schools].sort((a, b) => normalize(b).length - normalize(a).length)) claim(school, normalize(school))
  for (const [alias, names] of Object.entries(SCHOOL_ALIASES)) {
    const options = names.filter(n => schools.includes(n))
    if (options.length === 1) claim(options[0], normalize(alias))
  }
  const seen = new Set<string>()
  return hits.sort((a, b) => a.at - b.at).map(h => h.school).filter(s => !seen.has(s) && seen.add(s))
}

export function parse(question: string, schools: string[], favorite: string | null): Parsed {
  const text = normalize(question).replace(/\bvs\b/g, 'vs')
  for (const [pattern, reason] of DECLINE) if (pattern.test(text)) return { intent: null, teams: [], usedFavorite: false, declined: reason }
  let teams = findSchools(question, schools)
  const unclear = ambiguous(question, schools).filter(names => !names.some(n => teams.includes(n)))
  if (unclear.length) return { intent: null, teams, usedFavorite: false, declined: `Which school: ${unclear[0].join(' or ')}?` }
  const ours = /\b(we|us|our|ours)\b/.test(text)
  let intent: QuestionId | null = (teams.length >= 2 || (teams.length === 1 && ours)) && MATCHUP.test(text) ? 'matchup' : null
  if (!intent) intent = RULES.find(([, pattern]) => pattern.test(text))?.[0] ?? null
  if (!intent && (teams.length >= 2 || /\bmatch ?up\b/.test(text))) intent = 'matchup'
  if (!intent) return { intent: null, teams, usedFavorite: false, declined: 'This question is outside the supported forms.' }
  let usedFavorite = false
  if (!teams.length && intent !== 'reliability') {
    if (!favorite) return { intent, teams, usedFavorite, declined: 'Name a school, or save a favorite team so questions can refer to it.' }
    teams = [favorite]; usedFavorite = true
  }
  if (intent === 'matchup' && teams.length < 2) {
    if (favorite && teams[0] !== favorite) { teams = [favorite, teams[0]]; usedFavorite = true }
    else return { intent, teams, usedFavorite, declined: 'Name two different schools, for example "How does Texas Tech match up with Utah?"' }
  }
  return { intent, teams, usedFavorite, declined: null }
}

export const SUPPORTED_FORMS = [
  'Will Texas Tech make the playoff?', 'How does Texas Tech match up with Utah?', 'Who does Georgia play next?',
  'How good is Indiana really?', 'Is Miami (FL) trending up?', 'What are Oregon\'s weaknesses?', 'What does BYU do best?',
  'Is Texas Tech\'s record misleading?', 'Which past teams resemble Georgia?', 'What is known about Alabama\'s coach and roster?',
  'How accurate are your predictions?', 'What changed since my last visit?',
]

export type Reply = { parsed: Parsed; result: Answer | null }

/** Parse and answer one typed question. Declined questions return no answer and the reason. */
export function ask(question: string, schools: string[], favorite: string | null, s: Sources, previous: (team: string) => Snapshot | null | undefined): Reply {
  const parsed = parse(question, schools, favorite)
  if (parsed.declined || !parsed.intent) return { parsed, result: null }
  const team = parsed.teams[0] ?? favorite ?? schools[0]
  return { parsed, result: answer(parsed.intent, team, s, previous(team), parsed.teams[1] ?? null) }
}
