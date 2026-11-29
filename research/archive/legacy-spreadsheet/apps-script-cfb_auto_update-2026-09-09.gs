/**
 * CFB Rankings Auto-Updater — full version
 *
 * Weekly automation (all run by weeklyUpdate):
 * - snapshotRanks(): saves current National Rank as "Previous Rank" (Top 25 movement arrows)
 * - updateGames(): pulls completed FBS results into the "Games" tab
 * - logRatingHistory(): logs every team's current rating for this week (Dashboard trend chart)
 * - updateFullSchedule(): refreshes the full season schedule, played and unplayed (Remaining SOS tab)
 * - updatePredictions(): archives current Predictions to PredictionHistory, then pulls next
 *   week's UNPLAYED matchups (including neutral-site flag) into the "Predictions" tab
 * - updateAPPoll(): pulls the latest released AP Top 25 into the "AP Poll Comparison" tab
 * - setPreseasonPriors(): seeds Rating_0 from a blend of recruiting talent and the team's own
 *   regressed rating from last season (pulled from History), instead of a flat 0. Idempotent —
 *   safe to run every week; it only matters before real results start dominating the rating.
 * - sendDigest(): emails a short weekly summary (optional)
 *
 * Manual, once-a-year (NOT part of weeklyUpdate):
 * - archiveSeason(): saves final rankings to the History tab, then clears the season's working data.
 *   Run this yourself after bowl season ends — don't put it on a trigger.
 *
 * SETUP (one-time):
 * 1. In your Google Sheet: Extensions > Apps Script
 * 2. Delete the default code, paste this whole file in
 * 3. Gear icon (Project Settings) > Script Properties > add:
 *      CFBD_API_KEY  = <your CFBD key>
 *      SEASON_YEAR   = 2026
 *      DIGEST_EMAIL  = your@email.com   (optional)
 * 4. Run > select "weeklyUpdate" > Run, authorize when prompted
 * 5. Clock icon (Triggers) > Add Trigger:
 *      Function: weeklyUpdate
 *      Event source: Time-driven > Week timer > pick a day/time (e.g. Monday 6am)
 *
 * If you already had a trigger, no changes needed — the function name weeklyUpdate is unchanged.
 */


const GAMES_SHEET_NAME = "Games";
const FIRST_GAME_ROW = 4;
const LAST_GAME_ROW = 1003;


const TEAMS_SHEET_NAME = "Teams";
const FIRST_TEAM_ROW = 4;
const LAST_TEAM_ROW = 139;
const TEAMS_CURRENT_RANK_COL = 23; // W
const TEAMS_PREVIOUS_RANK_COL = 22; // V
const TEAMS_RATING0_COL = 6; // F (preseason prior / starting rating)
const TEAMS_RATING_COL = 20; // T (Final Rating, adaptive)


const PREDICTIONS_SHEET_NAME = "Predictions";
const FIRST_PRED_ROW = 6;
const LAST_PRED_ROW = 205;


const PREDICTION_HISTORY_SHEET_NAME = "PredictionHistory";
const PH_FIRST_ROW = 2;
const PH_LAST_ROW = 2001;


const RANKINGS_SHEET_NAME = "Rankings";


const FULL_SCHEDULE_SHEET_NAME = "FullSchedule";
const FS_FIRST_ROW = 4;
const FS_LAST_ROW = 1003;


const RATING_HISTORY_SHEET_NAME = "RatingHistory";
const RH_FIRST_ROW = 4;
const RH_LAST_ROW = 3000;


const HISTORY_SHEET_NAME = "History";


const AP_POLL_SHEET_NAME = "AP Poll Comparison";
const AP_FIRST_ROW = 5;
const AP_LAST_ROW = 29; // Top 25


// CFBD sometimes names teams differently than your Teams tab.
// If a team's games/predictions stop showing up, add a mapping here:
// "CFBD name": "Name used in your Teams tab"
const TEAM_NAME_MAP = {
  "Miami": "Miami (FL)",
  "Louisiana Monroe": "ULM",
  "UL Monroe": "ULM",
  "Sam Houston": "Sam Houston State",
  "Southern Mississippi": "Southern Miss",
  "App State": "Appalachian State",
};


function normalizeTeam(name) {
  return TEAM_NAME_MAP[name] || name;
}


function getApiKeyAndYear_() {
  const props = PropertiesService.getScriptProperties();
  const apiKey = props.getProperty("CFBD_API_KEY");
  const year = props.getProperty("SEASON_YEAR") || new Date().getFullYear();
  if (!apiKey) {
    throw new Error("Set CFBD_API_KEY in Script Properties first (Project Settings > Script Properties).");
  }
  return { apiKey, year };
}


function cfbdFetch_(path, apiKey) {
  const url = `https://api.collegefootballdata.com${path}`;
  const response = UrlFetchApp.fetch(url, {
    headers: { Authorization: "Bearer " + apiKey },
    muteHttpExceptions: true,
  });
  if (response.getResponseCode() !== 200) {
    throw new Error("CFBD API error: " + response.getResponseCode() + " " + response.getContentText());
  }
  return JSON.parse(response.getContentText());
}


function fetchGames_(year, apiKey, week) {
  let path = `/games?year=${year}&seasonType=regular&classification=fbs`;
  if (week) path += `&week=${week}`;
  return cfbdFetch_(path, apiKey);
}


/** Pulls completed results into the Games tab. */
function updateGames() {
  const { apiKey, year } = getApiKeyAndYear_();
  const games = fetchGames_(year, apiKey);
  const completed = games.filter(g => g.completed && g.homePoints != null && g.awayPoints != null);


  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(GAMES_SHEET_NAME);
  const numRows = LAST_GAME_ROW - FIRST_GAME_ROW + 1;
  const existing = sheet.getRange(FIRST_GAME_ROW, 1, numRows, 5).getValues();


  const existingKeys = new Set();
  let firstBlankRow = -1;
  for (let i = 0; i < existing.length; i++) {
    const [week, home, away] = existing[i];
    if (home === "" && firstBlankRow === -1) firstBlankRow = FIRST_GAME_ROW + i;
    if (home !== "" && away !== "") existingKeys.add(`${week}|${home}|${away}`);
  }
  if (firstBlankRow === -1) {
    throw new Error("No blank rows left in the Games template — extend it before running again.");
  }


  let writeRow = firstBlankRow;
  let added = 0;
  for (const g of completed) {
    const home = normalizeTeam(g.homeTeam);
    const away = normalizeTeam(g.awayTeam);
    const key = `${g.week}|${home}|${away}`;
    if (existingKeys.has(key)) continue;
    if (writeRow > LAST_GAME_ROW) { Logger.log("Ran out of Games template rows — stopping early."); break; }
    sheet.getRange(writeRow, 1, 1, 5).setValues([[g.week, home, away, g.homePoints, g.awayPoints]]);
    existingKeys.add(key);
    writeRow++;
    added++;
  }
  Logger.log(`updateGames: added ${added} new completed games.`);
}


/** Figures out the next week to predict, based on the last completed week already in the sheet. */
function computeNextWeek_(gamesSheet) {
  const numRows = LAST_GAME_ROW - FIRST_GAME_ROW + 1;
  const data = gamesSheet.getRange(FIRST_GAME_ROW, 1, numRows, 4).getValues();
  let maxCompletedWeek = 0;
  data.forEach(([week, home, away, homeScore]) => {
    if (home !== "" && homeScore !== "" && week > maxCompletedWeek) maxCompletedWeek = week;
  });
  return maxCompletedWeek + 1;
}


/** Refreshes the full season schedule (played and unplayed) — powers Remaining SOS. */
function updateFullSchedule() {
  const { apiKey, year } = getApiKeyAndYear_();
  const games = fetchGames_(year, apiKey); // no week filter = whole season
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(FULL_SCHEDULE_SHEET_NAME);


  const numRows = FS_LAST_ROW - FS_FIRST_ROW + 1;
  sheet.getRange(FS_FIRST_ROW, 1, numRows, 3).clearContent();


  const rows = games.map(g => [g.week, normalizeTeam(g.homeTeam), normalizeTeam(g.awayTeam)]);
  const toWrite = rows.slice(0, numRows);
  if (toWrite.length > 0) {
    sheet.getRange(FS_FIRST_ROW, 1, toWrite.length, 3).setValues(toWrite);
  }
  Logger.log(`updateFullSchedule: wrote ${toWrite.length} total games for the season.`);
}


/** Logs every team's current rating for the week just completed — powers the Dashboard trend chart. */
function logRatingHistory() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const gamesSheet = ss.getSheetByName(GAMES_SHEET_NAME);
  const teamsSheet = ss.getSheetByName(TEAMS_SHEET_NAME);
  const rhSheet = ss.getSheetByName(RATING_HISTORY_SHEET_NAME);


  const completedWeek = computeNextWeek_(gamesSheet) - 1;
  if (completedWeek < 1) {
    Logger.log("logRatingHistory: no completed week yet — skipping.");
    return;
  }


  const numTeamRows = LAST_TEAM_ROW - FIRST_TEAM_ROW + 1;
  const teamNames = teamsSheet.getRange(FIRST_TEAM_ROW, 1, numTeamRows, 1).getValues();
  const ratings = teamsSheet.getRange(FIRST_TEAM_ROW, TEAMS_RATING_COL, numTeamRows, 1).getValues();


  const numRhRows = RH_LAST_ROW - RH_FIRST_ROW + 1;
  const rhData = rhSheet.getRange(RH_FIRST_ROW, 1, numRhRows, 2).getValues();
  const existingKeys = new Set();
  let firstBlankRow = -1;
  for (let i = 0; i < rhData.length; i++) {
    const [week, team] = rhData[i];
    if (team === "" && firstBlankRow === -1) firstBlankRow = RH_FIRST_ROW + i;
    if (team !== "") existingKeys.add(`${week}|${team}`);
  }
  if (firstBlankRow === -1) {
    Logger.log("RatingHistory is full — skipping this run.");
    return;
  }


  let writeRow = firstBlankRow;
  let logged = 0;
  for (let i = 0; i < teamNames.length; i++) {
    const team = teamNames[i][0];
    if (team === "") continue;
    const key = `${completedWeek}|${team}`;
    if (existingKeys.has(key)) continue;
    if (writeRow > RH_LAST_ROW) { Logger.log("Ran out of RatingHistory rows — stopping early."); break; }
    rhSheet.getRange(writeRow, 1, 1, 3).setValues([[completedWeek, team, ratings[i][0]]]);
    existingKeys.add(key);
    writeRow++;
    logged++;
  }
  Logger.log(`logRatingHistory: logged ${logged} team ratings for week ${completedWeek}.`);
}


/** Copies whatever is currently sitting in Predictions into PredictionHistory (skipping blanks/dupes). */
function archivePredictions_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const predSheet = ss.getSheetByName(PREDICTIONS_SHEET_NAME);
  const phSheet = ss.getSheetByName(PREDICTION_HISTORY_SHEET_NAME);


  const numPredRows = LAST_PRED_ROW - FIRST_PRED_ROW + 1;
  const predData = predSheet.getRange(FIRST_PRED_ROW, 1, numPredRows, 10).getValues();


  const phNumRows = PH_LAST_ROW - PH_FIRST_ROW + 1;
  const phData = phSheet.getRange(PH_FIRST_ROW, 1, phNumRows, 3).getValues();
  const existingKeys = new Set();
  let firstBlankPhRow = -1;
  for (let i = 0; i < phData.length; i++) {
    const [week, home, away] = phData[i];
    if (home === "" && firstBlankPhRow === -1) firstBlankPhRow = PH_FIRST_ROW + i;
    if (home !== "" && away !== "") existingKeys.add(`${week}|${home}|${away}`);
  }
  if (firstBlankPhRow === -1) {
    Logger.log("PredictionHistory is full — skipping archive step this run.");
    return;
  }


  let writeRow = firstBlankPhRow;
  let archived = 0;
  for (const row of predData) {
    const [week, home, away, , , , predictedWinner, homeWinProb, , confidence] = row;
    if (home === "" || away === "" || predictedWinner === "") continue;
    const key = `${week}|${home}|${away}`;
    if (existingKeys.has(key)) continue;
    if (writeRow > PH_LAST_ROW) { Logger.log("PredictionHistory ran out of rows — stopping archive early."); break; }
    phSheet.getRange(writeRow, 1, 1, 6).setValues([[week, home, away, predictedWinner, homeWinProb, confidence]]);
    existingKeys.add(key);
    writeRow++;
    archived++;
  }
  Logger.log(`archivePredictions_: archived ${archived} matchups to PredictionHistory.`);
}


/** Archives current Predictions, then pulls next week's unplayed matchups (with neutral-site flag). */
function updatePredictions() {
  archivePredictions_();


  const { apiKey, year } = getApiKeyAndYear_();
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const gamesSheet = ss.getSheetByName(GAMES_SHEET_NAME);
  const predSheet = ss.getSheetByName(PREDICTIONS_SHEET_NAME);


  const nextWeek = computeNextWeek_(gamesSheet);
  const games = fetchGames_(year, apiKey, nextWeek);
  const upcoming = games.filter(g => !g.completed);


  const numPredRows = LAST_PRED_ROW - FIRST_PRED_ROW + 1;
  predSheet.getRange(FIRST_PRED_ROW, 1, numPredRows, 3).clearContent();
  predSheet.getRange(FIRST_PRED_ROW, 11, numPredRows, 1).clearContent(); // column K, neutral site


  let row = FIRST_PRED_ROW;
  for (const g of upcoming) {
    if (row > LAST_PRED_ROW) { Logger.log("Ran out of Predictions template rows — stopping early."); break; }
    const home = normalizeTeam(g.homeTeam);
    const away = normalizeTeam(g.awayTeam);
    const neutral = (g.neutralSite !== undefined ? g.neutralSite : g.neutral_site) ? "Y" : "N";
    predSheet.getRange(row, 1, 1, 3).setValues([[g.week, home, away]]);
    predSheet.getRange(row, 11, 1, 1).setValue(neutral);
    row++;
  }
  Logger.log(`updatePredictions: wrote ${row - FIRST_PRED_ROW} matchups for week ${nextWeek}.`);
}


/** Pulls the latest released AP Top 25 into the AP Poll Comparison tab. */
function updateAPPoll() {
  const { apiKey, year } = getApiKeyAndYear_();
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const gamesSheet = ss.getSheetByName(GAMES_SHEET_NAME);
  const apSheet = ss.getSheetByName(AP_POLL_SHEET_NAME);


  const completedWeek = computeNextWeek_(gamesSheet) - 1;
  const numRows = AP_LAST_ROW - AP_FIRST_ROW + 1;
  apSheet.getRange(AP_FIRST_ROW, 1, numRows, 2).clearContent();


  if (completedWeek < 1) {
    Logger.log("updateAPPoll: no completed week yet — skipping (AP doesn't publish before week 1).");
    return;
  }


  let data;
  try {
    data = cfbdFetch_(`/rankings?year=${year}&week=${completedWeek}&seasonType=regular`, apiKey);
  } catch (e) {
    Logger.log("updateAPPoll: fetch failed, skipping this run: " + e.message);
    return;
  }
  if (!data || data.length === 0) {
    Logger.log(`updateAPPoll: no poll data returned for week ${completedWeek}.`);
    return;
  }


  const weekData = data[data.length - 1]; // most recent entry returned
  const apPoll = (weekData.polls || []).find(p => p.poll && p.poll.toUpperCase().includes("AP"));
  if (!apPoll) {
    Logger.log(`updateAPPoll: no AP poll found in response for week ${completedWeek}.`);
    return;
  }


  const rows = apPoll.ranks.slice(0, numRows).map(r => [r.rank, normalizeTeam(r.school)]);
  if (rows.length > 0) {
    apSheet.getRange(AP_FIRST_ROW, 1, rows.length, 2).setValues(rows);
  }
  Logger.log(`updateAPPoll: wrote ${rows.length} AP Top 25 entries for week ${completedWeek}.`);
}


/**
 * Seeds Rating_0 (the starting point before any games are played) from a blend of:
 *   - recruiting talent (this year's 247 Composite via CFBD), and
 *   - the team's own regressed final rating from LAST season (pulled from the History tab,
 *     which archiveSeason() populates) — this is the stronger signal when it's available,
 *     since it also captures coaching quality and returning experience that talent alone can't.
 * Falls back to talent-only for any team with no History entry yet (e.g. the very first season
 * using this sheet, or a team newly promoted to FBS). Safe to run every week — it's the same
 * static preseason number each time, and its influence naturally shrinks as real games accumulate.
 */
const PRESEASON_TALENT_SCALE = 5;      // ~1 stdev of talent maps to ~5 rating points
const PRESEASON_PRIOR_YEAR_REGRESSION = 0.6; // shrink last season's rating 40% toward the mean (0)
const PRESEASON_WEIGHT_PRIOR_YEAR = 0.65;    // blend weight on regressed prior-year rating
const PRESEASON_WEIGHT_TALENT = 0.35;        // blend weight on this year's talent


function getMostRecentPriorRatings_() {
  const historySheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(HISTORY_SHEET_NAME);
  const lastRow = historySheet.getLastRow();
  if (lastRow < 5) return {}; // no archived seasons yet
  const data = historySheet.getRange(5, 1, lastRow - 4, 6).getValues(); // Season, Rank, Team, Conf, Record, Rating
  const best = {}; // team -> {season, rating}
  data.forEach(([season, rank, team, conf, record, rating]) => {
    if (team === "") return;
    if (!best[team] || season > best[team].season) {
      best[team] = { season, rating };
    }
  });
  return best;
}


function setPreseasonPriors() {
  const { apiKey, year } = getApiKeyAndYear_();
  let talentData = [];
  try {
    talentData = cfbdFetch_(`/talent?year=${year}`, apiKey);
  } catch (e) {
    Logger.log("setPreseasonPriors: talent fetch failed, continuing with prior-year data only: " + e.message);
  }


  const talentMap = {};
  if (talentData && talentData.length > 0) {
    const values = talentData.map(t => t.talent);
    const mean = values.reduce((a, b) => a + b, 0) / values.length;
    const variance = values.reduce((a, b) => a + Math.pow(b - mean, 2), 0) / values.length;
    const stdev = Math.sqrt(variance) || 1;
    talentData.forEach(t => {
      const school = normalizeTeam(t.school);
      talentMap[school] = ((t.talent - mean) / stdev) * PRESEASON_TALENT_SCALE;
    });
  } else {
    Logger.log("setPreseasonPriors: no talent data available this run.");
  }


  const priorYearMap = getMostRecentPriorRatings_();


  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const teamsSheet = ss.getSheetByName(TEAMS_SHEET_NAME);
  const numTeamRows = LAST_TEAM_ROW - FIRST_TEAM_ROW + 1;
  const teamNames = teamsSheet.getRange(FIRST_TEAM_ROW, 1, numTeamRows, 1).getValues();


  const ratings0 = [];
  const talentComponents = [];
  const priorYearComponents = [];
  let blended = 0, talentOnly = 0, none = 0;


  teamNames.forEach(([team]) => {
    if (team === "") { ratings0.push([0]); talentComponents.push([""]); priorYearComponents.push([""]); return; }


    const talentComp = team in talentMap ? talentMap[team] : null;
    const priorEntry = priorYearMap[team];
    const priorComp = priorEntry ? priorEntry.rating * PRESEASON_PRIOR_YEAR_REGRESSION : null;


    let rating0;
    if (priorComp !== null && talentComp !== null) {
      rating0 = PRESEASON_WEIGHT_PRIOR_YEAR * priorComp + PRESEASON_WEIGHT_TALENT * talentComp;
      blended++;
    } else if (talentComp !== null) {
      rating0 = talentComp;
      talentOnly++;
    } else if (priorComp !== null) {
      rating0 = priorComp;
      talentOnly++; // counts toward "used something" bucket
    } else {
      rating0 = 0;
      none++;
    }


    ratings0.push([Math.round(rating0 * 100) / 100]);
    talentComponents.push([talentComp !== null ? Math.round(talentComp * 100) / 100 : ""]);
    priorYearComponents.push([priorComp !== null ? Math.round(priorComp * 100) / 100 : ""]);
  });


  teamsSheet.getRange(FIRST_TEAM_ROW, TEAMS_RATING0_COL, numTeamRows, 1).setValues(ratings0);
  teamsSheet.getRange(FIRST_TEAM_ROW, 36, numTeamRows, 1).setValues(talentComponents); // AJ
  teamsSheet.getRange(FIRST_TEAM_ROW, 37, numTeamRows, 1).setValues(priorYearComponents); // AK


  Logger.log(`setPreseasonPriors: ${blended} teams blended (talent + prior year), ${talentOnly} used a single source, ${none} defaulted to 0.`);
}


/** Snapshots each team's current National Rank into "Previous Rank", for Top 25 movement arrows. */
function snapshotRanks() {
  const sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(TEAMS_SHEET_NAME);
  const numRows = LAST_TEAM_ROW - FIRST_TEAM_ROW + 1;
  const currentRanks = sheet.getRange(FIRST_TEAM_ROW, TEAMS_CURRENT_RANK_COL, numRows, 1).getValues();
  sheet.getRange(FIRST_TEAM_ROW, TEAMS_PREVIOUS_RANK_COL, numRows, 1).setValues(currentRanks);
  Logger.log(`snapshotRanks: saved current ranks as the new baseline for ${numRows} teams.`);
}


/** Emails a short weekly summary. Requires DIGEST_EMAIL in Script Properties. */
function sendDigest() {
  const props = PropertiesService.getScriptProperties();
  const email = props.getProperty("DIGEST_EMAIL");
  if (!email) {
    Logger.log("sendDigest: no DIGEST_EMAIL set in Script Properties — skipping.");
    return;
  }


  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const rankSheet = ss.getSheetByName(RANKINGS_SHEET_NAME);
  const predSheet = ss.getSheetByName(PREDICTIONS_SHEET_NAME);


  const top10 = rankSheet.getRange(5, 1, 10, 6).getValues();
  let top10Html = "<h3>Top 10</h3><table border='1' cellpadding='4' style='border-collapse:collapse'>" +
    "<tr><th>Rank</th><th>Team</th><th>Conf</th><th>Record</th><th>Rating</th></tr>";
  top10.forEach(row => {
    const [rank, team, conf, record, , rating] = row;
    if (team === "") return;
    top10Html += `<tr><td>${rank}</td><td>${team}</td><td>${conf}</td><td>${record}</td><td>${Number(rating).toFixed(2)}</td></tr>`;
  });
  top10Html += "</table>";


  const predRows = predSheet.getRange(FIRST_PRED_ROW, 1, 30, 12).getValues();
  let predHtml = "<h3>This Week's Highest-Confidence Picks</h3><table border='1' cellpadding='4' style='border-collapse:collapse'>" +
    "<tr><th>Home</th><th>Away</th><th>Predicted Winner</th><th>Win Prob</th><th>Confidence</th><th></th></tr>";
  let predCount = 0;
  for (const row of predRows) {
    const [, home, away, , , , predictedWinner, homeWinProb, awayWinProb, confidence, , marquee] = row;
    if (home === "" || confidence === "") continue;
    if (confidence !== "Strong" && confidence !== "Likely" && !marquee) continue;
    const prob = Math.max(homeWinProb, awayWinProb);
    predHtml += `<tr><td>${home}</td><td>${away}</td><td>${predictedWinner}</td><td>${(prob * 100).toFixed(1)}%</td><td>${confidence}</td><td>${marquee || ""}</td></tr>`;
    predCount++;
    if (predCount >= 10) break;
  }
  predHtml += "</table>";
  if (predCount === 0) predHtml = "<p>No high-confidence picks available yet for the upcoming week.</p>";


  const html = `<h2>CFB Rankings — Weekly Digest</h2>${top10Html}<br>${predHtml}`;
  MailApp.sendEmail({ to: email, subject: "CFB Rankings — Weekly Digest", htmlBody: html });
  Logger.log(`sendDigest: email sent to ${email}.`);
}


/** Run this one weekly. Order matters. */
function weeklyUpdate() {
  setPreseasonPriors(); // idempotent; only meaningfully affects early weeks
  snapshotRanks();       // save "before" ranks
  updateGames();         // add this week's results (ratings recalc live via formulas)
  logRatingHistory();    // log the "after" ratings for the trend chart
  updateFullSchedule();  // refresh full season schedule for Remaining SOS
  updatePredictions();   // archive last predictions, queue up next week's (incl. neutral-site flag)
  updateAPPoll();        // pull latest AP Top 25 for comparison
  sendDigest();          // optional email summary
}


/**
 * MANUAL — run this yourself once a season is fully over (after bowls/CFP).
 * Do NOT put this on a weekly trigger.
 */
function archiveSeason() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const { year } = getApiKeyAndYear_();
  const rankSheet = ss.getSheetByName(RANKINGS_SHEET_NAME);
  const historySheet = ss.getSheetByName(HISTORY_SHEET_NAME);


  const numTeamRows = LAST_TEAM_ROW - FIRST_TEAM_ROW + 1;
  const rankData = rankSheet.getRange(5, 1, numTeamRows, 6).getValues();


  const historyNumRows = historySheet.getLastRow() < 5 ? 0 : historySheet.getLastRow() - 4;
  let writeRow = 5 + historyNumRows;
  const now = new Date();
  let archived = 0;
  rankData.forEach(([rank, team, conf, record, , rating]) => {
    if (team === "") return;
    historySheet.getRange(writeRow, 1, 1, 7).setValues([[year, rank, team, conf, record, rating, now]]);
    writeRow++;
    archived++;
  });
  Logger.log(`archiveSeason: archived ${archived} teams' final standings for ${year}.`);


  const gamesSheet = ss.getSheetByName(GAMES_SHEET_NAME);
  gamesSheet.getRange(FIRST_GAME_ROW, 1, LAST_GAME_ROW - FIRST_GAME_ROW + 1, 5).clearContent();


  const predSheet = ss.getSheetByName(PREDICTIONS_SHEET_NAME);
  predSheet.getRange(FIRST_PRED_ROW, 1, LAST_PRED_ROW - FIRST_PRED_ROW + 1, 3).clearContent();
  predSheet.getRange(FIRST_PRED_ROW, 11, LAST_PRED_ROW - FIRST_PRED_ROW + 1, 1).clearContent();


  const phSheet = ss.getSheetByName(PREDICTION_HISTORY_SHEET_NAME);
  phSheet.getRange(PH_FIRST_ROW, 1, PH_LAST_ROW - PH_FIRST_ROW + 1, 6).clearContent();


  const rhSheet = ss.getSheetByName(RATING_HISTORY_SHEET_NAME);
  rhSheet.getRange(RH_FIRST_ROW, 1, RH_LAST_ROW - RH_FIRST_ROW + 1, 3).clearContent();


  const fsSheet = ss.getSheetByName(FULL_SCHEDULE_SHEET_NAME);
  fsSheet.getRange(FS_FIRST_ROW, 1, FS_LAST_ROW - FS_FIRST_ROW + 1, 3).clearContent();


  const apSheet = ss.getSheetByName(AP_POLL_SHEET_NAME);
  apSheet.getRange(AP_FIRST_ROW, 1, AP_LAST_ROW - AP_FIRST_ROW + 1, 2).clearContent();


  const teamsSheet = ss.getSheetByName(TEAMS_SHEET_NAME);
  const zeros = Array(numTeamRows).fill([0]);
  teamsSheet.getRange(FIRST_TEAM_ROW, TEAMS_PREVIOUS_RANK_COL, numTeamRows, 1).setValues(zeros);


  Logger.log("archiveSeason: cleared the season's working data and reset Previous Rank. " +
    "Remember to update SEASON_YEAR in Script Properties before the new season, double-check conference " +
    "labels for realignment, and run setPreseasonPriors() (or just weeklyUpdate) once the new year's talent data is out.");
}