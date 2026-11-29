# Growth backlog

Ranked, best first, at most 20. Each item: what, why (evidence), effort, what blocks it. Rules are in ops/growth.md.

1. **LEAD: A&E waits at the three Essex hospital trusts.** October 2026 figures are on gov.uk; the site has never run an A&E story. For the data desk. Blocked by: fetching NHS England's files needs approval in a watched session.
2. **LEAD: bathing water ratings for Essex beaches, 2026.** Not published as of 28 Nov; previous years landed 25 Nov, 26 Nov, 1 Dec. Never covered by the site. Cannot go in the news diary (no date): check gov.uk "Bathing waters in England: compliance reports" at the start of each run until it appears.
3. **Why two Facebook desks ended in under a minute on Sat 28 Nov evening.** Evidence: groups desk 17:41, 19:41, 20:41 and police Facebook desk 20:05 made no commits. Likely Chrome unreachable. Check their next runs; if it repeats, tell the owner.
4. **Bing numbers for this desk.** Search Console is done (29 Nov 2026: `searchconsole.json` on `search-data`). Evidence: no Bing data. Blocked by: owner to grant Bing Webmaster access or export.
   - First reading, 1 to 28 Nov 2026: 213 clicks, 6,369 impressions, average position 11.7; phones 169 clicks at position 8.6, desktop 41 at 18.5. Both sitemaps read with no errors but Google reports 0 of 913 pages indexed from the sitemap count: check the Pages report before treating that as a fault. Google News: 8 impressions, 0 clicks. Discover: none.
5. **Masthead skyline is the largest thing painted on phones when the lead has no photo.** Evidence: PageSpeed 29 Nov, phone LCP 3.4s, render delay 790ms on div.skyline. Try preloading the masthead picture. Note the festive banners replace it from 1 Dec to 3 Jan, so preload whichever picture the banner script will choose, or leave this until January. Effort: small. Expected: phone 90 to about 93.
6. **"Can I cross the Strood?" tide box for Mersea.** Owner liked lovemersea.co.uk's page. Blocked by: owner to sign up for the free ADMIRALTY Discovery key; then read the licence (the free tier appears not to allow storing the data).
7. **Rules to retire from ops/newsroom.md.** Evidence: the file is about 345,000 characters and read on every run. List spent one-day and one-story rules for the owner to approve. Effort: medium, read-only.
8. **LEAD: children in temporary accommodation by Essex council.** Latest national quarter found was January to March 2026; the next is due. Release date not confirmed.
9. **Smaller copies of card pictures.** Evidence: PageSpeed flags about 400KB. Blocked by: owner to compare a test page on his own phone.
10. **Outreach lists: press offices, official bodies, Essex employers, clubs.** Owner's request of 27 Nov. Blocked by: owner to choose a sender address; reading the press pages needs approval in a watched session.
11. **Evergreen local pages** (who is my MP, bin days, council tax by district). Evidence: weak, no search data yet. Revisit after item 4.
