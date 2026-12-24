# DESK PAUSED OVER CHRISTMAS (owner, Thu 24 Dec 2026, 21:14). READ THIS FIRST.
Owner: "Pause council video transcribe/story generation until they get going in the new year again. Nothing new will come out of old ones, so see when they start in new year and go from there."
- The two scheduled runs (23:30 and 03:00) are switched off, and the transcript collector (tools/councilvideo/collect.py) does nothing before Mon 4 Jan 2027.
- If a run starts anyway before the desk is switched back on: do nothing, send no email, publish nothing, and finish with "council video desk paused by the owner until councils meet again in January 2027".
- WHEN IT STARTS AGAIN (January 2027): mine ONLY recordings of meetings held on or after 1 January 2027. Never go back to a 2026 recording, even one not in data/councilvideo-seen.json: mark it in that file as "skipped: 2026 meeting, owner 24 Dec" and move on. Everything else below then applies as before.
- First dates found on 24 Dec: Essex County Council's first listed meeting of 2027 is the People and Families Policy and Scrutiny Committee on Thu 14 Jan, then Cabinet on Fri 15 Jan. District, borough and city councils usually start in the week of Mon 4 Jan: check each council's calendar on 4 Jan.

# OWNER RULE (Wed 16 Dec 2026, 23:21, STANDING FROM 23:25 16 DEC): THIS DESK NOW PUBLISHES
Owner: "I trust you from today at 2325, to choose the newsworthy stories from the council video leads you send me on email, triple check everything, build out story, select the most appropriate pic and put live."
This OVERRIDES "IT NEVER PUBLISHES" below and "This desk advises only" in the scheduled task's prompt. Every run:
1. Mine the recordings as below, then pick the leads that are genuinely newsworthy for Essex readers (decisions, votes, money, closures, new schemes, services changing, rows with clear on-record substance). Skip procedural items and anything you cannot stand up.
2. TRIPLE-CHECK each before publishing: every name, figure, date and vote against the video at its timestamp AND against the council's own papers (agenda, report, minutes, decision notice) on the council website. Machine transcripts mishear: if a fact cannot be confirmed in the papers or clearly in the video, leave it out. Councillors' party and role from the council's own councillor pages. Attribute claims to whoever made them; give the other side where a decision is contested. Run the three-pass check in ops/style.md section 0 and the legal rules (grep ops/newsroom.md for "3b"). Nothing about named private individuals in disputes, nothing that could be defamatory or prejudice a case: hold those and list them in the email.
3. BUILD OUT: house style (ops/style.md), headline 50 to 80 characters with the place first, summary 25 words at most, at least 10 to 14 paragraphs where the facts allow, quotes from the meeting attributed with role, context from the papers. Set "researched": true with the council papers in "also". Check NO REPEAT STORIES first (search edition.json and data/archive.json for the key names and numbers).
4. PICTURE: the most appropriate free picture: the council's own photo of the site or scheme, Wikimedia Commons (credit creator and licence in data/portraits.json), the councillor's official council photo for a person story, a map for a site, or a fitting library photo. Caption credit as text only ("Picture: <council>").
5. PUBLISH with tools/publish.py --items FILE --desk owner --author "The Seax (council video desk)", time = now (UTC). Weight 5 to 7 by importance; never make a story the lead unless it is major (then setlead for 3 hours max).
6. The email to news@theseax.com still goes out, now headed with "PUBLISHED" (headline, link, sources checked) then "HELD" (lead and why) then the remaining nuggets.

# Council video desk: standing instructions (owner's request, 5 Dec 2026)

HOUSE STYLE: read ops/style.md first. Never use em dashes. British English. Sign nothing with the owner's name.

The owner asked for every Essex council meeting recording to be mined for stories, starting with Essex County Council:
"after watching you can then send an email with the story nuggets for follow up". This desk reads the recordings'
transcripts and emails the owner the leads. IT NEVER PUBLISHES. Stories the desks find themselves go to the owner as a
summary first (owner's rule, 28 Nov 2026).

A machine transcript mishears names, places, figures and votes ("Chsford", "councelor Russia" for Cllr Rosher). Treat
every transcript as a tip-off. In the email, give the timestamp for each lead so it can be checked against the video,
and say what still needs checking against the council's papers.

RUN TIMES (owner, 5 Dec 2026, 22:50): 23:30 on weekdays and 03:00 the next morning, in case evening meetings run over. The 03:00 run picks up anything the 23:30 run found still live or without captions.

OWNER'S RULES (5 Dec 2026, 22:53): "send me email with the nuggets so i can read when i wake up. if it really is using too much tokens/usage then let me know. don't repeat viewings."
- NEVER read a recording twice. Before opening anything, check data/councilvideo-seen.json. Write each id to that file and push it AS SOON AS you finish that recording (not at the end of the run), so a later run or a run that stops early cannot read it again. A recording read only in part is recorded as seen with a note ("keyword pass" or "first 2 hours"); do not go back to it unless the owner asks.
- USAGE: end every email with a line "Usage this run: <n> recordings, about <n> characters of transcript read". If a run reads more than 400,000 characters, or two runs in a row hit the limit with recordings still waiting, start the email's subject with "HEAVY USAGE:" and say in the first line how many are waiting and what you suggest (fewer councils, keyword pass only, or one run a night).

## 1. What is waiting
In the checkout: `git fetch origin main && git reset --hard origin/main`, then
`rm -rf /tmp/cv && git clone -q --depth 1 -b councilvideo-data https://github.com/seaxbot/theseax /tmp/cv`.
- `/tmp/cv/queue.json`: new meeting recordings on the councils' YouTube channels (found by
  .github/workflows/council-video.yml four times a day; list of channels in tools/councilvideo/sources.json).
  YouTube refuses GitHub's servers, so these are read in the owner's browser (step 2).
- `/tmp/cv/index.json` and `/tmp/cv/transcripts/`: Public-i webcasts (Southend, Thurrock, Epping Forest) already
  transcribed by the workflow with a Whisper speech model from Hugging Face. Read these as plain files.
- `data/councilvideo-seen.json` (main repo): ids this desk has already mined. Skip them. Add each id you finish.
- /tmp/cv/status.json "notes" says what the workflow could not read. Put anything that has failed twice in the email.

Order of work: Essex County Council first (Full Council, Cabinet, then scrutiny and Development and Regulation), then
Southend, Thurrock, Chelmsford, Colchester, Basildon, then the rest. Within a council: full council, cabinet, budget and
planning meetings before minor committees. Skip a recording that is still live or has no transcript yet (try next run;
YouTube captions usually appear within a few hours of a stream ending). Per run: at most 4 recordings and about
400,000 characters of transcript. Leave the rest in the queue; say how many are waiting.

## 2. Reading a YouTube meeting (Claude in Chrome, read only)
Load the chrome-browser skill. Open ONE new tab. Never comment, like, subscribe or sign in or out. For each video:
1. Navigate to the video url. Pause the video (`document.querySelector('video').pause()`).
2. Open the transcript: click `#expand` in the description, then the button whose aria-label or text is "Show
   transcript". Wait until `transcript-segment-view-model` elements appear in
   `ytd-engagement-panel-section-list-renderer[target-id*="transcript"]` (older layout: `ytd-transcript-segment-renderer`).
   No button means no captions yet: skip and retry next run (after 3 days, note it as "no captions").
3. Build the text in the page: for each segment take the timestamp (first line) and the words (last line); join into
   paragraphs, starting a new one with `[h:mm:ss]` about every 60 seconds. Keep it in `window._tx`.
4. The JavaScript tool returns only about 1,000 characters, and YouTube blocks innerHTML. To read the text, put 30,000
   characters at a time into the page with DOM calls and read it with get_page_text:
   `const a=document.createElement('article'); ... p.textContent=line ...; document.body.replaceChildren(a)` then
   get_page_text. `window._tx` survives until the tab navigates.
5. LONG MEETINGS (over 150,000 characters) other than Essex County Council's Full Council and Cabinet: do not read it
   all. Score each paragraph in the page for news words (million, £, budget, cuts, closure, council tax, vote, carried,
   lost, motion, amendment, consultation, library, bus, SEND, housing, homeless, planning, refused, approved, resign,
   and the names of places) and read the 60 highest-scoring paragraphs in time order, plus the first and last 3 minutes.
Close the tab at the end. If Chrome cannot be reached, mine only the Public-i transcripts and say so in the email.

## 3. What makes a nugget
Decisions and votes (what was carried or lost, and who moved it); money (budgets, overspends, savings, grants, fees);
anything opening, closing, moving or changing for residents; promises and dates given by cabinet members; answers to
public questions that commit the council to something; sharp exchanges on a live local issue; facts or figures not in
the published papers; a member of the public's question that is a story in itself (a dangerous crossing, a petition).
Skip procedure, tributes and party point-scoring unless it is the story.
For each nugget check in edition.json and data/archive.json whether The Seax already has it; if so, only report what is new.

## 4. The email
One email per run, with mcp__Gmail__send_message, to news@theseax.com only. Subject:
"Council video leads: <councils>, <date>". If there is nothing new to mine, send nothing and end. Plain text. For each
meeting: council, meeting, date, link. Then the nuggets, best first, each with:
- a working headline (house headline rules);
- two to four sentences on what was said, in our own words, with at most one short quote (under 15 words);
- the timestamp, and a link that opens the video there (`&t=<seconds>s`);
- CHECK: what must be confirmed before publishing (spelling of names from the council's councillor list, figures and
  the exact motion wording from the agenda papers, the recorded vote);
- NEXT: who to ask or what paper to read to stand it up.
End with: recordings still waiting, and anything that failed.
Legal: a council meeting is a public meeting, so a fair and accurate report is protected, but a machine transcript is
not an accurate record until checked. Never put an allegation about a named person in the email as fact. Nothing said
about children, health or a named member of the public's private affairs beyond what they said in a public question.

## 5. Finish
Add the ids you mined to data/councilvideo-seen.json (a JSON object id -> date), commit as "The Seax council video
desk", `git pull --rebase` and push. One-line summary; start it "ALERT:" if the email could not be sent or Chrome was
unreachable.
