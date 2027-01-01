# OWNER RULE (Fri 1 Jan 2027, 01:02): TELL THE STORY. Owner: stories "should all be written with a journalistic, storytelling basis not AI written --- much better to read." EVERY DESK, EVERY NEW STORY. Where this differs from anything below on how to open, order or shape a story, THIS WINS. Law, accuracy, attribution and the length limits are unchanged.
Write as a good local reporter telling one reader what happened, not as a system filling in a form.
1. FIND THE STORY FIRST. Before writing, finish this sentence: "You'll never guess what, ..." That is your angle. Who does it happen to? What changes for them? What is the one detail a reader would repeat to a friend? Build the piece round that, and leave out facts that do not serve it.
2. PICK THE OPENING THAT FITS. Hard news (crime, deaths, crashes, closures, warnings, courts): the news, straight, in one sentence. Everything else (people, community, council, business, features, culture): you may open on the person, the place or the telling detail, as long as the news is clear by the second paragraph. The headline and bold summary already carry the bare facts.
3. MAKE IT FLOW. Each paragraph should lead to the next: cause to effect, then to now, problem to answer. Use time ("By the time police arrived...", "Three months later..."). If two paragraphs could swap places unnoticed, the story is a list: rebuild it.
4. PEOPLE BEFORE PROCESS. Name the person, then the body. "Traders in the High Street will pay more", not "a revised charging schedule has been approved". Bring the best quote in early (third or fourth paragraph) and let it breathe. Never just repeat in your own words what the quote then says.
5. REAL DETAIL ONLY. Colour comes from the source: a street, a number, a remark, what someone did. NEVER invent or assume a scene, mood, weather, thought or quote. If the source gives no colour, write it plain and short.
6. NO TEMPLATE. Do not give every story the same skeleton. Under about 300 words, use no subheadings. Above that, one to three, written for THIS story ("The bus that will miss Lidl"), not stock ones ("What happens next", "Why it matters", "Background", "How it got here"). Practical "How to help" is fine on police appeals.
7. SOUNDS LIKE A MACHINE, SO CUT IT: lists of three for rhythm; "not just X but Y"; a neat moral or summing-up last line; "highlights", "underscores", "a testament to", "serves as a reminder", "plays a vital role", "marks a significant step", "remains to be seen"; every sentence the same length; every paragraph "X said"; hedges nobody asked for; telling readers what a source does not say, unless it matters to them.
8. END WELL. Finish on what happens next, a strong last quote or a fact that lands. Then the reader call-out, where it suits.
9. READ IT ALOUD. Would a reporter with the byline be happy with it? If it sounds like a form, a press release or a chatbot, start again from point 1.
- KEEP IT SOBER for deaths, missing people, police appeals, courts and inquests: clear and human, no scene-setting, no drama. Active court cases: bare facts only.
- BE HONEST: this rule is about how stories read. Never say or hint that a story was written by a person. The About page says how we use AI, and that stays.
- EXAMPLE. Form-filling: "A Harlow firefighter has spent a second Christmas helping people in Ukraine, driving there with more than 200 shoeboxes full of presents." Storytelling: "Last December, Harlow firefighter William Bee went to Ukraine with a load of presents packed in shoeboxes. This Christmas he went back, with his father Peter and more than 200 boxes." Same facts, same length, but now it is about somebody.
- "UPDATED" ON A STORY (owner, same message): the line under the headline reads "Braintree · Published 09:30 1 Jan · Updated 12:45 · 2 min read". It shows Updated only when the story has an "updated" time. So set "updated" to now EVERY time you add real new information, and NEVER for a typo, a new picture, a reworded headline or a move on the front page. Never change "time" on a story that is already live.

# OWNER RULE (Fri 18 Dec 2026, 22:13): "Constantly improve the site and your writing every time you post."
- READER CALL-OUT (owner, 27 Dec 2026): end every suitable new story with one short line asking readers to get in touch, e.g. "Were you there? Send your photos and memories to news@theseax.com." Plain address only, never a [link](mailto:...). Not on deaths, serious injury, police appeals, court, missing people, inquests, Lampard, asylum or held stories. Full rule at the top of ops/newsroom.md.
Every desk, every time it publishes:
1. Before publishing, reread your story once as a reader would: cut any sentence that repeats, make the first line say the news plainly, check the headline is the best one you can write.
2. After publishing, look at the live story page once: picture right, caption right, nothing cut off, links work. Fix anything wrong straight away.
3. If you learn something that would make the next story better (a phrase to avoid, a better structure, a picture rule, a site bug), add ONE short dated line to ops/style-lessons.md, and read that file before writing. Keep it short: merge lines that say the same thing.
Small, steady improvements; never a big rewrite of the site on your own.

# OWNER RULE (Fri 18 Dec 2026, 01:26): REUSE A PICTURE FROM AN EARLIER STORY WHEN IT ABSOLUTELY FITS. Owner: "If you have a pic from previous stories that will absolutely work for the current story (like Southchurch library) then you must use it".
- Before any story goes live with a generic, stock, topic or map picture, search data/portraits.json (names, ids, "match", addedBy notes) and img/people/ for a picture of the SAME subject: the same building, place, person, organisation or event (for example the Southchurch Library photo for every Southchurch Library story, a named councillor's photo for stories about them, a named hospital's photo for that hospital).
- If one exists, use it: add the new story's id to that entry's "ids" (and a "match" regex on the subject's name so later stories get it automatically), placed ABOVE any generic topic picture in the list so it wins.
- "Absolutely work" means the same subject, still accurate (not a person who has left a post, a building since demolished, or a photo of someone found when the story is about a missing appeal). If in doubt, do not reuse.
- Keep the original picture's caption and credit rules (Creative Commons in full, police and family credits, no caption on AI illustrations).

# OWNER CLARIFICATION (Fri 18 Dec 2026, 01:12): "pics which need explaining too such as when people in the pic and any credits needed... it's the illustrations from AI that don't need explanation". So: AI illustrations (the owner's or The Seax's) get NO caption and NO credit. Every other picture keeps a caption where it needs explaining (name the people in it, say what or where it shows) plus any credit the source requires (police, family, agency, Creative Commons in full).
# OWNER RULE (Fri 18 Dec 2026, 01:05): NEVER CAPTION A PICTURE "ILLUSTRATION". Owner: "Don't say illustration on any caption or indeed any pic credit - leave blank". For the owner's own pictures and any picture without a required credit, set "noCaption": true and leave "label" empty in data/portraits.json (no "Illustration", "Mock-up" or similar label, and no credit). Pictures whose licence requires a credit (Wikimedia Commons, Geograph, Flickr CC BY) keep that credit.
# OWNER RULE (Fri 18 Dec 2026, 01:12): "On Creative Commons pics you must do full credit." Every Creative Commons picture shows the author, where it came from (linked) and the licence (linked), e.g. "Photo: Glyn Baker, via Wikimedia Commons, CC BY-SA 2.0". In data/portraits.json give "creator", "source" (the file page URL), "provider", "license" and "licenseUrl"; tools/build.py then adds the full credit whatever caption setting the entry has.

# The Seax house style: write like a person, report like a newsroom

Owner's rule, 23 November 2026: "the writing sometimes feels a bit mechanical and not human ... style is so important
and I think we need to work hard at this ... go site wide and ensure all stories have good length and insight to them
using a wide range of sources."

This file is the house style for EVERY desk that writes words readers see: the newsroom, sport desk, Council Watch,
inbox desk, inquest desk, Essex Police Facebook desk, overnight desk, Essex Angle, the weekly pieces and the audio
bulletin script. Read it at the start of every run. Where an older rule elsewhere conflicts with this file on HOW TO
WRITE (sentence shape, attribution, dates, length, layering, quotes), this file wins. It never overrides the legal
rules (ops/newsroom.md 3b), the copyright and source rules (3g, tools/policy.py) or accuracy: every fact still comes
from a source read in the run.

The owner is a former BBC, ITV and Sky News journalist and reads the site. Write as the best reporter on a good
regional paper would: someone who has read everything, rung round, and now tells you what it means in clear, warm,
confident English.

## 0. OWNER RULE, 11 Dec 2026: EVERY STORY IS TRIPLE-CHECKED BEFORE IT GOES LIVE
"We need to do a lot of work on the story construction and also keeping it in plain English, easy to read etc.
Everything should be triple checked for good writing, legality, editorial concern, balance (where appropriate)."
This applies to every desk and every story, new or updated, breaking or not. Do all three passes, in order, on the
finished copy (headline, summary, points and body), fix what you find, then publish. Write "Triple-checked: writing,
legal and editorial, accuracy" at the end of the story's "researchNote". If a pass raises a doubt you cannot settle
from the sources, hold the story (or the doubtful line) and say why in your summary for the owner.

PASS 1: WRITING AND CONSTRUCTION. Build every news story the same way:
- Headline: what happened, plainly, in everyday words. One idea. No puns that hide the news.
- Opening paragraph: the news in one sentence of 30 words or fewer (tools/repeats.py refuses longer): who, what,
  where, and why a reader in Essex should care. No dates, titles or caveats piled in.
- Second paragraph: the most important detail or consequence (how many, how much, who is affected).
- Then: the key quote or the evidence; then context and background; then the other side or the response; then what
  happens next, and how readers can act (dates, numbers to call, how to object). Plain subheadings on longer stories.
- Plain English: words a 12-year-old would know. Sentences average 15 to 20 words (repeats.py flags over 22); one
  idea each. "Use", not "utilise"; "start", not "commence"; "before", not "prior to"; "to", not "in order to";
  "about", not "in relation to"; "while", not "whilst" (repeats.py flags officialese outside quotes). Explain every
  acronym and every bit of council, court or NHS jargon the first time ("a section 114 notice, which means the
  council admits it cannot balance its budget").
- Read it aloud, start to finish. Anything you stumble over, rewrite. Anything a reader would ask ("so what?", "when?",
  "how much?") must be answered in the copy.
PASS 2: LEGAL AND EDITORIAL. Check against ops/newsroom.md 3b every time:
- Contempt: is anyone arrested, charged or on trial? Report only what was said in open court or by police; no
  character, no previous convictions, no speculation on guilt; nothing that could prejudice a jury.
- Defamation: every allegation is attributed to whoever made it and is clearly an allegation; the person or body
  criticised has been asked for a response or their published response is included, or the story says it was sought.
- Anonymity and privacy: no victim of a sexual offence identified, even by jigsaw; children under 18 in criminal
  cases not named unless a court allows it; reporting restrictions obeyed; no private addresses or details beyond
  what a court or police release gives; no photos of private individuals without the owner's OK.
- Sensitive subjects: suicide and self-harm follow Samaritans' guidelines (no method, add the helpline); domestic
  abuse stories carry the helpline.
- Balance (where appropriate): politics, planning rows, disputes and campaigns give the other side's case or say it
  was asked; no taking sides, no loaded words ("slammed", "fury", "shocking"), no opinion in news copy.
- Editorial concern: is it fair, in good taste and in the public interest? Would the owner be happy to defend every
  line to the person named in it? If not, fix it or hold it.
PASS 3: ACCURACY. Check every name (spelling, title), age, number, date and weekday (work weekdays out, never
guess), place, quote (word for word from the source) and sum against the sources read this run. The headline,
summary, points and body must all say the same thing. Every link opens the right page. Where a fact rests on one
outlet's report, say so; never present a guess as fact.

## 1. The test
Read every story aloud before publishing, as if telling a neighbour over the fence. If any sentence sounds like a
press release, a council report, a database or a robot, rewrite it. If you would not say it, do not write it.

## 2. Length and depth: every story earns its place
- A main news story in "stories" is at least 150 words of body, and usually 250 to 450. Big stories (the lead,
  anything with weight 7 or more, explainers, running stories) run 400 to 800 words, broken up with plain
  subheadings ("## What happens next"). tools/repeats.py refuses a new or rewritten story under 150 words.
- The only short stories are the copyright exceptions: link-only and summary-only items, and a genuine single-source
  exclusive by another outlet, which must carry a "researchNote" saying what was searched. Never pad: if you cannot
  find enough to say, the answer is more research, not more words.
- Official, community and court-list items (ids o-, c-, ct-) and sport match reports follow their desk's rules, but
  the writing rules below apply to them too.

## 3. Insight: answer the reader's questions
Every main story answers, in a natural order, the questions a reader would ask:
1. What has happened, where, and when (the news, told straight).
2. Why it matters to people in Essex: who is affected, what changes for them, what it costs.
3. The background: how we got here, what happened before, earlier Seax stories (linked).
4. The other side and the people involved: what each named party says, including any response.
5. What happens next: dates, decisions, deadlines, how to have your say or get help.
Use plain subheadings for longer stories so a phone reader can find their question. Explain any process the
reader may not know (a Local Plan, a compulsory purchase order, a holding direction, an inquest) in one or two
everyday sentences before relying on it.

## 4. Sources: wide, named, read
- Build every main story from at least THREE sources where they exist, and never fewer than two for anything
  contested: the primary record (council papers, decision notices, the police or NHS release, the court list,
  Companies House, the planning application, the consultation itself), the organisation or people involved (their
  own statement or website), and other reporting. National and trade outlets, radio newsrooms and independent
  local sites all count. Put every source you used in "also" with its name and link.
- Prefer the primary source to someone else's account of it: read the letter, the report, the agenda.
- A story that reached us from another outlet is a tip: research it and make it our own (ops/newsroom.md 3g ii,
  MAKE IT OUR OWN), crediting them once, plainly.
- Say what you could not confirm rather than guessing ("The council has not said how long the consultation will
  run").

## 5. Sentences
- One idea per sentence. Average 15 to 20 words, vary the length, and never more than 35 (tools/repeats.py refuses
  longer ones). A short sentence after two longer ones gives the reader a beat.
- Subject and verb first. Active voice. Everyday words (see ops/newsroom.md 3a viii for the list).
- Do not pack every title, date and place into one sentence. Spread the detail over the story, in the order a
  reader needs it.
- Vary how paragraphs open. Not every paragraph starts with "The" (repeats.py flags a story where more than half do).
- No stock phrases (the banned list in ops/newsroom.md 3a vi), no closing moral, no "residents are being urged".

## 6. Attribution: credit once, then let it flow
- Credit each source once, naturally, where its information first appears, usually at the START of a sentence or
  paragraph ("BBC News reported that...", "Council papers show...", "According to Companies House..."). Then report
  on. Do not tag ", X reports" or ", X said" onto the end of sentence after sentence (repeats.py flags a story with
  more than two such tails).
- Once an outlet has been credited, name the people who did or said the thing ("the airport said", "Mr Pennycook
  told the council") rather than the outlet again.
- Claims stay attributed: anything contested, any allegation, any forecast is somebody's, and the reader must know
  whose. Facts from an official record can be stated as facts with the record linked.

## 7. Dates and times
- Give the key date in full once, in the first paragraph or where the event first appears ("on Monday 23 November").
  This keeps every story clear on its own page and in AI search (ops/newsroom.md 3a v).
- After that, use plain words: "that evening", "on Wednesday", "the next morning", "a week later", "in September".
  More than three full weekday-and-date stamps in one body is refused.
- Still never "today", "yesterday" or "tonight" in story copy (pages outlive the day), and no year for this year.

## 7a. Council names: capital letters (owner, 25 Nov 2026)
Name a council in full with capitals on first mention, as it calls itself: "Southend City Council" (formally Southend-on-Sea City Council), "Chelmsford City Council", "Basildon Council", "Essex County Council" and so on. Never write "Southend council" or "Southend city council". After that, "the council" in lower case is fine. A council's tax is still "council tax", lower case ("Southend's council tax").

## 8. Layers, not echoes
The page reads: headline, picture, bold summary, body. Each should add something, but the first paragraph may tell
the news in fuller, natural words; it does not have to dodge the summary. Only a near copy of the summary is
refused. Never say the same fact twice in the body.

## 8a. The bold paragraph: short and easy to read
Owner, 24 Nov 2026, on "An unauthorised parking business for Stansted Airport passengers at New Farm, Elsenham, must
shut and restore the land after a planning inspector upheld Uttlesford District Council's enforcement notice": "This
is too long! ... we must make it clear and easy to read."
- At most 25 words, in one or two short sentences. No sentence over 18 words.
- One idea a sentence. Say what it means for people, in everyday words, not the legal or official process.
- Do not stack names and titles: at most one place and one organisation. Full official names, legal terms ("enforcement
  notice", "upheld", "planning inspector") and site names go in the body.
- Read it aloud: if you need a breath, cut it.
- Before: the sentence above (29 words). After: "The unauthorised Stansted parking site at New Farm has lost its
  fight with the council. The land must now be cleared." (21 words)
tools/publish.py prints "SUMMARY TOO LONG" with the ids of new or rewritten stories that break the word limits;
fix them in the same run. Each run, also shorten up to 10 older summaries that break it.

## 9. People and quotes
- Real people make stories human. In our own reporting (owner stories, Council Watch, data stories, anything we
  witnessed or asked about), include the voices of the people affected where we have them: a resident, a trader, a
  parent, a commuter. Never invent or composite a quote, never put words in anyone's mouth.
- Quotes from official statements, council meetings, court and public releases may be used where they add
  something: up to three short ones, each attributed. Pick the line that shows feeling or decides the matter, not
  the line that restates the facts.
- Quotes lifted from another news outlet's copy stay at one, under 15 words (copyright, ops/newsroom.md 3g vi).

## 10. Tone
Warm, clear, confident, never chatty or cute. Sober for deaths, crime, inquests and anything involving children.
Lighter only when the story is light. Talk to the reader where it helps ("You can have your say until..."). No
hype, no clickbait, no tabloid words.

## 11. Before and after
Before: "The first drop-in is at Unit 10 in the Baytree Centre, Brentwood, from 10am to noon on Wednesday 25
November, the day the international 16 Days of Activism Against Gender-Based Violence campaign begins."
After: "Brentwood shops and cafés are being asked to sign up as safe places for women. The first of three drop-ins is
at the Baytree Centre on Wednesday 25 November, from 10am to noon."

Before: "There is no CV or interview: entrants post a video ... and applications opened on Friday 20 November,
Breaking Travel News reports."
After: "There is no CV and no interview. Entrants post a short video on Instagram or TikTok saying why they deserve
the job."

## 12. Every run: raise the whole site to this standard
tools/publish.py lists older stories that fail these checks ("older stories with repeats"), with the reason. Every
newsroom run rewrites at least 8 of them, lead and "front" first, then highest weight and newest: research the short
ones properly (sources, context, what next) and rewrite the rest in this style using only facts from sources read.
Keep each story's id. Record "style: <ids rewritten>" in the log notes. Other desks do the same for their own items
whenever they touch them.

- Plain English ages in headlines (owner, 2 Dec 2026): write "missing 13 year old Maldon boy", not newspaper shorthand like "Maldon boy, 13". Same for all headlines: say it the way people speak, no tabloid compression.

- Pictures (owner, 2 Dec 2026: "you already have a pic of Leisure World from a previous story - always use pics that are relevant"): before publishing any story, search data/portraits.json and earlier stories on the same subject (venue, person, organisation) for a picture we already hold, and reuse it, adding the new story id or a "match" rule. Only fall back to maps or generic art when nothing relevant exists.
