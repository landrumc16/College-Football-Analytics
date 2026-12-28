# Privacy policy: draft for owner approval (blocker B2)

**Status: draft, not published.**
- The owner approves the wording before it goes live as a page on the site.
- Part 1 describes what the site does today, taken from `web/src/analytics.ts`, `web/src/AnalyticsPrivacy.tsx` and the
  hosting setup (checked 2026-12-28).
- Part 2 is added only when advertising is activated. It holds the disclosures the AdSense program policies require.
- This is not legal advice.

**Publishing plan once approved:**
- add a static `privacy.html` (or an in-app view), linked from About & Privacy and from every page footer;
- add it to the Cloudflare and GitHub Pages packages.

---

## Part 1: College Football Analytics privacy policy (current practice)

*Last updated: [date of publication]*

College Football Analytics is a free college football research and analytics site. It is available at
collegefbanalytics.com and landrumc16.github.io/College-Football-Analytics. You can use every feature without an
account, and we never ask for your name, email address or other contact details.

### What stays on your device
| Item | Where | Purpose | How to remove it |
|---|---|---|---|
| Your saved teams (`cfba-favorites-v1`) | Browser local storage | Shows your teams first | Clear them in the app or clear site data |
| Your analytics choice (`cfba-analytics-choice-v1`) | Browser local storage | Remembers whether you allowed measurement | Change it in About & Privacy |
| Offline copy of the site | Browser cache (service worker) | Lets the app open offline | Clear site data or uninstall the app |

None of these are sent to us.

### Optional, consent-based measurement
We measure how the site is used only if you choose to allow it. Measurement is **off unless you turn it on**. If your
browser sends Global Privacy Control or Do Not Track, it stays off.

**When it is on, we record:**
- which section you viewed;
- which school pages, comparisons or scenarios you opened (school names only);
- your device type (phone, tablet or desktop);
- whether the site is installed as an app;
- whether the app hit an error.

**IDs:**
- *Visit-only:* a random ID that lasts for the browser tab and changes after 30 minutes of inactivity.
- *Repeat visits* (only if you choose it): a random browser ID kept for up to 30 days.

Neither ID is linked to an account, and neither can identify you.

**What we never record:**
- your IP address (it is discarded and geolocation is disabled);
- your location, page addresses or referrers;
- what you type;
- screen recordings;
- cookies;
- cross-site identifiers.

Events go to PostHog (US), our analytics processor, and are not sold or shared. You can turn measurement off in
About & Privacy at any time. That deletes the IDs on your device and stops collection. It does not erase events
already received.

### Hosting
The site is served by GitHub Pages and Cloudflare. Like any web host, they process your IP address and request
details to deliver the pages and protect against abuse, under their own privacy policies. We do not receive or keep
those logs. We see only aggregate counts (for example, daily requests) in the hosts' dashboards.

### Sources and research
The site publishes public football information and our own analysis. It does not publish personal information about
visitors.

### Children
The site is a general-audience sports site. It is not directed at children under 13 and does not knowingly collect
their information.

### Contact and changes
- **Questions:** open an issue at github.com/landrumc16/College-Football-Analytics/issues. A dedicated contact page
  is planned (review item R4).
- **Changes:** we will post any change here with a new "last updated" date.

---

## Part 2: added only when advertising is activated (AdSense requirements)

> **Advertising.**
> - We show ads served by Google AdSense.
> - Third-party vendors, including Google, use cookies to serve ads based on your prior visits to this and other
>   websites. Google's use of advertising cookies enables it and its partners to serve ads to you based on those visits.
> - You can opt out of personalized advertising at Google's Ads Settings (adssettings.google.com), or opt out of some
>   third-party vendors' cookies at www.aboutads.info/choices.
> - In the EEA, the UK and Switzerland, a consent message from a Google-certified consent platform (blocker B3) asks
>   for your choice before any advertising cookies are used.
> - In US states with privacy laws, you can opt out of the use of your information for targeted advertising through
>   the same message or the links above.
> - See "How Google uses information from sites that use our services" (policies.google.com/technologies/partner-sites).

**Changes that go with Part 2:**
- update "What we never record → cookies" to say that cookies are used by the advertising partner only, under the
  consent rules above;
- update the consent text in About & Privacy so that it covers advertising separately from site measurement.

## Owner checklist
1. Approve or edit the Part 1 wording.
2. Choose a contact channel that keeps your personal email private (for example, a site contact form or a new
   project address).
3. Approve the Part 2 wording for use at activation.
