# Growth log

Newest entries at the bottom of each section. Rules for this file are in ops/growth.md.

## Scorecard

| Week ending | Page views | Top sources of visits | Visits from AI assistants | PageSpeed phone / desktop | Original stories (in top ten) | Corrections |
|---|---|---|---|---|---|---|
| Fri 27 Nov 2026 (baseline, 7 days to 19:25) | 1,670 | Facebook first; ChatGPT 112; Google 56 | 112 (all ChatGPT) | 59 / 65 before the speed work; 92 / 100 after (28 Nov 00:18, photo lead) | not counted; c2c investigation was 2nd most read (238 views) | not counted |

## Changes and bets

- 27 Nov 2026. llms.txt added; robots.txt names the AI crawlers; map-only stories share their own map picture (img/og/map); front page sections, lead and top-12 list written into the page as plain HTML; Markdown copy of every story (story/<id>/index.md) and feed.json; long headlines drop "· The Seax" from the page title. BET: visits from AI assistants and Google clicks rise. CHECK: Sat 26 Dec 2026 (four weeks), against the week to 27 Nov. Not yet scored.
- 28 Nov 2026. Front page speed: date formatters reused; capped lists draw only the rows shown; sources directory drawn when the reader nears it; lower sections drawn in turns; festive banner script uses plain UTC; page scripts run after first paint (type="text/plain" + loader); room held for the area buttons, bulletin and ticker. BET: PageSpeed phone above 85. SCORED same day: phone 59 to 92, desktop 65 to 100, blocking time 610ms and 1,660ms to 0. KEPT.
- 28 Nov 2026. Accessibility: main landmark, valid roles on league table buttons, darker fixture dates and filter counts, heading levels announced correctly. BET: PageSpeed accessibility 95 to 100. SCORED 29 Nov 00:21: 100 on phone and desktop. KEPT.
- 29 Nov 2026. The lead's text is now written into the page for every desk-set lead, not only leads with their own wide photo (tools/build.py). BET: phone PageSpeed stays at 90 or above with a map or library-picture lead. SCORED same day with a non-photo lead (Stansted arrest): phone 90, desktop 100, no movement on load (0). KEPT.
- 29 Nov 2026. Correction: the 26 Nov c2c £2m story said the tamping machine would work between Upminster and Benfleet; Network Rail's release puts the track treatment trains there. Story reworded and the correction logged on /corrections/. Not a bet.

## Tried and dropped

- content-visibility:auto on lower sections: faster, but the menu then jumped to the wrong place. Never published.
- Running the page scripts after first paint, first attempt (requestAnimationFrame): no gain on Google's phone test, undone. It only worked once the banner script was fixed and the trigger was the browser's own first-contentful-paint entry.
- Smaller copies of card pictures: not built. Saves about 400KB on phones but does not move the speed score, and sharpness on high-resolution phones could not be checked from a desk.

## Lessons

- A fix is not live until the real page shows it. GitHub Pages takes a minute or two and caches for ten.
- Google's phone test paints late if ANY script before the main one is slow. One Intl.DateTimeFormat call in the banner script cost about two seconds.
- Blocking time of 0 can hide a slow page: work done before the first paint is not counted as blocking.
- Other desks push all day. Commit, rebase on origin/main, push, and never assume a push landed: tools/publish.py resets the checkout to origin/main and will drop an unpushed commit.
- A story marked "original" gets the Seax Investigates banner and a place on /investigates/. Do not use it for light stories.
- The headline checker refuses tabloid words such as "shock". Fun headlines pass if the verb is plain.
- Two sessions running the same desk at once duplicated Facebook group posts (23 Nov). Check you are alone first.
- Scores out of 100 given on 15 Nov (50) and 27 Nov (40) used different scales and cannot be compared. Use the scorecard.

## Runs

### Sun 29 Nov 2026, 00:16 to 00:25 (run by hand in the owner's session, before the desk was scheduled)
- **Desks:** newsroom, sport, inbox, bulletin, Facebook Page and X all published on Sat 28 Nov. The Facebook groups desk (17:41, 19:41, 20:41) and the Essex Police Facebook desk (20:05) each ended in under a minute and made no commits: most likely Chrome on the owner's computer could not be reached. Not confirmed.
- **Done:** lead text in the page for every desk-set lead; c2c £2m story corrected. Both checked: PageSpeed run at 00:21 and the corrections page.
- **Scored:** accessibility 96 to 100 (kept). Phone performance 90 with a non-photo lead.
- **Held or failed:** Bathing water ratings could not go in the news diary because the diary needs a date and none is published.
- **Next:** see ops/growth-backlog.md items 1 to 3.
- **Scheduled:** the desk now runs Monday, Wednesday and Friday at 10:43 UK time (created 29 Nov 00:27; first run Mon 30 Nov). It runs in the cloud, so it cannot use the browser on the owner's computer: speed is judged with tools/pagecheck.py unless a browser is reachable.
- **Needs you:** ADMIRALTY key; sender address for outreach. (Search Console access set up 29 Nov 2026: Google Cloud project seax-search-stats under theseaxessex@gmail.com, service account gsc-reader with no project roles, trusted only from seaxbot/theseax main, Restricted user in Search Console. To switch it off: remove gsc-reader under Search Console, Settings, Users and permissions.)
- finished

