# Changing the rulebook

Scope: this repository. Open when: changing a rule, proposing or prioritising a change to this repository, or setting an item's level.

**One chat edits this repository** (his word, 1 January 2027: *"Yes, make this chat the only rulebook editor"*). It is the build-method CTO, the chat titled "Juku Build Method", `session_01GUR3Qbd8AkisSszWH226yA`. Three chats had changed it in one day. Every other session:

- **sends the change, never makes it.** A message to that chat with his exact words if they are his, what should change, and the page if known. No branch, pull request or push here.
- **carries on meanwhile.** His words bind from the moment he says them, and no work waits for the page to catch up. What is true only for a product goes in that product's own pages, as before.
- **if the chat cannot be reached,** opens an issue here labelled `proposal` with the same three things, and tells him in one line.

The editor puts his own words in the same day, tells the running chats whose work it changes, and says back when it is in. If that chat ends, he names the next one, and this line changes.

**"Build" here takes the open pull request that is ready, highest priority first and oldest within a priority** (his priority model, 22 September 2026, [decision 0001](https://github.com/Adonis80/how-we-build/issues/57)). Each carries a `Priority:` line, set by test rather than by feel: **P1**, stop the line — a reproducible failure that blocks required work, lets through what should be refused, loses, duplicates, corrupts or deletes work or data, or crosses a trust boundary wrongly, and it names the failing case; **P2**, repair — a reproducible wrong result short of that; **P3**, build — approved new capability with no failing case; **P4**, observe — removing it would leave what runs unchanged. His asking for something makes it authorised, not P1. A pull request waiting on his answer is not ready, and the next is taken. A bug the consultant reported as an issue is taken by its `Priority:`. With none ready, the top agreed `proposal` issue is next (`library/ideas-for-later.md`); with neither, say so and stop. A proven defect's repair, and a change he rules himself, need no proposal. **Until first revenue** unrelated audits and shared-platform construction are paused (his ruling of 20 October 2026, decision 0021).

**No review and no check comes before a merge** (his order, 29 December 2026). `check.sh` is a few short checks that run after a push to `main`. A change to the size hook or its limits goes straight to `main`.

**No word limits; a hierarchy of information** (his ruling, 4 November 2026, `juku-library/DECISION-0026-NO-WORD-LIMITS.md`: *"There should not be a word limit. Instead, we will have a hierarchy of information."*). Every library page is named in the README's index with when to open it, and a session loads only the pages its task names. A page splits where a distinct task can then read less, never to fit a number.

**What a rule change owes.** Find the rule's one owner and the pages that repeat it, by focused search. Make them agree, delete what the change supersedes, and keep every live requirement. A change of meaning starts from his own words, in `juku-library/` and his later rulings (his ruling, 4 November 2026), and quotes the words it rests on.

**A product's constitution**, `design/CONSTITUTION.md`, has the headings *Tokens*, *Units*, *Money*, *Domain law* and *Approved by picture*, each approval dated and naming its picture, and nothing else.

**A ruling of his about how we build is not on the record until it is in this repository**, exactly as a product decision is not until it is in that product's.

**The upgrade log.** A change to what runs adds its one line to `library/upgrade-log.md`.
