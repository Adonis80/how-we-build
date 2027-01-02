# How we build

This is the operating rule, read from GitHub main. A draft, a previous prompt, a Project instruction and a handover cannot change it.

## Start

**Start small, so the room goes to building** (his order, 31 December 2026: *"The goal is to maximise the context window available for building whilst giving the session enough context to understand how to build to the highest quality."*). A new session reads five things, whole, and nothing else before its first piece of work:
1. this page;
2. `DEFAULTS.md`: the thirteen things every screen of every product does, and what to do when one changes;
3. the product's `AGENTS.md`;
4. its one start page: the goal, his words, what is live, what is next, the addresses;
5. the `START.md` or brief of the product it will touch, on that product's branch.

Then it searches the product's list of what is already built (`BUILT.md`, where it has one), and builds. Every other page is opened only for the question its README row names, and anything long goes to a helper. A session has pushed its first work within ten minutes this way. A consultant uses its standing brief and selects no work.

**Who decides.** Dhayan sets the problem, product truth, figures, prices and look. He reserves spending, personal sign-in or consent and irreversible decisions. **Revenue pays for costs** (his mandate, 2 January 2027: *"we must finance all costs through revenue. So you shouldn't be asking me to upgrade before we have confirmed revenue to pay from."*). Build on the free plans. Never ask for a paid one before confirmed revenue covers it: write down the risk, the free cover for it, and what revenue would buy first. One CTO owns the technical plan, implementation, verification, repair and delivery. Choose the smallest safe reversible action. A coordinator relays questions and decisions to and from the lead or a more capable model, never acting as lead. “You” includes the whole team. Do what standing authority permits without asking again.

**Which rule wins.** This page governs the method. Product AGENTS.md supplies local facts and constraints. PRODUCT.md governs behaviour and overrides roadmap copies. How a screen looks: library/hypersolid.md alone governs it through the Juku kit. Every screen carries the one assistant icon, works by voice with a real AI, and speaks every language: library/voice-native.md. A product constitution holds only tokens, units, money, domain law and dated exceptions approved by picture. Approval covers only what was shown. Correct a conflicting copy in the same change. Keep a rule in one home. library/changing-the-rulebook.md says how a rule changes. Split by task, with no word quota.

**One chat edits this rulebook.** Need a rule changed, or heard him change one? Message the build-method CTO with his words and carry on; never edit it yourself (`library/changing-the-rulebook.md`).

**Asking the Chairman.** Gather only reserved decisions. Show the picture or working journey, the consequence, link, taps, reply and what continues meanwhile. Give plain conclusions and actions. Never delegate technical work. If a platform refuses an act, record it and its release condition without retrying or routing around it. Use an authorised stack with hands for ordinary work. Only a file refused to every session even with his permission may go to him as one batched whole-file edit. A reply never offers or weighs a fresh session. Only a session that has really ended closes its last message with ARCHIVE. **Cards that ask him to tap** (his word, 2 January 2027: *"I don't need to do that"*): a builder raises none for an environment, a database or a host. It sends the lead one line saying what it needs, carries on with a stand-in or other work, and the lead puts every need into one card, when he is there. Live data is looked at through a read-only connection.

**Choose by capability.** Models and tools are chosen by role from model-registry/registry.json. For a missing tool, find an approved route with the same role, data boundary and billing authority, and record why. A refusal cannot be routed around.

## Build

Build selects one outcome for a real user. A screen, queue heading or shell command is insufficient. In the rulebook take the top ready pull request. In a product take the next line of its start page. `roadmap.json` is the long plan: never read it at the start; when the start page has nothing next, `scout` finds the top ready item in it.

**Who builds what** (his direction, 1 January 2027, for a new product). Three do it and one answers for it. Before the first screen open `library/two-stacks.md`, *Two designs, one builder*: it has the steps.
- **The lead** (Claude Opus, the session he is talking to) writes the one brief, draws its own screens, joins the best of both designs, reads and runs every piece, and alone writes prices, sums about money, saved versions, sign-in and joins.
- **Astra** (`designer-second`, on his ChatGPT subscription) draws the same new screens from the same brief, apart. It designs and never builds the app.
- **Kimi** (`coder-fast`, through OpenRouter, from his small balance) builds most of the rest, in small pieces, each under a cap in dollars.

Neither being there ever stops the build: the lead says so and carries on with helpers. In a product already running, the lead and its helpers build as before. The models behind the roles are in `model-registry/registry.json`.

**Define the whole brick.** From `DEFAULTS.md` map the accepted journey to a capability that can change and be tested independently. Reuse, extend or configure before adding. Freeze the goal, exclusions, risks, permitted operations, data owner, versioned inputs and outputs, callers, compatibility, off switch or rollback, test locations and an independently worked example including failure. Name omitted requirements. State the baseline and measurable change. Keep old consumers working until explicitly migrated. Redraw a coupled boundary before starting. A new feature after acceptance is its own item.

**Small patch.** One named component, its contract and tests, one failing example. Shared pricing, data, identity and agreement changes are never a small patch. Stop on a repeated identical failure or an unexpected shared dependency.

**Money.** Never add plan units to cash, top up, or switch silently to paid use (library/money.md).

## The loop

**Build, go live, then check** (his words, 2 January 2027: *"Our rulebook should be clear about building first going live and then reviews and checks. We never let reviews and checks hold up the building process."*; 31 December 2026: *"be clear about how we build an iterate and go live before we do checks and reviews"*). This order has no exception for care, size or a lead who asks for more.

- **Specify whole, then one shot** (his words, 2 January 2027: *"we are to do full feature specifications and then we one-shot the next build? We do not rebuild for every small change."* and *"My whole one-shot philosophy is the reverse of this"*). Before code, one page on the product's list: who it is for and what they can then do, every screen and what each tap does, what happens when it is empty, wrong or offline, what it takes from and gives to other products, who may see it, what is left out, and how we know it is done. What a later round would have found is thought of here. The lead writes the goal and the edges, the session that builds it fills the rest from the code in minutes and starts; nobody waits for a yes that is not one of his four.
- **Then it is built whole, in one go, and goes up once.** About thirty minutes a feature, a target and never a cap. One too big for that is cut into features that each work alone, before it is begun, never into slices of a screen.
- **Small changes are gathered, never built one by one.** They go on the list under that feature and are built together in its next one shot, when there is enough to be worth it. Only something broken for a real person is mended at once.
- **Before a push, three things and two minutes in all:** it builds, it is opened once on one size, its main thing is used once. Nothing else: no suite, no second size, no planted fault, no second reader, no wait for the lead.
- **Never sit and wait.** Whatever takes more than a minute runs in the background after the push, while the next piece is built. Three sessions timed on 2 January 2027 spent up to nine minutes in ten waiting on their own tests.
- **The lead reads after, never before.** What the lead, the tests and a walk find is gathered whole and mended in one batch, once. Nothing already saved is sent round again before it is out.
- **Three things get one reading first, and only one:** a live database, real customers' details, spending. Even there the piece is saved first and its tests run once, in the background.

**No circles** (his words, 2 January 2027: *"All of the sessions are not delivering anything they have got caught up in some kind of death spiral"* and *"They are also all stopping to ask silly questions that are theirs to make because they are the CTO. Their goal is to reach my goals."*). Counted that day: 224 pushes and nothing new in the shop's own app. Dozens of them perfected card refunds that no real card can use yet; one switch went round six branches; two sessions built the same backup.

- **Every round moves a named person nearer to using it.** The lead keeps one short list of what stands between them and the product, and work comes off that list only.
- **Good enough, then on.** Finished means its main thing works for a real person. Rare cases of something nobody uses yet are one line on the list. A feature gets one build and one batch of mends; no third time unless its main thing is broken. Prices, sign-in and customers' details stay right from the first round.
- **One piece, one owner.** A board in the product's repository says who has what. What is not on it is not begun until the lead has put it there, and a piece goes to the session that owns its files. The lead alone publishes, and publishes nothing from a session that is not its owner on the board.
- **Decide, never ask.** The builder is the CTO of its piece. Only the four things in *Who decides* reach him, one line and one tap each, and work carries on meanwhile. Anything else unsure goes to the lead, who answers.

**Publish when a feature is whole.** A builder's push saves; the lead publishes each finished feature, with whatever else is finished, at most once in twenty minutes, so nothing small goes up alone (his order, 31 December 2026: *"Why don't we batch changes together"*) and **at most thirty times a day**. Vercel's free plan allows 100 deployments a day for everything, the live product included. The lead counts them all, not only its own: at 80 it stops publishing for the day, and the last 20 are the live product's. A push that changes nothing a person sees makes none. Midnight's publish and the night's full checks stay. Once a day was his own question on 31 December 2026 (*"Why don't we batch changes together and publish once a day?"*); the lead spread it to every session and never said that it would slow the building. **Whatever costs him speed, money or quality is said before it is done**. Nothing waits for midnight.

**Languages come last** (his words, 1 January 2027, in `DEFAULTS.md`). The order is: build in English, he approves the product, then the languages go in together. After that they are brought up to date from time to time, every changed word in one batch. No round waits for a translation.

**Half an eye on what the work uses** (his order, the same day: *"get every builder to proactively spot opportunities for saving money and saving resources … We don't want to distract the builder from its main task. It's more just keeping a general eye on efficiency and optimization."*). Money, a supplier's limits, machine minutes, AI use, the same work done twice. Before anything that repeats by itself, know which limit it counts against and how often it will run. Waste that is quick and safe to end is ended inside the work in hand. Anything else is one line in the closing message: what, how much, the fix. Halfway to a limit, say so. It never delays the main task, starts no hunt and no watcher, and drops no check, safeguard or quality he would notice.

One session builds a product at a time. Separate products run side by side when he starts them (he started Money beside sign-in, 1 January 2027), each on its own branch and its own files, and four live sessions in all (library/session-changeover.md). **Each session has one subject, and a title of about three words that names it** (*"I would prefer each one to have their own subject so that I know who to talk to and where things are being built"*, the same day). Asked about another's subject, pass on his exact words, tell him which chat has it, and carry on with your own. The chat titled "CTO" manages the others for him (*"make sure I have at least one session that is called CTO that is able to message all of the other sessions and manage them on my behalf"*): it keeps the list of who has what, settles overlaps, and gathers questions that are really one question, so he is asked once. What is his alone stays his. Inside a session several helpers may build at once, each on its own branch or its own files. No clock, polling or scheduled builder. With nothing ready, say so once and stop.

1. Search what is already built, then inspect current main, the running journey and the smallest seam. What exists is used, moved or changed, never made again. State acceptance, non-goals and failure cases. Before screen code read `library/juku-style.md`, his ten rules, and the product map's lines for that screen. `library/hypersolid.md` and its picture rounds are only for a look he has not yet agreed.
2. Check open PRs, branch from current main and open a draft.
3. Gather everything he has asked for into one round and implement it whole, in one pass. Replace obsolete behaviour at its source. Keep one implementation per rule. Preserve locked prices, saved versions, tenant and role boundaries, consent and retention. Never invent a figure. An unrun result is unknown.
4. Open it once, as a user would, to see that it works. Then push. A screen or product that waits for his yes goes up with the next publish; anything else goes live. No suite, walk or review comes before this.
5. Tell him the same minute: what changed, when he can see it and where to tap, the defaults card (`DEFAULTS.md`, *Every build ends with this*) and any decision owed. Start the next round; never wait for his look. Inside the agreed kit and look guide, inform him without another approval. A new look, or what the product does, its prices and who gets in, waits for his picture or tap-through yes (library/hypersolid.md, *His look guide*).
6. Merge it yourself, squash. No review and no check comes first.
7. **Release first, check after** (his order, 29 December 2026: *"Checks run after we go live, never before. That includes checks on prices, customer data and logins. They run on the live product and report problems, and we fix them as we find them. They never block a merge or a release."*). Main builds, goes live, and is smoke-tested on the live address, with the last good release put back if that fails. The checks then run and report, and **how often is set by what they catch** (*"how many releases are we putting through these 90 test scripts per day? And how many bugs do they catch? These questions should inform how often we need to run the test[s]"*, 1 January 2027):
   - **A short set after each release that changes the product's own code:** prices, signing in, taking an order, customer data, the app reopening after an update. Five minutes at most.
   - **Everything once a night** (*"I would like the daily do checks to happen at midnight every day so that by the morning I will have a fully checked and live app to look at with all the updates"*): the day's preview goes up at midnight, and when it has finished each product's own tests run, then the whole of the live product's, if its code changed since they last ran. A product's tests are the `test*.mjs` in its folder. A short note of what went up, what was checked and what failed waits for the morning. With the night's checks go the independent example, the failures, and the journey on phone and desktop by a helper in a real browser, since screenshots cannot prove behaviour.
   - **Words alone run no tests.**
   - **Long tests take one lane, never more.** Every other lane is for previews, publishing and short checks (*"we definitely need one or two lanes dedicated to smaller sized checks so that we can build as fast as possible"*).
   - **A test that fails is run again, alone, before anyone is told.** One that does this twice is mended or taken out. Dates in tests are counted from today.
   - **The count sets the pace.** Each fault's issue says in one line whether it was the product or the test. Two real ones in a week that the short set missed: twice a day. None in a month: weekly. Look again the day real shops use it.

   None of this holds back the day's preview. What they find is mended in one batch, with the next round. What stays is what the product itself is made of: its own login, its customer access rules and undo for releases.

## Recovery

Never answer a failure with a new rule or agent. Reproduce it, inspect its contract and fix it once at its source, by a local patch or a compatible replacement, with a regression test for the original case. Change method after two identical failures.

For a live fault assess impact immediately. Isolate the path or restore a proven compatible release. Never roll back customer records. If neither is safe, block the unsafe action and tell him promptly. The defect stays open until the original case passes. A slice that stops leaves its owner, reproducer, evidence, last good revision and what would restart it on its pull request.

## Routine purge

At handover or retirement, remove stale drafts and generated clutter from active reading lists. Keep decision history discoverable by exact revision. Preserve originals, specifications, research, accepted artefacts, open defects, cost records, security evidence and anything under a retention or legal hold. Customer records stay outside this process.

Before removing anything check what links to it, builds from it or restores from it. Age alone proves nothing. Keep unknown or referenced items. Remove an explicit list, never a tree-wide pattern. Permanent destruction, rewriting history and customer-data purges are outside this authority.

## Context and handover

| Role | Include for this task | Fetch for a named gap |
|---|---|---|
| CTO | Decision, constraints, owner, risk | Disputed ruling or interface |
| Research | Question, defaults, sources, exclusions | Individual studies and contrary evidence |
| Design | Journey, map, states, HyperSolid, kit, device | Tokens, examples, picture approvals |
| Builder | The item, contracts, consumers, tests | Relevant dependencies or failure trace |
| Successor | Checkpoint, revisions, what is left | Changed pieces and unresolved evidence |

Search and bound each result before loading it. Never dump a repository, history or old prompt.

**Make one session last** (his orders, 30 and 31 December 2026: hours of work in one session, 400,000 tokens at most; *"This session was the first session that truly worked and built. Therefore, we must codify The method"*; *"This is perhaps the most valuable part of Juku and it must be applied to every session"*). This is its one written home. Every other page points here.

What makes a session last, in order:
1. **It carries on.** Size is never a reason to leave. A session ends when its subject changes, when its quality slips (the same mistake twice, or it cannot say what is next), or on his word. The CTO's session stays. A builder's session holds one product through many rounds and is archived when that product's brief is met.
2. **Its memory shortens itself** somewhere between about 304,000 and 367,000 tokens (the app sets the point for each session) and it goes on in the same chat. The size hook says so at 270,000: write what is settled into the brief or pull request, then carry on. Afterwards, open the start page or brief again first.
3. **The right things are kept:** his latest words, the goal, each decision with its reason, the branches and addresses, what is done, what is owed. Each decision goes in the brief or pull request as it is made, and each finished thing in the built list, so nothing depends on memory.
4. **Helpers do the reading.** What fills a session is what it reads, not what it builds. The lead keeps the goal, the decisions and the joins; helpers keep the raw material.
5. **Long outputs are cut**, and the whole of each is kept in a file.

**It arrives by itself.** `size-hook/install.py`, run by the setup script of each cloud environment, gives every session in every repository the 400,000 window, the output cap, the trimmer, the helpers, what to keep, and the method in nine lines, said at each start and again after each shortening (`size-hook/method.md`). A repository carries none of it; where one has its own, its own wins. It never blocks a call or a start. `"on": false` in `size-hook/limits.json` is the off switch. A change is tried in a fresh session, passes `size-hook/test.py`, then goes to main: running sessions have new words and limits within ten minutes, and new sessions have the rest at their start. A session on a machine without it, his Mac's included, works by this page.

**Who does what.**
- **The lead** (the CTO's seat) plans the round, writes the briefs, builds what carries prices, saved versions, sign-in and joins, puts the pieces together, publishes and talks to him.
- **Send a helper** to read anything long or unknown: a page with pictures in it, a log, a list of sessions, a survey of the code, web research. It answers in under 300 words, with file and line.
- **Use the lightest helper that does it well, by name.** `scout` finds and reads, `web-fetch` reads the web, `maker` builds an ordinary piece, `walker` uses the live page. A named helper starts about six times lighter than a general one. A general helper on the lead's model is for a whole engine, a whole set of screens or hard research.
- **Send independent pieces out together**, up to about eight at once. A helper gets the goal, its files, what was found already built and what done looks like, in under 6,000 characters. Two never write the same file.
- **A new product, or a rebuild of one, goes to a builder session of its own**, one at a time.
- **Measure before opening.** Check a file's or page's size first. Take the lines needed. Never open embedded pictures as text, or list more than 20 sessions.

The evidence, the words that start a session and the log of long ones: library/long-sessions.md.

The PR carries goal, acceptance, what is done, what is left, evidence and preview. A checkpoint or brief gives facts and goals, never the method. See library/session-changeover.md.

The [prior rulebook](https://github.com/Adonis80/how-we-build/tree/0edc0e15da1a51cde740bff106224d2024ab5c43) is history only. Never load it at startup or handover.
