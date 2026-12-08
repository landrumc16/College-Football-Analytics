# Physical Android acceptance of the Records Room (owner instructions)

Automated acceptance covers Android Chrome **emulation** (install, update, offline, recovery at five widths). These steps
confirm the same journeys on a real phone. They take about 20 minutes.

## When to run them

A phone can only test a site it can reach. This branch is not deployed, and no deployment is authorized, so:

1. **Baseline (any time):** run steps 1–5 on the current production site now. This records how your phone behaves with
   the existing files.
2. **Acceptance:** run all the steps again only after you approve migration step 1 at a tested SHA and it is deployed.
   The Records Room check (step 6) applies only then.

Nothing here needs a purchase, an account, a developer mode or a USB cable.

**Before acceptance (optional):** the nonproduction preview (a private claude.ai page; the link is in the RC report)
opens on a phone browser when you are signed in. It shows the Records Room with the same compressed, shared generation,
so step 6 can be tried there early. It is not an installable app, so steps 1, 2, 4, 5 and 7 do not apply to it.

## Before you start

- An Android phone with Chrome up to date (Settings › Apps › Chrome › App details in store).
- Wi-Fi on. You will switch to airplane mode during the test.
- If the app is already installed, long-press its icon, choose **App info**, then **Uninstall**. Then in Chrome open
  ⋮ › Settings › Site settings › All sites, find the site and choose **Clear & reset**.

## Steps

Record a pass or fail for each step, with a screenshot (power + volume down) when something looks wrong.

1. **Open and install.** Open the site in Chrome. Wait for Home to finish loading. Tap ⋮ › **Install app** (or **Add to
   Home screen › Install**). Expected: an app icon appears on the home screen.
2. **Launch as an app.** Close Chrome. Open the app from its icon. Expected: no browser address bar. Home shows your
   favorite team and its next game.
3. **Navigate.** Visit Home, Rankings, Teams, Playoffs and Research. In Teams, open your favorite's profile. Expected:
   every page loads, nothing is cut off at the right edge, tables scroll inside their frame.
4. **Offline.** Switch on airplane mode. Close the app fully (recent apps › swipe it away). Reopen it. Expected: Home
   and the pages you visited open from the phone. A notice may say the data could be out of date. Switch airplane mode
   off.
5. **Update.** Leave the app open on Wi-Fi for two minutes, then close and reopen it. Expected: no error. If a
   new version was published, the app shows the newer data after reopening (the footer or data-freshness notes show the
   newer time).
6. **Records Room (acceptance run only).** Research › Data Sources › open **Records Room · Master Catalog**. Expected:
   - the summary shows a generation number and "every file verified against its manifest";
   - type `Texas Tech 2016` or choose School = Texas Tech and Season = 2016: games from 2016 are listed;
   - tap a game: its details appear, with **Related records** links; tap one and it opens;
   - the line "Index partitions opened for this question" shows a small number (1–10).
   - Index partitions are stored compressed (index schema 2) and decompressed on the phone. Any Chrome from 2020 or later
     supports this. If the Records Room says it cannot open compressed partitions, record Chrome's version: that is a
     failure to report, and the rest of the app must keep working.
7. **Recovery.** In Chrome (not the app) open ⋮ › Settings › Site settings › All sites › the site › **Clear & reset**.
   Open the app again on Wi-Fi. Expected: it reloads and works as in step 2.

## What to send back

The phone model and Android version, Chrome's version (⋮ › Settings › About Chrome), the pass/fail list and any
screenshots. Failures are fixed on the branch and the automated emulation tests are extended to cover them before
another physical run.
