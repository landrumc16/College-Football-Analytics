// Schedule-independent browser-test data. Late in a season any fixed school (Georgia, the top-ranked team, even the
// favorite) can run out of games, and suggestion lists, market finders and scenarios only offer schools with an
// upcoming forecast. Tests choose schools from the report being tested instead of hardcoding them.
export const pendingIds = report => new Set(report.schedule.filter(g => !g.completed).map(g => g.game_id))
export function pendingGames(report, { fbsOnly = false } = {}) {
  const pending = pendingIds(report), fbs = new Set(report.rankings.map(t => t.team))
  return report.predictions.filter(p => pending.has(p.game_id) && (!fbsOnly || (fbs.has(p.home) && fbs.has(p.away))))
}
export function pendingSchools(report, { fbsOnly = false, exclude = [] } = {}) {
  return [...new Set(pendingGames(report, { fbsOnly }).flatMap(p => [p.home, p.away]))].filter(t => !exclude.includes(t)).sort()
}
export const hasPendingGame = (report, team, options) => pendingSchools(report, options).includes(team)
// School names from data can contain regex syntax, e.g. "Miami (FL)"; escape them before building a RegExp.
export const escapeRegExp = text => String(text).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
