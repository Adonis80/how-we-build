# Long sessions

Scope: every product repository. Open when: a session is about to be started, a session's context fills early, or the Chairman asks how long sessions work.

The rule is `HOW-WE-BUILD.md`, *Make one session last* (his order, 30 December 2026: hours of work in one session, 400,000 tokens at most). This page holds only the evidence: the session that proved it, the words that start one, what fills a session, and a line for each long one since. What puts the rule to work without anyone remembering it is `size-hook/`. His words that day: *"in the past we have developed this method only for future sessions to forget and overload their own context."*

## The session that worked

One CTO session on Hemz OS, 30 and 31 December 2026, measured from its own log. It was open for over 16 hours, about eight and a half of them working, and was still going when this was written. In that time 68 previews went up across ten products.

**How it started small.** Its first message was 1,500 characters: who it is, his words, the goals in order, and which three pages to read. The start page is held under 6,000 characters by a script. Each product's own `START.md` replaced a long reading list. Its first push came ten minutes in.

**How it lasted.** Its memory was shortened nine times, each time at about 304,000 tokens, and it carried on in the same chat with the goal, his words and the next step. The summary was 15,000 to 27,000; with the platform's tools and the pages loaded again it really held 87,000 to 104,000, so each round had about 215,000 to work in. What it lost each time was file contents, which it could open again.

**Who did what.** The names are what ran, not a rule: the registry names each seat's model.

| Seat | Model and effort | How many | Starts at | Used for |
|---|---|---|---|---|
| CTO, the lead | Opus 5.6, high | 1 | 76,000 | Rounds, briefs, prices, joins, publishing, talking to him |
| Builder sessions | Opus 5.6, medium | 7, one after another | not measured | One product each, archived when its brief was met |
| `general-purpose` helper | Opus 5.6 | 12 | 54,000 | A whole engine, a whole set of screens, deep research |
| `maker` | Sonnet 5.6 | 2 | 9,000 | One bounded piece |
| `walker` | Sonnet 5.6 | 3 | 9,000 | Using the page and reporting faults |
| `scout` | Haiku 5.5 | 1 | 8,000 | Surveying code |
| `web-fetch` | Haiku 5.5 | 2 | 5,000 | Reading web pages |

The general helpers read up to 300,000 tokens each. None of it reached the lead, which saw only their short answers. About eight ran at once at the busiest time.

**Did it batch before checking?** Yes, from the afternoon on. His messages were gathered into rounds, each built whole, opened once and published, with walks and long tests after, though several ran while he was still looking at the preview, earlier than his order asks. The one piece done the old way, two walks and two rounds of fixes before he could see it, took about 70 minutes to reach him. A round of eight features done the new way took about 45 from brief to preview.

**Where the next one slipped** (2 January 2027, the first builder on the one branch, from its own log). It built photos in about three minutes and a promised day, most of it written before, in about five, and pushed them nine and fifteen minutes later: tests of every product, then two made-up phones, then each fault they showed. The rule against it was in its start words. What outweighed it: the list's "Done when" asked for proof of the hardest case, the platform itself reminds a session to run the tests it normally would, and nothing but words stood in the way. So the list now says what is used once and what the batch asks, and the hook holds the order.

**What it cost, and the answer to each.**
- It still held about 150,000 tokens after its first 14 steps, because it read past what its first job needed. The five pages in `HOW-WE-BUILD.md`, *Start*, are the answer.
- Finished work was forgotten and built again, because nothing listed what existed. Keep one list of what is built, search it first, and change its line in the same push (Hemz OS's `BUILT.md` and its hook).
- Checks left for last pile up. Run them as one batch, by helpers, as soon as the screens are live.
- A helper on the lead's model was used where `maker` or `scout` would have done. Choose by name first.
- Two or three large outputs in a row shortened its memory three times in half an hour. Send output to a file and read the lines needed.

**His words on how we build**, 2 January 2027: *"we have an understanding that we only build from one branch. Unless we have specific and justified use case for additional branches with explanations why they won't slow us down"*; *"we are to do full feature specifications and then we one-shot the next build? We do not rebuild for every small change."*; *"It should take us a few minutes max to build."*; *"I would like the option to be able to build up to 4 products in parallel. But they all don't step on each other or slow each other down."*.

## The words that start one

Under 1,500 characters. The rest is on the start page, never in the message.

The goals follow the loop: the preview first, whatever is being built, sign-in and money included. A review, an attack or a full check is never a goal placed before the preview: it runs while he looks. On 31 December 2026 a sign-in builder was told to build the rules, have them attacked, and only then draw the screens. The rules took about three minutes; the attack and its mends took about 18 more, with nothing for him to tap.

```text
You are the <role> for <product>, taking over from <session>.
Read, whole: HOW-WE-BUILD.md, AGENTS.md, your start page <address>, and the page of the feature on the product's list. Nothing else yet. The one branch: <branch>. Your folders: <folders>; write in no other.
His words today: "<exact words>"
Goals, in order: 1. … 2. … 3. …
The preview comes before any review. Search what is already built before each. One feature at a time: its page filled whole, built in one shot across every screen it touches, opened once, pushed once, told to him the same minute. Checks and walks come after, in the background; one batch of mends, then the next feature.
Decide and tell him. His alone: spending, sign-in, customer data, anything that cannot be undone.
```

**Why builders were slow, timed on 2 January 2027** (the last 5 to 23 minutes of three sessions). Not the size of their memory: with 187,000 to 303,000 tokens held, about a fifth of the time was the model. The rest was waiting on their own commands. Billing: 21 of 23 minutes, two runs of seven minutes each before one push, planted faults among them, minutes after being told not to. Two gaps in the rule let it happen: it gave no limit in minutes, and publishing once a day left hours to fill with checks. *The loop* closes both.

**Why one app stopped delivering, counted the same day.** The new Hemz app lay on 31 branches, each with its own copy of the shared parts, worked by four sessions. While each product stood alone, on 31 December, one change reached seven products in the same minute. Once they shared orders, people and money, every feature crossed branches: the switch for who takes orders needed six of them and 75 minutes from plan to preview. Two sessions built the same backup. Two pages were running old copies of a neighbour's code. 224 pushes put nothing new in the real shop. Writing was never the slow part: a whole feature is three to five minutes of it. The lead had made it worse, with more readings and tests before a push, and then with many small rounds in place of one shot. Laid together in one tree, all 15 products built in 13 seconds and came out the same as the published site, but for those two pages.

## What fills a session

Measured in one Hemz OS session, 30 December 2026: about 77,000 tokens before the first word, about 215,000 from its own first 12 steps of reading, then about 3,000 a step. Much of the reading was pictures opened as text and one list of 100 sessions. Another builder spent 312,000 on its reading list before writing a line. So the saving is in what the lead reads, above all at the start.

**Before the first word**, measured on 31 December 2026, each in a fresh cloud session told only to say "ready":

| What was left out | It held |
|---|---|
| nothing | 81,494 |
| long skill descriptions (`skillListingMaxDescChars` 160) | 76,792 |
| every connector and the artifact tools | 72,711 |
| all of those, the platform's own tools for sessions, environments and saved tasks, and every skill | 33,657 |
| in Hemz OS, only what no session there uses | 47,993 |

Most of it is tools nobody calls, and it comes back after every shortening. A repository leaves them out in its `.claude/settings.json`: whole tool or server names under `permissions.deny`, `disableBundledSkills`, and a short `skillListingMaxDescChars`. List what the repository's sessions really use first, and keep it: Hemz OS keeps its database tools, a lead's session tools, keys and the Mac. A test lead there did all its start reading and answered on the method, holding 72,273. It works where the session holds that one repository. The kit leaves this alone, since on every machine it would also take tools from chats that are not building.

## A brief's reading list

Name the few files the work opens, each with its size, and the lines needed where a file is long. Everything else goes to `scout`. A picture is looked at by `walker`, or opened as an image, never as text.

## Is it working?

Seen on 31 December 2026, each in a fresh session in a repository with no settings of its own:

- Without the kit, no helpers, and asked about the defaults it could not say what they were. With it, the window, the helpers, the cap and the trimmer, in all three cloud environments.
- After two shortenings on another subject, all thirteen defaults named, and *"No, I shouldn't hand over"*.
- Filled past the limit, it was told to write things down, shortened its own memory and carried on.
- A session holding two repositories starts above both, and is told that the repositories' own hooks do not run there. The kit is on the machine, so it works there too.
- The platform keeps a set-up machine for about two days and skips the setup script. A start from an old one brings the kit up to date by itself. Since 1 January 2027 so does one saved before the kit kept its own list (`juku-kit.json`).

**Not yet seen:** a session at work over more than two calendar days.

## The log of long sessions

One line each, written by the session or the one that archives it. *Held after* is what the session really held just after a shortening.

| Session | Open | Working | Shortened | Held after | What it forgot | Why it ended |
|---|---|---|---|---|---|---|
| CTO, Hemz OS | 30 Dec 15:01, 18 h 20 m | 8.5 h by its 16th hour | about 12 times | 87,000 to 104,000 | what was already built, so some was built again | he asked for a clean hand-over |
| Advisor | 30 Dec 16:34, 23 h 54 m and going | 4.9 h | 8 times | not measured | not measured | still open when counted |
| CTO, Hemz OS, the next | 31 Dec 09:20, 7 h 5 m and going | not measured | about 8 times | not measured | not measured | still open when counted |
| CTO, the build method | 31 Dec 17:21, going | since it opened | three times so far, 17:44, 20:02 and about 21:50 | 93,794, then 134,647 | nothing found missing yet | still open when counted |

Before 14:38 on 30 December sessions were told to leave at a line. Three did, at 362,000, 412,000 and 490,000 of 1,000,000, none with its memory shortened once. They were not full; they were told to go.
