/** The incumbent's current-ratings matchup calculation (Compare Teams and the Market calculator): rating gap plus the
 * home edge (none at a neutral site) on a logistic scale. Not a published game forecast. */
export type Rated = { team: string; rating: number }
export const hypothetical = (home: Rated, away: Rated, neutral: boolean, scale = 18, homeEdge = 3) => {
  const margin = home.rating - away.rating + (neutral ? 0 : homeEdge)
  const homeProbability = 1 / (1 + Math.pow(10, -margin / scale))
  const certainty = Math.max(homeProbability, 1 - homeProbability)
  const confidence = certainty > .8 ? 'Strong' : certainty > .65 ? 'Likely' : certainty > .55 ? 'Lean' : 'Toss-up'
  return { margin, homeProbability, winner: homeProbability >= .5 ? home.team : away.team, confidence }
}
