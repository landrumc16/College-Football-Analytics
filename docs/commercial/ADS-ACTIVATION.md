# Advertising: prepared, not active

**Status (2026-12-28):** prepared only.
- No ad script, tag or `ads.txt` is published.
- No AdSense review has been requested.
- Activation needs the owner's explicit approval.

## What is prepared (`ads/`, outside the site build)

| File | Purpose |
|---|---|
| `ads/adsLoader.ts` | Loads AdSense once, after the page is idle, and only under all of these conditions:<br>• on `collegefbanalytics.com` or `www.collegefbanalytics.com`;<br>• in a build with `VITE_ADS_ENABLED=true`;<br>• never for `navigator.webdriver`, headless, Lighthouse or crawler user agents, `?analytics_test=1`, or test builds.<br>Ads are non-personalized (`requestNonPersonalizedAds = 1`) unless the owner later approves personalized ads. Global Privacy Control always keeps them non-personalized. |
| `ads/placements.ts` | Four slots, at most one per view. Each sits between complete sections and reserves its height, so nothing shifts.<br>Never inside or next to tables, navigation, My Teams, the consent prompt, scenarios, forecasts, market comparisons, or the install, update and offline screens. |
| `ads/AdSlot.tsx` | A labelled "Advertisement" unit with a fixed minimum height. It renders nothing when ads are blocked. |
| `ads/consentControls.ts` | "Privacy and cookie settings" (reopens the EEA/UK/CH consent message) and "Do not sell or share my personal information" (US state opt-out) for the About & Privacy panel. They show only when Google's script offers those functions. Confirm the function names against Google's documentation at activation |
| `ads/ads.txt` | `google.com, pub-2940814737914585, DIRECT, f08c47fec0942fa0` |

## Guarantees and the tests that enforce them
- **No ad code ships.** `tests/test_ads_prepared.py` fails if `web/src`, `web/public` or `web/index.html` contains AdSense code or `ads.txt`.
- **Football content is untouched.** The prepared files import nothing from the site: `web/tests/ads-prepared-unit.mjs`, run in v5-acceptance. Rankings, forecasts, research and analytics therefore cannot depend on advertising, and advertising cannot read them.
- **Loading rules hold.** The same unit test covers which hosts, traffic and builds load ads, the non-personalized defaults, and the single deferred script.
- **Restricted sources.** `scripts/commercial_guard.py` runs in CI. Once `operations/commercial-mode.json` says `"advertising_active": true`, any restricted provenance in published data fails CI.

## Consent (EEA, UK, Switzerland)
Use Google's **Privacy & messaging** consent message, a Google-certified CMP that is free in the AdSense account:
1. AdSense → **Privacy & messaging** → **European regulations** → create a message for the site. Choose "Consent" with the "Do not consent" and "Manage options" buttons.
2. Add the privacy policy URL: `https://collegefbanalytics.com/privacy.html`.
3. Under **US state regulations**, create the opt-out message ("Do not sell or share my personal information").
4. In each message's settings, keep the default floating link, or turn it off once `ads/consentControls.ts` is in the
   About & Privacy panel, so visitors can always revisit their choice.
5. Set ad personalization to **non-personalized** wherever AdSense offers the choice, matching
   `requestNonPersonalizedAds` and the privacy policy. Menu locations change, so find the setting in the AdSense
   account rather than relying on a path recorded here.

The message runs with the AdSense script. The site's own PostHog consent prompt is separate and unchanged.

## Activation, in order (each step needs the owner)
1. **Prerequisites:** the privacy policy (PR #269) is approved and live, with its date filled in, and Email Routing delivers to `contact@`.
2. **Restricted sources (Institute-first architecture):**
   - The commercial gateway (`scripts/commercial_gateway.py`, run by the Cloudflare mirror) re-credits or withholds ineligible material in the commercial copy. Its receipt `commercial-gateway-receipt.json` must show `"unhandled": []`.
   - Then set `"advertising_active": true` in `operations/commercial-mode.json`. CI then requires the commercial copy to be clean, and the mirror fails before deployment if anything is unhandled.
   - Written NCAA permission (`NCAA_COM_AUTHORIZED`) is optional: without it, NCAA.com is simply not used commercially.
   - Since 2026-12-31, official-calendar results that CFBD has not confirmed are withheld from the commercial copy:
     `results_withheld` in `fast-results.json`, and `result_withheld` or `pairings_withheld` in `postseason-2026.json`.
     Their game-level scores are blanked.
   - **Derived information is withheld with the result (2026-12-31).** This covers:
     - the Records Room catalog's copy of the result;
     - later playoff games the result decides, and next-game pointers;
     - the later-round chances (`cfp_advancement`);
     - the bracket packet's matchup result;
     - the school recap's postseason block and summary line;
     - research notes that state the result.

     The gateway then looks for every withheld result by its content, in any file and in any form. A restatement no
     rule handles is unhandled, so the commercial copy fails closed. When the gateway changes a catalog file, it
     restamps the Records Room manifest so the app keeps loading it.
   - **Checked in the browser** on a build served with the commercial copy of the live site:
     - Playoffs shows "Final (score not shown on this site)", never "Not yet played";
     - a profile record says how many postseason results it leaves out;
     - the recap's postseason line reads "Not shown on this site".

     With the Institute copy, the same build shows every score unchanged.
   - **Still unhandled, so the copy fails closed:** three College Poll Archive views (`hype-ranking-depth.json`,
     `v10-research.json`, `v5-program-report-cards.json`), whose publisher is `unresolved`. These findings predate the
     2026-12-31 changes.
3. **Review submission:** the owner submits the site in AdSense, which checks the existing `google-adsense-account` meta tag.
4. **Code activation (after approval):**
   - copy `ads/adsLoader.ts`, `ads/AdSlot.tsx`, `ads/placements.ts` and `ads/consentControls.ts` into `web/src` (consent controls into About & Privacy), and `ads/ads.txt` into `web/public`;
   - set `VITE_ADS_ENABLED=true` in the production build only;
   - update `tests/test_ads_prepared.py` deliberately, in the same reviewed PR;
   - create ad units and fill in the slot IDs.
5. **Acceptance:**
   - the full browser suite;
   - the 4x-CPU budget (ads load after idle, so the budget must still pass);
   - no layout shift;
   - live checks of the consent message from an EEA location (or Google's preview).
