# The morning shelf: strong stories ready for 05:30

OWNER LEAD FOR SAT 2 JAN 2027, 05:30 (owner, 1 Jan, 21:43: "Lead with this for 0530"): essex-police-facial-recognition-130-arrests-2026-pause-bias-january-2027 is on the shelf as the lead. Do not change the lead, drop it or edit it. Other stories may be added under it.

NEW YEAR HONOURS 2027 (owner, 29 Dec 2026, strict): the Cabinet Office list reaches the inbox on Wed 30 Dec under embargo until 22:30 that night. No desk opens its attachments, publishes, posts, queues, shelves or commits anything from it, at any time, and no desk writes its own honours story on 30 Dec. The owner's own task handles the story. This repository is public.


OWNER, Mon 28 Dec 2026, 17:55: "Is our planning desk doing enough to generate stories for the 0530?" It was not. 17:57: "Ok" to this plan. Done by the 18:35 and 21:35 newsroom runs. No em dashes.

## 1. What to shelve
- TWO OR THREE stories a night that will still be news at breakfast. Planning first: applications, committee papers, appeal decisions, land sales, Local Plans. Then council money and decisions, data stories, health, transport, business, and "what happens today" pieces from the diary.
- One of them should be good enough to LEAD: it affects a lot of people, or is something no other outlet has.
- Where to look: ops/newsroom-timed.md 2h and 2k-PLAN, Council Watch (data/councilwatch and the edition's "councilwatch" list), the diary (python3 tools/diary.py due), the data desk digest, tools/fastqueue.py, and official releases that came in too late to do well today.
- Not suitable: breaking news, police appeals, warnings and closures (publish those at once); anything under the HOLD list in ops/fastdesk.md section 5; anything embargoed. THIS REPOSITORY IS PUBLIC, so the shelf can be read before 05:30: use published sources only.
- If nothing is good enough, shelve fewer. Never pad.

## 2. How
- 18:35 run: choose, research and shelve the first one or two. 21:35 run: finish the shelf, check each story again for overnight changes, pick the lead.
- Write each story in full to ops/style.md: 250 to 450 words, at least two sources in "also", "researched": true, the triple-checked line in researchNote, a proper picture where there is one. Give days and dates, never "yesterday", "tonight" or "tomorrow": it is read the next morning.
- `python3 tools/shelf.py add FILE` tests each story against every publish check and refuses a weak one. Fix the story, never the check. `list`, `drop ID` and `lead ID` manage the shelf. Then commit data/shelf and any picture files, pull --rebase and push.
- Do not publish a shelved story yourself. The dispatcher does it at 05:30 UK time (jobs "morning-shelf-winter" and "morning-shelf-summer" in data/schedule.json) and sets the lead until 09:00. An owner lead that is still in force always stays.
- 06:15 run: check the shelf went live. If not, run `python3 tools/shelf.py publish`.

## 3. The email (21:35 run, by about 21:50)
- One email to news@theseax.com only, subject "05:30 stories for <weekday>: <lead headline>". For each: headline, two lines on what it says, the source link, and which is the suggested lead and why. Say if there are fewer than two and why. End with: "These go live at 5.30am as they are. To change anything, message Claude in The Seax chat." Sign it "The Seax". Then label it INBOX and UNREAD.
- Load the tools with ToolSearch "select:mcp__Gmail__send_message,mcp__Gmail__update_message_labels". Send it once a night, even if the shelf is empty.
