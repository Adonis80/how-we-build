# The two stacks

Scope: every session, a product's or this rulebook's, in either stack. Open when: choosing the lead or its effort, starting, handing over or finishing work in either stack, deciding whether a job needs code mode, or a job that needs hands.

One lead owns a slice at a time. The pull request is the handover, and a replacement lead rebuilds what it needs from GitHub, never from a chat. At a clean checkpoint, *build* in the other stack transfers ownership — and only then: ownership moves when the pull request's latest entry is the outgoing lead's checkpoint. Otherwise the incoming lead leaves that pull request alone and selects any further work only under [Build](../HOW-WE-BUILD.md#build). Nothing is built to manage this: no switch file, no lock service, no registry, no orchestrator.

**Two designs, one builder** (his direction, 1 January 2027, [Hemz-OS #583](https://github.com/Adonis80/Hemz-OS/pull/583#issuecomment-8285824500)). For a new product, one at a time. One lead is accountable and the three do not each build the whole app.

1. **Brief once.** The lead writes one short page for a batch of screens: what each must do, the look, how the screens join, what done looks like. Made-up data only.
2. **Design twice, apart.** The lead draws working screens from it; `designer-second` draws its own from the same page, on his subscription, unseen by the other. Only new or reworked screens; an accepted one stays.
3. **Join.** The lead compares the two on ease, features, looks, every size, depth and access, and makes one. The two drafts stay out of the app, and only the joined one is published.
4. **Build.** `coder-fast` writes most of the workings, a piece at a time, through `model-registry/build.py`, which will not send a call dearer than its cap or what is left. The lead reads each piece before keeping it, runs it, and writes prices, saved versions, sign-in and joins itself.
5. **Nobody waits.** While the second design is out, the lead builds what is under the screens. If it has not come when they are needed, the lead's own goes up and he is told.
6. **Money.** `build.py --balance` before a round; the round's spend goes in the pull request. No top-up, no dearer model and no second paid route without his yes. When it runs out, the lead says so and carries on with helpers.
7. **What the first product taught** (Money, 1 January 2027; the lead's own report). *Give `coder-fast`* the bulk: made-up data and translations came back good and cheap. *Keep from it* sums about money: its first draft had to be written again. *Small pieces:* one long job ran into its cap and brought nothing back. *One at a time when little is left:* three of four calls sent together were refused for want of credit, then went through singly. *Read translations for meaning:* they passed every check by machine and some still said the opposite, above all sentences that compare ("£5 more than May"); name those in the brief. *The second design* earned its place: its dial is in the product.

**Configured workshop order** (his ruling, 1 November 2026, quoted whole on [#295](https://github.com/Adonis80/how-we-build/pull/295): *"Cowork handles everything and it contains all of the permissions to build. And only when there is something that Cowork cannot do that code mode can, only then will we go to code mode."*). Follow the approved workshop order for the active adapter. On the original workshop route a session handles code and words alike: it attaches the repository to itself (the Mac's key is the fallback), builds on a branch, publishes a preview, and once it is approved and live proves it by the tests and the journey on phone and desktop (`HOW-WE-BUILD.md`, *The loop*), by the same pull request as everything else. Use a compatible alternate only for a missing capability and record why on the pull request. Size is not the line; what Cowork can do is. One session reaches one product's repository — one product — reads the rulebook, and writes down:

```mermaid
flowchart LR
  RB["Rulebook · how-we-build<br/>public"]
  H["Hemz-OS · private"]
  P["myst · private"]
  F["phena · private"]
  W["Claude leads: Cowork session<br/>code and words"]
  X["OpenAI leads: Codex cloud task<br/>code and words"]
  K["Code mode<br/>only what Cowork cannot do"]
  RB -. reads .-> W
  RB -. reads .-> X
  W -->|writes| H
  W -->|writes| P
  W -->|writes| F
  W -->|writes| RB
  X -->|writes| H
  X -->|writes| P
  X -->|writes| F
  K -.->|writes| H
```


**A brief to a code session** is a brief like any other (`HOW-WE-BUILD.md`, *The pull request is the handover*): the goal, how it is judged, the hard limits and the facts, never the method. Its facts name passages and the commit, and forecast the files expected (a forecast, not a limit); code already written sits on the branch, never inline; a mandatory entry document is still read as its rule says. Its shape: where it starts, its hard rules, each task's goal, acceptance and stop, and a definition of done. Decision 0015 lists no fields: its item 9 reads, whole, *"The brief shape and a triggered system map in the rulebook."* (`juku-library/DECISION-0015-JUKU-OS-AUDIT.md#Decision 0015 — the Juku OS audit: one owner per truth, fewer texts, read less (6 October 2026)`). The per-task "files, change" this paragraph asked for until 25 November 2026 were this page's own wording; the change to make is the method and is left to the session (the agreement under decision 0023 quoted in `HOW-WE-BUILD.md`, *The pull request is the handover*). The files a helper may change, where a brief names them (`library/max-subagent.md`), are a hard limit, not a method. A report to the Chairman ends with a receipt: what was read, in KB, and the cost.

**Whichever stack leads, his part is only a tap no hand may make.** The hands may not sign in for him, type a password or a secret into a web page, get past an are-you-human check, pay, or approve a sign-in key on his account by themselves; nor can they send his opener or make the one whole-file edit the platform keeps from every session (`library/his-opener.md`, which says that only a session he opened asks him for either). A session takes such a job to that one tap and hands him the tap alone — the link, what he will see, the words to reply — never the job, and never a choice of how.

**The effort ladder** (his ruling, 28 September 2026, quoted whole on [#124](https://github.com/Adonis80/how-we-build/pull/124)).
- **Medium** for small, clear fixes, and for a builder session and the named helpers, until results ask for more (his order, 28 December 2026).
- **High** is where the lead runs.
- **Max** only for knotty work with several interlocking business rules, or a failure diagnosed as a reasoning limit. The lead stays at high and hands that one bounded piece to the product's max subagent, at the model and effort of the registry's `max-subagent` role (library/max-subagent.md). **xhigh** is a middle step where it fits.
- **Never step up just because a check failed.** Diagnose first: a broken setup, missing product truth, a dependency, an oversized slice. Fix the cause or shrink the slice, and step back down once the hard part is done.

**The Chairman's ruling, 11 September 2026.** While a Claude model is the strongest available to him, it leads, and the OpenAI path stays configured to build. The rules are written by role, so the swap costs nothing the day that changes.

**Anthropic.** Building happens in a Cowork session in the product's Project, the product's repository and this rulebook attached (*Session changeover*), or in a cloud session (`HOW-WE-BUILD.md`, *Start*); a chat session advises. The product's `.claude/` files load once its repository is in the session. **Its hands are Claude's own, in that same session: the Chrome extension, computer use on the Mac, and the Claude app's built-in browser** — for a console, a dashboard, a setting no pipeline can reach (his rulings of 14 and 17 September 2026). Claude's own pages at `claude.ai` go to the built-in browser, since the extension refuses them. A code session started at `claude.ai/code` has none of these hands. One that is used puts the job in CI; where CI cannot do it, it writes the job on its pull request under **Hands needed:** with every decision already made (what and its limits, never the clicks: `HOW-WE-BUILD.md`, *The pull request is the handover*), and tells him only where to take it: a Cowork session in the product's Project, and the word *build* — the only word he types to start work, in either stack and in Cowork or code mode, because the reply names the room and the session works out the job. That session selects work via [Build](../HOW-WE-BUILD.md#build) and checks the selected pull request for the line, sees whether the job in front of it is hands or code, does the work, and says so on the pull request — what was done, never a secret — so the next session on *build* carries the slice on rather than asking again. **Such a job keeps an open pull request until it is done** (his ruling, 19 September 2026), and the slice carrying it does not merge out from under it: either the pull request waits, or the job moves to one that stays open before the merge. Only what is still open moves: the mover first reads that pull request's later comments and the job's own link, and a job marked done, or replaced by a newer note, stays behind as spent (his ruling, 27 October 2026). Such a job is found on a pull request selected by [Build](../HOW-WE-BUILD.md#build), so an open one left on a merged pull request is a job *build* will never find, which is the same as handing him the job. Neither is a second lead; advising is not owning.

**OpenAI.** Use the configured development surface. Keep the conversational surface advisory, reading GitHub and writing only what `library/consultant.md` lets the consultant write. Check live capabilities before choosing an approved alternate. A Codex cloud environment is built from the repository's own toolchain, not from a template: the setup script installs what the lockfiles name and clones this rulebook to `~/.juku/how-we-build`; the maintenance script refreshes that clone and fails closed, so a cached environment never starts on stale rules; agent internet stays off unless the repository genuinely needs it, and then as a named allowlist — its package registry and GitHub — restricted to GET, HEAD and OPTIONS, because the broad preset has a published prompt-injection route out; and no secret is added until a product proves it needs one. One line in the product's `AGENTS.md` points a lead working offline at the local rulebook. **It has no hands**: ChatGPT builds nothing and Codex has no browser, so an OpenAI-led slice puts a manual action in CI, and where it cannot, checkpoints and transfers by the route above rather than borrowing another stack's. Nothing reaches the Chairman instead.
