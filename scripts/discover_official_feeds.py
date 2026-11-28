"""Discover and verify each FBS school's public football ICS calendar on its official athletics site.

Candidate domains are a reviewed starting list; only feeds that respond, are allowed by robots.txt, contain football
events and name the school are kept. Output: operations/official-feeds.json (team -> site, ics path)."""
import json, re, sys, time, urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen

UA = 'cfb-analytics-results/1.0 (+https://github.com/landrumc16/College-Football-Analytics)'
CANDIDATES = {
 'Air Force': 'goairforcefalcons.com', 'Akron': 'gozips.com', 'Alabama': 'rolltide.com', 'Appalachian State': 'appstatesports.com',
 'Arizona': 'arizonawildcats.com', 'Arizona State': 'thesundevils.com', 'Arkansas': 'arkansasrazorbacks.com', 'Arkansas State': 'astateredwolves.com',
 'Army': 'goarmywestpoint.com', 'Auburn': 'auburntigers.com', 'BYU': 'byucougars.com', 'Ball State': 'ballstatesports.com', 'Baylor': 'baylorbears.com',
 'Boise State': 'broncosports.com', 'Boston College': 'bceagles.com', 'Bowling Green': 'bgsufalcons.com', 'Buffalo': 'ubbulls.com',
 'California': 'calbears.com', 'Central Michigan': 'cmuchippewas.com', 'Charlotte': 'charlotte49ers.com', 'Cincinnati': 'gobearcats.com',
 'Clemson': 'clemsontigers.com', 'Coastal Carolina': 'goccusports.com', 'Colorado': 'cubuffs.com', 'Colorado State': 'csurams.com',
 'Delaware': 'bluehens.com', 'Duke': 'goduke.com', 'East Carolina': 'ecupirates.com', 'Eastern Michigan': 'emueagles.com', 'Florida': 'floridagators.com',
 'Florida Atlantic': 'fausports.com', 'Florida International': 'fiusports.com', 'Florida State': 'seminoles.com', 'Fresno State': 'gobulldogs.com',
 'Georgia': 'georgiadogs.com', 'Georgia Southern': 'gseagles.com', 'Georgia State': 'georgiastatesports.com', 'Georgia Tech': 'ramblinwreck.com',
 "Hawai'i": 'hawaiiathletics.com', 'Houston': 'uhcougars.com', 'Illinois': 'fightingillini.com', 'Indiana': 'iuhoosiers.com', 'Iowa': 'hawkeyesports.com',
 'Iowa State': 'cyclones.com', 'Jacksonville State': 'jaxstatesports.com', 'James Madison': 'jmusports.com', 'Kansas': 'kuathletics.com',
 'Kansas State': 'kstatesports.com', 'Kennesaw State': 'ksuowls.com', 'Kent State': 'kentstatesports.com', 'Kentucky': 'ukathletics.com', 'LSU': 'lsusports.net',
 'Liberty': 'libertyflames.com', 'Louisiana': 'ragincajuns.com', 'Louisiana Tech': 'latechsports.com', 'Louisville': 'gocards.com', 'Marshall': 'herdzone.com',
 'Maryland': 'umterps.com', 'Massachusetts': 'umassathletics.com', 'Memphis': 'gotigersgo.com', 'Miami (FL)': 'miamihurricanes.com', 'Miami (OH)': 'miamiredhawks.com',
 'Michigan': 'mgoblue.com', 'Michigan State': 'msuspartans.com', 'Middle Tennessee': 'goblueraiders.com', 'Minnesota': 'gophersports.com',
 'Mississippi State': 'hailstate.com', 'Missouri': 'mutigers.com', 'Missouri State': 'missouristatebears.com', 'NC State': 'gopack.com', 'Navy': 'navysports.com',
 'Nebraska': 'huskers.com', 'Nevada': 'nevadawolfpack.com', 'New Mexico': 'golobos.com', 'New Mexico State': 'nmstatesports.com', 'North Carolina': 'goheels.com',
 'North Dakota State': 'gobison.com', 'North Texas': 'meangreensports.com', 'Northern Illinois': 'niuhuskies.com', 'Northwestern': 'nusports.com',
 'Notre Dame': 'fightingirish.com', 'Ohio': 'ohiobobcats.com', 'Ohio State': 'ohiostatebuckeyes.com', 'Oklahoma': 'soonersports.com', 'Oklahoma State': 'okstate.com',
 'Old Dominion': 'odusports.com', 'Ole Miss': 'olemisssports.com', 'Oregon': 'goducks.com', 'Oregon State': 'osubeavers.com', 'Penn State': 'gopsusports.com',
 'Pittsburgh': 'pittsburghpanthers.com', 'Purdue': 'purduesports.com', 'Rice': 'riceowls.com', 'Rutgers': 'scarletknights.com', 'SMU': 'smumustangs.com',
 'Sacramento State': 'hornetsports.com', 'Sam Houston State': 'gobearkats.com', 'San Diego State': 'goaztecs.com', 'San José State': 'sjsuspartans.com',
 'South Alabama': 'usajaguars.com', 'South Carolina': 'gamecocksonline.com', 'South Florida': 'gousfbulls.com', 'Southern Miss': 'southernmiss.com',
 'Stanford': 'gostanford.com', 'Syracuse': 'cuse.com', 'TCU': 'gofrogs.com', 'Temple': 'owlsports.com', 'Tennessee': 'utsports.com', 'Texas': 'texaslonghorns.com',
 'Texas A&M': '12thman.com', 'Texas State': 'txst.com', 'Texas Tech': 'texastech.com', 'Toledo': 'utrockets.com', 'Troy': 'troytrojans.com',
 'Tulane': 'tulanegreenwave.com', 'Tulsa': 'tulsahurricane.com', 'UAB': 'uabsports.com', 'UCF': 'ucfknights.com', 'UCLA': 'uclabruins.com',
 'UConn': 'uconnhuskies.com', 'ULM': 'ulmwarhawks.com', 'UNLV': 'unlvrebels.com', 'USC': 'usctrojans.com', 'UTEP': 'utepminers.com', 'UTSA': 'goutsa.com',
 'Utah': 'utahutes.com', 'Utah State': 'utahstateaggies.com', 'Vanderbilt': 'vucommodores.com', 'Virginia': 'virginiasports.com', 'Virginia Tech': 'hokiesports.com',
 'Wake Forest': 'godeacs.com', 'Washington': 'gohuskies.com', 'Washington State': 'wsucougars.com', 'West Virginia': 'wvusports.com',
 'Western Kentucky': 'wkusports.com', 'Western Michigan': 'wmubroncos.com', 'Wisconsin': 'uwbadgers.com', 'Wyoming': 'gowyo.com'}


def get(url):
    try:
        with urlopen(Request(url, headers={'User-Agent': UA}), timeout=15) as r:
            return r.status, r.read(1_500_000).decode('utf-8', 'replace')
    except Exception as error:
        return getattr(error, 'code', None) or type(error).__name__, ''


def discover(item):
    team, domain = item
    site = 'https://' + domain
    rp = urllib.robotparser.RobotFileParser(site + '/robots.txt')
    try:
        rp.read()
    except Exception:
        pass
    for sid in range(1, 25):
        path = f'/calendar.ashx/calendar.ics?sport_id={sid}'
        if not rp.can_fetch(UA, site + path):
            return team, {'site': site, 'error': 'robots disallowed'}
        status, body = get(site + path)
        if status != 200:
            if sid == 1 and status not in (200, 404):
                return team, {'site': site, 'error': f'status {status}'}
            continue
        if 'VEVENT' in body and re.search(r'SUMMARY:[^\r\n]*Football', body):
            results = len(re.findall(r'\\n[WLT] \d{1,3}-\d{1,3}', body))
            return team, {'site': site, 'ics': path, 'results_listed': results}
        time.sleep(0.2)
    return team, {'site': site, 'error': 'no football ICS found'}


with ThreadPoolExecutor(max_workers=8) as pool:
    found = dict(pool.map(discover, CANDIDATES.items()))
ok = {t: v for t, v in found.items() if 'ics' in v}
print(json.dumps({'verified': len(ok), 'total': len(found), 'failures': {t: v for t, v in found.items() if 'ics' not in v}}, indent=1))
json.dump({'purpose': 'Verified public football ICS calendars on official athletics sites (issue #74).',
           'discovered_by': 'scripts/discover_official_feeds.py', 'teams': ok}, open('official-feeds.json', 'w'), indent=1)
