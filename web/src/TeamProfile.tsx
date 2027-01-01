import { IntelligenceProfile } from './Intelligence'
import { LineupAdvisoryNotice } from './LineupAdvisory'
import { StatExplain, Takeaway } from './StatExplain'
import { profileTakeaway } from './statTakeaways'
import SchoolSearch from './SchoolSearch'
import { MOMENTUM_GAMES, MOMENTUM_WEIGHT, rankedStrength } from './strengthScores'
import ProgramContext from './ProgramContext'
import ProgramFile from './ProgramFile'
import ProgramReportCard, { useReportCards } from './ProgramReportCard'
import SeasonRecap from './SeasonRecap'
import HistoricalResults from './HistoricalResults'
import { useEffect, useState, type ReactNode } from 'react'
import { SectionTabs } from './Navigation'
import TeamNextGame, { roundLabel } from './TeamNextGame'
import { fromPostseason, lostCfpGame, postseasonStatus, teamForecast, type Postseason } from './nextGame'

export type ProfileSection = 'overview' | 'schedule' | 'history' | 'card'
const profileSections = [{ id: 'overview', label: 'Overview' }, { id: 'schedule', label: 'Schedule & Predictions' }, { id: 'history', label: 'Historical Intelligence' }, { id: 'card', label: 'Program Report Card' }] as const
import { isPublishedHistoricalIntelligence } from './historicalPublication'
import { recentForm, trackedWinsAboveExpected, winsVsCurrentTop25 } from './programMetrics'
import { TeamResearch } from './ResearchNotes'

type WindowScore = { rank: number | null; strength: number | null; seasons_available: number; seasons_required: number; years?: number[]; sources?: { season: number; source: string }[] }
type History = { team: string; program_rankings: Record<string, WindowScore> | null; trajectory: { long_term: { classification: string }; medium_term?: { classification: string }; recent: { classification: string } } | null; hype: Record<string, { historical_tendency: string; dropped_out: number; entered_top25: number }> }
type HistoryPayload = { schema_version: number; status: string; programs: History[] }
type Team = { team: string; rank: number; rating: number; wins: number; losses: number; projected_wins: number }
type Poll = { ap_top25: { team: string; rank: number }[]; coaches_top25: { team: string; rank: number }[] }
type Cfp = { team: string; cfp_field: number; national_title: number }
type ScheduleGame = { game_id: number; week: number; home: string; away: string; completed: boolean; home_score: number | null; away_score: number | null }
type Prediction = { game_id: number; home: string; away: string; predicted_winner: string; home_win_probability: number; confidence: string; home_margin?: number }
type ModelMetadata = { prediction_scale: number; home_field_advantage: number; model_status: string }
type Recruiting = { team: string; heldout_seasons: number; average_wins_above_recruiting_baseline: number }
type Performance = { actual_wins: number; expected_wins: number; games_with_forecasts: number; wins_above_expected: number | null }
type ConferenceTeam = { team: string; conference_title_odds: number; conference_wins: number; conference_losses: number }

const label = (value: string | undefined) => value?.replaceAll('_', ' ') || 'Unavailable'
/** Only use a forecast when its game ID and both opponents match the schedule. */
export const matchingForecast = (predictions: Prediction[], game: ScheduleGame): Prediction | null => {
  if (game.completed) return null
  const matches = predictions.filter(p => p.game_id === game.game_id)
  if (matches.length !== 1) return null
  const p = matches[0]
  if (p.home !== game.home || p.away !== game.away ||
      !Number.isFinite(p.home_win_probability) ||
      p.home_win_probability < 0 || p.home_win_probability > 1 ||
      (p.predicted_winner !== p.home && p.predicted_winner !== p.away) ||
      (p.predicted_winner === p.home && p.home_win_probability < 0.5) ||
      (p.predicted_winner === p.away && p.home_win_probability > 0.5) ||
      (p.home_margin != null && (!Number.isFinite(p.home_margin) ||
        (p.predicted_winner === p.home && p.home_margin < 0) ||
        (p.predicted_winner === p.away && p.home_margin > 0)))) return null
  return p
}

const predictedForecast = (predictions: Prediction[], game: ScheduleGame, team: string): number | null => {
  const p = matchingForecast(predictions, game)
  if (!p || (team !== game.home && team !== game.away)) return null
  return p.home === team ? p.home_win_probability : 1 - p.home_win_probability
}

export default function TeamProfile({ team, rankings, poll, cfp, schedule, predictions, recruiting, performance, conferences, modelMetadata, section, onSection, scheduleContent, onChoose, onCompare, onStats, lineupAdvisories, advisoryAsOf, onAsk, analyst, officialSeeds, postseason = null, onMatchup, onPaths }: {
  team: string; rankings: Team[]; poll: Poll | null; cfp: Cfp[]; officialSeeds?: { seed: number; team: string }[];
  postseason?: Postseason | null; onMatchup?: (home: string, away: string, neutral: boolean) => void; onPaths?: (team: string) => void;
  schedule: ScheduleGame[]; predictions: Prediction[]; recruiting: Recruiting[];
  performance: Record<string, Performance>; conferences: Record<string, ConferenceTeam[]>; modelMetadata?: ModelMetadata;
  section: ProfileSection; onSection: (section: ProfileSection) => void; scheduleContent: ReactNode;
  lineupAdvisories?: Record<string, unknown>; advisoryAsOf?: string; onAsk?: (question: string) => void; analyst?: ReactNode;
  onChoose: (team: string) => void; onCompare: (team: string) => void; onStats?: (team: string) => void;
}) {
  const reportCards = useReportCards()
  const verified = reportCards?.programs.find(p => p.team === team)
  const [sectionDropdown, setSectionDropdown] = useState(false)
  const [history, setHistory] = useState<HistoryPayload | null>(null)
  const [historyStatus, setHistoryStatus] = useState<'loading' | 'published' | 'unavailable'>('loading')
  useEffect(() => {
    let active = true
    fetch(import.meta.env.BASE_URL + 'v4-program-intelligence.json', { cache: 'no-store' })
      .then(r => { if (!r.ok || !r.headers.get('content-type')?.includes('json')) throw new Error('Not published'); return r.json() })
      .then((data: HistoryPayload) => {
        if (active) {
          if (isPublishedHistoricalIntelligence(data)) { setHistory(data); setHistoryStatus('published') }
          else setHistoryStatus('unavailable')
        }
      }).catch(() => { if (active) setHistoryStatus('unavailable') })
    return () => { active = false }
  }, [])
  const current = rankings.find(r => r.team === team)
  const historical = history?.programs.find(r => r.team === team)
  const playoff = cfp.find(r => r.team === team)
  const recruitingRecord = recruiting.find(r => r.team === team)
  const performanceRecord = performance[team]
  const lastFive = recentForm(schedule, team)
  const winsAgainstCurrentTop25 = winsVsCurrentTop25(schedule, team, rankings)
  const forecastGap = trackedWinsAboveExpected(performanceRecord)
  const conference = Object.entries(conferences).find(([, rows]) => rows.some(row => row.team === team))
  const conferenceTeam = conference?.[1].find(row => row.team === team)
  const resultsVsForecast = forecastGap == null ? 'Insufficient tracked forecasts' : forecastGap >= 1 ? 'Outperforming forecast' : forecastGap <= -1 ? 'Underperforming forecast' : 'Near expectation'
  // From Selection Sunday the committee's official field (report.official_cfp_selections) decides field status; the
  // pre-selection simulation no longer describes it. National-title odds stay the model's.
  const upcoming = schedule.filter(g => !g.completed && (g.home === team || g.away === team))
  // Bowl and CFP games come from the published postseason file with their published forecasts (the same ones Home shows).
  const seeds = officialSeeds?.length === 12 ? officialSeeds : null
  const upcomingPost = (postseason?.games || []).filter(g => !g.completed && (g.home === team || g.away === team)).map(g => fromPostseason(g, seeds))
  const status = postseasonStatus(team, seeds, postseason)
  // A completed CFP loss (the same published status Home shows); a simulated 0% is never described this way.
  const lostCfp = lostCfpGame(team, seeds, postseason)
  const upcomingForecasts = [...upcoming.map(g => predictedForecast(predictions, g, team)), ...upcomingPost.map(g => teamForecast(g, team)?.win ?? null)].filter((p): p is number => p !== null)
  const forecastConfidence = upcomingForecasts.length ? Math.max(...upcomingForecasts.map(p => Math.max(p, 1 - p))) : null
  const opponentStrength = [...upcoming, ...upcomingPost].map(g => ({ opponent: g.home === team ? g.away : g.home, rank: rankings.find(r => r.team === (g.home === team ? g.away : g.home))?.rank }))
  const regularUpcoming = upcoming.flatMap(g => { const p = matchingForecast(predictions, g); return p ? [{ ...p, week: g.week, home_margin: p.home_margin ?? 0 }] : [] })
  const official = officialSeeds?.length === 12 ? officialSeeds.find(s => s.team === team) ?? null : undefined
  const playoffOutlook = official !== undefined ? (official ? (lostCfp ? `${status} (No. ${official.seed} seed)` : `Selected: No. ${official.seed} seed${official.seed <= 4 ? ' (first-round bye)' : ''}`) : 'Not selected for the CFP')
    : playoff?.cfp_field == null ? 'Insufficient simulation data' : playoff.cfp_field >= 0.5 ? 'Playoff contender' : playoff.cfp_field >= 0.15 ? 'On the bubble' : 'Outside current projection'
  const rankedOpponents = opponentStrength.filter(g => g.rank != null).sort((a, b) => (a.rank ?? Infinity) - (b.rank ?? Infinity))
  const ap = poll?.ap_top25.find(r => r.team === team)?.rank
  const coaches = poll?.coaches_top25.find(r => r.team === team)?.rank
  // The next game sits right after the headline tiles (which stay on the first phone screen) and leads Schedule & Predictions.
  const nextGame = onMatchup && onPaths ? <TeamNextGame team={team} rank={t => rankings.find(r => r.team === t)?.rank} regular={regularUpcoming} postseason={postseason} seeds={seeds} onMatchup={onMatchup} onPaths={onPaths} /> : null
  const tile = (name: string, value: string) => <div className="team-profile-tile" key={name}><small>{name}</small><strong>{value}</strong></div>
  // Bowl and CFP finals count in the season record and are stated separately (issue #230); the regular-season record
  // comes from the report, the postseason finals from the published postseason games (verified facts when available).
  const postFinals = (postseason?.games || []).filter(g => g.completed && g.home_score != null && g.away_score != null && (g.home === team || g.away === team))
  const postWins = postFinals.filter(g => (g.home === team) === (g.home_score! > g.away_score!)).length
  const unscored = (postseason?.games || []).filter(g => g.completed && (g.home_score == null || g.away_score == null) && (g.home === team || g.away === team)).length
  const recordText = (!current ? 'Unavailable' : postFinals.length
    ? `${current.wins + postWins}–${current.losses + postFinals.length - postWins} (postseason ${postWins}–${postFinals.length - postWins})`
    : current.wins + '–' + current.losses) + (current && unscored ? ` (${unscored === 1 ? 'one postseason result' : unscored + ' postseason results'} not shown on this site)` : '')
  return <section className="notice team-profile">
    <h2>Team Profile</h2><div className="profile-tools"><SchoolSearch label="Choose School" value={team} onChange={onChoose} onAsk={onAsk} schools={rankings.map(r => r.team).sort((a, b) => a.localeCompare(b))} /><button type="button" onClick={() => onCompare(team)} disabled={!team}>Compare This School</button>{onStats && <button type="button" onClick={() => onStats(team)} disabled={!team}>Offense &amp; Defense</button>}</div>
    {analyst}
    {team && <><h3>{team}</h3>
    <SectionTabs label="Team Profile Sections" items={profileSections} value={section} onChange={value => onSection(value as ProfileSection)} panelId="profile-panel" onDropdownChange={setSectionDropdown} />
    <div id="profile-panel" role={sectionDropdown ? "region" : "tabpanel"} aria-labelledby={sectionDropdown ? "profile-panel-selection" : `profile-panel-${section}`}>
    {section === 'card' && <ProgramReportCard team={team} />}
    {section === 'overview' && <>{current && <Takeaway>{profileTakeaway(team, current.rank, ap, coaches, !!poll)}</Takeaway>}<div className="team-profile-grid">
      {tile('Current Model Rank', current ? '#' + current.rank : 'Unavailable')}
      {tile('Current Strength', current ? current.rating.toFixed(1) : 'Unavailable')}
      {tile('Record', recordText)}
      {tile('Projected Wins', current ? current.projected_wins.toFixed(1) : 'Unavailable')}
      {tile('AP Poll', !poll ? 'Poll unavailable' : ap ? '#' + ap : 'Unranked')}
      {tile('Coaches Poll', !poll ? 'Poll unavailable' : coaches ? '#' + coaches : 'Unranked')}
    </div>{nextGame}{current && <StatExplain><p><strong>Model rank</strong> places {team} among all {rankings.length} FBS teams using an equal mix of projected wins and team strength. <strong>Current strength</strong> is the model rating in points: the gap between two teams' ratings is roughly the expected margin on a neutral field.</p><p><strong>Projected wins</strong> are wins so far plus the model's win chances in the remaining games added together, an average rather than a guaranteed record.</p><p>The <strong>AP</strong> and <strong>Coaches</strong> polls are votes by journalists and coaches, shown for comparison. They are not inputs to the model, so the two can disagree.</p></StatExplain>}<SeasonRecap team={team} />{current && <><IntelligenceProfile team={team} /><TeamResearch team={team} /><details className="profile-more"><summary>Existing Strength Rankings & Blended Score</summary><StrengthBreakdown team={team} rankings={rankings} schedule={schedule} /></details></>}<details className="profile-more"><summary>Form, Conference and Postseason Details</summary><div className="team-profile-grid">
      {tile('Wins vs Current Model Top 25', schedule.some(g => g.completed && (g.home === team || g.away === team) && g.home_score != null && g.away_score != null) ? String(winsAgainstCurrentTop25) : 'No scored games')}
      {tile('Last Five Completed Games', lastFive.count ? `${lastFive.wins}–${lastFive.losses} (${lastFive.count} games)` : 'No scored games')}
      {tile('Conference', conference?.[0] || 'Unavailable')}
      {tile('Conference Record', conferenceTeam ? `${conferenceTeam.conference_wins}–${conferenceTeam.conference_losses}` : 'Unavailable')}
      {tile('Results vs Forecast', resultsVsForecast)}
      {tile('Current CFP Outlook', playoffOutlook)}
      {tile('Upcoming Matchup Confidence', forecastConfidence == null ? 'No upcoming forecast' : (forecastConfidence * 100).toFixed(1) + '% strongest pick confidence')}
      {tile('Strongest Remaining Opponent', rankedOpponents.length ? '#' + rankedOpponents[0].rank + ' ' + rankedOpponents[0].opponent : 'Unavailable')}
      {tile('Wins vs Model Expectation', forecastGap == null ? 'Insufficient forecasts' : (forecastGap > 0 ? '+' : '') + forecastGap.toFixed(2))}
      {tile('Conference Title Odds', conferenceTeam ? (100 * conferenceTeam.conference_title_odds).toFixed(1) + '%' : 'Unavailable')}
      {tile('Recruiting Development', recruitingRecord ? recruitingRecord.average_wins_above_recruiting_baseline.toFixed(2) + ' wins vs talent baseline' : 'Insufficient research')}
      {official !== undefined ? tile('Official CFP Field', official ? 'In the field' : 'Not selected') : tile('CFP Field Odds', playoff ? (playoff.cfp_field * 100).toFixed(1) + '%' : 'Unavailable')}
      {tile('National Title Odds', official === null ? 'Not in the CFP field' : lostCfp && status ? status : playoff ? (playoff.national_title * 100).toFixed(1) + '%' : 'Unavailable')}
    </div>
      <div className="profile-more-form"><h4>Form and Forecasts</h4>
        <p><strong>Against forecasts:</strong> {resultsVsForecast}{forecastGap == null ? '.' : ` (${forecastGap > 0 ? '+' : ''}${forecastGap.toFixed(2)} wins across ${performanceRecord?.games_with_forecasts ?? 0} tracked games).`}</p>
        <details><summary>How to Read Form and Forecasts</summary><p>Last five completed games: {lastFive.count ? `${lastFive.wins} wins, ${lastFive.losses} losses across ${lastFive.count} games` : 'No completed scored games available'}. Wins against the current model Top 25 use today's opponent rankings, not their ranking at kickoff.</p></details>
      </div>
    </details>
    <details><summary>Coaching, Roster and Matchup Data Availability</summary><p>Derived dominant head-coach continuity, recruiting classes and roster membership context are available in Historical Intelligence. Exact staff effective dates, coordinators, transfer-only histories, returning playing production and offense-versus-defense matchup factors remain unavailable. They are not silently estimated or treated as inputs to the incumbent prediction engine.</p></details>
    <details><summary>CFP Outlook and Confidence Methodology</summary><p>Before Selection Sunday, Current CFP Outlook reflects published CFP simulation probabilities; after it, the committee's official field and seed, not a separately verified Contenders & Pretenders assessment. That feature remains unavailable pending its approved evidence-backed classification. Upcoming confidence is the highest favored-side win probability among available future-game forecasts; it does not imply calibration or guarantee outcomes.</p></details>
    <details><summary>Stock Watch and Results Versus Forecast</summary><p>The approved Team Stock Watch requires a verified 0–100 time-aware index and a four-week change. Neither is inferred from season-total wins above expectation. Results versus Forecast separately compares actual wins with the published model’s expected wins for games with forecasts; at least three forecasted games are required. It is descriptive, not a validated trajectory signal.</p></details>
    </>}
    {section === 'schedule' && <>{nextGame}{advisoryAsOf && lineupAdvisories?.[team] && <LineupAdvisoryNotice advisory={lineupAdvisories[team]} team={team} asOf={advisoryAsOf} />}{scheduleContent}    <details><summary>Remaining Opponent Strength</summary><p>Upcoming opponents are ordered by the current model ranking. This is a schedule-context indicator, not a verified historical strength-of-schedule adjustment.</p><ol>{rankedOpponents.map(g => <li key={g.opponent}>#{g.rank} {g.opponent}</li>)}</ol></details>
    <details><summary>Upcoming Prediction Explanations</summary><p>Forecast movement: unavailable. Comparable, independently publication-verified pregame snapshots for these upcoming games have not been established; today’s recomputation is not treated as an older forecast.</p>
      <p>Published model probabilities are shown alongside the current rating comparison. Ratings and home-field advantage provide context, not an audited feature-level attribution. Coaching and roster context in Historical Intelligence is descriptive and does not change these probabilities. A current rating gap is not proof of a player- or coaching-level cause.</p>
      <div className="table-wrap"><table><thead><tr><th scope="col">Week</th><th scope="col">Matchup</th><th scope="col">Team Win Probability</th><th scope="col">Current Rating Gap</th><th scope="col">Forecast</th></tr></thead><tbody>{upcoming.map(g => {
        const opponent = g.home === team ? g.away : g.home
        const forecast = matchingForecast(predictions, g)
        const ourRating = rankings.find(r => r.team === team)?.rating
        const theirRating = rankings.find(r => r.team === opponent)?.rating
        const gap = ourRating == null || theirRating == null ? null : ourRating - theirRating
        const probability = predictedForecast(predictions, g, team)
        return <tr key={g.game_id}><td>{g.week}</td><td>{g.away} at {g.home}</td><td>{probability == null ? "Unavailable" : (probability * 100).toFixed(1) + "%"}</td><td>{gap == null ? "Unavailable" : (gap > 0 ? "+" : "") + gap.toFixed(1)}</td><td>{forecast?.confidence || "Unavailable"}</td></tr>
      })}{upcomingPost.map(g => {
        const opponent = g.home === team ? g.away : g.home
        const ourRating = rankings.find(r => r.team === team)?.rating
        const theirRating = rankings.find(r => r.team === opponent)?.rating
        const gap = ourRating == null || theirRating == null ? null : ourRating - theirRating
        const probability = teamForecast(g, team)?.win ?? null
        return <tr key={g.key}><td>{roundLabel(g)}</td><td>{g.away} {g.neutral ? 'vs.' : 'at'} {g.home}</td><td>{probability == null ? "Unavailable" : (probability * 100).toFixed(1) + "%"}</td><td>{gap == null ? "Unavailable" : (gap > 0 ? "+" : "") + gap.toFixed(1)}</td><td>{probability == null ? "Unavailable" : "Published postseason pick"}</td></tr>
      })}</tbody></table></div>
      {!upcoming.length && !upcomingPost.length && <p>{status ?? 'No remaining scheduled games.'}</p>}
      <p>Model status: {modelMetadata?.model_status || 'Not published'}. Home-field setting: {modelMetadata?.home_field_advantage ?? 'Unavailable'} rating points. Rating scale: {modelMetadata?.prediction_scale ?? 'Unavailable'}.</p>
    </details>
</>}
    {section === 'history' && <><ProgramFile team={team} /><ProgramContext team={team} /><HistoricalResults team={team} onTeam={onChoose} /><div className="accuracy-summary"><h3>Program Development and Historical Expectations</h3>      <p><strong>Long-term trajectory:</strong> {verified?.trajectory ? `${verified.trajectory.direction} (${(100 * verified.trajectory.value).toFixed(2)} percentage points/year across 3/5/10-year windows; 2020 excluded)` : reportCards ? 'Insufficient verified historical coverage' : historical?.trajectory?.recent.classification ? label(historical.trajectory.recent.classification) : 'Not published with verified multi-season coverage'}.</p>
      <p>AP/Coaches historical expectations: {verified?.hype?.AP && verified?.hype?.Coaches ? 'Published for 10 independently reviewed completed seasons; see separate AP and Coaches records under Program Report Card' : reportCards ? 'Insufficient verified historical coverage' : historical?.hype.AP?.historical_tendency ? label(historical.hype.AP.historical_tendency) : 'Not yet verified'}; current poll positions are separate from preseason expectations.</p>
    {!reportCards && <details><summary>Historical Program Ranking Coverage and Sources</summary>
      <p role="status">{historyStatus === 'published' ? 'Independently reviewed historical research is published.' : historyStatus === 'loading' ? 'Checking historical publication status…' : 'Historical research has not passed the publication gate; rankings, trajectory, and hype remain unavailable.'}</p>
      <p>Historical rankings are descriptive, not forecasts. A ranking requires verified opponent-adjusted strengths for every completed season in its window. Missing seasons are not imputed.</p>
      <div className="table-wrap"><table><thead><tr><th>Window</th><th>Rank</th><th>Coverage</th><th>Years Available</th><th>Source Evidence</th></tr></thead><tbody>{(['10', '5', '3'] as const).map(window => {
        const score = historical?.program_rankings?.[window]
        return <tr key={window}><td>{window} seasons</td><td>{score?.rank == null ? 'Unavailable' : '#' + score.rank}</td><td>{score ? score.seasons_available + '/' + score.seasons_required : 'Unavailable'}</td><td>{score?.years?.join(', ') || 'Unavailable'}</td><td>{score?.sources?.length ? <details><summary>{score.sources.length} Sourced Seasons</summary><ul>{score.sources.map(source => <li key={source.season}>{source.season}: {source.source}</li>)}</ul></details> : 'No reviewed source records published'}</td></tr>
      })}</tbody></table></div>
    </details>}
</div></>}
    <p>Historical rankings, trajectory, and poll expectations are descriptive only. Missing verified seasons are not estimated. Poll status may be unavailable when no current snapshot is published.</p>
    </div></>}
  </section>
}

/** Recent form headline (one trend label for the page) with the three-score breakdown behind Details. Descriptive only. */
function StrengthBreakdown({ team, rankings, schedule }: { team: string; rankings: { team: string; rating: number }[]; schedule: ScheduleGame[] }) {
  const s = rankedStrength(rankings, schedule)[team]
  if (!s) return null
  const pct = Math.round(MOMENTUM_WEIGHT * 100)
  const badge = { rising: ['▲', 'Rising'], steady: ['●', 'Steady'], declining: ['▼', 'Declining'], insufficient_data: ['', ''] }[s.direction]
  const headline = s.momentumRank === null
    ? `Recent form appears after ${MOMENTUM_GAMES} completed games (${s.momentumGames} so far). Season strength: #${s.seasonRank} of ${s.teams}.`
    : `${s.direction === 'rising' ? 'Playing better lately' : s.direction === 'declining' ? 'Playing worse lately' : 'Playing at its season level'}: last ${MOMENTUM_GAMES} games rank #${s.momentumRank} of ${s.teams}, season #${s.seasonRank}.`
  return <section className="strength-scores" aria-labelledby="strength-scores-title">
    <h4 id="strength-scores-title">Strength Breakdown</h4>
    <p className="strength-headline">{badge[0] && <span className={`trend-badge ${s.direction}`}><span aria-hidden="true">{badge[0]}</span> {badge[1]}</span>} <span>{headline}</span></p>
    <details className="strength-details"><summary>Show the Three Strength Scores</summary>
      <div className="strength-grid">
        <div className="strength-tile"><small>Season Strength</small><strong>#{s.seasonRank}</strong><span>All completed games, adjusted for opponents. Rating {s.season.toFixed(1)} (the Current Strength above).</span></div>
        <div className="strength-tile"><small>Recent Momentum</small><strong>{s.momentumRank === null ? 'Not yet' : `#${s.momentumRank}`}</strong>
          <span>{s.momentum === null ? `Needs ${MOMENTUM_GAMES} completed games.` : `Last ${MOMENTUM_GAMES} games, adjusted for opponents. Rating ${s.momentum.toFixed(1)}.`}</span></div>
        <div className="strength-tile"><small>Combined Strength</small><strong>#{s.combinedRank}</strong>
          <span>{s.momentum === null ? `Equals Season Strength until momentum is available. Rating ${s.combined.toFixed(1)}.` : `${100 - pct}% season, ${pct}% recent momentum. Rating ${s.combined.toFixed(1)}.`}</span></div>
      </div>
      <p className="strength-note">Ranks order all {s.teams} FBS teams by these ratings alone (Current Model Rank also weighs projected wins). Rising or declining means the last {MOMENTUM_GAMES} games differ from the season level by more than 7 rating points.</p>
    </details>
    <p className="strength-note official">Descriptive only: official predictions, rankings and playoff odds use Season Strength.</p>
  </section>
}
