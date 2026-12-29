# AdSense submission: owner instructions (prepared 2026-12-29; NOT submitted)

Submitting the site for review and turning advertising on are separate owner decisions. Neither has been done.

## Before you submit
| Check | Status | Evidence |
|---|---|---|
| Ownership tag | Done | `<meta name="google-adsense-account" content="ca-pub-2940814737914585">` is served on both commercial addresses; the Cloudflare mirror requires it on every deploy |
| Privacy policy | Live when PR #269 merges | `https://collegefbanalytics.com/privacy.html`, owner-approved 2026-12-29 and re-verified against the code |
| Contact | Done | `https://collegefbanalytics.com/contact.html` and `contact@collegefbanalytics.com` (Email Routing) |
| Original content, navigation, mobile | Done | Five destinations, verified at 390 px and 1536 px in the commercial-mode rehearsal |
| No ad code before approval | Done | `tests/test_ads_prepared.py`; the mirror bans ad scripts |
| Commercial eligibility of published data | **Activation only** | The gateway receipt lists what is withheld or unhandled (`INSTITUTE-COMMERCIAL-ARCHITECTURE.md`). The review does not serve ads, so it can proceed. Activation requires `"unhandled": []` |

## Your own obligations (only you can check these)
- **Employer compliance.** If you are employed:
  - read your employer's outside-employment, outside-business-activity and conflict-of-interest policies;
  - get any required approval or disclosure before receiving advertising income;
  - keep the site's work off employer time, equipment, accounts and confidential information.

  Nothing in this repository records an employer policy, and none was assumed.
- **Account and payments.** AdSense needs your legal name and address for payments, US tax information (Form W-9 in the AdSense tax settings), and later a mailed PIN to verify the address. Advertising income is taxable; record it.
- **Age and identity.** You must be at least 18. Use your own Google account; do not share its access.

## Submitting (when you approve)
1. Sign in to AdSense with the account that owns `ca-pub-2940814737914585`.
2. **Sites → Add site → `collegefbanalytics.com`** (the root domain; `www` is covered).
3. Choose the **meta tag** verification method; the tag is already live. Do not choose ads.txt or code snippets: the site deliberately publishes no ad code before approval.
4. Request review. Google's review commonly takes days to a few weeks. Change nothing on the commercial domain's structure during review.
5. Do **not** create ad units, publish `ads.txt` or set `advertising_active` until the review is approved and you separately approve activation.

## After approval (each step needs your approval)
Follow `ADS-ACTIVATION.md`:
1. Configure **Privacy & messaging**: the EEA/UK/Switzerland consent message, the US-state opt-out message, and non-personalized ads.
2. Confirm the gateway receipt shows `"unhandled": []`. See the outstanding items in the readiness report.
3. Set `advertising_active`.
4. Activate the prepared ad code in one reviewed PR.
5. Run the acceptance checks.
