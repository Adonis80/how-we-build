# What each file here is for

Scope: this repository. Open when: asking what a root file or a decision issue is for, or why this repository is public.

The rulebook for every product Dhayan's AI studio builds. This repository says **how** we work. Each product's own repository says **what** we build.

**Three files matter.**

- `HOW-WE-BUILD.md` — the operating page, short, with no word limit: it routes, and the README's index sends a session on (decision 0026). The first thing every session loads; its first lines are the one start path, and the README is its index.
- `CHARTER.md` — the Systems Blueprint, the reasoning behind the page. Read once, never loaded into a working session.
- `RICH-DATA.md` — the method for what a product learns from and how we know its AI got smarter. Read on its row in the README's index, and not otherwise.

A fourth, `AGENTS.md`, is a few lines on what is true only of this repository.

**And `library/`, indexed under *Where each topic lives* in the README.** It is where a topic goes when it leaves this README: one page per topic, or a named few where a topic is large, opened only when a task touches it, each named in the README's index with when to open it (his ruling, 23 September 2026, [decision 0005](https://github.com/Adonis80/how-we-build/issues/75): *"a lesson learned in one product reaches every product at once; the fault is loading, not sharing"*). Each page opens with a `Scope: … Open when: …` line. The only things beside a page are a screen's approved picture, a PNG named for its page, and the look's stylesheet, `library/juku-style.css`.

**And the `decision` issues in this repository: why a rule is what it is, rather than the obvious alternative.** They hold the one thing he has ruled worth keeping from a conversation (his ruling, 22 September 2026, [decision 0003](https://github.com/Adonis80/how-we-build/issues/59): *"The only thing that we should be storing that is valuable is the architecture consensus that we reach with two intelligent AI models"*) — a consensus two capable models reached after genuinely disagreeing, each carrying the question, what was rejected, who was overruled on what evidence, and what is still unproved. **Read like `CHARTER.md`, not like the operating page:** when a rule is about to change or its reason is in question, and never loaded into a working session. Nothing executable depends on them: delete them all and only the reasoning is lost. A record is never edited to stay current; a later one supersedes it and the earlier stands as history.

**And `model-registry/`, `size-hook/`, `product-reads/` and `juku-library/`.** The registry is the one place a model is named ([decision 0008](https://github.com/Adonis80/how-we-build/issues/103)): `library/model-registry.md`. `juku-library/` is the rulebook's own library (his ruling, 2 October 2026): papers only, directly inside it. It holds the paper a consensus was built on, committed verbatim, when a build must read it from GitHub, and — his ruling, 25 September 2026 — the frozen record a consensus ends on, the same words as its decision issue; where the agreement itself was reached is its decision issue. Each product keeps its own `<product>-library/` in its private repo, created with its first paper and never here, since a product's papers hold its prices and strategy; `NAMES.md` lists each library's name. It is read like the decision issues, never loaded into a working session. `size-hook/` is the one small size hook every repository uses (`HOW-WE-BUILD.md`, *Context and handover*). `product-reads/` holds `style-lock.py`, the style lock a product's checks run (`library/juku-style.md`, *Always / Never*).

**Why it is public.** It holds no secrets, prices or customer data — only the way we work — and a public repository is the one thing every session, in either stack, can read directly, with no extra setup. Product repositories stay private.
