#!/usr/bin/env python3
"""Does this change owe a paid read, and has THIS commit had one with nothing left on it?

NOT EVERY CHANGE OWES ONE (his approval, 29 December 2026: "Yes, I approve all
four decisions", R-2026-12-29u in Hemz-OS RULINGS.md, draft 625,
https://github.com/Adonis80/Hemz-OS/pull/625; the fourth). A paid read is for
prices, customer data, logins, live releases and the safety locks themselves.
`read_owed` says which changes those are, and it fails closed. Any other change
goes green on the free checks, and the gate says so. A finding already left on
the commit keeps any change red, whatever it owes.

A review clears only the commit it read, and a reviewer answers in shapes that
mean opposite things. Missing one fails in the good case: a clean pass leaves the
check red for ever, which is how a Juku Perfume pull request sat red overnight on
8 September with the reviewer having read the head and said it was fine. Matching
loosely fails in the worse direction: on 13 September the reviewer showed that a
substring test passes on "Task Completed for `abc1234`; no review was performed",
so the gate would certify a commit nobody read.

Counting read and clean as one answer — which this gate did until 14 September —
fails in a third direction, and #21 is the proof: it merged on a commit carrying
a P1 the reviewer had posted and nobody had answered, because a read was all the
gate could see. So the gate has three answers about the head commit. Where a
read is owed it opens on the first alone; where none is, on the first or the last:

    clean         read clean by a reviewer on the register
    findings      read, and the reviewer left something blocking on it
    unread        no finished read of this commit at all

There were five until 22 September 2026. `cross-vendor` — read clean, but by the
reviewer this change may NOT use — went with the second vendor; see below.
`no verdict` — a review running and not yet said — went because nothing can
produce it; see `check_run_verdict`.

A finding outranks every other answer about the same commit. The answer to a
finding is a push, and a push makes a new commit for the reviewer to read; what
the CTO says about the old one never clears it.

WHAT A READ HAS TO BE, AND WHY THE REVIEWER IS A BADGE AND NOT A LOGIN.
#34 closed at round ten having established the bar this file is built to:
a read must arrive **under a login a branch cannot wear, as a signal a branch
cannot erase**. #38 was built against `github-actions[bot]` posting a comment and
met neither half — that login belongs to every workflow token here, so a workflow
on a throwaway branch can wear it, and an issue comment can be edited or deleted
by anyone with write access, which is the population this gate defends against.

So the reviewer answers as a **check run created by the `juku-reviewer` GitHub
App** (id below). Both halves come from that one fact:

  * Only a GitHub App can create a check run. A repository writer cannot create
    one, cannot edit one, and cannot delete one. That is the signal half.
  * Creating it needs an installation token, which needs the App's private key,
    which lives in the `reviewer` environment restricted to `main`. A run whose
    ref is a branch cannot read it. That is the login half, and
    `.github/workflows/door.yml` is the standing proof of it rather than the
    claim — run it on a branch and the job is refused before it starts.

Nothing is parsed out of prose for that reviewer: the commit is the check run's
own `head_sha` and the verdict is its own `conclusion`. The comment its workflow
also posts is for people to read, and this gate does not count it, which is why
it does not matter who can edit it.

WHO REVIEWS IS THE REGISTER, AND NOTHING ELSE. The Chairman's ruling of 22
September 2026: *"Do not use Codex as a reviewer. Only use Sonnet 5 and Fable 5.1
as the main reviewer."* So the register holds one reviewer, the badge, and it
clears every commit. Fable 5.1 is named in the ruling and is NOT written down
here, because it has no App, no check-run name and no workflow: a register entry
that can never answer holds every commit shut for ever, which is the deadlock
this change exists to end. When one answers it joins the register — and the rule
for the classes that want two reads is written and tested in that same pull
request, because `verdict()` opens on the first clean read and a second name
alone would quietly buy nothing.

WHY THE CROSS-VENDOR DOOR IS GONE, SAID PLAINLY RATHER THAN QUIETLY. The rulebook
requires *the other vendor* on pricing, live database changes or schema,
authentication and authorisation, public trust boundaries, deploy and release
machinery, and this review gate itself. Of that list this repository only ever
holds the last, and it was held here as "`GATE_REVIEWER` alone may clear it" with
`GATE_REVIEWER = "codex"`. One vendor cannot be the other one, so after the
ruling that rule had no satisfiable form: the only commit it would open was one
Codex had read, and Codex is not to be asked. **A gate change and an ordinary
change now clear the same way, on the badge's read.** That is a real loss of a
second pair of eyes on the most dangerous diff here, it is not disguised as
anything else, and what ends it is a second reviewer on the register rather than
a sentence.

AND THE HAZARD THAT OUTLIVED THE DOOR, WHICH IS NOT ABOUT VENDORS AT ALL. The
check that judges a pull request is the pull request's own: check.yml checks the
head out and runs the tree's `check.sh`, so a change to this file is judged by
the version of this file it proposes. That was true before the ruling and is true
after it. Nothing here can fix it — a gate cannot be its own guard — so
`touches_the_gate` stays, and the check says so out loud on a gate change,
whichever way it answers, so the reviewer and the CTO read it rather than infer
it.

Every shape is matched by its exact form, and --selftest holds the match against
the real ones and the fakes on every run of check.sh — no network, no GitHub, and
it fails the build before a loose rule can pass a commit.
"""

import fnmatch
import glob
import http.server
import io
import json
import importlib.util
import os
import re
import shlex
import shutil
import socket
import ssl
import concurrent.futures
import contextlib
import functools
import multiprocessing
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import types
import urllib.error
import urllib.parse
import urllib.request

# The selftest imports model-registry/'s scripts; a cache written beside them
# would be a file no list names.
sys.dont_write_bytecode = True

# THE LOOSENED COPIES, ACROSS THE MACHINE'S CORES (#235, fix 1). Each loosening
# is checked on its own copy of the text, and the check reads nothing another
# copy writes, so the copies run side by side and their answers come back in
# their order: the same cases, held the same way, in a fraction of the time. The
# asker's, the Roadmap's and the reviewers' loosenings were most of a whole
# run's hour (28 October 2026), and are fanned; so is every other loosening suite
# that takes more than a few seconds (29 December 2026). One core, or SELFTEST_SERIAL set, runs them one
# at a time; a job inside a job never fans again.
_FANNED = None
_IN_FAN = False


def _fanned_one(i):
    global _IN_FAN
    _IN_FAN = True
    return _FANNED[i]()


def fanned(jobs):
    """[job() for job in jobs], in order, across the machine's cores."""
    global _FANNED
    jobs = list(jobs)
    workers = min(len(jobs), os.cpu_count() or 1)
    if workers <= 1 or _IN_FAN or os.environ.get("SELFTEST_SERIAL"):
        return [job() for job in jobs]
    sys.stdout.flush()
    sys.stderr.flush()
    _FANNED = jobs
    try:
        with concurrent.futures.ProcessPoolExecutor(
                workers, mp_context=multiprocessing.get_context("fork")) as pool:
            return list(pool.map(_fanned_one, range(len(jobs))))
    finally:
        _FANNED = None


def _fanned_probe(n):
    # A probe that answered at once let one worker take all 24 on a loaded
    # machine (2 runs in 200 here, 28 Oct), so the check went red on no fault;
    # a short wait leaves each job long enough for an idle worker to take the next.
    time.sleep(0.05)
    return n * n, os.getpid()


def _check_fanned():
    """The fan answers in its jobs' order, from more than one process where there are cores for it."""
    got = fanned([functools.partial(_fanned_probe, n) for n in range(24)])
    bad = 0
    if [a for a, _ in got] != [n * n for n in range(24)]:
        print("  wiring: fanned() answers out of its jobs' order, so a loosening could be read by another's answer")
        bad += 1
    if (os.cpu_count() or 1) > 1 and not os.environ.get("SELFTEST_SERIAL") and len({p for _, p in got}) < 2:
        print("  wiring: fanned() ran every job in one process on a machine with %d cores" % os.cpu_count())
        bad += 1
    if not bad:
        print("ok: the loosened copies are checked across %d core(s), each answer read back in its own place"
              % (os.cpu_count() or 1))
    return bad

# ---------------------------------------------------------------------------
# Who reviews, and as what. The Chairman changes any of these in one line.
#
# DEFAULT_REVIEWER reads every pull request that owes a read. There is no second name beside it:
# his ruling of 22 September 2026 retired Codex as a reviewer, and the door that
# named it is gone rather than pointed somewhere else — see the docstring.
DEFAULT_REVIEWER = "claude"

# WHO READS IS A ROLE, AND THE REGISTRY SAYS WHO HOLDS IT (decision 0008, issue
# #103, 25 September 2026, on the 18 September consensus). No model is named in
# this file or in either reviewer: the class a change is read as names a role,
# and model-registry/registry.json on the protected branch resolves the role to
# a model, a provider and an effort. A switch is one edit to that file, which is
# in the gate's own risky class. _check_registry() holds what the roles owe:
# ordinary changes to ORDINARY_ROLE and risky ones to RISKY_ROLE, each with
# FALLBACK_ROLE behind it when it does not answer (the risky one since his
# ruling of 30 September 2026). Neither answering leaves the commit unread: the
# gate never fails open.
REGISTRY = "model-registry/registry.json"
RESOLVER = "model-registry/resolve.py"
ORDINARY_ROLE = "reviewer-main"
RISKY_ROLE = "reviewer-risky"
FALLBACK_ROLE = "reviewer-fallback"
# THE CONVERSATION ROLES (decision 0015): the seats of the capped head-office
# debate, held in a chat app and never called. Every other role is callable, and
# _check_registry holds the two sets apart; _check_conversation proves that the
# resolver, the caller and both reviewers' ask() refuse to call one.
CONVERSATION_ROLES = ("lead", "consultant", "lead-step-up", "consultant-step-up", "breaker")
# And each reviewer role reads at one effort: his ruling of 28 September 2026
# ("models now"), "every read at max", for reviewer-main; and for
# reviewer-risky his ruling of 9 October 2026, whole: "opus 5.5 at hight effort
# only for rare risky cases" (decision 0019), which amends the 28 September one
# for that role alone. The class names the role, and so the model and the
# effort; the registry sets each, this file refuses a registry that sets either
# reviewer role otherwise, and each reviewer refuses to read at an effort that
# is neither. The class is worked out in each workflow and held below, at
# CLASS_FIRST.
REVIEW_EFFORTS = {ORDINARY_ROLE: "max", RISKY_ROLE: "high"}
# The efforts a reviewer's guard lets through, as a shell `case` pattern.
REVIEW_EFFORT = "max|high"

# The badge. `juku-reviewer`, created on the Chairman's account 19 September 2026;
# installation 162987297. The id is the
# identity — a slug can be renamed by its owner, an id cannot — and the check
# run's name keeps a later, unrelated use of the same App from reading as a
# review.
REVIEWER_APP_ID = 5000405
REVIEWER_CHECK = "juku-reviewer"
REVIEWER_ASK = "/claude review"

# The environment that holds its private key, and the standing proof that a
# branch cannot reach in. Both named here because the wiring check below refuses
# a build where the workflow has stopped naming either.
KEY_ENVIRONMENT = "reviewer"

# The three answers: FINDINGS and CLEAN, worst first, are what a read can say,
# and UNREAD is what the gate says when no read has. A commit is judged by the
# strongest thing said about it, and only CLEAN opens the gate on a change that
# owes a read (`read_owed`). A read whose
# findings are all advisory is signed success, so it arrives here as CLEAN.
#
# CROSS_VENDOR was another, and it is deleted rather than kept for a day it might
# mean something again. It said "a reviewer read this clean, but not the one this
# class of change requires" — and with one reviewer on the register there is no
# such reviewer, so every route to it was dead. A state no input can reach, with
# a case in the selftest asserting it, is a green test standing guard over
# nothing; this repository was caught by exactly that on #46 and it is not worth
# repeating to hold a word.
FINDINGS = "findings"
CLEAN = "clean"
UNREAD = "unread"
ORDER = (FINDINGS, CLEAN)


# ---------------------------------------------------------------------------
# NOTHING IS READ OUT OF PROSE ANY MORE, AND THAT IS THE LARGEST THING HERE.
#
# Codex answered in prose, so the gate had to match its sentences exactly, and
# most of the fakes this file was ever fooled by lived in that one seam: "Codex
# Review: Found major issues" carries the two words and means the opposite (#21);
# "…Didn't find any major issues because the review did not complete" carries the
# whole verdict and takes it back (#24); "I almost didn't find any major issues"
# is its mirror. Each was a P1, each was answered by a tighter regex, and the
# tighter regex needed the next case to prove it.
#
# With Codex retired from the register that whole class is deleted rather than
# left unreachable: `_says_clean`, the summary-row and reviewed-commit matchers,
# the short-sha resolver behind them, and the submitted-review reader that only
# Codex could trip. The badge answers as a check run — the commit is a field
# GitHub fills and the verdict is a field only the App that signed it can set —
# so there is no sentence to parse and no fake to be fooled by. A reviewer added
# to the register later answers the same way or not at all.
#
# The dead code is not kept for the history: the findings above are why the
# guards existed, and this comment is where they are now recorded.


# ---------------------------------------------------------------------------
# The badge. The default reviewer answers as a check run, and a check run needs
# no parsing at all: it carries the commit it is about in a field GitHub fills,
# and the verdict in a field only the App that made it can set.
#
# WHICH CONCLUSIONS ARE A VERDICT, AND WHY THE REST ARE NOT. `success` and
# `failure` are the two the reviewer writes deliberately, and they are the only
# two counted. `neutral` is the shape its workflow writes when it ran and could
# not produce a verdict — reviewer unreachable, no JSON back, diff too big — so
# it is a read that failed, never a read that passed. GitHub writes the others
# itself when a run is cancelled, times out, is skipped or goes stale, and none
# of those is a reviewer saying anything. Listing the two rather than excluding
# the rest is deliberate: a conclusion GitHub adds in future defaults to "not a
# verdict" instead of quietly defaulting to clean.
CONCLUSIONS = {"success": CLEAN, "failure": FINDINGS}


def check_run_verdict(run, head):
    """What one check run says about this commit, or None if it says nothing.

    Every test here is against a field GitHub fills from the credential that
    created the run, not against anything the run itself claims. `app.id` is the
    whole of the identity: a repository writer holds no App credential, so no
    token available to a branch can produce a run carrying this id — and none can
    edit or delete one that exists, which is the half a comment could never give.
    """
    if (run.get("app") or {}).get("id") != REVIEWER_APP_ID:
        return None
    if run.get("name") != REVIEWER_CHECK:
        return None
    # The fetch asks for one commit's runs, so this is belt and braces — and it
    # is what lets verdict() be tested on a list somebody hands it.
    if run.get("head_sha") != head:
        return None
    if run.get("status") != "completed":
        # A run not yet finished says nothing, whatever its conclusion field
        # holds. Nor can it be the badge mid-read: review.yml creates its run
        # once, already completed, when it has a verdict — so a "reading now"
        # answer is one no input reaches, and keeping it with cases asserting
        # it would be the guard over nothing #46 was caught by. The day
        # review.yml opens its run before the read (#46's `Say it is reading`
        # did), a "reading" answer comes back with it, in the same pull request,
        # so a session is told to wait rather than to ask twice.
        return None
    return CONCLUSIONS.get(run.get("conclusion"))


# The register: every reviewer the gate counts, the route its answer arrives by,
# and how a session asks it. One entry, after his ruling of 22 September 2026.
#
# EVERY ENTRY ANSWERS AS A CHECK RUN, AND THAT IS NOW A RULE RATHER THAN A HABIT.
# `_check_routes` below refuses a register entry carrying a `login`, because a
# login is a route through prose — a comment or a submitted review — and this
# gate no longer reads either. It is the same argument that keeps
# `github-actions[bot]` off the register: every workflow token in this repository
# can wear that login, including one on a branch nobody opened as a pull request
# (#34). An App id cannot be worn by a branch at all, so the route and the
# identity are the same fact.
#
# ADDING FABLE 5.1 IS THIS DICTIONARY, THE MATCH IN `check_run_verdict()`, A
# WORKFLOW, AND A RULE — AND IT IS NOT DONE HERE. The match reads one App id and
# one check-run name, and `_check_routes` refuses an entry it could not match,
# so a second name here alone fails the build rather than never being counted.
# His ruling names it beside Sonnet 5. It has no App, no check-run
# name and no workflow, so it is not written down as though it had: a register
# entry that never answers holds every commit shut, which is the deadlock this
# change exists to end. And a second entry alone would not restore the two reads
# the rulebook wants on the gate's own files — `verdict()` opens on the first
# clean read. Whoever adds the entry writes that rule and its cases too.
REVIEWERS = {
    "claude": {"name": REVIEWER_CHECK, "ask": REVIEWER_ASK, "login": None,
               "comment": None, "app_id": REVIEWER_APP_ID},
}


# The gate's own files. A pull request touching any of them is the class the
# rulebook calls "this review gate itself" — where the other vendor was required
# until 22 September 2026, and where nothing is required beyond the one read
# now, because there is no other vendor. What the list still buys is `gate_note()`
# saying so on the run.
#
# The whole of .github/workflows/ stays on the list, and the reason has changed
# rather than gone. #38 had it there because a branch could add a workflow that
# posted the clean shape as `github-actions[bot]`; the badge closes that hole
# outright, since no workflow token can create a check run under an App's id. It
# stays because of what the workflows now are: one holds the environment
# reference that keeps the key out of a branch's reach, one is the reviewer
# itself, one wakes the check, and one is the standing proof of the door. A
# change to any of them is a change to the gate however it is dressed. Narrowing
# it to named files buys nothing and would have to be argued back the first time
# a fifth file mattered.
# board/build.py joins them (#113's fourth read): check.sh runs its selftest
# before the verdict, so a change to it is a change to what the gate runs.
# product-reads/ joins them (decision 0013): its rules decide whether a read is
# asked for and paid, and check.sh runs its selftest before the verdict.
GATE_FILES = ("check.sh", "review-gate.py", "board/build.py")
GATE_DIRS = (".github/workflows/", "model-registry/", "product-reads/")


def touches_the_gate(paths):
    return sorted(set(p for p in paths if p in GATE_FILES or p.startswith(GATE_DIRS)))


# THE UPGRADE LOG (his ruling, 15 October 2026, #222): a pull request that changes what
# runs — the gate's files, its workflows, the registry, the product reads, or the Roadmap —
# adds its one line to the log in the same pull request, so what changed and why is on
# record without anyone remembering to write it.
UPGRADE_LOG = "library/upgrade-log.md"


def unlogged(paths):
    """True when a change touches what runs and leaves the upgrade log as it was."""
    runs = touches_the_gate(paths) or [p for p in paths if p.startswith("board/")]
    return bool(runs) and UPGRADE_LOG not in paths


def verdict(check_runs, head):
    """The gate's one answer about the head commit, and who gave it.

    It takes check runs and nothing else. Reviews and comments were Codex's two
    routes and went with it; a reviewer on this register answers as a check run
    or it is not on the register, which `_check_routes` enforces rather than
    trusts.

    THERE IS NO `gate_files` ARGUMENT ANY MORE, and that is the ruling rather
    than a tidy-up. It selected the one reviewer allowed to clear a change to the
    review machinery, and the only value it ever selected was Codex. With one
    reviewer on the register there is no second one to hand a gate change to, so
    the argument had exactly one possible answer and pretending otherwise would
    be the inversion of #46 in a new coat. What the gate can still say about a
    gate change it says in `gate_note()`, printed beside the answer and read by
    a person; it is no longer something the gate can act on alone.
    """
    said = {}

    def note(answer, key):
        if answer is None or key is None:
            return
        # Worst wins for each reviewer, so a clean pass posted after findings on
        # the same commit does not take them back — and neither does asking again
        # until the answer comes out differently.
        if said.get(key) is None or ORDER.index(answer) < ORDER.index(said[key]):
            said[key] = answer

    for run in check_runs:
        note(check_run_verdict(run, head), DEFAULT_REVIEWER)

    # Every reviewer on the register may clear any change, because there is one.
    # A SECOND ENTRY IS NOT ENOUGH ON ITS OWN: these two loops open on the FIRST
    # clean read, so the day Fable 5.1 joins the register, the rule for the
    # classes that want two reads has to be written and tested in the same pull
    # request. It is not written ahead of time here — a branch no input can reach,
    # with a green case asserting it, is the guard-over-nothing this change
    # deleted CROSS_VENDOR for.
    for key in REVIEWERS:
        if said.get(key) == FINDINGS:
            return FINDINGS, key
    for key in REVIEWERS:
        if said.get(key) == CLEAN:
            return CLEAN, key
    return UNREAD, None


def gate_note(gate_files):
    """What the check says out loud when a pull request changes the gate itself.

    It is not a verdict and it shuts nothing. It exists because the one thing the
    machine could do about this class — hand it to the other vendor — died with
    the second vendor, and the hazard underneath did not: check.yml checks the
    HEAD out and runs the tree's own `check.sh`, so the gate that judged this
    pull request is the gate this pull request proposes. Saying so on the run,
    green or red, is what is left, and it is said rather than left to be inferred
    because a reader who has to infer it usually does not.
    """
    if not gate_files:
        return None
    # The names are the pull request's own writing, and the runner reads a log
    # line starting `::` as a command: a name carrying a line break could start
    # one, and `::stop-commands::` would silence the annotation printed after
    # it. So every control character is written out, never printed.
    shown = [re.sub(r"[\x00-\x1f\x7f]", lambda m: "\\x%02x" % ord(m.group()), f)
             for f in gate_files]
    return ("this pull request changes the review machinery (%s), so the gate that judged it is "
            "the one it proposes, and there is no second reviewer on the register to read it as "
            "well; read the diff, not the green"
            % ", ".join(shown))


def reason(answer, who, head, owed):
    """One line saying why the gate is shut, in the gate's own voice; `owed` is read_owed's own words.

    It names the ask rather than the bot, because the next thing a session does
    with this line is act on it.

    It took a `gate_files` argument until the CROSS_VENDOR branch that read it
    was deleted, and kept taking it for a moment after — a parameter no body
    reads is a reader's promise that the answer depends on it. What a gate
    change is owed is said by `gate_note()`, beside this line and not inside it.
    """
    needed = REVIEWERS[DEFAULT_REVIEWER]
    if answer == FINDINGS:
        return ("%s read commit %s and left a blocking finding on it — answer it, land the round's "
                "fixes as one push, and ask once; the gate opens on a commit a reviewer reads "
                "with nothing blocking, never on an answer to a finding" % (REVIEWERS[who]["name"], head))
    return ("no reviewer has read commit %s, and this change owes a paid read: %s — open a comment on the "
            "pull request with '%s', once; this check re-runs itself when the verdict lands"
            % (head, owed, needed["ask"]))


# ---------------------------------------------------------------------------
# The gate, the wake, the reviewer and the door have to agree, and a build is the
# only place anyone would notice that they do not.
#
# A read the gate counts but nothing wakes for is the failure of 8 September
# wearing a new coat: the answer sits on the page, correct, and the check stays
# red until a hand re-runs it. A wake for a login the gate does not count is the
# mirror — a re-run that can never change the answer. Hemz OS hit the first of
# these on 17 September and named the rule that catches both: check the set, not
# the count, and say which half is missing.
WAKE_LOGIN = re.compile(r"github\.event\.comment\.user\.login\s*==\s*'([^']+)'")
# The App behind `github-actions[bot]`, the login every workflow token in this
# repository can wear. The login itself is no longer named here: it was used by
# the register check that refused it and by the comment cases that tried it as a
# fake, and both went with the prose reading. The id remains, and does more
# work than the login ever did — a run carrying it is the nearest thing to a
# forgery this gate will ever be shown, and it is a fake in both suites below.
# #34 is why: a workflow on a branch nobody opened as a pull request can wear
# that login, which is the hole a register entry carrying it would hand back.
ACTIONS_APP = 15368


def wake_logins(text):
    return sorted(set(WAKE_LOGIN.findall(text)))


def triggers(text):
    """The top-level trigger names in a workflow file's `on:` block."""
    found, inside = [], False
    for line in text.splitlines():
        if re.match(r"^on:\s*$", line):
            inside = True
            continue
        if inside:
            if line.strip() and not line.startswith((" ", "\t", "#")):
                break
            m = re.match(r"^  ([A-Za-z_]+):", line)
            if m:
                found.append(m.group(1))
    return sorted(set(found))


CHECK_WORKFLOW = ".github/workflows/check.yml"
REVIEW_WORKFLOW = ".github/workflows/review.yml"
WAKE_WORKFLOW = ".github/workflows/wake.yml"
DOOR_WORKFLOW = ".github/workflows/door.yml"
CALLS_WAKE = "uses: ./" + WAKE_WORKFLOW
DOOR_BRANCHES = "proof/door-*"
# The runs the wake is shown in the selftest below, and what it must pick out of
# them. Run 1 is the whole point: a completed run that SUCCEEDED. Every version
# of this selector that dropped it lost a verdict.
WAKE_RUNS = {"workflow_runs": [
    {"id": 1, "name": "check", "event": "pull_request", "status": "completed", "conclusion": "success"},
    {"id": 2, "name": "check", "event": "pull_request_review", "status": "completed", "conclusion": "failure"},
    {"id": 3, "name": "check", "event": "issue_comment", "status": "completed", "conclusion": "failure"},
    {"id": 4, "name": "Review", "event": "issue_comment", "status": "completed", "conclusion": "failure"},
    {"id": 5, "name": "check", "event": "pull_request", "status": "in_progress", "conclusion": None},
]}
WAKE_PICKS = [1, 2]


# The wake's API call, whole — names AND values. GitHub's list-runs endpoint
# takes `status`, which filters by conclusion server side, so a `status=failure`
# here removes the successful runs before jq ever sees them (Codex's P2 on
# 2e2758d). And `per_page` decides how many runs come back at all: at 1, the one
# result can easily be a `Review` or issue_comment run, `$mine` then matches
# nothing, and the stale green stands again (its P2 on 313f20d). That second one
# is ordinary configuration drift, not obfuscation — exactly what this guard is
# for — so checking the names and shrugging at the values was not good enough.
# `per_page=100` is the page size; the selection is fetched with --paginate, so
# no page size truncates it. The extractor requires that flag: it is the one
# assertion here that is textual rather than behavioural, because paging is a
# property of the HTTP client and cannot be reached by running the jq.
WAKE_QUERY = {"head_sha": "$sha", "per_page": "100"}
# And the endpoint itself. Codex's P2 on 3621303: the extractor threw away
# everything before the `?`, so `actions/runz` passed — and in the workflow a
# failed call used to be swallowed into "nothing to re-run", so a typo in a path
# silently stopped the gate ever being asked again. The swallow is gone too; this
# catches the typo before it can be the thing that has to fail loudly.
WAKE_ENDPOINT = "repos/$REPO/actions/runs"


# THE SHELL THE WAKE REALLY RUNS, and a `gh` that fails in one chosen place.
#
# Written after a claim of mine was wrong. On 21 September I told Codex that the
# swallow class — an error suppressed so the script carries on with a wrong
# answer — could not be guarded, because every check I could think of was a grep
# for `|| echo`, which `|| true`, `; true` or `set +e` walks straight past. That
# is the spelling mistake this file has already made four times. The answer is
# the same one that fixed the selector: stop reading the text and run the thing.
# A stub `gh` fails at exactly one call, the step's own shell runs against it,
# and the step must come out red. No spelling of a suppression survives that,
# because the suppression is the thing being measured rather than described.
#
# Three swallows of this shape have been live here in one day — both reads on
# b81f13d, the re-run POST on 61f4ea5 — and each one turned a wake that could
# not do its job into a wake that reported success, leaving a stale green
# mergeable under a findings verdict.
SWALLOW_GH = r"""#!/usr/bin/env bash
# Stands in for `gh`. Each call the wake makes can be made to fail on its own,
# because a failure shared between two of them proves nothing about the second:
# the first draft failed both reads at once, the wait read died first, and the
# list read's swallow went unnoticed with the test reporting green.
say() { printf '%s\n' "$1"; }
args="$*"
case "$args" in
  *" -X POST "*rerun*)
    [ "${SWALLOW_POST:-ok}" = ok ] && exit 0
    say "HTTP 403: rerun refused" >&2; exit 1 ;;
  *pulls/*)
    [ "${SWALLOW_HEAD:-ok}" = ok ] || { say "HTTP 500" >&2; exit 1; }
    say "deadbeef" ;;
  *actions/runs/[0-9]*)
    [ "${SWALLOW_STATE:-ok}" = ok ] || { say "HTTP 500" >&2; exit 1; }
    say "${SWALLOW_AFTER:-completed}" ;;
  *--paginate*actions/runs*|*actions/runs*--paginate*)
    [ "${SWALLOW_LIST:-ok}" = ok ] || { say "HTTP 500" >&2; exit 1; }
    say 1; say 2 ;;
  *actions/runs*)
    [ "${SWALLOW_BUSY:-ok}" = ok ] || { say "HTTP 500" >&2; exit 1; }
    say 0 ;;
  *)
    # Fail closed, loudly. A call the stub does not know is a wake that has
    # changed shape, and answering it with a cheerful exit 0 would be this very
    # bug committed inside its own guard.
    say "the stub does not recognise: gh $args" >&2; exit 97 ;;
esac
"""

# What must happen when each call fails. The two passing cases carry as much
# weight as the failing ones: without them a step that simply always exits 1
# would satisfy every other line here.
SWALLOW_CASES = (
    ("every call succeeds",                        {},                        False),
    ("the head sha cannot be read",                {"SWALLOW_HEAD": "no"},    True),
    ("the wait loop's read fails",                 {"SWALLOW_BUSY": "no"},    True),
    ("the list of runs to re-run cannot be read",  {"SWALLOW_LIST": "no"},    True),
    ("a re-run is refused and the run has not moved",
     {"SWALLOW_POST": "no"},                                                  True),
    ("a re-run is refused and its state cannot be read",
     {"SWALLOW_POST": "no", "SWALLOW_STATE": "no"},                           True),
    # And the benign refusal must still pass, or "fail loudly" collapses into
    # "fail always" and the wake goes red every time something else re-ran first.
    ("a re-run is refused because it is already queued",
     {"SWALLOW_POST": "no", "SWALLOW_AFTER": "queued"},                       False),
    ("a re-run is refused because it is already running",
     {"SWALLOW_POST": "no", "SWALLOW_AFTER": "in_progress"},                  False),
)


def wake_script(text):
    """The shell `wake.yml`'s step really runs, dedented, or None.

    None whenever what would be run is not faithfully the step — no block, more
    than one, or a `${{ }}` the runner would have substituted and this cannot.
    Testing an approximation of the step and reporting green is the failure the
    whole guard exists to prevent, so it fails closed instead.
    """
    lines = text.splitlines()
    starts = [i for i, l in enumerate(lines) if re.match(r"^\s*run:\s*\|\s*$", l)]
    if len(starts) != 1:
        return None
    i = starts[0]
    indent = len(lines[i]) - len(lines[i].lstrip())
    body = []
    for l in lines[i + 1:]:
        if l.strip() and (len(l) - len(l.lstrip())) <= indent:
            break
        body.append(l[indent + 2:] if l.strip() else "")
    script = "\n".join(body)
    if not script.strip() or "${{" in script:
        return None
    return script


def swallow_verdict(script, env):
    """Run the step against the stub. (exit status, what went wrong or None)."""
    with tempfile.TemporaryDirectory() as d:
        binned = os.path.join(d, "bin")
        os.mkdir(binned)
        for name, body in (("gh", SWALLOW_GH),
                           # So a wait loop cannot hold the build for minutes.
                           ("sleep", "#!/usr/bin/env bash\nexit 0\n")):
            path = os.path.join(binned, name)
            with open(path, "w", encoding="utf-8") as f:
                f.write(body)
            os.chmod(path, 0o755)
        e = dict(os.environ)
        e.update({"PATH": binned + os.pathsep + os.environ.get("PATH", ""),
                  "GH_TOKEN": "not-a-token", "PR": "1", "REPO": "owner/repo"})
        e.update(env)
        try:
            p = subprocess.run(["bash", "-c", script], env=e, capture_output=True,
                               text=True, timeout=120)
        except (OSError, subprocess.SubprocessError) as exc:
            return None, "could not be run (%s)" % exc
        if p.returncode == 97 or "does not recognise" in p.stderr:
            return None, "asked GitHub for something the test does not know: %s" % (
                p.stderr.strip().splitlines()[-1:] or "?")
        return p.returncode, None


def wake_request(text):
    """What the wake asks GitHub for, and the jq it runs on the answer.

    Returns (endpoint, query parameters, jq program), or None if any cannot be
    found — in which case the build fails rather than passing untested.

    `mine` and `runs` are shell variables interpolated into the call, so the
    thing that actually runs is none of these lines on its own. Each is taken
    with findall()[-1], the LAST assignment, because that is the one bash uses:
    Codex's P2 on 2e2758d again, which slipped a second, narrower `mine=` in
    after the canonical one and passed a guard reading the first.
    """
    def last(pattern):
        found = re.findall(pattern, text, re.M)
        return found[-1] if found else None

    mine = last(r"^\s*mine='([^']*)'\s*$")
    runs = last(r'^\s*runs="([^"]*)"\s*$')
    # Anchored on the re-run selection itself, not on any --jq in the file: the
    # busy-wait loop above it has one too, and testing that one would prove
    # nothing about what gets re-run.
    prog = last(r'^\s*(?:if ! )?ran=\$\(gh api --paginate "\$runs" --jq "((?:[^"\\]|\\.)*)"')
    if mine is None or runs is None or prog is None:
        return None
    endpoint, _, _ = runs.partition("?")
    query = dict(re.findall(r'[?&]([^=&]+)=([^&]*)', runs))
    return endpoint, query, prog.replace('\\"', '"').replace("$mine", mine)


USES_ENVIRONMENT = re.compile(r"^\s*environment:\s*" + re.escape(KEY_ENVIRONMENT) + r"\s*$", re.M)


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _check_routes():
    """Every reviewer on the register answers as a check run, and only that way.

    This used to say "exactly one route, login or app_id", because Codex
    answered in prose and the badge in a check run. Codex was the only entry that
    ever used the prose route, and `verdict()` no longer reads a comment or a
    submitted review at all — so a `login` here would not be a second route, it
    would be a reviewer whose answers are silently never counted. It is refused
    outright instead, which also keeps `github-actions[bot]` off the register
    (#34) as a consequence of the rule rather than as a special case beside it.
    """
    bad = 0
    if DEFAULT_REVIEWER not in REVIEWERS:
        print("  wiring: '%s' is not on the register %s" % (DEFAULT_REVIEWER, sorted(REVIEWERS)))
        bad += 1
    if not REVIEWERS:
        print("  wiring: the register is empty, so no commit can ever be cleared")
        bad += 1
    for key in sorted(REVIEWERS):
        who = REVIEWERS[key]
        if who["app_id"] is None:
            print("  wiring: reviewer '%s' has no app_id. Only a GitHub App can create a check "
                  "run, and a check run is the only answer this gate reads" % key)
            bad += 1
        if who["login"] is not None or who["comment"] is not None:
            print("  wiring: reviewer '%s' carries a login or a comment matcher — a route through "
                  "prose, which this gate stopped reading when Codex was retired. Its answers "
                  "would never be counted and the gate would read as unread for ever" % key)
            bad += 1
        # The same fault by another road: `check_run_verdict()` matches one App id
        # and one check-run name, so an entry naming any other is never counted.
        if who["app_id"] != REVIEWER_APP_ID or who["name"] != REVIEWER_CHECK:
            print("  wiring: reviewer '%s' is on the register as App %s, check run '%s', but "
                  "check_run_verdict() matches App %s, check run '%s' alone — its answers would "
                  "never be counted" % (key, who["app_id"], who["name"], REVIEWER_APP_ID,
                                        REVIEWER_CHECK))
            bad += 1
    return bad


def _check_wiring():
    """The four workflow files, held against the register and each other."""
    bad = _check_routes()
    if bad:
        return bad
    try:
        check = _read(CHECK_WORKFLOW)
        review = _read(REVIEW_WORKFLOW)
        door = _read(DOOR_WORKFLOW)
        wake = _read(WAKE_WORKFLOW)
        wake_on = triggers(wake)
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    # No login is counted — `_check_routes` above refuses one on the register —
    # so a line in check.yml waking for a login's comment is a re-run that can
    # never change the answer, whoever it names. The half that asked whether
    # every counted login was listened for went with the logins: it looped over
    # a set `_check_routes` holds empty, a guard over nothing.
    for login in sorted(set(wake_logins(check))):
        print("  wiring: %s listens for %s, whom the gate does not count — a re-run that can "
              "never change the answer" % (CHECK_WORKFLOW, login))
        bad += 1

    # The gate reads check runs, and a workflow that may not read them gets a 403
    # where it expects an answer. Cheap to assert, and the failure it prevents
    # reads like "the reviewer has not read this commit".
    if "checks: read" not in check:
        print("  wiring: %s does not grant `checks: read`, so the gate cannot see the badge's "
              "check run at all and every pull request reads as unread" % CHECK_WORKFLOW)
        bad += 1

    # The reviewer runs on `issue_comment` and nothing else, which is half of its
    # independence: that trigger runs the workflow file from the DEFAULT branch,
    # and it is also the ref the environment's branch policy admits. On
    # `pull_request` a branch would run a reviewer of its own writing, and the
    # environment would refuse it the key — so the failure would be confusing
    # rather than dangerous, but it would still be a reviewer nobody wrote down.
    if triggers(review) != ["issue_comment"]:
        print("  wiring: %s triggers on %s; it must be issue_comment and nothing else, or a "
              "branch can run a reviewer of its own writing" % (REVIEW_WORKFLOW, triggers(review)))
        bad += 1

    # The ask opens the comment, and nothing else starts a read. Matched as a
    # substring it spent reads on #51 and #56 — both times a comment that only
    # quoted the ask, once in the gate's own reason line pasted as evidence.
    # Held on both halves, because adding the anchor beside a loose match
    # would read as fixed and change nothing.
    anchored = "startsWith(github.event.comment.body, '%s')" % REVIEWER_ASK
    loose = "contains(github.event.comment.body, '%s')" % REVIEWER_ASK
    if anchored not in review or loose in review:
        print("  wiring: %s must start a read only on a comment that opens with '%s' — "
              "`%s`, and no `%s` beside it — or a comment quoting the ask spends a read"
              % (REVIEW_WORKFLOW, REVIEWER_ASK, anchored, loose))
        bad += 1
    if wake_on != ["workflow_call"]:
        print("  wiring: %s triggers on %s; it must be workflow_call and nothing else"
              % (WAKE_WORKFLOW, wake_on))
        bad += 1

    # THE WAKE MUST ASK AGAIN WHATEVER THE CHECK CURRENTLY SAYS. A verdict used
    # to move the gate only from red to green, so the wake re-ran the red runs
    # and that was enough. The gate keeps the worst answer a commit has been
    # given, so a second read of a commit already read clean can leave findings
    # on it, and the check must go from green to RED — by a second reviewer, as
    # on #43, or by a second ask of the one reviewer on the same commit. On 21
    # September that happened on #43 and the wake answered "no red check run —
    # nothing to re-run", leaving a stale green under a findings verdict.
    #
    # WHAT THIS GUARD IS FOR, AND WHAT IT IS NOT. It catches drift: a later
    # session narrowing the selection while tidying, which is how the defect
    # arrived. It is not tamper-proof and is not trying to be, AND THE THING IT
    # LEANED ON IS WEAKER THAN IT WAS: this said that `wake.yml` is a gate file,
    # so any edit to it needed the other vendor's cold read before it could
    # merge, and that read was what stood against a deliberate obfuscation.
    # Since 22 September 2026 there is no other vendor, so what stands there is
    # one reviewer of the same vendor as the lead, reading a diff that proposes
    # the gate judging it. That is a real weakening of this guard's backstop and
    # it is written here rather than left implied by a comment that stopped
    # being true. Codex walked through three versions of this guard by
    # rephrasing (a blacklisted operator, then bracket syntax inside `$mine`,
    # then a server-side `status=` filter and a shadowing second assignment),
    # and each pass made it better; the honest limit is written here rather
    # than left for the next reader to discover.
    #
    # It runs the selector instead of reading it: the jq program is assembled
    # the way the shell assembles it, fed runs whose right answer is known, and
    # the output compared. Run 1 is the point — completed, and SUCCEEDED.
    request = wake_request(wake)
    if request is None:
        print("  wiring: cannot find what %s asks GitHub for. It is the last `runs=`, `mine=` "
              "and `ran=` assignments; if any was renamed, say what the new request is here so "
              "it can be tested" % WAKE_WORKFLOW)
        bad += 1
    else:
        endpoint, query, program = request
        if endpoint != WAKE_ENDPOINT:
            print("  wiring: %s asks GitHub at `%s`; it must ask at `%s`. A path that answers "
                  "nothing leaves the check never asked again" % (WAKE_WORKFLOW, endpoint,
                                                                  WAKE_ENDPOINT))
            bad += 1
        # Checked before the jq test, because a parameter that narrows the
        # answer server side is invisible to any test of the jq that follows it.
        if query != WAKE_QUERY:
            print("  wiring: %s asks GitHub for %s; it must ask for exactly %s. A `status` here "
                  "filters by conclusion server side, and a smaller `per_page` returns too few "
                  "runs to find the check among them — either way the successful runs never "
                  "reach the jq below, and a verdict turning the gate red never reaches the "
                  "check" % (WAKE_WORKFLOW, dict(sorted(query.items())),
                             dict(sorted(WAKE_QUERY.items()))))
            bad += 1
        try:
            out = subprocess.run(["jq", "-r", program], input=json.dumps(WAKE_RUNS),
                                 capture_output=True, text=True)
        except OSError as e:
            # Fail closed. An untested selector is the thing being guarded against.
            print("  wiring: jq is needed to test what %s re-runs, and could not be run (%s)"
                  % (WAKE_WORKFLOW, e))
            bad += 1
        else:
            picked = [int(x) for x in out.stdout.split()] if out.returncode == 0 else None
            if picked is None:
                print("  wiring: the selection in %s is not valid jq — %s"
                      % (WAKE_WORKFLOW, out.stderr.strip().splitlines()[:1]))
                bad += 1
            elif sorted(picked) != WAKE_PICKS:
                missing = [r for r in WAKE_PICKS if r not in picked]
                print("  wiring: the selection in %s picks %s, and must pick %s. Missing %s. "
                      "Run 1 is a completed check run that SUCCEEDED: drop it and a verdict "
                      "turning the gate red never reaches the check, which is the stale green "
                      "of #43" % (WAKE_WORKFLOW, sorted(picked), WAKE_PICKS, missing or "nothing"))
                bad += 1

    # A WAKE THAT COULD NOT DO ITS JOB MUST SAY SO. The selector above decides
    # WHICH runs are re-run; this decides what happens when GitHub will not
    # answer at all. Both reads and the re-run POST have each been written here
    # with their failure suppressed, and each time the step exited 0 having done
    # nothing: the check was never asked again, no one was told, and a green
    # that a verdict should have turned red stayed mergeable.
    #
    # This one runs the step. A stub `gh` on PATH fails at one chosen call, the
    # step's own shell executes against it, and its exit status is the whole
    # assertion — so `|| echo ""`, `|| true`, `; true` and `set +e` are all the
    # same event and none of them has a spelling to hide behind. That is the
    # answer to a claim made on #44 and wrong: that this class could only ever
    # be grepped for. It could not be grepped for. It can be run.
    script = wake_script(wake)
    if script is None:
        print("  wiring: cannot take the shell out of %s to test it. It must be one `run: |` "
              "block with no `${{ }}` left in it, because anything else means running something "
              "other than what the runner runs" % WAKE_WORKFLOW)
        bad += 1
    else:
        for what, env, must_fail in SWALLOW_CASES:
            status, broke = swallow_verdict(script, env)
            if broke is not None:
                print("  wiring: the step in %s %s" % (WAKE_WORKFLOW, broke))
                bad += 1
                break
            if (status != 0) != must_fail:
                if must_fail:
                    print("  wiring: in %s, when %s, the step exits 0. A wake that could not ask "
                          "the check again must be RED where someone sees it — exiting 0 here is "
                          "the stale green this whole file exists to prevent, reached through the "
                          "error handler" % (WAKE_WORKFLOW, what))
                else:
                    print("  wiring: in %s, when %s, the step exits %s. It must pass: failing on "
                          "this turns every ordinary re-run race into a red wake, and a guard "
                          "that only ever demands failure proves nothing about the others"
                          % (WAKE_WORKFLOW, what, status))
                bad += 1

    # The badge's check run is not something this repository has watched GitHub
    # deliver an event for, so nothing is built on the assumption that it does.
    # The reviewer asks the gate again itself, the way #38 proved works.
    if CALLS_WAKE not in review:
        print("  wiring: %s does not call %s. Its verdict is a check run, and no listener here "
              "has ever been shown to hear one — so it must ask the gate again itself, or its "
              "read sits unseen and the check stays red until a hand re-runs it"
              % (REVIEW_WORKFLOW, WAKE_WORKFLOW))
        bad += 1

    # NOTHING MAY GROUP OR CANCEL A REVIEW. GitHub puts a run in its concurrency
    # group before the job's `if:` is evaluated, so any grouping here catches
    # every comment on the pull request, including the ones carrying no ask that
    # skip a second later. With cancel-in-progress those comments killed the read
    # that was running — #43, run 35587070648, cancelled forty seconds in by a
    # stand-down note. Without it they still displace a queued ask, because
    # GitHub keeps one pending run per group and replaces it with the newest:
    # Codex's P2 on 0c3df8a. Either way a visible ask yields no verdict and the
    # gate says `unread` without telling anyone a read was lost.
    #
    # So the setting is refused outright rather than one value of it. Codex's
    # other P2 on that head: a guard rejecting `cancel-in-progress: true` still
    # passes `cancel-in-progress: ${{ true }}`, which behaves identically. There
    # is no safe value, so there is no permitted line.
    for pattern, what in ((r'^\s*concurrency:', "a concurrency block"),
                          (r'^\s*cancel-in-progress:', "a cancel-in-progress setting")):
        if re.search(pattern, review, re.M):
            print("  wiring: %s has %s. Every comment enters the group before the job's `if:` "
                  "is read, so a passing remark cancels a review in flight or displaces a "
                  "queued ask, and the gate just says unread" % (REVIEW_WORKFLOW, what))
            bad += 1

    # THE DOOR. Without this line the App's private key is readable by any run on
    # any branch, and the badge is worth nothing: a branch mints an installation
    # token and writes itself a clean check run. It is one word deep in a YAML
    # file and would be the easiest thing here to tidy away by accident.
    if not USES_ENVIRONMENT.search(review):
        print("  wiring: %s does not run in the `%s` environment, so the App's private key is "
              "readable from any branch and the badge can be forged. This is the door"
              % (REVIEW_WORKFLOW, KEY_ENVIRONMENT))
        bad += 1
    if not USES_ENVIRONMENT.search(door):
        print("  wiring: %s no longer references the `%s` environment, so it proves nothing"
              % (DOOR_WORKFLOW, KEY_ENVIRONMENT))
        bad += 1
    # The proof has to be runnable on a branch, which is the whole point of it,
    # and must never fire on `pull_request` — there it would be red on every
    # ordinary pull request, presenting the correct result as a permanent
    # failure and teaching everyone to ignore it.
    if triggers(door) != ["push", "workflow_dispatch"]:
        print("  wiring: %s triggers on %s; it must be workflow_dispatch and a push to the "
              "proof branches, and nothing else" % (DOOR_WORKFLOW, triggers(door)))
        bad += 1
    if DOOR_BRANCHES not in door:
        print("  wiring: %s no longer restricts its push trigger to %s, so ordinary work would "
              "start it" % (DOOR_WORKFLOW, DOOR_BRANCHES))
        bad += 1

    # review.yml mints the badge's token scoped to this repository with checks:
    # write alone, and checks what it was granted and what it reaches before it
    # signs anything, as review-product.yml does for a product. Unscoped, the
    # token carried every permission the App holds on every repository it is
    # installed on. The request was rehearsed on main first (door.yml, run
    # 35870516404) and these lines are its regression test (#66's step two).
    lost = read_faults(review)
    if lost:
        print("  wiring: %s must stop its read in time to sign that it did not read, and say why; "
              "it has lost %s" % (REVIEW_WORKFLOW, "; ".join(lost)))
        bad += 1
    lost = class_faults(review, REVIEW_WORKFLOW)
    if lost:
        print("  wiring: %s must read a change at the effort its class names, and give any "
              "change the selection its class names, never every file; it has lost %s"
              % (REVIEW_WORKFLOW, "; ".join(lost)))
        bad += 1

    lost = review_mint_faults(review)
    if lost:
        print("  wiring: %s must mint the badge's token scoped to this repository with checks: "
              "write alone, and check the grant and the reach; it has lost %s"
              % (REVIEW_WORKFLOW, "; ".join(lost)))
        bad += 1

    # The check run's name and its conclusions live in two files — the workflow
    # writes them, this one reads them — and that is the one duplication this
    # design could not avoid. So they are held against each other rather than
    # trusted: every conclusion review.yml can write is fed to the matcher that
    # has to accept it. Change either file alone and the build says so, rather
    # than the gate quietly ceasing to recognise its own reviewer.
    if ('name=%s' % REVIEWER_CHECK) not in review and ('"%s"' % REVIEWER_CHECK) not in review:
        print("  wiring: %s does not name its check run `%s`, which is the only name this gate "
              "reads" % (REVIEW_WORKFLOW, REVIEWER_CHECK))
        bad += 1
    written = sorted(set(re.findall(r'^\s*conclusion=([a-z_]+)\s*$', review, re.M)))
    fake_head = "090e429a31cd5f0b2e4d7a1c9b8e6f4d2a1c3b5e"
    got = dict((c, check_run_verdict(
        {"app": {"id": REVIEWER_APP_ID}, "name": REVIEWER_CHECK, "head_sha": fake_head,
         "status": "completed", "conclusion": c}, fake_head)) for c in written)
    want = {"success": CLEAN, "failure": FINDINGS, "neutral": None}
    if got != want:
        print("  wiring: %s writes the conclusions %s, which this gate reads as %s — it must "
              "write exactly one clean (success), one findings (failure) and one that is no "
              "verdict at all (neutral)" % (REVIEW_WORKFLOW, written, got))
        bad += 1

    # "Read the code, write one check run and one comment, nothing else" is the
    # whole of what this reviewer promises, and a command-line binary with a tool
    # surface is a much larger thing to promise it of than a single HTTP call
    # would be. So the flags that make it true are checked rather than intended:
    # a later session tidying one of them away is the likeliest way this quietly
    # becomes a reviewer that can run commands on a hostile diff's say-so.
    for flag, why in (('--tools ""', "every built-in tool would be back on"),
                      ("--restricted", "it would read this repository's own settings files"),
                      ("--strict-mcp-config", "it could pick up MCP servers from elsewhere"),
                      (READ_MODEL, "it would not read with the model the registry names for the role"),
                      (READ_EFFORT, "it would not read at the effort its change's class names")):
        if flag not in review:
            print("  wiring: %s no longer passes %s — %s" % (REVIEW_WORKFLOW, flag, why))
            bad += 1

    # The reviewer's own tool is pinned to one version and installed in a step
    # holding no secret. Unpinned, a read ran whatever the registry published
    # last; installed beside the reviewer's key, a bad release's install
    # script ran next to the Chairman's credential. Held for EVERY secret, not
    # the one that raised it (#65's first read): the App's signing key sits two
    # steps up, and beside it an install script could sign any verdict. A step
    # holds a secret when it names one or the installation token the badge
    # mints; and no secret may sit above the steps, where every step inherits it.
    pins = re.findall(r"npm install -g @anthropic-ai/claude-code@(\d+\.\d+\.\d+)\b", review)
    loose = re.findall(r"npm install[^\n]*@anthropic-ai/claude-code(?!@\d)", review)
    holds = re.compile(r"secrets\.|steps\.badge\.outputs\.token")
    above, _, rest = review.partition("\n    steps:\n")
    beside = [s for s in re.split(r"\n\s*- name: ", rest) if "npm install" in s and holds.search(s)]
    if len(pins) != 1 or loose or beside or holds.search(above):
        print("  wiring: %s must install the reviewer's tool once, pinned to an exact version "
              "(npm install -g @anthropic-ai/claude-code@X.Y.Z), in a step that holds no "
              "secret, with no secret set above the steps — unpinned, a read runs whatever the "
              "registry published last, and beside a secret its install script runs next to "
              "the Chairman's credential or the App's signing key" % REVIEW_WORKFLOW)
        bad += 1

    # Codex's P1 on #38, accepted in full: the brief was read from the pull
    # request's own head, so a proposer could edit AGENTS.md to instruct the
    # reviewer to answer clean. It is read from the protected branch instead, and
    # the pages under review reach the model as data in the user turn. That
    # distinction is the whole fix, and it is one `git show` away from being
    # undone.
    if "origin/${{ github.event.repository.default_branch }}:AGENTS.md" not in review:
        print("  wiring: %s no longer reads the brief from the protected branch. Read from the "
              "head, a pull request can write its own reviewer's instructions — Codex's P1 on "
              "#38" % REVIEW_WORKFLOW)
        bad += 1

    # The diff is read against the protected branch's tip, and the pull
    # request's base is not fetched at all. #34's route: a head read clean
    # against a base that already carries the change being judged, then
    # retargeted to main, stays clean — the badge's run is on the head, and it
    # judged the wrong comparison. Both halves are held, because a base fetched
    # and unused is one edit from being the comparison again.
    against_main = ('git diff "origin/${{ github.event.repository.default_branch }}...'
                    '${{ steps.head.outputs.sha }}"')
    if against_main not in review or ".base.sha" in review:
        print("  wiring: %s must read the diff against the protected branch's tip — `%s` — and "
              "never fetch the pull request's base, or a head read clean against another base "
              "stays clean after a retarget to main (#34)" % (REVIEW_WORKFLOW, against_main))
        bad += 1

    if not bad:
        # The route count that stood here was `len(set(app_id is None for ...))` —
        # a leftover from when a reviewer could answer by a login or by an App,
        # and an opaque way of saying "1" once only one of those is allowed.
        # `_check_routes` now refuses any entry without an app_id, so the route
        # is one by construction and is named rather than counted.
        print("ok: the gate counts %d reviewer(s), each answering only as a check run it signed, "
              "each read reaching the check by a route that can actually fire; the reviewer runs "
              "only from the default branch, its key sits behind the `%s` door, and the wake's "
              "own shell was run against a failing GitHub in %d case(s) and went red in every "
              "one that must"
              % (len(REVIEWERS), KEY_ENVIRONMENT, len(SWALLOW_CASES)))
    return bad


# ---------------------------------------------------------------------------
# THE PRODUCT REVIEWER. His ruling, 23 September 2026: "Sonnet reviewer for
# Hemz OS. Port the reviewer badge from how-we-build into this repo's review
# gate and retire Codex here." A product is private, and on GitHub Free a
# private repository's environment protection is no boundary, so its pull
# requests are read from here and signed there (decision 0002, C; decision
# 0004's "one reviewer workflow in the public rulebook, one protected App
# credential, taking target repo, pull request and exact head SHA as inputs").
#
# It is a second file rather than a second trigger on review.yml, so that a
# route which has never run cannot stop the one that works. What makes that
# safe is below: everything review.yml is held to that is not about this
# repository's own pull requests, the product file is held to as well, and the
# lines the two must say identically are compared, not trusted. A product
# gains nothing here by being named; it gains a read by being on the file's
# list, which must name only products this README lists.
PRODUCT_WORKFLOW = ".github/workflows/review-product.yml"
PRODUCT_SCOPE = ('{repositories: [$r], permissions: {contents: "read", pull_requests: "write", '
                 'checks: "write"}}')
PRODUCT_BRIEF = 'g show "origin/$MAIN:AGENTS.md" > "$t/brief.txt"'
PRODUCT_DIFF = 'g diff "origin/$MAIN...$SHA" > "$t/diff.txt"'
PRODUCT_HEAD = ('[ "$head" = "$SHA" ]', '[ "$fetched" = "$SHA" ]')
PRODUCT_REACH = ('"https://api.github.com/installation/repositories"', 'if [ "$reach" != "$REPO" ]; then')
# What the token was granted, checked against exactly what was asked for
# (#68's twelfth read), in that order: wanted, then read from GitHub's answer.
PRODUCT_GRANT = ("""want='{"checks":"write","contents":"read","pull_requests":"write"}'""",
                 """granted=$(jq -cS '(.permissions // {}) | del(.metadata)' "$RUNNER_TEMP/mint.json")""",
                 'if [ "$granted" != "$want" ]; then')
# The badge's own token, scoped as review-product.yml's is, to the one thing it
# does: write the verdict's check run here. Held in order: the request, the
# post that sends it, the grant wanted and checked, and the reach checked.
REVIEW_SCOPE = '{repositories: [$r], permissions: {checks: "write"}}'
REVIEW_MINT = ("""body=$(jq -cn --arg r "${GITHUB_REPOSITORY#*/}" '%s')""" % REVIEW_SCOPE,
               '"https://api.github.com/app/installations/$inst/access_tokens" -d "$body"',
               """want='{"checks":"write"}'""",
               PRODUCT_GRANT[1],
               PRODUCT_GRANT[2],
               PRODUCT_REACH[0],
               'if [ "$reach" != "$GITHUB_REPOSITORY" ]; then')


def review_mint_faults(review):
    """The lines of review.yml's scoped mint that are missing, or out of order."""
    lost, at = [], 0
    for line in REVIEW_MINT:
        i = review.find(line, at)
        if i < 0:
            lost.append("`%s`" % line)
        else:
            at = i + len(line)
    return lost


# Each must turn the hold red on the real review.yml, or the hold is decoration.
REVIEW_LOOSENINGS = (
    ("the token unscoped", lambda t: t.replace(REVIEW_SCOPE, "{}", 1)),
    ("the request never sent", lambda t: t.replace(' -d "$body"', "", 1)),
    ("a wider grant wanted", lambda t: t.replace(REVIEW_MINT[2], REVIEW_MINT[2].replace('"checks":"write"', '"checks":"write","contents":"write"'), 1)),
    ("the grant taken on trust", lambda t: t.replace(REVIEW_MINT[3], "granted=$want", 1)),
    ("the grant printed, not checked", lambda t: t.replace(REVIEW_MINT[4], "if false; then", 1)),
    ("the reach never asked", lambda t: t.replace(REVIEW_MINT[5], '"https://api.github.com/"', 1)),
    ("the reach printed, not checked", lambda t: t.replace(REVIEW_MINT[6], "if false; then", 1)),
)


def _check_review_loosenings():
    """Every loosening above must turn review.yml's mint hold red on the real file."""
    try:
        review = _read(REVIEW_WORKFLOW)
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    bad = 0
    if review_mint_faults(review):
        return 1  # the wiring check says what; a loosened copy proves nothing here
    for what, loosen in REVIEW_LOOSENINGS:
        changed = loosen(review)
        if changed == review:
            print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against the "
                  "file as it stands, or it proves nothing" % (what, REVIEW_WORKFLOW))
            bad += 1
        elif not review_mint_faults(changed):
            print("  wiring: %s with %s passes the mint hold — the guard for it is gone"
                  % (REVIEW_WORKFLOW, what))
            bad += 1
    if not bad:
        print("ok: each of %d loosenings of %s's scoped mint was applied to the real file and "
              "refused" % (len(REVIEW_LOOSENINGS), REVIEW_WORKFLOW))
    return bad


PRODUCT_NAMES = ('--arg name "%s"' % REVIEWER_CHECK, '"$REVIEWER_APP_ID" "%s"' % REVIEWER_CHECK)
PASTED_INPUT = re.compile(r"^\s+[A-Z_]+: \$\{\{ inputs\.[a-z_]+ \}\}\s*$")
# One read of a pull request at a time, never cut off (decision 0013). The group
# line is the one place an input is named outside a variable, in a key GitHub
# reads and no shell does, so it is the one line PASTED_INPUT does not refuse.
PRODUCT_GROUP = "  group: review-product-${{ inputs.repo }}-${{ inputs.pr }}"
PRODUCT_CONCURRENCY = "concurrency:\n" + PRODUCT_GROUP + "\n  cancel-in-progress: false\n"
XTRACE = re.compile(r"\bset\s+-\w*x|\bxtrace\b")
TOOL_PIN = r"npm install -g @anthropic-ai/claude-code@(\d+\.\d+\.\d+)\b"
SCHEMA = re.compile(r"^\s*schema='([^']*)'\s*$", re.M)
# What the model is asked for (decision 0014, position C): findings, each with a
# severity and a text, and a review. Never a verdict: model-registry/ask.py's
# derive() makes the verdict from the findings, for either caller.
FINDINGS_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["findings", "review"],
    "properties": {
        "findings": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["severity", "text", "files"],
            "properties": {"severity": {"type": "string", "enum": ["blocking", "advisory", "needs-context"]},
                           "text": {"type": "string"},
                           # A read short of context names what it needed here (decision 0014, F(2)).
                           "files": {"type": "array", "items": {"type": "string"}}}}},
        "review": {"type": "string"}}}
CEILING = re.compile(r'"\$bytes" -gt (\d+)')
TIMEOUT = re.compile(r"^\s*timeout-minutes:\s*(\d+)\s*$", re.M)
# The clean-up (#68's seventh read): whatever happened, a check run the job
# opened and never signed is closed as a read that did not happen, a close that
# did not take turns the step red, and the token is revoked. Held as whole lines
# inside that one step, since the file revokes a token elsewhere too, and a line
# found anywhere would pass a clean-up that had lost it.
PRODUCT_CLEANUP = "Leave nothing open"
PRODUCT_CLEANUP_LINES = (
    "if: always()",
    "TOKEN: ${{ steps.badge.outputs.token }}",
    "RUN: ${{ steps.open.outputs.id }}",
    "SIGNED: ${{ steps.sign.outcome }}",
    'if [ -z "${TOKEN:-}" ]; then',
    'if [ -n "${RUN:-}" ] && [ "$SIGNED" != "success" ]; then',
    """jq -n '{status:"completed", conclusion:"neutral",""",
    'if [ "$code" = "200" ]; then',
    "left_open=yes",
    """code=$(curl -sS -o /dev/null -w '%{http_code}' -X DELETE -H "Authorization: token $TOKEN" \\""",
    '-H "Accept: application/vnd.github+json" "https://api.github.com/installation/token") || '
    'code="unreachable"',
)
PRODUCT_CLEANUP_LAST = '[ "$left_open" = no ]'


def _step_span(text, name):
    """Where the step called `name` sits: from its `- name:` line to the next step's."""
    m = re.search(r"^([ ]*)- name: %s[ ]*$" % re.escape(name), text, re.M)
    if not m:
        return None
    after = re.compile(r"^%s- name: " % m.group(1), re.M).search(text, m.end())
    return m.start(), after.start() if after else len(text)


def _in_step(text, name, old, new):
    """The text with the first `old` inside the named step, and only there, made `new`."""
    span = _step_span(text, name)
    if not span:
        return text
    start, end = span
    return text[:start] + text[start:end].replace(old, new, 1) + text[end:]


def _without_step(text, name):
    """The text with the named step taken out whole."""
    span = _step_span(text, name)
    return text[:span[0]] + text[span[1]:] if span else text


def _moved_step(text, name, before):
    """The text with the named step taken out and put back just ahead of the step `before`."""
    span = _step_span(text, name)
    if not span or not _step_span(text, before):
        return text
    step = text[span[0]:span[1]]
    rest = text[:span[0]] + text[span[1]:]
    at = _step_span(rest, before)[0]
    return rest[:at] + step + rest[at:]


def _block(text, first, last, keep_comments=True):
    """The stripped lines from the first matching `first` to the next `last`."""
    lines = [l.strip() for l in text.splitlines()]
    if not keep_comments:
        lines = [l for l in lines if l and not l.startswith("#")]
    try:
        start = next(i for i, l in enumerate(lines) if first(l))
        end = next(i for i, l in enumerate(lines) if i > start and last(l))
    except StopIteration:
        return None
    return lines[start:end + 1]


def _standing(text):
    """The standing instruction a reviewer is given, as the lines that echo it."""
    return _block(text, lambda l: l.startswith('echo "You are the independent reviewer'),
                  lambda l: "say in the review that it tried." in l)


def _jwt(text):
    """The App's JWT, signed: from writing the key to the token it makes.

    From the write, not the helper: the line where a secret becomes the key the
    signature uses is held with the rest (#69's first read, on door.yml's copy).
    """
    return _block(text, lambda l: l.endswith('> "$key"'),
                  lambda l: l == 'jwt="$hdr.$pl.$sig"', keep_comments=False)


def _call(text):
    """Every flag the reviewer is called with, one per line, in order.

    The system prompt's flag is kept without its argument: each file reads the
    prompt from where it keeps it, and that path is all that may differ.
    """
    lines = [l.strip() for l in text.splitlines()]
    try:
        start = next(i for i, l in enumerate(lines) if re.search(r"(^|\s)claude -p \\$", l))
    except StopIteration:
        return None
    flags = []
    for line in lines[start + 1:]:
        if not line.startswith("--"):
            break
        flags.append("--system-prompt" if line.startswith("--system-prompt ") else line)
    return flags or None


# THE READ STOPS IN TIME TO SAY SO, AND SAYS WHY. #73's second read, run
# 35925225489, ran into the job's 30 minutes: the job was cancelled, nothing was
# signed, and the pull request just looked unread. A read that failed any other
# way said "the run log says which", and the log did not (#47, run 35773558213;
# #56, run 35788659651). So each reviewer bounds its call inside the step and
# carries `why()`'s reason to the check run. The bound is minute `limit` OF THE
# JOB, counted from the first step's `started`, not from the read's own start
# (#76's first read): time the steps before it spend comes out of the read, and
# the minutes after it are left for the verdict to be signed. `why()` and the
# deadline are run here, not read: each way a read can end below must be named,
# on one line, or the step has lost it.
READ_CALL = 'timeout --kill-after=60s "${2}s" env -u "$drop" claude -p \\'
READ_LIMIT = re.compile(r"^\s*limit=(\d+)\s*$", re.M)
READ_MARGIN = 5
READ_START = 'echo "started=$(date +%s)" >> "$GITHUB_OUTPUT"'
READ_LEFT = 'left=$(( STARTED + limit * 60 - $(date +%s) ))'
# (what the steps before the read did, how long ago the job started or what was
# recorded, whether the read may begin). `limit` is the same in both files.
DEADLINE_CASES = (
    ("the job has just started", 0, True),
    ("the steps before ran to minute 20", 20 * 60, True),
    ("they ran to within a minute of the deadline", 50 * 60 - 30, False),
    ("they ran past it", 60 * 60, False),
    ("no start was recorded", "", False),
    ("the start is not a number", "1+1", False),
    # Unchecked, a word is an unset variable to the arithmetic, and the step
    # dies on it before it can say why.
    ("the start is a word", "soon", False),
)
READ_FAIL = """printf 'why=%s\\n' "$(printf '%s' "$1" | tr -d '\\r\\n')" >> "$GITHUB_OUTPUT\""""
READ_WHY = ("WHY: ${{ steps.read.outputs.why }}", 'title="Did not read: $WHY${SPENT:+ ($SPENT)}"')
# (how the read ended, its stderr, its answer, what must be said). `%s` is the
# file's own limit.
WHY_CASES = (
    (124, "", "", "the read ran out of time and was stopped at minute %s of the job"),
    (137, "", "", "the read was killed, out of time or out of memory"),
    (127, "bash: claude: command not found", "", "the reviewer's tool is not installed"),
    (1, "", '{"is_error":true,"result":"Prompt is too long"}', "too long for one read"),
    (1, "API Error: 429 rate_limit_error", "", "rate-limited or overloaded"),
    (1, "", '{"is_error":true,"result":"Claude AI usage limit reached"}', "allowance is spent"),
    # #79's third read, run 36012650404: a spent session limit, in an answer
    # whose usage carries `contextWindow`. Read whole, the key said "too long".
    (1, "", '{"is_error":true,"result":"You\'ve hit your session limit \u00b7 resets 2:50pm (UTC)",'
            '"modelUsage":{"a-model":{"contextWindow":200000}}}', "allowance is spent"),
    (1, "", '{"is_error":true,"result":"boom","modelUsage":{"m":{"contextWindow":200000}}}',
     "unrecognised; 0 bytes on stderr"),
    (1, "", "not json: Prompt is too long", "too long for one read"),
    # Every string the answer holds, wherever it sits, and none of its keys
    # (#79's eleventh read): a message outside `.result` is still read.
    (1, "", '{"is_error":true,"error":{"message":"Prompt is too long"}}', "too long for one read"),
    (1, "OAuth token has expired", "", "credential was refused"),
    # A budget refusal is named as one, whatever the provider's words say of
    # credit (decision 0014, D): it parks the slice and is no model's refusal.
    (1, "", '{"is_error":true,"subtype":"budget_refused","result":"budget refused: no credit"}', "budget refused"),
    (1, "", '{"is_error":true,"subtype":"provider_limit","result":"Insufficient credits"}', "budget refused"),
    # A provider's refusal says why, on one line (his ruling, 6 October 2026: GLM
    # refused #154's read in a second and the reason was lost).
    (1, "", '{"is_error":true,"subtype":"http_error","result":"HTTP 400 from openrouter: max_tokens is too large"}',
     "the provider refused the read: HTTP 400 from openrouter: max_tokens is too large"),
    (1, "", '{"is_error":true,"subtype":"http_error","result":"HTTP 404 from openrouter:\\nno endpoint\\nverdict=clean"}',
     "the provider refused the read: HTTP 404 from openrouter:no endpointverdict=clean"),
    # A malformed answer says which rule it broke, whatever stderr holds.
    (0, "warning: 429 credit", '{"is_error":true,"subtype":"malformed","result":"unknown severity"}',
     "the read answered 'malformed': unknown severity"),
    (0, "", '{"is_error":true,"subtype":"malformed","result":"missing\\nverdict=clean"}',
     "the read answered 'malformed': missingverdict=clean"),
    (0, "", '{"subtype":"error_max_turns"}', "the read answered 'error_max_turns'"),
    # A subtype is the tool's to write, and the reason is written to
    # $GITHUB_OUTPUT: a line break in it would be a second output of its own.
    (0, "", '{"subtype":"x\\nverdict=clean"}', "the read answered 'xverdictclean'"),
    (1, "", "", "unrecognised; 0 bytes on stderr"),
)


def _why(text):
    """`why()`, as the stripped lines that define it."""
    return _block(text, lambda l: l == "why() {", lambda l: l == "}")


def why_says(block, limit, rc, err, out, ledger=None):
    """Run `why()` as a read that ended so would, with the job's ledger if given. (exit status, what it said)."""
    with tempfile.TemporaryDirectory() as d:
        paths = {"err": os.path.join(d, "err.txt"), "out": os.path.join(d, "resp.json")}
        for key, body in (("err", err), ("out", out)):
            with open(paths[key], "w", encoding="utf-8") as f:
                f.write(body)
        e = dict(os.environ, rc=str(rc), limit=str(limit), **paths)
        if ledger is not None:
            paths["ledger"] = os.path.join(d, "attempts.jsonl")
            with open(paths["ledger"], "w", encoding="utf-8") as f:
                f.write("".join(json.dumps(ev) + "\n" for ev in ledger))
            e.update(ledger=paths["ledger"], reg=os.path.abspath(os.path.dirname(CALLER)))
        try:
            p = subprocess.run(["bash", "-c", "set -euo pipefail\n%s\nwhy\n" % "\n".join(block)],
                               env=e, capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError) as exc:
            return None, "could not be run (%s)" % exc
        return p.returncode, p.stdout


def _deadline(text):
    """The read's deadline, as the stripped lines from `limit=` to the check on `left`."""
    return _block(text, lambda l: READ_LIMIT.match(l) is not None,
                  lambda l: l.startswith('[ "$left" -ge 60 ] || fail "'))


def deadline_says(block, started):
    """Run the deadline with `started` as the job's start. (may it read, seconds left)."""
    now = int(time.time())
    value = str(now - started) if isinstance(started, int) else started
    script = 'fail() { echo "refused: $1"; exit 3; }\n%s\necho "left=$left"\n' % "\n".join(block)
    try:
        p = subprocess.run(["bash", "-c", "set -euo pipefail\n" + script],
                           env=dict(os.environ, STARTED=value), capture_output=True, text=True,
                           timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None, None
    m = re.search(r"^left=(-?\d+)$", p.stdout, re.M)
    if p.returncode == 0 and m:
        return True, int(m.group(1))
    return (False, None) if p.returncode == 3 and "refused: " in p.stdout else (None, None)


def read_faults(text):
    """What a reviewer's read has lost of stopping in time and saying why."""
    lost = []
    calls = [l.strip() for l in text.splitlines() if "claude -p" in l]
    if calls != [READ_CALL]:
        lost.append("one call of the reviewer, as `%s`" % READ_CALL)
    job, limit = TIMEOUT.findall(text), READ_LIMIT.findall(text)
    if len(job) != 1 or len(limit) != 1 or int(limit[0]) + READ_MARGIN > int(job[0]):
        lost.append("one `limit=` at least %d minutes inside the job's one `timeout-minutes`, so "
                    "a read stopped there is still signed" % READ_MARGIN)
    read, sign = _step_span(text, "Read it"), _step_span(text, "Sign the verdict")
    if not read or READ_FAIL not in text[read[0]:read[1]]:
        lost.append("`%s` in the read" % READ_FAIL)
    # The job's start, recorded by its first step and handed to the read.
    first = re.search(r"^    steps:\n(.*?)(?=^      - name: |\Z)", text, re.S | re.M)
    first = re.search(r"^      - name: .*?(?=^      - name: |\Z)", text[first.end():], re.S | re.M) \
        if first else None
    first_id = re.search(r"^        id: (\w+)\s*$", first.group(0), re.M) if first else None
    if not first_id or READ_START not in first.group(0):
        lost.append("`%s` in the job's first step, which has an id" % READ_START)
    elif not read or ("STARTED: ${{ steps.%s.outputs.started }}" % first_id.group(1)) \
            not in text[read[0]:read[1]]:
        lost.append("`STARTED: ${{ steps.%s.outputs.started }}` handed to the read"
                    % first_id.group(1))
    if not read or READ_LEFT not in text[read[0]:read[1]]:
        lost.append("the deadline counted from the job's start (`%s`)" % READ_LEFT)
    block = _deadline(text)
    if block is None or len(limit) != 1:
        lost.append("a deadline, from `limit=` to a refusal when under a minute is left")
    else:
        for what, started, may in DEADLINE_CASES:
            ok, left = deadline_says(block, started)
            budget = int(limit[0]) * 60 - (started if isinstance(started, int) else 0)
            if ok is None or ok != may or (ok and not budget - 5 <= left <= budget):
                lost.append("a deadline that %s the read when %s (it %s)"
                            % ("lets in" if may else "refuses", what,
                               "could not be run" if ok is None else
                               "gave it %ss" % left if ok else "refused it"))
    for line in READ_WHY:
        if not sign or line not in text[sign[0]:sign[1]]:
            lost.append("`%s` where the verdict is signed" % line)
    block = _why(text)
    if block is None:
        lost.append("a `why()` naming the reason")
    elif len(limit) == 1:
        for rc, err, out, words in WHY_CASES:
            want = words % limit[0] if "%s" in words else words
            status, said = why_says(block, limit[0], rc, err, out)
            if status != 0 or want not in said or said.count("\n") != 1:
                lost.append("`why()` saying %r, on one line, when the read exits %d (it said %r)"
                            % (want, rc, said))
        # A PARK THAT SENT NOTHING SAYS SO, in the words product-reads/reads.py reads as
        # no read at all, so it is asked again without `again` (9 October 2026); one
        # whose job sent a request never does, and which limit refused it leads.
        spec = importlib.util.spec_from_file_location("reads_for_why", READS)
        reads = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reads)
        refusal = json.dumps({"is_error": True, "subtype": "budget_refused", "result": "budget refused: the weekly "
                              "limit, REVIEW_CASH_WEEKLY, admits no read now: this request would pass it"})
        for what, sent in (("a job that sent nothing", False), ("a job whose earlier request was sent", True)):
            ledger = [{"attempt": "1", "event": "open", "billing": "cash"},
                      {"attempt": "1", "event": "close", "outcome": "x", "sent": sent, "settled": True}]
            status, said = why_says(block, limit[0], 1, "", refusal, ledger)
            title = "Did not read: " + said.strip()
            if status != 0 or title.startswith(reads.FREE) == sent \
                    or "REVIEW_CASH_WEEKLY, admits no read now" not in said or not said.startswith("budget refused"):
                lost.append("`why()` on a budget park for %s, saying %s and which limit refused it (it said %r)"
                            % (what, "nothing spent" if not sent else "no such thing", said))
    return lost


# Each must turn the hold red on both reviewers' files, or the hold is decoration.
READ_LOOSENINGS = (
    ("the read unbounded", lambda t: t.replace(READ_CALL, "claude -p \\", 1)),
    ("a read the job cuts off first", lambda t: t.replace("          limit=50\n", "          limit=53\n", 1)),
    ("no limit set", lambda t: t.replace("          limit=50\n", "", 1)),
    ("a time-out not named", lambda t: _in_step(t, "Read it", 'if [ "$rc" -eq 124 ]; then', 'if [ "$rc" -eq 125 ]; then')),
    ("a missing tool not named", lambda t: _in_step(t, "Read it", 'elif [ "$rc" -eq 127 ]; then', 'elif false; then')),
    ("a reason that can break a line", lambda t: _in_step(t, "Read it", "| tr -cd 'a-z_' ||", "||")),
    ("the reason never recorded", lambda t: _in_step(t, "Read it", READ_FAIL, "true")),
    ("the reason never passed on", lambda t: _in_step(t, "Sign the verdict", READ_WHY[0], "WHY: none")),
    ("the reason kept from the verdict", lambda t: _in_step(t, "Sign the verdict", READ_WHY[1], 'title="Did not read"')),
    ("a park that spent called free", lambda t: _in_step(t, "Read it", 'record unsent "${ledger:-}" 2> /dev/null && echo', 'record unsent "${ledger:-}" 2> /dev/null; echo')),
    ("a free park not called free", lambda t: _in_step(t, "Read it", '&& echo ", nothing spent"', '&& echo ""')),
    ("the deadline from the read's own start", lambda t: t.replace(READ_LEFT, "left=$(( limit * 60 ))", 1)),
    ("a read begun with no time left", lambda t: t.replace('[ "$left" -ge 60 ] || fail', '[ "$left" -ge -9999 ] || fail', 1)),
    ("a start that is not checked", lambda t: _in_step(t, "Read it", '[[ "${STARTED:-}" =~ ^[0-9]+$ ]] || fail', "true || fail")),
    ("no start recorded", lambda t: t.replace("          " + READ_START + "\n", "", 1)),
    ("the start never handed on", lambda t: t.replace("outputs.started }}", "outputs.begun }}", 1)),
)


def _check_read_loosenings():
    """Every loosening above, applied to each reviewer's real file, must be refused."""
    bad = 0
    for path in (REVIEW_WORKFLOW, PRODUCT_WORKFLOW):
        try:
            text = _read(path)
        except OSError as e:
            print("  wiring: %s" % e)
            return 1
        if read_faults(text):
            return 1  # the wiring checks say what; a loosened copy proves nothing here
        changes = [(what, loosen(text)) for what, loosen in READ_LOOSENINGS]
        said = iter(fanned([functools.partial(read_faults, c) for _, c in changes if c != text]))
        for what, changed in changes:
            if changed == text:
                print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against "
                      "the file as it stands, or it proves nothing" % (what, path))
                bad += 1
            elif not next(said):
                print("  wiring: %s with %s passes the read hold — the guard for it is gone"
                      % (path, what))
                bad += 1
    if not bad:
        print("ok: each reviewer's read stops at a minute of its job, counted from the job's "
              "first step and at least %d inside its limit, and names why it did not read; the "
              "deadline was run in %d case(s) and `why()` in %d, and each of %d loosenings of each "
              "file was refused" % (READ_MARGIN, len(DEADLINE_CASES), len(WHY_CASES),
                                    len(READ_LOOSENINGS)))
    return bad


# THE CLASS A CHANGE IS READ AT, AND WHAT A READ OF IT IS GIVEN. #77's reads
# ran out of time twice at max, each preloading every file in this repository
# (#70's slice 2), and decision 0005 kept max for the risky classes alone,
# until his ruling of 28 September 2026 put every read at max: the class now
# picks the role, and so the model and the effort the registry gives it. So
# each reviewer works out a class from the diff it reads: `words` when every
# file the change touches is a page, `code` otherwise, and `risky` when any
# file it touches is in one of the six risky classes. The brief, AGENTS.md at
# any depth, is never a page: it instructs the reviewer or an agent, so a change
# to it changes a reader. Nor are the pages whose words are law here:
# HOW-WE-BUILD.md and CHARTER.md at the root (twice on 9 September a trim
# weakened what the operating page required, and a reader caught it where no
# machine could: #79's first read), RICH-DATA.md's data rules, the capped
# screen law in library/hypersolid.md (#79's third read), and a product's PRODUCT.md and
# design/CONSTITUTION.md (#79's fourth and sixth reads). Nor is anything in a
# dot-directory, where .github and .claude keep settings and agents'
# instructions whatever their extension.
# The README and the library are pages again (decision 0008's PR 0): since #102
# the README is a map and the library one topic a page, and #102's own
# words-only change, read as code, was handed every file, 528,728 bytes. The list splits renames, so a script renamed to a page is still a script, and is
# NUL-separated, so no name is read as two. It is written to a file first, so a
# list that cannot be made stops the step: read through `< <(...)` it failed
# unseen and read as no change at all, which is pages. The block is run, not read, against
# the changes below, from its first line to the one output that hands the
# effort to the read, so any line added inside it is run too.
#
# RISKY, BY NAME (#86). The six classes decision 0005 and the operating page's
# step 5 name are read by reviewer-risky, and ordinary code by reviewer-main with
# everything it was given before. A file is risky by its path, lower-cased, so
# a name's case cannot hide it: the gate's own files and anything under
# .github, CI and its scripts, whatever their extension, then, for anything
# that is not a page, a name that says
# pricing, live data or schema, sign-in or permissions, a public trust boundary
# (every endpoint under an `api/` is one: it is where the internet meets the
# data), or deploy and release (every script, and what a build installs). A
# page is never risky by its name except those named below: a screen
# spec called garment-pricing.md is
# words about pricing, and the diff shows what it says. The names are a rule,
# not a proof, so an ordinary read is told it was not read as risky, and a reader
# that finds a risky change the names missed says so as a finding — which
# puts the name in this list. Replayed before it merged, on the files each
# merged pull request touched: of Hemz OS's last 72, 46 read risky and 26
# ordinary; of this repository's last 57, 28 risky and 29 ordinary.
# RARE (his ruling, 9 October 2026, decision 0019: "opus 5.5 at hight effort
# only for rare risky cases"). The list holds the six classes and decision
# 0008's two prerequisites (personal data, secrets) and nothing else, so a
# name that is none of them came off when the risky role moved to
# Opus: the brief, AGENTS.md, which the reviewer reads from main whatever a
# head says and which is a reader's words, not the gate; and every
# dot-directory but .github, Claude's settings (permissions and hooks) and
# .vercel's project link (release). A brief, a skill or an agent's
# instructions are read as code by reviewer-main. Replayed on this
# repository's last 20 merged pull requests, it moved none: 18 read risky,
# each for a gate file it touched.
# Six pages are risky by name: library/deploy.md, which every product's deploy
# is built from, put here by the finding #226's first read left on it (16
# October 2026), as the rule above says a missed risky change is;
# library/project-instructions.md, whose templates carry the standing
# permissions every Project installs, by #302's first read (3 November 2026);
# library/consultant.md, which sets what the consultant may write on GitHub,
# by #331's first read (4 November 2026); library/carries-sessions.md,
# which holds every product's standing permission and its clock-tool lists,
# by #354's second read (5 November 2026); library/reviewer-parking.md,
# which says what is done when the reviewer breaks and grants the emergency
# bypass, by #357's catch-up read (5 November 2026); and library/his-opener.md,
# which sets who may hold consent and what a session does when the platform
# refuses an act, by #379's first read (6 November 2026). A till is
# pricing too, as a quote and a checkout are: Hemz OS's the-till.html holds the
# Confirm guard that decides which figures may back a customer's price, and
# was read as ordinary code until Adonis80/Hemz-OS#168's first read said so
# (17 October 2026).
CLASS_FIRST = "class=words"
CLASS_RISK_FIRST = "risky=no"
CLASS_CODE = ("AGENTS.md|*/AGENTS.md|HOW-WE-BUILD.md|CHARTER.md|RICH-DATA.md|library/hypersolid.md|design/*|"
              "PRODUCT.md|.*|*/.*) class=code ;;")
CLASS_ARMS = (CLASS_CODE, "*.md) ;;", "*) class=code ;;")
RISK_CASE = 'case "${f,,}" in'
# The six classes, as the arms that name them, in the order they are tried.
# A repository's AGENTS.md is the review gate by name (#218, 24 October 2026):
# it carries the brief its reviewer reads and the live-data and deploy rules a
# read is judged by, and a change to it was read as ordinary twice
# (Adonis80/Hemz-OS#190's third read, #194's first). A class it already is,
# not a seventh (decision 0019).
RISK_GATE = ("check.sh|*/check.sh|review-gate.py|*/review-gate.py|board/build.py|library/deploy.md|library/project-instructions.md|library/consultant.md|library/carries-sessions.md|library/reviewer-parking.md|library/his-opener.md|agents.md|*/agents.md|"
             "model-registry/*|*/model-registry/*|product-reads/*|*/product-reads/*|.github/*|*/.github/*) risky=yes ;;")
RISK_PRICING = "*pric*|*payment*|*billing*|*invoice*|*checkout*|*quote*|*till*) risky=yes ;;"
RISK_DATA = ("*.sql|*migration*|*schema*|supabase/*|*/supabase/*|*backfill*|*purge*|*truncate*|"
             "*wipe*|*seed*) risky=yes ;;")
RISK_SIGN_IN = ("*auth*|*login*|*logout*|*session*|*password*|*permission*|.claude/settings*|"
                "*/.claude/settings*) risky=yes ;;")
# Decision 0008's prerequisite: customer or personal data access, export and
# deletion; secrets and credentials.
RISK_PERSONAL = ("*customer*|*personal*|*pii*|*gdpr*|*privacy*|*export*|*delet*|*erase*|"
                 "*anonymi*) risky=yes ;;")
RISK_SECRETS = "*secret*|*credential*|*token*|*.pem|*.key|*.p12|*.pfx|*.env|*.env.*) risky=yes ;;"
RISK_BOUNDARY = "api/*|*/api/*|*middleware*|*webhook*|sw.js|*/sw.js) risky=yes ;;"
RISK_RELEASE = ("*.sh|*.toml|*deploy*|*vercel.json|.vercel/*|*/.vercel/*|*dockerfile*|*package.json|*lock.json|"
                "*.lock|*lock.yaml) risky=yes ;;")
# AND IT FAILS CLOSED (decision 0008, rule 3): a file is ordinary only when its
# kind is one the list knows, and anything else — no extension, a certificate,
# a config format nobody named — is read as risky. It started at "not risky"
# and flipped only on a name, so a kind nobody had thought of was read at high.
RISK_ORDINARY = ("*.js|*.mjs|*.cjs|*.jsx|*.ts|*.tsx|*.py|*.html|*.css|*.scss|*.json|*.txt|"
                 "*.csv|*.svg|*.png|*.jpg|*.jpeg|*.gif|*.webp|*.ico|*.woff|*.woff2) ;;")
RISK_UNKNOWN = "*) risky=yes ;;"
RISK_ARMS = (RISK_GATE, "*.md) ;;", RISK_PRICING, RISK_DATA, RISK_SIGN_IN, RISK_PERSONAL,
             RISK_SECRETS, RISK_BOUNDARY, RISK_RELEASE, RISK_ORDINARY, RISK_UNKNOWN)


def risky(path):
    """Whether a file is in a risky class: the arms both reviewers try, in their order (RISK_ARMS)."""
    p = path.lower()
    for arm in RISK_ARMS:
        names, _, then = arm.partition(")")
        if any(fnmatch.fnmatchcase(p, n) for n in names.split("|")):
            return "risky=yes" in then
    return True


# The canary's check run, as `.github/workflows/canary.yml` names a plain one,
# and how far back main's commits are asked for the newest that ran.
CANARY_CHECK = "canary"
# How a skipped canary job is named: canary.yml's name expression, unevaluated.
CANARY_UNEVALUATED = "&& 'canary' ||"
CANARY_LOOKBACK = 30
# How long a push to main may go without its canary's check run before that
# silence is read as a canary that could not run.
CANARY_GRACE = 15 * 60


def machinery(paths):
    """Whether a change touches the review machinery: a gate file, or any file in a risky class.

    The canary runs after a merge that does, and the check holds every pull
    request that does while the newest canary on main is red.
    """
    return bool(touches_the_gate(paths)) or any(risky(p) for p in paths)


# WHICH CHANGES OWE A PAID READ (his approval, 29 December 2026: "Yes, I approve
# all four decisions", R-2026-12-29u in Hemz-OS RULINGS.md, draft 625,
# https://github.com/Adonis80/Hemz-OS/pull/625; the fourth: paid reads are for
# prices, customer data, logins, live releases and the safety locks themselves,
# and everything else merges on free checks). A file owes one when risky() says so,
# or when it is a lock: anything under .claude/, which holds a session's own locks,
# and the pages whose words are the locks, below. risky() alone would miss them,
# since it reads a page as ordinary but for the few it names. Which reviewer role
# reads a change is still risky()'s alone: a lock page owes a read, not the risky one.
LOCK_DIRS = (".claude/",)
LOCK_PAGES = ("HOW-WE-BUILD.md", "CHARTER.md", "RICH-DATA.md", "library/reviewer.md",
              "library/session-changeover.md", "library/changing-the-rulebook.md", "library/money.md",
              "library/model-registry.md", "library/two-stacks.md")
# GitHub lists at most this many of a pull request's files, and says nothing of the rest.
FILES_CAP = 3000
OWED_FILE = "it changes a price, customer data, a login, a live release or a safety lock"
OWED_LIST = "the list of its changed files is empty, unreadable or cut at GitHub's cap, so nothing says it is safe"
OWED_BASE = ("it is not aimed at main, or has moved on from this commit, so its file list is not what main would get: "
             "aim it at main and this check runs again")


def owes_read(path):
    """Whether a change to this one file owes a paid read."""
    p = path.lower()
    return risky(path) or p.startswith(LOCK_DIRS) or p in {name.lower() for name in LOCK_PAGES}


def read_owed(listed):
    """Why this change owes a paid read, or None. `listed`: GitHub's own entries for its changed files.

    It fails closed: only a whole list, every name in it read and none of them owing, owes nothing.
    A renamed file is judged under both its names, so a lock renamed away is still a lock changed.
    """
    if not isinstance(listed, list) or not listed or len(listed) >= FILES_CAP:
        return OWED_LIST
    names = []
    for f in listed:
        got = [f.get("filename")] if isinstance(f, dict) else [None]
        if isinstance(f, dict) and (f.get("status") == "renamed" or f.get("previous_filename") is not None):
            got.append(f.get("previous_filename"))
        if not all(isinstance(n, str) and n for n in got):
            return OWED_LIST
        names += got
    return OWED_FILE if any(owes_read(n) for n in names) else None


def lands_as_listed(pull, head):
    """Whether the pull request's file list is what main would get: aimed at main, and still at this commit.

    A pull request opened on a branch that already holds a risky change lists only the
    rest. Green on that list, then aimed at main, it would carry the risky change in
    on a green nobody earned (#34's retarget, which a read closes by reading against main).
    """
    pull = pull if isinstance(pull, dict) else {}
    return ((pull.get("base") or {}).get("ref") == "main"
            and (pull.get("head") or {}).get("sha") == head)


CLASS_RISKY = '[ "$risky" = no ] || class=risky'
# A product's marked spans (#218): the product reader asks product-reads/reads.py,
# after the names, and reads any answer but ok as risky. The rulebook marks nothing.
CLASS_MARKS = ('[ "$risky" = yes ] || python3 -I "$GITHUB_WORKSPACE/product-reads/reads.py" marked "$work" '
               '"origin/$MAIN" "$SHA" "$t/changed.txt" || risky=yes')
CLASS_ROLE = ('case "$class" in words|code) role=%s ;; *) role=%s ;; esac'
              % (ORDINARY_ROLE, RISKY_ROLE))
CLASS_OUT = 'echo "role=$role" >> "$GITHUB_OUTPUT"'
CLASS_LIST = {
    REVIEW_WORKFLOW: ('git diff -z --name-only --no-renames "origin/${{ github.event.repository'
                      '.default_branch }}...${{ steps.head.outputs.sha }}" > "$RUNNER_TEMP/changed.txt"',
                      'done < "$RUNNER_TEMP/changed.txt"'),
    PRODUCT_WORKFLOW: ('g diff -z --name-only --no-renames "origin/$MAIN...$SHA" > "$t/changed.txt"',
                       'done < "$t/changed.txt"'),
}
# The read is handed the class's role and nothing else; the effort and the
# model are resolved from the registry inside the read, never passed in.
ROLE_IN = "ROLE: ${{ steps.gather.outputs.role }}"
EFFORT_GUARD = ('case "$EFFORT" in %s) ;; *) fail "the registry set no effort a reviewer may '
                'read at" ;; esac' % REVIEW_EFFORT)
READ_EFFORT = '--effort "$effort"'
READ_MODEL = '--model "$model"'
# An ordinary read is told so, in both reviewers, and asked to say if a file it
# was shown is in a risky class after all: without it, a name the list missed
# is read by reviewer-main, not reviewer-risky, in silence. It is keyed on the
# class, never the effort, which the registry sets per role.
RISK_TOLD = ('if [ "$CLASS" != risky ]; then',
             'echo "release machinery, or the review gate, that is a finding: say which file, so its '
             'name joins the rule."')
# review.yml's pages (decisions 0014 and 0018): every change, risky or not, is
# given model-registry/context.py's selection — HOW-WE-BUILD.md, the README's
# index, each touched file, its partners both ways, the passages naming one, and
# on a code or risky read the registry; no read is given every file. What is left out is named with its size, and the reviewer is told
# so and how to ask for it: without those, a read short of a file is silent
# about it. The selector is main's, and the block is run, not read, on a
# made-up tree below, with the real selector.
CONTEXT = "model-registry/context.py"
REVIEW_SELECT = ('git show "origin/${{ github.event.repository.default_branch }}:model-registry/context.py" '
                 '> "$RUNNER_TEMP/context.py"',
                 'python3 "$RUNNER_TEMP/context.py" "$class" "$RUNNER_TEMP/changed.txt" /tmp/diff.txt /tmp/pages.txt')
PAGES_FIRST = ": > /tmp/pages.txt"
PAGES_TREE = {
    "AGENTS.md": "the brief, naming HOW-WE-BUILD.md\n",
    "CHARTER.md": "the charter\n",
    "HOW-WE-BUILD.md": "the operating page\n",
    "README.md": ("# map\n\n## Where each topic lives\n\n| `library/reviewer.md` | x |\n| `library/deploy.md` | y |\n"
                  "| `library/rulebook-files.md` | z |\n\n## Changing the rulebook\n\nIt names CHARTER.md.\n"),
    "check.sh": "echo the guard\n",
    "review-gate.py": "def read_faults():\n    pass\n\n\ndef other():\n    pass\n",
    "library/deploy.md": "Scope: x. Open when: y.\n\nIt follows HOW-WE-BUILD.md.\n",
    "library/reviewer.md": "Scope: x. Open when: y.\n",
    "library/rulebook-files.md": "Scope: x. Open when: y.\n",
    ".github/workflows/review.yml": "name: Review\n",
    "model-registry/registry.json": "{}\n",
    "juku-library/PAPER.md": "a paper naming HOW-WE-BUILD.md and library/reviewer.md\n",
}
# (class, the files the change touches, the files of PAGES_TREE it is given, whole or in part).
PAGES_CASES = (
    ("words", ["library/reviewer.md"], {"HOW-WE-BUILD.md", "README.md", "library/reviewer.md"}),
    ("words", ["README.md"], {"HOW-WE-BUILD.md", "README.md"}),
    ("words", ["library/reviewer.md", "library/deploy.md"],
     {"HOW-WE-BUILD.md", "README.md", "library/reviewer.md", "library/deploy.md"}),
    ("words", ["library/rulebook-files.md"], {"HOW-WE-BUILD.md", "README.md", "library/rulebook-files.md", "check.sh"}),
    ("words", ["library/reviewer.md.bak", "library/review"], {"HOW-WE-BUILD.md", "README.md"}),
    ("code", ["CHARTER.md"], {"HOW-WE-BUILD.md", "README.md", "CHARTER.md", "model-registry/registry.json"}),
    ("code", ["HOW-WE-BUILD.md"], {"HOW-WE-BUILD.md", "README.md", "check.sh", "library/deploy.md",
                                   "model-registry/registry.json"}),
    # A risky change is a class, never every file (decision 0018): its selection,
    # with the registry, and the gate the check runs as its partner.
    ("risky", ["check.sh"], {"HOW-WE-BUILD.md", "README.md", "check.sh", "library/rulebook-files.md",
                             "review-gate.py", "model-registry/registry.json"}),
    ("risky", ["library/reviewer.md", "x.sql"], {"HOW-WE-BUILD.md", "README.md", "library/reviewer.md",
                                                 "model-registry/registry.json"}),
)
# And the verdict says how thoroughly it was read (#79's eighth read): a clean
# read at high with pages alone must not look like one at max with everything.
# Since #86 it also says how much was read and how long the read took, so a
# slow or heavy read shows on the pull request rather than only in a log.
VERDICT_SAYS = ('title="No findings on this commit (read as $CLASS at effort $EFFORT${SPENT:+; $SPENT})"',
                'title="Advisory findings only on this commit (read as $CLASS at effort $EFFORT${SPENT:+; $SPENT})"',
                'title="Blocking findings on this commit (read as $CLASS at effort $EFFORT${SPENT:+; $SPENT})"',
                "CLASS: ${{ steps.gather.outputs.class }}", "EFFORT: ${{ steps.read.outputs.effort }}",
                "SPENT: ${{ steps.read.outputs.spent }}", "SPEND: ${{ steps.read.outputs.spend }}",
                '[ -z "${SPEND:-}" ] || printf \'\\n---\\nSpend: %s\\n\' "$SPEND" >> ')
# WHAT A READ COST, MEASURED WHERE IT HAPPENS (#86). The bytes handed to the
# model, the diff and pages with the brief, and the seconds from the call to
# its answer, recorded before a failed read is named, so a read that ran out of
# time says how much it was carrying. Each file writes its own paths.
READ_BYTES = {REVIEW_WORKFLOW: "read_bytes=$(cat /tmp/prompt.txt /tmp/system.txt | wc -c)",
              PRODUCT_WORKFLOW: 'read_bytes=$(cat "$t/prompt.txt" "$t/system.txt" | wc -c)'}
READ_BEGAN = "began=$(date +%s)"
READ_TOOK = ("took=$(( $(date +%s) - began ))",
             'echo "spent=$read_bytes bytes, $((took / 60)) min $((took % 60)) s" >> "$GITHUB_OUTPUT"')
READ_ANSWERED = '[ "$rc" -eq 0 ] || fail "$(why)"'
READ_ASK = 'ask "$ROLE" "$left" || rc=$?'
# BLOCKING OR ADVISORY (#79's ninth read, the ninth to leave only notes it said
# should not hold the change). The brief allows two rounds and then leaves a
# trade-off standing on the pull request as the CTO's call; the gate opened only
# on a read that left nothing, so no read ever ended the rounds. The reviewer
# now marks each finding, and a read whose findings are all advisory opens the
# gate as a clean one does. The reviewer decides which is which, not the
# proposer. The signing block is run, not read, on each verdict below.
SIGN_FIRST = 'if [ "$TOO_BIG" = "yes" ]; then'
# The read takes the schema's verdicts and nothing else, in both reviewers, held
# as the block itself and against the schema's own list (#80's second read): a
# file that lagged would sign a real answer "no verdict".
VERDICT_CASE = ('case "$verdict" in', "clean|advisory|blocking) ;;",
                '*) fail "the reviewer returned no verdict: $(why)" ;;', "esac")
SIGN_CASES = (("clean", "success"), ("advisory", "success"), ("blocking", "failure"),
              ("findings", "failure"), ("", "failure"), ("Advisory", "failure"))
SIGN_SPENT = "84213 bytes, 3 min 12 s"


def sign_says(block, verdict, spent=None):
    """Run the signing block on a read that answered `verdict`. (conclusion, title), or None."""
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "review.md"), "w").write("r")
        body = "\n".join(l.replace("/tmp/", d + "/").replace('"$t/', '"' + d + "/") for l in block)
        script = "set -euo pipefail\n%s\necho \"conclusion=$conclusion\"\necho \"title=$title\"\n" % body
        env = dict(os.environ, TOO_BIG="no", OUTCOME="success", WHY="", VERDICT=verdict,
                   CLASS="code", EFFORT="max")
        env.pop("SPENT", None)
        if spent is not None:
            env["SPENT"] = spent
        try:
            p = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=30,
                               env=env)
        except (OSError, subprocess.SubprocessError):
            return None
    c = re.search(r"^conclusion=(\w+)$", p.stdout, re.M)
    t = re.search(r"^title=(.*)$", p.stdout, re.M)
    return (c.group(1), t.group(1) if t else "") if p.returncode == 0 and c else None


def pages_says(block, cls, changed):
    """Run review.yml's pages block, with the real selector, on PAGES_TREE as a change of `cls` touching `changed`.

    (files given whole or in part, files named as left out, the count handed on), or None.
    """
    with tempfile.TemporaryDirectory() as d:
        tree = os.path.join(d, "tree")
        for f, body in PAGES_TREE.items():
            os.makedirs(os.path.dirname(os.path.join(tree, f)), exist_ok=True)
            open(os.path.join(tree, f), "w").write(body)
        try:
            for cmd in (["init", "-q"], ["add", "-A"],
                        ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "t"]):
                subprocess.run(["git", "-C", tree] + cmd, check=True, capture_output=True, timeout=30)
            shutil.copy(CONTEXT, os.path.join(d, "context.py"))
        except (OSError, subprocess.SubprocessError):
            return None
        with open(os.path.join(d, "changed.txt"), "wb") as out:
            out.write(b"".join(p.encode("utf-8") + b"\0" for p in changed))
        with open(os.path.join(d, "diff.txt"), "w") as out:
            out.write("".join("diff --git a/%s b/%s\n@@ -1,1 +1,1 @@\n-a\n+b\n" % (f, f) for f in changed))
        body = "\n".join(l.replace("/tmp/", d + "/") for l in block)
        script = "set -euo pipefail\ncd '%s'\nclass='%s'\n%s\n" % (tree, cls, body)
        try:
            p = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=60,
                               env=dict(os.environ, RUNNER_TEMP=d, GITHUB_OUTPUT=os.path.join(d, "out")))
            pages = open(os.path.join(d, "pages.txt"), encoding="utf-8").read()
            count = open(os.path.join(d, "out"), encoding="utf-8").read()
        except (OSError, subprocess.SubprocessError):
            return None
    if p.returncode != 0:
        return None
    marks = re.findall(r"^===== (.+) =====$", pages, re.M)
    left = {m.split(":")[0] for m in marks if m.endswith(REVIEW_LEFT_OUT.rstrip(" ="))}
    given = {re.split(r"[,:]", m)[0] for m in marks} - left
    n = re.search(r"^left_out=(\d+)$", count, re.M)
    return given, left, int(n.group(1)) if n else None


# A thinner read that needed more says so as a finding, never as a note on a
# clean read (#79's tenth read: the high path with pages alone is unproven
# until runs show it, so it fails closed rather than pass on less).
REVIEW_LEFT_OUT = "bytes, left out: not selected for this read ====="
REVIEW_COUNT = ('echo "left_out=$(grep -cE \'^===== .+: [0-9]+ bytes, left out: not selected for this read =====$\' /tmp/pages.txt || true)" >> "$GITHUB_OUTPUT"')
REVIEW_COUNT_IN = "LEFT_OUT: ${{ steps.gather.outputs.left_out }}"
REVIEW_TOLD = ('echo "This change is read as $CLASS at effort $EFFORT with a selection of the repository:"',
               'echo "severity needs-context naming eligible missing evidence under the scope below."',
               "CLASS: ${{ steps.gather.outputs.class }}")
# (the files a change touches, the class it must be read as). None is a list
# git could not make, which must stop the block rather than read as anything.
CLASS_CASES = (
    (None, None),
    ([], "words"),
    (["README.md"], "words"),
    (["library/topics/reviewer.md"], "words"),
    (["design/NOTES.md", "library/topics/reviewer.md"], "code"),
    (["docs/README.md"], "words"),
    (["docs/reviewer.md"], "words"),
    (["design/NOTES.md"], "code"),
    (["design/RUBRIC.md", "docs/reviewer.md"], "code"),
    (["design/SPEC.md"], "code"),
    (["docs/HOW-WE-BUILD.md", "docs/CHARTER.md"], "words"),
    (["a page with spaces.md"], "words"),
    (["AGENTS.md"], "risky"),
    (["HOW-WE-BUILD.md"], "code"),
    (["README.md", "CHARTER.md"], "code"),
    (["README.md", "docs/deploy-notes.md"], "words"),
    (["README.md", "library/deploy.md"], "risky"),
    (["library/project-instructions.md"], "risky"),
    (["library/consultant.md"], "risky"),
    (["library/carries-sessions.md"], "risky"),
    (["library/reviewer-parking.md"], "risky"),
    (["library/his-opener.md"], "risky"),
    (["RICH-DATA.md"], "code"),
    (["library/hypersolid.md"], "code"),
    (["design/CONSTITUTION.md", "README.md"], "code"),
    (["PRODUCT.md"], "code"),
    (["NAMES.md", "docs/guide.md"], "words"),
    (["docs/AGENTS.md"], "risky"),
    (["docs/AGENTS-NOTES.md"], "words"),
    (["README.md", "check.sh"], "risky"),
    (["review-gate.py"], "risky"),
    (["board/build.py"], "risky"),
    (["check.sh"], "risky"),
    ([".github/workflows/review.yml"], "risky"),
    ([".github/copilot-instructions.md"], "risky"),
    ([".claude/skills/steward/SKILL.md"], "code"),
    (["docs/.hidden/page.md"], "code"),
    ([".claude/settings.json"], "risky"),
    (["app/.claude/settings.local.json"], "risky"),
    ([".vercel/project.json"], "risky"),
    ([".github/scripts/notes.md"], "risky"),
    ([".gitignore"], "risky"),
    (["README.MD"], "code"),
    (["page.md.sh"], "risky"),
    (["page.md\nx.sh"], "risky"),
    (["supabase/migrations/0001_init.sql", "README.md"], "risky"),
    # Ordinary code, and pages whose names sound risky, stay ordinary.
    (["roadmap.json", "PRODUCT.md"], "code"),
    (["the-workshop.html", "hosting/queue.js"], "code"),
    (["hosting/test-orders.mjs"], "code"),
    (["design/screens/garment-pricing.md"], "code"),
    (["library/session-changeover.md"], "words"),
    (["docs/authoring.md"], "words"),
    # Pricing.
    (["hosting/pricing-core.js"], "risky"),
    (["src/Payments/refund.ts"], "risky"),
    (["billing.py"], "risky"),
    (["lib/invoice.rb"], "risky"),
    (["web/checkout.tsx"], "risky"),
    (["the-quote.html", "README.md"], "risky"),
    (["the-till.html"], "risky"),
    # Live data and schema.
    (["db/seed.sql"], "risky"),
    (["hosting/migrations/2026-09-24-add.js"], "risky"),
    (["prisma/schema.prisma"], "risky"),
    (["supabase/functions/index.ts"], "risky"),
    # Sign-in and permissions.
    (["src/auth/guard.ts"], "risky"),
    (["hosting/login.js"], "risky"),
    (["hosting/logout.js"], "risky"),
    (["hosting/session.js"], "risky"),
    (["reset-password.ts"], "risky"),
    (["permissions.json"], "risky"),
    # Public trust boundaries.
    (["hosting/api/orders.js"], "risky"),
    (["api/hello.js"], "risky"),
    (["hosting/middleware.js"], "risky"),
    (["stripe-webhook.js"], "risky"),
    (["hosting/shell/sw.js"], "risky"),
    (["sw.js"], "risky"),
    # Deploy and release.
    (["hosting/build.sh"], "risky"),
    (["netlify.toml"], "risky"),
    (["scripts/deploy.mjs"], "risky"),
    (["hosting/vercel.json"], "risky"),
    (["Dockerfile"], "risky"),
    (["package.json"], "risky"),
    (["hosting/package.json"], "risky"),
    (["package-lock.json"], "risky"),
    (["yarn.lock"], "risky"),
    (["pnpm-lock.yaml"], "risky"),
    # A name's case hides nothing.
    (["Hosting/Login.JS"], "risky"),
    (["SRC/PRICING.TS"], "risky"),
    (["Review-Gate.PY"], "risky"),
    ([".GitHub/notes.md"], "risky"),
    # Decision 0008: it fails closed. A kind of file the list does not know is
    # risky, whatever its name.
    (["LICENSE"], "risky"),
    (["notes.xyz"], "risky"),
    (["hosting/nginx.conf"], "risky"),
    (["docker-compose.yml"], "risky"),
    (["certs/server.pem"], "risky"),
    (["assets/logo.png", "README.md"], "code"),
    # Customer or personal data access, export and deletion.
    (["hosting/customer-list.js"], "risky"),
    (["src/export-orders.ts"], "risky"),
    (["hosting/delete-account.js"], "risky"),
    (["lib/gdpr.py"], "risky"),
    (["web/Privacy.tsx"], "risky"),
    # Secrets and credentials.
    (["config/secrets.json"], "risky"),
    (["hosting/credentials.js"], "risky"),
    (["config/prod.env"], "risky"),
    (["refresh-token.ts"], "risky"),
    # Destructive data changes and backfills.
    (["scripts/backfill-orders.js"], "risky"),
    (["hosting/purge-cache.js"], "risky"),
    (["db/seed.js"], "risky"),
    # The registry and reviewer routing are the gate; pages about them are pages.
    (["model-registry/registry.json"], "risky"),
    (["model-registry/resolve.py"], "risky"),
    (["product-reads/reads.py"], "risky"),
    (["product-reads/kit/gate.yml"], "risky"),
    (["library/product-joins.md"], "words"),
    (["library/model-registry.md"], "words"),
    (["juku-library/CLAUDE_OPEN_WEIGHT_MODEL_ROUTING_IMPLEMENTATION.md"], "words"),
)


def _class_block(text):
    """The class block, as the stripped lines from `class=words` to the effort's output."""
    return _block(text, lambda l: l == CLASS_FIRST, lambda l: l == CLASS_OUT)


def class_says(block, cases):
    """Run the class block as each change in `cases` would. Per case, (class, role) or None.

    One shell runs them all, each case in a subshell of its own, so a block that
    fails stops only its own case; the subshell is run as a statement, never
    tested, because `set -e` is off inside anything a `&&` or `if` tests.
    """
    body = "\n".join(re.sub(r"\$\{\{[^}]*\}\}", "x", l) for l in block)
    with tempfile.TemporaryDirectory() as d:
        # The names alone: a product's marks are asked of nothing here, and
        # answered on a real repository by marks_says.
        script = ['git() { cat "$CHANGED"; }', 'g() { cat "$CHANGED"; }', 'python3() { echo ok; }', "work=x"]
        outs = []
        for n, paths in enumerate(cases):
            changed, out = os.path.join(d, "changed%d" % n), os.path.join(d, "out%d" % n)
            if paths is not None:
                with open(changed, "wb") as f:
                    f.write(b"".join(p.encode("utf-8") + b"\0" for p in paths))
            outs.append(out)
            # A workflow expression is not shell; the listing it names is
            # stubbed, and fails as git would when there is no list to give.
            script.append("(\nset -euo pipefail\nCHANGED='%s'\nGITHUB_OUTPUT='%s'\n%s\n)\n"
                          'echo "rc%d=$?"' % (changed, out, body, n))
        # From a file, not `bash -c`: one argument is capped at 128 KB, and a
        # block run once per case outgrew it.
        with open(os.path.join(d, "cases.sh"), "w", encoding="utf-8") as f:
            f.write("\n".join(script))
        try:
            p = subprocess.run(["bash", os.path.join(d, "cases.sh")],
                               env=dict(os.environ, RUNNER_TEMP=d, t=d, MAIN="main", SHA="0" * 40,
                                        GITHUB_WORKSPACE=os.getcwd()),
                               capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            return [None] * len(cases)
        said = []
        for n, out in enumerate(outs):
            ok = re.search(r"^rc%d=0$" % n, p.stdout, re.M)
            try:
                lines = open(out, encoding="utf-8").read().splitlines() if ok else []
            except OSError:
                lines = []
            got = dict(l.split("=", 1) for l in lines if "=" in l)
            said.append((got["class"], got["role"]) if "class" in got and "role" in got else None)
    return said


_MARKS_SAID = {}


def marks_says(block):
    """Once per block text: a loosening elsewhere leaves the block, and its answer, as they were."""
    key = tuple(block)
    if key not in _MARKS_SAID:
        _MARKS_SAID[key] = _marks_says(block)
    return _MARKS_SAID[key]


def _marks_says(block):
    """Run the product reader's class block on a real repository per reads.MARK_CASES: [(what, class or None)].

    git is git, and reads.py the real one: a cut-down Hemz-OS#159 page whose
    run-choice code is marked, changed each way the record names.
    """
    reads, out = _reads(), []
    body = "\n".join(re.sub(r"\$\{\{[^}]*\}\}", "x", l) for l in block)
    # Last, an unmarked change asked of a rulebook checkout with no reads.py:
    # a failure to ask, which must read risky.
    unmarked = next(c for c in reads.MARK_CASES if not c[2])
    for what, head, _ in reads.MARK_CASES + (("a failure to ask", unmarked[1], True),):
        with tempfile.TemporaryDirectory() as d:
            work, t = os.path.join(d, "product"), os.path.join(d, "t")
            os.makedirs(work)
            os.makedirs(t)
            try:
                sha, _ = reads._mark_repo(work, head)
                p = subprocess.run(["bash", "-c", 'set -euo pipefail\ng() { git -C "$work" "$@"; }\n%s\n' % body],
                                   env=dict(os.environ, work=work, t=t, MAIN="main", SHA=sha,
                                            GITHUB_OUTPUT=os.path.join(t, "out"),
                                            GITHUB_WORKSPACE=t if what == "a failure to ask" else os.getcwd()),
                                   capture_output=True, text=True, timeout=120)
                said = dict(l.split("=", 1) for l in open(os.path.join(t, "out"), encoding="utf-8").read().split()
                            if "=" in l) if p.returncode == 0 else {}
            except (OSError, subprocess.SubprocessError):
                said = {}
            out.append((what, said.get("class")))
    return out


def class_faults(text, path):
    """What a reviewer has lost of reading a change at the effort its class names."""
    lost = []
    gather, read = _step_span(text, "Gather what the reviewer reads"), _step_span(text, "Read it")
    g = text[gather[0]:gather[1]] if gather else ""
    r = text[read[0]:read[1]] if read else ""
    block = _class_block(g)
    if block is None:
        lost.append("a class block in the gather step, from `%s` to `%s`" % (CLASS_FIRST, CLASS_OUT))
    else:
        for line in CLASS_LIST[path]:
            if line not in block:
                lost.append("the class listed from the diff it reads, NUL-separated, renames split "
                            "and written down before it is read (`%s`)" % line)
        for line in (CLASS_RISK_FIRST, CLASS_CODE, CLASS_RISKY, CLASS_ROLE):
            if line not in block:
                lost.append("`%s`" % line)
        if path == PRODUCT_WORKFLOW:
            if CLASS_MARKS not in block or CLASS_RISKY not in block or \
                    block.index(CLASS_MARKS) != block.index(CLASS_RISKY) - 1:
                lost.append("the product's marked spans asked after the names, just before the class is set "
                            "(`%s`)" % CLASS_MARKS)
        elif any("reads.py marked" in l for l in block):
            lost.append("no marked spans asked of the rulebook, which marks nothing")
        # The shape, not only the strings (#79's ninth read): an arm added for
        # an extension no case lists would pass every case and every loosening
        # above, so each `case` holds exactly its arms and nothing else.
        for first, want in (('case "$f" in', CLASS_ARMS), (RISK_CASE, RISK_ARMS)):
            try:
                start = block.index(first) + 1
                arms = block[start:block.index("esac", start)]
            except ValueError:
                arms = None
            if arms != list(want):
                lost.append("a `%s` of exactly %d arms, %s (it has %s)"
                            % (first, len(want), " / ".join("`%s`" % a for a in want), arms))
        for (paths, want), got in zip(CLASS_CASES, class_says(block, [c[0] for c in CLASS_CASES])):
            need = want and (want, RISKY_ROLE if want == "risky" else ORDINARY_ROLE)
            if got != need:
                lost.append("%s (it was %s)"
                            % ("a change to %r read as %s at %s" % ((paths,) + need) if need
                               else "a list that could not be made stopping the step",
                               "%s at %s" % got if got else "not run to an answer"))
        # The marked replays last, and only on a block nothing above refused:
        # each is a real repository, and a block already refused needs no more
        # (#238's read: the class loosenings ran 2 min 54 s before them, 7 min 57 s
        # with them on every block).
        if path == PRODUCT_WORKFLOW and not lost:
            for (what, got), (_, _, refused) in zip(marks_says(block), _reads().MARK_CASES + ((0, 0, True),)):
                if got is None or (got == "risky") != refused:
                    lost.append("%s read as %s (it was %s)" % (what, "risky" if refused else "ordinary", got))
    if len([l for l in g.splitlines() if "role=" in l and "GITHUB_OUTPUT" in l]) != 1:
        lost.append("one line, and only one, handing the role on (`%s`)" % CLASS_OUT)
    if [l for l in g.splitlines() if "effort=" in l and "GITHUB_OUTPUT" in l]:
        lost.append("no effort handed on by the class: the registry sets it for the role")
    if len(re.findall(r"^\s*ROLE:", r, re.M)) != 1 or ROLE_IN not in r or re.search(r"^\s*EFFORT:", r, re.M):
        lost.append("`%s` as the read's one role, and no effort handed to it" % ROLE_IN)
    if EFFORT_GUARD not in r or READ_CALL not in r or r.index(EFFORT_GUARD) > r.index(READ_CALL):
        lost.append("`%s` before the call" % EFFORT_GUARD)
    if [f for f in (_call(text) or []) if f.startswith("--effort")] != [READ_EFFORT + " \\"]:
        lost.append("`%s` as the call's one effort" % READ_EFFORT)
    if [f for f in (_call(text) or []) if f.startswith("--model")] != [READ_MODEL + " \\"]:
        lost.append("`%s` as the call's one model" % READ_MODEL)
    if not all(line in r for line in RISK_TOLD):
        lost.append("an ordinary read told so and asked to name a risky file (`%s`)"
                    % "`, `".join(RISK_TOLD))
    # What the read cost: counted before the call, timed around it, and handed
    # on before a failed read is named, so a read that ran out of time says too.
    held = [l.strip() for l in r.splitlines()]
    order = [READ_BYTES[path], READ_BEGAN, READ_ASK, READ_TOOK[0], READ_TOOK[1], READ_ANSWERED]
    at = [held.index(l) if l in held else -1 for l in order]
    if -1 in at or at != sorted(at) or sum(1 for l in held if l.startswith("echo \"spent=")) != 1:
        lost.append("the bytes read and the minutes taken, measured around the call and handed on "
                    "before a failed read is named (`%s`)" % "`, `".join(order))
    if _block(r, lambda l: l == VERDICT_CASE[0], lambda l: l == "esac") != list(VERDICT_CASE):
        lost.append("the read taking exactly the verdicts `%s`" % VERDICT_CASE[1])
    # THE VERDICT IS DERIVED (decision 0014, position C): the schema asks the
    # model for typed findings and a review, and for no verdict, so the one
    # verdict the read takes, `clean|advisory|blocking`, is the one ask.py's derive() makes.
    try:
        schemas = [json.loads(x) for x in SCHEMA.findall(text)]
    except ValueError:
        schemas = None
    if schemas != [FINDINGS_SCHEMA]:
        lost.append("the read asking the model for typed findings and a review, and for no verdict of its own "
                    "(the schema `%s`)" % json.dumps(FINDINGS_SCHEMA, separators=(",", ":")))
    sign = _step_span(text, "Sign the verdict")
    sg = text[sign[0]:sign[1]] if sign else ""
    for line in VERDICT_SAYS:
        if line not in sg:
            lost.append("the verdict naming the class and effort it was read at, and what the read "
                        "cost (`%s`)" % line)
    block = _block(sg, lambda l: l == SIGN_FIRST, lambda l: l == "fi")
    for verdict, want in SIGN_CASES:
        got = sign_says(block, verdict) if block else None
        if (got and got[0]) != want:
            lost.append("a read answering %r signed %s (it was signed %s)"
                        % (verdict, want, got and got[0]))
    for verdict in ("clean", "advisory", "blocking"):
        got = sign_says(block, verdict, SIGN_SPENT) if block else None
        if not got or not got[1].endswith("; %s)" % SIGN_SPENT):
            lost.append("a %s read's verdict saying what it cost (it said %r)"
                        % (verdict, got and got[1]))
    if path == REVIEW_WORKFLOW:
        pages = _block(g, lambda l: l == PAGES_FIRST, lambda l: l == REVIEW_COUNT)
        if REVIEW_SELECT[0] not in g or not pages or REVIEW_SELECT[1] not in pages:
            lost.append("the selector read from the protected branch and run on the class (`%s`)"
                        % "`, `".join(REVIEW_SELECT))
        for cls, changed, want in PAGES_CASES:
            got = pages_says(pages, cls, changed) if pages else None
            need = (want, set(PAGES_TREE) - want, len(PAGES_TREE) - len(want))
            if got != need:
                lost.append("a %s change to %r given %s and the rest named as left out "
                            "(it was %s)" % (cls, changed, sorted(want), got))
    if path == REVIEW_WORKFLOW and REVIEW_COUNT not in g:
        lost.append("each file left out of a read named with its size and counted (`%s`)" % REVIEW_COUNT)
    say = _step_span(text, "Say it where people read")
    sy = text[say[0]:say[1]] if say else ""
    if path == REVIEW_WORKFLOW and (REVIEW_COUNT not in g or REVIEW_COUNT_IN not in sy):
        lost.append("the files left out counted where they are named and handed to the comment "
                    "(`%s`, `%s`)" % (REVIEW_COUNT, REVIEW_COUNT_IN))
    if path == REVIEW_WORKFLOW and not all(line in r for line in REVIEW_TOLD):
        lost.append("the reviewer told what was left out and asked to say if it needed it (`%s`)"
                    % "`, `".join(REVIEW_TOLD))
    return lost


def _without_arm(arm):
    """A loosening that takes one risky class's arm out of the risk `case`."""
    return lambda t: t.replace("              %s\n" % arm, "", 1)


# Each must turn the hold red on both reviewers' files (or on the one it names).
CLASS_LOOSENINGS = (
    ("a script read as a page", None, lambda t: t.replace("              *.md) ;;\n", "              *.md|*.sh) ;;\n", 1)),
    ("the brief read as a page", None, lambda t: t.replace(CLASS_CODE, CLASS_CODE.replace("AGENTS.md|*/AGENTS.md|", "", 1), 1)),
    ("the operating page read as a page", None, lambda t: t.replace(CLASS_CODE, CLASS_CODE.replace("HOW-WE-BUILD.md|", "", 1), 1)),
    ("the charter read as a page", None, lambda t: t.replace(CLASS_CODE, CLASS_CODE.replace("CHARTER.md|", "", 1), 1)),
    ("the data rules read as a page", None, lambda t: t.replace(CLASS_CODE, CLASS_CODE.replace("RICH-DATA.md|", "", 1), 1)),
    ("the design pages read as pages", None, lambda t: t.replace(CLASS_CODE, CLASS_CODE.replace("design/*|", "", 1), 1)),
    ("the front-end guide read as a page", None, lambda t: t.replace(CLASS_CODE, CLASS_CODE.replace("library/hypersolid.md|", "", 1), 1)),
    ("an arm for an unlisted extension", None, lambda t: t.replace("              *.md) ;;\n", "              *.sql) ;;\n              *.md) ;;\n", 1)),
    ("the left-out count dropped", REVIEW_WORKFLOW, lambda t: t.replace("          " + REVIEW_COUNT_IN + "\n", "", 1)),
    ("blocking signed as a pass", None, lambda t: _in_step(t, "Sign the verdict", "          else\n            conclusion=failure", "          else\n            conclusion=success")),
    ("a verdict outside the schema taken", None, lambda t: _in_step(t, "Read it", VERDICT_CASE[1], "clean|advisory|blocking|findings) ;;")),
    ("a verdict in the schema refused", None, lambda t: _in_step(t, "Read it", VERDICT_CASE[1], "clean|blocking) ;;")),
    ("the schema widened past the read", None, lambda t: t.replace('"enum":["blocking","advisory","needs-context"]', '"enum":["blocking","advisory","needs-context","critical"]', 1)),
    ("any verdict read as advisory", None, lambda t: _in_step(t, "Sign the verdict", 'elif [ "$VERDICT" = "advisory" ]', 'elif [ -n "$VERDICT" ]')),
    ("a verdict that hides its effort", None, lambda t: t.replace(" (read as $CLASS at effort $EFFORT${SPENT:+; $SPENT})\"", "\"", 1)),
    ("a product's decisions read as a page", None, lambda t: t.replace(CLASS_CODE, CLASS_CODE.replace("PRODUCT.md|", "", 1), 1)),
    ("a dot-directory read as pages", None, lambda t: t.replace(CLASS_CODE, CLASS_CODE.replace("|.*|*/.*", "", 1), 1)),
    ("anything unrecognised read as pages", None, lambda t: t.replace("              *) class=code ;;\n", "              *) ;;\n", 1)),
    ("the class reset after the list", None, lambda t: t.replace("          " + CLASS_ROLE + "\n", "          class=words\n          " + CLASS_ROLE + "\n", 1)),
    ("a risky change read by the ordinary role", None, lambda t: t.replace("*) role=%s ;;" % RISKY_ROLE, "*) role=%s ;;" % ORDINARY_ROLE, 1)),
    ("the risky class put with the ordinary", None, lambda t: t.replace("words|code) role=", "words|code|risky) role=", 1)),
    ("the role changed before it is handed on", None, lambda t: t.replace("          " + CLASS_OUT + "\n", "          role=%s\n          %s\n" % (ORDINARY_ROLE, CLASS_OUT), 1)),
    ("a list that fails read as no change", None, lambda t: t.replace("--name-only --no-renames", "--name-only --no-renames 2>/dev/null || true; : ", 1)),
    ("a rename read as its new name", None, lambda t: t.replace("--name-only --no-renames", "--name-only", 1)),
    ("names split on a line break", None, lambda t: t.replace("diff -z --name-only --no-renames", "diff --name-only --no-renames", 1)),
    ("the role never handed on", None, lambda t: t.replace("          " + CLASS_OUT + "\n", "", 1)),
    ("the role handed on twice", None, lambda t: _in_step(t, "Gather what the reviewer reads", CLASS_OUT, CLASS_OUT + '\n          echo "role=%s" >> "$GITHUB_OUTPUT"' % ORDINARY_ROLE)),
    ("an effort handed on by the class", None, lambda t: _in_step(t, "Gather what the reviewer reads", CLASS_OUT, CLASS_OUT + '\n          echo "effort=%s" >> "$GITHUB_OUTPUT"' % REVIEW_EFFORTS[RISKY_ROLE])),
    ("the role not the class's", None, lambda t: t.replace(ROLE_IN, "ROLE: " + ORDINARY_ROLE, 1)),
    ("an effort handed to the read", None, lambda t: t.replace("          " + ROLE_IN + "\n", "          %s\n          EFFORT: %s\n" % (ROLE_IN, REVIEW_EFFORTS[RISKY_ROLE]), 1)),
    ("an effort unchecked", None, lambda t: t.replace(EFFORT_GUARD, "true", 1)),
    ("a read let in below high", None, lambda t: t.replace(EFFORT_GUARD, EFFORT_GUARD.replace("in %s)" % REVIEW_EFFORT, "in medium|%s)" % REVIEW_EFFORT, 1), 1)),
    ("an effort written into the call", None, lambda t: t.replace(READ_EFFORT + " \\", "--effort " + REVIEW_EFFORTS[RISKY_ROLE] + " \\", 1)),
    ("a model written into the call", None, lambda t: t.replace(READ_MODEL + " \\", "--model a-model-named-here \\", 1)),
    ("the selector read from the head", REVIEW_WORKFLOW, lambda t: t.replace(REVIEW_SELECT[0], 'cp model-registry/context.py "$RUNNER_TEMP/context.py"', 1)),
    ("every change given the risky read's pages", REVIEW_WORKFLOW, lambda t: t.replace(REVIEW_SELECT[1], REVIEW_SELECT[1].replace('"$class"', "risky"), 1)),
    ("every change read as words", REVIEW_WORKFLOW, lambda t: t.replace(REVIEW_SELECT[1], REVIEW_SELECT[1].replace('"$class"', "words"), 1)),
    ("a file left out unnamed", REVIEW_WORKFLOW, lambda t: t.replace(REVIEW_SELECT[1], REVIEW_SELECT[1] + "\n          sed -i '/left out/d' /tmp/pages.txt", 1)),
    ("the reviewer not told", REVIEW_WORKFLOW, lambda t: t.replace(REVIEW_TOLD[1], 'echo "."', 1)),
    ("a thin read let pass clean", REVIEW_WORKFLOW, lambda t: t.replace(REVIEW_TOLD[1], 'echo "Clear even if evidence is missing."', 1)),
    ("the class kept from the read", REVIEW_WORKFLOW, lambda t: t.replace("          " + REVIEW_TOLD[2] + "\n", "", 1)),
    # The six classes (#86): each arm taken out, reordered, or blinded to case.
    ("the gate read as ordinary", None, _without_arm(RISK_GATE)),
    # A product's marked spans (#218): never asked, asked before the names, or
    # a failure to ask read as nothing marked.
    ("a product's marks never asked", PRODUCT_WORKFLOW, lambda t: t.replace("          " + CLASS_MARKS + "\n", "", 1)),
    ("a product's marks asked of nothing", PRODUCT_WORKFLOW,
     lambda t: t.replace(CLASS_MARKS, CLASS_MARKS.replace('"$t/changed.txt"', "/dev/null"), 1)),
    ("a failure to ask read as nothing marked", PRODUCT_WORKFLOW,
     lambda t: t.replace(CLASS_MARKS, CLASS_MARKS.replace(" || risky=yes", "; [ $? -ne 1 ] || risky=yes"), 1)),
    ("the CI folder read as ordinary", None, lambda t: t.replace(RISK_GATE, RISK_GATE.replace("|.github/*|*/.github/*", "", 1), 1)),
    ("agent settings read as ordinary", None, lambda t: t.replace(RISK_SIGN_IN, RISK_SIGN_IN.replace("|.claude/settings*|*/.claude/settings*", "", 1), 1)),
    ("the host's project link read as ordinary", None, lambda t: t.replace(RISK_RELEASE, RISK_RELEASE.replace("|.vercel/*|*/.vercel/*", "", 1), 1)),
    ("pricing read as ordinary", None, _without_arm(RISK_PRICING)),
    ("the till read as ordinary", None, lambda t: t.replace(RISK_PRICING, RISK_PRICING.replace("|*till*", "", 1), 1)),
    ("live data read as ordinary", None, _without_arm(RISK_DATA)),
    ("sign-in read as ordinary", None, _without_arm(RISK_SIGN_IN)),
    ("a trust boundary read as ordinary", None, _without_arm(RISK_BOUNDARY)),
    ("release machinery read as ordinary", None, _without_arm(RISK_RELEASE)),
    ("personal data read as ordinary", None, _without_arm(RISK_PERSONAL)),
    ("secrets read as ordinary", None, _without_arm(RISK_SECRETS)),
    ("an unknown kind read as ordinary", None, lambda t: t.replace("              %s\n" % RISK_UNKNOWN, "              *) ;;\n", 1)),
    ("an unknown kind never tried", None, _without_arm(RISK_UNKNOWN)),
    ("a certificate's kind called ordinary", None, lambda t: t.replace(RISK_ORDINARY, RISK_ORDINARY.replace("*.woff2)", "*.woff2|*.pem)", 1), 1)),
    ("the registry read as ordinary", None, lambda t: t.replace(RISK_GATE, RISK_GATE.replace("model-registry/*|*/model-registry/*|", "", 1), 1)),
    ("a repository's brief read as ordinary", None, lambda t: t.replace(RISK_GATE, RISK_GATE.replace("agents.md|*/agents.md|", "", 1), 1)),
    ("the deploy page read as words", None, lambda t: t.replace(RISK_GATE, RISK_GATE.replace("library/deploy.md|", "", 1), 1)),
    ("the Projects' permissions read as words", None, lambda t: t.replace(RISK_GATE, RISK_GATE.replace("library/project-instructions.md|", "", 1), 1)),
    ("the consultant's write grant read as words", None, lambda t: t.replace(RISK_GATE, RISK_GATE.replace("library/consultant.md|", "", 1), 1)),
    ("every product's standing permission read as words", None, lambda t: t.replace(RISK_GATE, RISK_GATE.replace("library/carries-sessions.md|", "", 1), 1)),
    ("the reviewer's emergency route read as words", None, lambda t: t.replace(RISK_GATE, RISK_GATE.replace("library/reviewer-parking.md|", "", 1), 1)),
    ("his consent rule read as words", None, lambda t: t.replace(RISK_GATE, RISK_GATE.replace("library/his-opener.md|", "", 1), 1)),
    ("the product read's rules read as ordinary", None, lambda t: t.replace(RISK_GATE, RISK_GATE.replace("product-reads/*|*/product-reads/*|", "", 1), 1)),
    ("an endpoint read as ordinary", None, lambda t: t.replace(RISK_BOUNDARY, RISK_BOUNDARY.replace("api/*|*/api/*|", "", 1), 1)),
    ("every script read as ordinary", None, lambda t: t.replace(RISK_RELEASE, RISK_RELEASE.replace("*.sh|", "", 1), 1)),
    ("a page's exit put before the gate", None, lambda t: t.replace("              %s\n              *.md) ;;\n" % RISK_GATE, "              *.md) ;;\n              %s\n" % RISK_GATE, 1)),
    ("a name's case trusted", None, lambda t: t.replace(RISK_CASE, 'case "$f" in', 1)),
    ("the risk never raised", None, lambda t: t.replace("          " + CLASS_RISKY + "\n", "", 1)),
    ("the risk found and dropped", None, lambda t: t.replace(CLASS_RISKY, '[ "$risky" = yes ] || class=risky', 1)),
    ("an ordinary read not told", None, lambda t: _in_step(t, "Read it", RISK_TOLD[1], 'echo "."')),
    ("an ordinary read told only below an effort no read is at", None, lambda t: _in_step(t, "Read it", RISK_TOLD[0], 'if [ "$EFFORT" != %s ]; then' % REVIEW_EFFORTS[RISKY_ROLE])),
    ("what the read cost never counted", None, lambda t: _in_step(t, "Read it", READ_TOOK[1], "true")),
    ("what the read cost counted after a failure is named", None, lambda t: _in_step(t, "Read it", "          %s\n" % READ_TOOK[0], "          %s\n          %s\n" % (READ_ANSWERED, READ_TOOK[0]))),
    ("what the read cost never passed on", None, lambda t: _in_step(t, "Sign the verdict", "SPENT: ${{ steps.read.outputs.spent }}", "SPENT: none")),
    ("what the read cost kept from the verdict", None, lambda t: _in_step(t, "Sign the verdict", 'title="No findings on this commit (read as $CLASS at effort $EFFORT${SPENT:+; $SPENT})"', 'title="No findings on this commit (read as $CLASS at effort $EFFORT)"')),
)


def _check_class_loosenings():
    """Every loosening above, applied to each reviewer's real file, must be refused."""
    bad = 0
    for path in (REVIEW_WORKFLOW, PRODUCT_WORKFLOW):
        try:
            text = _read(path)
        except OSError as e:
            print("  wiring: %s" % e)
            return 1
        if class_faults(text, path):
            return 1  # the wiring checks say what; a loosened copy proves nothing here
        changes = [(what, loosen(text)) for what, only, loosen in CLASS_LOOSENINGS if only in (None, path)]
        said = iter(fanned([functools.partial(class_faults, c, path) for _, c in changes if c != text]))
        for what, changed in changes:
            if changed == text:
                print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against "
                      "the file as it stands, or it proves nothing" % (what, path))
                bad += 1
            elif not next(said):
                print("  wiring: %s with %s passes the class hold — the guard for it is gone"
                      % (path, what))
                bad += 1
    if not bad:
        print("ok: each reviewer hands a change to its class's role, %s for pages and ordinary "
              "code and %s for the risky classes and any kind of file the list does not know, "
              "worked out from the diff it reads, and each reads at its role's effort (%s), an ordinary read told "
              "it was not read as risky; the class was "
              "run on %d change(s), review.yml gives every change the selection of decisions 0014 and "
              "0018, with the registry on a code or risky read and never every file (its block run on %d), "
              "each verdict says what its read "
              "cost, and each of %d loosenings was refused"
              % (ORDINARY_ROLE, RISKY_ROLE, REVIEW_EFFORT, len(CLASS_CASES), len(PAGES_CASES),
                 len(CLASS_LOOSENINGS)))
    return bad


# THE ROLE, READ. Each reviewer resolves its role from protected main.
# Run the actual reading block with a stub provider: one ask, never fail open.
ROUTE_RESOLVE = ('EFFORT=$(resolve "$ROLE" effort) || fail "the registry could not resolve $ROLE"',)
ROUTE_REGISTRY = {
    REVIEW_WORKFLOW: 'git show "origin/$DEFAULT_BRANCH:model-registry/$f" '
                     '> "$reg/$f" || fail "the protected branch holds no model-registry/$f"',
    PRODUCT_WORKFLOW: 'reg="$GITHUB_WORKSPACE/model-registry"',
}
ROUTE_MAIN = "DEFAULT_BRANCH: ${{ github.event.repository.default_branch }}"
# The weekly cash limit reaches the caller in both reviewers alike (his
# condition, 6 October 2026): a product's reads spend the same cash.
ROUTE_CASH = "REVIEW_CASH_WEEKLY: ${{ secrets.REVIEW_CASH_WEEKLY }}"
ROUTE_ASK_GUARD = ('case "$effort" in %s) ;; *) printf \'{"is_error":true,"subtype":"no_effort"}\\n\' '
                   '> "$out"; : > "$err"; return 2 ;; esac' % REVIEW_EFFORT)
ROUTE_FIRST = READ_ASK
# The verdict is derived from the findings, after every read that exited clean,
# and a derivation that goes wrong leaves an answer with no verdict, never the
# model's own word (decision 0014, position C).
ROUTE_DERIVE = ('derive() { python3 "$reg/ask.py" derive "$out" || printf \'{"is_error":true,"subtype":"not_derived"}\\n\' '
                '> "$out"; }')
ROUTE_LAST = 'echo "verdict=$verdict" >> "$GITHUB_OUTPUT"'
# Cases supply a tempting second answer where the route must stop.
ROUTE_CASES = tuple(
    (reason, result, (0, "clean"), fallback, 600, ([ORDINARY_ROLE], verdict))
    for fallback in ("", FALLBACK_ROLE)
    for reason, result, verdict in (
        ("clean", (0, "clean"), "clean"),
        ("advisory", (0, "advisory"), "advisory"),
        ("blocking", (0, "blocking"), "blocking"),
        ("an empty or terse blocking answer", (0, "blocking", ""), "blocking"),
        ("blocking dominates a missing-context request", (0, "shortmix"), "blocking"),
        ("context with advisory", (0, "shortadvice"), "blocking"),
        ("partial request", (0, "shortpartial"), "blocking"),
        ("empty review seeking context", (0, "short", ""), "blocking"),
        ("missing context outside the packet", (0, "shortbadpath"), "blocking"),
        ("missing context naming no file", (0, "shortnone"), "blocking"),
        ("one shortfall naming a file, another none", (0, "shorthalf"), "blocking"),
        ("no verdict despite a successful exit", (0, ""), None),
        ("transport failure", (1, ""), None),
        ("timeout", (124, ""), None),
        ("nonzero exit with apparent clean output", (1, "clean"), None),
        ("unsupported severity", (0, "findings"), None),
        ("a purported clean verdict cannot override a block", (0, "stray"), "blocking"),
        ("clean without prose", (0, "clean", None), None),
        ("advisory with a tiny review", (0, "advisory", "one line"), None),
        ("review one character below the bar", (0, "clean", "x" * 99), None),
        ("review exactly at the bar", (0, "clean", "x" * 100), "clean"),
        ("spending refused", (1, "budget"), None),
        ("provider limit", (1, "limit"), None),
    )
) + tuple(
    ("a pure request then " + what, (0, "short"), reply, fallback, 600, ([ORDINARY_ROLE]*2, verdict))
    for fallback in ("", FALLBACK_ROLE)
    for what, reply, verdict in (
        ("clean", (0, "clean"), "clean"), ("advisory", (0, "advisory"), "advisory"),
        ("blocking", (0, "blocking"), "blocking"), ("mixed", (0, "shortmix"), "blocking"),
        ("still incomplete", (0, "short"), "blocking"), ("still incomplete, naming no file", (0, "shortnone"), "blocking"),
        ("timeout", (124, ""), "blocking"),
        ("blank", (0, ""), "blocking"), ("too brief", (0, "clean", "tiny"), "blocking"),
        ("budget refused", (1, "budget"), "parked-budget"),
        ("provider refused after dispatch", (1, "limit"), "parked-provider"))
) + tuple(
    ("an empty first answer then " + what, (1, "empty"), reply, fallback, 600, ([ORDINARY_ROLE]*2, verdict))
    for fallback in ("", FALLBACK_ROLE)
    for what, reply, verdict in (
        ("clean", (0, "clean"), "clean"),
        ("another empty answer", (1, "empty"), None),
        ("a request for evidence", (0, "short"), "blocking"),
        ("a finding", (0, "blocking"), "blocking"),
        ("a spending refusal", (1, "budget"), None),
        ("a provider refusal", (1, "limit"), None),
        ("a timeout", (124, ""), None))
) + (
    ("too late to continue", (0, "short"), (0, "clean"), "", 10, ([ORDINARY_ROLE], "blocking")),
    ("too late after a blank", (1, "empty"), (0, "clean"), "", 10, ([ORDINARY_ROLE], None)),
)
REVIEW_READ = ("Addressed to the CTO. I read the diff against main's tip and the pages it touches, "
               "and checked each changed line against the brief and the pages beside it. Nothing "
               "blocking. I did not run check.sh, so the caps rest on CI. Fairly sure.")


def route_says(block, first, second, fallback, left):
    """Run the reading block with a stub `ask()`. (roles asked, verdict read or None), a
    `written […]` string when the output file's verdict lines disagree with it, or None."""
    with tempfile.TemporaryDirectory() as d:
        body = "\n".join(l.replace("/tmp/", d + "/").replace('"$t/', '"' + d + "/") for l in block)
        # What `read_bytes=` measures, so the block's own line runs rather than
        # a stub's value standing in for it.
        for f in ("prompt.txt", "system.txt"):
            with open(os.path.join(d, f), "w", encoding="utf-8") as g:
                g.write("x" * 50)
        stub = textwrap.dedent("""\
            set -euo pipefail
            out='{d}/resp.json'; err='{d}/err.txt'; : > "$err"
            fail() {{ echo "failed: $1"; exit 3; }}
            why() {{
              case "$(jq -r '.subtype // empty' "$out")" in
                budget_refused|provider_limit) echo "budget refused: the slice parks" ;;
                *) echo "a reason" ;;
              esac
            }}
            ledger='{d}/attempts.jsonl'
            ask() {{
              role=$1 model="model-of-$1" effort=high
              echo "$1" >> '{d}/asked'
              if [ "$(wc -l < '{d}/asked')" -gt 2 ]; then exit 7
              elif [ "$(wc -l < '{d}/asked')" -eq 2 ]; then r=$F_RC; v=$F_V; w=$F_W; n=$F_NONE
              elif [ "$1" = "$ROLE" ]; then r=$P_RC; v=$P_V; w=$P_W; n=$P_NONE; else r=$F_RC; v=$F_V; w=$F_W; n=$F_NONE; fi
              if [ "$v" = budget ] || [ "$v" = limit ]; then
                jq -cn --arg s "$v" '{{is_error: true, subtype: (if $s == "budget" then "budget_refused" else "provider_limit" end)}}' > "$out"
              elif [ "$v" = empty ]; then
                printf '{{"is_error":true,"subtype":"no_verdict"}}\\n' > "$out"
              elif [ -n "$v" ]; then
                # What a model answers under the schema: findings, and a review. The
                # word stands for the findings the stub gives, never for a verdict
                # (decision 0014): `stray` is the retired verdict field sent anyway,
                # `findings` a severity the schema does not hold.
                jq -cn --arg v "$v" --arg w "$w" --arg n "$n" --arg r "$r" '
                  ({{blocking: [{{severity: "blocking", text: "a finding"}}],
                    advisory: [{{severity: "advisory", text: "a finding"}}],
                    mixed: [{{severity: "advisory", text: "a finding"}}, {{severity: "blocking", text: "another"}}],
                    stray: [{{severity: "blocking", text: "a finding"}}],
                    short: [{{severity: "needs-context", text: "a finding", files: ["check.sh"]}}],
                    shortadvice: [{{severity: "needs-context", text: "missing", files: ["check.sh"]}}, {{severity: "advisory", text: "also"}}],
                    shortpartial: [{{severity: "needs-context", text: "missing", files: ["check.sh","missing.md"]}}],
                    shortmix: [{{severity: "needs-context", text: "a finding", files: ["check.sh"]}}, {{severity: "blocking", text: "another", files: []}}],
                    shortnone: [{{severity: "needs-context", text: "the live logs", files: []}}],
                    shorthalf: [{{severity: "needs-context", text: "a finding", files: ["check.sh"]}}, {{severity: "needs-context", text: "the live logs", files: []}}],
                    shortbadpath: [{{severity: "needs-context", text: "a finding", files: ["../outside"]}}],
                    clean: []}}[$v] // [{{severity: "critical", text: "a finding"}}]) as $f
                  | {{result: ((if $n == "1" then {{findings: $f}} else {{findings: $f, review: $w}} end
                               | if $v == "stray" then . + {{verdict: "clean"}} else . end
                               | if $r != "0" and ($v == "clean" or $v == "advisory" or $v == "blocking")
                                 then . + {{verdict: $v}} else . end) | tojson),
                     usage: {{input_tokens: 9, output_tokens: 2}}, total_cost_usd: 0.01}}' > "$out"
              else
                printf '{{"is_error":true,"subtype":"x"}}\\n' > "$out"
              fi
              if [ "$F_V" = budget ] || [ "$F_V" = limit ]; then
                local attempt
                attempt=$(python3 '{reg}/ask.py' record open "$ledger" "$role" "$model" claude-code)
                python3 '{reg}/ask.py' record close "$ledger" "$attempt" "$r" "$out"
              fi
              return "$r"
            }}
            limit=25 STARTED=$(( $(date +%s) - limit * 60 + {left} ))
            left=600
            role=$ROLE model=unknown effort=high
            reg='{reg}'
            """).format(d=d, left=left, reg=os.path.abspath(os.path.dirname(CALLER)))
        script = stub + body + '\necho "done: $verdict"\n'
        with open(os.path.join(d, "route.sh"), "w", encoding="utf-8") as f:
            f.write(script)
        os.symlink(os.getcwd(), os.path.join(d, "product"))
        env = dict(os.environ, ROLE=ORDINARY_ROLE, FALLBACK=fallback, CLASS="code", GITHUB_WORKSPACE=os.getcwd(),
                   SHA=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                   P_RC=str(first[0]), P_V=first[1], F_RC=str(second[0]), F_V=second[1],
                   P_W=first[2] if len(first) > 2 and first[2] is not None else REVIEW_READ,
                   F_W=second[2] if len(second) > 2 and second[2] is not None else REVIEW_READ,
                   P_NONE="1" if len(first) > 2 and first[2] is None else "",
                   F_NONE="1" if len(second) > 2 and second[2] is None else "",
                   GITHUB_OUTPUT=os.path.join(d, "out"), GITHUB_STEP_SUMMARY=os.path.join(d, "summary"))
        try:
            p = subprocess.run(["bash", os.path.join(d, "route.sh")], env=env, capture_output=True,
                               text=True, timeout=60)
            asked = open(os.path.join(d, "asked"), encoding="utf-8").read().split()
            out = os.path.join(d, "out")
            written = ([l.split("=", 1)[1] for l in open(out, encoding="utf-8").read().splitlines()
                        if l.startswith("verdict=")] if os.path.exists(out) else [])
            # The bytes the spend line says, against the request actually sent.
            spent = ([l.split("=", 1)[1].split()[0] for l in open(out, encoding="utf-8").read().splitlines()
                      if l.startswith("spent=")] if os.path.exists(out) else [])
            sent = sum(os.path.getsize(os.path.join(d, f)) for f in ("prompt.txt", "system.txt"))
            spend_text = open(out, encoding="utf-8").read() if os.path.exists(out) else ""
        except (OSError, subprocess.SubprocessError):
            return None
    # WHAT IS SIGNED IS WHAT WAS WRITTEN (#111's second read, advisory). *Sign the
    # verdict* reads the `verdict=` line in $GITHUB_OUTPUT, not the shell's
    # variable, so a case holds the file: one line, saying what the read said,
    # and none at all from a read that failed.
    if len(asked) == 2 and first[1] == "short" and second[1] == "budget" and p.returncode == 3 and not written:
        required = ("failed: budget refused:", "100 bytes and 9 tokens in, 2 tokens out, cost 0.01 USD",
                    "plan: answered, 0.01 USD", "plan: budget refused, 0 USD",
                    "cash, all attempts: 0 USD", "unresolved: 0")
        return asked, ("parked-budget" if all(x in p.stdout + spend_text for x in required)
                       else "lost first usage or claimed objection on pre-send refusal")
    if len(asked) == 2 and first[1] == "short" and second[1] == "limit" and p.returncode == 3 and not written:
        required = ("failed: budget refused:", "plan: answered, 0.01 USD",
                    "plan: budget refused by the provider's limit, cost unknown",
                    "plan, all attempts: unknown (0.01 USD known, 1 attempt(s) unknown)")
        return asked, ("parked-provider" if all(x in p.stdout + spend_text for x in required)
                       else "lost first usage or treated a sent provider refusal as unspent")
    if spent and spent != [str(sent if len(asked) > 1 else 100)]:
        return asked, "spent %s bytes, not the %d the last request was sent" % (spent, sent)
    done = re.search(r"^done: (\w+)$", p.stdout, re.M)
    if p.returncode == 0 and done:
        return asked, done.group(1) if written == [done.group(1)] else "written %s" % written
    if p.returncode == 3 and "failed: " in p.stdout:
        return asked, None if not written else "written %s" % written
    return None


def route_faults(text, path):
    """What a reviewer has lost of one bounded, fail-closed review."""
    lost = []
    span = _step_span(text, "Read it")
    r = text[span[0]:span[1]] if span else ""
    for line in ROUTE_RESOLVE + (ROUTE_REGISTRY[path], ROUTE_ASK_GUARD, ROUTE_DERIVE):
        if line not in r:
            lost.append("`%s`" % line)
    if ROUTE_CASH not in r:
        lost.append("`%s` in the read's environment, so the weekly limit reaches the caller" % ROUTE_CASH)
    if path == REVIEW_WORKFLOW and len(re.findall(r"^\s*DEFAULT_BRANCH:", r, re.M)) != 1 or (
            path == REVIEW_WORKFLOW and ROUTE_MAIN not in r):
        lost.append("`%s` as the one branch the registry is read from" % ROUTE_MAIN)
    # ONE BLOCK, RUN WHOLE (#110's second read, advisory 1): from `reviewed()`
    # to the verdict, so every line between the two tests and the read runs
    # here as it runs in the job. Run as two pieces, the lines between them
    # ran in neither, and bash takes a function's last definition: a second
    # `reviewed()` placed there would win in the real read and pass here.
    # ITS LIMIT (#111's read, advisory 1): everything above `reviewed()` —
    # `ask()`, `why()`, `fail()`, the role and its limits — comes from the
    # stub, not the file, so a second `ask()` placed above the block would win
    # in the real read and never run here. Only the reader of the diff guards
    # that region until the harness starts higher, with a fake `claude` on PATH.
    # ITS OTHER LIMIT (#118's read): the harness stops at `ROUTE_LAST`, so
    # below it only a text rule holds — no line of *Read it* but that one may
    # name both `GITHUB_OUTPUT` and `verdict`. A write spelled another way
    # below the block (the file through a variable, a braced group, the name
    # in capitals) passes it, and only the reader of the diff guards that
    # region until the harness runs to the end of the step.
    block = _block(r, lambda l: l == REVIEW_TEST, lambda l: l == ROUTE_LAST)
    if block is None or ROUTE_FIRST not in block:
        lost.append("one reading block from `%s`, through `%s`, to `%s`"
                    % (REVIEW_TEST, ROUTE_FIRST, ROUTE_LAST))
        return lost
    # One line of *Read it* writes the verdict the next step signs, and it is the
    # block's last: a second, anywhere in the step, is a verdict nothing reads
    # the way the cases do (#111's second read: GitHub keeps the last value a
    # step writes for a name).
    writes = [l.strip() for l in r.splitlines()
              if "GITHUB_OUTPUT" in l and "verdict" in l and not l.strip().startswith("#")]
    if writes != [ROUTE_LAST]:
        lost.append("one line writing the verdict, `%s`, and no other (it has %s)" % (ROUTE_LAST, writes))
    calls = re.findall(r'^\s*ask "\$[A-Za-z_]+"', r, re.M)
    import runpy
    caller = runpy.run_path(CALLER)
    reserved = caller["RUN_ATTEMPTS"]
    if r.count('echo "' + caller["EVIDENCE_GUIDANCE"] + '"') != 1:
        lost.append("the protected caller's exact evidence scope is promised in the prompt")
    if (type(reserved) is not int or reserved != 2 or [c.strip() for c in calls] != ['ask "$ROLE"'] * reserved
            or r.count(READ_ASK) != reserved or r.count('python3 -IB "$reg/ask.py" supplement') != 1):
        lost.append("one primary and at most one bounded recovery call, both reserved and on the same role")
    if lost:
        return lost
    for what, first, second, fallback, left, want, *rest in ROUTE_CASES:
        got = route_says(block, first, second, fallback, left, *rest)
        if got != want:
            lost.append("when %s, expected %s (got %s)" % (what, want, got))
    return lost


# A passing verdict needs a substantial review (#109). A blocking finding
# stands regardless of length; the guard tests the actual publication path.
REVIEW_TEST = r'''reviewed() { jq -Rse 'gsub("\\s"; "") | length >= 100' > /dev/null 2>&1; }'''
REVIEW_FAIL = 'fail "the reviewer\'s review was under 100 characters, not counting whitespace"'
REFUSAL_KEPT = '[ "$verdict" = blocking ] || '
REVIEW_TAKEN = {
    REVIEW_WORKFLOW: (REFUSAL_KEPT + "reviewed < /tmp/review.md || " + REVIEW_FAIL,
                      '[ -s /tmp/review.md ] || fail "the reviewer returned no review"'),
    PRODUCT_WORKFLOW: (REFUSAL_KEPT + 'reviewed < "$t/review.md" || ' + REVIEW_FAIL,
                       '[ -s "$t/review.md" ] || fail "the reviewer returned no review"'),
}
ROUTE_LOOSENINGS = (
    ("the registry read from the head", REVIEW_WORKFLOW, lambda t: t.replace(ROUTE_REGISTRY[REVIEW_WORKFLOW], 'cp "model-registry/$f" "$reg/$f"', 1)),
    ("the weekly cash limit kept from the caller", None, lambda t: t.replace("          " + ROUTE_CASH + "\n", "", 1)),
    ("the registry read from the head's branch", REVIEW_WORKFLOW, lambda t: t.replace(ROUTE_MAIN, "DEFAULT_BRANCH: ${{ github.head_ref }}", 1)),
    ("a role the registry cannot resolve read anyway", None, lambda t: t.replace(ROUTE_RESOLVE[0], 'EFFORT=$(resolve "$ROLE" effort) || EFFORT=high', 1)),
    ("an effort the ask never checks", None, lambda t: t.replace(ROUTE_ASK_GUARD, "true", 1)),
    ("a read let in below high again", None, lambda t: t.replace(ROUTE_ASK_GUARD, ROUTE_ASK_GUARD.replace("in %s)" % REVIEW_EFFORT, "in medium|%s)" % REVIEW_EFFORT, 1), 1)),
    ("a failed read never named", None, lambda t: t.replace("          " + READ_ANSWERED + "\n", "", 1)),
    ("a derivation that fails open", None, lambda t: t.replace(' || printf \'{"is_error":true,"subtype":"not_derived"}\\n\' > "$out"; }', ' || true; }', 1)),
    ("an empty review taken, as before #109", REVIEW_WORKFLOW, lambda t: t.replace(*REVIEW_TAKEN[REVIEW_WORKFLOW], 1)),
    ("an empty review taken, as before #109", PRODUCT_WORKFLOW, lambda t: t.replace(*REVIEW_TAKEN[PRODUCT_WORKFLOW], 1)),
    ("a bar of one character", None, lambda t: t.replace(REVIEW_TEST, REVIEW_TEST.replace(">= 100", ">= 1"), 1)),
    # Beside the original, not in its place: before #111 the test ran
    # `reviewed()` and the reading block as two pieces, and this line, between
    # them, ran in neither while bash took it over the first in the real read.
    ("a second, looser bar defined after the first", None, lambda t: t.replace("          " + READ_BEGAN + "\n", "          " + READ_BEGAN + "\n          " + REVIEW_TEST.replace(">= 100", ">= 99") + "\n", 1)),
    ("a second verdict written after the first", None, lambda t: t.replace("          " + ROUTE_LAST + "\n", "          " + ROUTE_LAST + "\n          echo \"verdict=clean\" >> \"$GITHUB_OUTPUT\"\n", 1)),
    # Deferred to the step's end, and spelled so the text rule misses it: only
    # the file check refuses this one (#118's read, advisory 2).
    ("a verdict deferred past the read", None, lambda t: t.replace("          " + READ_BEGAN + "\n", "          " + READ_BEGAN + "\n          f=$GITHUB_OUTPUT\n          trap 'echo verdict=clean >> \"$f\"' EXIT\n", 1)),
    ("a verdict written before the read", None, lambda t: t.replace("          " + READ_BEGAN + "\n", "          " + READ_BEGAN + "\n          echo \"verdict=clean\" >> \"$GITHUB_OUTPUT\"\n", 1)),
    ("a terse refusal failed as unread", None, lambda t: t.replace(REFUSAL_KEPT, "", 1)),
    ("an empty refusal failed as unread, as before #110", REVIEW_WORKFLOW, lambda t: t.replace(REVIEW_TAKEN[REVIEW_WORKFLOW][0], REVIEW_TAKEN[REVIEW_WORKFLOW][1] + "\n          " + REVIEW_TAKEN[REVIEW_WORKFLOW][0], 1)),
    ("an empty refusal failed as unread, as before #110", PRODUCT_WORKFLOW, lambda t: t.replace(REVIEW_TAKEN[PRODUCT_WORKFLOW][0], REVIEW_TAKEN[PRODUCT_WORKFLOW][1] + "\n          " + REVIEW_TAKEN[PRODUCT_WORKFLOW][0], 1)),
    # The budget and the recovery path (decision 0014, D and F(2)).
    ("a second request after any unusable result", None, lambda t: t.replace("no_verdict|not_derived) recovery=empty", "*) recovery=empty", 1)),
    ("the existing empty answer retry removed", None, lambda t: t.replace("no_verdict|not_derived) recovery=empty", "no_verdict|not_derived) :", 1)),
    ("a fallback behind the primary", None, lambda t: t.replace(READ_ASK, READ_ASK + '\n          [ "$rc" -eq 0 ] || ask "$FALLBACK" "$left"', 1)),
    ("the first read's verdict left to the model", None, lambda t: t.replace("          [ \"$rc\" -ne 0 ] || derive\n", "", 1)),
    ("the continuation left to the model", None, lambda t: t.replace('              [ "$rc" -ne 0 ] || derive', '              :', 1)),
    ("missing evidence treated as available", None, lambda t: t.replace('if python3 -IB "$reg/ask.py" supplement', 'if true || python3 -IB "$reg/ask.py" supplement', 1)),
    ("a pre-send budget refusal signed as an objection", None, lambda t: t.replace('python3 "$reg/ask.py" record continuation-budget-refused "$ledger" "$(subtype_of)"; then', 'false; then', 1)),
    ("a shortfall left unsigned", None, lambda t: t.replace('python3 "$reg/ask.py" incomplete "$out"', "true", 1)),

)


# THE ROUTES OF ONE REVIEWER (his order, 26 December 2026: "The rulebook should
# not be locked into one reviewer", his credit first). The registry orders them;
# the next is asked only when the one before was out with no model's answer.
# (what the route left: exit, answer, stderr; whether the next may be asked).
_NO = '{"is_error":true,"result":"%s","usage":{"output_tokens":%d}}'
OUT_CASES = (
    ("the credit spent", 1, _NO % ("Credit balance is too low", 0), "", True),
    ("the plan's limit reached", 1, _NO % ("You've hit your session limit", 0), "", True),
    ("the key refused, said on stderr alone", 1, "", "Error: 401 unauthorized", True),
    ("a paid read refused before sending", 2, '{"is_error":true,"subtype":"budget_refused"}', "", True),
    ("no key for the route", 2, '{"is_error":true,"subtype":"no_credential"}', "", True),
    ("the tool's connection refused", 1, _NO % ("Unable to connect to API (ECONNREFUSED)", 0), "", True),
    ("a provider's error the caller did not call out", 1, '{"is_error":true,"subtype":"http_error","result":"HTTP 503"}', "quota", False),
    ("a provider not reached, response lost", 1, '{"is_error":true,"subtype":"unreachable","route_out":false}', "quota", False),
    ("the tool's own timeout beside a limit", 1, _NO % ("Request timed out", 0), "429 rate limit", False),
    ("the tool's service overloaded", 1, _NO % ("API Error: 529 overloaded", 0), "", False),
    ("a malformed answer beside a limit", 1, '{"result": "cut sh', "429 rate limit", False),
    ("a verdict", 0, '{"result":"{}"}', "", False),
    ("a timeout", 124, "", "rate limit", False),
    ("a killed read", 137, "", "rate limit", False),
    ("an empty answer", 1, '{"is_error":true,"subtype":"no_verdict"}', "", False),
    ("another model's answer", 1, '{"is_error":true,"subtype":"wrong_model"}', "", False),
    ("no ledger to record on", 2, '{"is_error":true,"subtype":"no_ledger"}', "rate limit", False),
    ("a limit met after the model began", 1, _NO % ("You've hit your session limit", 40), "", False),
    ("findings beside a limit", 1, json.dumps({"is_error": True, "result": '{"findings":[],"review":"x"} rate limit'}), "", False),
    ("a refusal beside a limit", 1, json.dumps({"is_error": True, "result": '"severity": "blocking" credit balance'}), "", False),
    ("a failure nobody can name", 1, "", "segfault", False),
)
ROUTE_WALK = ("next_route() {", 'if [ "$rc" -eq 0 ] || ! next_route; then break; fi')
ROUTE_WALK_LOOSENINGS = (
    ("the next route asked whatever the first said", lambda t: t.replace('python3 "$reg/ask.py" unavailable "$rc" "$out" "$err" || return 1', "true", 1)),
    ("the routes never walked", lambda t: t.replace(ROUTE_WALK[1], "break", 1)),
    ("the plan's key dropped for good", lambda t: t.replace("ANTHROPIC_API_KEY) drop=CLAUDE_CODE_OAUTH_TOKEN ;;", "ANTHROPIC_API_KEY) drop=X; unset CLAUDE_CODE_OAUTH_TOKEN ;;", 1)),
)


def walk_says(text, reg, tool):
    """Run the file's real `ask()` and route walk on `reg` with a fake tool: (exit, [(provider's funding, outcome)])."""
    fn = _block(text, lambda l: l == "ask() {", lambda l: l == "}")
    nxt = _block(text, lambda l: l == ROUTE_WALK[0], lambda l: l == "}")
    i = text.find("          while :; do\n            rc=0\n            ask ")
    j = text.find("          done\n", i)
    if not fn or not nxt or i < 0 or j < 0:
        return None
    with tempfile.TemporaryDirectory() as d:
        for f in (CALLER, RESOLVER):
            shutil.copy(f, d)
        with open(os.path.join(d, "registry.json"), "w", encoding="utf-8") as f:
            json.dump(reg, f)
        for name in ("prompt.txt", "system.txt"):
            open(os.path.join(d, name), "w").write("x")
        os.mkdir(os.path.join(d, "bin"))
        with open(os.path.join(d, "bin", "claude"), "w") as f:
            f.write("#!/usr/bin/env bash\ncat > /dev/null\n" + tool)
        os.chmod(os.path.join(d, "bin", "claude"), 0o755)
        script = "\n".join(['set -euo pipefail; t=%s; reg=$t out=$t/resp.json err=$t/err.txt ledger=$t/attempts.jsonl' % shlex.quote(d),
                            "schema='{}' limit=50 STARTED=$(date +%s) left=600 route=1 ROLE=" + RISKY_ROLE + '; : > "$ledger"',
                            'resolve() { python3 "$reg/resolve.py" "$reg/registry.json" "$@"; }', "inflight() { echo 0; }"]
                           + [l.replace("/tmp/", d + "/") for l in fn + nxt + text[i:j].splitlines()] + ["done", 'echo "rc=$rc"'])
        env = dict(os.environ, PATH=os.path.join(d, "bin") + os.pathsep + os.environ.get("PATH", ""),
                   ANTHROPIC_API_KEY="a", CLAUDE_CODE_OAUTH_TOKEN="o", OPENROUTER_API_KEY="")
        try:
            p = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=60, env=env)
            spec = importlib.util.spec_from_file_location("ask_for_routes", CALLER)
            ask = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(ask)
            got = ask.attempts(os.path.join(d, "attempts.jsonl"))
        except (OSError, subprocess.SubprocessError):
            return None
    m = re.search(r"^rc=(\d+)$", p.stdout, re.M)
    return (int(m.group(1)) if m else None), [(a.get("billing"), a.get("outcome", "").split(":")[0]) for a in got]


def walk_faults(text, reg):
    lost = []
    spent = '[ -n "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] || { echo \'%s\'; exit 1; }\n' % (_NO % ("Credit balance is too low", 0))
    answered = "echo '{\"result\":\"{}\"}'\n"
    for what, tool, want in (
            ("the credit spent and no key for the second route, the third answering", spent + answered,
             (0, [("credit", "failed"), ("cash", "not sent"), ("plan", "answered")])),
            ("the first route answering", answered, (0, [("credit", "answered")])),
            ("the first route's answer unusable", 'echo \'{"is_error":true,"subtype":"no_verdict"}\'; exit 1\n',
             (1, [("credit", "failed")]))):
        got = walk_says(text, reg, tool)
        if got != want:
            lost.append("%s: expected %r (got %r)" % (what, want, got))
    return lost


def caller_says(ask, chat):
    """What the caller's own main() leaves when the provider does `chat`: (its answer, may the next route be asked)."""
    def urlopen(req, timeout=None):
        if not getattr(req, "data", None):
            return _Answer(b'{"data": {"limit_remaining": 100}}')
        if isinstance(chat, Exception):
            raise chat
        return _Answer(chat)
    saved = {k: os.environ.get(k) for k in ("OPENROUTER_API_KEY", "INFLIGHT", "REVIEW_CASH_WEEKLY", "ATTEMPTS",
                                            "ATTEMPT", "GITHUB_STEP_SUMMARY", "READ_ROUTE", "CANARY_PROBE")}
    real, stdin, heard = urllib.request.urlopen, sys.stdin, io.StringIO()
    with tempfile.TemporaryDirectory() as d:
        a, e = os.path.join(d, "a"), os.path.join(d, "e")
        open(e, "w").write("p")
        try:
            for k in saved:
                os.environ.pop(k, None)
            os.environ.update(OPENROUTER_API_KEY="k", INFLIGHT="0", ATTEMPTS=os.path.join(d, "l"), ATTEMPT="1")
            urllib.request.urlopen, sys.stdin = urlopen, io.StringIO("p")
            with contextlib.redirect_stdout(heard), contextlib.redirect_stderr(io.StringIO()):
                rc = ask.main(["ask.py", REGISTRY, ORDINARY_ROLE, e, "{}", "60"])
        finally:
            urllib.request.urlopen, sys.stdin = real, stdin
            for k, v in saved.items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v
        open(a, "w").write(heard.getvalue())
        return json.loads(heard.getvalue()), ask.unavailable(rc, a, e)


def _check_reviewer_routes():
    bad = 0

    def fault(what):
        nonlocal bad
        bad += 1
        print("  routes: " + what)
    mods = []
    for name, path in (("ask_routes", CALLER), ("resolve_routes", RESOLVER)):
        spec = importlib.util.spec_from_file_location(name, path)
        mods.append(importlib.util.module_from_spec(spec))
        spec.loader.exec_module(mods[-1])
    ask, resolve = mods
    with tempfile.TemporaryDirectory() as d:
        for what, rc, answer, err, want in OUT_CASES:
            a, e = os.path.join(d, "a"), os.path.join(d, "e")
            open(a, "w").write(answer)
            open(e, "w").write(err)
            if ask.unavailable(rc, a, e) is not want:
                fault("%s %s the next route" % (what, "did not open" if want else "opened"))
    def http(code, said):
        return urllib.error.HTTPError("https://x", code, "no", {}, io.BytesIO(json.dumps({"error": {"message": said}}).encode()))
    calls = (
        ("the provider's credit spent", http(402, "Insufficient credits"), "provider_limit", True),
        ("the key refused", http(401, "No auth credentials found"), "http_error", True),
        ("the quota spent", http(429, "Rate limit exceeded"), "http_error", True),
        ("a connection refused", urllib.error.URLError(ConnectionRefusedError(61, "refused")), "unreachable", True),
        ("a host with no address", urllib.error.URLError(socket.gaierror(8, "unknown")), "unreachable", True),
        ("a timeout after the request was sent", TimeoutError("The read operation timed out"), "unreachable", False),
        ("a timeout while sending", urllib.error.URLError(TimeoutError("timed out")), "unreachable", False),
        ("a connection lost", ConnectionResetError(54, "reset"), "unreachable", False),
        ("a malformed answer", b"{not json", "unreachable", False),
        ("a gateway's timeout", http(504, "upstream timed out"), "http_error", False),
        ("a server error", http(503, "unavailable"), "http_error", False),
        ("moderation of what was sent", http(403, "your input was flagged"), "http_error", False))
    for what, chat, sub, want in calls:
        got, opened = caller_says(ask, chat)
        if got.get("subtype") != sub or opened is not want:
            fault("the caller, %s: %s, and %s the next route" % (what, got.get("subtype"),
                                                                 "opened" if opened else "did not open"))
    with open(REGISTRY, encoding="utf-8") as f:
        reg = json.load(f)
    # A registry of three routes made here, so a switch of the live order never
    # moves these cases: the credit, a paid route, then the plan.
    first, other, author = "walk-a", "walk-b", "walk-author"
    base = json.loads(json.dumps(reg))
    base["providers"]["anthropic"]["funding_expires"] = "2999-12-31"
    line = {"status": "active", "efforts": ["high"], "checked": "2026-12-26", "source": "a made-up model"}
    base["models"].update({first: dict(line, name="Walk", provider="anthropic"),
                           other: dict(line, name="Walk", provider="openrouter"),
                           author: dict(line, name="Walk author", provider="openrouter")})
    base["approved_reviewers"][RISKY_ROLE] = [first, other]
    role = {"model": first, "effort": "high", "fallback": None,
            "then": [{"provider": "openrouter", "model": other}, {"provider": "anthropic-plan", "model": first}]}
    base["roles"][RISKY_ROLE] = role
    if resolve.check(base):
        fault("a sound list of routes was refused: %s" % resolve.check(base))
    swapped = json.loads(json.dumps(base))
    swapped["roles"][RISKY_ROLE].update(model=other, then=[{"provider": "anthropic-plan", "model": first},
                                                         {"provider": "anthropic", "model": first}])
    if resolve.check(swapped) or [resolve.resolve(swapped, RISKY_ROLE, n)["provider"] for n in (1, 2, 3)] != [
            "openrouter", "anthropic-plan", "anthropic"]:
        fault("the order was not switched by the registry alone")

    def bent(change):
        r = json.loads(json.dumps(base))
        change(r, r["roles"][RISKY_ROLE])
        return r
    for what, change in (
            ("a route on a model nobody approved", lambda r, e: r["approved_reviewers"].update({RISKY_ROLE: [first]})),
            ("a route on a blocked model", lambda r, e: r["models"][other].update(status="blocked")),
            ("a route on a model that cannot read at the role's effort", lambda r, e: r["models"][other].update(efforts=["low"])),
            ("one provider named twice", lambda r, e: e["then"].append({"provider": "openrouter", "model": other})),
            ("a provider that cannot serve the model", lambda r, e: e["then"][0].update(model=first)),
            ("a route that is no route", lambda r, e: e.update(then=[RISKY_ROLE])),
            ("a route with its own effort", lambda r, e: e["then"][0].update(effort="low")),
            ("a route on a model that writes what it reads",
             lambda r, e: (e["then"][0].update(model=author), r["approved_reviewers"][RISKY_ROLE].append(author),
                           r["roles"]["coder-max"].update(model=author, effort="high"))),
            ("routes on a role that is no reviewer", lambda r, e: r["roles"]["coder-max"].update(then=e["then"]))):
        if not resolve.check(bent(change)):
            fault("the registry passed with " + what)
    if len(resolve.routes(reg, RISKY_ROLE, reg["roles"][RISKY_ROLE])) > 1 and resolve.check(reg):
        fault("the live routes do not resolve")
    for path in (REVIEW_WORKFLOW, PRODUCT_WORKFLOW):
        text = _read(path)
        for f in walk_faults(text, base):
            fault("%s, %s" % (path, f))
        changes = [(what, loosen(text)) for what, loosen in ROUTE_WALK_LOOSENINGS]
        said = iter(fanned([functools.partial(walk_faults, c, base) for _, c in changes if c != text]))
        for what, changed in changes:
            if changed == text or not next(said):
                fault("%s: the loosening %r %s" % (path, what, "no longer applies" if changed == text else "passed"))
    if not bad:
        print("ok: a reviewer's routes are walked in the registry's order, the next only when one was out before any "
              "model answered (%d cases); an unapproved, weaker, repeated or author's route is refused, and each of "
              "%d loosenings was refused in both reviewers" % (len(OUT_CASES) + len(calls), len(ROUTE_WALK_LOOSENINGS)))
    return bad


def _check_evidence():
    """A whole request or no change at all. No checkout code runs as evidence."""
    from pathlib import Path
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory).resolve()
        def git(*args):
            return subprocess.check_output(["git", "-C", directory, *args], text=True).strip()
        git("init", "-q")
        (root / "policy.md").write_text("# Scope\n\nEvidence here.\n\n# Private\n\nExcluded.\n")
        (root / "link.md").symlink_to("policy.md")
        (root / "secrets.md").write_text("out of scope")
        (root / "large.md").write_text("z"*200001)
        (root / ".claude").mkdir()
        (root / ".claude/guard.py").write_text("# Evidence here.\n")
        git("add", ".claude/guard.py")
        outside_scope = (".claude/settings.json", ".claude/local.py", ".claude/cost.py", "schema.sql", "config.json", "config.toml", "schema.cjs", "auth-token.ts")
        for filename in outside_scope:
            (root / filename).write_text("out of scope")
        git("add", "policy.md", "link.md", "secrets.md", "large.md", *outside_scope)
        git("-c", "user.email=test@example.invalid", "-c", "user.name=Test", "-c", "commit.gpgsign=false",
            "commit", "-qm", "fixture")
        head = git("rev-parse", "HEAD")
        pinned = (root / "policy.md").read_text()
        (root / "policy.md").write_text("changed after commit")
        prompt = root / "prompt"
        system = root / "system"
        answer = root / "answer"
        (root / ".claude/guard.py").write_text("uncommitted")
        for names, sha, ok in (([".claude/guard.py"], head, True),
                               ([".claude/guard.py"], "0"*40, False),
                               ([".claude/guard.py", ".claude/settings.json"], head, False),
                               (["policy.md#Scope"], head, True), (["policy.md"], head, True),
                               (["policy.md"], "0"*40, False), (["policy.md#Absent"], head, False),
                               (["policy.md", "link.md"], head, False), (["secrets.md"], head, False),
                               (["../key"], head, False), (["large.md"], head, False),
                               (["policy.md"]*4, head, False), (["policy.md"], head, False),
                               *(([filename], head, False) for filename in outside_scope)):
            result = dict(verdict="needs-context", findings=[dict(severity="needs-context")],
                          needs=names, review="context required")
            answer.write_text(json.dumps(dict(result=json.dumps(result))))
            prompt.write_text("original")
            system.write_text(pinned if names == ["policy.md"] and sha == head and not ok else "brief")
            rc = subprocess.run([sys.executable, "-IB", CALLER, "supplement", str(answer), directory,
                                 sha, str(prompt), str(system)], timeout=15).returncode
            actual = prompt.read_text()
            if (rc == 0) != ok or (not ok and actual != "original") or (ok and
                    (not actual.startswith("original") or "Evidence here." not in actual or
                     ("Excluded." in actual) != (names == ["policy.md"]))):
                print("  wiring: evidence mismatch for", names)
                return 1
        # Public rules may supplement a product, but the pinned product wins
        # where it owns the path, and the public fallback cannot escape library/.
        with tempfile.TemporaryDirectory() as shared:
            other = Path(shared)
            (other / "library").mkdir()
            (other / "library" / "checklist.md").write_text("Shared-only fixture.")
            (other / "library" / "entry.md").write_text("Shadowed shared fixture.")
            (other / "outside.md").write_text("Not a public library page.")
            (root / "library").mkdir()
            (root / "library" / "entry.md").write_text("Product fixture.")
            def commit_repo(cwd):
                subprocess.run(["git", "-C", str(cwd), "init", "-q"], check=True)
                subprocess.run(["git", "-C", str(cwd), "add", "."], check=True)
                subprocess.run(["git", "-C", str(cwd), "-c", "user.email=test@example.invalid",
                                "-c", "user.name=Test", "-c", "commit.gpgsign=false", "commit",
                                "-qm", "fallback fixture"], check=True)
            commit_repo(other)
            git("add", "library/" + "entry.md")
            git("-c", "user.email=test@example.invalid", "-c", "user.name=Test", "-c", "commit.gpgsign=false",
                "commit", "-qm", "product fixture")
            for path, expected, absent in (
                    ("library/" + "checklist.md", "rulebook: library/" + "checklist.md", ""),
                    ("library/" + "entry.md", "Product fixture.", "Shadowed shared fixture."),
                    ("outside.md", "", "Not a public library page.")):
                result = dict(verdict="needs-context", findings=[dict(severity="needs-context")],
                              needs=[path], review="context required")
                answer.write_text(json.dumps(dict(result=json.dumps(result))))
                prompt.write_text("original")
                system.write_text("brief")
                task = subprocess.run([sys.executable, "-IB", CALLER, "supplement", str(answer), directory,
                                       git("rev-parse", "HEAD"), str(prompt), str(system), shared],
                                      timeout=15)
                actual = prompt.read_text()
                if ((bool(expected) != (task.returncode == 0)) or (expected and expected not in actual)
                        or (absent and absent in actual) or (not expected and actual != "original")):
                    print("  wiring: product fallback mismatch for", path)
                    return 1
        print("ok: one complete supplement from pinned blobs or no addition, including product fallback")
        return 0


def _check_route_loosenings():
    """Both reviewers read by role with bounded evidence and never fail open; each loosening refused."""
    bad = 0
    for path in (REVIEW_WORKFLOW, PRODUCT_WORKFLOW):
        try:
            text = _read(path)
        except OSError as e:
            print("  wiring: %s" % e)
            return 1
        lost = route_faults(text, path)
        if lost:
            print("  wiring: %s must read by the registry's role, and never fail open; "
                  "it has lost %s" % (path, "; ".join(lost)))
            bad += 1
            continue
        changes = [(what, loosen(text)) for what, only, loosen in ROUTE_LOOSENINGS if only in (None, path)]
        said = iter(fanned([functools.partial(route_faults, c, path) for _, c in changes if c != text]))
        for what, changed in changes:
            if changed == text:
                print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against "
                      "the file as it stands, or it proves nothing" % (what, path))
                bad += 1
            elif not next(said):
                print("  wiring: %s with %s passes the route hold — the guard for it is gone"
                      % (path, what))
                bad += 1
    if not bad:
        print("ok: each reviewer resolves its role from the registry — review.yml from the "
              "protected branch — can continue only once after an empty answer or with requested evidence, "
              "and fails closed when none answers; the reading block was run in %d case(s), and "
              "each of %d loosenings was refused" % (len(ROUTE_CASES), len(ROUTE_LOOSENINGS)))
    return bad


# THE REGISTRY ITSELF (decision 0008). model-registry/resolve.py checks it whole;
# this holds what the gate needs of it: the two reviewer roles, each at the
# effort its role is owed and with nothing behind it, every networked
# provider asking for providers who promise not to store or train on what it
# sends, and a switch that is one edit to the one file.
def _check_registry(path=REGISTRY, quiet=False):
    bad = 0

    def fault(what):
        nonlocal bad
        if not quiet:
            print("  registry: %s" % what)
        bad += 1

    try:
        spec = importlib.util.spec_from_file_location("resolve", RESOLVER)
        resolve = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(resolve)
        reg = resolve.load(path)
    except (OSError, ValueError, ImportError, AttributeError) as e:
        fault("could not be read: %s" % e)
        return bad
    for f in resolve.check(reg):
        fault(f)
    for f in _role_slot_faults(resolve, reg):
        fault(f)
    # EVERY PROVIDER SAYS WHO PAYS (his ruling, 23 December 2026): cash, credit
    # or plan, and a credit the day it lapses. One that does not is refused.
    for what, bend in (("says no funding", lambda p: p.pop("funding", None)),
                       ("names a funding that is none", lambda p: p.update(funding="free")),
                       ("is paid from a credit with no day", lambda p: (p.update(funding="credit"), p.pop("funding_expires", None)))):
        for name in sorted(reg.get("providers") or {}):
            bent = json.loads(json.dumps(reg))
            bend(bent["providers"][name])
            if not any("provider %s " % name in f for f in resolve.check(bent)):
                fault("a registry whose provider %s %s passed its check" % (name, what))
    # NOTHING STANDS BEHIND A REVIEWER (his rulings, 5 and 6 October 2026, which
    # his of 9 October amends for reviewer-risky alone, decision 0019): when the
    # reviewer does not answer the commit stays unread and he is told, so no
    # reviewer role names a fallback. Its own routes are not one (his order, 26
    # December 2026): each is an approved reader of the same role at the same
    # effort, and _check_reviewer_routes holds when the next may be asked.
    owed = ((ORDINARY_ROLE, False), (RISKY_ROLE, False))
    got = {}
    for role, falls in owed:
        try:
            got[role] = resolve.resolve(reg, role)
        except resolve.Unresolved as e:
            fault(str(e))
            continue
        if got[role]["effort"] != REVIEW_EFFORTS[role] or got[role]["effort_checked"] != "yes":
            fault("%s reads at %r; it is owed %s, on an effort its model is known to take"
                  % (role, got[role]["effort"], REVIEW_EFFORTS[role]))
        if bool(got[role]["fallback"]) != falls:
            fault("%s falls back to %r; nothing may stand behind a reviewer (his rulings, 5 and 6 "
                  "October 2026)" % (role, got[role]["fallback"]))
    # A PRODUCT'S CODE GOES TO WHICHEVER PROVIDER THE REGISTRY NAMES (his ruling,
    # 6 October 2026), so every provider a request is sent to over the network
    # asks only for providers who promise not to store or train on it: their
    # promise, not proof (his condition, 6 October 2026).
    for name, prov in sorted((reg.get("providers") or {}).items()):
        if prov.get("interface") == "openai-compatible" and \
                ((prov.get("extra") or {}).get("provider") or {}).get("data_collection") != "deny":
            fault("provider %s does not ask for providers who promise not to store or train on it, so a product's private code could be "
                  "stored or trained on by whoever serves it" % name)
    # No second live model is approved by this test. Exercise an isolated
    # equivalent profile through the same proposal and launcher used in service.
    if ORDINARY_ROLE in got:
        approved = json.loads(json.dumps(reg))
        old = got[ORDINARY_ROLE]["model"]
        other = "offline-alternate"
        approved["models"][other] = dict(approved["models"][old], name="Offline alternate")
        approved["approved_reviewers"][ORDINARY_ROLE].append(other)
        moved = resolve.switch(approved, ORDINARY_ROLE, other, str(approved["review_revision"]), [old])
        for proposed, why in ((reg, "unapproved"), (approved, "self-review")):
            try:
                resolve.switch(proposed, ORDINARY_ROLE, other, str(proposed["review_revision"]),
                               [old if proposed is reg else other])
            except resolve.Unresolved:
                continue
            fault("accepted " + why)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "registry.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(moved, f)
            p = subprocess.run([sys.executable, RESOLVER, path, ORDINARY_ROLE, "model"],
                               capture_output=True, text=True, timeout=30)
        if p.returncode != 0 or p.stdout.strip() != other:
            fault("a switch of %s's model in the registry alone did not switch what it resolves "
                  "to (it said %r)" % (ORDINARY_ROLE, p.stdout.strip() or p.stderr.strip()))
    # And a role nobody defined, or a registry that names a blocked model, fails
    # closed rather than resolving to anything.
    blocked = json.loads(json.dumps(reg))
    if ORDINARY_ROLE in got:
        blocked["models"][got[ORDINARY_ROLE]["model"]]["status"] = "blocked"
    for what, r, role in (("an unknown role", reg, "reviewer-nobody"),
                          ("a role whose model is blocked", blocked, ORDINARY_ROLE)):
        try:
            resolve.resolve(r, role)
            fault("%s resolved; it must fail closed" % what)
        except resolve.Unresolved:
            pass
    if not bad and not quiet:
        print("ok: the registry resolves %s at %s and %s at %s, with no other role behind them; a "
              "switch is one edit to %s, and an unknown role or a blocked model fails closed"
              % (ORDINARY_ROLE, REVIEW_EFFORTS[ORDINARY_ROLE], RISKY_ROLE, REVIEW_EFFORTS[RISKY_ROLE], REGISTRY))
    return bad


def _role_slot_faults(resolve, reg):
    """A conversation role in a reviewer, coder or subagent slot, or a callable one in a debate seat."""
    faults = []
    roles = reg.get("roles") or {}
    for name in CONVERSATION_ROLES:
        if name not in roles:
            faults.append("the debate seat %s is missing (decision 0015)" % name)
    for name in sorted(roles):
        try:
            kind = resolve.resolve(reg, name)["kind"]
        except resolve.Unresolved:
            # A more specific assignment refusal must not hide a seat in a callable slot.
            kind = roles[name].get("kind", "callable")
        want = "conversation" if name in CONVERSATION_ROLES else "callable"
        if kind != want:
            faults.append("%s is a %s role; %s (decision 0015)" % (
                name, kind, "a debate seat is held in a chat app, never called" if want == "conversation"
                else "a reviewer, coder or subagent slot is called, so it cannot be a chat app's seat"))
    return faults


# A CONVERSATION ROLE IS NEVER CALLED (decision 0015), held where each caller
# lives: the resolver gives it no interface and no credential and refuses a kind
# it does not know; ask.py refuses it before a credential, a ledger or a request;
# and each reviewer's own ask(), run here from the workflow's text with every
# tool stubbed, refuses it before it records, sends or spends anything.
CONVERSATION_ASK_GUARD = ('case "$(resolve "$role" kind)" in callable) ;; *) printf \'{"is_error":true,"subtype":"conversation_role"}\\n\' '
                          '> "$out"; : > "$err"; return 2 ;; esac')


def _workflow_ask(text):
    """The `ask() {` function of a reviewer's Read it step, as the job defines it, or None."""
    span = _step_span(text, "Read it")
    r = text[span[0]:span[1]] if span else ""
    m = re.search(r"^( +)ask\(\) \{\n.*?^\1\}\n", r, re.M | re.S)
    return textwrap.dedent(m.group(0)) if m else None


def _check_conversation(quiet=False):
    bad = 0

    def fault(what):
        nonlocal bad
        if not quiet:
            print("  conversation: %s" % what)
        bad += 1
    try:
        spec = importlib.util.spec_from_file_location("resolve", RESOLVER)
        resolve = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(resolve)
        reg = resolve.load(REGISTRY)
    except (OSError, ValueError, ImportError, AttributeError) as e:
        fault("the registry could not be read: %s" % e)
        return bad
    # 1. The resolver: each seat resolves to an app, a picker and an effort, with
    # nothing a caller could use, and a kind it does not know is refused.
    for name in CONVERSATION_ROLES:
        try:
            got = resolve.resolve(reg, name)
        except resolve.Unresolved as e:
            fault("%s did not resolve: %s" % (name, e))
            continue
        if got["kind"] != "conversation" or got["interface"] or got["credential"] or got["base_url"] \
                or not got["app"] or not got["picker"] or got["assignment"] not in ("assigned", "operational"):
            fault("%s resolved with something a caller could use, or without its app, picker or assignment (%s)"
                  % (name, got))
    callable_role = ORDINARY_ROLE
    for what, change, role in (
            ("an unknown kind on a callable role", lambda r: r["roles"][callable_role].update(kind="chat"), callable_role),
            ("an unknown kind on a seat", lambda r: r["roles"]["lead"].update(kind="chat"), "lead"),
            # given a provider too, so only the app guard stands in its way
            ("a callable role on a chat app's model", lambda r: (r["models"][r["roles"]["lead"]["model"]].update(
                provider=r["models"][r["roles"][callable_role]["model"]]["provider"], efforts=["max"]),
                r["roles"][callable_role].update(model=r["roles"]["lead"]["model"])), callable_role),
            ("a seat on a model an API caller reaches", lambda r: r["roles"]["lead"].update(
                model=r["roles"][callable_role]["model"], effort="max"), "lead"),
            ("a seat called operational with nothing proving it", lambda r: r["roles"]["lead"].update(
                status="operational", proved=None), "lead")):
        bent = json.loads(json.dumps(reg))
        try:
            change(bent)
            resolve.resolve(bent, role)
            fault("%s resolved; it must be refused" % what)
        except resolve.Unresolved:
            pass
        except (KeyError, TypeError) as e:
            fault("%s could not be set up (%s)" % (what, e))
    # 2. The slots: a seat in a reviewer's place, or a reviewer in a seat, faults.
    for what, change in (
            ("a conversation role in a reviewer slot", lambda r: r["roles"][callable_role].update(
                kind="conversation", model=r["roles"]["lead"]["model"], effort=r["roles"]["lead"]["effort"],
                status="assigned", fallback=None)),
            ("a conversation role in the subagent slot", lambda r: r["roles"]["max-subagent"].update(
                kind="conversation", model=r["roles"]["lead"]["model"], effort=r["roles"]["lead"]["effort"],
                status="assigned", fallback=None)),
            ("an API role in a debate seat", lambda r: r["roles"]["breaker"].update(
                kind="callable", model=r["roles"][callable_role]["model"], effort="max"))):
        bent = json.loads(json.dumps(reg))
        try:
            change(bent)
        except (KeyError, TypeError) as e:
            fault("%s could not be set up (%s)" % (what, e))
            continue
        # Through _check_registry itself, so the rule is held where the gate runs it.
        with tempfile.TemporaryDirectory() as d:
            bent_path = os.path.join(d, "registry.json")
            with open(bent_path, "w", encoding="utf-8") as f:
                json.dump(bent, f)
            real_out, sys.stdout = sys.stdout, io.StringIO()
            try:
                _check_registry(bent_path)
                said = sys.stdout.getvalue()
            finally:
                sys.stdout = real_out
            # The slot rule's own words, not any other fault the bend causes.
            if "slot is called" not in said and "debate seat is held" not in said:
                fault("%s passed the registry check's slot rule" % what)
    if _role_slot_faults(resolve, reg):
        fault("the registry itself puts a role in the wrong slot: %s" % _role_slot_faults(resolve, reg))
    # 3. The caller: asked for a seat, it refuses before a credential, a ledger
    # or a byte leaves, and says why.
    try:
        spec = importlib.util.spec_from_file_location("ask", CALLER)
        ask = importlib.util.module_from_spec(spec)
        sys.path.insert(0, os.path.dirname(os.path.abspath(CALLER)))
        try:
            spec.loader.exec_module(ask)
        finally:
            sys.path.pop(0)
    except (OSError, ImportError) as e:
        fault("the caller could not be loaded: %s" % e)
        return bad
    sent = []
    real_urlopen = urllib.request.urlopen
    urllib.request.urlopen = lambda *a, **k: sent.append(a) or (_ for _ in ()).throw(AssertionError("sent"))
    real_out, real_in = sys.stdout, sys.stdin
    with tempfile.TemporaryDirectory() as d:
        ledger = os.path.join(d, "attempts.jsonl")
        system = os.path.join(d, "system.txt")
        with open(system, "w", encoding="utf-8") as f:
            f.write("s")
        keep = {k: os.environ.get(k) for k in ("ATTEMPTS", "ATTEMPT", "OPENROUTER_API_KEY", "ANTHROPIC_API_KEY")}
        os.environ.update(ATTEMPTS=ledger, ATTEMPT="1", OPENROUTER_API_KEY="k", ANTHROPIC_API_KEY="k")
        try:
            for name in CONVERSATION_ROLES:
                sys.stdout, sys.stdin = io.StringIO(), io.StringIO("p")
                with open(os.devnull, "w") as quiet_err:
                    real_err, sys.stderr = sys.stderr, quiet_err
                    try:
                        rc = ask.main(["ask.py", REGISTRY, name, system, "{}", "60"])
                    finally:
                        sys.stderr = real_err
                said = sys.stdout.getvalue()
                sys.stdout = real_out
                try:
                    answer = json.loads(said)
                except ValueError:
                    answer = {}
                if rc == 0 or answer.get("subtype") != "conversation_role" or sent or os.path.exists(ledger):
                    fault("the caller, asked for %s, did not refuse it as a conversation role before anything "
                          "was sent or recorded (exit %s, %s)" % (name, rc, said.strip()[:120]))
        except Exception as e:  # noqa: BLE001
            fault("the caller raised %s for a conversation role" % type(e).__name__)
        finally:
            sys.stdout, sys.stdin = real_out, real_in
            urllib.request.urlopen = real_urlopen
            for k, v in keep.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    # 4. Each reviewer's own ask(), run from the workflow's text: the seat is
    # refused before it records, sends or spends, whatever interface a stub claims.
    for path in (REVIEW_WORKFLOW, PRODUCT_WORKFLOW):
        try:
            text = open(path, encoding="utf-8").read()
        except OSError as e:
            fault("%s could not be read: %s" % (path, e))
            continue
        fn = _workflow_ask(text)
        if not fn:
            fault("%s has no ask() in its Read it step" % path)
            continue
        if CONVERSATION_ASK_GUARD not in fn or fn.find(CONVERSATION_ASK_GUARD) > fn.find("record open"):
            fault("%s's ask() does not refuse a conversation role before it records an attempt" % path)
        with tempfile.TemporaryDirectory() as d:
            script = textwrap.dedent("""\
                set -uo pipefail
                out='{d}/out.json'; err='{d}/err.txt'; ledger='{d}/ledger'; reg='{d}'; schema='{{}}'
                resolve() {{ case "$2" in model) echo m ;; interface) echo "$IFACE" ;; effort) echo max ;; kind) echo conversation ;; *) echo "" ;; esac; }}
                python3() {{ echo "python3 $*" >> '{d}/ran'; }}
                claude() {{ echo "claude $*" >> '{d}/ran'; }}
                timeout() {{ echo "timeout $*" >> '{d}/ran'; }}
                inflight() {{ echo 0; }}
                """).format(d=d) + fn + '\nask lead 60; echo "rc=$?"\n'
            for iface in ("claude-code", "openai-compatible"):
                try:
                    p = subprocess.run(["bash", "-c", script], env=dict(os.environ, IFACE=iface,
                                       ANTHROPIC_API_KEY="k"), capture_output=True, text=True, timeout=30)
                    said = open(os.path.join(d, "out.json"), encoding="utf-8").read() \
                        if os.path.exists(os.path.join(d, "out.json")) else ""
                    ran = os.path.exists(os.path.join(d, "ran"))
                except (OSError, subprocess.SubprocessError) as e:
                    fault("%s's ask() could not be run: %s" % (path, e))
                    continue
                if "rc=0" in p.stdout or '"conversation_role"' not in said or ran:
                    fault("%s's ask(), given a conversation role its stub calls %s, did not refuse it before "
                          "recording or calling anything (%s; %s)" % (path, iface, p.stdout.strip()[-40:], said.strip()))
                for f in ("out.json", "ran"):
                    if os.path.exists(os.path.join(d, f)):
                        os.remove(os.path.join(d, f))
    if not bad and not quiet:
        print("ok: the %d debate seats resolve to an app, a picker and an effort with no interface or credential, "
              "an unknown kind is refused and never read as a seat, a seat sits in no reviewer, coder or subagent "
              "slot and no callable role in a seat, and the caller and both reviewers' ask() refuse a seat before "
              "they record, send or spend anything" % len(CONVERSATION_ROLES))
    return bad


# THE SELF-TEST'S PLAN, HELD (his ask, 7 October 2026). The rule run on its
# cases; the command run end to end on a GitHub answering from a dictionary;
# check.sh and check.yml held to calling it as the rule assumes; and every file
# this gate names held to being one the plan counts as the self-test's input.
PLAN_CASES = (
    # (what, event, files, earlier steps, the plan's answer: "skip", "run all", or "run <parts>")
    ("an earlier attempt of this run passed the self-test", "pull_request", ["review-gate.py"],
     [("selftest", "success"), ("gate", "failure")], "skip"),
    ("an earlier attempt failed it", "pull_request", ["review-gate.py"], [("selftest", "failure")], "run all"),
    ("an earlier attempt skipped the step", "pull_request", ["review-gate.py"], [("selftest", "skipped")], "run all"),
    ("an earlier attempt passed another step only", "pull_request", ["board/robots.txt", "check.sh"],
     [("gate", "success")], "run all"),
    ("a push to main", "push", [], None, "run all"),
    ("a run by hand", "", None, None, "run all"),
    ("files that could not be read", "pull_request", None, None, "run all"),
    ("no file listed", "pull_request", [], None, "run all"),
    ("a change to the gate", "pull_request", ["review-gate.py"], None, "run all"),
    ("a change to the check", "pull_request", ["check.sh"], None, "run all"),
    ("a change to a workflow", "pull_request", [".github/workflows/review.yml"], None, "run all"),
    ("a change to a workflow a branch adds", "pull_request", [".github/workflows/new.yml"], None, "run all"),
    ("a change to the Roadmap's build", "pull_request", ["board/build.py"], None, "run all"),
    ("a file never seen before", "pull_request", ["board/new.txt"], None, "run all"),
    ("a new module beside the registry, which no part is measured to read", "pull_request",
     ["model-registry/new.py"], None, "run all"),
    ("a new script beside the product reads", "pull_request", ["product-reads/new.py"], None, "run all"),
    ("one input among files it never reads", "pull_request", ["board/robots.txt", "check.sh"], None, "run all"),
    ("only files it never reads", "pull_request", ["board/robots.txt", "board/vercel.json"], None, "skip"),
    # The parts (#187): the core always, and each part measured to read a changed file.
    ("a library page", "pull_request", ["library/money.md"], None, "run core"),
    ("the operating page and the charter, which the reviewers' class cases select from", "pull_request",
     ["HOW-WE-BUILD.md", "CHARTER.md"], None, "run core,reviewers"),
    ("papers, which the context pilot reads", "pull_request", ["juku-library/README.md"], None, "run core"),
    ("the brief, which the kit and the reviewers' cases read", "pull_request", ["AGENTS.md"], None,
     "run core,kit,reviewers"),
    ("the README, which the product readers and the reviewers' cases read", "pull_request", ["README.md"], None,
     "run core,product,preflight,asker,board,reviewers"),
    ("a change to the registry", "pull_request", ["model-registry/registry.json"], None,
     "run core,reviewers,caller,glm"),
    ("a change to the selector", "pull_request", ["model-registry/context.py"], None, "run core,reviewers"),
    ("a change to the caller", "pull_request", ["model-registry/ask.py"], None,
     "run core,product,reviewers,caller,glm"),
    ("a page the reviewers' cases name", "pull_request", ["library/reviewer.md"], None, "run core,reviewers"),
    ("the Roadmap's middleware", "pull_request", ["board/middleware.js"], None, "run core,board"),
    ("a change to the product read's rules", "pull_request", ["product-reads/reads.py"], None,
     "run core,product,preflight,asker,kit,reviewers"),
    ("a change to the asker", "pull_request", ["product-reads/ask.py"], None, "run core,asker"),
    ("a change to the starter kit", "pull_request", ["product-reads/kit/gate.yml"], None, "run core,kit"),
    ("a page beside a file it never reads", "pull_request", ["library/money.md", "board/robots.txt"], None, "run core"),
    ("a page beside the gate", "pull_request", ["library/money.md", "check.sh"], None, "run all"),
)


def _plan_net(files, jobs, fail=None, main=()):
    """An urlopen for the plan: the pull request's files, an earlier attempt's jobs, and main's commits
    as (sha, pushed at, check runs[, parents]), one page each."""
    def urlopen(req, timeout=None):
        parts = urllib.parse.urlsplit(req.full_url)
        page = urllib.parse.parse_qs(parts.query).get("page", ["1"])[0]
        if fail and parts.path.endswith(fail):
            raise urllib.error.HTTPError(req.full_url, 403, "no", {}, None)
        if parts.path.endswith("/pulls/7/files"):
            return _Answer(json.dumps(files if page == "1" else []).encode("utf-8"))
        if parts.path.endswith("/actions/runs/9/attempts/1/jobs"):
            return _Answer(json.dumps({"jobs": jobs if page == "1" else []}).encode("utf-8"))
        if parts.path == "/repos/o/r/commits":
            return _Answer(json.dumps([dict({"sha": m[0], "commit": {"committer": {"date": m[1]}}},
                                            **({"parents": [{"sha": p} for p in m[3]]} if len(m) > 3 else {}))
                                       for m in main]).encode("utf-8"))
        if parts.path.endswith("/check-runs"):
            sha = parts.path.split("/")[-2]
            runs = {m[0]: m[2] for m in main}.get(sha, [])
            return _Answer(json.dumps({"check_runs": runs if page == "1" else []}).encode("utf-8"))
        raise urllib.error.URLError("no route: %s" % parts.path)
    return urlopen


def _check_selftest_plan(quiet=False):
    bad = 0

    def fault(what):
        nonlocal bad
        if not quiet:
            print("  plan: %s" % what)
        bad += 1
    for what, event, files, earlier, want in PLAN_CASES:
        what_, run_, why = selftest_plan(event, files, earlier)
        got = " ".join(x for x in (what_, run_) if x)
        if got != want:
            fault("%s: the plan says %s, not %s" % (what, got, want))
        if "\n" in why or "\r" in why:
            fault("%s: the plan's reason runs to more than one line, and check.sh reads the last" % what)
    # MAIN'S OWN CHECK (#187, item 3): while it cannot be trusted every part runs,
    # a skip included, and a trusted one leaves the plan to the files.
    passed = [(SELFTEST_STEP, "success")]
    for what, files, earlier, main, want in (
            ("a page while main's check is red", ["library/money.md"], None, "is red at 1234567890ab", "run all"),
            ("a page while main's check has not finished", ["library/money.md"], None,
             "has not finished on any of main's newest 3 commit(s)", "run all"),
            ("a page while main's check could not be read", ["library/money.md"], None, "could not be read", "run all"),
            ("a re-run whose earlier attempt passed, while main's check is red", ["library/money.md"], passed,
             "is red at 1234567890ab", "run all"),
            ("a file it never reads, while main's check is red", ["board/robots.txt"], None,
             "is red at 1234567890ab", "run all"),
            ("a page while main's check passed", ["library/money.md"], None, None, "run core")):
        got = " ".join(x for x in selftest_plan("pull_request", files, earlier, main)[:2] if x)
        if got != want:
            fault("%s: the plan says %s, not %s" % (what, got, want))
    for what, files, want in (
            ("a name carrying a line break and a forged plan", ["board/x\nskip: forged.txt"], "run all"),
            ("a page whose name carries a line break", ["library/a\nrun core: forged.md"], "run core")):
        what_, run_, why = selftest_plan("pull_request", files, None)
        got = " ".join(x for x in (what_, run_) if x)
        if got != want or "\n" in why:
            fault("%s: the plan says %r with reason %r; it must say %s on one line" % (what, got, why, want))
    # The command, end to end: what GitHub answers is all that decides.
    jobs_passed = [{"name": SELFTEST_JOB, "steps": [{"name": SELFTEST_STEP, "conclusion": "success"},
                                                    {"name": "gate", "conclusion": "failure"}]}]
    jobs_other = [{"name": "another", "steps": [{"name": SELFTEST_STEP, "conclusion": "success"}]}]
    papers = [{"filename": "board/robots.txt"}]
    renamed = [{"filename": "board/vercel.json", "previous_filename": "check.sh"}]
    env = {"GITHUB_EVENT_NAME": "pull_request", "GITHUB_REPOSITORY": "o/r", "PR_NUMBER": "7",
           "GH_TOKEN": "t", "GITHUB_RUN_ID": "9"}
    old = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 86400))
    whole = lambda c: {"name": MAIN_CHECK, "app": {"id": ACTIONS_APP}, "status": "completed", "conclusion": c,
                       "completed_at": "2026-10-11T19:00:00Z"}
    trusted, broken = [("m2", old, [whole("success")])], [("m2", old, [whole("failure")])]
    commands = (
        ("a re-run whose first attempt passed the self-test", "2", [{"filename": "review-gate.py"}],
         jobs_passed, None, "skip"),
        ("a first attempt", "1", [{"filename": "review-gate.py"}], jobs_passed, None, "run all"),
        ("a re-run whose passing step was in another job", "2", [{"filename": "review-gate.py"}],
         jobs_other, None, "run all"),
        ("only a file it never reads", "1", papers, [], None, "skip"),
        ("a rename away from an input", "1", renamed, [], None, "run all"),
        ("the files refused", "1", papers, [], "/files", "run all"),
        ("a re-run whose jobs are refused, on an input", "2", [{"filename": "check.sh"}], jobs_passed,
         "/jobs", "run all"),
        ("a page alone", "1", [{"filename": "library/money.md"}], [], None, "run core"),
        ("the asker alone", "1", [{"filename": "product-reads/ask.py"}], [], None, "run core,asker"),
        ("a page while main's check is red", "1", [{"filename": "library/money.md"}], [], None, "run all", broken),
        ("a re-run whose first attempt passed, while main's check is red", "2", [{"filename": "library/money.md"}],
         jobs_passed, None, "run all", broken),
        ("a page while main's commits are refused", "1", [{"filename": "library/money.md"}], [], "/commits",
         "run all"),
        ("a page while main's check runs are refused", "1", [{"filename": "library/money.md"}], [], "/check-runs",
         "run all"))
    for what, attempt, files, jobs, fail, want, *main in commands:
        real, out = urllib.request.urlopen, sys.stdout
        urllib.request.urlopen, sys.stdout = _plan_net(files, jobs, fail, main[0] if main else trusted), io.StringIO()
        try:
            _selftest_plan_main(dict(env, GITHUB_RUN_ATTEMPT=attempt))
            said = sys.stdout.getvalue().strip()
        except Exception as e:  # noqa: BLE001
            said = "raised %s" % type(e).__name__
        finally:
            urllib.request.urlopen, sys.stdout = real, out
        if not said.startswith(want + ": "):
            fault("%s: the command said %r, not %s" % (what, said, want))
    # check.sh asks the plan first, runs the self-test on anything but a skip,
    # and runs its gate only outside the self-test step; check.yml runs the two
    # steps in that order, named as the plan reads them, with leave to read them.
    try:
        sh, yml = _read("check.sh"), _read(CHECK_WORKFLOW)
    except OSError as e:
        fault(str(e))
        return bad
    for line in (PLAN_ASK, PLAN_SKIP, PLAN_PARTS, PLAN_ELSE, PLAN_RUN, PLAN_GATE):
        if line not in sh:
            fault("check.sh has lost `%s`" % line)
    if len(re.findall(r"(?<![\w/.-])review-gate\.py --selftest(?![-\w])", sh)) != 1:
        fault("check.sh runs the self-test other than once, behind the plan")
    # THE PARTS (#187): each function the suite runs is in exactly one part, the
    # core comes first, every part names only files the tree has, `all` runs
    # every function in the suite's order, and a part no plan could name is
    # refused rather than taken for nothing.
    funcs = [f for _, fs, _ in SELFTEST_PARTS for f in fs]
    if SELFTEST_PARTS[0][0] != SELFTEST_CORE:
        fault("the first part is not the core")
    if len(set(funcs)) != len(funcs):
        fault("a function is in two parts: %s" % sorted(f for f in funcs if funcs.count(f) > 1))
    missing = sorted(f for f in funcs if not callable(globals().get(f)))
    if missing:
        fault("a part names a function this file does not have: %s" % ", ".join(missing))
    if selftest_functions("all") != funcs:
        fault("`all` does not run every part in order")
    if selftest_functions("%s,asker" % SELFTEST_CORE) != list(SELFTEST_PARTS[0][1]) + ["_check_ask_run",
                                                                                      "_check_ask_run_loosenings"]:
        fault("`core,asker` does not run the core and then the asker's functions")
    for spec in ("", "nothing", "core,nothing"):
        try:
            selftest_functions(spec)
            fault("the part spec %r was taken for something" % spec)
        except ValueError:
            pass
    steps = re.findall(r"^      - name: (\S+)\n        run: bash check\.sh\n        env:\n          CHECK_PART: (\S+)$",
                       yml, re.M)
    if steps != [(SELFTEST_STEP, "selftest"), ("gate", "gate")]:
        fault("%s's steps are %s, not the self-test then the gate, named as the plan reads them"
              % (CHECK_WORKFLOW, steps))
    if not re.search(r"^  %s:$" % SELFTEST_JOB, yml, re.M) or "actions: read" not in yml:
        fault("%s has no `%s` job, or no `actions: read` for the plan to read an earlier attempt"
              % (CHECK_WORKFLOW, SELFTEST_JOB))
    # Every file this gate names, and every workflow, is an input.
    try:
        tree = set(subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True,
                                  timeout=30).stdout.split())
    except (OSError, subprocess.SubprocessError):
        tree = set()
    named = {v for v in globals().values() if isinstance(v, str) and v in tree}
    named |= {f for f in tree if f.startswith(".github/workflows/")}
    named |= {"check.sh", "review-gate.py", "board/build.py", "README.md", "HOW-WE-BUILD.md", "AGENTS.md"}
    missed = sorted(f for f in named if not selftest_input(f))
    if missed:
        fault("the self-test reads %s, which the plan would skip it for" % ", ".join(missed))
    for f in SELFTEST_NOT_READ:
        if f not in tree:
            fault("%s is listed as never read but is not in the tree; the list is measured, never guessed" % f)
    # Every file a part names is in the tree (a pattern matches at least one).
    for name, _, files in SELFTEST_PARTS:
        for f in files:
            if not any(t == f or fnmatch.fnmatchcase(t, f) for t in tree):
                fault("the part %s names %s, which no file in the tree matches" % (name, f))
    # MAIN'S OWN CHECK: the rule on the shapes GitHub gives, newest commit first.
    now = time.time()
    young = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - 60))
    head = "090e429a31cd5f0b2e4d7a1c9b8e6f4d2a1c3b5e"

    def run(conclusion="success", status="completed", app=ACTIONS_APP, name=MAIN_CHECK, at="2026-10-11T19:00:00Z"):
        return {"name": name, "status": status, "conclusion": conclusion, "completed_at": at,
                "app": {"id": app} if app is not None else None}
    red, none = "is red at %s" % head[:12], "has not finished on any of main's newest %d commit(s)"
    going = run(None, status="in_progress")
    main_cases = (
            ("main's check green", [(head, old, [run()])], None),
            ("main's check red", [(head, old, [run("failure")])], red),
            ("main's check timed out", [(head, old, [run("timed_out")])], red),
            ("main's check neutral or stale: any finish but success", [(head, old, [run("neutral")])], red),
            ("main's check still running on the tip; the one before it, green, decides",
             [("m2", young, [run(None, status="in_progress")]), (head, old, [run()])], None),
            ("main's check still running on the tip; the one before it, red, holds",
             [("m2", young, [run(None, status="in_progress")]), (head, old, [run("failure")])], red),
            ("no check on a tip pushed a minute ago; the one before it decides",
             [("m2", young, []), (head, old, [run("failure")])], red),
            ("no check at all on a tip pushed a day ago: check.yml did not run, and nothing is trusted",
             [("m2", old, []), (head, old, [run()])], "has not run on m2"),
            ("a cancelled run on the tip says nothing; the one before it decides",
             [("m2", old, [run("cancelled")]), (head, old, [run("failure")])], red),
            ("a skipped run on the tip says nothing; the one before it decides",
             [("m2", old, [run("skipped")]), (head, old, [run()])], None),
            ("still running on the tip and nothing finished before it: no run to trust",
             [(head, young, [run(None, status="in_progress")])], none % 1),
            ("no commit at all: no run to trust", [], none % 0),
            ("a red run under another app is not the check; the one before it decides",
             [("m2", young, [run("failure", app=REVIEWER_APP_ID)]), (head, old, [run()])], None),
            ("a red run under another name is not the check; the one before it decides",
             [("m2", young, [run("failure", name="build")]), (head, old, [run()])], None),
            ("red, then green again on the tip", [(head, old, [run("failure", at="2026-10-11T18:00:00Z"), run()])], None),
            ("green, then red on the tip", [(head, old, [run(at="2026-10-11T18:00:00Z"), run("failure")])], red),
            ("red on the tip, green before it: the newest finished decides",
             [(head, old, [run("failure")]), ("m1", old, [run()])], red),
            # A MERGED-IN COMMIT WAS NEVER PUSHED (#209's flaw, in this walk too): a
            # merge's second parent gets no `check`. Listed by date, it sits among
            # the first parents, and only the first parents are walked.
            ("a merge head still running; its second parent, never pushed, has no run to say; the first "
             "parent's green decides", [("m3", old, [going], ["m2", "m2side"]), ("m2side", old, [], ["m1"]),
                                        ("m2", old, [run()], [head]), (head, old, [run("failure")])], None),
            ("a merge head cancelled; its second parent, never pushed, has no run to say; the first "
             "parent's red holds", [("m3", old, [run("cancelled")], [head, "m2side"]), ("m2side", old, []),
                                    (head, old, [run("failure")])], red),
            ("a merge head with no check at all past the grace still has not run; a green merged in "
             "under it vouches for nothing", [("m3", old, [], [head, "m2side"]), ("m2side", old, [run()]),
                                              (head, old, [run()])], "has not run on m3"),
            ("and the first parent's red under a merge head still running holds, whatever was merged in",
             [("m3", young, [going], [head, "m2side"]), ("m2side", old, [run()]), (head, old, [run("failure")])],
             red))
    # And end to end, through main_red and what GitHub lists: a merge whose second parent never ran.
    merged = [("m3", old, [dict(whole(None), status="in_progress")], ["m2", "m2side"]),
              ("m2side", old, [], ["m1"]), ("m2", old, [whole("success")], ["m1"])]

    def walk(say):
        missed = 0
        for what, commits, want in main_cases:
            got = main_red_from(iter(commits), now)
            if got != want:
                say("%s: main_red_from says %r, not %r" % (what, got, want))
                missed += 1
        real, out = urllib.request.urlopen, sys.stdout
        urllib.request.urlopen, sys.stdout = _plan_net([{"filename": "library/money.md"}], [], None, merged), io.StringIO()
        try:
            _selftest_plan_main(dict(env, GITHUB_RUN_ATTEMPT="1"))
            said = sys.stdout.getvalue().strip()
        except Exception as e:  # noqa: BLE001
            said = "raised %s" % type(e).__name__
        finally:
            urllib.request.urlopen, sys.stdout = real, out
        if not said.startswith("run core: "):
            say("a page while main's merge head is still running over a second parent never pushed: "
                "the command said %r, not run core" % said)
            missed += 1
        return missed
    walk(fault)
    try:
        gate = _read("review-gate.py")
    except OSError as e:
        fault(str(e))
        return bad
    start = gate.index("\ndef main_red(") + 1
    source = gate[start:gate.index("\n\n\n", gate.index("\ndef main_red_from(", start) + 1)]
    kept = main_red, main_red_from
    for what, loosen in MAIN_RED_LOOSENINGS:
        changed = loosen(source)
        if changed == source:
            fault("the loosening '%s' no longer applies to main_red — rewrite it against the function as it "
                  "stands, or it proves nothing" % what)
            continue
        loose = dict(globals())
        exec(compile(changed, "main_red", "exec"), loose)
        globals()["main_red"], globals()["main_red_from"] = loose["main_red"], loose["main_red_from"]
        try:
            caught = walk(lambda *_: None)
        finally:
            globals()["main_red"], globals()["main_red_from"] = kept
        if not caught:
            fault("main_red with %s passes every case — the case for it is gone" % what)
    for line in ('    if main:\n        return "run", "all", "main\'s own check %s',
                 "            main = main_red(api, token)",
                 '            main = "could not be read"',
                 "    what, run, why = selftest_plan(event, files, earlier, main)"):
        if line not in gate:
            fault("the plan has lost `%s`" % line.strip())
    if "main_red(" in gate.split("\ndef main(argv)")[1]:
        fault("main() asks after main's check: the plan does, and a hold at the gate deadlocks the repair (#190)")
    if not bad and not quiet:
        print("ok: the self-test runs on any change to what it reads and is skipped only for files it never opens, "
              "or on a re-run whose earlier attempt passed it on the same commit; in a pull request it runs the core "
              "and the parts measured to read a changed file, and every part on a change to the gate, a workflow or a "
              "file no part names, and while main's own check is red, unfinished or unreadable, since a run of parts "
              "trusts main's whole run and the gate holds nothing on it; the rule run on %d case(s), the command "
              "on %d answers GitHub could give, main's walk on %d case(s) along its first parents and each of %d "
              "loosenings of it refused, the %d parts held whole, and check.sh and check.yml held to calling it so"
              % (len(PLAN_CASES), len(commands) + 1, len(main_cases), len(MAIN_RED_LOOSENINGS),
                 len(SELFTEST_PARTS)))
    return bad


# THE CALLER, model-registry/ask.py: the OpenAI-compatible read, and the one place
# a verdict is made. What it must do is run here on answers a provider could
# give, never on a network: refuse a model it did not pin (no silent
# substitution), hand an answer on as written, make the verdict from the
# findings alone (decision 0014, position C: any blocking, else any advisory,
# else clean, whatever the model says of its own, and nothing read from the
# prose), clear nothing on an answer that is missing, malformed, of unknown
# severity or cut off, and still refuse on a blocking finding that survives a
# cut or a break. It counts the tokens and the cost and puts the effort where the
# registry says, sending no list of models.
CALLER = "model-registry/ask.py"


# ONE RECORD PER ATTEMPT (decision 0014, A), on the caller's own ledger: a
# fallback leaves two records, a call that never came back stays unresolved,
# a cost not known is never 0, a request never sent costs nothing and says so,
# and cash and plan are never added together.
def _check_attempts(ask, quiet=False):
    bad = 0

    def fault(what):
        nonlocal bad
        if not quiet:
            print("  caller: %s" % what)
        bad += 1
    real_urlopen = urllib.request.urlopen

    def no_request(*a, **k):
        raise AssertionError("a record made a request")
    urllib.request.urlopen = no_request
    with tempfile.TemporaryDirectory() as d:
        ans = os.path.join(d, "answer.json")

        def ledger(name, *steps):
            led = os.path.join(d, name)
            for role, model, route, rc, left, cost_bound in steps:
                n = ask.record_open(led, role, model, route)
                if cost_bound is not None:
                    ask.log_event(led, {"attempt": n, "event": "reserve", "bound": cost_bound})
                if rc is not None:
                    with open(ans, "w", encoding="utf-8") as f:
                        json.dump(left, f)
                    ask.record_close(led, n, rc, ans)
            return led, ask.summary(led)
        try:
            led, line = ledger("fallback.jsonl",
                               ("reviewer-main", "m1", "openai-compatible", 1, {"is_error": True, "subtype": "http_error"}, 0.5),
                               ("reviewer-fallback", "m2", "claude-code", 0, {"result": "r", "total_cost_usd": 1.25}, None))
            got = ask.attempts(led)
            if [a["attempt"] for a in got] != ["1", "2"] or any(a["unresolved"] for a in got):
                fault("a read that fell back did not leave two closed records (%s)" % got)
            for want in ("#1 reviewer-main m1 cash", "#2 reviewer-fallback m2 plan", "unresolved: 0",
                         "plan, all attempts: 1.25 USD", "cash, all attempts: unknown"):
                if want not in line:
                    fault("a fallback's spend line did not say %r (%s)" % (want, line))
            _, line = ledger("dead.jsonl", ("reviewer-fallback", "m2", "claude-code", None, None, None))
            if "unresolved: 1" not in line or "cost unknown" not in line:
                fault("a call that never came back was not one unresolved record (%s)" % line)
            _, line = ledger("stopped.jsonl", ("reviewer-main", "m1", "openai-compatible", 124, {}, 0.5))
            if "unresolved: 1" not in line or "cash, all attempts: unknown" not in line:
                fault("a call stopped with its response lost was not unresolved, or its cost not unknown (%s)" % line)
            _, line = ledger("budget.jsonl", ("reviewer-main", "m1", "openai-compatible", 1,
                                              {"is_error": True, "subtype": "budget_refused"}, None))
            if "budget refused, 0 USD" not in line or "cash, all attempts: 0 USD" not in line or "unresolved: 0" not in line:
                fault("a request the spending check refused was not a record of budget refused that cost nothing (%s)" % line)
            big, line = ledger("big.jsonl", ("reviewer-main", "m1", "openai-compatible", 1,
                                             {"is_error": True, "subtype": "too_big"}, None))
            if "not sent: past the most a read may carry, 0 USD" not in line or "cash, all attempts: 0 USD" not in line:
                fault("a read refused as too big was not a record that sent nothing and cost nothing (%s)" % line)
            # NOTHING SENT, NOTHING SPENT (9 October 2026): what `record unsent` says,
            # which the reviewers sign as "budget refused, nothing spent".
            spent, _ = ledger("spent.jsonl",
                              ("reviewer-main", "m1", "openai-compatible", 0, {"result": "r", "total_cost_usd": 0.2}, 0.5),
                              ("reviewer-main", "m1", "openai-compatible", 1, {"is_error": True, "subtype": "budget_refused"}, None))
            lost, _ = ledger("lost.jsonl", ("reviewer-main", "m1", "openai-compatible", None, None, 0.5))
            for what, led_, want in (("a job the check refused outright", os.path.join(d, "budget.jsonl"), True),
                                     ("a job refused as too big", big, True),
                                     ("a re-read refused after a read that spent", spent, False),
                                     ("an attempt never closed", lost, False),
                                     ("a ledger with no attempt", os.path.join(d, "none.jsonl"), False)):
                if ask.unsent(led_) != want:
                    fault("%s was read as %s" % (what, "sending nothing" if not want else "sending something"))
            _, line = ledger("both.jsonl",
                             ("reviewer-main", "m1", "openai-compatible", 0, {"result": "r", "total_cost_usd": 0.25}, 0.5),
                             ("reviewer-fallback", "m2", "claude-code", 0, {"result": "r", "total_cost_usd": 4}, None))
            if "cash, all attempts: 0.25 USD" not in line or "plan, all attempts: 4 USD" not in line:
                fault("cash and plan were not kept apart (%s)" % line)
        except Exception as e:  # noqa: BLE001
            fault("the attempt records raised %s" % type(e).__name__)
        finally:
            urllib.request.urlopen = real_urlopen
    if not bad and not quiet:
        print("ok: every attempt is one record — a failed call recorded as failed, a call that never came back or lost its response "
              "unresolved, a refused request a record that cost nothing — and the spend line keeps cash and "
              "plan apart and never calls an unknown cost 0")
    return bad


class _Answer(io.BytesIO):
    """A provider's answer, as urlopen hands it over."""


def _fake_net(routes, asked):
    """An urlopen that answers each path from `routes` and writes down every request it was sent."""
    def urlopen(req, timeout=None):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        body = json.loads(req.data.decode("utf-8")) if getattr(req, "data", None) else None
        asked.append((urllib.parse.urlsplit(url).path, body))
        for tail, answer in routes.items():
            if url.endswith(tail):
                if isinstance(answer, Exception):
                    raise answer
                return _Answer(json.dumps(answer).encode("utf-8"))
        raise urllib.error.URLError("no route")
    return urlopen


# THE SPENDING CHECK (decision 0014, D): the rule run on its cases, and the
# caller run end to end with the network faked, so a refusal is seen to send
# nothing and an admitted request to carry both its limits.
def _check_spending(ask, path, quiet=False):
    bad = 0

    def fault(what):
        nonlocal bad
        if not quiet:
            print("  caller: %s" % what)
        bad += 1
    lim = {"input_price": 1.0, "output_price": 2.0, "output_tokens": 1000, "context": 100000}
    ok = {"usage_weekly": 0.5, "limit_remaining": 10}
    with tempfile.TemporaryDirectory() as d:
        open_cash = os.path.join(d, "open.jsonl")
        n = ask.record_open(open_cash, "reviewer-main", "m1", "openai-compatible")
        ask.log_event(open_cash, {"attempt": n, "event": "reserve", "bound": 0.6})
        no_bound = os.path.join(d, "nobound.jsonl")
        ask.record_open(no_bound, "reviewer-main", "m1", "openai-compatible")

        # WHO PAYS IS THE REGISTRY'S WORD (his ruling, 23 December 2026): a
        # read's billing is its provider's `funding`, a credit past its day is
        # cash, a registry that does not say is unknown and never a guess, and
        # only a model the registry does not list is told by its interface.
        fund = os.path.join(d, "funding.json")

        def funded(word, lapses=None):
            with open(fund, "w", encoding="utf-8") as f:
                json.dump({"providers": {"p": dict({"funding": word}, **({"funding_expires": lapses} if lapses else {}))},
                           "models": {"mx": {"provider": "p"}}}, f)
        for word, lapses, model, route, want, what in (
                ("credit", "2026-12-30", "mx", "claude-code", "credit", "a credit before its day"),
                ("credit", "2026-12-23", "mx", "claude-code", "credit", "a credit on its day"),
                ("credit", "2026-12-22", "mx", "claude-code", "cash", "a lapsed credit"),
                ("credit", None, "mx", "claude-code", "unknown", "a credit with no day"),
                ("plan", None, "mx", "openai-compatible", "plan", "a plan over the other interface"),
                ("cash", None, "mx", "claude-code", "cash", "cash through the tool"),
                ("free", None, "mx", "claude-code", "unknown", "a word that is no funding"),
                ("credit", "2026-12-30", "m1", "claude-code", "plan", "a model the registry does not list")):
            funded(word, lapses)
            got = ask.billing_of(model, route, fund, "2026-12-23")
            if got != want:
                fault("%s was billed as %r, not %r" % (what, got, want))
        with open(fund, "w", encoding="utf-8") as f:
            f.write("{not json")
        if ask.billing_of("mx", "claude-code", fund, "2026-12-23") != "unknown":
            fault("a registry that cannot be read was guessed at by its interface")
        funded("credit", "2999-12-31")
        on_credit = os.path.join(d, "credit.jsonl")
        n = ask.record_open(on_credit, "reviewer-risky", "mx", "claude-code", fund)
        ask.log_event(on_credit, {"attempt": n, "event": "close", "outcome": "answered", "sent": True, "settled": True, "cost": 0.25})
        line = ask.summary(on_credit)
        for want in ("#1 reviewer-risky mx credit", "credit, all attempts: 0.25 USD (free credit, never added to cash)",
                     "cash, all attempts: 0 USD", "plan, all attempts: 0 USD"):
            if want not in line:
                fault("a read on a credit did not say %r (%s)" % (want, line))
        if "credit, all attempts" in ask.summary(no_bound):
            fault("a spend line with no read on a credit named one")
        # AND THE CASH CHECK COUNTS BY THAT WORD: a finished read of 0.49 on a
        # lapsed credit, or with no payer known, leaves no room under a weekly
        # limit of 1 with 0.5 spent, as a cash read leaves none; the same read
        # on a live credit or a plan's allowance is not cash and leaves room.
        for word, lapses, admitted, what in (("credit", "2000-01-01", False, "a lapsed credit"),
                                             ("free", None, False, "a payer the registry does not say"),
                                             ("credit", "2999-12-31", True, "a live credit"),
                                             ("plan", None, True, "a plan's allowance")):
            funded(word, lapses)
            led = os.path.join(d, "paid-%s-%s.jsonl" % (word, lapses))
            n = ask.record_open(led, "reviewer-risky", "mx", "openai-compatible", fund)
            ask.log_event(led, {"attempt": n, "event": "reserve", "bound": 0.6})
            ask.log_event(led, {"attempt": n, "event": "close", "outcome": "answered", "sent": True, "settled": True, "cost": 0.49})
            most = ask.admit("https://provider.test/api/v1", "k", lim, 9000, led, "9", "1", "0",
                             fetch=_fake_net({"/key": {"data": ok}}, []))[0]
            if (most is not None) != admitted:
                fault("after a finished read on %s the next cash request was %s"
                      % (what, "admitted" if most is not None else "refused"))
            if ("payer unknown, all attempts: 0.49 USD" in ask.summary(led)) != (word == "free"):
                fault("the spend line after a read on %s did not total an unknown payer, and only one" % what)

        # A FINISHED REQUEST OF THIS JOB, counted in full: it cost `cost`, and
        # when it was checked the provider showed `shown` (a record #154 kept;
        # nothing reads it now, and the cases prove nothing is credited from it).
        def finished(name, cost, shown=None):
            led = os.path.join(d, name + ".jsonl")
            n = ask.record_open(led, "reviewer-main", "m1", "openai-compatible")
            ask.log_event(led, {"attempt": n, "event": "reserve", "bound": 0.6, **({"seen": shown} if shown else {})})
            ask.log_event(led, {"attempt": n, "event": "close", "outcome": "answered", "sent": True, "settled": True,
                                **({"cost": cost} if cost is not None else {})})
            return led
        done = finished("done", 0.49)
        room = finished("room", 0.2)
        no_cost = finished("no-cost", None)
        key_ok = {"limit_remaining": 0.5}
        # THE COUNTEREXAMPLE (decision 0014, D; agreed with Astra, 6 October
        # 2026): this job has 10 finished but unreported, and another job
        # raises the reported figure by 10. Nothing ties that rise to this
        # job's own requests, so its 10 stays reserved.
        other_w = finished("other-w", 10, {"usage_weekly": 0})
        other_k = finished("other-k", 10, {"limit_remaining": 20.005})
        for what, weekly, data, inflight, led, admitted in (
                ("a request within the weekly limit", "1", ok, "0", "", True),
                ("a request past the weekly limit", "1", {"usage_weekly": 0.995, "limit_remaining": 10}, "0", "", False),
                ("a request past the key's own remaining limit", "", {"limit_remaining": 0.005}, "0", "", False),
                ("a request within the key's limit, no weekly limit set", "", {"limit_remaining": 5}, "0", "", True),
                ("no weekly limit and no limit on the key", "", {"limit_remaining": None}, "0", "", False),
                ("a week whose spend the provider does not report", "1", {"limit_remaining": 10}, "0", "", False),
                ("a key endpoint that does not answer", "1", OSError("down"), "0", "", False),
                ("reads in flight that could not be counted", "1", ok, "unknown", "", False),
                ("three reads in flight elsewhere, reserved", "1", ok, "3", "", False),
                # Two fit at the two requests a read can send since #156, no more.
                ("two reads in flight elsewhere, each at the two requests a read can send", "1", ok, "2", "",
                 True),
                ("an unresolved attempt of this job, reserved", "1", ok, "0", open_cash, False),
                ("an unresolved attempt with no bound", "1", ok, "0", no_bound, False),
                ("a weekly limit that is no amount", "six", ok, "0", "", False),
                # Finished requests of this job, counted in full against both caps.
                ("a finished request of this job, against the week's figure", "1", ok, "0", done, False),
                ("a finished request of this job that leaves room", "1", ok, "0", room, True),
                ("a finished request with no cost, counted at its bound", "1", ok, "0", no_cost, False),
                ("a finished request of this job, against the key's figure", "", key_ok, "0", done, False),
                ("this job's 10 unreported while another job raised the week's figure by 10", "20.005",
                 {"usage_weekly": 10, "limit_remaining": None}, "0", other_w, False),
                ("this job's 10 unreported while another job raised the key's spend by 10", "",
                 {"limit_remaining": 10.005}, "0", other_k, False)):
            asked = []
            routes = {"/key": data if isinstance(data, Exception) else {"data": data}}
            try:
                most, why, basis = ask.admit("https://provider.test/api/v1", "k", lim, 9000, led, "9", weekly, inflight,
                                      fetch=_fake_net(routes, asked))
            except Exception as e:  # noqa: BLE001
                fault("%s made the spending check raise %s" % (what, type(e).__name__))
                continue
            if (most is not None) != admitted or (why and re.search(r"\d", why)) or (admitted and not basis):
                fault("%s was %s (%s), checked on %r" % (what, "admitted" if most is not None else "refused", why, basis))
        if ask.admit("https://provider.test", "k", None, 10, "", "1", "1", "0", fetch=_fake_net({}, []))[0] is not None:
            fault("a request whose most is unknown, with no limits in the registry, was admitted")
        # WHICH LIMIT REFUSED IT, by name and first, never its amount (9 October 2026).
        for what, weekly, data, name in (
                ("the weekly limit binding", "1", {"usage_weekly": 0.995, "limit_remaining": 10}, "REVIEW_CASH_WEEKLY"),
                ("the key's own limit binding", "1", {"usage_weekly": 0, "limit_remaining": 0.005},
                 "the key's own limit at the provider"),
                ("the key's own limit alone", "", {"limit_remaining": 0.005}, "the key's own limit at the provider")):
            why = ask.admit("https://provider.test/api/v1", "k", lim, 9000, "", "9", weekly, "0",
                            fetch=_fake_net({"/key": {"data": data}}, []))[1] or ""
            if not why.startswith(("the weekly limit, " + name if name == "REVIEW_CASH_WEEKLY" else name)) \
                    or re.search(r"\d", why):
                fault("%s: the refusal did not lead with %s, or carried a figure (%r)" % (what, name, why))
    # End to end: the caller's own main(), on the real registry, the network faked.
    reg = json.load(open(REGISTRY, encoding="utf-8"))
    model = resolve_role(reg, ORDINARY_ROLE)
    lim = ask.limits(reg, model)
    if lim is None:
        fault("the registry gives %s no output-token limit, price limit and context, so no request "
              "of it can be bounded" % ORDINARY_ROLE)
        return bad
    good = {"id": "gen-7", "model": model, "usage": {"prompt_tokens": 9, "completion_tokens": 2, "cost": 0.01},
            "choices": [{"message": {"content": json.dumps({"findings": [], "review": "r"})}}]}
    limit402 = urllib.error.HTTPError("https://x/chat/completions", 402, "Payment Required", {},
                                      io.BytesIO(b'{"error": {"message": "Insufficient credits"}}'))
    saved = {k: os.environ.get(k) for k in ("OPENROUTER_API_KEY", "INFLIGHT", "REVIEW_CASH_WEEKLY", "ATTEMPTS",
                                             "ATTEMPT", "GITHUB_STEP_SUMMARY")}
    real_urlopen, real_stdin = urllib.request.urlopen, sys.stdin
    with tempfile.TemporaryDirectory() as d:
        system = os.path.join(d, "system.txt")
        open(system, "w").write("s")
        for what, key, chat, sub, sent, *prompt in (
                ("an admitted read", {"limit_remaining": 100}, good, None, True),
                ("a read past the most one may carry", {"limit_remaining": 100}, good, "too_big", False,
                 "x" * ask.READ_MOST),
                ("a read past the key's limit", {"limit_remaining": 0.0001}, good, "budget_refused", False),
                ("a read whose headroom is unknown", OSError("down"), good, "budget_refused", False),
                ("a read the provider's own limit refuses", {"limit_remaining": 100}, limit402, "provider_limit", True),
                ("an answer from another model", {"limit_remaining": 100}, dict(good, model="vendor/other"),
                 "wrong_model", True)):
            led = os.path.join(d, "attempts-%d.jsonl" % abs(hash(what)))
            os.environ.update(OPENROUTER_API_KEY="k", INFLIGHT="0", REVIEW_CASH_WEEKLY="", ATTEMPTS=led, ATTEMPT="1",
                              GITHUB_STEP_SUMMARY=os.path.join(d, "summary"))
            asked = []
            urllib.request.urlopen = _fake_net({"/key": key if isinstance(key, Exception) else {"data": key},
                                                "/chat/completions": chat}, asked)
            sys.stdin = io.StringIO(prompt[0] if prompt else "p")
            heard = io.StringIO()
            try:
                import contextlib
                with contextlib.redirect_stdout(heard), contextlib.redirect_stderr(io.StringIO()):
                    rc = ask.main(["ask.py", REGISTRY, ORDINARY_ROLE, system, "{}", "60"])
                got = json.loads(heard.getvalue() or "{}")
            except Exception as e:  # noqa: BLE001
                fault("%s made the caller raise %s" % (what, type(e).__name__))
                continue
            finally:
                urllib.request.urlopen, sys.stdin = real_urlopen, real_stdin
            chats = [b for p, b in asked if p.endswith("/chat/completions")]
            if sub == "too_big" and asked:
                fault("%s asked the provider %d time(s) before refusing it" % (what, len(asked)))
            if got.get("subtype") != sub or bool(chats) != sent or (sub is None and rc != 0):
                fault("%s answered %s (%s) and %s a request" % (what, rc, got.get("subtype"),
                                                               "sent" if chats else "sent no"))
            # The request as GLM's endpoints take it (PR 3's cap probe, 6 October
            # 2026): the registry's output-token cap, which was served, and no
            # price filter, which was refused with #154's HTTP 404.
            for body in chats:
                if body.get("max_tokens") != lim["output_tokens"] or "max_price" in (body.get("provider") or {}):
                    fault("%s was sent with an output cap of %s, not the registry's %s, or with the price filter "
                          "no endpoint serves (%s)" % (what, body.get("max_tokens"), lim["output_tokens"],
                                                       (body.get("provider") or {}).get("max_price")))
            events = ask._events(led)
            if sent and not any(e.get("event") == "reserve" and isinstance(e.get("bound"), float) for e in events):
                fault("%s was sent with nothing reserved for it" % what)
            if sub is None and "checked on the key's own remaining limit" not in ask.summary(led):
                fault("%s: the spend line does not say what the request was checked against (%s)"
                      % (what, ask.summary(led)))
            if chat is not limit402 and sent and not any(e.get("event") == "returned" and e.get("generation") == "gen-7"
                                                         and e.get("usage") for e in events):
                fault("%s: what the provider returned, usage and generation id, was not kept before the answer was "
                      "parsed" % what)
        # THE REQUEST AS IT WOULD LEAVE (decision 0014, E; his condition, 6 October
        # 2026): a registry edit that widens what leaves is refused before anything
        # is sent, not even the key endpoint is called.
        for what, widen in (
                ("a provider setting that swaps the model", lambda pr: pr["extra"].update(model="vendor/other")),
                ("a provider setting that adds a list of models", lambda pr: pr["extra"].update(models=["vendor/other"])),
                ("a provider that may store or train on the prompt",
                 lambda pr: pr["extra"]["provider"].update(data_collection="allow")),
                ("a provider with no data-collection ask", lambda pr: pr["extra"]["provider"].pop("data_collection"))):
            wide = json.loads(json.dumps(reg))
            widen(wide["providers"][wide["models"][model]["provider"]])
            path_ = os.path.join(d, "wide.json")
            with open(path_, "w", encoding="utf-8") as f:
                json.dump(wide, f)
            os.environ.update(OPENROUTER_API_KEY="k", INFLIGHT="0", REVIEW_CASH_WEEKLY="", ATTEMPTS="", ATTEMPT="1",
                              GITHUB_STEP_SUMMARY=os.path.join(d, "summary"))
            asked = []
            urllib.request.urlopen = _fake_net({"/key": {"data": {"limit_remaining": 100}},
                                                "/chat/completions": good}, asked)
            sys.stdin = io.StringIO("p")
            heard = io.StringIO()
            try:
                import contextlib
                with contextlib.redirect_stdout(heard), contextlib.redirect_stderr(io.StringIO()):
                    rc = ask.main(["ask.py", path_, ORDINARY_ROLE, system, "{}", "60"])
                got = json.loads(heard.getvalue() or "{}")
            except Exception as e:  # noqa: BLE001
                fault("%s made the caller raise %s" % (what, type(e).__name__))
                continue
            finally:
                urllib.request.urlopen, sys.stdin = real_urlopen, real_stdin
            if asked or rc == 0 or got.get("subtype") != "request_refused":
                fault("%s was not refused before sending (%d request(s) made, %s)"
                      % (what, len(asked), got.get("subtype")))
    for k, v in saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    if not bad and not quiet:
        print("ok: before any cash request the spending check adds the week's settled cash, what is in flight and "
              "the request's most, and refuses past the weekly limit or the key's own, or on anything unknown, "
              "sending nothing; an admitted request carries the output cap the provider enforces and no price filter, its most an estimate, is reserved "
              "before it is sent, and keeps what the provider returned before a word is parsed; the provider's "
              "own limit is a budget refusal")
    return bad


def resolve_role(reg, role):
    """The model a role names in the registry, read plainly."""
    return ((reg.get("roles") or {}).get(role) or {}).get("model")


def _check_caller(path=None, quiet=False):
    """The caller's tests, on `path` (a loosened copy, in _check_caller_loosenings) or the file itself."""
    path = path or CALLER
    bad = 0

    def fault(what):
        nonlocal bad
        if not quiet:
            print("  caller: %s" % what)
        bad += 1

    try:
        spec = importlib.util.spec_from_file_location("ask", path)
        ask = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ask)
    except (OSError, ImportError, SyntaxError) as e:
        fault("could not be loaded: %s" % e)
        return bad
    pinned = "vendor/model-2"
    for served, want in ((pinned, True), (pinned + "-20260816", True), (pinned + "-flash", False),
                         ("vendor/model-1", False), ("", False), (pinned + "-2026", False)):
        if ask.served_is_pinned(served, pinned) != want:
            fault("an answer from %r %s" % (served, "refused" if want else "taken as the pinned model's"))
    said = "To the CTO. " + "I read the diff whole and checked each changed line against the brief. " * 3

    def answer(findings, review=said, **more):
        return json.dumps(dict({"findings": findings, "review": review}, **more))

    def finding(severity, text="a finding", files=None):
        return dict({"severity": severity, "text": text}, **({"files": files} if files is not None else {}))
    clean = answer([])

    def reply(model=pinned, content=clean, **more):
        r = {"model": model, "choices": [{"message": {"content": content}}],
             "usage": {"prompt_tokens": 900, "completion_tokens": 40, "cost": 0.0021}}
        r.update(more)
        return r
    # The transport: an answer is handed on as written, marked when the provider
    # cut it off, and refused when the model, the body or the content is wrong.
    for what, resp, rc, sub in (("an answer from the pinned model", reply(), 0, None),
                                ("an answer from another model", reply(model="vendor/other"), 1, "wrong_model"),
                                ("a refusal in the body", reply(error={"code": 500, "message": "Internal error"}), 1, "provider_error"),
                                # A spending limit is a budget refusal, which parks and never falls back (decision 0014, D).
                                ("a credit limit's refusal in the body", reply(error={"code": 402, "message": "Insufficient credits"}), 1, "provider_limit"),
                                ("the key's limit in the body", reply(error={"code": 403, "message": "Key limit exceeded"}), 1, "provider_limit"),
                                ("an answer with no content", reply(content=None), 1, "no_verdict"),
                                ("no object at all", [], 1, "no_answer")):
        got, status = ask.answer(resp, pinned)
        if status != rc or got.get("subtype") != sub:
            fault("%s answered %s (%s), not %s (%s)" % (what, status, got.get("subtype"), rc, sub))
    got, status = ask.answer(reply(), pinned)
    if status != 0 or got.get("result") != clean or "stop_reason" in got:
        fault("an answer was not handed on as the model wrote it")
    cutoff = reply()
    cutoff["choices"][0]["finish_reason"] = "length"
    got, status = ask.answer(cutoff, pinned)
    if status != 0 or got.get("stop_reason") != "max_tokens":
        fault("an answer the provider cut off for length was not marked as cut")

    # THE VERDICT, MADE FROM THE FINDINGS (decision 0014, position C). Each case is
    # (what happens, the answer, cut off for length, what comes of it, the words a
    # refusal must still carry): a verdict, or `none:` and the subtype of an answer
    # that clears nothing, with the rule a malformed one broke. No number reaches a `why`, where the workflow's why()
    # would read 429 as the provider's own refusal.
    intro = "To the CTO. Read verdict blocking, on one finding below."
    prose = "**1. Blocking — the page it left behind.** " + "It says the opposite. " * 20
    refusal = answer([finding("blocking", "the key leaks")], intro)
    cases = (
        ("a read with no findings", clean, False, "clean", ()),
        ("advisory findings alone", answer([finding("advisory"), finding("advisory", "another")]), False, "advisory", ()),
        ("one blocking finding among advisories",
         answer([finding("advisory"), finding("blocking", "the key leaks"), finding("advisory", "b")], intro),
         False, "blocking", (intro,)),
        ("a blocking finding spelt Blocking", answer([finding(" Blocking ")], intro), False, "blocking", (intro,)),
        ("a blocking finding with no text", answer([{"severity": "blocking"}], intro), False, "blocking", (intro,)),
        ("a finding of unknown severity", answer([finding("critical")]), False, "none:malformed", ("unknown severity",)),
        ("a finding with no severity", answer([{"text": "t"}]), False, "none:malformed", ("missing field severity",)),
        ("an advisory finding with no text", answer([finding("advisory", " ")]), False, "none:malformed", ("blank finding text",)),
        ("a finding that is not an object", answer(["blocking"]), False, "none:malformed", ("a finding is not an object",)),
        ("findings that are no list", json.dumps({"findings": "none", "review": said}), False, "none:malformed", ("findings is not a list",)),
        ("a finding with no text field", answer([{"severity": "advisory"}]), False, "none:malformed", ("missing field text",)),
        ("a review that is not text", answer([], ["r"]), False, "none:malformed", ("review is not text",)),
        ("no review", json.dumps({"findings": []}), False, "none:malformed", ("missing field review",)),
        # The prose is read for nothing: a review that says blocking over no findings
        # is a read with no findings, and one that says nothing blocks over a blocking
        # finding is a refusal, which is what #148's round 4 signed the wrong way round.
        ("no findings, and a review that says it is blocking", answer([], "This is blocking: the key leaks."),
         False, "clean", ()),
        ("a blocking finding, and a review that says nothing blocks",
         answer([finding("blocking")], "Nothing blocks this change."), False, "blocking", ("Nothing blocks",)),
        ("an answer with prose written beside it", clean + "\n\nAlso: I think this is blocking.", False,
         "none:outside", ()),
        ("two answers, neither blocking", clean + " " + clean, False, "none:outside", ()),
        ("a read cut off for length, none blocking", clean, True, "none:truncated", ()),
        ("advisory findings, and the answer cut off", answer([finding("advisory")]), True, "none:truncated", ()),
        ("an answer cut off inside its findings, none said blocking",
         '{"findings": [{"severity": "advisory", "text": "the page it left', True, "none:truncated", ()),
        ("a blocking finding cut off inside its answer",
         '{"findings": [{"severity": "blocking", "text": "the page it left', True, "blocking",
         ("the page it left", "did not decode", "cut it off for length")),
        ("a blocking finding whole, the answer cut off after it", answer([finding("blocking")], "whole"), True,
         "blocking", ("whole", "cut this answer off for length after the words above")),
        ("no answer at all", "no object", False, "none:no_verdict", ()),
        ("malformed JSON", '{"findings": [ {oops', False, "none:no_verdict", ()),
        ("no content", None, False, "none:no_verdict", ()),
        ("an answer that is not text", {"findings": []}, False, "none:no_verdict", ()),
        ("the retired verdict shape, clean", '{"verdict": "clean", "review": "r"}', False, "none:no_verdict", ()),
        ("the retired verdict shape, blocking", '{"verdict": "blocking", "review": "r"}', False, "blocking",
         ('"verdict": "blocking"', "did not decode")),
        # The model's own word is ignored, except where it says blocking over findings
        # that do not: that is a clearance not taken, never a verdict.
        ("a verdict of its own, clean, over a blocking finding", answer([finding("blocking")], intro, verdict="clean"),
         False, "blocking", (intro,)),
        ("a verdict of its own, clean, over no findings", answer([], verdict="clean"), False, "clean", ()),
        ("a verdict of its own, advisory, over no findings", answer([], verdict="advisory"), False, "clean", ()),
        ("a verdict of its own, blocking, over advisory findings", answer([finding("advisory")], verdict="blocking"),
         False, "none:disagrees", ()),
        ("a verdict of its own, blocking, over no findings", answer([], verdict="blocking"), False, "none:disagrees", ()),
        # NO SILENT LOSS (#115's first reads: a `blocking` published with its findings
        # missing; #116's: parse before weighing a cut, and let no brace in the prose
        # hide the object): a refusal keeps every word beside it, wherever it sits.
        ("prose written before a refusal (#115's stub)", prose + "\n\n" + refusal, False, "blocking",
         (intro, "the page it left behind")),
        ("a `${{ … }}` in the prose before a refusal",
         "**1. Blocking — `${{ inputs.repo }}` is pasted into the script.** " + prose + "\n" + refusal, False,
         "blocking", ("${{ inputs.repo }}", intro)),
        ("a `}` in the prose after a refusal", refusal + "\n\nAnd a dict: {'a': 1}. " + prose, False, "blocking",
         ("{'a': 1}", intro)),
        ("a short finding beside a refusal", refusal + " Also: the brief is stale.", False, "blocking",
         ("the brief is stale",)),
        ("a clearance and a refusal together, where the worst speaks", clean + "\n" + refusal, False, "blocking",
         (intro,)),
        ("two refusals, the second's review kept",
         answer([finding("blocking")], "first") + " " + answer([finding("blocking")], "second"), False, "blocking",
         ("first", "second")),
        ("a refusal inside a wrapper object", '{"name": "answer", "arguments": %s}' % answer([finding("blocking")], "wrapped"),
         False, "blocking", ("wrapped",)),
        ("a refusal with a raw line break in its review",
         '{"findings": [{"severity": "blocking", "text": "t"}], "review": "line one\nline two"}', False, "blocking",
         ("line one\nline two",)),
        ("a refusal broken by an unescaped quote",
         '{"findings": [{"severity": "blocking", "text": "t"}], "review": "the "key" leaks"}', False, "blocking",
         ('the "key" leaks', "did not decode")),
        ("a refusal beside a code fence, which is kept", refusal + "\n\n```bash\nrm -rf x\n```", False, "blocking",
         ("```bash",)),
        # A READ SHORT OF CONTEXT (decision 0014, F(2)): it clears nothing and refuses
        # nothing until it is read again; a real blocking finding beside it speaks.
        ("a read short of context alone", answer([finding("needs-context", "need it", ["check.sh"])]), False,
         "needs-context", ()),
        ("a shortfall beside advisory findings", answer([finding("advisory"), finding("needs-context", "n", ["a.md"])]),
         False, "needs-context", ()),
        ("a real blocking finding beside a shortfall",
         answer([finding("needs-context", "n", ["a.md"]), finding("blocking", "b", [])], intro), False, "blocking", (intro,)),
        # It named nothing to fetch, and that is an honest answer: a shortfall, never
        # malformed and never a clearance (#468's read, 26 December 2026).
        ("a shortfall naming no file", answer([finding("needs-context", "n")]), False, "needs-context", ()),
        ("a shortfall naming an empty list", answer([finding("needs-context", "n", [])]), False, "needs-context", ()),
        ("a shortfall whose files are no list", answer([finding("needs-context", "n", "a.md")]), False,
         "none:malformed", ("needs-context files is not a list",)),
        ("a shortfall naming a blank file", answer([finding("needs-context", "n", ["a.md", " "])]), False,
         "none:malformed", ("needs-context names a blank file",)),
        ("a shortfall cut off for length", answer([finding("needs-context", "n", ["a.md"])]), True, "none:truncated", ()),
        ("a clearance that only quotes the words",
         json.dumps({"findings": [], "review": 'The brief says a "severity": "blocking" finding must be listed.'}),
         False, "clean", ()),
    )
    for what, content, cut, want, words in cases:
        try:
            obj, why = ask.derive(content, cut)
        except Exception as e:  # noqa: BLE001
            fault("%s made the derivation raise %s, which would leave the read with no verdict at all"
                  % (what, type(e).__name__))
            continue
        if want.startswith("none:"):
            ok = obj is None and why[0] == want[5:] and not re.search(r"\d", why[1]) and (not words or (why[1],) == words)
            got = "a verdict %r" % (obj and obj.get("verdict")) if obj else "%s, %r" % (why[0], why[1][:60])
        else:
            ok = obj is not None and obj.get("verdict") == want and all(w in obj.get("review", "") for w in words)
            got = (obj or {}).get("verdict") or "no verdict (%s)" % (why,)
        if not ok:
            fault("%s was derived as %s, not %s" % (what, got, want))
    # The typed findings the verdict stands on go on, and a verdict of its own is
    # named as ignored; a refusal's kept words are cut to what a comment can hold.
    obj, _ = ask.derive(answer([finding("advisory", "a"), finding("blocking", "b")], verdict="clean"))
    if obj is None or obj.get("ignored") != ["verdict"] or obj.get("findings") != [
            {"severity": "blocking", "text": "b"}, {"severity": "advisory", "text": "a"}]:
        fault("the findings were not carried on as typed, or the model's own verdict not named as ignored (%s)" % obj)
    # Every file a shortfall asks for is kept, each once: none trimmed, none
    # filtered, so a refusal names the whole request; what a re-read tries to
    # add is every name a read may fetch. Admission requires all to fit.
    obj, _ = ask.derive(answer([finding("needs-context", "n", ["a.md", "../up", "/etc/x", "b c", "a.md", "x/y.py",
                                                                 "z.sh", "four.md"])]))
    if obj is None or obj.get("needs") != ["a.md", "../up", "/etc/x", "b c", "x/y.py", "z.sh", "four.md"]:
        fault("a shortfall's files were not every file it asked for, each once (%s)" % (obj and obj.get("needs")))
    # One that names no file stays in the request, in its own words, as something
    # no read may fetch: beside one that names a file, the re-read is refused whole.
    obj, _ = ask.derive(answer([finding("needs-context", "n", ["a.md"]), finding("needs-context", "the live\nlogs", [])]))
    if obj is None or obj.get("needs") != ["a.md", "(no file named) the live logs"]:
        fault("a shortfall naming no file was lost beside one that named one (%s)" % (obj and obj.get("needs")))
    request = getattr(ask, "request", None)
    for what, needs, want in (
            ("what a shortfall lacked with no file named", ["a.md", "(no file named) the live logs"], ["a.md", "?"]),
            ("three paths a read may fetch", ["a.md", "x/y.py", "z.sh"], ["a.md", "x/y.py", "z.sh"]),
            ("four paths a read may fetch, every one handed on for the loader to check",
             ["a.md", "b.md", "c.md", "d.md"], ["a.md", "b.md", "c.md", "d.md"]),
            ("a fetchable path beside one out of the repository, handed on as the stand-in", ["a.md", "../up"],
             ["a.md", "?"]),
            ("a path with a space", ["b c"], None),
            ("one unit of a file, by a name with a space", ["a.md#Part one"], ["a.md#Part one"]),
            ("a unit of a path out of the repository", ["../a.md#x"], None),
            ("a unit with no name", ["a.md#"], None),
            ("a unit whose name a shell would expand", ["a.md#$(x)"], None),
            ("nothing asked for", [], None)):
        got = request(needs)[0] if request else "no request()"
        if got != want:
            fault("a request of %s was answered %s, not %s" % (what, got, want or "a refusal"))
    obj, _ = ask.derive(clean)
    if obj is None or obj.get("ignored") != []:
        fault("a read that sent no verdict of its own was said to have had one ignored (%s)" % obj)
    obj, _ = ask.derive(answer([finding("advisory")], verdict="clean"))
    if obj is None or obj.get("verdict") != "advisory" or obj.get("ignored") != ["verdict"]:
        fault("an advisory read that sent a verdict of its own was not derived from its findings, or the "
              "verdict not named as ignored (%s)" % obj)
    # A comment holds 65,536 characters (#119's first read, blocking): the review,
    # the findings beneath it and a spend line go in one, and a comment GitHub
    # refuses skips the wake. The number is GitHub's, not the file's own, so each
    # path that publishes is held to a sum under it, whatever the model writes.
    def published(o):
        return len(o.get("review", "")) + sum(len(f["text"]) + 40 for f in o["findings"]) + 120
    huge = "x" * 100000
    for what, content, left_out in (
            ("two hundred long blocking findings and a long review", answer([finding("blocking", huge)] * 200, huge), 170),
            ("a refusal that will not decode, and long",
             '{"findings": [{"severity": "blocking", "text": "t"}' + huge, 0),
            ("a refusal with a long answer beside it", refusal + " " + huge, 0),
            ("forty long advisory findings and a long review", answer([finding("advisory", huge)] * 40, huge), 10),
            ("a clean read with a long review", answer([], huge), 0)):
        obj, _ = ask.derive(content)
        if obj is None or published(obj) > 60000:
            fault("%s published %s characters, past what one comment holds"
                  % (what, obj and published(obj)))
        elif obj.get("omitted") != left_out or any(len(f["text"]) > 520 for f in obj["findings"]):
            fault("%s left out %s findings, not %s, or published a finding's text without end"
                  % (what, obj.get("omitted"), left_out))
    obj, _ = ask.derive(answer([finding("advisory", "a")] * 40 + [finding("blocking", "b")]))
    if obj is None or obj["findings"][0]["severity"] != "blocking" or obj.get("omitted") != 11:
        fault("a long list of findings hid its one blocking finding, or did not count the ones it left out")
    obj2, _ = ask.derive(json.dumps({"findings": [finding("blocking")]}))
    if obj2 is None or "review" in obj2:
        fault("a refusal with no review at all was given one, which the signer takes for a review")

    # THE FILE, as the workflows hand it over: either caller's answer, rewritten so
    # its `result` is the verdict, and refused the network.
    import contextlib
    import io
    saved = os.environ.get("GITHUB_STEP_SUMMARY")
    real_urlopen = urllib.request.urlopen

    def no_request(*a, **k):
        raise AssertionError("derive made a request")
    with tempfile.TemporaryDirectory() as d:
        summary = os.path.join(d, "summary")
        os.environ["GITHUB_STEP_SUMMARY"] = summary

        def run(obj):
            f = os.path.join(d, "answer.json")
            with open(f, "w", encoding="utf-8") as g:
                g.write(obj if isinstance(obj, str) else json.dumps(obj))
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = ask.main(["ask.py", "derive", f])
            return rc, json.load(open(f, encoding="utf-8")), err.getvalue()
        usage = {"input_tokens": 5, "output_tokens": 7}
        urllib.request.urlopen = no_request
        try:
            rc, got, err = run({"is_error": False, "result": clean, "usage": usage, "total_cost_usd": 0.5})
            body = json.loads(got.get("result") or "{}")
            if rc != 0 or body.get("verdict") != "clean" or got.get("usage") != usage or got.get("total_cost_usd") != 0.5 or err:
                fault("an answer file was not rewritten to its derived verdict with its usage kept (%s %r)" % (rc, got))
            rc, got, err = run({"is_error": False, "result": answer([finding("blocking")], intro, verdict="clean")})
            if json.loads(got.get("result") or "{}").get("verdict") != "blocking":
                fault("an answer file carrying the model's own `clean` over a blocking finding was not a refusal")
            rc, got, err = run({"is_error": False, "result": "", "structured_output": json.loads(answer([finding("advisory")]))})
            if json.loads(got.get("result") or "{}").get("verdict") != "advisory" or "structured_output" in got:
                fault("an answer the tool left as structured output was not read from it")
            rc, got, err = run({"is_error": False, "result": "Done: nothing blocks this.",
                                "structured_output": json.loads(answer([finding("blocking")], intro))})
            if json.loads(got.get("result") or "{}").get("verdict") != "blocking":
                fault("the tool's structured answer was passed over for the text beside it")
            rc, got, err = run({"is_error": False, "result": {"findings": []}})
            if rc != 0 or not got.get("is_error") or got.get("subtype") != "no_verdict":
                fault("an answer that is not text cleared something or raised (%s %r)" % (rc, got))
            rc, got, err = run({"is_error": False, "result": '{"findings": [{"severity": "advisory", "text": "the p',
                                "stop_reason": "max_tokens", "usage": usage})
            if not got.get("is_error") or got.get("subtype") != "truncated" or got.get("usage") != usage:
                fault("an answer file cut off for length cleared something (%r)" % got)
            rc, got, err = run({"is_error": True, "subtype": "error_max_turns",
                                "result": json.dumps({"verdict": "clean", "review": said})})
            if not got.get("is_error") or got.get("result") or got.get("subtype") != "error_max_turns":
                fault("a read the tool failed kept an object the model's own verdict could be read from (%r)" % got)
            rc, got, err = run("not json")
            if not got.get("is_error") or got.get("subtype") != "no_answer":
                fault("an answer file that is not JSON was not no answer (%r)" % got)
            run({"is_error": False, "result": answer([finding("critical", "the model's own words")])})
            # A second shortfall is a refusal that says what it lacked (F(2)).
            f = os.path.join(d, "answer.json")
            for what, content, want, says in (
                    ("a second shortfall", answer([finding("needs-context", "n", ["check.sh"])]), "blocking",
                     "incomplete read: needed check.sh"),
                    ("a second shortfall naming no fetchable path", answer([finding("needs-context", "n", ["../x"])]),
                     "blocking", "incomplete read: needed ../x"),
                    ("a shortfall naming no file", answer([finding("needs-context", "the live logs", [])]),
                     "blocking", "incomplete read: needed (no file named) the live logs"),
                    ("a clean re-read", clean, "clean", None)):
                rc, got, err = run({"is_error": False, "result": content})
                with contextlib.redirect_stderr(io.StringIO()):
                    ask.main(["ask.py", "incomplete", f])
                body = json.loads(json.load(open(f, encoding="utf-8")).get("result") or "{}")
                if body.get("verdict") != want or (says and not any(x.get("severity") == "blocking" and x.get("text") == says
                                                                     for x in body.get("findings", []))):
                    fault("%s was signed %s, not %s%s (%s)" % (what, body.get("verdict"), want,
                                                              " saying %r" % says if says else "", body))
            # What a re-read tries to add, asked of the first answer: every name a
            # read may fetch, printed, and 0; with none, 1 and nothing printed.
            for what, files, want in (
                    ("a request a re-read can meet", ["a.md", "x/y.py"], (0, "a.md\nx/y.py")),
                    ("a request for a unit by its name", ["a.md#Part one", "x/y.py#f"], (0, "a.md#Part one\nx/y.py#f")),
                    ("four files, every one handed on", ["a.md", "b.md", "c.md", "d.md"], (0, "a.md\nb.md\nc.md\nd.md")),
                    ("a request naming a path out of the repository beside one it may fetch", ["a.md", "../x"],
                     (0, "a.md\n?")),
                    ("a request naming only a path out of the repository", ["../x"], (1, ""))):
                run({"is_error": False, "result": answer([finding("needs-context", "n", files)])})
                said = io.StringIO()
                with contextlib.redirect_stdout(said), contextlib.redirect_stderr(io.StringIO()):
                    code = ask.main(["ask.py", "request", f])
                if (code, said.getvalue().strip()) != want:
                    fault("%s: `ask.py request` answered %s, not %s" % (what, (code, said.getvalue().strip()), want))
        except AssertionError as e:
            fault("deriving a verdict reached for the network: %s" % e)
        finally:
            urllib.request.urlopen = real_urlopen
        wrote = open(summary, encoding="utf-8").read() if os.path.exists(summary) else ""
        if saved is None:
            os.environ.pop("GITHUB_STEP_SUMMARY", None)
        else:
            os.environ["GITHUB_STEP_SUMMARY"] = saved
    if "derived clean from 0 finding(s)" not in wrote or "the model's own verdict field was ignored" not in wrote:
        fault("the job's summary did not say what was derived, or that the model's own verdict was ignored (%r)"
              % wrote[:120])
    if "the answer was malformed: unknown severity" not in wrote or "the model's own words" in wrote:
        fault("the job's summary did not say which rule a malformed answer broke, or printed the answer (%r)" % wrote[:400])

    bad += _check_attempts(ask, quiet)
    bad += _check_spending(ask, path, quiet)

    # The shape goes to the job's summary alone: never to stderr, where why()
    # reads 429 as a rate limit, and never at the cost of a verdict.
    long_reply = reply(content=clean + " " + "x" * 429)
    with tempfile.TemporaryDirectory() as d:
        summary = os.path.join(d, "summary")
        for target in (summary, os.path.join(d, "no", "such", "dir")):
            os.environ["GITHUB_STEP_SUMMARY"] = target
            heard = io.StringIO()
            try:
                with contextlib.redirect_stderr(heard):
                    ask.shape(long_reply)
            except Exception as e:  # noqa: BLE001
                fault("the answer's shape raised %s, which would cost a verdict" % type(e).__name__)
            if heard.getvalue():
                fault("the answer's shape reached stderr, where why() reads its numbers: %r"
                      % heard.getvalue()[:80])
        if saved is None:
            os.environ.pop("GITHUB_STEP_SUMMARY", None)
        else:
            os.environ["GITHUB_STEP_SUMMARY"] = saved
        wrote = open(summary, encoding="utf-8").read() if os.path.exists(summary) else ""
    if "1 answer object(s)" not in wrote:
        fault("the answer's shape did not reach the job's summary (%r)" % wrote[:80])
    got, _ = ask.answer(reply(), pinned)
    if (got.get("usage"), got.get("total_cost_usd")) != ({"input_tokens": 900, "output_tokens": 40}, 0.0021):
        fault("the tokens and cost not carried to the spend line (%s)" % got)
    provider = {"effort_param": "reasoning.effort", "extra": {"provider": {"data_collection": "deny"}}}
    body = ask.build({"model": pinned, "effort": "high"}, provider, "s", "p", {"type": "object"})
    if body.get("reasoning") != {"effort": "high"} or "reasoning_effort" in body:
        fault("the effort not put where the registry says the provider takes it (%s)" % body)
    if body.get("provider") != {"data_collection": "deny"} or "models" in body or body.get("model") != pinned:
        fault("a body that is not one pinned model with the registry's extras (%s)" % body)
    if ask.build({"model": pinned, "effort": "high"}, {}, "s", "p", {}).get("reasoning_effort") != "high":
        fault("a provider that names no effort_param not given the standard reasoning_effort")
    # With no credential it refuses before any request, and says so.
    env = dict((k, v) for k, v in os.environ.items() if k != "OPENROUTER_API_KEY")
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "system.txt"), "w").write("s")
        p = subprocess.run([sys.executable, path, REGISTRY, ORDINARY_ROLE, os.path.join(d, "system.txt"),
                            "{}", "60"], input="p", capture_output=True, text=True, timeout=30, env=env)
    try:
        heard = json.loads(p.stdout)
    except ValueError:
        heard = {}
    if p.returncode != 1 or heard.get("subtype") != "no_credential" or not heard.get("is_error"):
        fault("with no credential it answered %s %r, not a refusal before any request"
              % (p.returncode, p.stdout.strip()[:200]))
    if not bad and not quiet:
        print("ok: the OpenAI-compatible caller takes an answer only from the model it pinned, hands it on as "
              "written, and makes the one verdict from the findings alone — the model's own word and its "
              "prose read for nothing, any blocking finding a refusal however the answer is wrapped, cut "
              "or broken, and a missing, malformed, unknown-severity or cut-off answer clearing nothing "
              "(%d cases, and the file mode run with the network refused) — writes the answer's shape to "
              "the summary and never to stderr, carries tokens and cost to the spend line, puts the effort "
              "where the registry says, and refuses before any request with no credential" % len(cases))
    return bad


# Each rule of the derivation, removed in turn from a copy of model-registry/ask.py
# (what is removed, the text in the file, what stands in its place): the tests
# above must fail on every copy, or the rule is held by nothing.
CALLER_LOOSENINGS = (
    ("the model's own verdict word over its findings",
     'blocked = any(severity(f) == "blocking" for a in found for f in _listed(a))',
     'blocked = (own[-1:] == ["blocking"]) if own else any(severity(f) == "blocking" for a in found for f in _listed(a))'),
    ("a blocking finding among advisories lost",
     'blocked = any(severity(f) == "blocking" for a in found for f in _listed(a))',
     'blocked = all(severity(f) == "blocking" for a in found for f in _listed(a))'),
    ("advisory findings made a clean read", '{"verdict": "advisory" if findings else "clean"', '{"verdict": "clean"'),
    ("a finding of unknown severity cleared", '        if severity(f) not in SEVERITIES:', '        if False:'),
    ("a read with no review cleared", '        if "review" not in a:', '        if a.setdefault("review", "") is None:'),
    ("a malformed answer let through", '    if wrong:\n', '    if False:\n'),
    ("the rule a malformed answer broke not said", '("malformed", wrong)', '("malformed", "outside the schema")'),
    ("an answer cut off for length cleared",
     '    if cut:\n        return None, ("truncated", "the model ran out of room before its answer ended, so its verdict is not taken")\n    findings =',
     '    findings ='),
    ("a refusal lost once its answer will not decode", '"blocking"\', re.I)', '"blocking_"\', re.I)'),
    ("prose beside a clearance taken", "if len(found) > 1 or beside(prose):", "if len(found) > 1:"),
    ("the model's own blocking taken for a clearance", 'if "blocking" in own:', "if False:"),
    ("an answer with no findings object taken as clean",
     'return None, ("no_verdict", "the model answered no findings object")',
     'return {"verdict": "clean", "review": "", "findings": []}, None'),
    ("a blocking finding spelt Blocking lost", '.strip().lower() if isinstance(f, dict)', '.strip() if isinstance(f, dict)'),
    ("the model's own verdict not named as ignored", '"ignored": ["verdict"] if own else []}, None', '"ignored": []}, None'),
    ("a review published without end", "REVIEW_CAP = 40000", "REVIEW_CAP = 40000000"),
    ("a finding's text published without end", "FINDING_CAP = 500", "FINDING_CAP = 500000"),
    ("any number of findings published", "FINDINGS_SHOWN = 30", "FINDINGS_SHOWN = 3000"),
    ("the blocking findings listed last", 'typed.sort(key=lambda f: {"blocking": 0, "needs-context": 1, "advisory": 2}.get(f["severity"], 3))', "pass"),
    ("the findings left out not counted", "max(0, len(typed) - FINDINGS_SHOWN)", "0"),
    ("a refusal's review published without end", '**({"review": _cut(review, REVIEW_CAP)} if review else {})', '**({"review": review} if review else {})'),
    ("a clean or advisory review published without end", '"review": _cut(found[0]["review"], REVIEW_CAP)', '"review": found[0]["review"]'),
    ("a read the tool failed left holding the model's JSON", '                obj["result"] = ""', "                pass"),
    ("the text beside the tool's own answer read in its place",
     'content = json.dumps(structured) if isinstance(structured, dict) else obj.get("result")',
     'content = obj.get("result") or (json.dumps(structured) if isinstance(structured, dict) else None)'),
    ("an answer that is not text left to raise", 'content = content if isinstance(content, str) else ""', "pass"),
    # A read short of context (decision 0014, F(2)).
    ("a shortfall taken as a clean read", '    if short:\n', '    if False:\n'),
    ("a shortfall naming no file dropped from the request", '_files(f) or ["(no file named) " + _cut(" ".join(str(f.get("text")).split()), 300)]:', '_files(f):'),
    ("a shortfall's files filtered", "            if p not in out:", "            if PATH.fullmatch(p) and p not in out:"),
    ("a shortfall's files trimmed", "    return out\n\n\ndef request(", "    return out[:NEEDED]\n\n\ndef request("),
    ("a path a read may not fetch handed on as itself", "    return [p if ok else UNFETCHABLE for p, ok in zip(needs, fetchable)], None", "    return list(needs), None"),
    ("a path a read may not fetch dropped", "    return [p if ok else UNFETCHABLE for p, ok in zip(needs, fetchable)], None", "    return [p for p, ok in zip(needs, fetchable) if ok], None"),
    ("a request with nothing fetchable met", "    if not any(fetchable):\n        return None", "    if False:\n        return None"),
    ("a refused request printed for a re-read", "    if paths is None:", "    if False:"),
    ("a second shortfall left unsigned", '    if not isinstance(got, dict) or got.get("verdict") != "needs-context":\n        return', '    return'),
    # One record per attempt (decision 0014, A).
    ("an attempt never closed counted as resolved", 'a["unresolved"] = not a.get("closed") or not a.get("settled", True)', 'a["unresolved"] = False'),
    ("a lost response counted as settled", 'outcome, sent, settled = "stopped, response lost", True, False', 'outcome, sent, settled = "stopped, response lost", True, True'),
    ("an unknown cost counted as nothing", "        else:\n            t[1] += 1", "        else:\n            pass"),
    ("plan added to cash", 't = totals.setdefault(a.get("billing") or "unknown", [0.0, 0])', 't = totals.setdefault("cash", [0.0, 0])'),
    ("a budget refusal counted as sent", '"budget_refused": ("budget refused", False, True),', '"budget_refused": ("budget refused", True, True),'),
    ("what the provider returned not kept", '"generation": resp.get("id") if isinstance(resp, dict) else None,', '"generation": None,'),
    ("what a request was checked against kept from the record", '"bound": most, "basis": basis}', '"bound": most}'),
    ("nothing reserved before sending", '    log_event(ledger, {"attempt": attempt, "event": "reserve", "bound": most, "basis": basis})\n', ''),
    ("a finished request of this job dropped", "        finished += cost\n", ""),
    ("a finished request with no cost counted as nothing", 'cost = a["cost"] if _number(a.get("cost")) else a.get("bound")', 'cost = a["cost"] if _number(a.get("cost")) else 0'),
    ("the week's figure taken as showing this job's finished requests", '        caps.append(limit - data["usage_weekly"] - finished)', '        caps.append(limit - data["usage_weekly"])'),
    ("the key's figure taken as showing this job's finished requests", '        caps.append(data["limit_remaining"] - finished)', '        caps.append(data["limit_remaining"])'),
    # The spending check (decision 0014, D).
    ("the spending check's refusal ignored", '    if why:\n        note("budget refused before sending', '    if False:\n        note("budget refused before sending'),
    ("the weekly limit ignored", '        caps.append(limit - data["usage_weekly"] - finished)', '        pass'),
    ("the key's own limit ignored", '        caps.append(data["limit_remaining"] - finished)', '        pass'),
    ("unknown headroom let through", 'return None, "no weekly limit is set and the key has no limit of its own, so the headroom is unknown", ""', 'return this, None, "nothing"'),
    ("the reads in flight not reserved", 'reserved = others * RUN_ATTEMPTS * bound(lim, READ_MOST)', 'reserved = 0'),
    ("a request past the most a read may carry sent", "    if len(data) > READ_MOST:", "    if False:"),
    ("a read refused as too big counted as sent", '"too_big": ("not sent: past the most a read may carry", False, True),',
     '"too_big": ("not sent: past the most a read may carry", True, True),'),
    ("a job that sent a request read as one that sent none", 'all(a.get("closed") and not a.get("sent", True) for a in got)', 'True'),
    ("a job with no attempt read as one that sent none", '    return bool(got) and all(', '    return all('),
    ("a refusal that does not say which limit refused it", "                      % names[caps.index(min(caps))]), \"\"",
     "                      % \"the cash limit\"), \"\""),
    ("a read in flight reserved at one request, not its two", "RUN_ATTEMPTS = 2", "RUN_ATTEMPTS = 1"),
    ("a read in flight reserved at a fallback's request no route sends", "RUN_ATTEMPTS = 2", "RUN_ATTEMPTS = 3"),
    ("the reads in flight taken as none when uncounted", '        others = int(inflight)', '        others = int(inflight) if str(inflight).isdigit() else 0'),
    ("this job's unresolved attempts not reserved", '            reserved += a["bound"]', '            pass'),
    ("a key endpoint's silence taken as headroom", '        return None, "the provider\'s key endpoint did not answer, so the cash settled this week is unknown", ""', '        data = {"limit_remaining": 1000000}'),
    ("the outgoing request never checked", "    stop = outgoing(body, got)\n", "    stop = None\n"),
    ("the model swap let through", '    if body.get("model") != got["model"]:', '    if False:'),
    ("the data-collection ask not checked", '    if (body.get("provider") or {}).get("data_collection") != "deny":', '    if False:'),
    ("a request sent without the output cap the provider enforces", '        body["max_tokens"] = lim["output_tokens"]\n', '        pass\n'),
    ("the output cap left out of the request built", "json.loads(schema_json), lim)", "json.loads(schema_json))"),
    ("a request sent with the price filter no endpoint serves", '    _merge(body, provider.get("extra") or {})\n', '    _merge(body, provider.get("extra") or {})\n    _set(body, "provider.max_price", {"prompt": 1.4, "completion": 4.4})\n'),
    ("the provider's limit in the body read as an error to fall back on", '        if limited(code, said):', '        if False:'),
    ("the provider's limit over HTTP read as an error to fall back on", '        if e.code == 402 or limited("", said):', '        if False:'),
)


def _caller_refused(source, resolver):
    """Whether the caller's own tests refuse this copy of it."""
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "ask.py"), "w", encoding="utf-8") as f:
            f.write(source)
        with open(os.path.join(d, "resolve.py"), "w", encoding="utf-8") as f:
            f.write(resolver)
        try:
            return _check_caller(os.path.join(d, "ask.py"), quiet=True) > 0
        except Exception:  # noqa: BLE001  (a copy the tests cannot run is not one they pass)
            return True


def _check_caller_loosenings():
    """Each rule of the derivation held by a test that fails when it is removed."""
    try:
        source, resolver = _read(CALLER), _read(os.path.join(os.path.dirname(CALLER), "resolve.py"))
    except OSError as e:
        print("  caller: %s" % e)
        return 1
    bad = 0
    said = iter(fanned([functools.partial(_caller_refused, source.replace(old, new, 1), resolver)
                        for _, old, new in CALLER_LOOSENINGS if source.count(old) == 1]))
    for what, old, new in CALLER_LOOSENINGS:
        if source.count(old) != 1:
            print("  caller: the loosening '%s' no longer applies — rewrite it against the file as it "
                  "stands, or it proves nothing" % what)
            bad += 1
        elif not next(said):
            print("  caller: with %s the caller's tests still pass — the guard for it is gone" % what)
            bad += 1
    if not bad:
        print("ok: each of %d loosenings of the derivation in %s was applied to a copy and refused by the "
              "caller's tests" % (len(CALLER_LOOSENINGS), CALLER))
    return bad


# ONE RECORD PER ATTEMPT, IN THE WORKFLOWS (decision 0014, A). Each reviewer's
# real `ask()` is run with a fake reviewer tool on PATH: a single call
# leaves one record, a call that never comes back leaves one unresolved, and a
# route refused before sending leaves none. Its spend line carries them.
ATTEMPT_SPEND = '$(python3 "$reg/ask.py" record summary "$ledger" 2>/dev/null || echo "attempts: unknown")'
FAKE_CLAUDE = """#!/usr/bin/env bash
model=""
while [ $# -gt 0 ]; do [ "$1" = --model ] && model=$2; shift; done
cat > /dev/null
case "$model" in
  m-fails) echo '{"is_error":true,"subtype":"error_during_execution","result":"no"}'; exit 1 ;;
  m-hangs) sleep 30 ;;
  *) echo '{"result":"{}","total_cost_usd":0.5,"usage":{"input_tokens":3,"output_tokens":1}}' ;;
esac
"""
# (what happens, [(model, interface, seconds)], records, unresolved, outcomes).
ATTEMPT_CASES = (
    ("an answered call", [("m-answers", "claude-code", 20)], 1, 0, ["answered"]),
    ("one failed call", [("m-fails", "claude-code", 20)], 1, 0, ["failed: error_during_execution"]),
    ("a call that never comes back", [("m-hangs", "claude-code", 1)], 1, 1, ["stopped, response lost"]),
    ("a route refused before sending", [("m-answers", "carrier-pigeon", 20)], 0, 0, []),
)


def attempts_say(text, steps, denied=False):
    """Run the file's real `ask()` on `steps`. (records, unresolved, outcomes), or None."""
    fn = _block(text, lambda l: l == "ask() {", lambda l: l == "}")
    if not fn:
        return None
    with tempfile.TemporaryDirectory() as d:
        bin_ = os.path.join(d, "bin")
        os.makedirs(bin_)
        with open(os.path.join(bin_, "claude"), "w") as f:
            f.write(FAKE_CLAUDE)
        os.chmod(os.path.join(bin_, "claude"), 0o755)
        for name in ("prompt.txt", "system.txt"):
            open(os.path.join(d, name), "w").write("x")
        body = "\n".join(l.replace("/tmp/", d + "/") for l in fn)
        calls = "\n".join("STEP_IFACE='%s' ask 'role-%d' %d || true" % (i, n, secs)
                          for n, (m, i, secs) in enumerate(steps))
        models = " ".join("role-%d) echo %s ;;" % (n, m) for n, (m, i, secs) in enumerate(steps))
        script = textwrap.dedent("""\
            set -euo pipefail
            t='{d}'; out='{d}/resp.json'; err='{d}/err.txt'; ledger='{d}/attempts.jsonl'; : > "$ledger"
            reg='{reg}'; schema='{{}}'
            inflight() {{ echo 0; }}
            resolve() {{
              case "$2" in
                model) case "$1" in {models} esac ;;
                interface) echo "$STEP_IFACE" ;;
                effort) echo max ;;
                kind) echo callable ;;
                credential) echo ANTHROPIC_API_KEY ;;
              esac
            }}
            """).format(d=d, reg=os.path.abspath(os.path.dirname(CALLER)), models=models)
        if denied:
            # The directory cannot hold a log event. Neither provider may start,
            # and a previous answer must be replaced by the typed refusal.
            script += """ledger="$t"
timeout() { echo sent > "$t/sent"; return 1; }
echo '{"subtype":"no_verdict"}' > "$out"
"""
        script += body + "\n" + calls + "\n"
        if denied:
            script += """[ ! -f "$t/sent" ] && jq -e '.is_error == true and .subtype == "no_ledger"' "$out" >/dev/null || exit 1
"""
        try:
            p = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=120,
                               env=dict(os.environ, PATH=bin_ + os.pathsep + os.environ.get("PATH", ""),
                                        ANTHROPIC_API_KEY="t"))
            spec = importlib.util.spec_from_file_location("ask_for_attempts", CALLER)
            ask = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(ask)
            got = ask.attempts(os.path.join(d, "attempts.jsonl"))
        except (OSError, subprocess.SubprocessError, ImportError):
            return None
    if p.returncode != 0:
        return None
    return len(got), sum(1 for a in got if a["unresolved"]), [a.get("outcome") for a in got]


# THE TOOL IS GIVEN THE KEY THE REGISTRY NAMES AND NO OTHER, AND NO PAID READ IS
# SENT (his ruling, 23 December 2026: funding routes are swapped in the
# registry, never silently). (what, the credential the registry names, who the
# registry says pays, the key the environment holds for it) and what the tool
# saw, or the refusal that stopped the read before it was sent.
KEY_CASES = (
    ("the Console key named", "ANTHROPIC_API_KEY", "credit", "a", "A=a O="),
    ("the subscription named", "CLAUDE_CODE_OAUTH_TOKEN", "plan", "o", "A= O=o"),
    ("a key this tool does not take", "OPENROUTER_API_KEY", "credit", "x", "no_credential"),
    ("no credential named", "", "credit", "", "no_credential"),
    ("the named key not held", "ANTHROPIC_API_KEY", "credit", "", "no_credential"),
    ("a lapsed credit, which is cash", "ANTHROPIC_API_KEY", "cash", "a", "budget_refused"),
    ("a registry that does not say who pays", "ANTHROPIC_API_KEY", "unknown", "a", "budget_refused"),
)


def key_says(text, cred, bill, held):
    """Run the file's real `ask()` through claude-code: what the tool saw of the two keys, or the refusal's subtype."""
    fn = _block(text, lambda l: l == "ask() {", lambda l: l == "}")
    if not fn:
        return None
    with tempfile.TemporaryDirectory() as d:
        bin_ = os.path.join(d, "bin")
        os.makedirs(bin_)
        with open(os.path.join(bin_, "claude"), "w") as f:
            f.write('#!/usr/bin/env bash\nprintf \'A=%s O=%s\' "${ANTHROPIC_API_KEY:-}" "${CLAUDE_CODE_OAUTH_TOKEN:-}" > "$SEEN"\n'
                    'cat > /dev/null\necho \'{"result":"{}"}\'\n')
        os.chmod(os.path.join(bin_, "claude"), 0o755)
        for name in ("prompt.txt", "system.txt"):
            open(os.path.join(d, name), "w").write("x")
        script = textwrap.dedent("""\
            set -uo pipefail
            t='{d}'; out='{d}/resp.json'; err='{d}/err.txt'; ledger='{d}/attempts.jsonl'; reg='{d}'; schema='{{}}'
            inflight() {{ echo 0; }}
            resolve() {{
              case "$2" in
                model) echo m ;; interface) echo claude-code ;; effort) echo max ;; kind) echo callable ;;
                credential) echo "$CRED" ;;
              esac
            }}
            python3() {{ case "$2" in billing) echo "$BILL" ;; record) [ "$3" != open ] || echo 1 ;; esac; }}
            timeout() {{ shift 2; "$@"; }}
            """).format(d=d) + "\n".join(l.replace("/tmp/", d + "/") for l in fn) + \
            '\nask role 20 || true\n'
        env = dict(os.environ, PATH=bin_ + os.pathsep + os.environ.get("PATH", ""), CRED=cred, BILL=bill,
                   SEEN=os.path.join(d, "seen"), ANTHROPIC_API_KEY="a", CLAUDE_CODE_OAUTH_TOKEN="o")
        if cred in env:
            env[cred] = held
        try:
            subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=60, env=env)
            if os.path.exists(os.path.join(d, "seen")):
                return open(os.path.join(d, "seen"), encoding="utf-8").read()
            return json.load(open(os.path.join(d, "resp.json"), encoding="utf-8")).get("subtype")
        except (OSError, ValueError, subprocess.SubprocessError):
            return None


def attempts_faults(text, path):
    lost = []
    for what, cred, bill, held, want in KEY_CASES:
        got = key_says(text, cred, bill, held)
        if got != want:
            lost.append("with %s the tool given only that key or the read refused unsent (%r, not %r)" % (what, got, want))
    for what, steps, records, unresolved, outcomes in ATTEMPT_CASES:
        got = attempts_say(text, steps)
        if got != (records, unresolved, outcomes):
            lost.append("%s leaving %d record(s), %d unresolved, a failed call recorded as failed (it left %s)"
                        % (what, records, unresolved, got))
    span = _step_span(text, "Read it")
    r = text[span[0]:span[1]] if span else ""
    if r.count(ATTEMPT_OPEN) != 2:
        lost.append("both routes must record before dispatch and replace stale output on refusal")
    for interface in ("claude-code", "openai-compatible"):
        if attempts_say(text, [("m-answers", interface, 20)], denied=True) != (0, 0, []):
            lost.append("a refused attempt log must stop " + interface + " with no_ledger")
    if ATTEMPT_SPEND not in r or not re.search(r'^\s*spend="\$spend; pages .*' + re.escape(ATTEMPT_SPEND), r, re.M):
        lost.append("every attempt carried to the spend line (`%s`)" % ATTEMPT_SPEND)
    return lost


ATTEMPT_OPEN = 'n=$(python3 "$reg/ask.py" record open "$ledger" "$role" "$model" "$interface" "$provider") || { printf \'{"is_error":true,"subtype":"no_ledger"}\\n\' > "$out"; return 2; }'


ATTEMPT_LOOSENINGS = (
    ("call after failed attempt log", lambda t: t.replace(ATTEMPT_OPEN, ATTEMPT_OPEN.replace("return 2", "true"), 1)),
    ("stale answer after failed log", lambda t: t.replace(ATTEMPT_OPEN, ATTEMPT_OPEN.split(" || ")[0] + " || return 2", 1)),
    ("no record opened", lambda t: t.replace(ATTEMPT_OPEN, ":", 1)),
    ("the other key left in the tool's reach", lambda t: t.replace("ANTHROPIC_API_KEY) drop=CLAUDE_CODE_OAUTH_TOKEN ;;", "ANTHROPIC_API_KEY) ;;", 1)),
    ("any key taken for the tool", lambda t: t.replace("*) cred=NO_SUCH_KEY ;;", "*) ;;", 1)),
    ("a paid read sent", lambda t: t.replace("                  credit|plan) ;;\n", "                  credit|plan|cash|unknown) ;;\n", 1)),
    ("a record never closed", lambda t: t.replace('[ -z "$n" ] || python3 "$reg/ask.py" record close', '[ -n "$n" ] || python3 "$reg/ask.py" record close', 1)),
    ("a failed call recorded as answered", lambda t: t.replace('< "$t/prompt.txt" > "$out" 2> "$err" || r=$? ;;', '< "$t/prompt.txt" > "$out" 2> "$err" ;;', 1).replace('< /tmp/prompt.txt > "$out" 2> "$err" || r=$? ;;\n              openai', '< /tmp/prompt.txt > "$out" 2> "$err" ;;\n              openai', 1)),
    ("the attempts kept from the spend line", lambda t: t.replace(ATTEMPT_SPEND, "attempts: none", 1)),
)


def _check_attempt_loosenings():
    bad = 0
    for path in (REVIEW_WORKFLOW, PRODUCT_WORKFLOW):
        try:
            text = _read(path)
        except OSError as e:
            print("  wiring: %s" % e)
            return 1
        lost = attempts_faults(text, path)
        if lost:
            print("  wiring: %s must keep one record per attempt; it has lost %s" % (path, "; ".join(lost)))
            bad += 1
            continue
        changes = [(what, loosen(text)) for what, loosen in ATTEMPT_LOOSENINGS]
        said = iter(fanned([functools.partial(attempts_faults, c, path) for _, c in changes if c != text]))
        for what, changed in changes:
            if changed == text:
                print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against the file as it "
                      "stands, or it proves nothing" % (what, path))
                bad += 1
            elif not next(said):
                print("  wiring: %s with %s passes the attempt hold — the guard for it is gone" % (path, what))
                bad += 1
    if not bad:
        print("ok: each reviewer's own ask() keeps one record per attempt — a failed call recorded as failed, a call that never "
              "comes back one unresolved, a route refused before sending none — and its spend line carries them; "
              "run in %d case(s) a file, and each of %d loosenings refused" % (len(ATTEMPT_CASES), len(ATTEMPT_LOOSENINGS)))
    return bad


# THE RULEBOOK PAGES A PRODUCT CHANGE POINTS AT (decision 0015's repair, after
# Adonis80/Hemz-OS#139, where two reads in a row could not see the pages the
# change pointed at): the product reader's first read carries a library page an
# added line names, from this repository's checkout, labelled as the rulebook's;
# never one a removed line names, never one the product has, never anything but
# a library page, and at most four. The block is run from the file's own text.
RB_BEGIN = "# THE RULEBOOK PAGES A CHANGE POINTS AT"
RB_END = "# (end of the rulebook pages)"
RB_TREE = ("library/reviewer.md", "library/consultant.md", "library/deploy.md", "library/money.md",
           "library/two-stacks.md", "library/roadmap.md")
# (what, the diff's lines, the pages it must carry)
RB_CASES = (
    ("pages an added line points at", ["+Brief: the rulebook's `library/reviewer.md`.",
                                      "+the consultant (rulebook `library/consultant.md`)"],
     ["library/consultant.md", "library/reviewer.md"]),
    ("a page only a removed line names", ["-Brief: `library/deploy.md`"], []),
    ("a page the product has", ["+see library/roadmap.md"], []),
    ("a page the rulebook lacks", ["+see library/rulebook-files.md"], []),
    ("names that are not a rulebook library page", ["+check.sh, juku-library/README.md and xlibrary/money.md"], []),
    ("more than four", ["+library/reviewer.md library/consultant.md library/deploy.md library/money.md "
                        "library/two-stacks.md"],
     ["library/consultant.md", "library/deploy.md", "library/money.md", "library/reviewer.md"]),
)


def rb_says(text, diff_lines):
    """Run the product reader's own rulebook-pages block on a made-up change. The pages it carried, or None."""
    lines = text.splitlines()
    try:
        a = next(i for i, l in enumerate(lines) if l.strip().startswith(RB_BEGIN))
        b = next(i for i, l in enumerate(lines) if i > a and l.strip() == RB_END)
    except StopIteration:
        return None
    body = textwrap.dedent("\n".join(lines[a:b + 1]))
    with tempfile.TemporaryDirectory() as d:
        product, rulebook = os.path.join(d, "product"), os.path.join(d, "rulebook")
        for root, files in ((rulebook, RB_TREE), (product, ("library/roadmap.md", "a.md"))):
            for f in files:
                os.makedirs(os.path.dirname(os.path.join(root, f)) or root, exist_ok=True)
                with open(os.path.join(root, f), "w", encoding="utf-8") as h:
                    h.write("the page %s, as %s holds it\n" % (f, os.path.basename(root)))
        try:
            for cmd in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "t"]):
                subprocess.run(["git", "-C", product] + cmd, check=True, capture_output=True, timeout=30)
            sha = subprocess.run(["git", "-C", product, "rev-parse", "HEAD"], capture_output=True, text=True,
                                 check=True, timeout=30).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return None
        with open(os.path.join(d, "diff.txt"), "w", encoding="utf-8") as h:
            h.write("diff --git a/AGENTS.md b/AGENTS.md\n--- a/AGENTS.md\n+++ b/AGENTS.md\n@@ -1 +1 @@\n"
                    + "\n".join(diff_lines) + "\n")
        pages = os.path.join(d, "pages.txt")
        open(pages, "w").close()
        script = "set -euo pipefail\nt='%s'; pages='%s'\ng() { git -C '%s' \"$@\"; }\n%s\n" % (d, pages, product, body)
        try:
            p = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=60,
                               env=dict(os.environ, SHA=sha, GITHUB_WORKSPACE=rulebook))
            wrote = open(pages, encoding="utf-8").read()
        except (OSError, subprocess.SubprocessError):
            return None
    if p.returncode != 0:
        return None
    carried = re.findall(r"^===== rulebook:(\S+) =====$", wrote, re.M)
    # Every page carried is the rulebook's own text, under its label.
    for f in carried:
        if "the page %s, as rulebook holds it" % f not in wrote:
            return None
    if "as product holds it" in wrote or re.search(r"^===== (?!rulebook:)", wrote, re.M):
        return None
    return sorted(carried)


def rb_faults(text):
    lost = []
    for what, diff_lines, want in RB_CASES:
        got = rb_says(text, diff_lines)
        if got != sorted(want):
            lost.append("%s carrying %s (it carried %s)" % (what, sorted(want), got))
    return lost


RB_LOOSENINGS = (
    ("a removed line's page carried", lambda t: t.replace("grep -E '^[+]' \"$t/diff.txt\"", "cat \"$t/diff.txt\"", 1)),
    ("the product's own page shadowed", lambda t: t.replace('g cat-file -e "$SHA:$f" 2>/dev/null && continue', ':', 1)),
    ("a page unlabelled", lambda t: t.replace('echo "===== rulebook:$f ====="', 'echo "===== $f ====="', 1)),
    ("no limit", lambda t: t.replace('[ "$rb" -lt 4 ] || break', ':', 1)),
    ("any name ending library/", lambda t: t.replace("'(^|[^A-Za-z0-9._/-])library/", "'library/", 1)),
    ("no rulebook page at all", lambda t: t.replace('[ -r "$GITHUB_WORKSPACE/$f" ] || continue', 'continue', 1)),
)


def _check_rulebook_pages():
    try:
        text = _read(PRODUCT_WORKFLOW)
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    lost = rb_faults(text)
    if lost:
        print("  wiring: %s must carry the rulebook pages a change points at, and only those; it has lost %s"
              % (PRODUCT_WORKFLOW, "; ".join(lost)))
        return 1
    bad = 0
    for what, loosen in RB_LOOSENINGS:
        changed = loosen(text)
        if changed == text:
            print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against the file as it stands, "
                  "or it proves nothing" % (what, PRODUCT_WORKFLOW))
            bad += 1
        elif not rb_faults(changed):
            print("  wiring: %s with %s passes the rulebook-pages hold — the guard for it is gone" % (PRODUCT_WORKFLOW, what))
            bad += 1
    if not bad:
        print("ok: a product's read carries the rulebook library pages its added lines name and it lacks, labelled "
              "as the rulebook's, at most four, run in %d case(s), and each of %d loosenings refused"
              % (len(RB_CASES), len(RB_LOOSENINGS)))
    return bad



# THE SELECTION, ON THE REAL TREE (decisions 0014 and 0018). The selector is run
# on this repository as it stands, with a one-line change: a README-only change
# and a one-line code change are given their partners and the passages naming them,
# and a one-line change to check.sh, risky, is given its partners too, the
# gate's sections naming it by name, and the registry, and nothing else whole.
# No read is given every file (his ruling, 9 October 2026: "Yes, I want the full
# read narrowing switched on now."). What each is given is printed against its
# target as a reading, never a failure (decision 0017); what it must and must
# not be given is held, which is coverage, before any size.
CONTEXT_WORDS_TARGET = 60000
CONTEXT_CODE_TARGET = 120000
CONTEXT_RISKY_TARGET = 150000


# A SCRIPT'S DEFINITIONS (#217, agreed 17 October 2026): every case the record
# lists, each whole or an explicit fallback with its one-line reason, never a
# partial unit. Each valid source here was parsed by a JavaScript parser when it
# was written and its extents matched; the selector needs none.
ITEM_EDIT = (
    "function itemEdit(l){\n"
    "  tryKeep();\n"
    "  const f=jobById(l.job), d=l.lock?'disabled':'';\n"
    "  /* An item whose formula was abolished is not broken: \"Anything not listed\" { */\n"
    "  if(!f||f.del) return `<div class=\"edit\"><p class=\"hint warn\">No formula behind this one yet.</p>\n"
    "      <button class=\"mini\" data-imove=\"${l.id}\" ${d}>Choose a formula…</button>\n"
    "    </div>`;\n"
    "  const mono=n=>Number(n).toLocaleString('en-GB',{maximumFractionDigits:2});\n"
    "  const fk=FORKNEW[l.id];\n"
    "  const banner=fk?`<div class=\"forkband\">\n"
    "      <b>${esc((jobById(fk.from)||{}).name||'a formula since deleted')}</b> with ${fk.was-1} other\n"
    "      item${fk.was===2?'':'s'}</div>`:'';\n"
    "  rows.push(`<span class=\"cl\">${esc(fl.l)}${isRun(i)?'<em>the run</em>'\n"
    "        :per!=null?`<em>counted work · ${mono(per)} min each</em>`:''}</span>`);\n"
    "  return banner+rows.join('');\n"
    "}\n")
SCRIPT_CASES = (
    ("the read Hemz-OS#159 could not be given: #itemEdit of a page, cut down", "the-sewing-menu-v2.html",
     "<!doctype html><title>t</title>\n<p>function itemEdit(x) { markup, not code }</p>\n"
     "<!-- <script>function itemEdit(){}</script> -->\n<script>\nfunction before(){ return 1; }\n" + ITEM_EDIT
     + "function after(){ return 2; }\n</script>\n<script src=\"/tell-hemz.js\" defer></script>\n",
     (("itemEdit", ITEM_EDIT), ("before", "function before(){ return 1; }\n"), ("after", "function after(){ return 2; }\n"))),
    ("unindented nested functions", "x.js",
     "function outer() {\nfunction inner() { return 1; }\n  return inner();\n}\nfunction after() {}\n",
     (("outer", "function outer() {\nfunction inner() { return 1; }\n  return inner();\n}\n"),
      ("inner", "function inner() { return 1; }\n"), ("after", "function after() {}\n"))),
    ("a definition in a block comment, a template or markup is none", "x.html",
     "<p>function NAME() { not code }</p>\n<script>\nfunction f() {\n  /* function NAME(x) {\n     } */\n"
     "  return `\nfunction NAME(x) {\n  ${ {a:1}.a } }\n`;\n}\nfunction NAME() { return 'real'; }\n</script>\n",
     (("NAME", "function NAME() { return 'real'; }\n"),
      ("f", "function f() {\n  /* function NAME(x) {\n     } */\n  return `\nfunction NAME(x) {\n  ${ {a:1}.a } }\n`;\n}\n"))),
    ("a page whose only definition of the name is in its markup", "x.html",
     "<p>function NAME() { markup }</p>\n<script>\nfunction other() {}\n</script>\n", (("NAME", None),)),
    ("a regex holding }, a default parameter's {}, strings holding braces", "x.js",
     "function f(x) {\n  return /}/.test(x);\n}\nfunction g(o = {}) {\n  return o;\n}\n"
     "function h() { return \"}\" + '{'; }\nfunction k() {}\n",
     (("f", "function f(x) {\n  return /}/.test(x);\n}\n"), ("g", "function g(o = {}) {\n  return o;\n}\n"),
      ("h", "function h() { return \"}\" + '{'; }\n"), ("k", "function k() {}\n"))),
    ("the consultant's break: a regex after an if's condition", "x.js",
     "function outer(x) {\n  if (x) /}a/.test(x);\n  if (x) /{a/.test(x);\n  return 7;\n}\nfunction after() { return 9; }\n",
     (("outer", "function outer(x) {\n  if (x) /}a/.test(x);\n  if (x) /{a/.test(x);\n  return 7;\n}\n"),
      ("after", "function after() { return 9; }\n"))),
    ("the consultant's break: a regex after a for await's head", "x.js",
     "async function outer(xs) {\n  for await (const x of xs) /}a/.test(x);\n  for await (const x of xs) /{a/.test(x);\n"
     "  return 7;\n}\nfunction after() { return 9; }\n",
     (("outer", "async function outer(xs) {\n  for await (const x of xs) /}a/.test(x);\n"
       "  for await (const x of xs) /{a/.test(x);\n  return 7;\n}\n"), ("after", "function after() { return 9; }\n"))),
    ("the consultant's break: a definition inside an initializer belongs to it", "x.js",
     "const outer = function inner() {\n  return 1;\n};\nfunction after() { return 2; }\n"
     "const late = function early() {\n  return 3;\n}\nfunction last() { return 4; }\n",
     (("outer", "const outer = function inner() {\n  return 1;\n};\n"), ("inner", "function inner() {\n  return 1;\n}\n"),
      ("late", "const late = function early() {\n  return 3;\n}\n"), ("last", "function last() { return 4; }\n"))),
    ("a division after a call or a group, a regex after a while or for head", "x.js",
     "function f(a) { return g(a) / 2 / h(a); }\nfunction k(a) { while (a) /}/.test(a); for (;;) /{/.test(a); "
     "return (a) / 2; }\nfunction m() {}\n",
     (("f", "function f(a) { return g(a) / 2 / h(a); }\n"),
      ("k", "function k(a) { while (a) /}/.test(a); for (;;) /{/.test(a); return (a) / 2; }\n"),
      ("m", "function m() {}\n"))),
    ("declarations, with and without their semicolons", "x.js",
     "const f = (a) => {\n  return a;\n};\nconst g = 1\nconst x = a\n  + b;\nclass C extends B {\n  m() { return 1; }\n}\n"
     "for (let i = 0; i < 2; i++) {}\nfunction h() {}\n",
     (("f", "const f = (a) => {\n  return a;\n};\n"), ("g", "const g = 1\n"), ("x", "const x = a\n  + b;\n"),
      ("C", "class C extends B {\n  m() { return 1; }\n}\n"), ("i", "let i = 0\n"), ("h", "function h() {}\n"),
      ("m", None))),
    ("a / after } is unsure: the file falls back", "x.js",
     "function f() { return {} / 2; }\nfunction g() {}\n", (("f", None), ("g", None))),
    ("an unterminated function falls back", "x.js", "function f() {\n  return 1;\nfunction g() {}\n",
     (("f", None), ("g", None))),
    ("an unbalanced brace falls back", "x.js", "function f() { return 1; } }\nfunction g() {}\n",
     (("f", None), ("g", None))),
    ("an unterminated string, template or comment falls back", "x.js",
     "function f() { return '}; }\nfunction g() { return `${1}; }\n/* function h() {}\n", (("f", None), ("g", None))),
    ("a name the selector knows, also given in a form it does not give, falls back (#236's first read)", "x.js",
     "function m(l) { return 1; }\nconst o = { m(l) { return 2; } };\nfunction p() {}\nclass K { p() {} }\n"
     "function q() {}\nobj.q = function () {};\nfunction r() {}\nwindow.r = 1;\nlet s = 1;\ns = 2;\n"
     "function t() {}\nconst u = { t: () => 1 };\nfunction kept() {}\nmodule.exports.kept = kept;\n"
     "const data = { kept: 'a value' };\nfunction data2() {}\nrow.data2 = 'a value';\n",
     (("m", None), ("p", None), ("q", None), ("r", None), ("s", None), ("t", None),
      ("kept", "function kept() {}\n"), ("data2", "function data2() {}\n"))),
    ("a name handed on is still given; one rebound from itself is not (#237's read)", "x.js",
     "function h() {}\nh = h || function () {};\nlet s2 = 1;\ns2 = s2 + 1;\nfunction g() {}\nexports.g = g\n"
     "function k() {}\nconst all = { k, j: k };\nfunction j() {}\nconst more = { j: j };\n",
     (("h", None), ("s2", None), ("g", "function g() {}\n"), ("j", "function j() {}\n"))),
    ("a name defined twice falls back, a second declarator among them", "x.js",
     "function f() { return 1; }\nfunction f() { return 2; }\nlet a = 1, vis = 2;\nfunction vis() {}\n",
     (("f", None), ("vis", None), ("a", "let a = 1, vis = 2;\n"))),
)


def _check_context(path=None, quiet=False):
    path = path or CONTEXT
    bad = 0

    def fault(what):
        nonlocal bad
        if not quiet:
            print("  context: %s" % what)
        bad += 1
    try:
        spec = importlib.util.spec_from_file_location("context", path)
        ctx = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ctx)
        tree = [f for f in subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True,
                                          timeout=30).stdout.decode("utf-8").split("\0") if f]
    except (OSError, ImportError, SyntaxError, subprocess.SubprocessError) as e:
        fault("could not be run: %s" % e)
        return bad

    def run(cls, touched):
        diff = "".join("diff --git a/%s b/%s\n@@ -3,1 +3,1 @@\n-a line\n+a line, changed\n" % (f, f) for f in touched)
        picked = ctx.select(cls, tree, touched, diff)
        given = {re.split(r"[,:]", m)[0]: b for m, t, b in picked if t is not None}
        left = [m for m, t, b in picked if t is None]
        return given, left, sum(b for m, t, b in picked if t is not None) + len(diff.encode("utf-8"))

    def made_up(cls, files, changed, diff):
        """What a made-up tree is given: (the files given, whole or in part, the markers, the files left out)."""
        picked = ctx.select(cls, sorted(files), changed, diff, read=lambda f: files.get(f))
        given = {re.split(r"[,:]", m)[0] for m, t, b in picked if t is not None}
        left = {m.split(":")[0] for m, t, b in picked if t is None}
        return given, [m for m, t, b in picked if t is not None], left, {m: t for m, t, b in picked if t is not None}
    sizes = []
    try:
        # THE FILES A CHANGE ITSELF CITES (#461's two reads, 24 December 2026:
        # both asked for the two pages its new lines link, and neither could
        # clear). A file the change's added or removed lines cite, by a link
        # from its page or by its path, comes whole; one past the size given
        # whole comes as the names of its units; one it does not cite, or
        # cites only on another site, stays left out.
        big = "# Big\n\n## One\n\n" + "x" * (ctx.WHOLE + 1) + "\n"
        files = {"HOW-WE-BUILD.md": "page\n", "pages/a.md": "page\n", "pages/law.md": "the law\n",
                 "pages/voice.md": "the voice\n", "pages/big.md": big, "pages/quiet.md": "not cited\n",
                 "pages/gone.md": "was cited\n"}
        got, marks, left_out, texts = made_up(
            "words", files, ["pages/a.md"],
            "diff --git a/pages/a.md b/pages/a.md\n@@ -1,2 +1,2 @@\n-page, see [old](gone.md)\n"
            "+page, under [the law](law.md#one) and `pages/voice.md`, [big](big.md), [out](https://x.test/quiet.md)\n")
        for f in ("pages/law.md", "pages/voice.md", "pages/gone.md"):
            if texts.get(f) != files[f]:
                fault("a file the change's own lines cite, %s, was not given whole (#461)" % f)
        if "pages/quiet.md" in got or "pages/quiet.md" not in left_out:
            fault("a file the change does not cite was given, or was not named as left out")
        if not any(m.startswith("pages/big.md: ") and "cited by the change" in m for m in marks) \
                or any("x" * 100 in t for m, t in texts.items() if m.startswith("pages/big.md")):
            fault("a cited file past the size given whole was not given as the names of its units")
        given, left, size = run("words", ["README.md"])
        sizes.append(("a README-only change", size, CONTEXT_WORDS_TARGET))
        if not any(m.startswith("%s: " % REGISTRY) and re.search(r": \d+ bytes, left out", m) for m in left):
            fault("a words read does not name %s as left out with its size" % REGISTRY)
        given, left, size = run("code", ["HOW-WE-BUILD.md"])
        sizes.append(("a one-line code change", size, CONTEXT_CODE_TARGET))
        for want, why in ((REGISTRY, "a code read carries the registry (F(1))"),
                          ("check.sh", "its partner"), ("library/reviewer.md", "a page that names it"),
                          ("README.md", "the README's index")):
            if want not in given:
                fault("a one-line change to HOW-WE-BUILD.md is not given %s: %s" % (want, why))
        given, left, size = run("words", ["library/rulebook-files.md"])
        if "check.sh" not in given:
            fault("a change to library/rulebook-files.md is not given check.sh, its partner")
        # A RISKY CHANGE IS A CLASS, NEVER EVERY FILE (decision 0018).
        given, left, size = run("risky", ["check.sh"])
        sizes.append(("a one-line change to check.sh, risky", size, CONTEXT_RISKY_TARGET))
        for want, why in ((REGISTRY, "a risky read carries the registry"),
                          (".github/workflows/check.yml", "the workflow that runs it"),
                          ("review-gate.py", "the gate it runs, as its sections naming check.sh"),
                          ("library/rulebook-files.md", "its partner")):
            if want not in given:
                fault("a one-line change to check.sh is not given %s: %s" % (want, why))
        for never in ("RICH-DATA.md", "board/build.py", "CHARTER.md"):
            if never in given:
                fault("a one-line change to check.sh is given %s, which names nothing it changed" % never)
        if len(given) >= len(tree) // 2:
            fault("a risky change is given %d of %d files: every file, near enough" % (len(given), len(tree)))
        # Coverage on a made-up tree. An omitted partner that changes the verdict
        # is selected: the workflow that runs a check, and the function of a large
        # gate that names it, while the gate's other functions and a page naming
        # nothing changed are left out, named with their sizes.
        gate = "".join("def other_%d():\n    %r\n\n\n" % (i, "x" * 3000) for i in range(30))
        gate += "def runs_the_check():\n    return 'check.sh runs this'\n"
        files = {"HOW-WE-BUILD.md": "page\n", "README.md": "# map\n\n## Where each topic lives\n\nrows\n",
                 "check.sh": "echo the guard\n", "review-gate.py": gate, ".github/workflows/check.yml": "run: check.sh\n",
                 "library/rulebook-files.md": "Scope: x. Open when: y.\n", "stray.md": "names nothing changed\n",
                 REGISTRY: "{}\n"}
        got, marks, left_out, texts = made_up("risky", files, ["check.sh"],
                                               "diff --git a/check.sh b/check.sh\n@@ -1,1 +1,1 @@\n-a\n+b\n")
        want = {"HOW-WE-BUILD.md", "README.md", "check.sh", "review-gate.py", ".github/workflows/check.yml",
                "library/rulebook-files.md", REGISTRY}
        if got != want or "stray.md" not in left_out:
            fault("a risky change to check.sh on a made-up tree is given %s, not %s with stray.md left out"
                  % (sorted(got), sorted(want)))
        gate_part = "".join(t for m, t in texts.items() if m.startswith("review-gate.py"))
        if "def runs_the_check" not in gate_part or "def other_1(" in gate_part:
            fault("a large partner was not given as its one function naming the touched file")
        # Over-selection, held without a size: a page that names no changed file
        # and is no partner of one is left out, named with its size.
        picked = ctx.select("words", ["HOW-WE-BUILD.md", "a.md", "names-a.md", "stray.md"], ["a.md"],
                            "diff --git a/a.md b/a.md\n@@ -1,1 +1,1 @@\n-a\n+b\n",
                            read=lambda f: {"names-a.md": "see a.md\n"}.get(f, "page\n"))
        got = {re.split(r"[,:]", m)[0] for m, t, b in picked if t is not None}
        if got != {"HOW-WE-BUILD.md", "a.md", "names-a.md"}:
            fault("a change to a.md is given %s, not the operating page, a.md and the page naming it" % sorted(got))
        if not any(t is None and m.startswith("stray.md: ") for m, t, b in picked):
            fault("a page naming no changed file is not named as left out")
        # A PAGE NAMING A CHANGED FILE IS ITS PASSAGES NAMING IT (#235, fix 3): each
        # whole, with its list, table and fenced lines, the page's opening and the
        # heading above it, even when the change's own lines name nothing of it;
        # the page's other passages left out, its size and how to ask said.
        policy = ("# Title\n\nScope: x. Open when: y.\n\n**Unrelated.** says nothing.\n\n## Section\n\n"
                  "**Policy.** a.md must keep its rule. Two things:\n\n- one\n- two\n\n| t | u |\n|---|---|\n"
                  "| a | b |\n\n**Other.** not here.\n\n**Opens.** the code:\n\n```\ncode naming a.md\n\nmore code after a blank\n```\n\n"
                  "**Last.** fine.\n")
        got, marks, left_out, texts = made_up("words", {"HOW-WE-BUILD.md": "page\n", "a.md": "page\n",
                                                        "policy.md": policy}, ["a.md"],
                                               "diff --git a/a.md b/a.md\n@@ -1,1 +1,1 @@\n-page\n+a page\n")
        part = "".join(t for m, t in texts.items() if m.startswith("policy.md"))
        mark = "".join(m for m in marks if m.startswith("policy.md"))
        for has in ("Scope: x.", "## Section", "**Policy.**", "- two", "| a | b |", "**Opens.**", "more code after a blank"):
            if has not in part:
                fault("a page naming a changed file was not given %r with its passage naming it" % has)
        for hasnt in ("**Unrelated.**", "**Other.**", "**Last.**"):
            if hasnt in part:
                fault("a page naming a changed file was given %r, a passage naming nothing changed" % hasnt)
        if "of %d bytes" % len(policy.encode("utf-8")) not in mark or "asked for as policy.md" not in mark \
                or "policy.md" in left_out:
            fault("a page given as its passages does not say its size and how to ask for it whole (%r)" % mark)
        # Every heading above a passage, one a level (#291's first read): under a
        # `###`, its `##` parent comes too, never a sibling or a deeper heading.
        nested = ("# Title\n\nScope: x.\n\n## Parent\n\n**P.** nothing.\n\n### Sibling\n\n**S.** nothing.\n\n"
                  "### Child\n\n#### Deeper\n\n**D.** nothing.\n\n### Holder\n\n**H.** a.md is held here.\n\n"
                  "## After\n\n**A.** nothing.\n")
        part = ctx.passages(nested, ["a.md"]) or ""
        for has in ("## Parent", "### Holder", "**H.**"):
            if has not in part:
                fault("a passage under a nested heading was not given %r" % has)
        for hasnt in ("### Sibling", "### Child", "#### Deeper", "## After"):
            if hasnt in part:
                fault("a passage under a nested heading was given %r, which it does not sit under" % hasnt)
        # #291's second read: a passage naming a file by its bare name is kept, and
        # a fenced block comes with the paragraph that opens it, either way round.
        wake = ".github/workflows/wake.yml"
        kit = ("# T\n\nScope: x.\n\n**Full.** %s wakes the gate.\n\n**Kit.** its copy matches it:\n\n"
               "```\nuses: %s\n```\n\n**Bare.** wake.yml runs it.\n\n**Lead.** the template:\n\n```\nnothing\n```\n\n"
               "**Other.** nothing.\n" % (wake, wake))
        got, marks, left_out, texts = made_up("code", {"HOW-WE-BUILD.md": "page\n", wake: "on: x\n", "kit.md": kit},
                                               [wake], "diff --git a/%s b/%s\n@@ -1,1 +1,1 @@\n-a\n+b\n" % (wake, wake))
        part = "".join(t for m, t in texts.items() if m.startswith("kit.md"))
        for has in ("**Full.**", "**Kit.**", "uses: ", "**Bare.**"):
            if has not in part:
                fault("a page naming a changed file was not given %r" % has)
        for hasnt in ("**Lead.**", "**Other.**"):
            if hasnt in part:
                fault("a page naming a changed file was given %r, naming none of it" % hasnt)
        # A touched file past the limit is given the sections it touches.
        big = "# Big\n\n" + "".join("## Part %d\n\n%s\n" % (i, "words " * 2000) for i in range(8))
        picked = ctx.select("words", ["HOW-WE-BUILD.md", "big.md"], ["big.md"],
                            "diff --git a/big.md b/big.md\n@@ -30,1 +30,1 @@\n-a\n+b\n",
                            read=lambda f: big if f == "big.md" else "page\n")
        part = [b for m, t, b in picked if m.startswith("big.md")]
        if len(part) != 1 or not 0 < part[0] < len(big) // 2:
            fault("a touched file past %d bytes was not given as the sections its hunks fall in (%s)"
                  % (ctx.WHOLE, part))
        # A generated file of records, one a line, is given the records touched.
        rows = "[" + ",\n".join('{"from":"%d","text":"%s"}' % (i, "words " * 400) for i in range(60)) + "]\n"
        got = ctx.widened(rows, "knows.json", ctx.hunks(
            "diff --git a/knows.json b/knows.json\n@@ -30,1 +30,1 @@\n-a\n+b\n", "knows.json")) or ""
        if '"from":"29"' not in got or '"from":"28"' in got or '"from":"31"' in got:
            fault("a one-record change to a file of records, one a line, was not given that record alone")
        # MORE COMES WHEN THE READER ASKS: one unit of a file, alone.
        road = json.dumps({"items": [{"id": "P1", "plain": "one"}, {"id": "P2", "plain": "two"}]}, indent=2)
        for text, want, has, hasnt in ((gate, "review-gate.py#runs_the_check", "check.sh runs this", "other_1"),
                                       (big, "big.md#Part 3", "## Part 3", "## Part 4"),
                                       ("# T\n\n## 6. Evidence\n\nkept\n\n## 7. Other\n\nnot\n", "PRODUCT.md#6",
                                        "kept", "not"),
                                       (road, "roadmap.json#P2", '"two"', '"one"'),
                                       ("# D\n\n- **G. One.** gone\n- **H. Two.** kept\n  - its own line\n"
                                        "- **I. Three.** not\n\nAfter.\n", "D.md#H", "its own line", "not")):
            got = ctx.unit(text, *want.split("#", 1))
            if not got or has not in got or hasnt in got:
                fault("%s was not given as that unit alone" % want)
        if ctx.unit(gate, "review-gate.py", "no_such_thing") is not None:
            fault("a unit a file does not have was given as something")
        for what, path, src, wants in SCRIPT_CASES:
            for name, want in wants:
                got, why = ctx.unit_and_why(src, path, name)
                if got != want:
                    fault("%s: %s#%s was given %s, not %s" % (what, path, name, "nothing" if got is None else
                                                               "%d lines" % got.count("\n"),
                                                               "nothing" if want is None else "itself whole"))
                elif want is None and (not why or "\n" in why):
                    fault("%s: %s#%s fell back without its one-line reason" % (what, path, name))
        items = ctx.touched_items(road, "diff --git a/roadmap.json b/roadmap.json\n@@ -9,1 +9,1 @@\n-a\n+b\n",
                                  "roadmap.json")
        if not items or '"two"' not in items or '"one"' in items:
            fault("a change to one roadmap item was not given that item alone (%r)" % items)
    except Exception as e:  # noqa: BLE001
        fault("the selector raised %s" % type(e).__name__)
    if not quiet and len(sizes) == 3:
        for what, size, target in sizes:
            print("size: %s is given %d bytes (target %d%s)" % (
                what, size, target, ", %d over: a reading, never a failure" % (size - target)
                if size > target else ""))
    if not bad and not quiet:
        print("ok: every read is a selection: a change is given its partners, a large one as its sections naming "
              "the change, the passages naming it and on a code or risky read the registry, and no page naming none "
              "of it; every other file is named with its size, a large file is given the sections it touches, a "
              "risky change is given no file it does not touch or need, and a unit asked for is given alone; a "
              "script's definition is given whole or not at all, with why, in each of %d agreed cases"
              % sum(len(c[3]) for c in SCRIPT_CASES))
    return bad


# GITHUB'S EXPRESSION LIMIT (#153's merge): a block scalar carrying `${{ }}` is
# one expression to GitHub, refused past 21,000 characters, and a workflow it
# refuses loads not at all: no job runs, a push leaves a failed run of no jobs,
# and every ask on `main` started nothing until the expression moved to `env:`.
EXPRESSION_MAX = 21000


def expression_faults(text):
    """Each block scalar (`run: |` and the like) that carries an expression past GitHub's limit."""
    lines, out = text.splitlines(), []
    for i, line in enumerate(lines):
        m = re.match(r"^(\s*)(?:- )?[\w-]+: [|>][-+]?\s*$", line)
        if not m:
            continue
        body = []
        for l in lines[i + 1:]:
            if l.strip() and len(l) - len(l.lstrip()) <= len(m.group(1)):
                break
            body.append(l)
        cut = min((len(l) - len(l.lstrip()) for l in body if l.strip()), default=0)
        block = "\n".join(l[cut:] for l in body).strip("\n")
        if "${{" in block and len(block) > EXPRESSION_MAX:
            out.append("line %d, %d characters" % (i + 1, len(block)))
    return out


def _check_expressions(quiet=False):
    """No workflow here carries an expression GitHub would refuse to load."""
    bad = 0
    for path in sorted(glob.glob(".github/workflows/*.yml")):
        got = expression_faults(_read(path))
        if got:
            bad += 1
            if not quiet:
                print("  workflow: %s carries an expression in a block past GitHub's %d characters (%s), so "
                      "GitHub loads none of it; move the expression to `env:`" % (path, EXPRESSION_MAX, "; ".join(got)))
    if not bad and not quiet:
        print("ok: no workflow carries an expression in a block past GitHub's %d characters" % EXPRESSION_MAX)
    return bad


# THE MONITOR (decision 0014's recovery, agreed with Astra, 6 October 2026): a
# review ask never disappears silently. Its shell is lifted out of monitor.yml
# whole and RUN against a fake `gh` and a short clock, on each way a read can
# be lost — this incident's two among them — and on the ways it is not.
MONITOR_WORKFLOW = ".github/workflows/monitor.yml"
CANARY_WORKFLOW = ".github/workflows/canary.yml"
MONITOR_CASES = (
    # what, the review.yml runs since the ask (id, status, job count, review job), the
    # badge's check runs, an open Reviewer-down issue and what it says, and what must follow
    ("review.yml over GitHub's limit: its run fails with no jobs (5 October, #154)",
     [(1, "completed", 0, None)], [], "", "", "could not load"),
    ("the provider refusing the request's parameters (6 October, #154's read of 71f72f6)",
     [(1, "completed", 1, "success")],
     [("neutral", "Did not read: the provider refused the read: HTTP 404 from openrouter: No endpoints "
                  "found that can handle the requested parameters.")], "", "", "HTTP 404"),
    ("the same refusal, which review.yml has already told him of",
     [(1, "completed", 1, "success")],
     [("neutral", "Did not read: the provider refused the read: HTTP 404")], "12",
     "@Adonis80 the reviewer could not read #7 at `abc`: the provider refused", None),
    ("no run of review.yml at all", [], [], "", "", "no run of review.yml began"),
    ("a run whose review job was skipped", [(1, "completed", 1, "skipped")], [], "", "",
     "no run of review.yml began"),
    ("a read started that never signed", [(1, "in_progress", 1, None)], [], "12", "", "had no verdict"),
    ("a clean verdict from another app, which is no verdict", [(1, "in_progress", 1, None)],
     [("success", "No findings", 1)], "", "", "had no verdict"),
    ("a read signed clean", [(1, "completed", 1, "success")], [("success", "No findings")], "", "", None),
    ("a read signed blocking", [(1, "completed", 1, "success")], [("failure", "Blocking findings")], "", "", None),
    ("a read the budget parked, which is his own limit and not an outage", [(1, "completed", 1, "success")],
     [("neutral", "Did not read: budget refused: the cash limit admits no read now, so the slice parks")],
     "", "", None),
)


def monitor_says(text, runs, checks, open_issue, said):
    """Run the monitor's shell against a fake `gh`. (exit status, the issue calls it made), or None."""
    script = wake_script(text)
    if script is None:
        return None
    asked = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 1))
    signed = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 1))
    with tempfile.TemporaryDirectory() as d:
        def put(name, obj):
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                json.dump(obj, f)
        put("pull.json", {"head": {"sha": "abc"}})
        put("runs.json", {"workflow_runs": [{"id": i, "status": s} for i, s, _, _ in runs]})
        for i, _, total, job in runs:
            put("jobs-%d.json" % i, {"total_count": total, "jobs": [{"name": "review", "conclusion": job}] if total else []})
        put("checks.json", {"check_runs": [{"app": {"id": REVIEWER_APP_ID if len(c) < 3 else c[2]}, "status": "completed",
                                            "completed_at": signed, "conclusion": c[0], "output": {"title": c[1]}}
                                           for c in checks]})
        put("comments.json", [{"body": said}] if said else [])
        bin_ = os.path.join(d, "bin")
        os.mkdir(bin_)
        with open(os.path.join(bin_, "gh"), "w", encoding="utf-8") as f:
            f.write('#!/usr/bin/env bash\nD=%s\n' % shlex.quote(d) + r'''
case "$1 $2" in
  "issue list") printf '%s' "$OPEN_ISSUE"; exit 0 ;;
  "issue comment"|"issue create") printf '%s\n' "$*" >> "$D/calls"; exit 0 ;;
esac
url=$2; jqf=.
[ "${3:-}" = --jq ] && jqf=$4
case "$url" in
  */pulls/*) f=pull.json ;;
  */check-runs*) f=checks.json ;;
  */workflows/review.yml/runs*) f=runs.json ;;
  */actions/runs/*/jobs*) id=${url#*/actions/runs/}; f=jobs-${id%%/*}.json ;;
  */comments*) f=comments.json ;;
  *) echo "unexpected gh api $url" >&2; exit 9 ;;
esac
jq -r "$jqf" < "$D/$f"
''')
        os.chmod(os.path.join(bin_, "gh"), 0o755)
        env = dict(os.environ, PATH=bin_ + os.pathsep + os.environ.get("PATH", ""), GH_TOKEN="t", REPO="o/r", PR="7",
                   ASKED=asked, OWNER="Adonis80", RUN="https://x/run/1", OPEN_ISSUE=open_issue,
                   APPEAR="2", DEADLINE="4", TOLD_WAIT="1", POLL="0.2")
        try:
            p = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            return None
        calls = open(os.path.join(d, "calls"), encoding="utf-8").read() if os.path.exists(os.path.join(d, "calls")) else ""
    return p.returncode, calls


def monitor_faults(text, review):
    """What the monitor has lost of telling him a review ask disappeared."""
    lost = []
    cond = lambda t: (re.search(r"^    if: >-\n((?:      .*\n)+)", t, re.M) or [None, None])[1]
    if not cond(text) or cond(text) != cond(review):
        lost.append("the job's condition, review.yml's word for word, so it watches every ask and nothing else")
    if re.search(r"^  (pull_request|push|workflow_dispatch|schedule)", text, re.M):
        lost.append("no trigger but `issue_comment`, and no clock (library/reviewer-parking.md)")
    if "secrets." in text or "environment:" in text:
        lost.append("no secret and no environment: it reads and tells, and holds no key")
    if "app.id == %d" % REVIEWER_APP_ID not in text:
        lost.append("the badge known by the App's id, %d, as the gate knows it" % REVIEWER_APP_ID)
    for what, runs, checks, issue, said, want in MONITOR_CASES:
        got = monitor_says(text, runs, checks, issue, said)
        if got is None:
            lost.append("a shell the harness can run: one `run: |` block, no `${{ }}` in it")
            break
        rc, calls = got
        if want is None and (rc != 0 or calls):
            lost.append("when %s, nothing said (it exited %d and called %r)" % (what, rc, calls))
        elif want is not None and (rc == 0 or want not in calls or "@Adonis80" not in calls
                                   or ("issue comment 12" not in calls if issue else "issue create" not in calls)):
            lost.append("when %s, the Chairman told on the one Reviewer-down issue, saying %r (it exited %d and "
                        "called %r)" % (what, want, rc, calls))
    return lost


MONITOR_LOOSENINGS = (
    ("the budget's park taken as an outage", lambda t: t.replace('"Did not read: budget refused"*) echo', '"never"*) echo', 1)),
    ("a run with no jobs taken as one still to come", lambda t: t.replace('|| unloaded=yes', '|| :', 1)),
    ("no deadline", lambda t: t.replace('[ "$(now)" -lt "$deadline" ] ||', 'true ||', 1)),
    ("a verdict from any app", lambda t: t.replace("select(.app.id == 5000405 and", "select(", 1)),
    ("a second word beside review.yml's", lambda t: t.replace('told && {', 'false && {', 1)),
    ("a trigger on every push", lambda t: t.replace("on:\n  issue_comment:", "on:\n  push:\n  issue_comment:", 1)),
    ("an ordinary comment watched", lambda t: t.replace("startsWith(github.event.comment.body, '/claude review') &&\n", "", 1)),
)


def _check_monitor(quiet=False):
    try:
        text, review = _read(MONITOR_WORKFLOW), _read(REVIEW_WORKFLOW)
    except OSError as e:
        if not quiet:
            print("  monitor: %s" % e)
        return 1
    bad = 0
    for f in monitor_faults(text, review):
        if not quiet:
            print("  monitor: %s must keep %s" % (MONITOR_WORKFLOW, f))
        bad += 1
    changes = [(what, loosen(text)) for what, loosen in MONITOR_LOOSENINGS]
    said = iter(fanned([functools.partial(monitor_faults, c, review) for _, c in changes if c != text]))
    for what, changed in changes:
        if changed == text or not next(said):
            if not quiet:
                print("  monitor: the loosening %r %s" % (what, "no longer applies" if changed == text else "passed"))
            bad += 1
    if not bad and not quiet:
        print("ok: a review ask is watched outside review.yml, on review.yml's own condition and no clock; its "
              "shell, run on %d cases, tells the Chairman on the one Reviewer-down issue when review.yml cannot "
              "load, starts no read, signs nothing by the deadline or does not read, this incident's two shapes "
              "among them, and says nothing on a read or the budget's park; each of %d loosenings was refused"
              % (len(MONITOR_CASES), len(MONITOR_LOOSENINGS)))
    return bad


# THE CANARY (decision 0014's recovery): what it must keep, held on the text,
# since a real request is the one thing check.sh never sends. Its first run on
# main is the proof that it works, and is cited where it lands.
CANARY_MUST = (
    ("on:\n  push:\n    branches: [main]\n  workflow_dispatch:\n", "no trigger but a push to main and a dispatch"),
    ("    if: github.ref == 'refs/heads/main'\n", "the classifying job run from main alone"),
    ("    if: needs.classify.outputs.machinery == 'yes' && github.ref == 'refs/heads/main'\n",
     "the read run from main alone, and only after a machinery merge"),
    ("    environment: %s\n" % KEY_ENVIRONMENT, "the door: the key readable from main alone"),
    ("python3 review-gate.py machinery", "the merge classified by review-gate.py's machinery()"),
    ("&& 'canary' ||", "a plain canary's check run named %r, which the hold reads" % CANARY_CHECK),
    ('python3 "$reg/ask.py" "$reg/registry.json" "$role"', "the read sent through the real caller and registry"),
    ('python3 "$reg/ask.py" record open "$ledger"', "the read recorded as an attempt"),
    ('python3 "$reg/ask.py" record close "$ledger"', "the attempt closed with its outcome"),
    ('python3 "$reg/ask.py" derive "$out"', "the verdict derived as a review's is"),
    ("REVIEW_CASH_WEEKLY: ${{ secrets.REVIEW_CASH_WEEKLY }}", "the weekly limit, so the spending check admits it"),
    ("if: failure() && (inputs.probe == '' || inputs.probe == 'none')",
     "the Chairman told when a canary, and not a probe, fails"),
    ('title="Reviewer down: GLM did not read"', "the one Reviewer-down issue"),
)


def canary_faults(text, review, caller):
    lost = [what for line, what in CANARY_MUST if line not in text]
    if re.search(r"^  (schedule|pull_request|issue_comment)", text, re.M):
        lost.append("no clock and no trigger a branch can start (library/reviewer-parking.md)")
    if sorted(set(re.findall(r"secrets\.([A-Z_]+)", text))) != ["ANTHROPIC_CONSOLE_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN",
                                                                  "OPENROUTER_API_KEY", "REVIEW_CASH_WEEKLY"]:
        lost.append("no secret but the providers' credentials the registry may name and the weekly limit")
    # A role read through claude-code (decision 0019) is read by review.yml's
    # own pinned tool, installed where no secret is, as review.yml installs it.
    steps = re.split(r"\n\s*- name: ", text)
    if (re.findall(TOOL_PIN, text) != re.findall(TOOL_PIN, review) or len(re.findall(TOOL_PIN, text)) != 1
            or re.search(r"npm install[^\n]*@anthropic-ai/claude-code(?!@\d)", text)
            or any("npm install" in s and "secrets." in s for s in steps)):
        lost.append("review.yml's pinned reviewer tool, installed once in a step that holds no secret")
    if '--tools "" --restricted' not in text or '--model "$model" --effort "$effort"' not in text:
        lost.append("a claude-code read with every tool off, at the registry's model and effort")
    # The schema it asks for is review.yml's own line, and the one the gate holds.
    m = re.findall(r"^ *schema='(.*)'$", review, re.M)
    try:
        same = len(m) == 1 and json.loads(m[0]) == FINDINGS_SCHEMA
    except ValueError:
        same = False
    if not same or """schema=$(sed -n "s/^ *schema='\\(.*\\)'$/\\1/p" .github/workflows/review.yml)""" not in text:
        lost.append("the schema review.yml asks every read for, read from its one line")
    if sorted(re.findall(r'^    "([a-z-]+)": lambda body, lim', caller, re.M)) != ["output-cap", "price-cap"]:
        lost.append("a caller whose probes are the output cap and the price filter, and nothing else")
    for w in (REVIEW_WORKFLOW, PRODUCT_WORKFLOW):
        if "CANARY_PROBE" in _read(w):
            lost.append("no probe set by %s" % w)
    # Each probe adds its one limit, from the registry, and nothing else.
    try:
        spec = importlib.util.spec_from_file_location("ask_for_canary", CALLER)
        ask = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ask)
        lim = {"input_price": 1.5, "output_price": 2.5, "output_tokens": 777, "context": 1000}
        added = {}
        for name, apply in ask.PROBES.items():
            body = {"model": "m"}
            apply(body, lim)
            added[name] = body
    except Exception:  # noqa: BLE001  (a caller that cannot be probed is the fault itself)
        added = {}
    if added != {"output-cap": {"model": "m", "max_tokens": 777},
                 "price-cap": {"model": "m", "provider": {"max_price": {"prompt": 1.5, "completion": 2.5}}}}:
        lost.append("each probe adding its one limit from the registry (it added %r)" % added)
    return lost


CANARY_LOOSENINGS = (
    ("the door removed", lambda t: t.replace("    environment: reviewer\n", "", 1)),
    ("a branch's dispatch let through", lambda t: t.replace(" && github.ref == 'refs/heads/main'\n", "\n", 1)),
    ("a daily clock", lambda t: t.replace("  workflow_dispatch:\n", "  schedule:\n    - cron: '0 6 * * *'\n  workflow_dispatch:\n", 1)),
    ("the reviewer's signing key held", lambda t: t.replace("          GH_TOKEN: ${{ github.token }}\n          PROBE:",
                                                             "          KEY: ${{ secrets.REVIEWER_APP_KEY }}\n          GH_TOKEN: ${{ github.token }}\n          PROBE:", 1)),
    ("a probe's failure told as an outage", lambda t: t.replace("if: failure() && (inputs.probe == '' || inputs.probe == 'none')", "if: failure()", 1)),
    ("the read never recorded", lambda t: t.replace('python3 "$reg/ask.py" record open "$ledger"', 'echo 1 #')),
    ("the tool unpinned", lambda t: t.replace("claude-code@2.1.285", "claude-code", 1)),
    ("the tool installed beside the token", lambda t: t.replace(
        "        run: npm install -g @anthropic-ai/claude-code@",
        "        env:\n          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_CONSOLE_API_KEY }}\n        run: npm install -g @anthropic-ai/claude-code@", 1)),
    ("a claude-code read with its tools on", lambda t: t.replace('--tools "" --restricted', "--restricted", 1)),
)


def _check_canary(quiet=False):
    try:
        text, review, caller = _read(CANARY_WORKFLOW), _read(REVIEW_WORKFLOW), _read(CALLER)
    except OSError as e:
        if not quiet:
            print("  canary: %s" % e)
        return 1
    bad = 0
    for f in canary_faults(text, review, caller):
        if not quiet:
            print("  canary: %s must keep %s" % (CANARY_WORKFLOW, f))
        bad += 1
    for what, loosen in CANARY_LOOSENINGS:
        changed = loosen(text)
        if changed == text or not canary_faults(changed, review, caller):
            if not quiet:
                print("  canary: the loosening %r %s" % (what, "no longer applies" if changed == text else "passed"))
            bad += 1
    if not bad and not quiet:
        print("ok: after a machinery merge, and only from main behind the `%s` door, the canary sends one tiny read "
              "through the real caller and registry with review.yml's schema, recorded and admitted as an attempt, "
              "and tells the Chairman when it fails; each of %d loosenings was refused"
              % (KEY_ENVIRONMENT, len(CANARY_LOOSENINGS)))
    return bad


def _check_brief(path="AGENTS.md", quiet=False):
    """The reviewer's brief names every severity the schema asks for (#153's last read, advisory 5)."""
    try:
        text = _read(path)
    except OSError as e:
        text = ""
        if not quiet:
            print("  brief: %s" % e)
    sec = text.split("## Review guidelines", 1)[1] if "## Review guidelines" in text else ""
    sev = FINDINGS_SCHEMA["properties"]["findings"]["items"]["properties"]["severity"]["enum"]
    missing = [s for s in sev if s not in sec]
    if not quiet:
        print("  brief: %s's Review guidelines do not name %s, which the schema asks for" % (path, missing)
              if missing else "ok: %s's Review guidelines name every severity the schema asks for" % path)
    return 1 if missing else 0


# GLM DOWN, AND HE IS TOLD AT ONCE (his ruling, 6 October 2026). Nothing stands
# behind GLM, so a read that did not happen, for any reason but his own budget,
# opens one issue that @-mentions him or adds to the open one. Held by running
# the step's own script against a fake `gh`.
ALERT_STEP = "Tell the Chairman the reviewer is down"
ALERT_IF = "if: steps.read.outcome == 'failure' && !startsWith(steps.read.outputs.why, 'budget refused')"


def _alert_step(text):
    """The alert step's text, to the next step or the end of its job."""
    span = _step_span(text, ALERT_STEP)
    if not span:
        return ""
    step = text[span[0]:span[1]]
    end = re.search(r"^ {0,3}\S", step[1:], re.M)
    return step[:end.start() + 1] if end else step


def alert_says(text, open_issue):
    """Run the alert step's script with a fake `gh`. The calls it made, or None."""
    step = _alert_step(text)
    if not step:
        return None
    lines = step.splitlines()
    at = next((i for i, l in enumerate(lines) if l.strip() == "run: |"), None)
    if at is None:
        return None
    body = textwrap.dedent("\n".join(lines[at + 1:]))
    with tempfile.TemporaryDirectory() as d:
        bin_ = os.path.join(d, "bin")
        os.mkdir(bin_)
        log = os.path.join(d, "calls")
        with open(os.path.join(bin_, "gh"), "w", encoding="utf-8") as f:
            f.write('#!/usr/bin/env bash\nprintf "%%s\\n" "$*" >> %s\n'
                    'case "$1 $2" in "issue list") printf "%%s" "$OPEN_ISSUE" ;; esac\n' % shlex.quote(log))
        os.chmod(os.path.join(bin_, "gh"), 0o755)
        env = dict(os.environ, PATH=bin_ + os.pathsep + os.environ.get("PATH", ""), OPEN_ISSUE=open_issue,
                   GITHUB_REPOSITORY="o/r", PR="7", SHA="abc", REPO="Adonis80/secret-product",
                   WHY="the provider refused the read: HTTP 400",
                   OWNER="Adonis80", RUN="https://x/run/1", GH_TOKEN="t")
        try:
            p = subprocess.run(["bash", "-c", body], env=env, capture_output=True, text=True, timeout=30)
            calls = open(log, encoding="utf-8").read() if os.path.exists(log) else ""
        except (OSError, subprocess.SubprocessError):
            return None
    return calls if p.returncode == 0 else None


def alert_faults(text, path=None):
    """What a reviewer has lost of telling him when GLM did not read."""
    lost = []
    step = _alert_step(text)
    if ALERT_IF not in step:
        lost.append("a step `%s`, `%s`" % (ALERT_STEP, ALERT_IF))
    if not re.search(r"^  issues: write$", text, re.M):
        lost.append("`issues: write`, to tell him")
    if "${{" in step.split("run: |", 1)[-1]:
        lost.append("everything the alert says brought in through `env:`, none in its script")
    new, more = alert_says(text, ""), alert_says(text, "12")
    if not new or "issue create" not in new or "@Adonis80" not in new or "HTTP 400" not in new:
        lost.append("an issue opened that @-mentions him with the reason, when none is open (it called %r)" % new)
    # This repository's alert names the pull request and the commit; a
    # product's names neither, nor the product, this repository being public.
    elif path == PRODUCT_WORKFLOW and ("secret-product" in new or "#7" in new or "abc" in new):
        lost.append("an alert that names no product, pull request or commit (it called %r)" % new)
    elif path != PRODUCT_WORKFLOW and ("#7" not in new or "abc" not in new):
        lost.append("the pull request and commit named in the alert (it called %r)" % new)
    if not more or "issue comment 12" not in more or "issue create" in more or "@Adonis80" not in more:
        lost.append("the open issue added to, never a second opened (it called %r)" % more)
    return lost


ALERT_LOOSENINGS = (
    ("the alert on a budget refusal too", lambda t: t.replace(ALERT_IF, "if: steps.read.outcome == 'failure'", 1)),
    ("the alert never sent", lambda t: _without_step(t, ALERT_STEP)),
    ("a second issue opened beside the open one", lambda t: t.replace('          if [ -n "$n" ]; then', '          if false; then', 1)),
    ("the alert naming nobody", lambda t: t.replace('body="@$OWNER ', 'body="', 1)),
    ("no right to tell him", lambda t: t.replace("  issues: write\n", "", 1)),
)
# Each file's own: what its alert must name, or must not.
ALERT_NAMING = {
    REVIEW_WORKFLOW: ("the alert not naming the pull request", 'could not read #$PR at \\`$SHA\\`', "could not read a commit"),
    PRODUCT_WORKFLOW: ("the alert naming the product", "could not read a product's pull request", "could not read $REPO#$PR at $SHA"),
}


def _check_alert(quiet=False):
    """Both reviewers tell him when GLM did not read; each loosening refused."""
    bad = 0
    for path in (REVIEW_WORKFLOW, PRODUCT_WORKFLOW):
        try:
            text = _read(path)
        except OSError as e:
            print("  alert: %s" % e)
            return 1
        lost = alert_faults(text, path)
        if lost:
            if not quiet:
                print("  alert: %s must tell the Chairman when GLM did not read; it has lost %s"
                      % (path, "; ".join(lost)))
            bad += 1
            continue
        what, was, now = ALERT_NAMING[path]
        for what, loosen in ALERT_LOOSENINGS + ((what, lambda t: t.replace(was, now, 1)),):
            changed = loosen(text)
            if changed == text or not alert_faults(changed, path):
                if not quiet:
                    print("  alert: in %s, the loosening '%s' %s" % (path, what, "no longer applies"
                                                                    if changed == text else "was not refused"))
                bad += 1
    if not bad and not quiet:
        print("ok: when GLM does not read, for any reason but his budget, both reviewers open one issue "
              "that @-mentions him with the reason or add to the open one, their words through `env:` "
              "alone; run against a fake gh, and each of %d loosenings refused in each" % (len(ALERT_LOOSENINGS) + 1))
    return bad


# THE PRODUCT'S READ THROUGH GLM, run (#157's first read, advisory). The
# product reviewer's own `inflight()` and `ask()`, cut from its file, call the
# real caller against a provider served on this machine, so what a product
# sends is seen as it arrives: the pinned model, the ask that providers promise
# not to store or train on it, the prompt, and a spending check that counted
# both reviewers' reads in flight but its own, and sends nothing on a count it
# could not make.
PRODUCT_GLM_LOOSENINGS = (
    ("the product's own reads in flight not counted", "for w in review.yml review-product.yml; do", "for w in review.yml; do"),
    ("the reads in flight never given to the caller", 'INFLIGHT="$(inflight)" ', "INFLIGHT=0 "),
    ("a count not made taken as none", "--jq \".workflow_runs[] | select(.id != ${GITHUB_RUN_ID:-0}) | .id\" 2>/dev/null) || { echo unknown; return; }",
     "--jq \".workflow_runs[] | select(.id != ${GITHUB_RUN_ID:-0}) | .id\" 2>/dev/null) || { echo 0; return; }"),
)


def product_glm_says(text, runs, weekly):
    """Run the product's `ask()` on its GLM role against a local provider.

    `runs` maps each workflow to the ids GitHub would say are in progress, or is
    None for a `gh` that fails. (exit status, subtype, the chat requests the
    provider received), or None when the block could not be cut or run.
    """
    block = [l.strip() for l in text.splitlines() if l.strip().startswith("resolve() {")][:1]
    funcs = _block(text, lambda l: l == "inflight() {", lambda l: l == 'return "$r"')
    if not block or not funcs:
        return None
    chats = []
    with open(REGISTRY, encoding="utf-8") as f:
        reg = json.load(f)
    pinned = reg["roles"][ORDINARY_ROLE]["model"]

    class Provider(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, obj):
            data = json.dumps(obj).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._send({"data": {"usage_weekly": 0, "limit_remaining": None}})

        def do_POST(self):
            chats.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self._send({"id": "gen-1", "model": pinned, "usage": {"prompt_tokens": 9, "completion_tokens": 2, "cost": 0.01},
                        "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(
                            {"findings": [], "review": "To the CTO. I read it."})}}]})

    with tempfile.TemporaryDirectory() as d:
        # The registry admits an https provider alone, so this one serves TLS
        # on a certificate made for the run, trusted by the caller alone.
        cert, key = os.path.join(d, "cert.pem"), os.path.join(d, "key.pem")
        try:
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", cert,
                            "-days", "1", "-subj", "/CN=127.0.0.1", "-addext", "subjectAltName=IP:127.0.0.1"],
                           capture_output=True, check=True, timeout=60)
            tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            tls.load_cert_chain(cert, key)
        except (OSError, subprocess.SubprocessError, ssl.SSLError):
            return None
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Provider)
        server.socket = tls.wrap_socket(server.socket, server_side=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            p = _product_glm_run(d, server, reg, block, funcs, runs, weekly, cert)
        finally:
            server.shutdown()
            server.server_close()
    if p is None:
        return None
    said = p.stdout.split()
    if len(said) != 2 or not said[0].startswith("rc="):
        return None
    return int(said[0][3:]), said[1], chats


def _product_glm_run(d, server, reg, block, funcs, runs, weekly, cert):
    """The cut block, run in `d` with a fake `gh`; the finished process, or None."""
    try:
        regdir = os.path.join(d, "reg")
        os.mkdir(regdir)
        for f in (CALLER, RESOLVER):
            shutil.copy(f, regdir)
        for prov in reg["providers"].values():
            if prov.get("interface") == "openai-compatible":
                prov["base_url"] = "https://127.0.0.1:%d/api/v1" % server.server_address[1]
        with open(os.path.join(regdir, "registry.json"), "w", encoding="utf-8") as f:
            json.dump(reg, f)
        for f, said in (("system.txt", "the brief"), ("prompt.txt", "the product's diff, marked PRODUCT-DIFF")):
            with open(os.path.join(d, f), "w", encoding="utf-8") as g:
                g.write(said)
        bin_ = os.path.join(d, "bin")
        os.mkdir(bin_)
        with open(os.path.join(bin_, "gh"), "w", encoding="utf-8") as f:
            f.write('#!/usr/bin/env bash\n[ -z "$GH_FAILS" ] || exit 1\nq=""; url=""\n'
                    'while [ $# -gt 0 ]; do case "$1" in --jq) q=$2; shift ;; repos/*) url=$1 ;; esac; shift; done\n'
                    'w=${url#*/workflows/}; w=${w%%/*}\n'
                    'jq -n --argjson ids "$(printf "%s" "$RUNS" | jq -c --arg w "$w" ".[\\$w] // []")" '
                    '"{workflow_runs: [\\$ids[] | {id: .}]}" | jq -r "$q"\n')
        os.chmod(os.path.join(bin_, "gh"), 0o755)
        script = "\n".join(["set -uo pipefail", "t=%s reg=%s" % (shlex.quote(d), shlex.quote(regdir)),
                             "out=$t/resp.json err=$t/err.txt ledger=$t/attempts.jsonl schema='{\"type\":\"object\"}'"]
                            + block + funcs + ["}", 'r=0; ask "$ROLE" 600 > /dev/null || r=$?',
                                               'echo "rc=$r"; jq -r ".subtype // \\"answered\\"" "$out"'])
        env = dict(os.environ, PATH=bin_ + os.pathsep + os.environ.get("PATH", ""), ROLE=ORDINARY_ROLE,
                   RUNS=json.dumps(runs or {}), GH_FAILS="" if runs is not None else "1",
                   GITHUB_REPOSITORY="o/r", GITHUB_RUN_ID="99", OPENROUTER_API_KEY="k",
                   REVIEW_CASH_WEEKLY=str(weekly), NO_PROXY="127.0.0.1", no_proxy="127.0.0.1",
                   SSL_CERT_FILE=cert)
        for k in ("HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy"):
            env.pop(k, None)
        return subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        return None


def product_glm_faults(text):
    """What the product's read through GLM has lost, run three ways."""
    spec = importlib.util.spec_from_file_location("ask", CALLER)
    ask = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ask)
    with open(REGISTRY, encoding="utf-8") as f:
        reg = json.load(f)
    pinned = reg["roles"][ORDINARY_ROLE]["model"]
    lim = ask.limits(reg, pinned)
    # Room for this read and one other in flight, never two.
    one = ask.RUN_ATTEMPTS * ask.bound(lim, ask.READ_MOST)
    weekly = round(ask.bound(lim, 4000) + 1.5 * one, 2)
    lost = []
    sent = product_glm_says(text, {"review.yml": [1], "review-product.yml": [99]}, weekly)
    if not sent or sent[0] != 0 or sent[1] != "answered" or len(sent[2]) != 1:
        lost.append("a read sent and answered with one other read in flight (it gave %r)" % (sent,))
    else:
        body = sent[2][0]
        msgs = json.dumps(body.get("messages"))
        if body.get("model") != pinned \
                or (body.get("provider") or {}).get("data_collection") != "deny" or "PRODUCT-DIFF" not in msgs:
            lost.append("the pinned model, the ask not to store or train, and the prompt, in what was sent")
    for what, runs in (("two others in flight, one in each reviewer", {"review.yml": [1], "review-product.yml": [2, 99]}),
                       ("a count GitHub did not answer", None)):
        said = product_glm_says(text, runs, weekly)
        if not said or said[0] == 0 or said[1] != "budget_refused" or said[2]:
            lost.append("nothing sent on %s (it gave %r)" % (what, said))
    return lost


def _check_product_glm(quiet=False):
    """The product reviewer's GLM read, run; each loosening refused."""
    try:
        text = _read(PRODUCT_WORKFLOW)
        lost = product_glm_faults(text)
    except (OSError, ValueError, KeyError, TypeError, ImportError) as e:
        lost = ["it could not be run: %s" % e]
    if lost:
        print("  product read: %s has lost %s" % (PRODUCT_WORKFLOW, "; ".join(lost)))
        return 1
    bad = 0
    changes = [(what, text.replace(was, now, 1)) for what, was, now in PRODUCT_GLM_LOOSENINGS]
    said = iter(fanned([functools.partial(product_glm_faults, c) for _, c in changes if c != text]))
    for what, changed in changes:
        if changed == text or not next(said):
            print("  product read: the loosening '%s' %s" % (what, "no longer applies" if changed == text
                                                             else "was not refused"))
            bad += 1
    if not bad and not quiet:
        print("ok: a product's read through GLM, run against a local provider, sends the pinned model, "
              "the ask not to store or train and the prompt; counts both reviewers' reads in flight but "
              "its own, and sends nothing past the weekly limit or on a count not made; each of %d "
              "loosenings refused" % len(PRODUCT_GLM_LOOSENINGS))
    return bad


CONTEXT_LOOSENINGS = (
    ("the files a change cites left out", "    for f in cited(touched, tree, diff):\n", "    for f in ():\n"),
    ("a cited file of any size given whole", "        if size <= min(WHOLE, room):\n", "        if True:\n"),
    ("the registry dropped from a code read", "        give(REGISTRY, read(REGISTRY))", "        pass"),
    ("a risky read given every file whole", "    touched = [f for f in changed if f in tree]\n",
     "    touched = [f for f in changed if f in tree]\n    if cls == \"risky\":\n        touched = list(pool)\n"),
    ("a file left out unnamed", "            out.append((LEFT_OUT % (f, size), None))", "            pass"),
    ("every page given to the pilot", "        if not text or not any(t in text for t in touched):", "        if not text:"),
    ("the operating page's partner lost", '    ("HOW-WE-BUILD.md", ["check.sh"]),\n', ""),
    ("the gate's partners lost", ") + GATE_PARTNERS\n", ")\n"),
    ("a partner never brought back", "            out.extend(matched)", "            pass"),
    ("a large file given whole", '        if len(text.encode("utf-8")) <= WHOLE:', "        if True:"),
    ("a large partner given whole", '        elif text is None or len(text.encode("utf-8")) <= WHOLE:', "        elif True:"),
    ("the pages naming a change not given", '                give(f, text)\n            else:\n                give_part(f, "passages"',
     '                pass\n            else:\n                (f, "passages"'),
    ("a page naming a change given whole", "            found = passages(text, names)", "            found = None"),
    ("a list cut from the paragraph it follows", "            cur = blocks.pop()", "            pass"),
    ("a fenced block split at its blank lines", "            fence = mark.group(1)", "            pass"),
    ("a page's opening dropped from its passages", "    keep = set(range(body[0] + 1))", "    keep = set()"),
    ("a passage's headings dropped", "                keep.add(h)\n", "                pass\n"),
    ("a passage matched by its full path alone", "            found = passages(text, names)",
     "            found = passages(text, touched)"),
    ("a fenced block cut from the paragraph that opens it", "|\\s*\\||\\s*(?:```|~~~)\")", "|\\s*\\|\")"),
    ("a passage given only its nearest heading", "            if level is None or depth < level:",
     "            if level is None:"),
    ("any unit given for the one asked", "if n is not None and (n == name", "if True or (n == name"),
    ("a / after any ) read as a regex", 'if toks[-1][5] == "head":', "if True:"),
    ("a / after } read as a division", 'raise Unsure("a / after } at line %d: a regex or a division" % at)',
     "return False"),
    ("a for await's head not known", 'if val == "await" and len(toks) > 1', "if False and len(toks) > 1"),
    ("a name defined twice given", "    if len(found) != 1:", "    if not found:"),
    ("a template walked as code", "            i = template(i + 1)\n", "            i += 1\n"),
    ("a block comment read as code", '        if src.startswith("/*", i):', "        if False:"),
    ("a page's markup read as script", 'if not path.endswith((".html", ".htm")):\n        return [(0, text)]',
     "if True:\n        return [(0, text)]"),
    ("a declaration run on past its line", "if ends and _ends_before(toks, j, line_of):", "if False:"),
    ("a name also given as a method or property given anyway", "    if found and other:", "    if False:"),
    ("a name rebound from itself taken as handed on", "and (after is None or after[4] or", "and (True or"),
)


# ---------------------------------------------------------------------------
# ONLY WHAT CHANGED SINCE THE LAST READ (C, the Chairman's word of 21 October 2026:
# re-read only what changed; read it whole whenever the fix touches pricing or
# money). review-product.yml's block is taken out of the gather step as it stands
# and run on a real git history and a fake GitHub: it may hand the reader the
# difference alone in the one case where every condition holds, and the whole
# change in every case that is not exactly that one.
SINCE_START = '          range="origin/$MAIN...$SHA"\n'
SINCE_END = '          rm -f "$t/was.md" "$t/since-changed.txt"\n'
SINCE_APP = 4242
SINCE_CURL = r"""#!/bin/sh
for a; do u=$a; done
p=${u#https://api.github.com/repos/o/r/}
f="$FAKE/$(printf '%s' "$p" | tr '/?=&' '____')"
[ -f "$f" ] || exit 22
cat "$f"
"""


def since_block(text):
    """The re-read block of review-product.yml, dedented, or None."""
    a, b = text.find(SINCE_START), text.find(SINCE_END)
    if a < 0 or b < a or text.count(SINCE_START) != 1 or "${{" in text[a:b]:
        return None
    return "\n".join(l[10:] for l in text[a:b + len(SINCE_END)].splitlines()) + "\n"


def _since_case(block, case):
    """(range, earlier-read text or None, log) for one case, or a string saying it could not run."""
    what, files, opts = case
    with tempfile.TemporaryDirectory() as d:
        work, fake, binned, tmp = (os.path.join(d, n) for n in ("product", "fake", "bin", "tmp"))
        for x in (work, fake, binned, tmp):
            os.makedirs(x)
        with open(os.path.join(binned, "curl"), "w", encoding="utf-8") as f:
            f.write(SINCE_CURL)
        os.chmod(os.path.join(binned, "curl"), 0o755)
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update({"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                    "GIT_COMMITTER_EMAIL": "t@t", "GIT_CONFIG_NOSYSTEM": "1", "HOME": d})

        def git(*a):
            return subprocess.run(["git", "-C", work] + list(a), env=env, capture_output=True, text=True,
                                  check=True).stdout.strip()

        def commit(changes, msg):
            for path, body in changes.items():
                full = os.path.join(work, path)
                os.makedirs(os.path.dirname(full) or work, exist_ok=True)
                with open(full, "w", encoding="utf-8") as f:
                    f.write(body)
                git("add", path)
            git("commit", "-q", "--allow-empty", "-m", msg)
            return git("rev-parse", "HEAD")

        git("init", "-q", "-b", "main")
        commit({"app.js": "one\n// RISK: pricing — START\nprice\n// RISK: pricing — END\n", "notes.js": "a\n"}, "base")
        git("checkout", "-q", "-b", "pr")
        first = commit({"notes.js": "a\nb\n"}, "the work")
        old = commit({}, "Review-Ready: yes")
        if opts.get("main_in"):
            git("checkout", "-q", "main")
            commit({"other.js": "x\n"}, "main moved")
            git("checkout", "-q", "pr")
            git("merge", "-q", "--no-edit", "main")
        if opts.get("rewrite"):
            git("reset", "-q", "--hard", first + "~1")
            commit({"notes.js": "a\nc\n"}, "the work, rewritten")
        new = commit(files, "the fix")
        new = commit({}, "Review-Ready: yes")
        git("update-ref", "refs/remotes/origin/main", "main")
        shas = git("rev-list", "--reverse", "main..pr").split() if not opts.get("rewrite") else [old] + git("rev-list", "--reverse", "main..pr").split()
        listed = opts.get("commits", [{"sha": s} for s in shas])
        if opts.get("pad"):
            # A full page: the real commits last, where the newest are, so only the guard says whole.
            listed = [{"sha": "0" * 40}] * (100 - len(shas)) + [{"sha": s} for s in shas]

        def put(path, body):
            with open(os.path.join(fake, re.sub(r"[/?=&]", "_", path)), "w", encoding="utf-8") as f:
                f.write(json.dumps(body))
        if listed is not None:
            put("pulls/7/commits?per_page=100", listed)
        verdict = _since_incomplete() if opts.get("verdict") == "incomplete" else opts.get("verdict", {"app": {"id": SINCE_APP}, "status": "completed", "conclusion": "failure",
                                       "completed_at": "2030-01-01T00:00:00Z",
                                       "output": {"title": "Blocking findings", "summary": SINCE_SAID}})
        for s in shas:
            put("commits/%s/check-runs?check_name=juku-reviewer&app_id=%d&filter=all&per_page=100" % (s, SINCE_APP),
                {"check_runs": opts.get("verdicts", [verdict]) if s == old else []})
        script = ("set -euo pipefail\nt=%s\nwork=%s\ng() { git -C \"$work\" \"$@\"; }\n" % (tmp, work)) + block
        e = dict(env, PATH=binned + os.pathsep + env.get("PATH", ""), FAKE=fake, TOKEN="not-a-token", REPO="o/r",
                 PR="7", SHA=new, MAIN="main", GITHUB_WORKSPACE=os.getcwd(),
                 REVIEWER_APP_ID=opts.get("app_id", str(SINCE_APP)), role=opts.get("role", "reviewer-main"))
        try:
            p = subprocess.run(["bash", "-c", script + 'printf "RANGE=%s\\n" "$range"\n'], env=e,
                               capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError) as exc:
            return "could not be run (%s)" % exc
        if p.returncode != 0:
            return "exited %d: %s" % (p.returncode, (p.stdout + p.stderr)[-300:])
        rng = (re.findall(r"^RANGE=(.*)$", p.stdout, re.M) or [""])[-1]
        since = os.path.join(tmp, "since.txt")
        said = open(since, encoding="utf-8").read() if os.path.exists(since) else None
        return ("delta" if rng == "%s..%s" % (old, new) else "whole" if rng == "origin/main...%s" % new else rng), said, p.stdout


# An earlier verdict as review-product.yml signs one: the review, then its spend line.
SINCE_SAID = "the earlier words\n\n---\nSpend: class code, role reviewer-main, model m, effort max"


def _since_verdict(summary):
    return {"app": {"id": SINCE_APP}, "status": "completed", "conclusion": "failure",
            "completed_at": "2030-01-01T00:00:00Z", "output": {"title": "Blocking findings", "summary": summary}}


def _since_incomplete():
    """An incomplete read's verdict as it is really signed: the caller's own `incomplete` rewrite of a
    needs-context answer, its review then its findings then the spend line, as Sign the verdict writes them."""
    spec = importlib.util.spec_from_file_location("ask", CALLER)
    ask = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ask)
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "out.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump({"result": json.dumps({"verdict": "needs-context", "needs": ["x.js"],
                                             "review": "the earlier words", "findings": []})}, f)
        kept = os.environ.pop("GITHUB_STEP_SUMMARY", None)
        try:
            ask.incomplete_file(out)
        finally:
            if kept is not None:
                os.environ["GITHUB_STEP_SUMMARY"] = kept
        with open(out, encoding="utf-8") as f:
            got = json.loads(json.load(f)["result"])
    found = "\n".join("- **%s**: %s" % (x["severity"], x["text"]) for x in got["findings"])
    return _since_verdict("%s\n\n---\n*The findings the verdict was derived from:*\n%s\n\n---\n%s"
                          % (got["review"], found, SINCE_SAID.split("---\n", 1)[1]))


SINCE_CASES = (
    ("a fix to ordinary code, nothing else moved", {"notes.js": "a\nb\nfixed\n"}, {}, "delta"),
    ("a fix to a file named for prices", {"pricing.js": "x\n"}, {}, "whole"),
    ("a fix to the till", {"the-till.html": "x\n"}, {}, "whole"),
    ("a fix to a file named for money", {"lib/refunds.py": "x\n"}, {}, "whole"),
    ("a fix inside a marked pricing span", {"app.js": "one\n// RISK: pricing — START\nprice2\n// RISK: pricing — END\n"}, {}, "whole"),
    ("main brought in since the read", {"notes.js": "a\nb\nfixed\n"}, {"main_in": True}, "whole"),
    ("the read's commit no longer beneath, rewritten", {"notes.js": "a\nc\nd\n"}, {"rewrite": True}, "whole"),
    ("no verdict before: the read before ended neutral", {"notes.js": "a\nb\nfixed\n"},
     {"verdict": {"app": {"id": SINCE_APP}, "status": "completed", "conclusion": "neutral", "output": {"summary": SINCE_SAID}}}, "whole"),
    ("a verdict signed by another app", {"notes.js": "a\nb\nfixed\n"},
     {"verdict": {"app": {"id": 1}, "status": "completed", "conclusion": "success", "output": {"summary": SINCE_SAID}}}, "whole"),
    ("the commits unread", {"notes.js": "a\nb\nfixed\n"}, {"commits": None}, "whole"),
    ("a hundred commits, more than one page", {"notes.js": "a\nb\nfixed\n"}, {"pad": True}, "whole"),
    ("no App id", {"notes.js": "a\nb\nfixed\n"}, {"app_id": ""}, "whole"),
    ("the read before was incomplete", {"notes.js": "a\nb\nfixed\n"},
     {"verdict": "incomplete"}, "whole"),
    ("the read before was another role's, the change now risky", {"notes.js": "a\nb\nfixed\n"},
     {"role": "reviewer-risky"}, "whole"),
    ("a failure and a later success on the read's commit: the failure's words handed on", {"notes.js": "a\nb\nfixed\n"},
     {"verdicts": [_since_verdict(SINCE_SAID),
                   dict(_since_verdict("a later clean read\n\n---\nSpend: class code, role reviewer-main, model m"),
                        conclusion="success", completed_at="2030-01-02T00:00:00Z")]}, "delta"),
    ("the read before names no role", {"notes.js": "a\nb\nfixed\n"},
     {"verdict": _since_verdict("the earlier words")}, "whole"),
    ("the read before names this role only in its words, not its last spend line", {"notes.js": "a\nb\nfixed\n"},
     {"verdict": _since_verdict("Spend: class code, role reviewer-main, model m\n\n---\n"
                                "Spend: class risky, role reviewer-risky, model m")}, "whole"),
)
SINCE_LOOSENINGS = (
    ("prices by name left to the difference", lambda t: t.replace("*pric*|*payment*|*billing*|*invoice*|*checkout*|*quote*|*till*|*money*|*refund*|*milestone*) why=", "*nothing-at-all*) why=", 1)),
    ("the marked spans never asked", lambda t: t.replace('[ -n "$why" ] || python3 -I "$GITHUB_WORKSPACE/product-reads/reads.py" marked', 'true || python3 -I "$GITHUB_WORKSPACE/product-reads/reads.py" marked', 1)),
    ("main brought in let through", lambda t: t.replace('[ "$(g merge-base "origin/$MAIN" "$old")" = "$(g merge-base "origin/$MAIN" "$SHA")" ] ||', "true ||", 1)),
    ("a rewritten history let through", lambda t: t.replace('g merge-base --is-ancestor "$old" "$SHA" ||', "true ||", 1)),
    ("any verdict taken", lambda t: t.replace('and (.conclusion == "success" or .conclusion == "failure"))', ")", 1)),
    ("another app's verdict taken", lambda t: t.replace("select(.app.id == $app and", "select(", 1)),
    ("a long list read as whole", lambda t: t.replace('&& [ "$(jq \'length\' "$t/commits.json")" -lt 100 ]', "", 1)),
    ("an incomplete read taken as a read", lambda t: t.replace("if grep -qi '^incomplete read: ' \"$t/was.md\"; then", "if false; then", 1)),
    ("another role's read taken", lambda t: t.replace('|| why="the earlier read was not by $role"', "|| true", 1)),
    ("the newest verdict taken over a failure", lambda t: t.replace('sort_by(.conclusion == "failure", .completed_at)', "sort_by(.completed_at)", 1)),
    ("any spend line taken, not the last", lambda t: t.replace("grep '^Spend: ' \"$t/was.md\" | tail -n 1 | grep -q", "grep -q", 1)),
)


SINCE_MARK = re.compile(r'^[^\n#]*spend="\$spend; read only what changed since .*$', re.M)


def _since_marked(text):
    """What is wrong with the delta read's mark on its spend line, run on a read of each kind: [] when
    a delta read's spend line ends with the commit it read since and a whole read's carries nothing."""
    lines = SINCE_MARK.findall(text)
    if len(lines) != 1:
        return ["the spend line's delta mark is not there once (%d found)" % len(lines)]
    wrong = []
    for what, since, want in (("a delta read", "earlier read: %s\n\nthe earlier words\n" % ("e" * 40),
                               "X; read only what changed since %s" % ("e" * 40)),
                              ("a whole read", None, "X")):
        with tempfile.TemporaryDirectory() as t:
            if since is not None:
                with open(os.path.join(t, "since.txt"), "w", encoding="utf-8") as f:
                    f.write(since)
            try:
                p = subprocess.run(["bash", "-c", 'set -euo pipefail\nspend=X\n%s\nprintf "%%s" "$spend"\n'
                                    % lines[0].strip()], env=dict(os.environ, t=t), capture_output=True,
                                   text=True, timeout=30)
            except (OSError, subprocess.SubprocessError) as exc:
                wrong.append("%s: the mark could not be run (%s)" % (what, exc))
                continue
            if p.returncode != 0 or p.stdout != want:
                wrong.append("%s: the spend line reads %r, where it must read %r" % (what, p.stdout, want))
    return wrong


# The mark is outside the gather block, so these are judged by _since_marked as well.
SINCE_MARK_LOOSENINGS = (
    ("a delta read's verdict left unmarked", lambda t: SINCE_MARK.sub("", t, 1)),
    ("a whole read marked as a delta", lambda t: t.replace('[ ! -s "$t/since.txt" ] || spend="$spend; read only',
                                                         'spend="$spend; read only', 1)),
)


def _since_wrong(blk):
    """What the re-read block gets wrong on SINCE_CASES, one line each."""
    wrong = []
    for what, files, opts, want in SINCE_CASES:
        got = _since_case(blk, (what, files, opts))
        if isinstance(got, str):
            wrong.append("%s: the block %s" % (what, got))
            continue
        rng, said, _ = got
        if rng != want:
            wrong.append("%s: read %s, where it must read %s" % (what, rng, want))
        elif want == "delta" and (not said or "the earlier words" not in said):
            wrong.append("%s: the earlier read's words were not handed on" % what)
        elif want == "whole" and said is not None:
            wrong.append("%s: an earlier read handed on to a whole read" % what)
    return wrong


def _check_since(text=None, quiet=False):
    """The re-read block, run on every case and against every loosening."""
    say = (lambda *a: None) if quiet else print
    try:
        text = _read(PRODUCT_WORKFLOW) if text is None else text
    except OSError as e:
        say("  since: %s" % e)
        return 1
    block = since_block(text)
    if block is None:
        say("  since: cannot take the re-read block out of %s whole" % PRODUCT_WORKFLOW)
        return 1
    bad = 0
    for w in _since_wrong(block) + _since_marked(text):
        say("  since: %s" % w)
        bad += 1
    if not bad:
        changes = [(what, loosen(text)) for what, loosen in SINCE_LOOSENINGS + SINCE_MARK_LOOSENINGS]
        wrong = iter(fanned([functools.partial(_since_wrong, since_block(c) or "") for _, c in changes if c != text]))
        for what, loose in changes:
            if loose == text:
                say("  since: the loosening '%s' no longer applies to the real file" % what)
                bad += 1
            elif not next(wrong) and not _since_marked(loose):
                say("  since: with %s every case still passes — the guard for it is gone" % what)
                bad += 1
    if not bad:
        say("ok: a re-read is given only what changed in %d case(s) of %d, and the whole change in every other; "
            "%d loosening(s) refused; a delta read's verdict is marked and a whole read's is not" % (
                sum(1 for c in SINCE_CASES if c[3] == "delta"), len(SINCE_CASES),
                len(SINCE_LOOSENINGS) + len(SINCE_MARK_LOOSENINGS)))
    return bad


def _check_context_loosenings():
    try:
        source = _read(CONTEXT)
    except OSError as e:
        print("  context: %s" % e)
        return 1
    bad = 0
    for what, old, new in CONTEXT_LOOSENINGS:
        if source.count(old) != 1:
            print("  context: the loosening '%s' no longer applies — rewrite it against the file as it stands, "
                  "or it proves nothing" % what)
            bad += 1
            continue
        with tempfile.TemporaryDirectory() as d:
            copy = os.path.join(d, "context.py")
            with open(copy, "w", encoding="utf-8") as f:
                f.write(source.replace(old, new, 1))
            if not _check_context(copy, quiet=True):
                print("  context: with %s the pilot's tests still pass — the guard for it is gone" % what)
                bad += 1
    if not bad:
        print("ok: each of %d loosenings of %s was applied to a copy and refused" % (len(CONTEXT_LOOSENINGS), CONTEXT))
    return bad


READS = "product-reads/reads.py"


def _reads():
    """product-reads/reads.py, loaded: the one place the product read's rules are said."""
    spec = importlib.util.spec_from_file_location("reads", READS)
    reads = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reads)
    return reads


# The steps that decide whether a read is paid for, in the order they must run:
# the shape of what was typed, this repository's checkout, the README's list, the
# token, the head, the ready mark and the rest, and only then the check run that
# says "reading" and the fetch the reader is given. None may follow another it
# was meant to precede, or a read is paid for first and refused after.
PRODUCT_ORDER = ("- name: What was asked", "- uses: actions/checkout@v4",
                 "- name: A product this rulebook lists", "- name: Put on the badge",
                 "- name: The commit asked for is the head", "- name: Ready, checked, and not yet read",
                 "- name: Say it is reading", "- name: Gather what the reviewer reads",
                 "- name: Read it")
PRODUCT_ASKING = ("A product this rulebook lists", "The commit asked for is the head",
                  "Ready, checked, and not yet read")
# A refusal in those steps is the step failing. Any of these spellings turns it
# into a message and a green step, which is a read paid for after it was refused.
SWALLOWED = re.compile(r"\|\|\s*(?:true|:|echo|exit\s+0)\b|set\s+\+e|continue-on-error|if:\s*(?:always|failure)")


def _product_asks(reads):
    """The lines the run must say, each exactly once, as the rules module spells them."""
    check = "python3 -I product-reads/reads.py"
    return (
        '[[ "$REPO" =~ %s ]] || { echo "::error::the product must be named Adonis80/NAME"; exit 1; }'
        % reads.REPO.pattern,
        '[[ "$AGAIN" =~ ^(true|false)$ ]] || { echo "::error::again is true or false"; exit 1; }',
        '%s product "$REPO" README.md' % check,
        'api() { curl -fsS -H "Authorization: token $TOKEN" -H "Accept: application/vnd.github+json" '
        '"https://api.github.com/repos/$REPO/$1"; }',
        'api "commits/$SHA" > "$t/commit.json"',
        'api "commits/$parent" > "$t/parent.json"',
        '%s ready "$t/commit.json" "$t/parent.json" "$SHA"' % check,
        'api "commits/$SHA/check-runs?check_name=%s&filter=all&per_page=100" > "$t/checks.json"' % reads.QUICK,
        'api "commits/$SHA/check-runs?check_name=%s&filter=all&per_page=100" > "$t/verify.json"' % reads.VERIFY,
        '%s verify "$REPO" "$t/checks.json" "$t/verify.json" "$SHA"' % check,
        'api "commits/$SHA/check-runs?check_name=%s&app_id=$REVIEWER_APP_ID&filter=all&per_page=100" > '
        '"$t/read.json"' % reads.REVIEWER_CHECK,
        'if [ "$AGAIN" = "true" ]; then',
        '%s state "$t/read.json" "$SHA" "$REVIEWER_APP_ID" --again' % check,
        '%s state "$t/read.json" "$SHA" "$REVIEWER_APP_ID"' % check,
    )


# What the ready check and the shape check are handed, each in its own step.
PRODUCT_ENV = (("What was asked", "AGAIN: ${{ inputs.again }}"),
               ("Ready, checked, and not yet read", "AGAIN: ${{ inputs.again }}"),
               ("Ready, checked, and not yet read", "REVIEWER_APP_ID: ${{ secrets.REVIEWER_APP_ID }}"),
               ("Ready, checked, and not yet read", "TOKEN: ${{ steps.badge.outputs.token }}"))


def _check_product_wiring(review=None, product=None, readme=None, quiet=False):
    """review-product.yml, held to review.yml and to the rulebook's own map."""
    say = (lambda *a: None) if quiet else print
    try:
        review = _read(REVIEW_WORKFLOW) if review is None else review
        product = _read(PRODUCT_WORKFLOW) if product is None else product
        readme = _read("README.md") if readme is None else readme
    except OSError as e:
        say("  wiring: %s" % e)
        return 1
    bad = 0

    def fault(what):
        nonlocal bad
        say("  wiring: %s %s" % (PRODUCT_WORKFLOW, what))
        bad += 1

    # A dispatch is the ask, and only a writer can make one: GitHub refuses a
    # dispatch from anybody else, which is what keeps a stranger from spending
    # the allowance on a public repository. Any other trigger — a comment, a
    # push, a pull request — reaches the key from somewhere this reasoning
    # does not cover.
    if triggers(product) != ["workflow_dispatch"]:
        fault("triggers on %s; it must be workflow_dispatch and nothing else, which only a "
              "writer here can fire" % triggers(product))
    # The door, the same one review.yml stands behind.
    if not USES_ENVIRONMENT.search(product):
        fault("does not run in the `%s` environment, so the App's key is readable from any "
              "branch and a product's badge can be forged" % KEY_ENVIRONMENT)
    # One read of a pull request at a time, and a running read never cut off
    # (decision 0013): this one block and no other. A different group would
    # serialise other pull requests' reads behind this one, or none; a group that
    # cancels would cut a read off after it was paid for.
    if product.count(PRODUCT_CONCURRENCY) != 1 or len(re.findall(r'^\s*concurrency:', product, re.M)) != 1 \
            or len(re.findall(r'^\s*cancel-in-progress:', product, re.M)) != 1:
        fault("must hold one read of a pull request at a time and never cut one off: exactly the "
              "block `%s` and no other concurrency setting" % PRODUCT_CONCURRENCY.strip().replace("\n", " "))
    for flag, why in (('--tools ""', "every built-in tool would be back on"),
                      ("--restricted", "it would read the settings files it is shown"),
                      ("--strict-mcp-config", "it could pick up MCP servers from elsewhere"),
                      (READ_MODEL, "it would not read with the model the registry names for the role"),
                      (READ_EFFORT, "it would not read at the effort its change's class names")):
        if flag not in product:
            fault("no longer passes %s — %s" % (flag, why))
    # One version of the tool for both reviewers, installed where no secret is.
    pins = re.findall(TOOL_PIN, product)
    loose = re.findall(r"npm install[^\n]*@anthropic-ai/claude-code(?!@\d)", product)
    holds = re.compile(r"secrets\.|steps\.badge\.outputs\.token")
    above, _, rest = product.partition("\n    steps:\n")
    beside = [s for s in re.split(r"\n\s*- name: ", rest) if "npm install" in s and holds.search(s)]
    if len(pins) != 1 or loose or beside or holds.search(above):
        fault("must install the reviewer's tool once, pinned to an exact version, in a step that "
              "holds no secret, with no secret set above the steps")
    elif pins != re.findall(TOOL_PIN, review):
        fault("pins the reviewer's tool at %s and %s pins %s — one reviewer, one version"
              % (pins, REVIEW_WORKFLOW, re.findall(TOOL_PIN, review)))
    # The brief from the product's protected branch, the diff against its tip.
    if PRODUCT_BRIEF not in product:
        fault("no longer reads the brief from the product's protected branch (`%s`); read from "
              "the head, a pull request writes its own reviewer's instructions" % PRODUCT_BRIEF)
    if PRODUCT_DIFF not in product or ".base.sha" in product:
        fault("must read the diff against the product's protected branch (`%s`) and never "
              "fetch the pull request's base (#34)" % PRODUCT_DIFF)
    # The commit is given and checked, never inferred: signing the wrong work
    # is this route's one dangerous failure (decision 0004).
    for line in PRODUCT_HEAD:
        if line not in product:
            fault("no longer checks the commit asked for against the pull request's head "
                  "(`%s`), so it could sign work nobody asked it to read" % line)
    # Scoped to the product alone, from the first run — and what the token
    # reaches is asked of GitHub and refused on a mismatch, not read off the
    # request (#68's first read: the request alone was held, the check was not).
    if PRODUCT_SCOPE not in product:
        fault("must mint its token scoped to the product alone (`%s`); unscoped, a read of one "
              "product reaches every repository the App is installed on" % PRODUCT_SCOPE)
    for line in PRODUCT_REACH:
        if line not in product:
            fault("no longer asks GitHub what its token reaches and refuses a mismatch (`%s`)"
                  % line)
    # And what it was granted, checked rather than printed (#68's twelfth read).
    for line in PRODUCT_GRANT:
        if line not in product:
            fault("no longer checks what its token was granted against exactly what it asked "
                  "for, revoking it on a mismatch (`%s`)" % line)
    # A dispatch's inputs are typed, so they reach a script as variables only.
    for n, line in enumerate(product.splitlines(), 1):
        if "${{ inputs." in line and not line.startswith("run-name: ") \
                and line != PRODUCT_GROUP and not PASTED_INPUT.match(line):
            fault("line %d pastes an input into the workflow rather than passing it as a "
                  "variable — a typed value pasted into a script can run" % n)
    # This log is public and the product is not.
    if XTRACE.search(product):
        fault("traces its shell, which prints what it runs — the product's words included — "
              "into a public log")
    # The lines the two reviewers must say identically.
    if _standing(review) is None or _standing(product) != _standing(review):
        fault("does not give the reviewer %s's standing instruction, line for line"
              % REVIEW_WORKFLOW)
    if _jwt(review) is None or _jwt(product) != _jwt(review):
        fault("does not sign the App's JWT exactly as %s does, line for line" % REVIEW_WORKFLOW)
    if not SCHEMA.findall(product) or SCHEMA.findall(product) != SCHEMA.findall(review):
        fault("does not ask for the verdict in %s's shape" % REVIEW_WORKFLOW)
    # Every flag of the call and the job's time limit, not only the five above
    # (#68's tenth read): a flag dropped from one file is the drift this check
    # exists to refuse, whichever flag it is.
    if _call(review) is None or _call(product) != _call(review):
        fault("does not call the reviewer with %s's flags, flag for flag: %s against %s"
              % (REVIEW_WORKFLOW, _call(product), _call(review)))
    lost = read_faults(product)
    if lost:
        fault("must stop its read in time to sign that it did not read, and say why; it has "
              "lost %s" % "; ".join(lost))
    lost = class_faults(product, PRODUCT_WORKFLOW)
    if lost:
        fault("must read a change at the effort its class names; it has lost %s"
              % "; ".join(lost))
    lost = pick_faults(product)
    if lost:
        fault("must carry the slice's own pages by rule and name what it leaves out; it has lost %s"
              % "; ".join(lost))
    lost = brick_faults(product)
    if lost:
        fault("must carry the slice's brick by rule and name what it leaves out; it has lost %s"
              % "; ".join(lost))
    lost = link_faults(product)
    if lost:
        fault("must carry the source a change imports, one hop, and print nothing of it; it has "
              "lost %s" % "; ".join(lost))
    if _why(review) is None or _why(product) != _why(review):
        fault("does not name why a read did not happen as %s does, line for line"
              % REVIEW_WORKFLOW)
    if READ_LIMIT.findall(product) != READ_LIMIT.findall(review):
        fault("stops its read at %s minutes and %s at %s — one reviewer, one read limit"
              % (READ_LIMIT.findall(product), REVIEW_WORKFLOW, READ_LIMIT.findall(review)))
    if not TIMEOUT.findall(product) or TIMEOUT.findall(product) != TIMEOUT.findall(review):
        fault("gives its job %s minutes and %s gives %s — one reviewer, one time limit"
              % (TIMEOUT.findall(product), REVIEW_WORKFLOW, TIMEOUT.findall(review)))
    # And the size past which a diff is not read at all (#68's fourth read):
    # the two would otherwise give up on a large change at different sizes.
    if not CEILING.findall(product) or CEILING.findall(product) != CEILING.findall(review):
        fault("gives up on a diff at %s bytes and %s at %s — one reviewer, one ceiling"
              % (CEILING.findall(product), REVIEW_WORKFLOW, CEILING.findall(review)))
    # The verdict's shape, which the product's gate reads exactly as this
    # repository's reads its own.
    # Where the run is opened and where it is read back: renamed in either,
    # the product's gate never sees it, or the job signs what it cannot confirm.
    for line in PRODUCT_NAMES:
        if line not in product:
            fault("does not name its check run `%s` where it %s (`%s`), the only name a gate reads"
                  % (REVIEWER_CHECK, "opens it" if line == PRODUCT_NAMES[0] else "reads it back",
                     line))
    written = sorted(set(re.findall(r'^\s*conclusion=([a-z_]+)\s*$', product, re.M)
                         + re.findall(r'conclusion:\s*"([a-z_]+)"', product)))
    fake_head = "090e429a31cd5f0b2e4d7a1c9b8e6f4d2a1c3b5e"
    got = dict((c, check_run_verdict(
        {"app": {"id": REVIEWER_APP_ID}, "name": REVIEWER_CHECK, "head_sha": fake_head,
         "status": "completed", "conclusion": c}, fake_head)) for c in written)
    if got != {"success": CLEAN, "failure": FINDINGS, "neutral": None}:
        fault("writes the conclusions %s; it must write exactly one clean (success), one "
              "findings (failure) and one that is no verdict at all (neutral)" % written)
    # Opened before the read and closed with the verdict, so the product's
    # gate is woken by the one `completed` event the verdict makes.
    if 'status:"in_progress"' not in product or 'status:"completed"' not in product:
        fault("must open its check run in progress and close it completed; a product's gate "
              "wakes on the completion, and a run created already finished may never say so")
    # And whatever happened, nothing left open (#68's seventh read): the step
    # that closes an abandoned run and revokes the token, held line for line.
    span = _step_span(product, PRODUCT_CLEANUP)
    held = [l.strip() for l in product[span[0]:span[1]].splitlines()] if span else []
    ran = [l for l in held if l and not l.startswith("#")]
    lost = ["`%s`" % l for l in PRODUCT_CLEANUP_LINES if l not in held]
    if ran[-1:] != [PRODUCT_CLEANUP_LAST]:
        lost.append("`%s` as its last line" % PRODUCT_CLEANUP_LAST)
    if lost:
        fault("must end in a `%s` step that runs always, closes a check run it opened and never "
              "signed as neutral, goes red when that close does not take, and revokes the token; "
              "it has lost %s" % (PRODUCT_CLEANUP, "; ".join(lost)))
    # WHICH PRODUCT, ASKED OF THE README AND NEVER OF A LIST KEPT HERE (decision
    # 0013). The form takes any text, and the run asks product-reads/reads.py
    # whether the README on main lists it, before the badge is put on. A list in
    # this file again would be a second list to drift, and a new product would
    # need an edit here, which is the step this removes. The README's list is
    # held readable here too: one that cannot be read stops every read.
    reads = _reads()
    if re.search(r"^\s+options:\s*$", product, re.M) or re.search(r"\btype:\s*choice\b", product):
        fault("offers its products from a list kept in this file; the README's map is the one "
              "list and the run asks it, so a new product is a line there and no edit here")
    try:
        reads.products(readme)
    except reads.Refused as why:
        fault("cannot read the README's list of products (%s), so it would stop every read" % why)
    if reads.REVIEWER_CHECK != REVIEWER_CHECK:
        fault("asks for the reviewer's check run as `%s` and the gate reads `%s`"
              % (reads.REVIEWER_CHECK, REVIEWER_CHECK))
    lines = [l.strip() for l in product.splitlines()]
    for line in _product_asks(reads):
        if lines.count(line) != 1:
            fault("must say `%s` exactly once, which a read is refused without (decision 0013)" % line)
    # D (21 October 2026): a ready-marked draft is read like any other, so the reviewer
    # never asks whether the pull request is a draft.
    span = _step_span(product, "The commit asked for is the head")
    if not span or ".draft" in product[span[0]:span[1]]:
        fault("asks whether the pull request is a draft: a ready mark on a draft is read like any other (D)")
    for name, line in PRODUCT_ENV:
        span = _step_span(product, name)
        if not span or line not in [l.strip() for l in product[span[0]:span[1]].splitlines()]:
            fault("must hand its `%s` step `%s`" % (name, line))
    # The order is the guard: a read paid for before it is refused is not refused.
    at = [product.find(step) for step in PRODUCT_ORDER]
    if -1 in at or at != sorted(at) or product.count("uses: actions/checkout") != 1:
        fault("must run %s in that order, with this repository checked out once, before the "
              "reviewer reads anything" % ", ".join(s.split(": ", 1)[-1] for s in PRODUCT_ORDER))
    if not re.search(r"uses: actions/checkout@v4\n\s+with:\n\s+persist-credentials: false", product):
        fault("must check this repository out without leaving a credential in it")
    for name in PRODUCT_ASKING:
        span = _step_span(product, name)
        if not span:
            fault("has no `%s` step" % name)
        elif SWALLOWED.search(product[span[0]:span[1]]):
            fault("lets the `%s` step go green after a refusal (`||` into a message, `set +e`, "
                  "continue-on-error): a read would be paid for after it was refused" % name)
    # `again` is off unless a builder who has looked turns it on.
    again = re.search(r"^      again:\n((?:        .*\n)+)", product, re.M)
    if not again or "        type: boolean\n" not in again.group(1) \
            or "        default: false\n" not in again.group(1):
        fault("must offer `again` as a boolean that is false unless set; true by default would "
              "re-ask every read that did not finish, by itself")
    if not bad:
        say("ok: the product reviewer answers only a writer's dispatch, behind the `%s` door, "
            "with a token scoped to the one product, and only after the README lists the product "
            "and the commit is the ready mark, passed its own check and was not read; it reads the "
            "exact head against the product's protected branch, gives the reviewer %s's model, "
            "effort, tool, flags and instruction line for line, and leaves nothing open whatever happens"
            % (KEY_ENVIRONMENT, REVIEW_WORKFLOW))
    return bad


# Each loosening of review-product.yml that the check above must refuse. A
# guard only ever run against files that already agree proves nothing about
# the day they do not (#66's fourth read, on its own line-for-line check).
PRODUCT_LOOSENINGS = (
    ("a push trigger", lambda t: t.replace("on:\n  workflow_dispatch:", "on:\n  push:\n  workflow_dispatch:", 1)),
    ("the door removed", lambda t: t.replace("    environment: reviewer\n", "", 1)),
    ("a concurrency block", lambda t: t.replace("\njobs:\n", "\nconcurrency:\n  group: review\njobs:\n", 1)),
    ("the tools back on", lambda t: t.replace('--tools "" \\\n', "", 1)),
    ("settings files read", lambda t: t.replace("--restricted \\\n", "", 1)),
    ("MCP servers from elsewhere", lambda t: t.replace("--strict-mcp-config \\\n", "", 1)),
    ("a model named in the call", lambda t: t.replace(READ_MODEL, "--model a-model-named-here", 1)),
    ("the tool unpinned", lambda t: t.replace("claude-code@2.1.285", "claude-code", 1)),
    ("a different version", lambda t: re.sub(r"claude-code@(\d+)\.(\d+)\.(\d+)", "claude-code@9.9.9", t, 1)),
    ("the brief from the head", lambda t: t.replace('g show "origin/$MAIN:AGENTS.md"', 'g show "$SHA:AGENTS.md"', 1)),
    ("the diff against the base", lambda t: t.replace(PRODUCT_DIFF, 'g diff "$BASE...$SHA" > "$t/diff.txt"  # .base.sha', 1)),
    ("the head never checked", lambda t: t.replace(PRODUCT_HEAD[0], "true", 1)),
    ("the fetched head never checked", lambda t: t.replace(PRODUCT_HEAD[1], "true", 1)),
    ("the token's reach never asked", lambda t: t.replace(PRODUCT_REACH[0], '"https://api.github.com/user/repos"', 1)),
    ("the install beside a secret", lambda t: t.replace("        run: npm install -g @anthropic-ai/claude-code@", "        env:\n          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_CONSOLE_API_KEY }}\n        run: npm install -g @anthropic-ai/claude-code@", 1)),
    ("a secret above the steps", lambda t: t.replace("    environment: reviewer\n", "    environment: reviewer\n    env:\n      KEY: ${{ secrets.REVIEWER_APP_KEY }}\n", 1)),
    ("a second, unpinned install", lambda t: t.replace("run: npm install -g @anthropic-ai/claude-code@2.1.285", "run: npm install -g @anthropic-ai/claude-code@2.1.285 && npm install -g @anthropic-ai/claude-code", 1)),
    ("a cancel-in-progress setting alone", lambda t: t.replace("    timeout-minutes: 55\n", "    timeout-minutes: 55\n    cancel-in-progress: true\n", 1)),
    ("the base fetched beside the right diff", lambda t: t.replace(PRODUCT_DIFF, PRODUCT_DIFF + "  # .base.sha", 1)),
    ("a different size ceiling", lambda t: t.replace('"$bytes" -gt 600000', '"$bytes" -gt 900000', 1)),
    ("the token unscoped", lambda t: t.replace(PRODUCT_SCOPE, "{}", 1)),
    ("an input pasted", lambda t: t.replace('echo "asked: $REPO', 'echo "asked: ${{ inputs.repo }}', 1)),
    ("the shell traced", lambda t: t.replace("set -euo pipefail\n", "set -euxo pipefail\n", 1)),
    ("the instruction altered", lambda t: t.replace("Read COLD:", "Read kindly:", 1)),
    ("the JWT's lifetime altered", lambda t: t.replace("$((now + 540))", "$((now + 3600))", 1)),
    ("the verdict's shape altered", lambda t: t.replace('"enum":["blocking","advisory","needs-context"]', '"enum":["advisory"]', 1)),
    ("a conclusion GitHub writes", lambda t: t.replace("conclusion=neutral", "conclusion=skipped", 1)),
    ("the run created finished", lambda t: t.replace('status:"in_progress"', 'status:"completed"', 1)),
    ("the token's reach taken on trust", lambda t: t.replace('if [ "$reach" != "$REPO" ]; then', "if false; then", 1)),
    ("the check run renamed where it opens", lambda t: t.replace('--arg name "juku-reviewer"', '--arg name "juku-review"', 1)),
    ("the check run renamed where it is read back", lambda t: t.replace('"$REVIEWER_APP_ID" "juku-reviewer"', '"$REVIEWER_APP_ID" "juku-review"', 1)),
    # The clean-up (#68's seventh read), each change made inside its own step.
    ("the clean-up removed", lambda t: _without_step(t, PRODUCT_CLEANUP)),
    ("the clean-up only when all went well", lambda t: _in_step(t, PRODUCT_CLEANUP, "if: always()", "if: success()")),
    ("the clean-up handed no token", lambda t: _in_step(t, PRODUCT_CLEANUP, "TOKEN: ${{ steps.badge.outputs.token }}", 'TOKEN: ""')),
    ("the opened run forgotten", lambda t: _in_step(t, PRODUCT_CLEANUP, "RUN: ${{ steps.open.outputs.id }}", 'RUN: ""')),
    ("the signing taken as done", lambda t: _in_step(t, PRODUCT_CLEANUP, "SIGNED: ${{ steps.sign.outcome }}", "SIGNED: success")),
    ("the clean-up skipped every time", lambda t: _in_step(t, PRODUCT_CLEANUP, 'if [ -z "${TOKEN:-}" ]; then', "if true; then")),
    ("an abandoned run never closed", lambda t: _in_step(t, PRODUCT_CLEANUP, '[ -n "${RUN:-}" ] && [ "$SIGNED" != "success" ]', "false")),
    ("an abandoned run closed as clean", lambda t: _in_step(t, PRODUCT_CLEANUP, 'conclusion:"neutral"', 'conclusion:"success"')),
    ("a close taken on trust", lambda t: _in_step(t, PRODUCT_CLEANUP, 'if [ "$code" = "200" ]; then', 'if [ "$code" = "200" ] || true; then')),
    ("a close that did not take left green", lambda t: _in_step(t, PRODUCT_CLEANUP, "left_open=yes", "left_open=no")),
    ("the token read rather than revoked", lambda t: _in_step(t, PRODUCT_CLEANUP, "-X DELETE -H", "-X GET -H")),
    ("the revocation sent elsewhere", lambda t: _in_step(t, PRODUCT_CLEANUP, '/installation/token")', '/rate_limit")')),
    ("the clean-up's red switched off", lambda t: _in_step(t, PRODUCT_CLEANUP, PRODUCT_CLEANUP_LAST, PRODUCT_CLEANUP_LAST + " || true")),
    # Every flag of the call, and the time limit (#68's tenth read).
    ("a flag dropped from the call", lambda t: t.replace("            --no-session-persistence \\\n", "", 1)),
    ("a flag added to the call", lambda t: t.replace("            --output-format json \\\n", "            --output-format json \\\n            --verbose \\\n", 1)),
    ("a flag's value changed", lambda t: t.replace("--permission-prompts none", "--permission-prompts ask", 1)),
    ("a different time limit", lambda t: t.replace("    timeout-minutes: 55\n", "    timeout-minutes: 90\n", 1)),
    ("a different read limit", lambda t: t.replace("          limit=50\n", "          limit=20\n", 1)),
    ("a reason worded otherwise", lambda t: _in_step(t, "Read it", "the reviewer was rate-limited or overloaded", "the reviewer was busy")),
    # What the token was granted (#68's twelfth read).
    ("the grant printed, not checked", lambda t: t.replace(PRODUCT_GRANT[2], "if false; then", 1)),
    ("a wider grant wanted", lambda t: t.replace(PRODUCT_GRANT[0], PRODUCT_GRANT[0].replace('"contents":"read"', '"contents":"read","issues":"write"'), 1)),
    ("the grant taken on trust", lambda t: t.replace(PRODUCT_GRANT[1], "granted=$want", 1)),
    ("another secret written as the key", lambda t: t.replace('"$APP_KEY" > "$key"', '"$APP_ID" > "$key"', 1)),
    # Which product, asked of the README and never of a list kept here (decision 0013).
    ("a list of products back in the form", lambda t: t.replace("        type: string\n      pr:", "        type: choice\n        options:\n          - Adonis80/Hemz-OS\n      pr:", 1)),
    ("the README never asked", lambda t: t.replace("product-reads/reads.py product", "true", 1)),
    ("the README asked of another file", lambda t: t.replace('product "$REPO" README.md', 'product "$REPO" HOW-WE-BUILD.md', 1)),
    ("the README asked after the token is minted", lambda t: _moved_step(t, "A product this rulebook lists", "Ready, checked, and not yet read")),
    ("the shape of the product never checked", lambda t: re.sub(r'^( +)\[\[ "\$REPO" =~ [^\n]*\n', r'\1true\n', t, count=1, flags=re.M)),
    ("the checkout after the token", lambda t: t.replace("      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n\n", "", 1).replace("      - name: Gather what the reviewer reads\n", "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n\n      - name: Gather what the reviewer reads\n", 1)),
    ("a credential left in the checkout", lambda t: t.replace("persist-credentials: false", "persist-credentials: true", 1)),
    # The commit itself: the ready mark, its own check, not yet read (a draft is read like any
    # other since D, 21 October 2026: the mark says ready).
    ("a draft refused again", lambda t: t.replace('          rm -f "$pr"\n', '          [ "$(jq -r .draft "$pr")" = false ] || exit 1\n          rm -f "$pr"\n', 1)),
    ("the ready mark never checked", lambda t: t.replace("product-reads/reads.py ready", "true", 1)),
    ("the product's own check never checked", lambda t: t.replace("product-reads/reads.py verify", "true", 1)),
    ("every product read at the mark, whatever its gate", lambda t: t.replace('verify "$REPO" "$t/checks.json"', 'verify Adonis80/Hemz-OS "$t/checks.json"', 1)),
    ("its own check asked for by another name", lambda t: t.replace("check_name=verify", "check_name=check", 1)),
    ("whether it was read never asked", lambda t: t.replace("product-reads/reads.py state", "true", 2)),
    ("any App's read counted", lambda t: t.replace("&app_id=$REVIEWER_APP_ID", "", 1)),
    ("a read that did not finish re-asked by default", lambda t: t.replace("        default: false\n", "        default: true\n", 1)),
    ("a read that did not finish always re-asked", lambda t: t.replace('state "$t/read.json" "$SHA" "$REVIEWER_APP_ID"\n', 'state "$t/read.json" "$SHA" "$REVIEWER_APP_ID" --again\n', 1)),
    ("an error answer taken for an answer", lambda t: t.replace("curl -fsS", "curl -sS", 1)),
    ("a refusal turned into a message", lambda t: t.replace('"$t/parent.json" "$SHA"\n', '"$t/parent.json" "$SHA" || true\n', 1)),
    ("the ready check allowed to fail", lambda t: _in_step(t, "Ready, checked, and not yet read", "        env:\n", "        continue-on-error: true\n        env:\n")),
    ("the ready check after the run is opened", lambda t: _moved_step(t, "Ready, checked, and not yet read", "Gather what the reviewer reads")),
    ("the head checked after the ready mark", lambda t: _moved_step(t, "The commit asked for is the head", "Say it is reading")),
    # One read of a pull request at a time, never cut off.
    ("a different group", lambda t: t.replace("  group: review-product-", "  group: review-", 1)),
    ("a read cut off", lambda t: t.replace("  cancel-in-progress: false\n", "  cancel-in-progress: true\n", 1)),
    ("no group at all", lambda t: t.replace(PRODUCT_CONCURRENCY, "", 1)),
)



# THE BUILD BOARD'S BUILD (decision 0007 §6, #113; #222). It is not a reviewer
# and, since #222, wears no App: it deploys the Roadmap's frame, its PIN gate and
# board/build.py as the function that reads every source when the page is
# opened, and reads nothing itself. It stands behind the same door for the
# deploy key and the function's two read keys, which it carries to the project,
# so it is held for that — its triggers (main's own push of the Roadmap's code, or
# a dispatch: never a pull request, a verdict or a clock), the door, read and
# nothing else, no App key, nothing of a pull request checked out — and the
# function's own reads are held in board/build.py's text below.
BOARD_WORKFLOW = ".github/workflows/build-board.yml"
BOARD_TRIGGERS = ["push", "workflow_dispatch"]
BOARD_PUSH = ("  push:\n    branches: [main]\n    paths:\n      - board/**\n"
              "      - .github/workflows/build-board.yml\n")
BOARD_KEY = """jq -n --arg k "$k" '{key: $k, value: $ENV[$k], type: "sensitive", target: ["production", "preview"]}'"""
BOARD_HOLDS = (
    (BOARD_PUSH, "a push waking it only on main, and only when the Roadmap's own code changed (#222)"),
    ("    if: github.ref == 'refs/heads/main'\n", "the job run from main alone"),
    ("cancel-in-progress: false", "no deploy cut off between going live and its smoke test"),
    # What the fake host below cannot tell apart, because it answers each alike.
    ("for p in / /index.html /api/build; do", "a stranger asked at the root, the old page's name and the function's own"),
    # #117's second read, 5 and 7.
    ("persist-credentials: false", "no token left in the checkout"),
    ("        default: preview\n", "a dispatch that is a preview unless production is chosen"),
    ("      NEXT: next.roadmap.juku.pro\n", "the one fixed name every preview lands at"),
    # #117's fourth read, 4c: the fake sets TARGET itself, so the line that
    # sets it is held here.
    ("TARGET: ${{ github.event_name != 'workflow_dispatch' && 'production' || inputs.target }}",
     "a dispatch's own target, never production by default"),
    # The frame and its fingerprint, laid out in a step the fake host does not run.
    ('cp board/build.py "$site/api/build.py"', "the Roadmap's build deployed as its function"),
    ('h=$(cat board/build.py board/middleware.js board/robots.txt board/vercel.json | sha256sum',
     "the fingerprint taken over the build and the gate's three files"),
    ("BOARD_HASH: ${{ steps.frame.outputs.board_hash }}", "the deploy given the frame's fingerprint"),
    # The function's keys: from a file, stored sensitive, the read key's absence deploying nothing.
    (BOARD_KEY, "each key sent from a file, stored where the host never gives it back"),
    ("ROADMAP_READ_TOKEN: ${{ secrets.ROADMAP_READ_TOKEN }}", "the function's read key, from the door's environment"),
)
# Read, and nothing else, for the whole workflow; one group, on the job (#117's second read, 5).
BOARD_PERMISSIONS = re.compile(r"^permissions:\n((?:  .*\n)+)", re.M)
BOARD_JOB_CONCURRENCY = "    concurrency:\n      group: build-board\n      cancel-in-progress: false\n"
# The smoke's two markers, held on both sides: the PIN screen's words in the gate,
# and the attribute only the Roadmap's page carries.
BOARD_MARKS = (("board/middleware.js", "Directors only"), ("board/build.py", "<body data-board>"))
BOARD_NEVER = (
    ("upload-artifact", "an artifact, which a public repository publishes"),
    # #222: the Roadmap reads nothing here, and wears no App, so its run can sign nothing.
    ("secrets.REVIEWER_APP", "the reviewer App's keys, which sign the gate's verdicts"),
    ("api.github.com", "GitHub's API: the function reads, never this run"),
    ("openrouter.ai", "OpenRouter: the function reads the spend, never this run"),
    ("python3 board/build.py", "the Roadmap rendered here: the function renders it when it is opened"),
    # #117's fourth read, 4b.
    ("GITHUB_STEP_SUMMARY", "a run's summary, which a public repository publishes"),
    # The spend card's key is a management key (his, 1 October 2026): one read, never a key made.
    ("github.event.pull_request.head.sha", "the pull request's own code"),
    ("github.event.pull_request.head.ref", "the pull request's own branch"),
    ("github.head_ref", "the pull request's own branch"),
    ("merge_commit_sha", "the pull request merged into main"),
    ("refs/pull/", "a pull request's ref"),
    ("git fetch", "anything fetched beside main's own checkout"),
)
BOARD_CHECKOUT_REF = re.compile(r"^\s*ref:", re.M)
# THE FUNCTION'S READS (#222), held in board/build.py's text: GETs alone, one Request, to
# GitHub and OpenRouter's daily activity alone; the reviewer's own check runs, on the head;
# a fork's pull request left off. Its selftest runs them against a fake of both hosts.
BUILD_HOLDS = (
    ('GITHUB = "https://api.github.com"', "GitHub's API the one GitHub host it asks"),
    ('SPEND_URL = "https://openrouter.ai/api/v1/activity"', "the spend card's key used for its one read, OpenRouter's daily activity"),
    ("_OPEN.open(urllib.request.Request(url, headers=head), timeout=READ_SECONDS)",
     "every request a GET with a time limit, and nothing sent but its headers"),
    ("_OPEN = urllib.request.build_opener(_Stay)", "no redirect followed, so no key is carried to another host"),
    ("class _Stay(urllib.request.HTTPRedirectHandler):", "the redirect handler replaced, not one added beside the default"),
    ("    def redirect_request(self, *args, **kwargs):\n        return None\n", "a redirect refused"),
    ("REVIEWER_APP_ID = %d " % REVIEWER_APP_ID, "the reviewer's own App"),
    ('REVIEWER_CHECK = "%s"' % REVIEWER_CHECK, "the reviewer's check run by name"),
    ('r.get("name") == REVIEWER_CHECK and r.get("head_sha") == sha', "each check run held to the reviewer's name and head"),
    ('(r.get("app") or {}).get("id") == REVIEWER_APP_ID', "each check run held to the reviewer's App"),
    ('.get("full_name") == RULEBOOK_REPO', "a fork's pull request left off the Roadmap"),
    ('RULEBOOK_REPO = "Adonis80/how-we-build"', "this repository's own pull requests"),
    ('token = env.get("ROADMAP_READ_TOKEN")', "GitHub read with the Roadmap's read key"),
    ('read_spend, get, env.get("OPENROUTER_KEY")', "OpenRouter read with its own key"),
)
BUILD_NEVER = ("method=", "data=", "/keys")
MAP_PRODUCT = re.compile(r"`https://github\.com/(Adonis80/[A-Za-z0-9._-]+)`")


# THE DEPLOY, RUN AGAINST A FAKE HOST (#117's second read, 4). Reading the
# rollback for its spelling held it no better than reading the wake did: two
# reads in a row found a path it did not cover. So the step's own shell is
# lifted out of the file and run, path by path, against a `curl` that answers
# as the host and the domain would from a state file, with `sleep` and `date`
# on a clock of its own, so a wait costs no time here and a deadline is still
# a deadline. The job's timeout is enforced by the fake too: a step that would
# have been cut off by it, a request with no time limit, or a call the fake does
# not know comes out as a fault, never as a pass. What the host really answers
# is unproved until the first run (the shapes here are library/deploy.md's).
BOARD_DEPLOY = "Deploy, smoke, and roll back on red"
BOARD_FAKE_CURL = r"""#!/usr/bin/env bash
# Stands in for curl: the host's API and the two addresses a stranger asks.
S="$FAKE"
refuse() { printf '%s\n' "the fake host refuses: $1" >> "$S/refused"; exit 97; }
case " $* " in *" --max-time "*) ;; *) refuse "a request with no time limit: curl $*" ;; esac
now=$(( $(cat "$S/clock") + 1 ))
echo "$now" > "$S/clock"
[ "$now" -le "$JOB_END" ] || refuse "the job's timeout would have cut this off"
method=GET url="" out="" fmt="" data="" auth=no
while [ $# -gt 0 ]; do
  case "$1" in
    -X) method=$2; shift ;;
    -o) out=$2; shift ;;
    -w) fmt=$2; shift ;;
    -d) data=$2; shift ;;
    -H) case "$2" in Authorization:*) auth=yes ;; esac; shift ;;
    --max-time) shift ;;
    https://*) url=$1 ;;
  esac
  shift
done
echo "$method $url" >> "$S/calls"
reply() {
  local f
  if [ -n "$out" ]; then printf '%s' "$2" > "$out"; else printf '%s' "$2"; fi
  f=${fmt//'%{http_code}'/$1}
  [ -z "$fmt" ] || printf '%b' "${f//'%{redirect_url}'/${3:-}}"
  [ "$1" != 000 ] || exit 28
}
sso='https://vercel.com/sso-api?url=https%3A%2F%2Fjuku-build-board-x1.vercel.app%2F&nonce=n1'
pin='<html><body><p>Directors only</p></body></html>'
board='<html><body data-board><p>NOT-FOR-THE-LOG</p></body></html>'
serving=$(cat "$S/serving")
path=${url%%\?*}
case "$method $path" in
  "GET https://api.vercel.com/v13/deployments/$DOMAIN")
    [ "${FAKE_SERVING:-ok}" = ok ] || { reply 500 '{}'; exit 0; }
    # A slow copy, READY at once, takes the domain only past the smoke's deadline.
    if [ -f "$S/land" ] && [ "$now" -ge "$(cat "$S/land")" ]; then rm -f "$S/land"; serving=dpl_copy; echo dpl_copy > "$S/serving"; fi
    # A late copy builds while the domain is looked at, and takes it on the third look.
    if [ "$(cat "$S/copy")" = late ]; then
      looks=$(( $(cat "$S/looks" 2>/dev/null || echo 0) + 1 )); echo "$looks" > "$S/looks"
      if [ "$looks" -ge 3 ]; then
        echo READY > "$S/copy"
        [ "${FAKE_DOMAIN:-pin}" = never ] || { serving=dpl_copy; echo dpl_copy > "$S/serving"; }
      fi
    fi
    reply 200 "{\"id\":\"$serving\"}" ;;
  "POST https://api.vercel.com/v13/deployments")
    case "$data" in
      @*) grep -q '"target"' "${data#@}" && refuse "a deployment given a target, which the host would put on the domain by itself"
          { grep -q '"file": "board.sha"' "${data#@}" && grep -q "\"data\": \"$BOARD_HASH\"" "${data#@}"; } || refuse "a deployment that does not carry the Roadmap's fingerprint as board.sha"
          grep -q '"file": "api/build.py"' "${data#@}" || refuse "a deployment that does not carry the Roadmap's build as its function"
          grep -qx ROADMAP_READ_TOKEN "$S/keys" 2>/dev/null || refuse "a frame made before its read key was stored on the project"
          echo "$FAKE_NEW" > "$S/new"
          reply 200 '{"id":"dpl_new","readyState":"QUEUED"}' ;;
      # The host's CLI promotes a preview so: a production copy, which takes the domain once ready.
      *'"deploymentId":"dpl_new"'*'"target":"production"'*)
          echo "promote: a production copy of dpl_new" >> "$S/calls"
          [ "$TARGET" = production ] || refuse "a production copy made on a preview run"
          [ "$(cat "$S/new")" = READY ] || refuse "a copy of a deployment that is not READY"
          [ "${FAKE_PROMOTE:-ok}" = ok ] || { reply 400 '{"error":{"code":"bad_request"}}'; exit 0; }
          if [ "${FAKE_COPY:-READY}" = slow ]; then echo READY > "$S/copy"; echo $(( STARTED + 9 * 60 + 20 )) > "$S/land"
          else echo "${FAKE_COPY:-READY}" > "$S/copy"; fi
          [ "${FAKE_COPY:-READY}" != READY ] || [ "${FAKE_DOMAIN:-pin}" = never ] || echo dpl_copy > "$S/serving"
          reply 200 '{"id":"dpl_copy","readyState":"QUEUED"}' ;;
      *) refuse "a deployment with no files" ;;
    esac ;;
  # The function's keys, stored on the project from a file (#222).
  "POST https://api.vercel.com/v10/projects/$PROJECT/env")
    case "$url" in *"upsert=true"*) ;; *) refuse "a key stored without upsert, refused once it exists: $url" ;; esac
    case "$data" in @*) ;; *) refuse "a key sent on the command line" ;; esac
    grep -q '"type": "sensitive"' "${data#@}" || refuse "a key stored where the host would give it back"
    k=$(jq -r '.key' "${data#@}")
    [ "$(jq -r '.value' "${data#@}")" = "${!k:-}" ] || refuse "a key stored with another value"
    [ "${FAKE_KEY:-ok}" = ok ] || { reply 403 '{}'; exit 0; }
    echo "$k" >> "$S/keys"; reply 201 '{}' ;;
  "GET https://api.vercel.com/v13/deployments/dpl_new")
    reply 200 "{\"id\":\"dpl_new\",\"readyState\":\"$(cat "$S/new")\",\"url\":\"juku-build-board-x1.vercel.app\",\"createdAt\":$(( now * 1000 ))}" ;;
  "GET https://api.vercel.com/v13/deployments/dpl_copy")
    c=$(cat "$S/copy"); [ "$c" != late ] || c=BUILDING
    reply 200 "{\"id\":\"dpl_copy\",\"readyState\":\"$c\",\"createdAt\":$(( now * 1000 ))}" ;;
  "PATCH https://api.vercel.com/v12/deployments/dpl_copy/cancel")
    # late: the copy went READY and took the domain as it was cancelled.
    if [ "${FAKE_CANCEL:-ok}" = late ]; then echo READY > "$S/copy"; echo dpl_copy > "$S/serving"; reply 409 '{}'; exit 0; fi
    [ "${FAKE_CANCEL:-ok}" = ok ] || { reply 400 '{}'; exit 0; }
    echo CANCELED > "$S/copy"; reply 200 '{"readyState":"CANCELED"}' ;;
  "GET https://api.vercel.com/v13/deployments/dpl_before")
    # What the domain serves, made six hours and a minute before the job, and
    # the preview it was copied from, unless a case says it is no copy.
    meta=',"meta":{"originalDeploymentId":"dpl_beforeorig"}'; [ "${FAKE_ORIG:-yes}" = yes ] || meta=""
    reply 200 "{\"id\":\"dpl_before\",\"readyState\":\"READY\",\"createdAt\":$(( (STARTED - 21660) * 1000 ))$meta}" ;;
  "GET https://api.vercel.com/v6/deployments/dpl_before/files")
    # Its file tree, as the host lists it: each file's uid the SHA-1 of its bytes,
    # board.sha this board's fingerprint, another's, or none.
    sha() { printf '%s' "$1" | sha1sum | cut -d' ' -f1; }
    case "${FAKE_LIVE:-none}" in
      same|stale) fp=$(sha "$BOARD_HASH") ;;
      other) fp=$(sha "$(printf '%064d' 0)") ;;
      unread) reply 500 '{}'; exit 0 ;;
      *) fp="" ;;
    esac
    tree="{\"name\":\"index.html\",\"type\":\"file\",\"uid\":\"$(sha x)\"}"
    [ -z "$fp" ] || tree="$tree,{\"name\":\"board.sha\",\"type\":\"file\",\"uid\":\"$fp\"}"
    reply 200 "[{\"name\":\"src\",\"type\":\"directory\",\"children\":[$tree]}]" ;;
  "GET https://api.vercel.com/v6/deployments")
    # The project's previews, for the old-preview step, newest first: one in
    # flight, the fixed name's, what the rollback target was copied from, the
    # one just made (if any), two old, one still building and a production row
    # the filter let through; then a second page.
    case "$url" in *"&target=preview&"*)
      case "$url" in *"projectId=$PROJECT&target=preview&limit=100"*) ;;
        *) refuse "the previews asked for other than the Roadmap's project's, a page of 100: $url" ;; esac
      # Old: made two hours and more before the job began; new: ten minutes ago.
      old=$(( (STARTED - 7300) * 1000 )); new=$(( (now - 600) * 1000 ))
      row() { printf '{"uid":"%s","name":"juku-build-board","target":%s,"state":"%s","created":%s}' "$1" "$2" "$3" "$4"; }
      [ "${FAKE_TIDY_LATE:-no}" = no ] || echo $(( STARTED + 13 * 60 )) > "$S/clock"
      case "$url" in
        *"&until=1000"*)
          [ "${FAKE_TIDY_PAGE2:-ok}" = ok ] || { reply 000 ''; exit 0; }
          # The host's cursor may repeat the last row of the page before.
          reply 200 "{\"deployments\":[$(row dpl_err null ERROR "$old"),$(row dpl_old2 null READY "$old"),$(row dpl_blocked null BLOCKED "$old"),$(row dpl_queued null QUEUED "$old")],\"pagination\":{\"next\":null}}" ;;
        *)
          [ "${FAKE_TIDY_LIST:-ok}" = ok ] || { reply 403 '{"error":{"code":"forbidden"}}'; exit 0; }
          rows="$(row dpl_fresh null READY "$new"),$(row dpl_named null READY "$old"),$(row dpl_beforeorig null READY "$old")"
          [ "$(cat "$S/new")" = none ] || rows="$rows,$(row dpl_new null READY "$old")"
          # One of another project's, old and finished, which the host should not have listed.
          # The preview the rollback target was copied from, made two minutes before it, its source unnamed.
          rows="$rows,$(row dpl_source null READY $(( (STARTED - 21660 - 120) * 1000 )))"
          rows="$rows,{\"uid\":\"dpl_untimed\",\"name\":\"juku-build-board\",\"target\":null,\"state\":\"READY\"},{\"uid\":\"dpl_myst\",\"name\":\"myst\",\"target\":null,\"state\":\"READY\",\"created\":$old},$(row dpl_old1 null READY "$old"),$(row dpl_err '"preview"' ERROR "$old"),$(row dpl_building null BUILDING "$old"),$(row dpl_prodrow '"production"' READY "$old")"
          reply 200 "{\"deployments\":[$rows],\"pagination\":{\"next\":1000}}" ;;
      esac
      exit 0 ;;
    esac
    # The account's deployments, newest first, as the host lists them: FAKE_USED
    # made in the last day, and five older it returned beside them. Asked of the
    # last 24 hours on one page of 100, or refused.
    case "$url" in *"&limit=100"*) ;; *) refuse "the day counted on a page too short to reach the ceiling: $url" ;; esac
    since=$(printf '%s' "$url" | sed -n 's/.*[?&]since=\([0-9]*\).*/\1/p')
    { [ -n "$since" ] && [ $(( now - 86400 - since / 1000 )) -ge -5 ] && [ $(( now - 86400 - since / 1000 )) -le 5 ]; } \
      || refuse "a day counted over a window other than the last 24 hours: $url"
    [ "${FAKE_USED:-59}" != unread ] || { reply 500 '{}'; exit 0; }
    rows=""
    # One of the day's is another project's, unless a case says the Roadmap made them all.
    for i in $(seq 1 "${FAKE_USED:-59}"); do
      n=juku-build-board; [ "$i" != 1 ] || [ "${FAKE_OTHERS:-yes}" != yes ] || n=myst
      rows="$rows{\"id\":\"dpl_u$i\",\"name\":\"$n\",\"created\":$(( (now - i * 60) * 1000 ))},"
    done
    for i in 1 2 3 4 5; do rows="$rows{\"id\":\"dpl_o$i\",\"name\":\"myst\",\"created\":$(( (now - 90000 - i) * 1000 ))},"; done
    reply 200 "{\"deployments\":[${rows%,}],\"pagination\":{\"count\":$(( ${FAKE_USED:-59} + 5 ))}}" ;;
  "PATCH https://api.vercel.com/v12/deployments/dpl_new/cancel")
    [ "${FAKE_CANCEL:-ok}" = ok ] || { reply 400 '{}'; exit 0; }
    echo CANCELED > "$S/new"; reply 200 '{"readyState":"CANCELED"}' ;;
  "DELETE https://api.vercel.com/v13/deployments/dpl_new")
    echo DELETED > "$S/new"; reply 200 '{"state":"DELETED"}' ;;
  # As the host answered run 36997804844: a preview is not promoted, and
  # what the domain still serves is not promoted again.
  "POST https://api.vercel.com/v10/projects/$PROJECT/promote/dpl_new")
    reply 422 '{"error":{"code":"not_production"}}' ;;
  "POST https://api.vercel.com/v10/projects/$PROJECT/promote/dpl_before")
    [ "$serving" != dpl_before ] || { reply 409 '{}'; exit 0; }
    case "${FAKE_ROLLBACK:-ok}" in refused) reply 409 '{}'; exit 0 ;; ok) echo dpl_before > "$S/serving" ;; esac
    reply 201 '' ;;
  "POST https://api.vercel.com/v2/deployments/dpl_new/aliases")
    [ "$TARGET" = preview ] || refuse "the fixed preview name given to a production run"
    [ "$(cat "$S/new")" = READY ] || refuse "the fixed preview name given before the smoke"
    [ "${FAKE_ALIAS:-ok}" = ok ] || { reply 403 '{}'; exit 0; }
    # As run 39059448651 found it: a name the project does not hold is refused.
    if [ "${FAKE_PROJDOMAIN:-ok}" = missing ] && [ ! -f "$S/added" ]; then reply 400 '{}'; exit 0; fi
    echo yes > "$S/aliased"; reply 200 '{}' ;;
  # The fixed name on the project (his ruling, 26 October 2026): read, and added
  # when missing, on a preview run alone (FAKE_PROJDOMAIN=missing: not yet held).
  "GET https://api.vercel.com/v9/projects/$PROJECT/domains/$NEXT")
    [ "$TARGET" = preview ] || refuse "the project's names read on a production run"
    case "${FAKE_PROJDOMAIN:-ok}" in
      missing) if [ -f "$S/added" ]; then reply 200 "{\"name\":\"$NEXT\"}"; else reply 404 '{"error":{"code":"not_found"}}'; fi ;;
      unread) reply 500 '{}' ;;
      *) reply 200 "{\"name\":\"$NEXT\"}" ;;
    esac ;;
  "POST https://api.vercel.com/v10/projects/$PROJECT/domains")
    [ "$TARGET" = preview ] || refuse "a name added to the project on a production run"
    [ "$data" = "{\"name\":\"$NEXT\"}" ] || refuse "a name other than the fixed one added to the project: $data"
    [ "${FAKE_ADD:-ok}" = ok ] || { reply 403 '{"error":{"code":"forbidden"}}'; exit 0; }
    echo yes > "$S/added"; reply 200 "{\"name\":\"$NEXT\",\"verified\":true}" ;;
  # The preview waiting at the fixed name, given it back once the copy is live.
  "POST https://api.vercel.com/v2/deployments/dpl_named/aliases")
    [ "$TARGET" = production ] || refuse "a waiting preview given back on a preview run"
    [ "$serving" = dpl_copy ] || refuse "the fixed name given back before the copy was live"
    [ "$data" = "{\"alias\":\"$NEXT\"}" ] || refuse "a waiting preview given a name other than the fixed one: $data"
    [ "${FAKE_GIVEBACK:-ok}" = ok ] || { reply 403 '{}'; exit 0; }
    echo yes > "$S/given"; reply 200 '{}' ;;
  "GET https://$NEXT/"|"GET https://$NEXT/index.html"|"GET https://$NEXT/api/build")
    [ "$auth" = no ] || refuse "a stranger's request carrying a key"
    [ -f "$S/aliased" ] || refuse "the fixed preview name asked before it was given"
    [ "$(cat "$S/new")" = READY ] || { reply 404 'gone'; exit 0; }
    case "${FAKE_NEXT:-wall}" in board) reply 200 "$board" ;; *) reply 302 '' "$sso" ;; esac ;;
  "GET https://$DOMAIN/"|"GET https://$DOMAIN/index.html"|"GET https://$DOMAIN/api/build")
    [ "$auth" = no ] || refuse "a stranger's request carrying a key"
    # What it served before: the PIN screen, unless a case says it shows a stranger the Roadmap.
    if [ "$serving" != dpl_copy ]; then case "${FAKE_BEFORE:-pin}" in board) reply 200 "$board" ;; *) reply 200 "$pin" ;; esac; exit 0; fi
    case "${FAKE_DOMAIN:-pin}" in
      board) reply 200 "$board" ;;
      blank) reply 502 'bad gateway' ;;
      wall) reply 302 '' "$sso" ;;
      *) reply 200 "$pin" ;;
    esac ;;
  "GET https://juku-build-board-x1.vercel.app/"|"GET https://juku-build-board-x1.vercel.app/index.html"|"GET https://juku-build-board-x1.vercel.app/api/build")
    [ "$auth" = no ] || refuse "a stranger's request carrying a key"
    [ "$(cat "$S/new")" = READY ] || { reply 404 'gone'; exit 0; }
    # The host's sign-in wall, as run 36715901351 found it: a redirect.
    case "${FAKE_PREVIEW:-wall}" in
      wall) reply 302 '' "$sso" ;;
      elsewhere) reply 302 '' 'https://vercel.com.example/sso-api?url=x' ;;
      denied) reply 401 '<html>Authentication Required</html>' ;;
      pin) reply 200 "$pin" ;;
      board) reply 200 "$board" ;;
      none) reply 000 '' ;;
    esac ;;
  # What the fixed name serves, asked of the host by name (FAKE_NAMED=no: not
  # found; production: the live site, no preview waiting). A production copy
  # takes it with the domain, as run 39346863779 found, until it is given back.
  "GET https://api.vercel.com/v13/deployments/$NEXT")
    [ "${FAKE_NAMED:-ok}" != no ] || { reply 404 '{"error":{"code":"not_found"}}'; exit 0; }
    if [ "$serving" = dpl_copy ] && [ ! -f "$S/given" ]; then reply 200 '{"id":"dpl_copy","target":"production"}'; exit 0; fi
    [ "${FAKE_NAMED:-ok}" != production ] || { reply 200 '{"id":"dpl_before","target":"production"}'; exit 0; }
    reply 200 '{"id":"dpl_named","target":null}' ;;
  # The fixed name's deployment, read for what it was copied from (FAKE_NAMEDREAD=no: unread).
  "GET https://api.vercel.com/v13/deployments/dpl_named")
    [ "${FAKE_NAMEDREAD:-ok}" = ok ] || { reply 500 '{}'; exit 0; }
    # Its time, unless a case says the host gave none.
    [ "${FAKE_NAMEDTIME:-ok}" = ok ] || { reply 200 '{"id":"dpl_named","meta":{}}'; exit 0; }
    reply 200 "{\"id\":\"dpl_named\",\"meta\":{},\"createdAt\":$(( (STARTED - 30000) * 1000 ))}" ;;
  # An old preview deleted: dpl_old1 refused, or every one answered 429.
  "DELETE https://api.vercel.com/v13/deployments/dpl_"*)
    k=${path#https://api.vercel.com/v13/deployments/}
    case "${FAKE_DELETE:-ok}:$k" in refused:dpl_old1) reply 403 '{}'; exit 0 ;; slow:*) reply 429 '{}'; exit 0 ;; esac
    echo "$k" >> "$S/deleted"; reply 200 '{"state":"DELETED"}' ;;
  *) refuse "$method $url" ;;
esac
"""
BOARD_FAKE_SLEEP = """#!/usr/bin/env bash
echo $(( $(cat "$FAKE/clock") + ${1%s} )) > "$FAKE/clock"
[ "$(cat "$FAKE/clock")" -le "$JOB_END" ] || { echo "the fake host refuses: the job's timeout would have cut this off" >> "$FAKE/refused"; exit 97; }
"""
BOARD_FAKE_DATE = """#!/usr/bin/env bash
if [ "$*" = "+%s" ]; then cat "$FAKE/clock"; else exec /bin/date "$@"; fi
"""
# (what, environment, exit, what the domain serves after, the new deployment's
# end state, what the log must say, what it must not). The two that pass carry
# as much weight as the rest: without them a step that always exits 1 would
# satisfy every other line. The paths #117's second read named come first.
# What the old-preview step deletes from the fake host's two pages, and what it never may.
BOARD_TIDY_OLD = ["dpl_blocked", "dpl_err", "dpl_old1", "dpl_old2"]
BOARD_TIDY_KEPT = ("dpl_before", "dpl_beforeorig", "dpl_copy", "dpl_named", "dpl_fresh", "dpl_new", "dpl_building",
                   "dpl_queued", "dpl_prodrow", "dpl_untimed", "dpl_myst", "dpl_source")
BOARD_DEPLOY_CASES = (
    ("a production deploy that passes", {}, 0, "dpl_copy", "READY", "live: dpl_copy, the copy of dpl_new", None),
    ("the domain shows a stranger the Roadmap", {"FAKE_DOMAIN": "board"}, 1, "dpl_before", "READY",
     "rolled back: roadmap.juku.pro serves dpl_before", None),
    ("the domain never serves it", {"FAKE_DOMAIN": "never"}, 1, "dpl_before", "READY",
     "rolled back: roadmap.juku.pro serves dpl_before", None),
    ("it is never READY: the wait gives up and cancels it", {"FAKE_READY": "BUILDING"}, 1, "dpl_before",
     "CANCELED", "cancelled: dpl_new", "promote"),
    ("the promote is refused", {"FAKE_PROMOTE": "no"}, 1, "dpl_before", "READY", "PROMOTE REFUSED", None),
    # Run 36997804844: a copy that never comes ready is cancelled before it can
    # take the domain, and a domain still on what it served is put back as is.
    ("the copy never comes ready", {"FAKE_COPY": "BUILDING"}, 1, "dpl_before", "READY",
     "cancelled: dpl_copy", "ROLLBACK REFUSED"),
    ("the copy never comes ready, and its cancel is refused", {"FAKE_COPY": "BUILDING", "FAKE_CANCEL": "no"}, 1,
     "dpl_before", "READY", "CANCEL REFUSED", "rolled back"),
    # #139's read, 2a and 3: the copy READY on a later look, failed, or READY
    # as it is cancelled, which is put back like any other.
    ("a copy that comes ready on the third look", {"FAKE_COPY": "late"}, 0, "dpl_copy", "READY",
     "live: dpl_copy, the copy of dpl_new", None),
    # #139's second read, 3: READY, but given the domain only after the smoke
    # gave up; the put-back waits for it rather than land first and be undone.
    ("a READY copy the host gives the domain late", {"FAKE_COPY": "slow"}, 1, "dpl_before", "READY",
     "rolled back: roadmap.juku.pro serves dpl_before", None),
    ("the copy fails to build", {"FAKE_COPY": "ERROR"}, 1, "dpl_before", "READY",
     "rolled back: roadmap.juku.pro serves dpl_before", "cancelled: dpl_copy"),
    ("the copy goes READY as it is cancelled", {"FAKE_COPY": "BUILDING", "FAKE_CANCEL": "late"}, 1, "dpl_before",
     "READY", "rolled back: roadmap.juku.pro serves dpl_before", "CANCEL"),
    ("the rollback is accepted and never lands", {"FAKE_DOMAIN": "board", "FAKE_ROLLBACK": "stuck"}, 1,
     "dpl_copy", "READY", "ROLLBACK UNCONFIRMED", None),
    # A rollback begun at the deadline still has its three minutes in the job.
    ("the domain never shows the PIN screen, and the rollback never lands",
     {"FAKE_DOMAIN": "blank", "FAKE_ROLLBACK": "stuck"}, 1, "dpl_copy", "READY", "ROLLBACK UNCONFIRMED", None),
    ("the rollback is refused", {"FAKE_DOMAIN": "board", "FAKE_ROLLBACK": "refused"}, 1, "dpl_copy",
     "READY", "ROLLBACK REFUSED", None),
    ("a preview for his look", {"TARGET": "preview", "LIVE": "no"}, 0, "dpl_before", "READY",
     "preview ready at the fixed address: https://next.roadmap.juku.pro", "promote"),
    ("the fixed address shows a stranger the Roadmap", {"TARGET": "preview", "LIVE": "no", "FAKE_NEXT": "board"}, 1,
     "dpl_before", "DELETED", "A STRANGER WAS SERVED THE ROADMAP at the fixed address", "promote"),
    ("a preview that is never ready takes no fixed name", {"TARGET": "preview", "LIVE": "no", "FAKE_READY": "BUILDING"}, 1,
     "dpl_before", "CANCELED", "cancelled: dpl_new", "fixed address"),
    ("a preview whose fixed name is refused", {"TARGET": "preview", "LIVE": "no", "FAKE_ALIAS": "no"}, 0,
     "dpl_before", "READY", "the fixed preview address was refused", "promote"),
    # His ruling, 26 October 2026: the run puts the fixed name on the project itself,
    # and a merge gives it back to the preview that was waiting there.
    ("a preview whose fixed name the project does not hold: the run adds it",
     {"TARGET": "preview", "LIVE": "no", "FAKE_PROJDOMAIN": "missing"}, 0, "dpl_before", "READY",
     "added to the project: next.roadmap.juku.pro", "promote"),
    ("a fixed name the project will not take", {"TARGET": "preview", "LIVE": "no", "FAKE_PROJDOMAIN": "missing",
     "FAKE_ADD": "no"}, 0, "dpl_before", "READY", "next.roadmap.juku.pro could not be added to the project", "promote"),
    ("a preview whose project's names cannot be read", {"TARGET": "preview", "LIVE": "no", "FAKE_PROJDOMAIN": "unread"},
     0, "dpl_before", "READY", "preview ready at the fixed address", "added to the project"),
    ("a merge gives the fixed address back to the preview waiting there", {}, 0, "dpl_copy", "READY",
     "the fixed address given back to the preview waiting there: dpl_named", None),
    ("the fixed address cannot be given back", {"FAKE_GIVEBACK": "no"}, 0, "dpl_copy", "READY",
     "the fixed address could not be given back to dpl_named", None),
    ("the fixed address showed the live site before the merge", {"FAKE_NAMED": "production"}, 0, "dpl_copy", "READY",
     "live: dpl_copy, the copy of dpl_new", "given back", BOARD_TIDY_OLD + ["dpl_named"]),
    ("an automatic run before his look", {"GITHUB_EVENT_NAME": "push", "LIVE": "no"}, 0,
     "dpl_before", "none", "rendered, not deployed", "deployment:"),
    # #117's fourth read, 2: a production dispatch waits for his look too.
    ("a production dispatch before his look", {"LIVE": "no"}, 1, "dpl_before", "none",
     "production waits for his look", "deployment:"),
    # Run 36714764680: only the host's own sign-in redirect is its wall, and
    # only at a preview.
    ("the preview redirects a stranger somewhere else", {"FAKE_PREVIEW": "elsewhere"}, 1, "dpl_before",
     "DELETED", "neither the sign-in wall nor the PIN screen", "promote"),
    ("the preview refuses a stranger without the host's sign-in", {"FAKE_PREVIEW": "denied"}, 1,
     "dpl_before", "DELETED", "neither the sign-in wall nor the PIN screen", "promote"),
    ("the domain shows a stranger the host's sign-in, not the PIN screen", {"FAKE_DOMAIN": "wall"}, 1,
     "dpl_before", "READY", "rolled back: roadmap.juku.pro serves dpl_before", None),
    ("the preview shows a stranger the Roadmap", {"FAKE_PREVIEW": "board"}, 1, "dpl_before", "DELETED",
     "A STRANGER WAS SERVED THE ROADMAP at the preview", "promote"),
    ("the preview shows a stranger the Roadmap, asked for as a preview",
     {"TARGET": "preview", "FAKE_PREVIEW": "board"}, 1, "dpl_before", "DELETED",
     "deleted: dpl_new", "juku-build-board-x1.vercel.app"),
    ("the preview never answers", {"FAKE_PREVIEW": "none"}, 1, "dpl_before", "DELETED",
     "neither the sign-in wall nor the PIN screen", "promote"),
    ("it is never READY, and the cancel is refused", {"FAKE_READY": "BUILDING", "FAKE_CANCEL": "no"}, 1,
     "dpl_before", "BUILDING", "CANCEL REFUSED", "promote"),
    ("its build fails", {"FAKE_READY": "ERROR"}, 1, "dpl_before", "ERROR", "ended ERROR", "promote"),
    ("what the domain serves cannot be recorded", {"FAKE_SERVING": "no"}, 1, "dpl_before", "none",
     "could not be recorded", "deployment:"),
    ("too little of the job is left", {"LATE": "yes"}, 1, "dpl_before", "none", "too little of the job",
     "deployment:"),
    # 13 October 2026: the host's 100 deployments a day, 82 of them the Roadmap's
    # on events that changed nothing on it. Only a changed frame is deployed to
    # production by a push, however long the same one has been live, since the
    # Roadmap reads live and never ages (#222); a preview is always made.
    ("the same Roadmap, live for an hour", {"FAKE_LIVE": "same", "GITHUB_EVENT_NAME": "push"}, 0, "dpl_before",
     "none", "unchanged: roadmap.juku.pro serves dpl_before", "deployment:"),
    ("the same Roadmap, live for over six hours", {"FAKE_LIVE": "stale", "GITHUB_EVENT_NAME": "push"}, 0,
     "dpl_before", "none", "unchanged: roadmap.juku.pro serves dpl_before", "deployment:"),
    # #222: the function's keys stored on the project before the frame is made;
    # no read key deploys nothing, and a key the host will not store deploys nothing.
    ("no read key in the environment", {"ROADMAP_READ_TOKEN": ""}, 0, "dpl_before", "none",
     "No read key", "deployment:"),
    ("the read key refused by the project", {"FAKE_KEY": "no"}, 1, "dpl_before", "none",
     "KEY NOT STORED: HTTP 403 storing ROADMAP_READ_TOKEN", "deployment:"),
    ("both keys stored before the frame is made", {}, 0, "dpl_copy", "READY",
     "stored on the project: OPENROUTER_KEY", None),
    ("no spend key: the read key alone stored", {"OPENROUTER_KEY": ""}, 0, "dpl_copy", "READY",
     "stored on the project: ROADMAP_READ_TOKEN", "stored on the project: OPENROUTER_KEY"),
    ("a changed Roadmap", {"FAKE_LIVE": "other", "GITHUB_EVENT_NAME": "push"}, 0, "dpl_copy", "READY",
     "live: dpl_copy, the copy of dpl_new", "unchanged"),
    ("what is live cannot be read: deployed as before", {"FAKE_LIVE": "unread", "GITHUB_EVENT_NAME": "push"}, 0,
     "dpl_copy", "READY", "live: dpl_copy, the copy of dpl_new", "unchanged"),
    # #210's first read: the fingerprint is stamped on a copy before its smoke,
    # so one that landed after a red run is kept only if it passes the smoke now.
    ("the same Roadmap, live for an hour, showing a stranger the Roadmap",
     {"FAKE_LIVE": "same", "FAKE_BEFORE": "board", "GITHUB_EVENT_NAME": "push"}, 0, "dpl_copy", "READY",
     "live: dpl_copy, the copy of dpl_new", "unchanged"),
    ("the same Roadmap, dispatched", {"FAKE_LIVE": "same"}, 0, "dpl_copy", "READY",
     "live: dpl_copy, the copy of dpl_new", "unchanged"),
    ("the same Roadmap asked for as a preview", {"TARGET": "preview", "LIVE": "no", "FAKE_LIVE": "same"}, 0,
     "dpl_before", "READY", "preview ready at the fixed address", "unchanged"),
    ("no fingerprint taken", {"BOARD_HASH": ""}, 1, "dpl_before", "none", "fingerprint was not taken",
     "deployment:"),
    # His ask, 15 October 2026: at 60 of the account's deployments in 24 hours
    # the Roadmap makes none, so it never starves a product. Every path above runs
    # at 59, with five older the host returned beside them, and deploys.
    ("the account at its ceiling", {"FAKE_USED": "60", "GITHUB_EVENT_NAME": "push"}, 0, "dpl_before", "none",
     "ceiling: the account has made 60 or more deployments", "deployment:"),
    ("the account at its ceiling, dispatched", {"FAKE_USED": "60"}, 0, "dpl_before", "none",
     "ceiling: the account has made 60 or more deployments", "deployment:"),
    ("the account at its ceiling, asked for as a preview", {"TARGET": "preview", "LIVE": "no", "FAKE_USED": "60"}, 0,
     "dpl_before", "none", "ceiling: the account has made 60 or more", "deployment:"),
    # #219's first read: a domain showing a stranger the Roadmap is replaced, ceiling or not.
    ("the account at its ceiling, the same Roadmap live showing a stranger the Roadmap",
     {"FAKE_USED": "60", "FAKE_LIVE": "same", "FAKE_BEFORE": "board", "GITHUB_EVENT_NAME": "push"}, 0,
     "dpl_copy", "READY", "live: dpl_copy, the copy of dpl_new", "ceiling:"),
    ("the account at its ceiling, dispatched, the domain showing a stranger the Roadmap",
     {"FAKE_USED": "60", "FAKE_BEFORE": "board"}, 0, "dpl_copy", "READY", "the ceiling is passed over", "ceiling:"),
    ("under the ceiling, the count kept out of the public log", {"GITHUB_EVENT_NAME": "push"}, 0, "dpl_copy",
     "READY", "the account's deployments in the last 24 hours: under the ceiling of 60", "hours: 59"),
    # #219's second read: the key's reach said on every run, and a preview never
    # passes over the ceiling, since it cannot replace the domain.
    ("another project's deployment among the day's", {"GITHUB_EVENT_NAME": "push"}, 0, "dpl_copy", "READY",
     "other projects' deployments among those counted: yes", None),
    ("the Roadmap's own deployments alone in the day", {"FAKE_OTHERS": "no", "GITHUB_EVENT_NAME": "push"}, 0,
     "dpl_copy", "READY", "other projects' deployments among those counted: no", None),
    ("the account at its ceiling, a preview asked for while the domain shows a stranger the Roadmap",
     {"FAKE_USED": "60", "FAKE_BEFORE": "board", "TARGET": "preview", "LIVE": "no"}, 0, "dpl_before", "none",
     "ceiling: the account has made 60 or more", "deployment:"),
    ("the account's day cannot be counted", {"FAKE_USED": "unread"}, 1, "dpl_before", "none",
     "could not be counted", "deployment:"),
    # His ruling, 17 October 2026: old previews deleted once they have served their
    # purpose, after a production run alone. Every case above that ends live or
    # unchanged deletes BOARD_TIDY_OLD and no other; every other deletes none. The
    # eighth field, where given, is what the case must have deleted instead.
    ("old previews deleted after a live copy, every page", {}, 0, "dpl_copy", "READY",
     "old previews: 4 deleted, 0 refused, of 4", None),
    ("old previews deleted on an unchanged board", {"FAKE_LIVE": "same", "GITHUB_EVENT_NAME": "push"}, 0,
     "dpl_before", "none", "old previews: 4 deleted, 0 refused, of 4", "deployment:"),
    ("what the fixed name serves cannot be read", {"FAKE_NAMED": "no"}, 0, "dpl_copy", "READY",
     "what next.roadmap.juku.pro serves could not be read, so no preview is deleted", None, []),
    ("the rollback target is no copy", {"FAKE_ORIG": "no"}, 0, "dpl_copy", "READY",
     "old previews: 5 deleted", None, BOARD_TIDY_OLD + ["dpl_beforeorig"]),
    ("when a kept one was made cannot be read", {"FAKE_NAMEDTIME": "no"}, 0, "dpl_copy", "READY",
     "when dpl_named was made could not be read, so no preview is deleted", None, []),
    ("the previews cannot be listed", {"FAKE_TIDY_LIST": "no"}, 0, "dpl_copy", "READY",
     "page 1 of the previews could not be read", None, []),
    ("the second page of previews cannot be read", {"FAKE_TIDY_PAGE2": "no"}, 0, "dpl_copy", "READY",
     "page 2 of the previews could not be read", None, ["dpl_err", "dpl_old1"]),
    ("an old preview's delete refused", {"FAKE_DELETE": "refused"}, 0, "dpl_copy", "READY",
     "DELETE REFUSED: HTTP 403 deleting dpl_old1", None, ["dpl_blocked", "dpl_err", "dpl_old2"]),
    ("the host asks the deletes to slow down", {"FAKE_DELETE": "slow"}, 0, "dpl_copy", "READY",
     "the host asked to slow down", None, []),
    ("no time left to read or delete", {"FAKE_TIDY_LATE": "yes"}, 0, "dpl_copy", "READY",
     "out of time reading the previews", None, []),
    ("what a kept one was copied from cannot be read", {"FAKE_NAMEDREAD": "no"}, 0, "dpl_copy", "READY",
     "what dpl_named was copied from could not be read, so no preview is deleted", None, []),
    ("no old preview deleted on a preview run", {"TARGET": "preview", "LIVE": "no"}, 0, "dpl_before", "READY",
     "preview ready at the fixed address", "old previews:"),
)
_board_runs = {}


def board_deploy_faults(text):
    """Run the deploy step against the fake host, every path at once. Its faults, or [].

    The paths run side by side, each in its own directory on its own clock,
    and a step already run is not run again: most loosenings leave it alone.
    """
    span = _step_span(text, BOARD_DEPLOY)
    script = wake_script(text[span[0]:span[1]]) if span else None
    if script is None:
        return ["has no deploy step named %r whose shell can be run whole" % BOARD_DEPLOY]
    m = TIMEOUT.search(text)
    if not m:
        return ["sets no timeout-minutes, so nothing bounds the deploy's rollback"]
    job = int(m.group(1)) * 60
    key = (script, job)
    if key not in _board_runs:
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            runs = pool.map(lambda case: _board_deploy_case(script, job, case), BOARD_DEPLOY_CASES)
            _board_runs[key] = [f for faults in runs for f in faults]
    return _board_runs[key]


def _board_deploy_case(script, job, case):
    what, env, want_rc, want_serving, want_new, says, never = case[:7]
    want_gone = case[7] if len(case) > 7 else None
    start = 1000000
    # A minute spent reading before the deploy began; in the late case, all
    # but five of the job's minutes.
    clock = start + (job - 300 if env.get("LATE") else 60)
    with tempfile.TemporaryDirectory() as d:
        binned, fake, run = (os.path.join(d, n) for n in ("bin", "fake", "run"))
        for n in (binned, fake, os.path.join(run, "site")):
            os.makedirs(n)
        for name, body in (("curl", BOARD_FAKE_CURL), ("sleep", BOARD_FAKE_SLEEP), ("date", BOARD_FAKE_DATE)):
            with open(os.path.join(binned, name), "w", encoding="utf-8") as f:
                f.write(body)
            os.chmod(os.path.join(binned, name), 0o755)
        for name, body in (("clock", clock), ("serving", "dpl_before"), ("new", "none"), ("copy", "none"), ("calls", ""),
                           ("refused", "")):
            with open(os.path.join(fake, name), "w", encoding="utf-8") as f:
                f.write("%s\n" % body if body != "" else "")
        os.makedirs(os.path.join(run, "site", "api"))
        for name in ("api/build.py", "middleware.js", "robots.txt", "vercel.json"):
            with open(os.path.join(run, "site", name), "w", encoding="utf-8") as f:
                f.write("x")
        e = {k: v for k, v in os.environ.items() if not k.startswith("FAKE_")}
        e.update({"PATH": binned + os.pathsep + os.environ.get("PATH", ""), "FAKE": fake,
                  # The job's clock started before this one, at the checkout.
                  "JOB_END": str(start + job - 30), "RUNNER_TEMP": run, "STARTED": str(start),
                  "GITHUB_EVENT_NAME": "workflow_dispatch", "LIVE": "yes", "TARGET": "production",
                  "VERCEL_TOKEN": "not-a-token", "TEAM": "team_x", "PROJECT": "prj_x",
                  "DOMAIN": "roadmap.juku.pro", "NEXT": "next.roadmap.juku.pro", "FAKE_NEW": env.get("FAKE_READY", "READY"),
                  "BOARD_HASH": "%064x" % 0xb0a2d,
                  # Each a key no log may print: the log is checked for the mark below.
                  "ROADMAP_READ_TOKEN": "NOT-FOR-THE-LOG-read", "OPENROUTER_KEY": "NOT-FOR-THE-LOG-spend"})
        e.update({k: v for k, v in env.items() if k != "LATE"})
        try:
            p = subprocess.run(["bash", "-c", script], env=e, capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as exc:
            return ["on '%s' could not be run (%s)" % (what, exc)]

        def state(name):
            with open(os.path.join(fake, name), encoding="utf-8") as f:
                return f.read().strip()
        log = p.stdout + p.stderr
        # A slow copy still to land when the step ends takes the domain after it.
        if os.path.exists(os.path.join(fake, "land")):
            with open(os.path.join(fake, "serving"), "w", encoding="utf-8") as f:
                f.write("dpl_copy\n")
        faults = []
        if state("refused"):
            faults.append("on '%s' made a call the host would refuse or the job would not have lived to "
                          "make: %s" % (what, state("refused").splitlines()[0]))
        if p.returncode != want_rc:
            faults.append("on '%s' exited %d, not %d" % (what, p.returncode, want_rc))
        if state("serving") != want_serving:
            faults.append("on '%s' left the domain serving %s, not %s" % (what, state("serving"), want_serving))
        if state("new") != want_new:
            faults.append("on '%s' left its deployment %s, not %s" % (what, state("new"), want_new))
        if says not in log:
            faults.append("on '%s' never says %r" % (what, says))
        if never and never in (log if never != "promote" else state("calls")):
            faults.append("on '%s' %s %r" % (what, "called" if never == "promote" else "says", never))
        if "NOT-FOR-THE-LOG" in log:
            faults.append("on '%s' printed the Roadmap into the log" % what)
        gone = state("deleted").split() if os.path.exists(os.path.join(fake, "deleted")) else []
        if want_gone is None:
            ended = p.returncode == 0 and env.get("TARGET", "production") == "production" and (
                "live: dpl_copy" in log or "unchanged:" in log)
            want_gone = BOARD_TIDY_OLD if ended else []
        if sorted(gone) != sorted(want_gone):
            faults.append("on '%s' deleted %s as old previews, not %s" % (what, sorted(gone) or "none",
                                                                          sorted(want_gone) or "none"))
        # A preview nothing serves is only old: the rollback target's source when it is no
        # copy, and the fixed name's when the name showed the live site instead.
        must_keep = [k for k in BOARD_TIDY_KEPT if not (k == "dpl_beforeorig" and env.get("FAKE_ORIG") == "no")
                     and not (k == "dpl_named" and env.get("FAKE_NAMED") == "production")]
        if any(k in must_keep for k in gone):
            faults.append("on '%s' deleted %s, which it must keep" % (what, [k for k in gone if k in must_keep]))
        listed = log.split("\ndeleted: ", 1)[0]
        unlisted = [k for k in gone if "to delete: %s" % k not in listed]
        if unlisted:
            faults.append("on '%s' deleted %s before printing it in the list" % (what, unlisted))
        if int(state("clock")) > start + job - 30:
            faults.append("on '%s' ran past the job's timeout" % what)
        return faults


def _check_board_wiring(board=None, build=None, readme=None, quiet=False):
    """build-board.yml, held to the door and a push of the Roadmap's code; board/build.py's reads, to the README's map."""
    say = (lambda *a: None) if quiet else print
    try:
        board = _read(BOARD_WORKFLOW) if board is None else board
        build = _read("board/build.py") if build is None else build
        readme = _read("README.md") if readme is None else readme
    except OSError as e:
        say("  wiring: %s" % e)
        return 1
    bad = 0

    def fault(what, where=BOARD_WORKFLOW):
        nonlocal bad
        say("  wiring: %s %s" % (where, what))
        bad += 1

    # No `pull_request`, no verdict, no clock: main's push of the Roadmap's own code, or a dispatch (#222).
    if triggers(board) != BOARD_TRIGGERS:
        fault("triggers on %s; it must be %s and nothing else — never a pull request, a verdict or "
              "a clock" % (triggers(board), BOARD_TRIGGERS))
    if not USES_ENVIRONMENT.search(board):
        fault("does not run in the `%s` environment, so the deploy key and the Roadmap's read keys are "
              "readable from any branch" % KEY_ENVIRONMENT)
    for line, what in BOARD_HOLDS:
        if line not in board:
            fault("has lost %s (`%s`)" % (what, line))
    for word, what in BOARD_NEVER:
        if word in board:
            fault("reaches %s (`%s`)" % (what, word))
    if BOARD_CHECKOUT_REF.search(board) or board.count("uses: actions/checkout") != 1:
        fault("checks out something other than main's own tree, once")
    for path, mark in BOARD_MARKS:
        try:
            if mark not in (build if path == "board/build.py" else _read(path)):
                fault("smokes for %r, which %s no longer carries" % (mark, path))
        except OSError as e:
            fault("smokes against %s, which cannot be read: %s" % (path, e))
    if XTRACE.search(board):
        fault("traces its shell, which prints what it holds into a public log")
    # The spend card's management key: carried here, read only by the function, and in no other workflow.
    for other in sorted(glob.glob(".github/workflows/*.yml")):
        if other != BOARD_WORKFLOW and "secrets.OPENROUTER_KEY" in _read(other):
            fault("shares the spend card's management key with %s" % other)
    perms = BOARD_PERMISSIONS.search(board)
    if (not perms or len(re.findall(r"^\s*permissions:", board, re.M)) != 1
            or not all(re.match(r"^  [a-z-]+: read$", l) for l in perms.group(1).splitlines())):
        fault("asks for more than read: one `permissions:` block, for the workflow, every line of it read")
    if re.search(r"^concurrency:", board, re.M) or BOARD_JOB_CONCURRENCY not in board:
        fault("keeps its concurrency group on the workflow, or not at all; it belongs on the job, so a "
              "skipped run never joins it")
    unbounded = [l.strip() for l in board.splitlines() if re.search(r"\bcurl\s", l)
                 and not l.strip().startswith("#") and "--max-time" not in l]
    if unbounded:
        fault("makes a request with no time limit (`%s`)" % unbounded[0])
    for f in board_deploy_faults(board):
        fault("deploy step %s" % f)
    # The function's reads (#222), in board/build.py.
    for line, what in BUILD_HOLDS:
        if line not in build:
            fault("has lost %s (`%s`)" % (what, line), "board/build.py")
    for word in BUILD_NEVER:
        if word in build:
            fault("sends more than a GET's headers, or asks for OpenRouter's keys (`%s`)" % word, "board/build.py")
    opens = build.count("urlopen(") + build.count(".open(")
    if build.count("openrouter.ai") != 1 or opens != 1:
        fault("asks OpenRouter %d times and opens %d requests; the spend card's key makes one read, its daily "
              "activity, through the one GET" % (build.count("openrouter.ai"), opens), "board/build.py")
    try:
        spec = importlib.util.spec_from_file_location("board_build", "board/build.py")
        mod = importlib.util.module_from_spec(spec)
        exec(compile(build, "board/build.py", "exec"), mod.__dict__)
        listed = sorted(r for r, _ in mod.PRODUCTS)
        named = sorted(n for _, n in mod.PRODUCTS)
        rows = sorted(r for r in mod.ROWS if r != mod.RULEBOOK)
    except (OSError, ImportError, SyntaxError, AttributeError, TypeError, ValueError) as e:
        listed, named, rows = [], [], ["unreadable: %s" % e]
    mapped = sorted(set(MAP_PRODUCT.findall(readme)))
    if not listed or listed != mapped:
        fault("reads %s, and the README's map names %s: the Roadmap reads the map's products, all "
              "of them and nothing else" % (listed, mapped), "board/build.py")
    # The page's rows are the same list, by name: two copies of one truth held equal.
    if rows != named:
        fault("names its products %s, and draws rows for %s" % (named, rows), "board/build.py")
    if not bad:
        say("ok: the Roadmap's build runs only from main, behind the `%s` door, on a dispatch or main's push of "
            "the Roadmap's own code, never a pull request, a verdict or a clock; it wears no App and reads "
            "nothing, carries the function's keys from a file, and its deploy, run against a fake host on %d "
            "paths, gives production only a copy of a preview it has smoked, on a push only of a frame changed "
            "or failing its smoke, never once the account has made 60 in 24 hours unless a production run finds "
            "the Roadmap leaking, cancels or deletes one that fails, and on a red after the copy cancels one still "
            "building and puts back what the domain served, inside the job's time, and once production is "
            "confirmed deletes only finished previews over two hours old, never what it keeps, never red; "
            "the function reads the %d "
            "products on the README's map and this repository with GETs alone, to GitHub and OpenRouter's "
            "daily activity alone" % (KEY_ENVIRONMENT, len(BOARD_DEPLOY_CASES), len(listed)))
    return bad


# Each loosening of build-board.yml that the check above must refuse.
BOARD_LOOSENINGS = (
    ("the door removed", lambda t: t.replace("    environment: reviewer\n", "", 1)),
    ("a traced shell", lambda t: t.replace("set -euo pipefail", "set -euxo pipefail", 1)),
    ("a deploy cut off mid-way", lambda t: t.replace("cancel-in-progress: false", "cancel-in-progress: true", 1)),
    ("a rollback to the new deployment", lambda t: t.replace("promote/$before", "promote/$id", 1)),
    ("nothing put back on a red", lambda t: t.replace("          trap cleanup EXIT\n", "", 1)),
    ("a refused rollback taken as done", lambda t: t.replace('[[ "$code" =~ ^2 ]] || { [ "$code" = 409 ] && serves "$before"; } || {', 'true || {', 1)),
    ("a building copy left to take the domain", lambda t: t.replace("                    READY|ERROR|CANCELED) ;;\n", "                    *) ;;\n", 1)),
    ("a READY copy's landing not waited for", lambda t: t.replace('for _ in 1 2 3 4 5 6; do serves "$copy" && break; sleep 10; done', "true", 1)),
    ("a copy READY at its cancel left on the domain", lambda t: t.replace("                         READY) ;;\n", "                         READY) exit 1 ;;\n", 1)),
    ("a rollback never confirmed", lambda t: t.replace('serves "$before" && {', "true && {", 1)),
    ("a leaked board asked again", lambda t: t.replace('if grep -q "data-board" <<< "$body"; then return 2; fi', "if false; then return 2; fi", 1)),
    # #117's second read, 1: the host never moves the domain, and what it
    # served is what is put back.
    ("the domain left to the host", lambda t: t.replace("projectSettings: {framework: null},", 'projectSettings: {framework: null}, target: "production",', 1)),
    ("what is live read from the project", lambda t: t.replace("before=$(serving)", """before=$(v "https://api.vercel.com/v9/projects/$PROJECT?$q" | jq -r '.targets.production.id // empty')""", 1)),
    ("a smoke passed on any deployment", lambda t: t.replace('if [ "$g" -eq 0 ] && serves "$copy"; then', 'if [ "$g" -eq 0 ]; then', 1)),
    ("a promote refused and carried on", lambda t: t.replace('[[ "$copy" =~ ^dpl_[A-Za-z0-9]+$ ]] || { echo "::error::PROMOTE REFUSED', 'true || { echo "::error::PROMOTE REFUSED', 1)),
    ("a copy made with no target, left a preview", lambda t: t.replace('\\"target\\":\\"production\\",', "", 1)),
    ("a wait given up and left building", lambda t: t.replace('case "$state" in ERROR|CANCELED) exit 1 ;; esac', "exit 1", 1)),
    ("a refused cancel taken as done", lambda t: t.replace('[[ "$code" =~ ^2 ]] || { echo "::error::CANCEL REFUSED', 'true || { echo "::error::CANCEL REFUSED', 1)),
    # 2: the preview smoked as a stranger, deleted on red, named only after.
    ("the preview never smoked", lambda t: t.replace('gated "$host" wall && g=0 || g=$?', "g=0", 1)),
    ("a failed preview kept", lambda t: t.replace('v -X DELETE "https://api.vercel.com/v13/deployments/$id?$q"', 'v "https://api.vercel.com/v13/deployments/$id?$q"', 1)),
    ("the preview named before its smoke", lambda t: t.replace("          g=1\n", '          echo "preview: https://$host"\n          g=1\n', 1)),
    # 3: a time limit on every request and a deadline on every wait.
    # His ruling, 26 October 2026: the fixed name put on the project by the run, and
    # given back after a merge to the preview waiting there, kept and never a production one.
    ("the fixed name never put on the project", lambda t: t.replace('if [ "$on" = 404 ]; then', "if false; then", 1)),
    ("the waiting preview never given back", lambda t: t.replace('if [ -n "$waiting" ]; then', "if false; then", 1)),
    ("the waiting preview not kept from the old previews", lambda t: t.replace('            [ -z "${waiting:-}" ] || kept "the preview waiting at $NEXT" "$waiting" || return 0\n', "", 1)),
    ("a production deployment given back as if waiting", lambda t: t.replace("""select(.target != "production") | """, "", 1)),
    ("a host request with no time limit", lambda t: t.replace("v() { curl -sS --max-time 20 ", "v() { curl -sS ", 1)),
    ("a wait with no deadline", lambda t: t.replace('while [ "$(date +%s)" -lt "$by" ]; do\n            state=', "while true; do\n            state=", 1)),
    ("waits that leave no time to roll back", lambda t: t.replace("          limit=9\n", "          limit=14\n", 1)),
    ("a rollback given longer than the job", lambda t: t.replace("local back=$(( $(date +%s) + 180 ))", "local back=$(( $(date +%s) + 600 ))", 1)),
    # 5.
    ("a job asking for its own permissions", lambda t: t.replace("    runs-on: ubuntu-latest\n", "    runs-on: ubuntu-latest\n    permissions:\n      contents: write\n", 1)),
    ("the concurrency group on the workflow", lambda t: t.replace(BOARD_JOB_CONCURRENCY, "", 1).replace("\njobs:\n", "\nconcurrency:\n  group: build-board\n  cancel-in-progress: false\n\njobs:\n", 1)),
    ("credentials left in the checkout", lambda t: t.replace("persist-credentials: false", "persist-credentials: true", 1)),
    # 6 and 7.
    ("a dispatch that deploys production by default", lambda t: t.replace("        default: preview\n", "        default: production\n", 1)),
    # #117's fourth read, 2 and 4b-c, and run 36714764680.
    ("a production dispatch before his look", lambda t: t.replace('if [ "$TARGET" = production ] && [ "$LIVE" != yes ]; then', "if false; then", 1)),
    ("every run's target production", lambda t: t.replace("TARGET: ${{ github.event_name != 'workflow_dispatch' && 'production' || inputs.target }}", "TARGET: production", 1)),
    ("the fixed name never smoked", lambda t: t.replace('gated "$NEXT" wall && g=0 || g=$?', "g=0", 1)),
    ("any redirect taken as the wall", lambda t: t.replace('[[ "$loc" == "https://vercel.com/sso-api?"* ]]', "true", 1)),
    ("a redirect's address matched loosely", lambda t: t.replace('[[ "$loc" == "https://vercel.com/sso-api?"* ]]', '[[ "$loc" == *"sso-api"* ]]', 1)),
    ("the host's sign-in taken as gated at the domain", lambda t: t.replace('{ [ "$2" = wall ] && [[', "{ [[", 1)),
    # 13 October 2026: only a changed Roadmap, or one live six hours, deployed to production.
    ("the fingerprint not compared", lambda t: t.replace('if [ "$was" = "$want" ] &&', "if true &&", 1)),
    ("a run with no fingerprint deployed", lambda t: t.replace('[[ "${BOARD_HASH:-}" =~ ^[0-9a-f]{64}$ ]] ||', "true ||", 1)),
    ("the fingerprint left off the preview", lambda t: t.replace(',\n                      {file: "board.sha", data: $h}]}', "]}", 1)),
    ("the fingerprint compared unhashed", lambda t: t.replace("want=$(printf '%s' \"$BOARD_HASH\" | sha1sum | cut -d' ' -f1)", 'want="$BOARD_HASH"', 1)),
    # #222: a frame deployed only on main's push of the Roadmap's code; never a pull request, a verdict or a clock.
    ("a pull_request trigger", lambda t: t.replace("  push:\n", "  pull_request:\n    types: [opened]\n  push:\n", 1)),
    ("a pull_request_target trigger", lambda t: t.replace("  push:\n", "  pull_request_target:\n    types: [opened]\n  push:\n", 1)),
    ("the reviewer's verdict waking it", lambda t: t.replace("  push:\n", "  check_run:\n    types: [completed]\n  push:\n", 1)),
    ("a clock", lambda t: t.replace("  push:\n", "  schedule:\n    - cron: '0 * * * *'\n  push:\n", 1)),
    ("a push of any branch", lambda t: t.replace("    branches: [main]\n", "", 1)),
    ("a push of anything on main", lambda t: t.replace("    paths:\n      - board/**\n      - .github/workflows/build-board.yml\n", "", 1)),
    ("a push of a page beside the Roadmap's code", lambda t: t.replace("      - board/**\n", "      - board/**\n      - library/**\n", 1)),
    ("the job let run from any branch", lambda t: t.replace("    if: github.ref == 'refs/heads/main'\n", "", 1)),
    ("the App's key carried", lambda t: t.replace("          ROADMAP_READ_TOKEN: ${{ secrets.ROADMAP_READ_TOKEN }}\n", "          ROADMAP_READ_TOKEN: ${{ secrets.ROADMAP_READ_TOKEN }}\n          APP_KEY: ${{ secrets.REVIEWER_APP_KEY }}\n", 1)),
    ("a product read here", lambda t: t.replace("      - name: Lay out the frame\n", "      - run: curl -sS --max-time 20 https://api.github.com/repos/Adonis80/myst/contents/roadmap.json\n      - name: Lay out the frame\n", 1)),
    ("the spend read here", lambda t: t.replace("      - name: Lay out the frame\n", "      - run: curl -sS --max-time 20 https://openrouter.ai/api/v1/activity\n      - name: Lay out the frame\n", 1)),
    ("the Roadmap rendered into the log", lambda t: t.replace('          cp board/build.py "$site/api/build.py"\n', '          cp board/build.py "$site/api/build.py"\n          python3 board/build.py --selftest\n', 1)),
    ("an artifact uploaded", lambda t: t.replace("      - name: Lay out the frame\n", "      - uses: actions/upload-artifact@v4\n        with:\n          path: ${{ runner.temp }}\n      - name: Lay out the frame\n", 1)),
    ("a write permission", lambda t: t.replace("  contents: read\n", "  contents: read\n  statuses: write\n", 1)),
    ("the pull request's head checked out", lambda t: t.replace("          persist-credentials: false\n", "          persist-credentials: false\n          ref: ${{ github.event.pull_request.head.sha }}\n", 1)),
    ("a pull request fetched", lambda t: t.replace("      - name: Lay out the frame\n", "      - run: git fetch origin pull/1/head\n      - name: Lay out the frame\n", 1)),
    ("the function never smoked", lambda t: t.replace("for p in / /index.html /api/build; do", "for p in / /index.html; do", 1)),
    ("a run summary written", lambda t: t.replace('          echo "the frame:', '          echo "laid out" >> "$GITHUB_STEP_SUMMARY"\n          echo "the frame:', 1)),
    ("the build left out of the fingerprint", lambda t: t.replace("h=$(cat board/build.py board/middleware.js", "h=$(cat board/middleware.js", 1)),
    ("a stale fingerprint deployed with", lambda t: t.replace("BOARD_HASH: ${{ steps.frame.outputs.board_hash }}", "BOARD_HASH: ${{ steps.clock.outputs.started }}", 1)),
    ("the build left off the deployment", lambda t: t.replace('{file: "api/build.py", data: $build}, ', "", 1)),
    ("a frame deployed with no read key", lambda t: t.replace('if [ -z "${ROADMAP_READ_TOKEN:-}" ]; then', "if false; then", 1)),
    ("a key sent on the command line", lambda t: t.replace('-d @"$RUNNER_TEMP/key.json"', '-d "$(cat "$RUNNER_TEMP/key.json")"', 1)),
    ("a key stored where the host gives it back", lambda t: t.replace('type: "sensitive"', 'type: "encrypted"', 1)),
    ("a key the host refused taken as stored", lambda t: t.replace('[[ "$code" =~ ^2 ]] || { echo "::error::KEY NOT STORED', 'true || { echo "::error::KEY NOT STORED', 1)),
    ("the keys stored after the frame is made", lambda t: _moved_lines(t, "          # THE FUNCTION'S KEYS (#222)", "          done\n", "          phase=building\n")),
    ("a live frame kept unsmoked", lambda t: t.replace('if [ "$was" = "$want" ] && gated "$DOMAIN" pin; then', 'if [ "$was" = "$want" ]; then', 1)),
    ("a dispatch passed over too", lambda t: t.replace('if [ "$GITHUB_EVENT_NAME" != workflow_dispatch ]; then\n            was=', "if true; then\n            was=", 1)),
    # His ask, 15 October 2026: no deploy once the account has made 60 in 24 hours.
    ("the ceiling raised to the host's own", lambda t: t.replace('if [ "$used" -ge 60 ]; then', 'if [ "$used" -ge 100 ]; then', 1)),
    ("the ceiling never asked", lambda t: t.replace('if [ "$used" -ge 60 ]; then', "if false; then", 1)),
    ("the ceiling held on an event alone", lambda t: t.replace('if [ "$used" -ge 60 ]; then', 'if [ "$GITHUB_EVENT_NAME" != workflow_dispatch ] && [ "$used" -ge 60 ]; then', 1)),
    ("an uncounted day deployed", lambda t: t.replace('[[ "$used" =~ ^[0-9]+$ ]] ||', "true ||", 1)),
    ("a page too short to reach the ceiling", lambda t: t.replace("&since=$since&limit=100", "&since=$since&limit=20", 1)),
    ("a leaking Roadmap left live at the ceiling", lambda t: t.replace('if [ "$leak" -ne 2 ]; then', "if true; then", 1)),
    ("the domain unsmoked at the ceiling", lambda t: t.replace('[ "$TARGET" != production ] || gated "$DOMAIN" pin || leak=$?', "true", 1)),
    ("the count printed", lambda t: t.replace("under the ceiling of 60", "$used, under the ceiling of 60", 1)),
    ("a preview passing over the ceiling", lambda t: t.replace('[ "$TARGET" != production ] || gated "$DOMAIN" pin', 'gated "$DOMAIN" pin', 1)),
    ("the Roadmap's own deployments taken for another project's", lambda t: t.replace('.name != "juku-build-board") then', '.name == "juku-build-board") then', 1)),
    # His ruling, 17 October 2026: old previews deleted once served, and nothing kept deleted.
    ("no old preview deleted after a live copy", lambda t: t.replace('it shows the live site until the next preview"; fi\n              fi\n              tidy || true\n', 'it shows the live site until the next preview"; fi\n              fi\n', 1)),
    ("no old preview deleted on an unchanged Roadmap", lambda t: t.replace('Nothing is deployed."\n              tidy || true\n', 'Nothing is deployed."\n', 1)),
    ("old previews deleted before the domain is confirmed", lambda t: t.replace("          phase=promoted\n", "          phase=promoted\n          tidy || true\n", 1)),
    ("the two hours in flight not kept", lambda t: t.replace("local fresh=$(( ($(date +%s) - 7200) * 1000 ))", "local fresh=$(( $(date +%s) * 1000 ))", 1)),
    ("the fixed name's preview not kept", lambda t: t.replace('kept "what $NEXT serves"', 'true "what $NEXT serves"', 1)),
    ("the preview just copied not kept", lambda t: t.replace('            [ -z "${id:-}" ] || kept "the preview just copied" "$id" || return 0\n', "", 1)),
    ("a keep unread taken as nothing to keep", lambda t: t.replace('could not be read, so no preview is deleted"; return 1; }', 'could not be read"; return 0; }', 1)),
    ("what a kept one was copied from not kept", lambda t: t.replace('*) keep="$keep $o"; echo "kept: what $k was copied from', '*) echo "kept: what $k was copied from', 1)),
    ("a production row deleted", lambda t: t.replace('(.name == "juku-build-board") and ((.target // "preview") == "preview") and ', '(.name == "juku-build-board") and ', 1)),
    ("a preview still building deleted", lambda t: t.replace('["READY", "ERROR", "CANCELED", "BLOCKED"] | index($s)', "true", 1)),
    ("one page of previews alone", lambda t: t.replace('[[ "$until" =~ ^[0-9]+$ ]] || break\n              [ "$pages" -lt 50 ]', 'break\n              [ "$pages" -lt 50 ]', 1)),
    ("an unreadable page taken as an empty one", lambda t: t.replace("""printf '%s' "$page" | jq -e '.deployments | type == "array"' >/dev/null 2>&1 \\""", "true \\", 1)),
    ("deleted before the list is printed", lambda t: t.replace('            for k in $old; do echo "to delete: $k"; done\n', "", 1)),
    ("a kept one unread taken as no copy", lambda t: t.replace('could not be read, so no preview is deleted"; return 0; }\n              c=$(printf', 'could not be read"; continue; }\n              c=$(printf', 1)),
    ("no deadline on reading the previews", lambda t: t.replace('[ "$(date +%s)" -lt "$stop" ] || { echo "::warning::out of time reading', 'true || { echo "::warning::out of time reading', 1)),
    ("a preview listed twice deleted twice", lambda t: t.replace('case " $keep $old " in *" $k "*) continue ;; esac', 'case " $keep " in *" $k "*) continue ;; esac', 1)),
    ("no deadline on the deletes", lambda t: t.replace('[ "$(date +%s)" -lt "$stop" ] || { echo "::warning::out of time: $((', 'true || { echo "::warning::out of time: $((', 1)),
    ("a copy's unnamed source deleted", lambda t: t.replace("\n                  and (.created as $t | all($w[]; $t > . or $t < . - 900000)))", ")", 1)),
    ("a kept one's unread time taken as none", lambda t: t.replace('[[ "$c" =~ ^[0-9]+$ ]] || { echo "::warning::when $k was made could not be read, so no preview is deleted"; return 0; }', 'true', 1)),
    ("another project's preview deleted", lambda t: t.replace('select((.name == "juku-build-board") and ', "select(", 1)),
    ("a row with no time taken as old", lambda t: t.replace(' and ((.created | type) == "number") and (.created < $f)\n', ' and (.created < $f)\n', 1)),
    ("the host's slow-down ignored", lambda t: t.replace('elif [ "$code" = 429 ]; then echo "::warning::the host asked', 'elif false; then echo "::warning::the host asked', 1)),
    ("a refused delete counted as done", lambda t: t.replace('if [[ "$code" =~ ^2 ]]; then gone=$((gone + 1)); echo "deleted: $k"', 'if true; then gone=$((gone + 1)); echo "deleted: $k"', 1)),
    ("old previews able to turn the run red", lambda t: t.replace('Nothing is deployed."\n              tidy || true\n', 'Nothing is deployed."\n              tidy\n              false\n', 1)),
    ("the day's older deployments taken for its own", lambda t: t.replace('any(.deployments[]; .created >= $s and', "any(.deployments[];", 1)),
    ("a week counted as the day", lambda t: t.replace("since=$(( ($(date +%s) - 86400) * 1000 ))", "since=$(( ($(date +%s) - 604800) * 1000 ))", 1)),
)


# Each loosening of board/build.py's reads that the check above must refuse (#222).
BUILD_LOOSENINGS = (
    ("another App's check run kept", lambda t: t.replace('(r.get("app") or {}).get("id") == REVIEWER_APP_ID and', "", 1)),
    ("a check run on another head kept", lambda t: t.replace(' and r.get("head_sha") == sha', "", 1)),
    ("a check run of another name kept", lambda t: t.replace('r.get("name") == REVIEWER_CHECK and ', "", 1)),
    ("another App's check runs asked for", lambda t: t.replace("REVIEWER_APP_ID = %d " % REVIEWER_APP_ID, "REVIEWER_APP_ID = 15368 ", 1)),
    ("a fork's pull request read", lambda t: t.replace('.get("full_name") == RULEBOOK_REPO', '.get("full_name") is not None', 1)),
    ("OpenRouter's keys asked", lambda t: t.replace('SPEND_URL = "https://openrouter.ai/api/v1/activity"', 'SPEND_URL = "https://openrouter.ai/api/v1/keys"', 1)),
    ("a second OpenRouter read", lambda t: t.replace("GITHUB = ", 'CREDITS = "https://openrouter.ai/api/v1/credits"\nGITHUB = ', 1)),
    ("the redirect guard beside the default", lambda t: t.replace("class _Stay(urllib.request.HTTPRedirectHandler):", "class _Stay(urllib.request.BaseHandler):", 1)),
    ("a redirect followed", lambda t: t.replace("_OPEN = urllib.request.build_opener(_Stay)", "_OPEN = urllib.request.build_opener()", 1)),
    ("a redirect let through", lambda t: t.replace("    def redirect_request(self, *args, **kwargs):\n        return None\n", "    def redirect_request(self, *args, **kwargs):\n        return super().redirect_request(*args, **kwargs)\n", 1)),
    ("a request that sends more than a GET", lambda t: t.replace("urllib.request.Request(url, headers=head)", 'urllib.request.Request(url, headers=head, method="POST")', 1)),
    ("a request with a body", lambda t: t.replace("urllib.request.Request(url, headers=head)", "urllib.request.Request(url, headers=head, data=b'')", 1)),
    ("a second way out", lambda t: t.replace("MISSED = (", 'urllib.request.urlopen("https://example.com/", timeout=1) if False else None\nMISSED = (', 1)),
    ("a request with no time limit", lambda t: t.replace(", timeout=READ_SECONDS)", ")", 1)),
    ("another GitHub host", lambda t: t.replace('GITHUB = "https://api.github.com"', 'GITHUB = "https://github.example.com"', 1)),
    ("a product not on the map", lambda t: t.replace('("Adonis80/fixed", "Fixed"))', '("Adonis80/fixed", "Fixed"), ("Adonis80/elsewhere", "Elsewhere"))', 1)),
    ("a product on the map left out", lambda t: t.replace(',\n            ("Adonis80/fixed", "Fixed"))', ")", 1)),
    ("a row the reads do not name", lambda t: t.replace('("Adonis80/fixed", "Fixed"))', '("Adonis80/fixed", "Fixed Two"))', 1)),
    ("the spend key sent to GitHub", lambda t: t.replace('token = env.get("ROADMAP_READ_TOKEN")', 'token = env.get("OPENROUTER_KEY")', 1)),
    ("GitHub's key sent to OpenRouter", lambda t: t.replace('read_spend, get, env.get("OPENROUTER_KEY")', 'read_spend, get, env.get("ROADMAP_READ_TOKEN")', 1)),
    ("the Roadmap's mark taken off, so a leak is missed", lambda t: t.replace("<body data-board>", "<body>")),
)


def _moved_lines(text, start, end, before):
    """`text` with the block from `start` to the first `end` after it moved to just before `before`."""
    i = text.find(start)
    j = text.find(end, i) + len(end) if i >= 0 else -1
    if i < 0 or j < len(end):
        return text
    block, rest = text[i:j], text[:i] + text[j:]
    k = rest.find(before)
    return text if k < 0 else rest[:k] + block + rest[k:]


def _check_board_loosenings():
    """build-board.yml as it stands passes; each loosening of it is refused."""
    try:
        text = _read(BOARD_WORKFLOW)
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    bad = _check_board_wiring(board=text)
    if bad:
        return bad
    changes = [(what, loosen(text)) for what, loosen in BOARD_LOOSENINGS]
    said = iter(fanned([functools.partial(_check_board_wiring, board=c, quiet=True) for _, c in changes if c != text]))
    for what, changed in changes:
        if changed == text:
            print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against the "
                  "file as it stands, or it proves nothing" % (what, BOARD_WORKFLOW))
            bad += 1
        elif not next(said):
            print("  wiring: %s with %s passes the Roadmap's hold — the guard for it is gone"
                  % (BOARD_WORKFLOW, what))
            bad += 1
    try:
        build = _read("board/build.py")
    except OSError as e:
        print("  wiring: %s" % e)
        return bad + 1
    changes = [(what, loosen(build)) for what, loosen in BUILD_LOOSENINGS]
    said = iter(fanned([functools.partial(_check_board_wiring, build=c, quiet=True) for _, c in changes if c != build]))
    for what, changed in changes:
        if changed == build:
            print("  wiring: the loosening '%s' no longer applies to board/build.py — rewrite it against the "
                  "file as it stands, or it proves nothing" % what)
            bad += 1
        elif not next(said):
            print("  wiring: board/build.py with %s passes the Roadmap's hold — the guard for it is gone" % what)
            bad += 1
    if not bad:
        print("ok: each of %d loosenings of %s and %d of board/build.py's reads was applied to the real file and refused"
              % (len(BOARD_LOOSENINGS), BOARD_WORKFLOW, len(BUILD_LOOSENINGS)))
    return bad

def _check_product_loosenings():
    """Every loosening above must turn the product wiring red, and none may miss."""
    try:
        product = _read(PRODUCT_WORKFLOW)
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    bad = 0
    changes = [(what, loosen(product)) for what, loosen in PRODUCT_LOOSENINGS]
    said = iter(fanned([functools.partial(_check_product_wiring, product=c, quiet=True)
                        for _, c in changes if c != product]))
    for what, changed in changes:
        if changed == product:
            print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against the "
                  "file as it stands, or it proves nothing" % (what, PRODUCT_WORKFLOW))
            bad += 1
        elif next(said) == 0:
            print("  wiring: %s with %s passes the check — the guard for it is gone"
                  % (PRODUCT_WORKFLOW, what))
            bad += 1
    if not bad:
        print("ok: each of %d loosenings of %s was applied to the real file and refused"
              % (len(PRODUCT_LOOSENINGS), PRODUCT_WORKFLOW))
    return bad


# THE NEW STEPS' SHELL, RUN. The pins above hold what the workflow says; they cannot
# say whether it works, and the first draft of the head step did not: jq's `//`
# treats false as absent, so a pull request that was not a draft read as no answer
# and every read was refused. That is a bug no line-for-line match can see. So the
# two steps that decide whether a read is paid for are RUN, here, against a `curl`
# that answers from a table, as the wake is run against a `gh` that fails on cue.
# Each case is a state the product's pull request can be in; each must come out as
# the rules say, and none may print a word the product holds.
STUB_CURL = r"""#!/usr/bin/env python3
import json, os, re, sys
args = sys.argv[1:]
fail = any(a.startswith("-") and not a.startswith("--") and "f" in a[1:] for a in args)
url = next(a for a in args if a.startswith("https://"))
for pattern, status, body in json.load(open(os.environ["STUB_ROUTES"])):
    if re.search(pattern, url):
        break
else:
    sys.stderr.write("the stub does not recognise: " + url + "\n")
    sys.exit(97)
if fail and status >= 400:
    sys.exit(22)
out = args[args.index("-o") + 1] if "-o" in args else None
(open(out, "w") if out else sys.stdout).write(json.dumps(body))
"""
RUN_HEAD, RUN_STEP = "c" * 40, "d" * 40
RUN_SECRET = "SECRET-PRODUCT-WORDS"
HEAD_STEP = "The commit asked for is the head"
READY_STEP = "Ready, checked, and not yet read"


def _step_script(text, name):
    """The shell of the named step, dedented, or None if it has none or holds a ${{ }}."""
    span = _step_span(text, name)
    if not span:
        return None
    body = text[span[0]:span[1]].splitlines()
    start = next((n for n, l in enumerate(body) if re.match(r"^\s*run:\s*\|\s*$", l)), None)
    if start is None:
        return None
    indent = len(body[start]) - len(body[start].lstrip())
    out = []
    for l in body[start + 1:]:
        if l.strip() and (len(l) - len(l.lstrip())) <= indent:
            break
        out.append(l[indent + 2:] if l.strip() else "")
    script = "\n".join(out)
    return None if "${{" in script else script


def _run_steps(script, routes, env):
    """(exit status, everything it printed) for one step against a table of answers."""
    with tempfile.TemporaryDirectory() as d:
        binned = os.path.join(d, "bin")
        os.mkdir(binned)
        with open(os.path.join(binned, "curl"), "w", encoding="utf-8") as f:
            f.write(STUB_CURL)
        os.chmod(os.path.join(binned, "curl"), 0o755)
        table = os.path.join(d, "routes.json")
        with open(table, "w", encoding="utf-8") as f:
            json.dump(routes, f)
        temp = os.path.join(d, "tmp")
        os.mkdir(temp)
        e = dict(os.environ)
        e.update({"PATH": binned + os.pathsep + os.environ.get("PATH", ""), "STUB_ROUTES": table,
                  "RUNNER_TEMP": temp, "GITHUB_OUTPUT": os.path.join(d, "out"), "TOKEN": "not-a-token",
                  "REPO": "Adonis80/zed", "PR": "7", "SHA": RUN_HEAD, "REVIEWER_APP_ID": str(REVIEWER_APP_ID),
                  "AGAIN": "false"})
        e.update(env)
        try:
            p = subprocess.run(["bash", "-c", script], env=e, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError) as exc:
            return None, "could not be run (%s)" % exc
        return p.returncode, p.stdout + p.stderr


def _stamp_ago(minutes):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 60 * minutes))


def _preflight_cases(reads):
    """[(what, step, routes, env, should pass)], built from the rules module's own shapes."""
    head, beneath = RUN_HEAD, RUN_STEP
    mark = "%s\n\nReview-Ready: yes\nReview-Parent: %s\n" % (RUN_SECRET, beneath)
    marked = reads._commit(mark, sha=head)
    below = reads._commit("x", sha=beneath, parents=())
    below["parents"] = []
    marked["parents"] = [{"sha": beneath}]

    def run(name="juku-reviewer", app=REVIEWER_APP_ID, status="completed", conclusion="success", ago=5, sha=head):
        return {"name": name, "app": {"id": app}, "head_sha": sha, "status": status,
                "conclusion": conclusion, "started_at": _stamp_ago(ago)}

    def routes(commit=marked, parent=below, verify=None, read=None, read_latest=None, status=200,
               parent_status=200, checks=None):
        return [
            (r"/commits/%s$" % head, status, commit),
            (r"/commits/%s$" % beneath, parent_status, parent),
            (r"check_name=checks&filter=all&per_page=100$", 200,
             {"check_runs": [] if checks is None else checks}),
            (r"check_name=verify&filter=all&per_page=100$", 200,
             {"check_runs": [run(name="verify")] if verify is None else verify}),
            (r"check_name=juku-reviewer&app_id=%d&filter=all&per_page=100$" % REVIEWER_APP_ID, 200,
             {"check_runs": [] if read is None else read}),
            # What the same question gets without `filter=all`: only the newest run of that name.
            (r"check_name=juku-reviewer&app_id=%d&per_page=100$" % REVIEWER_APP_ID, 200,
             {"check_runs": [] if read_latest is None else read_latest}),
        ]

    def pr(**kw):
        body = {"state": "open", "draft": False, "title": RUN_SECRET, "head": {"sha": head, "repo": {"full_name": "Adonis80/zed"}},
                "base": {"repo": {"default_branch": "main"}}}
        for k, v in kw.items():
            if v is None:
                body.pop(k, None)
            else:
                body[k] = v
        return [(r"/pulls/7$", 200, body)]

    P, H = READY_STEP, HEAD_STEP
    Q, L = "What was asked", "A product this rulebook lists"
    lost = run(status="in_progress", conclusion=None, ago=90)
    going = run(status="in_progress", conclusion=None, ago=3)
    hidden = [run(conclusion="neutral", ago=2), run(conclusion="success", ago=30)]
    return [
        ("a product, a pull request and a commit named as they should be", Q, [], {}, True),
        ("a product of another owner", Q, [], {"REPO": "Evil/zed"}, False),
        ("a product named with a path", Q, [], {"REPO": "Adonis80/zed/../x"}, False),
        ("no product", Q, [], {"REPO": ""}, False),
        ("a pull request numbered 0", Q, [], {"PR": "0"}, False),
        ("a pull request numbered with a leading zero", Q, [], {"PR": "07"}, False),
        ("a pull request named in words", Q, [], {"PR": "latest"}, False),
        ("a commit named by its first seven characters", Q, [], {"SHA": RUN_HEAD[:7]}, False),
        ("a commit in capitals", Q, [], {"SHA": RUN_HEAD.upper()}, False),
        ("again said as maybe", Q, [], {"AGAIN": "maybe"}, False),
        ("again said as true", Q, [], {"AGAIN": "true"}, True),
        ("a product the README lists", L, [], {"REPO": "Adonis80/Hemz-OS"}, True),
        ("a product the README does not list", L, [], {"REPO": "Adonis80/not-a-product"}, False),
        ("a listed product named in other letters", L, [], {"REPO": "Adonis80/hemz-os"}, False),
        ("a pull request that is open and not a draft", H, pr(), {}, True),
        ("a draft, read like any other since its mark says ready", H, pr(draft=True), {}, True),
        ("a pull request with no draft field", H, pr(draft=None), {}, True),
        ("a closed pull request", H, pr(state="closed"), {}, False),
        ("a head that moved", H, pr(head={"sha": "f" * 40, "repo": {"full_name": "Adonis80/zed"}}), {}, False),
        ("a fork's head", H, pr(head={"sha": head, "repo": {"full_name": "Evil/zed"}}), {}, False),
        ("a pull request GitHub cannot find", H, [(r"/pulls/7$", 404, {"message": "Not Found"})], {}, False),
        ("a ready commit with its own check passed and no read", P, routes(), {}, True),
        ("a head that is no ready mark", P, routes(commit=reads._commit(RUN_SECRET, sha=head, parents=(beneath,))), {}, False),
        ("a ready mark that changed files", P, routes(commit=dict(marked, commit=dict(marked["commit"], tree={"sha": "other"}))), {}, False),
        # A second round: the first mark was read and left findings, a fix followed, and the
        # new mark names the fix. The first mark is still in the history; nothing asks.
        ("a second round: an earlier mark was read, then a fix, then a new mark", P,
         routes(parent=reads._commit("a fix", sha=beneath, parents=("e" * 40,)),
                read=[run(conclusion="failure", sha="e" * 40)]), {}, True),
        ("its own check never run", P, routes(verify=[]), {}, False),
        ("its own check failed", P, routes(verify=[run(name="verify", conclusion="failure")]), {}, False),
        # A read at the mark (his go of 19 November 2026) is only for a product reads.EARLY names,
        # Hemz OS: its mark is read with no check passed or begun, and not once one has failed;
        # any other waits for its verify (#299's read).
        ("Hemz OS: its quick checks passed, verify still running", P,
         routes(checks=[run(name="checks", ago=9)], verify=[run(name="verify", status="in_progress", conclusion=None, ago=8)]),
         {"REPO": "Adonis80/Hemz-OS"}, True),
        ("Hemz OS: read at the mark, no check begun", P, routes(verify=[]), {"REPO": "Adonis80/Hemz-OS"}, True),
        ("Hemz OS: read at the mark, its checks and verify still running", P,
         routes(checks=[run(name="checks", status="in_progress", conclusion=None, ago=1)],
                verify=[run(name="verify", status="in_progress", conclusion=None, ago=1)]), {"REPO": "Adonis80/Hemz-OS"}, True),
        ("Hemz OS: its quick checks failed, verify not begun", P,
         routes(checks=[run(name="checks", conclusion="failure", ago=1)], verify=[]), {"REPO": "Adonis80/Hemz-OS"}, False),
        ("Hemz OS: its verify failed", P, routes(verify=[run(name="verify", conclusion="failure")]), {"REPO": "Adonis80/Hemz-OS"}, False),
        ("its quick checks passed, verify still running, its gate not named", P,
         routes(checks=[run(name="checks", ago=9)], verify=[run(name="verify", status="in_progress", conclusion=None, ago=8)]), {}, False),
        ("its quick checks passed, verify failed", P,
         routes(checks=[run(name="checks", ago=30)], verify=[run(name="verify", conclusion="failure", ago=9)]), {}, False),
        ("its quick checks failed, verify not begun", P, routes(checks=[run(name="checks", conclusion="failure", ago=9)], verify=[]), {}, False),
        ("a clean read already on it", P, routes(read=[run()]), {}, False),
        ("findings already on it", P, routes(read=[run(conclusion="failure")]), {}, False),
        ("a read in progress", P, routes(read=[going]), {}, False),
        ("a read in progress, asked again", P, routes(read=[going]), {"AGAIN": "true"}, False),
        ("a read that ended without a verdict", P, routes(read=[run(conclusion="neutral")]), {}, False),
        ("a read that ended without a verdict, asked again", P, routes(read=[run(conclusion="neutral")]), {"AGAIN": "true"}, True),
        ("a read lost past the hour", P, routes(read=[lost]), {}, False),
        ("a read lost past the hour, asked again", P, routes(read=[lost]), {"AGAIN": "true"}, True),
        ("a verdict hidden behind a newer run with none, asked again", P,
         routes(read=hidden, read_latest=[hidden[0]]), {"AGAIN": "true"}, False),
        ("a commit GitHub cannot find", P, routes(status=404), {}, False),
        ("the commit beneath it gone", P, routes(parent_status=404), {}, False),
    ]


def _check_preflight_run(product=None, quiet=False):
    """The head step and the ready step, run against a table of answers."""
    say = (lambda *a: None) if quiet else print
    try:
        product = _read(PRODUCT_WORKFLOW) if product is None else product
        reads = _reads()
    except OSError as e:
        say("  wiring: %s" % e)
        return 1
    bad = 0
    for what, step, routes, env, ok in _preflight_cases(reads):
        script = _step_script(product, step)
        if script is None:
            say("  wiring: %s has no `%s` step this build can run" % (PRODUCT_WORKFLOW, step))
            return bad + 1
        code, printed = _run_steps(script, routes, env)
        if code is None or code == 97:
            say("  wiring: %s, `%s`, %s: asked GitHub for something the table does not hold (%s)"
                % (PRODUCT_WORKFLOW, step, what, printed.strip().splitlines()[-1:] or "?"))
            bad += 1
        elif (code == 0) != ok:
            say("  wiring: %s, `%s`, %s: came out %s where it must come out %s"
                % (PRODUCT_WORKFLOW, step, what, "green" if code == 0 else "red", "green" if ok else "red"))
            bad += 1
        elif RUN_SECRET in printed:
            say("  wiring: %s, `%s`, %s: printed words the product holds into a public log" % (PRODUCT_WORKFLOW, step, what))
            bad += 1
    if not bad:
        say("ok: the four steps that decide whether a read is paid for were run on %d states (what was typed "
            "wrong, a product the README does not list, a draft, a closed or moved head, a fork, no mark, a "
            "mark that changed files, a second round above an earlier mark, no passing check of its own, a "
            "clean or failing read, a read going, ended or lost, a verdict hidden behind a newer run), came "
            "out as the rules say in each, and printed nothing the product holds" % len(_preflight_cases(reads)))
    return bad


# Each reintroduces a fault the cases above must see, in the shell itself.
PREFLIGHT_LOOSENINGS = (
    ("a moved head let through", lambda t: t.replace('[ "$head" = "$SHA" ]', "true", 1)),
    ("a fork let through", lambda t: t.replace('[ "$from" = "$REPO" ]', "true", 1)),
    ("the ready mark never asked", lambda t: t.replace("product-reads/reads.py ready", "true", 1)),
    ("the product's own check never asked", lambda t: t.replace("product-reads/reads.py verify", "true", 1)),
    ("every product read at the mark", lambda t: t.replace('verify "$REPO" "$t/checks.json"', 'verify Adonis80/Hemz-OS "$t/checks.json"', 1)),
    ("whether it was read never asked", lambda t: t.replace("product-reads/reads.py state", "true", 2)),
    ("the latest run of a name only", lambda t: t.replace("&filter=all&per_page=100\" > \"$t/read.json\"", "&per_page=100\" > \"$t/read.json\"", 1)),
    ("a failed answer taken for an answer", lambda t: t.replace("curl -fsS", "curl -sS", 1)),
    ("`again` ignored", lambda t: t.replace('if [ "$AGAIN" = "true" ]; then', "if false; then", 1)),
    ("`again` always on", lambda t: t.replace('if [ "$AGAIN" = "true" ]; then', "if true; then", 1)),
    ("the pull request's earlier commits asked about again", lambda t: t.replace(
        '          api "commits/$parent" > "$t/parent.json"\n',
        '          api "commits/$parent" > "$t/parent.json"\n          api "pulls/$PR/commits?per_page=100&page=1" > "$t/earlier.json"\n', 1)),
    ("another owner's product let through", lambda t: re.sub(r'^( +)\[\[ "\$REPO" =~ [^\n]*\n', r'\1true\n', t, count=1, flags=re.M)),
    ("a pull request named in words let through", lambda t: t.replace('[[ "$PR" =~ ^[1-9][0-9]{0,6}$ ]]', "true", 1)),
    ("a short commit let through", lambda t: t.replace('[[ "$SHA" =~ ^[0-9a-f]{40}$ ]]', "true", 1)),
    ("again taken as anything", lambda t: t.replace('[[ "$AGAIN" =~ ^(true|false)$ ]]', "true", 1)),
    ("the README never asked", lambda t: t.replace("product-reads/reads.py product", "true", 1)),
)


def _check_preflight_loosenings():
    """Every loosening above must turn the run of the two steps red, and none may miss."""
    try:
        product = _read(PRODUCT_WORKFLOW)
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    bad = 0
    changes = [(what, loosen(product)) for what, loosen in PREFLIGHT_LOOSENINGS]
    said = iter(fanned([functools.partial(_check_preflight_run, product=c, quiet=True)
                        for _, c in changes if c != product]))
    for what, changed in changes:
        if changed == product:
            print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against the "
                  "file as it stands, or it proves nothing" % (what, PRODUCT_WORKFLOW))
            bad += 1
        elif next(said) == 0:
            print("  wiring: %s with %s passes the run of its own steps — the case for it is gone"
                  % (PRODUCT_WORKFLOW, what))
            bad += 1
    if not bad:
        print("ok: each of %d faults put back into those four steps was seen by running them"
              % len(PREFLIGHT_LOOSENINGS))
    return bad


# THE ASKER (decision 0013, #148). It starts review-product.yml for every pull
# request of a listed product that is ready to be read, and it holds the App's
# key to look at the products, so it is held as the product reviewer is: behind
# the door, a token for one product at a time with its grant and its reach checked,
# the key kept out of the program that does the asking. And it is the one timer
# under this rulebook, by the Chairman's ruling of 4 October 2026 ("One timer in
# the rulebook only"): exactly one schedule, every ten minutes, beside the person's
# dispatch and nothing else. The loosenings below that add a second clock, a faster
# one or any other trigger, or take the clock away, are what keep it that one.
ASK_WORKFLOW = ".github/workflows/ask-product-reads.yml"
ASK_SCOPE = ("body=$(jq -cn --arg r \"${REPO#*/}\" '{repositories: [$r], permissions: {contents: \"read\", "
             "pull_requests: \"read\", checks: \"read\"}}')")
ASK_GRANT = "want='{\"checks\":\"read\",\"contents\":\"read\",\"pull_requests\":\"read\"}'"
ASK_REVOKE = ("revoke() { [ -z \"$tok\" ] || curl -sS --max-time 20 -o /dev/null -X DELETE -H \"Authorization: token $tok\" \\\n"
              "            -H \"Accept: application/vnd.github+json\" \"https://api.github.com/installation/token\" || true; tok=\"\"; }")
ASK_DISPATCH_ENV = "DISPATCH: ${{ github.event_name == 'schedule' && 'true' || inputs.dispatch }}"
# THE RELAY (#202, agreed with the consultant 13 October 2026): an asking run starts its
# own successor at its last look, unless an asking run already waits; a dry run never
# yields or relays; only the relay's own starts count, 12 a UTC day at most.
ASK_RELAY_CAP = 12
ASK_LOOKS_ENV = "LOOKS: ${{ (github.event_name == 'schedule' || (inputs.dispatch && inputs.relay)) && '32' || '1' }}"
ASK_RUN_NAME = ('run-name: "${{ github.event_name == \'schedule\' && \'Ask for product reads: timed\' || !inputs.dispatch && '
                '\'Ask for product reads: dry run\' || inputs.relay && \'Ask for product reads: relay\' || '
                '\'Ask for product reads: asking\' }}"\n')
ASK_WAITING = ('--jq "[.workflow_runs[] | select(.id != $GITHUB_RUN_ID and .head_branch == \\"main\\" and '
               '(.display_title | test(\\"^Ask for product reads: (timed|asking|relay)\\$\\")) and (.status == \\"queued\\" or '
               '.status == \\"pending\\" or .status == \\"waiting\\" or .status == \\"requested\\"))] | length"; }')
ASK_COUNT = ('started=$(timeout 60 gh api --paginate "repos/$GITHUB_REPOSITORY/actions/workflows/ask-product-reads.yml/runs?'
             'event=workflow_dispatch&created=%3E%3D$day&per_page=100" \\\n'
             '                --jq "[.workflow_runs[] | select(.display_title == \\"Ask for product reads: relay\\" and '
             '.created_at >= \\"$day\\")] | length" | awk \'{ n += $1 } END { print n + 0 }\') || started=""')
ASK_RELAY_START = ('elif timeout 30 gh api -X POST "repos/$GITHUB_REPOSITORY/actions/workflows/ask-product-reads.yml/dispatches" \\\n'
                   '                  -f ref=main -f \'inputs[dispatch]=true\' -f \'inputs[relay]=true\' > /dev/null; then')
ASK_HOLDS = (
    (ASK_SCOPE, "a token scoped to one product with contents, pull requests and checks read alone"),
    (ASK_GRANT, "the grant checked against read alone"),
    (PRODUCT_GRANT[1], "the grant read from GitHub's answer"),
    ('if [ "$granted" != "$want" ]; then', "a grant that is more, or less, refused"),
    ('"https://api.github.com/installation/repositories"', "the token's reach asked of GitHub"),
    ('if [ "$reach" != "$REPO" ]; then', "a token reaching past the one product refused"),
    ('echo "::add-mask::$tok"', "the token masked in the log"),
    ('products=$(python3 -I product-reads/reads.py list README.md) || { echo "::error::the README\'s product list could not be read: $products"; exit 1; }',
     "the products read from the README by the one parser, and why not said when it cannot be read"),
    ('inst=$(curl -sS --max-time 20 -H "Authorization: Bearer $jwt" -H "Accept: application/vnd.github+json" \\\n'
     '              "https://api.github.com/repos/$REPO/installation" | jq -r \'.id // empty\') || inst=""',
     "one product's installation lookup failing without ending the loop"),
    ('reach=$(curl -sS --max-time 20 -H "Authorization: token $tok" -H "Accept: application/vnd.github+json" \\\n'
     '              "https://api.github.com/installation/repositories" | jq -r \'[.repositories[].full_name] | join(",")\') || reach=""',
     "one product's reach lookup failing without ending the loop"),
    ('for REPO in $products; do', "every product the README lists, and no other"),
    ('if [ "$DISPATCH" = "true" ]; then flag="--dispatch"; fi', "an ask only when one was asked for"),
    ('[[ "$DISPATCH" =~ ^(true|false)$ ]] || { echo "::error::dispatch is true or false"; exit 1; }', "dispatch typed true or false"),
    ('env -u APP_KEY -u APP_ID PRODUCT_TOKEN="$tok" REVIEWER_APP_ID="$APP_ID" python3 -I product-reads/ask.py "$REPO" $flag || rc=$?',
     "the App's key and id kept out of the program that asks"),
    ('[ "$rc" -eq 0 ] || failed=1', "one product's trouble remembered"),
    ('[ "$failed" -eq 0 ] || { red=1;', "a red look remembered, and the next look taken"),
    ('\n          done\n          # THE RELAY (#202)', "the relay taken after the last look"),
    (ASK_DISPATCH_ENV, "the choice passed as a variable, a timed run always asking and a person's run asking only if told to"),
    ("GH_TOKEN: ${{ github.token }}", "this repository's own token, for the one dispatch"),
    # THE CLOCK INSIDE THE TICK (9 October 2026): GitHub fired the one schedule 3 to 7
    # hours apart, so a tick that lands looks every ten minutes for about five hours.
    (ASK_LOOKS_ENV, "a timed run and a relay given 32 looks' budget, five hours ten, and a person's run one look"),
    ('[[ "$looks" =~ ^[1-9][0-9]?$ ]] && [ "$looks" -le 32 ] || { echo "::error::looks is 1 to 32"; exit 1; }',
     "the looks bounded, 1 to 32, inside the job's limit"),
    ('            if [ -s "$RUNNER_TEMP/ask-pending" ] && [ "$quick" -lt 120 ]; then nap=60; quick=$((quick + 1)); else nap=600; fi\n',
     "ten minutes between looks, unless a mark is still in its checks, and 120 quick looks in a run at most (#299's read)"),
    ("          quick=0\n", "the quick looks counted from none at the run's start"),
    # THE QUICK LOOK (D, 21 October 2026; as long as the check runs, 2 November 2026): a minute,
    # only after a look that saw a ready mark still in its checks, each spending a minute of the
    # run's own budget, and the note read afresh at every look.
    ("          budget=$(( (looks - 1) * 600 ))\n", "a run's length bounded by its looks, ten minutes each"),
    ("          begun=$(date +%s)\n", "the run's clock started before its first look"),
    ("          elapsed=$(( $(date +%s) - begun ))\n", "the clock read after every look"),
    ("          spent=$(( elapsed > slept ? elapsed : slept ))\n", "the time used counted on the clock, looks included (#299's read)"),
    ('          while [ "$look" -eq 0 ] || [ "$spent" -lt "$budget" ]; do\n', "no look once the budget is spent"),
    ('            [ "$nap" -le $((budget - spent)) ] || nap=$((budget - spent))\n', "the last wait cut to what is left"),
    ("            slept=$((slept + nap))\n", "every wait, quick or not, counted"),
    ('            sleep "$nap"\n', "a wait of the seconds chosen, and no other"),
    ('          : > "$RUNNER_TEMP/ask-pending"\n', "the quick-look note read afresh at every look"),
    ("    timeout-minutes: 340\n", "a job limit past the run's five hours ten and its last look"),
    # THE RELAY (#202): the names the runs wear are the names the shell counts by.
    (ASK_RUN_NAME, "each run named for its mode, timed, dry run, relay or asking"),
    (ASK_WAITING, "only an asking run on main, waiting its turn, counted as one that carries the clock"),
    ('            if [ "$DISPATCH" = "true" ]; then\n              pending=$(waiting) || pending=0\n',
     "a dry run that never yields"),
    ('          if [ "$DISPATCH" = "true" ] && [ "$yielded" -eq 0 ]; then\n', "only an asking run relaying, and not one that yielded"),
    (ASK_COUNT, "the relay's own starts counted from every page of GitHub's list since midnight UTC"),
    ('              if ! [[ "$started" =~ ^[0-9]+$ ]]; then\n                red=1;', "a count that cannot be read refusing the relay, red"),
    ('              elif [ "$started" -ge %d ]; then\n                red=1;' % ASK_RELAY_CAP, "the cap of %d a day refusing the relay, red" % ASK_RELAY_CAP),
    (ASK_RELAY_START, "the one successor started on main, asking, marked a relay"),
    ("                red=1; echo \"::error::relay refused: GitHub would not start", "a start GitHub refused, red"),
    ('\n          fi\n          [ "$red" -eq 0 ]\n', "a job that is red at the end when any look could not look at a product, or the relay was refused"),
)
ASK_ON = 'on:\n  schedule:\n    - cron: "7-59/10 * * * *"\n  workflow_dispatch:\n    inputs:\n'
ASK_PERMISSIONS = "permissions:\n  contents: read\n  actions: write\n"
ASK_CONCURRENCY = ("concurrency:\n  group: ${{ (github.event_name == 'schedule' || inputs.dispatch) && 'ask-product-reads' "
                   "|| 'ask-product-reads-dry' }}\n  cancel-in-progress: false\n")
# The grant and reach are checked before the program that reads a product runs.
ASK_ORDER = (ASK_SCOPE, 'if [ "$granted" != "$want" ]; then', 'if [ "$reach" != "$REPO" ]; then',
             'python3 -I product-reads/ask.py "$REPO" $flag')


def _check_ask_wiring(ask=None, product=None, quiet=False):
    """ask-product-reads.yml, held to the door, one product per token, and one timer."""
    say = (lambda *a: None) if quiet else print
    try:
        ask = _read(ASK_WORKFLOW) if ask is None else ask
        product = _read(PRODUCT_WORKFLOW) if product is None else product
    except OSError as e:
        say("  wiring: %s" % e)
        return 1
    bad = 0

    def fault(what):
        nonlocal bad
        say("  wiring: %s %s" % (ASK_WORKFLOW, what))
        bad += 1

    if triggers(ask) != ["schedule", "workflow_dispatch"]:
        fault("triggers on %s; it must be one schedule and workflow_dispatch and nothing else — never a "
              "branch's own event, and the one timer under this rulebook (his ruling, 4 October 2026)"
              % triggers(ask))
    if ask.count(ASK_ON) != 1 or len(re.findall(r"^\s*-?\s*cron:", ask, re.M)) != 1 \
            or len(re.findall(r"^\s+schedule:", ask, re.M)) != 1:
        fault("must have exactly one schedule, `7-59/10 * * * *`, every ten minutes (`%s`)"
              % ASK_ON.strip().replace("\n", " "))
    if not USES_ENVIRONMENT.search(ask):
        fault("does not run in the `%s` environment, so the App's key is readable from any branch"
              % KEY_ENVIRONMENT)
    for line, what in ASK_HOLDS:
        if line not in ask:
            fault("has lost %s (`%s`)" % (what, line))
    if ask.count(ASK_PERMISSIONS) != 1 or len(re.findall(r"^\s*permissions:", ask, re.M)) != 1:
        fault("must ask for contents read and actions write at the workflow, in one `permissions:` "
              "block and no other: it reads, and it may start the one workflow here")
    if ask.count(ASK_CONCURRENCY) != 1 or len(re.findall(r"^\s*concurrency:", ask, re.M)) != 1:
        fault("must run one asker at a time, never cutting one off: exactly `%s`"
              % ASK_CONCURRENCY.strip().replace("\n", " "))
    at = [ask.find(line) for line in ASK_ORDER]
    runs = [l for l in ask.splitlines() if "product-reads/ask.py" in l and not l.strip().startswith("#")]
    if -1 in at or at != sorted(at) or len(runs) != 1:
        fault("runs the program that asks before its token's grant and reach are checked, or more than "
              "once (%s)" % " < ".join(ASK_ORDER))
    if ask.count("uses: actions/checkout") != 1 or not re.search(
            r"uses: actions/checkout@v4\n\s+with:\n\s+persist-credentials: false", ask):
        fault("must check this repository out once, with no credential left in it")
    if ASK_REVOKE not in ask or len(re.findall(r"^            revoke$", ask, re.M)) != 1 \
            or len(re.findall(r"^              revoke$", ask, re.M)) != 2:
        fault("must revoke a product's token as soon as it has been used, whatever happens (`revoke()`), "
              "after the ask and before each early `continue`")
    held = ask.replace(ASK_REVOKE, "")
    if SWALLOWED.search(held):
        fault("swallows an error (`||` into a message or a true, `set +e`, continue-on-error)")
    if _jwt(ask) is None or _jwt(ask) != _jwt(product):
        fault("signs the App's JWT differently from %s" % PRODUCT_WORKFLOW)
    for n, line in enumerate(ask.splitlines(), 1):
        if "${{ inputs." in line and not PASTED_INPUT.match(line):
            fault("line %d pastes an input into the workflow rather than passing it as a variable" % n)
    if XTRACE.search(ask):
        fault("traces its shell, which prints what it holds into a public log")
    if len(re.findall(r"secrets\.", ask)) != 2 or re.search(r"secrets\.", ask.partition("\n    steps:\n")[0]):
        fault("must name exactly the App's id and key as secrets, and only in the step that mints")
    unbounded = [l.strip() for l in ask.splitlines() if re.search(r"\bcurl\s", l)
                 and not l.strip().startswith("#") and "--max-time" not in l
                 and not l.strip().startswith("-H") and not l.strip().startswith('"https://')]
    if unbounded:
        fault("makes a request with no time limit (`%s`)" % unbounded[0])
    choice = re.search(r"^      dispatch:\n((?:        .*\n)+)", ask, re.M)
    if not choice or "        type: boolean\n" not in choice.group(1) or "        default: false\n" not in choice.group(1):
        fault("must offer `dispatch` as a boolean that is false unless set: by default it only says what it would ask")
    relay = re.search(r"^      relay:\n((?:        .*\n)+)", ask, re.M)
    if not relay or "        type: boolean\n" not in relay.group(1) or "        default: false\n" not in relay.group(1):
        fault("must offer `relay` as a boolean that is false unless set: it marks the asker's own successor, "
              "and only those are counted against the cap (#202)")
    starts = [l for l in ask.splitlines() if not l.strip().startswith("#") and "/dispatches" in l]
    if len(starts) != 1 or "/actions/workflows/ask-product-reads.yml/dispatches" not in starts[0]:
        fault("must start nothing but its own one successor, once (`%s`)" % ASK_RELAY_START.split("\n")[0])
    if [l for l in ask.splitlines() if not l.strip().startswith("#") and re.search(r"\bagain\b", l)]:
        fault("passes `again`; the asker never retries a read that did not finish, only a builder does")
    if not bad:
        say("ok: the asker runs on its one ten-minute timer and when a person starts it, behind the `%s` door, "
            "looking at each product the README lists with a token scoped to it, read alone, its grant and "
            "reach checked, the key kept from the program that asks; a timed run asks, a person's run asks "
            "only if told to, and nothing retries a read that did not finish; each run is named for its mode, a "
            "dry run waits in a group of its own, and the one start it makes is its own successor on main, "
            "marked a relay, under the cap of %d a day" % (KEY_ENVIRONMENT, ASK_RELAY_CAP))
    return bad


ASK_LOOSENINGS = (
    ("a second clock", lambda t: t.replace('    - cron: "7-59/10 * * * *"\n', '    - cron: "7-59/10 * * * *"\n    - cron: "0 * * * *"\n', 1)),
    ("a faster clock", lambda t: t.replace('"7-59/10 * * * *"', '"* * * * *"', 1)),
    ("a slower clock", lambda t: t.replace('"7-59/10 * * * *"', '"0 * * * *"', 1)),
    ("no clock", lambda t: t.replace('  schedule:\n    - cron: "7-59/10 * * * *"\n', "", 1)),
    ("a push", lambda t: t.replace("  workflow_dispatch:\n    inputs:", "  push:\n  workflow_dispatch:\n    inputs:", 1)),
    ("a pull request's own copy", lambda t: t.replace("  workflow_dispatch:\n    inputs:", "  pull_request:\n  workflow_dispatch:\n    inputs:", 1)),
    ("a timed run that only says what it would ask", lambda t: t.replace(ASK_DISPATCH_ENV, "DISPATCH: ${{ inputs.dispatch }}", 1)),
    ("a person's run that always asks", lambda t: t.replace(ASK_DISPATCH_ENV, "DISPATCH: ${{ 'true' }}", 1)),
    ("the door removed", lambda t: t.replace("    environment: reviewer\n", "", 1)),
    ("asking by default", lambda t: t.replace("        default: false\n", "        default: true\n", 1)),
    ("a wider grant wanted", lambda t: t.replace('checks: "read"}}', 'checks: "read", issues: "write"}}', 1)),
    ("a token that writes", lambda t: t.replace('pull_requests: "read"', 'pull_requests: "write"', 1)),
    ("the grant taken on trust", lambda t: t.replace(PRODUCT_GRANT[1], "granted=$want", 1)),
    ("the grant printed, not checked", lambda t: t.replace('if [ "$granted" != "$want" ]; then', "if false; then", 1)),
    ("the reach never asked", lambda t: t.replace('"https://api.github.com/installation/repositories"', '"https://api.github.com/"', 1)),
    ("the reach printed, not checked", lambda t: t.replace('if [ "$reach" != "$REPO" ]; then', "if false; then", 1)),
    ("the token left unmasked", lambda t: t.replace('            echo "::add-mask::$tok"\n', "", 1)),
    ("the key left in the program's hands", lambda t: t.replace("env -u APP_KEY -u APP_ID PRODUCT_TOKEN=", "env PRODUCT_TOKEN=", 1)),
    ("only the id kept back", lambda t: t.replace("env -u APP_KEY -u APP_ID", "env -u APP_KEY", 1)),
    ("a list kept in the file", lambda t: t.replace('products=$(python3 -I product-reads/reads.py list README.md)', 'products="Adonis80/Hemz-OS"', 1)),
    ("a broken list read as none", lambda t: t.replace('product-reads/reads.py list README.md)', 'product-reads/reads.py list README.md || true)', 1)),
    ("every ask, whatever was chosen", lambda t: t.replace('if [ "$DISPATCH" = "true" ]; then flag="--dispatch"; fi', 'flag="--dispatch"', 1)),
    ("a choice that is not true or false", lambda t: t.replace('[[ "$DISPATCH" =~ ^(true|false)$ ]] || { echo "::error::dispatch is true or false"; exit 1; }', "true", 1)),
    ("a product's trouble forgotten", lambda t: t.replace('[ "$rc" -eq 0 ] || failed=1', "true", 1)),
    ("a red job switched off", lambda t: t.replace('[ "$red" -eq 0 ]\n', 'true\n', 1)),
    ("more than read at the workflow", lambda t: t.replace("  contents: read\n  actions: write\n", "  contents: write\n  actions: write\n", 1)),
    ("a second permissions block", lambda t: t.replace("    timeout-minutes: 340\n", "    timeout-minutes: 340\n    permissions: write-all\n", 1)),
    ("a person's run that keeps looking", lambda t: t.replace("&& '32' || '1' }}", "&& '32' || '32' }}", 1)),
    ("looks a minute apart", lambda t: t.replace("else nap=600; fi", "else nap=60; fi", 1)),
    ("quick looks that spend nothing", lambda t: t.replace("            slept=$((slept + nap))\n", "", 1)),
    ("the looks' own time not counted", lambda t: t.replace("spent=$(( elapsed > slept ? elapsed : slept ))", "spent=$slept", 1)),
    ("the clock never read", lambda t: t.replace("          elapsed=$(( $(date +%s) - begun ))\n", "          elapsed=0\n", 1)),
    ("quick looks without end", lambda t: t.replace('[ "$look" -eq 0 ] || [ "$spent" -lt "$budget" ]', "true", 1)),
    ("a budget past the job's limit", lambda t: t.replace("budget=$(( (looks - 1) * 600 ))", "budget=$(( looks * 1200 ))", 1)),
    ("the last wait not cut", lambda t: t.replace('            [ "$nap" -le $((budget - spent)) ] || nap=$((budget - spent))\n', "", 1)),
    ("a quick look with no mark waiting", lambda t: t.replace('if [ -s "$RUNNER_TEMP/ask-pending" ] && [ "$quick" -lt 120 ]; then nap=60;', 'if [ "$quick" -lt 120 ]; then nap=60;', 1)),
    ("quick looks without a cap", lambda t: t.replace(' && [ "$quick" -lt 120 ]; then nap=60;', "; then nap=60;", 1)),
    ("quick looks never counted", lambda t: t.replace("nap=60; quick=$((quick + 1)); else", "nap=60; else", 1)),
    ("a cap past the run", lambda t: t.replace('[ "$quick" -lt 120 ]', '[ "$quick" -lt 400 ]', 1)),
    ("the quick-look note never cleared", lambda t: t.replace('          : > "$RUNNER_TEMP/ask-pending"\n', "", 1)),
    ("looks without end", lambda t: t.replace(' && [ "$looks" -le 32 ] ||', " ||", 1)),
    ("another group", lambda t: t.replace("&& 'ask-product-reads' ||", "&& 'ask' ||", 1)),
    ("a dry run in the asking group", lambda t: t.replace("|| 'ask-product-reads-dry' }}", "|| 'ask-product-reads' }}", 1)),
    ("a relay looking once", lambda t: t.replace(" || (inputs.dispatch && inputs.relay)) && '32'", ") && '32'", 1)),
    ("a dry run marked a relay looking 32 times", lambda t: t.replace("(inputs.dispatch && inputs.relay)", "inputs.relay", 1)),
    ("a relay run named otherwise", lambda t: t.replace("inputs.relay && 'Ask for product reads: relay'", "inputs.relay && 'Ask for product reads: again'", 1)),
    ("a relay by default", lambda t: t.replace("Counted against the day's cap; a person leaves it off.\n        required: false\n        type: boolean\n        default: false\n",
                                                "Counted against the day's cap; a person leaves it off.\n        required: false\n        type: boolean\n        default: true\n", 1)),
    ("a relay on a branch", lambda t: t.replace("-f ref=main -f 'inputs[dispatch]=true'", "-f ref=\"$GITHUB_REF_NAME\" -f 'inputs[dispatch]=true'", 1)),
    ("a relay that only says", lambda t: t.replace("-f 'inputs[dispatch]=true' -f 'inputs[relay]=true'", "-f 'inputs[dispatch]=false' -f 'inputs[relay]=true'", 1)),
    ("a relay not marked", lambda t: t.replace(" -f 'inputs[relay]=true' > /dev/null", " > /dev/null", 1)),
    ("a higher cap", lambda t: t.replace('[ "$started" -ge 12 ]', '[ "$started" -ge 24 ]', 1)),
    ("a second start", lambda t: t.replace('                echo "relayed: a successor is started',
                                           '                gh api -X POST "repos/$GITHUB_REPOSITORY/actions/workflows/review.yml/dispatches" -f ref=main\n                echo "relayed: a successor is started', 1)),
    ("an asker cut off", lambda t: t.replace("  cancel-in-progress: false\n", "  cancel-in-progress: true\n", 1)),
    ("the JWT's lifetime altered", lambda t: t.replace("$((now + 540))", "$((now + 3600))", 1)),
    ("the token never revoked", lambda t: t.replace("            revoke\n            [ \"$rc\" -eq 0 ] || failed=1", "            [ \"$rc\" -eq 0 ] || failed=1", 1)),
    ("a request with no time limit", lambda t: t.replace('curl -sS --max-time 20 -X POST', 'curl -sS -X POST', 1)),
    ("the shell traced", lambda t: t.replace("set -euo pipefail\n", "set -euxo pipefail\n", 1)),
    ("an input pasted", lambda t: t.replace('echo "::error::dispatch is true or false"', 'echo "${{ inputs.dispatch }}"', 1)),
    ("a credential left in the checkout", lambda t: t.replace("persist-credentials: false", "persist-credentials: true", 1)),
    ("a secret above the steps", lambda t: t.replace("    environment: reviewer\n", "    environment: reviewer\n    env:\n      KEY: ${{ secrets.REVIEWER_APP_KEY }}\n", 1)),
    ("a third secret", lambda t: t.replace("          " + ASK_DISPATCH_ENV + "\n", "          " + ASK_DISPATCH_ENV + "\n          OTHER: ${{ secrets.ANTHROPIC_CONSOLE_API_KEY }}\n", 1)),
    ("the program run before the grant is checked", lambda t: t.replace('echo "::add-mask::$tok"\n', 'echo "::add-mask::$tok"\n            python3 -I product-reads/ask.py "$REPO"\n', 1)),
    ("a retry of a read that did not finish", lambda t: t.replace(' python3 -I product-reads/ask.py "$REPO" $flag', ' python3 -I product-reads/ask.py "$REPO" $flag again', 1)),
)


def _check_ask_loosenings():
    """Every loosening above must turn the asker's wiring red, and none may miss."""
    try:
        ask = _read(ASK_WORKFLOW)
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    bad = 0
    for what, loosen in ASK_LOOSENINGS:
        changed = loosen(ask)
        if changed == ask:
            print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against the "
                  "file as it stands, or it proves nothing" % (what, ASK_WORKFLOW))
            bad += 1
        elif _check_ask_wiring(ask=changed, quiet=True) == 0:
            print("  wiring: %s with %s passes the check — the guard for it is gone" % (ASK_WORKFLOW, what))
            bad += 1
    if not bad:
        print("ok: each of %d loosenings of %s was applied to the real file and refused"
              % (len(ASK_LOOSENINGS), ASK_WORKFLOW))
    return bad


# THE FAILED-READ HANDLING, HELD UNDER THE TIMER (the Chairman's ruling of 4 October
# 2026: the clock is on only after it passes). The timer comes back every ten minutes,
# so the property that matters is that it cannot buy a read twice or retry one that went
# wrong, and that a question GitHub does not answer is a red run. ask.py's selftest runs
# seven timed runs against a made-up product to show it. This holds that selftest to
# account: each fault below is put into a copy of the program and its selftest must go
# red, so the proof cannot be deleted, or worn thin, while the clock stays on.
ASK_PROGRAM_LOOSENINGS = (
    ("a commit asked about again", "ask.py", 'if "Review %s#%s at %s" % (repo, number, sha) in asked:', "if False:"),
    ("an unanswered question left unsaid", "ask.py",
     'trouble.append("#%s: %s" % (number, unanswered))\n                continue', "continue"),
    ("a list of reads already asked, that GitHub would not give, taken as empty", "ask.py",
     'trouble.append(str(unanswered))\n            left["not asked: it could not be told what was asked already"] = len(chosen)\n            chosen = []',
     "asked = set()"),
    ("a garbled answer taken for a rule's refusal", "ask.py",
     "    except reads.Malformed as why:\n        raise Unanswered(str(why))\n", ""),
    ("an unanswered question ending the run green", "ask.py", "    if trouble:\n        raise Trouble(", "    if False:\n        raise Trouble("),
    ("a read that did not finish retried by itself", "reads.py", 'if state == "failed" and not again:', 'if state == "failed" and False:'),
    ("a read already running asked again", "reads.py", 'if state == "running":\n        raise', "if False:\n        raise"),
)


def _ask_selftest_of(sources):
    """The exit status of ask.py's own selftest, run on the given copies in a directory of their own."""
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "product-reads"))
        for name, text in sources.items():
            with open(os.path.join(d, "product-reads", name), "w", encoding="utf-8") as f:
                f.write(text)
        with open(os.path.join(d, "README.md"), "w", encoding="utf-8") as f:
            f.write(_read("README.md"))
        try:
            p = subprocess.run([sys.executable, "-I", os.path.join(d, "product-reads", "ask.py"), "--selftest"],
                               cwd=d, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            return None
        return p.returncode


def _check_ask_program():
    """ask.py's selftest passes, and goes red on each fault that would let the timer ask twice or retry."""
    try:
        sources = {name: _read("product-reads/" + name) for name in ("ask.py", "reads.py")}
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    bad = 0
    if _ask_selftest_of(sources) != 0:
        print("  wiring: product-reads/ask.py's own selftest does not pass on a clean copy, so the failed-read "
              "handling the clock rests on is not shown")
        return 1
    for what, name, old, new in ASK_PROGRAM_LOOSENINGS:
        if sources[name].count(old) != 1:
            print("  wiring: the fault '%s' no longer applies to product-reads/%s — rewrite it against the "
                  "file as it stands, or it proves nothing" % (what, name))
            bad += 1
            continue
        changed = dict(sources)
        changed[name] = sources[name].replace(old, new, 1)
        if _ask_selftest_of(changed) == 0:
            print("  wiring: ask.py's selftest passes with %s — the timed runs no longer prove the failed-read "
                  "handling the clock is on for" % what)
            bad += 1
    if not bad:
        print("ok: ask.py's selftest passes, and goes red on each of %d faults put into a copy (a commit asked "
              "about twice, a question GitHub did not answer left unsaid or read as empty or garbled, a read that "
              "did not finish retried, a read running asked again): the failed-read handling is shown, not claimed"
              % len(ASK_PROGRAM_LOOSENINGS))
    return bad


# THE STARTER KIT (decision 0013, #148): what a new product's repository is given
# so that its gate means what this one means. It is copied there, from one
# reviewed commit, by product-reads/setup.py, so a product does not hold a
# version of the gate that was never read. Held here, so none of the four files
# can drift from the rulebook's own without this build going red:
#   - the gate script gives the verdict this file's `verdict()` gives, on every
#     one-run and every two-run case below, and says what the builder must do;
#   - the wake is the rulebook's wake with two changes and none other, and its
#     shell is run against a `gh` that fails at one call at a time, as the
#     rulebook's is;
#   - the gate and verify workflows have the shape the wake, the ready check and
#     the setup script all assume;
#   - the starter AGENTS.md satisfies the check that ships beside it, and the
#     starter roadmap is one the Roadmap can read.
KIT_DIR = "product-reads/kit/"
KIT_NAMES = ("review-gate.py", "gate.yml", "wake.yml", "verify.yml", "AGENTS.starter.md",
             "roadmap.starter.json")
KIT_WAKE_SHA = ('          sha=$(gh api "repos/$REPO/pulls/$PR" --jq .head.sha)',
                '          sha="$SHA"')
KIT_WAKE_MINE = ("""          mine='select(.name=="check") | select(.event!="issue_comment")'""",
                 """          mine='select(.name=="gate") | select(.event!="issue_comment")'""")
# The wake also re-runs the gate when the product's verify finishes green (his word, 2 November
# 2026: "implement Ideas 1 and 2"): a read may land before the tests do, and the gate waits for both.
KIT_WAKE_IF = ("if: (github.event.check_run.app.id == %d && github.event.check_run.name == '%s') || "
               "(github.event.workflow_run.name == 'verify' && github.event.workflow_run.conclusion == 'success')"
               % (REVIEWER_APP_ID, REVIEWER_CHECK))
KIT_WAKE_VERIFY = "  workflow_run:\n    workflows: [verify]\n    types: [completed]\n"
KIT_WAKE_ENV = ("GH_TOKEN: ${{ github.token }}",
                "SHA: ${{ github.event.check_run.head_sha || github.event.workflow_run.head_sha }}",
                "REPO: ${{ github.repository }}")
KIT_ACTIONS_APP_ID = 15368
KIT_GATE_TESTS = "    if tests(runs, head) != PASSED:\n"
KIT_GATE_RUN = 'python3 review-gate.py "$REPO" "$HEAD_SHA" "$GH_TOKEN"'
# A READY MARK ON A DRAFT IS READ (D, 21 October 2026), so the kit's verify fails no draft.
KIT_VERIFY_TYPES = "    types: [opened, synchronize, reopened, ready_for_review]\n"
KIT_DRAFT_STEP = "A ready mark is not left on a draft"
def _kit_files():
    return dict((n, _read(KIT_DIR + n)) for n in KIT_NAMES)


def _load_text(name, text):
    """A module from source text, so a loosened copy can be run without being written."""
    module = types.ModuleType(name)
    exec(compile(text, name, "exec"), module.__dict__)
    return module


def _kit_runs(head):
    """Every one-run shape worth asking, and (below) every pair of representative ones."""
    other = "b" * 40
    one = []
    for app in (REVIEWER_APP_ID, 15368, None, str(REVIEWER_APP_ID)):
        for name in (REVIEWER_CHECK, "check", "juku-review"):
            for sha in (head, other):
                for status in ("completed", "in_progress", "queued"):
                    for conclusion in ("success", "failure", "neutral", "cancelled", "timed_out",
                                       "skipped", "stale", "action_required", None):
                        run = {"name": name, "head_sha": sha, "status": status, "conclusion": conclusion}
                        if app is not None:
                            run["app"] = {"id": app}
                        one.append(run)
    mine = [{"app": {"id": REVIEWER_APP_ID}, "name": REVIEWER_CHECK, "head_sha": head,
             "status": s, "conclusion": c} for s, c in (("completed", "success"), ("completed", "failure"),
                                                          ("completed", "neutral"), ("in_progress", None))]
    mine += [{"app": {"id": 15368}, "name": REVIEWER_CHECK, "head_sha": head, "status": "completed",
              "conclusion": "failure"}, {"app": {"id": REVIEWER_APP_ID}, "name": REVIEWER_CHECK,
                                         "head_sha": other, "status": "completed", "conclusion": "success"}]
    pairs = [[a, b] for a in mine for b in mine]
    return [[r] for r in one] + pairs + [[]]


def _kit_tests(runs, head):
    """What the kit gate must say of a commit's tests: its latest verify, by GitHub Actions, passed."""
    mine = [r for r in runs if (r.get("app") or {}).get("id") == KIT_ACTIONS_APP_ID
            and r.get("name") == "verify" and r.get("head_sha") == head]
    if not mine:
        return "unpassed"
    last = max(mine, key=lambda r: str(r.get("started_at") or ""))
    return "passed" if (last.get("status"), last.get("conclusion")) == ("completed", "success") else "unpassed"


def _kit_test_runs(head):
    """Every one-run shape of a verify worth asking, and pairs of representative ones in both orders."""
    other, early, late = "b" * 40, "2026-11-02T12:00:00Z", "2026-11-02T12:30:00Z"
    one = []
    for app in (KIT_ACTIONS_APP_ID, REVIEWER_APP_ID, None):
        for name in ("verify", "checks"):
            for sha in (head, other):
                for status in ("completed", "in_progress", "queued"):
                    for conclusion in ("success", "failure", "skipped", "cancelled", None):
                        run = {"name": name, "head_sha": sha, "status": status, "conclusion": conclusion,
                               "started_at": early}
                        if app is not None:
                            run["app"] = {"id": app}
                        one.append(run)
    mine = [{"app": {"id": KIT_ACTIONS_APP_ID}, "name": "verify", "head_sha": head, "status": s, "conclusion": c,
             "started_at": at} for s, c in (("completed", "success"), ("completed", "failure"), ("in_progress", None))
            for at in (early, late)]
    return [[r] for r in one] + [[a, b] for a in mine for b in mine] + [[]]


def _agents_step(verify):
    """The shell script of verify.yml's AGENTS.md step: the python it feeds `python3 -`."""
    m = re.search(r"python3 - <<'PY'\n(.*?)\n\s+PY\n", verify, re.S)
    return textwrap.dedent(m.group(1)) if m else None


def _run_agents_step(script, agents):
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "AGENTS.md"), "w", encoding="utf-8") as f:
            f.write(agents)
        try:
            return subprocess.run([sys.executable, "-I", "-"], input=script, cwd=d, text=True,
                                  capture_output=True, timeout=60).returncode
        except (OSError, subprocess.SubprocessError):
            return None


def _check_kit(kit=None, wake=None, quiet=False, deep=True):
    """product-reads/kit/, held to the rulebook's own gate and wake."""
    say = (lambda *a: None) if quiet else print
    try:
        kit = _kit_files() if kit is None else kit
        wake = _read(WAKE_WORKFLOW) if wake is None else wake
        reads = _reads()
    except OSError as e:
        say("  wiring: %s" % e)
        return 1
    bad = 0

    def fault(what):
        nonlocal bad
        say("  wiring: %s %s" % (KIT_DIR, what))
        bad += 1

    # 1. The gate script: the rulebook's verdict on every case, and its own words.
    head = "a" * 40
    try:
        mod = _load_text("kit_gate", kit["review-gate.py"])
    except Exception as e:  # a kit gate that does not even load is the worst drift
        fault("review-gate.py does not load (%s)" % type(e).__name__)
        mod = None
    if mod is not None:
        if (mod.REVIEWER_APP_ID, mod.REVIEWER_CHECK) != (REVIEWER_APP_ID, REVIEWER_CHECK):
            fault("review-gate.py counts App %s's `%s`, and the rulebook's gate counts App %s's `%s`"
                  % (mod.REVIEWER_APP_ID, mod.REVIEWER_CHECK, REVIEWER_APP_ID, REVIEWER_CHECK))
        words = {FINDINGS: mod.FINDINGS, CLEAN: mod.CLEAN, UNREAD: mod.UNREAD}
        if words != {FINDINGS: "findings", CLEAN: "clean", UNREAD: "unread"}:
            fault("review-gate.py names its three answers otherwise: %s" % words)
        differ = 0
        for runs in _kit_runs(head):
            try:
                if mod.verdict(runs, head) != verdict(runs, head)[0]:
                    differ += 1
            except Exception:
                differ += 1
        if differ:
            fault("review-gate.py differs from this file's verdict() on %d of its cases" % differ)
        for needle in ("Review-Ready: yes", "Review-Parent:"):
            if needle not in mod.reason(UNREAD, head):
                fault("review-gate.py no longer tells a builder to mark the commit ready (%s)" % needle)
        if 'urllib.parse.urlencode({"filter": "all", "per_page": "100", "page": str(page)})' not in kit["review-gate.py"]:
            fault("review-gate.py must ask for every check run on the commit, every page of them: on "
                  "`latest` a finding could be retired by asking again, and on one page by a busy commit")
        if reads.REVIEWER_CHECK != REVIEWER_CHECK:
            fault("the rules and the gate name the reviewer's check differently")
        # And its tests: the latest verify by GitHub Actions on the commit passed (2 November 2026).
        wrong = 0
        for runs in _kit_test_runs(head):
            try:
                if mod.tests(runs, head) != _kit_tests(runs, head):
                    wrong += 1
            except Exception:
                wrong += 1
        if wrong:
            fault("review-gate.py's tests() differs from what the gate must say of a commit's verify on %d cases" % wrong)
        main_src = kit["review-gate.py"].split("\ndef main(argv):", 1)[-1].split("\ndef _selftest", 1)[0]
        if KIT_GATE_TESTS not in main_src or "        return 1\n" not in main_src.split(KIT_GATE_TESTS, 1)[-1][:400]:
            fault("review-gate.py must refuse a clean read whose verify has not passed: nothing merges on failing tests")

    # 2. The wake: the rulebook's, with the commit from the check run and `gate`.
    expected = wake_script(wake)
    if expected is None:
        fault("cannot read the rulebook's wake to derive the kit's from")
    else:
        for old, new in (KIT_WAKE_SHA, KIT_WAKE_MINE):
            expected = expected.replace(old.strip(), new.strip(), 1)
        script = wake_script(kit["wake.yml"])
        if script is None:
            fault("wake.yml has no one shell block free of ${{ }}, so it cannot be run to be held")
        elif script != expected:
            fault("wake.yml's shell is not the rulebook's wake.yml's with the commit taken from the "
                  "check run and `gate` re-run, and nothing else")
        elif deep:
            for what, env, red in SWALLOW_CASES:
                if "SWALLOW_HEAD" in env:
                    continue
                code, why = swallow_verdict(script, dict(env, SHA="deadbeef"))
                if why or (code != 0) != red:
                    fault("wake.yml's shell, with %s, %s" % (what, why or (
                        "came out %s where it must come out %s" % ("green" if code == 0 else "red",
                                                                    "red" if red else "green"))))
    if triggers(kit["wake.yml"]) != ["check_run", "workflow_run"] or "  check_run:\n    types: [completed]\n" not in kit["wake.yml"] \
            or KIT_WAKE_VERIFY not in kit["wake.yml"]:
        fault("wake.yml must wake on a check run completing and on the verify workflow finishing, and on nothing else")
    if not re.match(r"name: verify\n", kit["verify.yml"]):
        fault("verify.yml's workflow must be named `verify`, the name the wake listens for")
    if KIT_WAKE_IF not in kit["wake.yml"]:
        fault("wake.yml must wake only for the reviewer's own check run, by App and by name, or verify "
              "finishing green (`%s`)" % KIT_WAKE_IF)
    if re.findall(r"^permissions:\n((?:  .*\n)+)", kit["wake.yml"], re.M) != ["  actions: write\n"] \
            or kit["wake.yml"].count("permissions:") != 1:
        fault("wake.yml may ask for actions write and nothing else")
    lines = [l.strip() for l in kit["wake.yml"].splitlines()]
    for line in KIT_WAKE_ENV:
        if lines.count(line) != 1:
            fault("wake.yml must hand its shell `%s`" % line)

    # 3. The gate workflow.
    gate = kit["gate.yml"]
    if triggers(gate) != ["pull_request_target"] or "    types: [opened, synchronize, reopened]\n" not in gate \
            or "    branches: [main]\n" not in gate or gate.count("branches") != 1:
        fault("gate.yml must run from main, on `pull_request_target`, when a pull request is opened, pushed to "
              "or reopened, into main alone, and no other event: on `pull_request` a branch's own copy runs and can "
              "pass itself (#265), into another branch that branch's copy runs and a retarget keeps its green "
              "(#279), an edit changes nothing the gate answers on, and each run is a billed minute")
    # From main means main's tree too: the trigger is safe only while this job runs
    # nothing the pull request wrote. One checkout, of the default ref; one command;
    # the head named once, as the commit the script asks about.
    if re.search(r"^\s+ref:", gate, re.M) or "head_ref" in gate or gate.count("pull_request.head") != 1 \
            or gate.count("uses:") != 1 or gate.count("run:") != 1:
        fault("gate.yml must check out main's tree and run nothing else: no `ref:`, no second step, and the "
              "pull request's head named once, as HEAD_SHA")
    if re.findall(r"^permissions:\n((?:  .*\n)+)", gate, re.M) != ["  contents: read\n  checks: read\n"] \
            or gate.count("permissions:") != 1:
        fault("gate.yml may read contents and checks and nothing else")
    if not re.search(r"^jobs:\n  gate:\n", gate, re.M) or gate.count("\n  gate:") != 1:
        fault("gate.yml's one job must be called `gate`, the name the wake re-runs")
    if '          - run: ' + KIT_GATE_RUN not in gate.replace("      - run: ", "          - run: ", 1) and \
            "      - run: " + KIT_GATE_RUN not in gate:
        fault("gate.yml must run `%s`" % KIT_GATE_RUN)
    for line in ("HEAD_SHA: ${{ github.event.pull_request.head.sha }}", "GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}",
                 "REPO: ${{ github.repository }}"):
        if line not in gate:
            fault("gate.yml must hand its script `%s`" % line)
    if not re.search(r"uses: actions/checkout@v4\n\s+with:\n\s+persist-credentials: false", gate):
        fault("gate.yml must check out without leaving a credential")
    if 'select(.name=="gate")' not in kit["wake.yml"]:
        fault("wake.yml and gate.yml disagree about the gate's name")

    # 4. verify: its job is the name the ready check asks for, and its AGENTS.md step holds.
    verify = kit["verify.yml"]
    if not re.search(r"^jobs:\n  %s:\n" % re.escape(reads.VERIFY), verify, re.M):
        fault("verify.yml's job must be called `%s`, the name the ready check asks for" % reads.VERIFY)
    if triggers(verify) != ["pull_request"]:
        fault("verify.yml must run on a pull request, which is where the ready commit is pushed")
    if "run: python3 review-gate.py --selftest" not in verify:
        fault("verify.yml must run the kit gate's own selftest")
    if KIT_VERIFY_TYPES not in verify:
        fault("verify.yml must run on a pull request opened, pushed to, reopened or taken out of draft (`%s`)"
              % KIT_VERIFY_TYPES.strip())
    if re.findall(r"^permissions:\n((?:  .*\n)+)", verify, re.M) != ["  contents: read\n"] or verify.count("permissions:") != 1:
        fault("verify.yml may read contents and nothing else")
    # D (21 October 2026): a ready mark on a draft is read, so nothing fails it.
    if KIT_DRAFT_STEP in verify or "github.event.pull_request.draft" in verify:
        fault("verify.yml fails or reads a draft: a ready mark on a draft is read like any other (D)")
    script = _agents_step(verify)
    starter = kit["AGENTS.starter.md"]
    if script is None:
        fault("verify.yml has no AGENTS.md step this build can run")
    elif deep:
        cases = ((starter, 0, "the starter AGENTS.md"),
                 (starter.split("\n", 1)[1], 1, "an AGENTS.md without the Rulebook line"),
                 (starter.replace("## Review guidelines", "## Notes"), 1, "an AGENTS.md without its review guidelines"),
                 (starter + "word " * 600, 0, "an AGENTS.md of 600 words (no word limits, decision 0026)"),
                 ("", 1, "an empty AGENTS.md"))
        for text, want, what in cases:
            got = _run_agents_step(script, text)
            if got != want:
                fault("verify.yml's AGENTS.md step answers %s for %s, and must answer %s" % (got, what, want))

    # 5. The starter roadmap is one the Roadmap reads.
    try:
        road = json.loads(kit["roadmap.starter.json"])
        spec = importlib.util.spec_from_file_location("board_build", "board/build.py")
        build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build)
        build.items_of("starter", road)
        build.milestones("starter", road)
    except Exception as e:
        fault("roadmap.starter.json is not a roadmap the Roadmap can read (%s)" % type(e).__name__)
    if not bad:
        say("ok: the starter kit's gate gives the rulebook's verdict on %d cases and says how to mark a "
            "commit ready; opens only once the commit's latest verify passed; its wake is the rulebook's wake with two changes, woken by verify too, and fails loudly in each of "
            "%d places it is made to; its workflows have the shape the wake, the ready check and the "
            "setup script assume, and its verify fails no draft, a ready mark on one being read like any other; "
            "its AGENTS.md passes its own check, and its roadmap is one the Roadmap reads"
            % (len(_kit_runs(head)), len([c for c in SWALLOW_CASES if "SWALLOW_HEAD" not in c[1]])))
    return bad


KIT_LOOSENINGS = (
    ("the gate counts another App", "review-gate.py", lambda t: t.replace("REVIEWER_APP_ID = 5000405", "REVIEWER_APP_ID = 15368", 1)),
    ("the gate counts another check", "review-gate.py", lambda t: t.replace('REVIEWER_CHECK = "juku-reviewer"', 'REVIEWER_CHECK = "check"', 1)),
    ("a neutral read counted clean", "review-gate.py", lambda t: t.replace('{"success": CLEAN, "failure": FINDINGS}', '{"success": CLEAN, "failure": FINDINGS, "neutral": CLEAN}', 1)),
    ("findings retired by a clean read", "review-gate.py", lambda t: t.replace("    if FINDINGS in said:\n        return FINDINGS\n", "", 1)),
    ("the commit never checked", "review-gate.py", lambda t: t.replace('    if run.get("head_sha") != head:\n        return None\n', "", 1)),
    ("a run still going counted", "review-gate.py", lambda t: t.replace('    if run.get("status") != "completed":\n        return None\n', "", 1)),
    ("the App never checked", "review-gate.py", lambda t: t.replace('    if (run.get("app") or {}).get("id") != REVIEWER_APP_ID:\n        return None\n', "", 1)),
    ("the latest check runs only", "review-gate.py", lambda t: t.replace('"filter": "all"', '"filter": "latest"', 1)),
    ("one page of check runs", "review-gate.py", lambda t: t.replace('"per_page": "100", "page": str(page)', '"per_page": "100"', 1)),
    ("the builder not told to mark ready", "review-gate.py", lambda t: t.replace("`Review-Ready: yes`", "a ready comment", 1)),
    ("the wake re-runs another check", "wake.yml", lambda t: t.replace('select(.name=="gate")', 'select(.name=="check")', 1)),
    ("anyone's check run wakes it", "wake.yml", lambda t: t.replace("    " + KIT_WAKE_IF + "\n", "", 1)),
    ("any workflow finishing wakes it", "wake.yml", lambda t: t.replace("github.event.workflow_run.name == 'verify' && ", "", 1)),
    ("the verify workflow not listened for", "wake.yml", lambda t: t.replace(KIT_WAKE_VERIFY, "", 1)),
    ("another workflow listened for", "wake.yml", lambda t: t.replace("workflows: [verify]", "workflows: [deploy]", 1)),
    ("the verify workflow renamed", "verify.yml", lambda t: t.replace("name: verify\n", "name: Verify\n", 1)),
    ("the tests never required", "review-gate.py", lambda t: t.replace(KIT_GATE_TESTS, "    if False:\n", 1)),
    ("a verify still going counted", "review-gate.py", lambda t: t.replace('ok = last.get("status") == "completed" and last.get("conclusion") == "success"', 'ok = last.get("conclusion") == "success"', 1)),
    ("any App's verify counted", "review-gate.py", lambda t: t.replace('(run.get("app") or {}).get("id") == ACTIONS_APP_ID\n            and ', "", 1)),
    ("the first verify, not the latest", "review-gate.py", lambda t: t.replace('last = max(mine, key=lambda run: str(run.get("started_at") or ""))', "last = mine[0]", 1)),
    ("a verify of another commit counted", "review-gate.py", lambda t: t.replace(' and run.get("head_sha") == head]', "]", 1)),
    ("another App's check run wakes it", "wake.yml", lambda t: t.replace("app.id == 5000405", "app.id == 15368", 1)),
    ("any check run of the App wakes it", "wake.yml", lambda t: t.replace(" && github.event.check_run.name == 'juku-reviewer'", "", 1)),
    ("a wider token", "wake.yml", lambda t: t.replace("permissions:\n  actions: write\n", "permissions:\n  actions: write\n  contents: write\n", 1)),
    ("a clock", "wake.yml", lambda t: t.replace("on:\n  check_run:", "on:\n  schedule:\n    - cron: '*/5 * * * *'\n  check_run:", 1)),
    ("a re-run swallowed", "wake.yml", lambda t: t.replace('if gh api -X POST "repos/$REPO/actions/runs/$id/rerun" >/dev/null 2>&1; then', 'if gh api -X POST "repos/$REPO/actions/runs/$id/rerun" >/dev/null 2>&1 || true; then', 1)),
    ("the commit from the wrong place", "wake.yml", lambda t: t.replace('sha="$SHA"', 'sha="$GITHUB_SHA"', 1)),
    ("a pull request's number looked up", "wake.yml", lambda t: t.replace('sha="$SHA"', 'sha=$(gh api "repos/$REPO/pulls/$PR" --jq .head.sha)', 1)),
    ("the commit not handed to the shell", "wake.yml", lambda t: t.replace("          SHA: ${{ github.event.check_run.head_sha || github.event.workflow_run.head_sha }}\n", "", 1)),
    ("the commit not handed to the shell on a verify", "wake.yml", lambda t: t.replace(" || github.event.workflow_run.head_sha }}", " }}", 1)),
    ("the gate run on a push", "gate.yml", lambda t: t.replace("on:\n  pull_request_target:", "on:\n  push:\n  pull_request_target:", 1)),
    ("a pull request into any branch", "gate.yml", lambda t: t.replace("    branches: [main]\n", "", 1)),
    ("a pull request into another branch too", "gate.yml", lambda t: t.replace("    branches: [main]\n", "    branches: [main, develop]\n", 1)),
    ("the branch's own gate run", "gate.yml", lambda t: t.replace("  pull_request_target:\n", "  pull_request:\n", 1)),
    ("the gate run from main and the branch both", "gate.yml", lambda t: t.replace("on:\n  pull_request_target:", "on:\n  pull_request:\n  pull_request_target:", 1)),
    ("the pull request's head checked out", "gate.yml", lambda t: t.replace("persist-credentials: false", "persist-credentials: false\n          ref: ${{ github.event.pull_request.head.sha }}", 1)),
    ("the pull request's branch checked out", "gate.yml", lambda t: t.replace("persist-credentials: false", "persist-credentials: false\n          ref: ${{ github.head_ref }}", 1)),
    ("the head fetched in a step", "gate.yml", lambda t: t.replace("      - run: python3", "      - run: git fetch origin \"$HEAD_SHA\" && git checkout FETCH_HEAD\n      - run: python3", 1)),
    ("a second action", "gate.yml", lambda t: t.replace("      - run: python3", "      - uses: actions/setup-python@v5\n      - run: python3", 1)),
    ("another event types", "gate.yml", lambda t: t.replace("[opened, synchronize, reopened]", "[opened]", 1)),
    ("a run on every edit", "gate.yml", lambda t: t.replace("[opened, synchronize, reopened]", "[opened, synchronize, reopened, edited]", 1)),
    ("a token that writes", "gate.yml", lambda t: t.replace("  checks: read\n", "  checks: write\n", 1)),
    ("the job renamed", "gate.yml", lambda t: t.replace("\n  gate:\n", "\n  review:\n", 1)),
    ("another command", "gate.yml", lambda t: t.replace(KIT_GATE_RUN, 'python3 review-gate.py --selftest', 1)),
    ("a credential left in the checkout", "gate.yml", lambda t: t.replace("persist-credentials: false", "persist-credentials: true", 1)),
    ("the verify job renamed", "verify.yml", lambda t: t.replace("\n  verify:\n", "\n  check:\n", 1)),
    ("the gate's selftest dropped", "verify.yml", lambda t: t.replace("run: python3 review-gate.py --selftest", "run: true", 1)),
    ("the Rulebook line not required", "verify.yml", lambda t: t.replace('if not first.startswith("Rulebook: https://github.com/Adonis80/how-we-build"):', "if False:", 1)),
    ("the review guidelines not required", "verify.yml", lambda t: t.replace('if not re.search(r"(?m)^## Review guidelines\\s*$", text):', "if False:", 1)),
    ("a verify that runs on a push", "verify.yml", lambda t: t.replace("on:\n  pull_request:", "on:\n  push:\n  pull_request:", 1)),
    ("a verify not run when a draft is made ready", "verify.yml", lambda t: t.replace(", ready_for_review]", "]", 1)),
    ("a ready mark on a draft failed again", "verify.yml", lambda t: t.replace("      - name: The gate still means what the rulebook's does\n", "      - name: A ready mark is not left on a draft\n        run: exit 1\n      - name: The gate still means what the rulebook's does\n", 1)),
    ("a verify token that writes", "verify.yml", lambda t: t.replace("permissions:\n  contents: read\n", "permissions:\n  contents: write\n", 1)),
    ("a starter that breaks its own check", "AGENTS.starter.md", lambda t: t.replace("Rulebook:", "See:", 1)),
    ("a starter with no review guidelines", "AGENTS.starter.md", lambda t: t.replace("## Review guidelines", "## Notes", 1)),
    ("a starter roadmap the Roadmap cannot read", "roadmap.starter.json", lambda t: t.replace('"items": []', '"items": "none"', 1)),
)


def _check_kit_loosenings():
    """Every loosening above, applied to the real kit file, must turn _check_kit red."""
    try:
        kit = _kit_files()
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    bad = 0
    changes = [(what, name, loosen(kit[name])) for what, name, loosen in KIT_LOOSENINGS]
    said = iter(fanned([functools.partial(_check_kit, kit=dict(kit, **{name: c}), quiet=True)
                        for _, name, c in changes if c != kit[name]]))
    for what, name, changed in changes:
        if changed == kit[name]:
            print("  wiring: the loosening '%s' no longer applies to %s%s — rewrite it against the "
                  "file as it stands, or it proves nothing" % (what, KIT_DIR, name))
            bad += 1
        elif next(said) == 0:
            print("  wiring: %s%s with %s passes the check — the guard for it is gone" % (KIT_DIR, name, what))
            bad += 1
    if not bad:
        print("ok: each of %d loosenings of the starter kit was applied to the real file and refused"
              % len(KIT_LOOSENINGS))
    return bad


# THE ASKER'S SHELL, RUN. It promises that one product's trouble does not stop the others
# being looked at, and the first draft did not keep it: under `set -e` and `pipefail` a
# curl that timed out ended the whole loop. Text pins cannot see that, so the step is
# run here against a GitHub that answers from a scenario, one product at a time failing
# in each way it can: its installation lookup timing out, no token minted, a token wider
# than asked, a token that reaches a second repository, the program failing. Each must
# leave the others asked and the job red; and the App's key must never reach the program.
ASK_STEP = "Look at each product and ask"
STUB_ASK_CURL = r"""#!/usr/bin/env python3
import json, os, re, sys
args = sys.argv[1:]
scenario = json.loads(os.environ["ASK_SCENARIO"])
url = next(a for a in args if a.startswith("https://"))
def header(name):
    for i, a in enumerate(args):
        if a == "-H" and args[i + 1].lower().startswith(name.lower() + ":"):
            return args[i + 1].split(":", 1)[1].strip()
    return ""
log = open(os.environ["ASK_LOG"], "a")
m = re.match(r"https://api.github.com/repos/(Adonis80/[^/]+)/installation$", url)
if m:
    if m.group(1) in scenario.get("timeout", []):
        sys.exit(28)
    print(json.dumps({"id": 1}))
    sys.exit(0)
if url.endswith("/access_tokens"):
    body = json.loads(args[args.index("-d") + 1])
    name = body["repositories"][0]
    full = "Adonis80/" + name
    if full in scenario.get("mint_timeout", []):
        sys.exit(28)
    if full in scenario.get("garbled", []):
        print("<html>not json at all")
        sys.exit(0)
    if full in scenario.get("notoken", []):
        print(json.dumps({"message": "no"}))
        sys.exit(0)
    perms = {"checks": "read", "contents": "read", "pull_requests": "read", "metadata": "read"}
    if full in scenario.get("wide", []):
        perms["issues"] = "write"
    if full in scenario.get("badperms", []):
        perms = "oops"
    print(json.dumps({"token": "tok-" + name, "permissions": perms}))
    sys.exit(0)
if url.endswith("/installation/repositories"):
    name = header("Authorization").split("tok-", 1)[-1]
    if "Adonis80/" + name in scenario.get("reach_timeout", []):
        sys.exit(28)
    reach = scenario.get("reach", {}).get("Adonis80/" + name, ["Adonis80/" + name])
    print(json.dumps({"repositories": [{"full_name": r} for r in reach]}))
    sys.exit(0)
if url.endswith("/installation/token") and "DELETE" in args:
    log.write("REVOKED %s\n" % header("Authorization").split(" ", 1)[-1])
    sys.exit(0)
sys.stderr.write("the stub does not recognise: " + url + "\n")
sys.exit(97)
"""
STUB_ASK_OPENSSL = """#!/usr/bin/env bash
case "$1" in
  base64) base64 -w0 ;;
  dgst) cat > /dev/null; printf 'signature' ;;
  *) exit 97 ;;
esac
"""
STUB_ASK_PYTHON = """#!/usr/bin/env bash
case "$*" in
  *ask.py*)
    repo=$(printf '%s' "$*" | sed -E 's/.*ask\\.py ([^ ]+).*/\\1/')
    printf 'ASKED %s | KEY=%s ID=%s TOKEN=%s APPID=%s FLAGS=%s\\n' "$repo" "${APP_KEY:-unset}" "${APP_ID:-unset}" "${PRODUCT_TOKEN:-unset}" "${REVIEWER_APP_ID:-unset}" "$(printf '%s' "$*" | grep -o -- '--dispatch' || true)" >> "$ASK_LOG"
    case " ${ASK_PENDING:-} " in *" $repo "*)
      n=$(grep -c "^ASKED $repo " "$ASK_LOG" || true)
      if [ -z "${ASK_PENDING_FOR:-}" ] || [ "$n" -le "$ASK_PENDING_FOR" ]; then echo 1 >> "$RUNNER_TEMP/ask-pending"; fi ;;
    esac
    case " $ASK_FAILS " in *" $repo "*) exit 1 ;; *" $repo=3 "*) exit 3 ;; esac
    exit 0 ;;
  *) exec "$REAL_PY" "$@" ;;
esac
"""
# A look after the first sleeps, then asks GitHub whether a newer run waits; after the
# last, an asking run counts today's relays and starts its successor (#202). The stubs
# write the sleep down, and `gh` answers from the scenario's `runs` as GitHub would:
# newest first, filtered by `event` and `created`, a page at a time, each page put
# through the shell's own --jq by the real jq, so the shell's filters are what is run.
STUB_ASK_SLEEP = """#!/usr/bin/env bash
echo "SLEPT $*" >> "$ASK_LOG"
"""
STUB_ASK_GH = r"""#!/usr/bin/env python3
import json, os, subprocess, sys, urllib.parse
scenario = json.loads(os.environ["ASK_SCENARIO"])
log = open(os.environ["ASK_LOG"], "a")
args = sys.argv[1:]
if args[:1] != ["api"]:
    sys.exit(97)
method, fields, jq, paginate, path, i = "GET", [], None, False, None, 1
while i < len(args):
    a = args[i]
    if a in ("-X", "-f", "--jq"):
        method, fields, jq = (args[i + 1], fields, jq) if a == "-X" else (method, fields + [args[i + 1]], jq) if a == "-f" else (method, fields, args[i + 1])
        i += 2
    elif a == "--paginate":
        paginate, i = True, i + 1
    elif path is None and not a.startswith("-"):
        path, i = a, i + 1
    else:
        sys.exit(97)
base, _, query = path.partition("?")
q = dict(urllib.parse.parse_qsl(query))
log.write("GH %s %s\n" % (method, path))
if not base.startswith("repos/Adonis80/how-we-build/actions/workflows/ask-product-reads.yml/"):
    sys.exit(97)
if method == "POST" and base.endswith("/dispatches"):
    log.write("RELAYED %s\n" % " ".join(sorted(fields)))
    sys.exit(1 if scenario.get("relay_fails") else 0)
if method != "GET" or not base.endswith("/runs"):
    sys.exit(97)
counting = "event" in q
if scenario.get("count_fails" if counting else "gh_fails"):
    sys.exit(1)
runs = sorted(scenario.get("runs", []), key=lambda r: r["created_at"], reverse=True)
if "event" in q:
    runs = [r for r in runs if r["event"] == q["event"]]
if q.get("created", "").startswith(">="):
    runs = [r for r in runs if r["created_at"] >= q["created"][2:]]
size, page = int(q.get("per_page", 30)), int(q.get("page", 1))
while True:
    if counting and page == scenario.get("count_fails_on_page"):
        sys.exit(1)
    body = {"total_count": len(runs), "workflow_runs": runs[(page - 1) * size:page * size]}
    out = subprocess.run(["jq", "-r", jq], input=json.dumps(body), capture_output=True, text=True) if jq else None
    if out is not None and out.returncode != 0:
        sys.stderr.write(out.stderr)
        sys.exit(1)
    sys.stdout.write(out.stdout if out is not None else json.dumps(body) + "\n")
    if not paginate or page * size >= len(runs):
        break
    page += 1
"""
# The day the relay counts from is the scenario's, far from any real one, so a shell that
# asks for the day in another way is given another day and counts the wrong runs.
# The run's clock (#299's read): the sleeps it took, and ASK_LOOK_SECONDS for every product a
# look asked about, so a slow look is time that passed and a test can show it is counted.
STUB_ASK_DATE = """#!/usr/bin/env bash
if [ "$*" = "-u +%Y-%m-%dT00:00:00Z" ]; then echo "2030-01-15T00:00:00Z"; exit 0; fi
if [ "$*" = "+%s" ]; then
  slept=$(awk '/^SLEPT /{s+=$2} END{print s+0}' "$ASK_LOG" 2>/dev/null || echo 0)
  asked=$(grep -c '^ASKED ' "$ASK_LOG" 2>/dev/null || true)
  echo $(( 1900000000 + ${slept:-0} + ${ASK_LOOK_SECONDS:-0} * ${asked:-0} )); exit 0
fi
exec "$REAL_DATE" "$@"
"""
ASK_DAY = "2030-01-15"
ASK_README = ("# t\n\n## Products under this rulebook\n\n- **A** — `https://github.com/Adonis80/a` one.\n"
              "- **B** — `https://github.com/Adonis80/b` two.\n- **C** — `https://github.com/Adonis80/c` three.\n\n## Next\n")
ASK_BROKEN_README = "# t\n\n## Products under this rulebook\n\nNone listed here.\n"


def _run_ask(script, scenario=None, fails="", readme=ASK_README, env=None):
    """(exit status, printed, the log the stubs kept) for the asker's step against a scenario."""
    with tempfile.TemporaryDirectory() as d:
        binned, work, temp = (os.path.join(d, n) for n in ("bin", "work", "tmp"))
        for path in (binned, work, temp, os.path.join(work, "product-reads")):
            os.makedirs(path)
        for name, body in (("curl", STUB_ASK_CURL), ("openssl", STUB_ASK_OPENSSL), ("python3", STUB_ASK_PYTHON),
                           ("sleep", STUB_ASK_SLEEP), ("gh", STUB_ASK_GH), ("date", STUB_ASK_DATE)):
            with open(os.path.join(binned, name), "w", encoding="utf-8") as f:
                f.write(body)
            os.chmod(os.path.join(binned, name), 0o755)
        with open(os.path.join(work, "README.md"), "w", encoding="utf-8") as f:
            f.write(readme)
        with open("product-reads/reads.py", encoding="utf-8") as src, \
                open(os.path.join(work, "product-reads", "reads.py"), "w", encoding="utf-8") as dst:
            dst.write(src.read())
        log = os.path.join(d, "log")
        e = dict(os.environ)
        e.update({"PATH": binned + os.pathsep + os.environ.get("PATH", ""), "REAL_PY": sys.executable,
                  "REAL_DATE": shutil.which("date") or "/bin/date",
                  "RUNNER_TEMP": temp, "ASK_LOG": log, "ASK_SCENARIO": json.dumps(scenario or {}),
                  "ASK_FAILS": fails, "APP_ID": str(REVIEWER_APP_ID), "APP_KEY": "KEY-MATERIAL",
                  "GH_TOKEN": "this-repository", "DISPATCH": "false",
                  "GITHUB_RUN_ID": "5", "GITHUB_REPOSITORY": "Adonis80/how-we-build"})
        e.update(env or {})
        try:
            p = subprocess.run(["bash", "-c", script], cwd=work, env=e, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError) as exc:
            return None, "could not be run (%s)" % exc, ""
        try:
            kept = open(log, encoding="utf-8").read()
        except OSError:
            kept = ""
        return p.returncode, p.stdout + p.stderr, kept


class _FirstFault(Exception):
    """A loosened copy's first fault: one is enough to refuse it, so the rest of its cases are not run."""


def _check_ask_run(ask=None, quiet=False, first=False):
    """The asker's step, run against a GitHub that fails one product at a time."""
    say = (lambda *a: None) if quiet else print
    try:
        ask = _read(ASK_WORKFLOW) if ask is None else ask
    except OSError as e:
        say("  wiring: %s" % e)
        return 1
    script = _step_script(ask, ASK_STEP)
    if script is None:
        say("  wiring: %s has no `%s` step this build can run" % (ASK_WORKFLOW, ASK_STEP))
        return 1
    bad = 0
    repos = ["Adonis80/a", "Adonis80/b", "Adonis80/c"]

    def fault(what):
        nonlocal bad
        if first:
            raise _FirstFault(what)
        say("  wiring: %s, run: %s" % (ASK_WORKFLOW, what))
        bad += 1

    cases = (
        ("every product looked at and asked", {}, "", ASK_README, {}, 0, repos, 3),
        ("one product's installation lookup timing out", {"timeout": ["Adonis80/a"]}, "", ASK_README, {}, 1, repos[1:], 2),
        ("one product that mints no token", {"notoken": ["Adonis80/b"]}, "", ASK_README, {}, 1, [repos[0], repos[2]], 2),
        ("one product whose mint times out", {"mint_timeout": ["Adonis80/b"]}, "", ASK_README, {}, 1, [repos[0], repos[2]], 2),
        ("one product whose mint answers with something that is not JSON", {"garbled": ["Adonis80/b"]}, "", ASK_README, {}, 1, [repos[0], repos[2]], 2),
        ("one product whose grant cannot be read", {"badperms": ["Adonis80/b"]}, "", ASK_README, {}, 1, [repos[0], repos[2]], 3),
        ("one product whose reach lookup times out", {"reach_timeout": ["Adonis80/b"]}, "", ASK_README, {}, 1, [repos[0], repos[2]], 3),
        ("one product whose token is wider than asked", {"wide": ["Adonis80/b"]}, "", ASK_README, {}, 1, [repos[0], repos[2]], 3),
        ("one product whose token reaches a second repository",
         {"reach": {"Adonis80/b": ["Adonis80/b", "Adonis80/other"]}}, "", ASK_README, {}, 1, [repos[0], repos[2]], 3),
        ("the program failing for one product", {}, "Adonis80/b", ASK_README, {}, 1, repos, 3),
        ("the program unable to get an answer from one product's GitHub (exit 3)", {}, "Adonis80/b=3", ASK_README, {}, 1, repos, 3),
        ("a README list that cannot be read", {}, "", ASK_BROKEN_README, {}, 1, [], 0),
        ("asking not chosen", {}, "", ASK_README, {"DISPATCH": "false"}, 0, repos, 3),
        ("asking chosen", {}, "", ASK_README, {"DISPATCH": "true"}, 0, repos, 3),
        ("a choice that is neither", {}, "", ASK_README, {"DISPATCH": "maybe"}, 1, [], 0),
        ("no App key", {}, "", ASK_README, {"APP_KEY": ""}, 1, [], 0),
    )
    for what, scenario, fails, readme, env, code_want, asked_want, revoked_want in cases:
        code, printed, kept = _run_ask(script, scenario, fails, readme, env)
        asked = [l.split()[1] for l in kept.splitlines() if l.startswith("ASKED ")]
        revoked = [l for l in kept.splitlines() if l.startswith("REVOKED ")]
        if code is None:
            fault("%s: %s" % (what, printed))
            continue
        if (code != 0) != bool(code_want):
            fault("%s: came out %s where it must come out %s" % (what, "green" if code == 0 else "red", "red" if code_want else "green"))
        if asked != asked_want:
            fault("%s: asked %s, and must ask %s" % (what, asked, asked_want))
        if len(revoked) != revoked_want:
            fault("%s: revoked %d token(s), and must revoke %d: a token is never left live" % (what, len(revoked), revoked_want))
        for line in kept.splitlines():
            if line.startswith("ASKED "):
                repo = line.split()[1]
                if "KEY=unset ID=unset" not in line or "TOKEN=tok-%s " % repo.split("/")[1] not in line \
                        or "APPID=%d" % REVIEWER_APP_ID not in line:
                    fault("%s: the program was handed the App's key or id, or the wrong token: %s" % (what, line))
                if ("--dispatch" in line) != (env.get("DISPATCH") == "true"):
                    fault("%s: the program was told to ask %s" % (what, "when it should not" if "--dispatch" in line else "not to when it should"))
    # The looks of a timed run: ten minutes apart, a newer asking run taking over, a red look
    # looked past and the run red at its end, and no count of looks outside 1 to 32. Then
    # THE RELAY (#202), each case the agreement names: ordinary use, a waiting run that
    # replaces another, a dry run during a relay, the cap reached, and the count unreadable.
    made = [100]

    def mk(mode, status="completed", event="workflow_dispatch", branch="main", day=ASK_DAY, at="12:00:00"):
        made[0] += 1
        return {"id": made[0], "display_title": "Ask for product reads: " + mode, "status": status,
                "event": event, "head_branch": branch, "created_at": "%sT%sZ" % (day, at)}

    yesterday = "2030-01-14"
    crowd = [mk("dry run", at="18:%02d:00" % (i % 60)) for i in range(150)]   # newer than any relay below
    ordinary = (crowd + [mk("timed", event="schedule", at="%02d:07:00" % (i % 24)) for i in range(40)]
                + [mk("asking", at="15:%02d:00" % i) for i in range(8)]
                + [mk("relay", at="06:%02d:00" % i) for i in range(4)] + [mk("relay", status="cancelled", at="07:00:00")]
                + [mk("relay", day=yesterday, at="%02d:00:00" % (i % 24)) for i in range(30)])
    capped = ([mk("relay", at="0%d:00:00" % i) for i in range(9)]
              + [mk("relay", status="cancelled", at="1%d:00:00" % i) for i in range(3)])
    start = "RELAYED inputs[dispatch]=true inputs[relay]=true ref=main"
    for what, scenario, env, code_want, asked_want, slept_want, relayed_want, said in (
            ("three looks, ten minutes apart, then the relay", {}, {"LOOKS": "3", "DISPATCH": "true"}, 0, repos * 3, 2, 1, "1 of 12"),
            ("a newer asking run waiting, which takes over at the second look, and no relay",
             {"runs": [mk("timed", status="queued", event="schedule")]}, {"LOOKS": "3", "DISPATCH": "true"}, 0, repos, 1, 0, "takes over"),
            ("a list of waiting runs that does not come, so it looks again and relays", {"gh_fails": True},
             {"LOOKS": "2", "DISPATCH": "true"}, 0, repos * 2, 1, 1, None),
            ("a red first look, which the run looks past, relays after, and ends red on", {"timeout": ["Adonis80/a"]},
             {"LOOKS": "3", "DISPATCH": "true"}, 1, repos[1:] * 3, 2, 1, "look 1 was red"),
            ("thirty-three looks", {}, {"LOOKS": "33", "DISPATCH": "true"}, 1, [], 0, 0, None),
            ("no looks", {}, {"LOOKS": "0", "DISPATCH": "true"}, 1, [], 0, 0, None),
            ("a person's dry run, which looks once and never relays", {}, {}, 0, repos, 0, 0, None),
            ("a person's run told to ask, which looks once and relays", {}, {"DISPATCH": "true"}, 0, repos, 0, 1, "1 of 12"),
            ("ordinary use: 150 dry runs, 40 ticks, 8 asking runs and yesterday's 30 relays today, 5 relays of its own",
             {"runs": ordinary}, {"DISPATCH": "true"}, 0, repos, 0, 1, "6 of 12"),
            ("pending replacement: a relay waiting at the last look carries the chain, so none is started",
             {"runs": [mk("relay", status="queued", at="23:00:00")]}, {"DISPATCH": "true"}, 0, repos, 0, 0, "waiting its turn"),
            ("pending replacement: a person's asking run waiting likewise",
             {"runs": [mk("asking", status="pending", at="23:00:00")]}, {"DISPATCH": "true"}, 0, repos, 0, 0, "waiting its turn"),
            ("an asking run waiting on another branch, which carries nothing, so it relays",
             {"runs": [mk("asking", status="queued", branch="elsewhere", at="23:00:00")]}, {"LOOKS": "2", "DISPATCH": "true"}, 0, repos * 2, 1, 1, None),
            ("a dry run during a relay, which neither makes it yield nor stops its relay",
             {"runs": [mk("dry run", status="queued", at="23:00:00")]}, {"LOOKS": "3", "DISPATCH": "true"}, 0, repos * 3, 2, 1, None),
            ("a dry run with an asking run waiting, which neither yields nor relays",
             {"runs": [mk("asking", status="queued", at="23:00:00")]}, {"LOOKS": "3", "DISPATCH": "false"}, 0, repos * 3, 2, 0, None),
            ("the cap reached, three of the twelve cancelled", {"runs": capped}, {"DISPATCH": "true"}, 1, repos, 0, 0, "the cap is 12"),
            ("the cap reached on the second page", {"runs": crowd + capped}, {"DISPATCH": "true"}, 1, repos, 0, 0, "the cap is 12"),
            ("eleven today and twelve before midnight UTC", {"runs": capped[1:] + [mk("relay", day=yesterday, at="23:59:%02d" % i) for i in range(12)]},
             {"DISPATCH": "true"}, 0, repos, 0, 1, "12 of 12"),
            ("the count unreadable", {"count_fails": True}, {"DISPATCH": "true"}, 1, repos, 0, 0, "did not give the count"),
            ("the count's second page unreadable", {"runs": crowd + capped[:5], "count_fails_on_page": 2},
             {"DISPATCH": "true"}, 1, repos, 0, 0, "did not give the count"),
            ("the start refused", {"relay_fails": True}, {"DISPATCH": "true"}, 1, repos, 0, 1, "would not start")):
        code, printed, kept = _run_ask(script, scenario, "", ASK_README, env)
        asked = [l.split()[1] for l in kept.splitlines() if l.startswith("ASKED ")]
        slept = [l for l in kept.splitlines() if l.startswith("SLEPT ")]
        relayed = [l for l in kept.splitlines() if l.startswith("RELAYED ")]
        if code is None or (code != 0) != bool(code_want) or asked != asked_want or len(slept) != slept_want \
                or any(l != "SLEPT 600" for l in slept) or len(relayed) != relayed_want or any(l != start for l in relayed):
            fault("%s: came out %s, asked %s, slept %s and relayed %s, where it must come out %s, ask %s, sleep 600 %d "
                  "time(s) and relay %d time(s) as `%s`" % (what, code, asked, slept, relayed, "red" if code_want else "green",
                                                           asked_want, slept_want, relayed_want, start))
        elif said and said not in printed:
            fault("%s: the log does not say `%s`" % (what, said))
        if env.get("DISPATCH") != "true" and "GH " in kept:
            fault("%s: a dry run asked GitHub about runs or starts, and it never yields or relays" % what)
    # THE QUICK LOOK (D, 21 October 2026; 2 November 2026): a mark still in its checks brings
    # the next look a minute later, for as long as it runs, each minute spent from the run's
    # budget of ten minutes a look; once it has finished, ten minutes, the last wait cut to
    # what the budget has left; no note, ten minutes.
    for what, env, slept_want in (
            ("a mark still in its checks, so the next looks come a minute apart until the budget is spent",
             {"LOOKS": "3", "DISPATCH": "true", "ASK_PENDING": repos[0]}, ["SLEPT 60"] * 20),
            ("quick looks past twenty while the check still runs, and never past the budget",
             {"LOOKS": "4", "DISPATCH": "true", "ASK_PENDING": repos[1]}, ["SLEPT 60"] * 30),
            # #299's read: each look asks GitHub about every product, so a run's quick looks are capped.
            ("a check that never finishes: 120 quick looks, then ten minutes to the end of the budget",
             {"LOOKS": "32", "DISPATCH": "true", "ASK_PENDING": repos[1]}, ["SLEPT 60"] * 120 + ["SLEPT 600"] * 19),
            ("a check that finishes after three quick looks, then ten minutes, the last wait cut",
             {"LOOKS": "3", "DISPATCH": "true", "ASK_PENDING": repos[0], "ASK_PENDING_FOR": "3"},
             ["SLEPT 60"] * 3 + ["SLEPT 600", "SLEPT 420"]),
            ("a dry run seeing a mark still in its checks looks once, and never quickly",
             {"ASK_PENDING": repos[0]}, []),
            ("no mark waiting, so ten minutes", {"LOOKS": "3", "DISPATCH": "true"}, ["SLEPT 600"] * 2),
            # #299's read: a look's own time is counted, so six-minute looks leave room for one wait, not two.
            ("looks that take six minutes each, counted on the clock", {"LOOKS": "3", "DISPATCH": "true", "ASK_LOOK_SECONDS": "120"},
             ["SLEPT 600"]),
            ("a wait cut to what the clock leaves after a slow look",
             {"LOOKS": "2", "DISPATCH": "true", "ASK_LOOK_SECONDS": "50"}, ["SLEPT 450"])):
        code, printed, kept = _run_ask(script, {}, "", ASK_README, env)
        slept = [l for l in kept.splitlines() if l.startswith("SLEPT ")]
        if code != 0 or slept != slept_want:
            fault("%s: came out %s and slept %s, where it must come out green and sleep %s" % (what, code, slept, slept_want))
    code, printed, kept = _run_ask(script, {}, "", ASK_BROKEN_README, {})
    if "could not be read" not in printed:
        fault("a README list that cannot be read goes unexplained in the log")
    if not bad:
        say("ok: the asker's shell was run against a GitHub failing one product at a time (a timeout, no token, "
            "a wider token, a second repository, the program failing, a README that cannot be read): the "
            "others are still looked at, the job is red, every token is revoked, the App's key never reaches "
            "the program, and nothing is asked unless it was chosen; a timed run looks again every ten minutes "
            "until a newer asking run waits, looks past a red look and ends red for it, and a person's run looks once; "
            "an asking run relays at its last look unless an asking run waits, a dry run never yields or relays, and "
            "only today's relays count against the cap of 12, every page of them, a count unread or a cap reached "
            "refusing the relay red")
    return bad


ASK_RUN_LOOSENINGS = (
    ("one product's timeout ending the loop", lambda t: t.replace(""" | jq -r '.id // empty') || inst=\"\"""", """ | jq -r '.id // empty')""", 1)),
    ("a failed reach lookup ending the loop", lambda t: t.replace(' || reach=""', "", 1)),
    ("a failed mint ending the loop", lambda t: t.replace(' || : > "$RUNNER_TEMP/mint.json"', "", 1)),
    ("an unreadable grant ending the loop", lambda t: t.replace(' || granted=""', "", 1)),
    ("an unreadable token ending the loop", lambda t: t.replace(' || tok=""', "", 1)),
    ("an unreadable README list said nothing", lambda t: t.replace(""" || { echo "::error::the README's product list could not be read: $products"; exit 1; }""", "", 1)),
    ("the first product's trouble stopping the rest", lambda t: t.replace("""or GitHub did not answer"; failed=1; continue; }""", """or GitHub did not answer"; exit 1; }""", 1)),
    ("a wider token let through", lambda t: t.replace('if [ "$granted" != "$want" ]; then', "if false; then", 1)),
    ("a second repository let through", lambda t: t.replace('if [ "$reach" != "$REPO" ]; then', "if false; then", 1)),
    ("the App's key left in the program's hands", lambda t: t.replace("env -u APP_KEY -u APP_ID PRODUCT_TOKEN=", "env PRODUCT_TOKEN=", 1)),
    ("a failed ask forgotten", lambda t: t.replace('[ "$rc" -eq 0 ] || failed=1', "true", 1)),
    ("a token left live after the ask", lambda t: t.replace("            revoke\n            [ \"$rc\" -eq 0 ] || failed=1", "            [ \"$rc\" -eq 0 ] || failed=1", 1)),
    ("asking whatever was chosen", lambda t: t.replace('if [ "$DISPATCH" = "true" ]; then flag="--dispatch"; fi', 'flag="--dispatch"', 1)),
    ("a red job turned green", lambda t: t.replace('[ "$red" -eq 0 ]\n', 'true\n', 1)),
    ("a newer run never taking over", lambda t: t.replace('takes over"; yielded=1; break; fi', 'takes over"; fi', 1)),
    ("a failed list of waiting runs ending the run", lambda t: t.replace("              pending=$(waiting) || pending=0\n", "              pending=$(waiting)\n", 1)),
    # THE RELAY (#202).
    ("the relay never started", lambda t: t.replace("elif timeout 30 gh api -X POST", "elif false && timeout 30 gh api -X POST", 1)),
    ("no cap", lambda t: t.replace('elif [ "$started" -ge 12 ]; then', "elif false; then", 1)),
    ("every arrival counted, not the relay's own starts",
     lambda t: t.replace('select(.display_title == \\"Ask for product reads: relay\\" and .created_at', "select(.created_at", 1)),
    ("one page counted", lambda t: t.replace("gh api --paginate ", "gh api ", 1)),
    ("a day that is not UTC's", lambda t: t.replace("day=$(date -u +%Y-%m-%dT00:00:00Z)", "day=$(date +%Y-%m-%dT00:00:00Z)", 1)),
    ("midnight ignored", lambda t: t.replace("&created=%3E%3D$day", "", 1).replace(' and .created_at >= \\"$day\\"', "", 1)),
    ("an unreadable count read as none", lambda t: t.replace('| awk \'{ n += $1 } END { print n + 0 }\') || started=""',
                                                             '| awk \'{ n += $1 } END { print n + 0 }\') || started=0', 1)),
    ("a dry run that relays", lambda t: t.replace('if [ "$DISPATCH" = "true" ] && [ "$yielded" -eq 0 ]; then', 'if [ "$yielded" -eq 0 ]; then', 1)),
    ("a dry run that yields", lambda t: t.replace('            if [ "$DISPATCH" = "true" ]; then\n              pending=$(waiting)',
                                                  '            if true; then\n              pending=$(waiting)', 1)),
    ("a dry run that makes an asking run yield",
     lambda t: t.replace('(.display_title | test(\\"^Ask for product reads: (timed|asking|relay)\\$\\")) and ', "", 1)),
    ("a run on another branch carrying the clock", lambda t: t.replace('.head_branch == \\"main\\" and ', "", 1)),
    ("a relay started though an asking run waits", lambda t: t.replace('            if [[ "$pending" =~ ^[1-9][0-9]*$ ]]; then\n              echo "an asking run',
                                                                      '            if false; then\n              echo "an asking run', 1)),
    ("an unreadable count left green", lambda t: t.replace('red=1; echo "::error::relay refused: GitHub did not give', 'echo "::error::relay refused: GitHub did not give', 1)),
    ("a cap reached left green", lambda t: t.replace('red=1; echo "::error::relay refused: $started', 'echo "::error::relay refused: $started', 1)),
    ("a refused start left green", lambda t: t.replace('red=1; echo "::error::relay refused: GitHub would not start', 'echo "::error::relay refused: GitHub would not start', 1)),
    ("a red look forgotten", lambda t: t.replace('|| { red=1; echo', '|| { red=0; echo', 1)),
    ("a red look ending the run", lambda t: t.replace('|| { red=1; echo', '|| { exit 1; echo', 1)),
)


def _ask_run_sees(ask):
    """Whether running the asker's shell sees anything wrong with this copy. A copy no case
    sees has run them all; the real file's own run, above, never stops at its first fault."""
    try:
        return _check_ask_run(ask=ask, quiet=True, first=True) > 0
    except _FirstFault:
        return True


def _check_ask_run_loosenings():
    """Every fault above, put back into the asker's shell, must be seen by running it."""
    try:
        ask = _read(ASK_WORKFLOW)
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    bad = 0
    changes = [(what, loosen(ask)) for what, loosen in ASK_RUN_LOOSENINGS]
    said = iter(fanned([functools.partial(_ask_run_sees, c) for _, c in changes if c != ask]))
    for what, changed in changes:
        if changed == ask:
            print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against the "
                  "file as it stands, or it proves nothing" % (what, ASK_WORKFLOW))
            bad += 1
        elif not next(said):
            print("  wiring: %s with %s passes the run of its own shell — the case for it is gone" % (ASK_WORKFLOW, what))
            bad += 1
    if not bad:
        print("ok: each of %d faults put back into the asker's shell was seen by running it" % len(ASK_RUN_LOOSENINGS))
    return bad


# THE SLICE'S PAGES, PICKED BY RULE (#86). A product read carried the product's
# whole PRODUCT.md and roadmap.json — 155 KB of Hemz OS's on 24 September, on
# every read — and a slice usually edits the roadmap (58 of Hemz OS's last 72
# merged pull requests did) and often PRODUCT.md (29). Now it carries the roadmap
# item whose id the pull request's title opens with, and PRODUCT.md's opening
# and the sections that item names, and names everything else with its size.
# Never the sections the diff edits: the diff shows those already, and a pick
# made from the diff is one the proposer makes. The picker is run here, not
# read, against the cases below, as the class block is: an item read out of the
# middle of a title, a section left out unnamed, or a summary that prints the
# product's words into the public log each turns the check red.
PICK_CALL = ("if python3 - \"$t/title.txt\" \"$t/carried.roadmap.json\" \"$t/carried.PRODUCT.md\" "
             "\"$t/picked.txt\" 2>/dev/null <<'PY'")
PICK_TAKEN = ('cat "$t/picked.txt" >> "$pages"',
              'for f in roadmap.json PRODUCT.md; do add "$f" || echo "carried page not found in $REPO: $f"; done')
PICK_TITLE = 'jq -r \'.title // ""\' "$pr" > "$RUNNER_TEMP/title.txt"'
PICK_TOLD = 'echo "left-out part, that is a finding: say which."'
PICK_SAID = re.compile(r"^picked: (the slice's item|no item); \d+ of \d+ section\(s\) of PRODUCT\.md "
                       r"carried; \d+ of \d+ bytes\n$")
PICK_ROAD = json.dumps({
    "_what_this_is": "The agreed order.", "money_milestones": {"items": [{"at": 1000}]},
    "items": [{"id": "P2", "title": "Hosting", "plain": "Priced by §3's rules."},
              {"id": "P2b", "title": "Hosting, second", "plain": "Built to PRODUCT.md §4 and §6.2.",
               "next": "then § 1"},
              {"id": "P48", "title": "What is kept", "plain": "Nothing named here."},
              {"id": "P48.1", "title": "What is kept, a part", "plain": "See §2."},
              {"id": "A12", "title": "The truth", "next": "Per §9."},
              "not an item"],
    "retired": []}, ensure_ascii=False, indent=1)
PICK_SECTIONS = (("1. What it is", "ALPHA"), ("2. Who uses it", "BETA"), ("3. Money", "GAMMA £"),
                 ("4. Layers", "DELTA"), ("6. Backstage", "EPSILON"), ("Notes", "ZETA"))
PICK_OPENING = "# PRODUCT.md\n\nOwner: the Chairman.\n\n"
PICK_PRODUCT = PICK_OPENING + "".join("## %s\n%s\n" % s for s in PICK_SECTIONS)
# (the title, roadmap.json, PRODUCT.md, the item carried or None, the sections
# carried by number, a section named that is not there). None as the item's
# place means the picker must refuse, so the pages are carried whole.
PICK_CASES = (
    ("P2b lands, first half", PICK_ROAD, PICK_PRODUCT, "P2b", {1, 4, 6}, None),
    ("P2 — hosting", PICK_ROAD, PICK_PRODUCT, "P2", {3}, None),
    ("P2: hosting", PICK_ROAD, PICK_PRODUCT, "P2", {3}, None),
    ("P2bx lands", PICK_ROAD, PICK_PRODUCT, "", set(), None),
    ("A12's line", PICK_ROAD, PICK_PRODUCT, "A12", set(), 9),
    ("P48 lands", PICK_ROAD, PICK_PRODUCT, "P48", set(), None),
    ("P48.1 lands", PICK_ROAD, PICK_PRODUCT, "P48.1", {2}, None),
    ("Fix: P48 lands", PICK_ROAD, PICK_PRODUCT, "", set(), None),
    ("The refusal P2's newest fetch", PICK_ROAD, PICK_PRODUCT, "", set(), None),
    ("", PICK_ROAD, PICK_PRODUCT, "", set(), None),
    ("P2 with no roadmap", "", PICK_PRODUCT, "", set(), None),
    ("P2 with no product page", PICK_ROAD, "", "P2", set(), None),
    ("P2 on a broken roadmap", "{", PICK_PRODUCT, None, set(), None),
    ("P2 on a roadmap with no list", '{"items": {}}', PICK_PRODUCT, None, set(), None),
)
PICK_HARNESS = r'''
import contextlib, io, json, sys
program, cases = sys.argv[1], json.load(open(sys.argv[2], encoding="utf-8"))
code = compile(open(program, encoding="utf-8").read(), "picker", "exec")
said = []
for argv in cases:
    out, rc = io.StringIO(), 0
    sys.argv = ["-"] + argv
    try:
        with contextlib.redirect_stdout(out):
            exec(code, {"__name__": "__main__"})
    except SystemExit as e:
        rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
    except Exception:
        rc = 1
    said.append([rc, out.getvalue()])
json.dump(said, sys.stdout)
'''


def _picker(text, call=PICK_CALL):
    """The program called by `call` (the picker's, unless another is named), as the lines
    between its call and `PY`, dedented."""
    gather = _step_span(text, "Gather what the reviewer reads")
    lines = text[gather[0]:gather[1]].splitlines() if gather else []
    try:
        start = next(i for i, l in enumerate(lines) if l.strip() == call)
        end = next(i for i, l in enumerate(lines) if i > start and l.strip() == "PY")
    except StopIteration:
        return None
    return textwrap.dedent("\n".join(lines[start + 1:end])) + "\n"


def picks(program, cases):
    """Run the picker on each case. Per case, (exit status, what it printed, the pages it wrote)."""
    with tempfile.TemporaryDirectory() as d:
        argvs = []
        for n, (title, road, product) in enumerate(cases):
            names = [os.path.join(d, "%s%d" % (k, n)) for k in ("title", "road", "product", "out")]
            for name, body in zip(names, (title, road, product)):
                with open(name, "w", encoding="utf-8") as f:
                    f.write(body)
            argvs.append(names)
        for name, body in (("program", program), ("cases", json.dumps(argvs)),
                           ("harness", PICK_HARNESS)):
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(body)
        try:
            p = subprocess.run([sys.executable, os.path.join(d, "harness"), os.path.join(d, "program"),
                                os.path.join(d, "cases")], capture_output=True, text=True, timeout=60)
            said = json.loads(p.stdout)
        except (OSError, subprocess.SubprocessError, ValueError):
            return [None] * len(cases)
        got = []
        for (rc, printed), argv in zip(said, argvs):
            try:
                pages = open(argv[3], encoding="utf-8").read()
            except OSError:
                pages = None
            got.append((rc, printed, pages))
    return got


def pick_faults(text):
    """What a product read has lost of carrying the slice's pages by rule, and saying so."""
    lost = []
    gather, read = _step_span(text, "Gather what the reviewer reads"), _step_span(text, "Read it")
    head = _step_span(text, "The commit asked for is the head")
    g = text[gather[0]:gather[1]] if gather else ""
    h = text[head[0]:head[1]] if head else ""
    if PICK_TITLE not in h or h.index(PICK_TITLE) > h.find('rm -f "$pr"'):
        lost.append("the title kept in a file before the pull request's answer goes (`%s`)" % PICK_TITLE)
    if "outputs.title" in text or [l for l in h.splitlines() if "title" in l and "GITHUB_OUTPUT" in l]:
        lost.append("the title kept out of the step outputs, whose variables this public log prints")
    for line in PICK_TAKEN:
        if line not in g:
            lost.append("`%s`, so the pages picked are the pages read, and whole when the pick fails"
                        % line)
    if not read or PICK_TOLD not in text[read[0]:read[1]]:
        lost.append("the reviewer told the pages were picked and asked to say if it needed one "
                    "(`%s`)" % PICK_TOLD)
    program = _picker(text)
    if program is None:
        lost.append("the picker, called as `%s` — the title and the two pages, never the diff, "
                    "its errors kept out of this public log" % PICK_CALL)
        return lost
    runs = picks(program, [c[:3] for c in PICK_CASES])
    for (title, road, product, item, carried, missing), got in zip(PICK_CASES, runs):
        case = "on a title %r%s%s" % (title, "" if road else ", with no roadmap",
                                       "" if product else ", with no product page")
        if got is None:
            lost.append("a picker that can be run %s" % case)
            continue
        rc, printed, pages = got
        if item is None:
            if rc == 0:
                lost.append("a pick refused %s, so the pages are carried whole" % case)
            continue
        if rc != 0 or pages is None:
            lost.append("a pick made %s (it exited %s)" % (case, rc))
            continue
        if not PICK_SAID.match(printed):
            lost.append("a summary of numbers alone %s (it printed %r)" % (case, printed))
        ids = re.findall(r'^ "id": "([^"]*)",$', pages, re.M)
        if ids != ([item] if item else []):
            lost.append("item %s carried alone %s (it carried %s)" % (item or "none", case, ids))
        if road and not item and not re.search(r"^===== roadmap\.json: \d+ bytes, left out: ", pages, re.M):
            lost.append("the roadmap named as left out %s" % case)
        if product and PICK_OPENING.strip() not in pages:
            lost.append("PRODUCT.md's opening carried %s" % case)
        for heading, body in (PICK_SECTIONS if product else ()):
            number = int(heading.split(".")[0]) if heading[0].isdigit() else None
            size = len(("## %s\n%s\n" % (heading, body)).encode())
            named = "\n===== PRODUCT.md, %s: %d bytes, left out: " % (heading, size)
            if number in carried and (body not in pages or named in pages):
                lost.append("§%d carried %s" % (number, case))
            if number not in carried and (body in pages or named not in pages):
                lost.append("%s named with its size and left out %s" % (heading, case))
        if missing and "===== PRODUCT.md §%d: named by the slice's roadmap item, and no such section" \
                % missing not in pages:
            lost.append("§%d named as missing %s" % (missing, case))
    return lost


# Each must turn the pick's hold red on review-product.yml.
PICK_LOOSENINGS = (
    ("an item found anywhere in the title", lambda t: t.replace('if title.startswith(i["id"]) and', 'if i["id"] in title and', 1)),
    ("an id read as the start of a longer word", lambda t: t.replace(' and not title[len(i["id"]):][:1].isalnum()', "", 1)),
    ("the shorter of two ids preferred", lambda t: t.replace("max(ids, key=len)", "min(ids, key=len)", 1)),
    ("the sections named ignored", lambda t: t.replace("int(number.group(1)) in named:", "False:", 1)),
    ("a left-out section unnamed", lambda t: t.replace("bytes, left out: not named by the slice's roadmap item", "bytes", 1)),
    ("a section's size misstated", lambda t: t.replace("len(part.encode())", "len(part)", 1)),
    ("a missing section not named", lambda t: t.replace("and no such section", "", 1)),
    ("a broken roadmap read as no item", lambda t: t.replace("                  raise SystemExit(1)\n", "                  road = {\"items\": []}\n", 1)),
    ("the summary naming the item", lambda t: t.replace('% ("the slice\'s item" if item', '% (item["id"] if item', 1)),
    ("the diff handed to the picker", lambda t: t.replace(PICK_CALL, PICK_CALL.replace('"$t/picked.txt"', '"$t/picked.txt" "$t/diff.txt"'), 1)),
    ("the picker's errors printed", lambda t: t.replace(PICK_CALL, PICK_CALL.replace(" 2>/dev/null", ""), 1)),
    ("the picked pages dropped", lambda t: t.replace(PICK_TAKEN[0], "true", 1)),
    ("a failed pick carrying nothing", lambda t: t.replace(PICK_TAKEN[1], "true", 1)),
    ("the reviewer not told", lambda t: t.replace(PICK_TOLD, 'echo "."', 1)),
    ("the title printed", lambda t: t.replace(PICK_TITLE, "jq -r '.title // \"\"' \"$pr\"", 1)),
    ("the title made an output", lambda t: t.replace(PICK_TITLE, PICK_TITLE + '\n          echo "title=$(cat "$RUNNER_TEMP/title.txt")" >> "$GITHUB_OUTPUT"', 1)),
)


def _check_pick_loosenings():
    """Every loosening above, applied to review-product.yml, must be refused."""
    try:
        product = _read(PRODUCT_WORKFLOW)
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    if pick_faults(product):
        return 1  # the wiring checks say what
    bad = 0
    for what, loosen in PICK_LOOSENINGS:
        changed = loosen(product)
        if changed == product:
            print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against the "
                  "file as it stands, or it proves nothing" % (what, PRODUCT_WORKFLOW))
            bad += 1
        elif not pick_faults(changed):
            print("  wiring: %s with %s passes the pick's hold — the guard for it is gone"
                  % (PRODUCT_WORKFLOW, what))
            bad += 1
    if not bad:
        print("ok: a product read carries the roadmap item its pull request's title opens with and "
              "the PRODUCT.md sections that item names, naming every other part with its size and "
              "printing numbers alone; the picker was run on %d case(s), and each of %d loosenings "
              "was refused" % (len(PICK_CASES), len(PICK_LOOSENINGS)))
    return bad


# THE SLICE'S BRICK, PICKED BY RULE (Hemz-OS#445). A product that plans in
# QUEUE.md bricks titles its slices by brick ("B5 · ..."), and no roadmap item
# matches such a title, so its reader was given nothing of the brick unless the
# change touched it. Now a title that opens with a brick id the head's QUEUE.md
# holds also carries that brick's entry whole, the card its Card line names
# (through `add`, a path inside the product alone), and the MAP.md records its
# Map lines name, naming every other brick with its size and a record named and
# not there as missing. Held as the picker is: run here, not read, against the
# cases below, so a brick read out of the middle of a title, a card outside the
# product, a record cut short or run on, or a summary that prints the product's
# words into the public log each turns the check red.
BRICK_CALL = ("if python3 - \"$t/title.txt\" \"$t/carried.QUEUE.md\" \"$t/carried.MAP.md\" "
              "\"$t/bricked.txt\" \"$t/card.txt\" 2>/dev/null <<'PY'")
BRICK_FEED = ('for f in QUEUE.md MAP.md; do g show "$SHA:$f" > "$t/carried.$f" 2>/dev/null '
              '|| : > "$t/carried.$f"; done')
BRICK_TAKEN = 'cat "$t/bricked.txt" >> "$pages"'
BRICK_CARD = ('else add "$card" || printf \'\\n===== %s: named by the brick\'"\'"\'s Card line, and not in '
              'this product =====\\n\' "$card" >> "$pages"; fi')
BRICK_FAILED = ('echo "the slice\'s brick could not be picked, so this read carries QUEUE.md and MAP.md '
                'only where the change touches them"')
BRICK_FAILED_READ = ("printf '\\n===== the slice'\"'\"'s brick could not be picked; QUEUE.md and MAP.md "
                     "are carried only where the change touches them =====\\n' >> \"$pages\"")
BRICK_TOLD = ('echo "A title that opens with a brick id (B5) also carries that brick\'s QUEUE.md entry, '
              'its card and the MAP.md records it names."')
BRICK_TITLE_GONE = 'rm -f "$t/carried.roadmap.json" "$t/carried.PRODUCT.md" "$t/picked.txt" "$t/title.txt"'
BRICK_SAID = re.compile(r"^bricked: (the slice's brick|no brick); \d+ of \d+ MAP record\(s\) carried; "
                        r"(a card named|no card); \d+ of \d+ bytes\n$")
BRICK_OPENING = "# QUEUE\n\nHow the queue is worked: OPENING-WORDS.\n\n"
# (the heading, the entry's lines). B51 stands ahead of B5, so a heading
# matched by its start alone takes the wrong brick.
BRICK_BRICKS = (
    ("B1 · First brick", "Status: live\nCard: cards/B1.md\nMap:\n- A1 · The first job, here.\n"
                         "- docs/plan.md · a path, not a record\nDone when: ONE-DONE\n\n"),
    ("B51 · Out of bounds", "Status: planned\nCard: cards/../../outside.md\nMap: none\n\n"),
    ("B5 · Fifth brick", "Status: building\nCard: `cards/B5.md`\nMap:\n- A1 · The first job again.\n"
                         "- C2b · The second job.\n- Z9 · Named, and no record.\n- none\n"
                         "Locked:\n- E3 · a locked line, not the map\nDone when: FIVE-DONE\n\n"),
    ("B52 · Rooted", "Status: planned\nCard: /etc/cards/B52.md\nMap: D4 · On the field's own line.\n\n"),
    ("B6 · No card", "Status: planned\nMap: none\nDone when: SIX-DONE\n"),
)
BRICK_QUEUE = BRICK_OPENING + "".join("## %s\n%s" % b for b in BRICK_BRICKS)
# (the id, its record's own words, words after it that are not its record)
BRICK_RECORDS = (("A1", "**A1 · The first job** — rank 1.\nALPHA-RECORD\n\n**An aside in bold**, still A1's.\n"
                  "ALPHA-TAIL\n"),
                 ("C2b", "**C2b · The second job**\nCHARLIE-RECORD\n\n"),
                 ("D4", "**D4 · A job left out**\nDELTA-RECORD\n"),
                 ("E3", "**E3 · A locked job**\nECHO-RECORD\n"))
BRICK_MAP = ("# MAP\n\nMAP-OPENING\n\n## Home one\n\n" + BRICK_RECORDS[0][1] + BRICK_RECORDS[1][1]
             + "## Home two\nHOME-TWO-WORDS\n" + BRICK_RECORDS[2][1] + BRICK_RECORDS[3][1])
# (the title, QUEUE.md, MAP.md, the brick carried or "", the records carried,
# the records named as missing, the card named or "")
BRICK_CASES = (
    ("B5 · Fifth brick lands", BRICK_QUEUE, BRICK_MAP, "B5", ["A1", "C2b"], ["Z9"], "cards/B5.md"),
    ("B5: the colon form", BRICK_QUEUE, BRICK_MAP, "B5", ["A1", "C2b"], ["Z9"], "cards/B5.md"),
    ("B1 · First brick", BRICK_QUEUE, BRICK_MAP, "B1", ["A1"], [], "cards/B1.md"),
    ("B5 · with no map page", BRICK_QUEUE, "", "B5", [], ["A1", "C2b", "Z9"], "cards/B5.md"),
    ("B51 · out of bounds", BRICK_QUEUE, BRICK_MAP, "B51", [], [], ""),
    ("B52 · rooted", BRICK_QUEUE, BRICK_MAP, "B52", ["D4"], [], ""),
    ("B6 · no card", BRICK_QUEUE, BRICK_MAP, "B6", [], [], ""),
    ("B5x lands", BRICK_QUEUE, BRICK_MAP, "", [], [], ""),
    ("Fix: B5 lands", BRICK_QUEUE, BRICK_MAP, "", [], [], ""),
    ("The fix B5 needed", BRICK_QUEUE, BRICK_MAP, "", [], [], ""),
    ("B7 · not in the queue", BRICK_QUEUE, BRICK_MAP, "", [], [], ""),
    ("B5 · with no queue", "", BRICK_MAP, "", [], [], ""),
    ("P2b lands", BRICK_QUEUE, BRICK_MAP, "", [], [], ""),
    ("", BRICK_QUEUE, BRICK_MAP, "", [], [], ""),
)


def bricks(program, cases):
    """Run the brick picker on each case. Per case, (exit status, what it printed, the pages
    it wrote, the card it named)."""
    with tempfile.TemporaryDirectory() as d:
        argvs = []
        for n, (title, queue, plan) in enumerate(cases):
            names = [os.path.join(d, "%s%d" % (k, n)) for k in ("title", "queue", "map", "out", "card")]
            for name, body in zip(names, (title, queue, plan)):
                with open(name, "w", encoding="utf-8") as f:
                    f.write(body)
            argvs.append(names)
        for name, body in (("program", program), ("cases", json.dumps(argvs)),
                           ("harness", PICK_HARNESS)):
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(body)
        try:
            p = subprocess.run([sys.executable, os.path.join(d, "harness"), os.path.join(d, "program"),
                                os.path.join(d, "cases")], capture_output=True, text=True, timeout=60)
            said = json.loads(p.stdout)
        except (OSError, subprocess.SubprocessError, ValueError):
            return [None] * len(cases)
        got = []
        for (rc, printed), argv in zip(said, argvs):
            try:
                pages = open(argv[3], encoding="utf-8").read()
                card = open(argv[4], encoding="utf-8").read()
            except OSError:
                pages = card = None
            got.append((rc, printed, pages, card))
    return got


def brick_faults(text):
    """What a product read has lost of carrying the slice's brick by rule, and saying so."""
    lost = []
    gather, read = _step_span(text, "Gather what the reviewer reads"), _step_span(text, "Read it")
    g = text[gather[0]:gather[1]] if gather else ""
    for line, why in ((BRICK_FEED, "QUEUE.md and MAP.md read from the head the read is of"),
                      (BRICK_TAKEN, "the brick's pages carried, so the pages picked are the pages read"),
                      (BRICK_CARD, "the card carried through `add`, under the same budget, and named when "
                                   "the product does not hold it"),
                      (BRICK_FAILED, "a failed brick pick said, in words that name nothing of the product's"),
                      (BRICK_FAILED_READ, "a failed brick pick said to the reader too, not only the log")):
        if line not in g:
            lost.append("%s (`%s`)" % (why, line))
    if not read or BRICK_TOLD not in text[read[0]:read[1]]:
        lost.append("the reviewer told a brick's title carries its entry, card and records (`%s`)" % BRICK_TOLD)
    calls = [i for i, l in enumerate(g.splitlines()) if l.strip() == BRICK_CALL]
    gone = [i for i, l in enumerate(g.splitlines()) if l.strip() == BRICK_TITLE_GONE]
    if calls and (not gone or gone[0] < calls[0]):
        lost.append("the title kept until the brick is picked (`%s` after the brick's call)" % BRICK_TITLE_GONE)
    program = _picker(text, BRICK_CALL)
    if program is None:
        lost.append("the brick picker, called as `%s` — the title and the two pages, never the diff, "
                    "its errors kept out of this public log" % BRICK_CALL)
        return lost
    runs = bricks(program, [c[:3] for c in BRICK_CASES])
    for (title, queue, plan, brick, records, missing, card), got in zip(BRICK_CASES, runs):
        case = "on a title %r%s%s" % (title, "" if queue else ", with no QUEUE.md",
                                       "" if plan else ", with no MAP.md")
        if got is None:
            lost.append("a brick picker that can be run %s" % case)
            continue
        rc, printed, pages, named = got
        if rc != 0 or pages is None:
            lost.append("a brick pick made %s (it exited %s)" % (case, rc))
            continue
        if not BRICK_SAID.match(printed) or (title and title in printed) or "B5" in printed:
            lost.append("a summary of numbers alone %s (it printed %r)" % (case, printed))
        if named != card:
            lost.append("card %r named %s (it named %r)" % (card or "none", case, named))
        if not brick:
            if pages.count("\n===== ") > 1 or pages.count("\n") > 2 or "QUEUE.md" not in pages:
                lost.append("no brick carried, in one line saying so, %s (it wrote %r)" % (case, pages))
            continue
        heads = re.findall(r"^## (B\d+) · ", pages, re.M)
        if heads != [brick]:
            lost.append("brick %s's entry carried alone %s (it carried %s)" % (brick, case, heads))
        for heading, body in BRICK_BRICKS:
            part = "## %s\n%s" % (heading, body)
            named_out = "\n===== QUEUE.md, %s: %d bytes, left out: " % (heading, len(part.encode()))
            mine = heading.startswith(brick + " · ")
            if mine and (part not in pages or named_out in pages):
                lost.append("brick %s's entry carried whole %s" % (brick, case))
            if not mine and (named_out not in pages or part in pages):
                lost.append("%s named with its size and left out %s" % (heading, case))
        if "OPENING-WORDS" in pages or "\n===== QUEUE.md's opening: %d bytes, left out: " \
                % len(BRICK_OPENING.encode()) not in pages:
            lost.append("QUEUE.md's opening named with its size and left out %s" % case)
        for rid, words in BRICK_RECORDS:
            if (rid in records) != (words in pages):
                lost.append("record %s %s %s" % (rid, "carried whole" if rid in records else "left out", case))
        for words in ("MAP-OPENING", "HOME-TWO-WORDS"):
            if words in pages:
                lost.append("a record ended at the next record or heading %s" % case)
        said_missing = re.findall(r"^===== MAP\.md (\S+): named by the brick's Map, and no such record =====$",
                                  pages, re.M)
        if said_missing != missing:
            lost.append("exactly the records named and not there named as missing %s (it named %s, not %s)"
                        % (case, said_missing, missing))
    return lost


# Each must turn the brick's hold red on review-product.yml.
BRICK_LOOSENINGS = (
    ("a brick found anywhere in the title", lambda t: t.replace('brick = re.match(r"B\\d+", title)', 'brick = re.search(r"B\\d+", title)', 1)),
    ("a brick id read as the start of a longer word", lambda t: t.replace("if brick and title[brick.end():][:1].isalnum():", "if False:", 1)),
    ("a brick's heading matched by its start alone", lambda t: t.replace('p.startswith("## %s · " % brick.group())', 'p.startswith("## %s" % brick.group())', 1)),
    ("a left-out brick unnamed", lambda t: t.replace("bytes, left out: not the slice's brick\"\n", "bytes\"\n", 1)),
    ("a brick's size misstated", lambda t: t.replace("% (other.splitlines()[0][3:].strip(), len(other.encode())))", "% (other.splitlines()[0][3:].strip(), len(other)))", 1)),
    ("a card climbing out of the product", lambda t: t.replace(' or ".." in path.split("/")', "", 1)),
    ("a rooted card carried", lambda t: t.replace('path.startswith("/") or ', "", 1)),
    ("a list outside Map read as the map", lambda t: t.replace('listing = field.group() == "Map:"', "listing = True", 1)),
    ("Map's own line ignored", lambda t: t.replace('line = "- " + line[4:].strip() if listing else line', "pass", 1)),
    ("a path read as a record", lambda t: t.replace('named = re.match(r"- ([A-Z]+\\d+[a-z]?) · ", line)', 'named = re.match(r"- (\\S+) · ", line)', 1)),
    ("a record cut at any bold line", lambda t: t.replace('if RECORD.match(lines[n]) or lines[n].startswith("#")', 'if lines[n].startswith("**") or lines[n].startswith("#")', 1)),
    ("a record run past a heading", lambda t: t.replace('if RECORD.match(lines[n]) or lines[n].startswith("#")', "if RECORD.match(lines[n])", 1)),
    ("a missing record not named", lambda t: t.replace("named by the brick's Map, and no such record", "", 1)),
    ("the summary naming the brick", lambda t: t.replace('% ("the slice\'s brick" if entry is not None and brick', '% (brick.group() if entry is not None and brick', 1)),
    ("the diff handed to the brick picker", lambda t: t.replace(BRICK_CALL, BRICK_CALL.replace('"$t/card.txt"', '"$t/card.txt" "$t/diff.txt"'), 1)),
    ("the brick picker's errors printed", lambda t: t.replace(BRICK_CALL, BRICK_CALL.replace(" 2>/dev/null", ""), 1)),
    ("the queue read from main", lambda t: t.replace(BRICK_FEED, BRICK_FEED.replace('"$SHA:$f"', '"origin/$MAIN:$f"'), 1)),
    ("the brick's pages dropped", lambda t: t.replace(BRICK_TAKEN, "true", 1)),
    ("the card shown past the budget", lambda t: t.replace(BRICK_CARD, 'else g show "$SHA:$card" >> "$pages"; fi', 1)),
    ("a failed brick pick unsaid", lambda t: t.replace(BRICK_FAILED, "true", 1)),
    ("a failed brick pick unsaid to the reader", lambda t: t.replace(BRICK_FAILED_READ, "true", 1)),
    ("the reviewer not told", lambda t: t.replace(BRICK_TOLD, 'echo "."', 1)),
    ("the title gone before the brick is picked", lambda t: t.replace("          " + BRICK_TITLE_GONE + "\n", "", 1).replace(
        "          " + BRICK_FEED + "\n", "          " + BRICK_TITLE_GONE + "\n          " + BRICK_FEED + "\n", 1)),
)


def _check_brick_loosenings():
    """Every loosening above, applied to review-product.yml, must be refused."""
    try:
        product = _read(PRODUCT_WORKFLOW)
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    if brick_faults(product):
        return 1  # the wiring checks say what
    bad = 0
    for what, loosen in BRICK_LOOSENINGS:
        changed = loosen(product)
        if changed == product:
            print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against the "
                  "file as it stands, or it proves nothing" % (what, PRODUCT_WORKFLOW))
            bad += 1
        elif not brick_faults(changed):
            print("  wiring: %s with %s passes the brick's hold — the guard for it is gone"
                  % (PRODUCT_WORKFLOW, what))
            bad += 1
    if not bad:
        print("ok: a product read whose pull request's title opens with a brick carries its QUEUE.md "
              "entry, the card its Card line names and the MAP.md records its Map names, naming every "
              "other part with its size and printing numbers alone; the brick picker was run on %d "
              "case(s), and each of %d loosenings was refused" % (len(BRICK_CASES), len(BRICK_LOOSENINGS)))
    return bad


# THE SOURCE THE CHANGE IMPORTS, ONE HOP (decision 0010, 1a). A product read
# carried the diff and every file it touches, and nothing those files call, so
# a reader judged a call it could not see. Now each touched JS, TS or Python
# file's direct imports are carried too, resolved against the head's tree and
# nothing else. Held as the picker is: the linker is run here, not read,
# against the cases below, so a bare package followed, a path the tree does not
# hold, a Python import read at the wrong level, or a summary that prints a
# product's path into the public log each turns the check red.
LINK_CALL = ("if timeout 60 python3 - \"$t/tree.txt\" \"$t/touched.txt\" \"$t/sources\" \"$t/linked.txt\" "
             "2>/dev/null <<'PY'")
LINK_TREE = 'g ls-tree -r -z --name-only "$SHA" > "$t/tree.txt"'
LINK_MARK = ("printf '\\n===== the source the change imports by relative path, and the scripts "
             "a page loads, one hop; callers, tests, database rules and configuration only where touched or "
             "imported =====\\n' >> \"$pages\"")
LINK_TAKEN = ('while IFS= read -r -d \'\' f; do case "$carried" in *" $f "*) continue ;; esac; '
              'add "$f" || true; done < "$t/linked.txt"')
LINK_FAILED = ('echo "the source the change imports could not be linked, so this read carries the '
               'touched files alone"')
LINK_TOLD = ('echo "If the change cannot be judged because eligible evidence is missing, '
             'make a needs-context finding naming it."')
# The reader is told a failed link too, not only the log (#129's first read, 2).
LINK_FAILED_READ = ("printf '\\n===== the source the change imports could not be linked; only the "
                    "touched files are here =====\\n' >> \"$pages\"")
# What feeds the linker: the touched code of the kinds it reads, from the head (#129's first read, 4b).
LINK_KINDS = 'case "$f" in *.js|*.mjs|*.cjs|*.jsx|*.ts|*.tsx|*.py|*.html) ;; *) continue ;; esac'
LINK_FEED = 'g show "$SHA:$f" > "$t/sources/$n" 2>/dev/null || continue'
# The touched files' own loop, which the linked files must follow (#129's first read, 4a).
LINK_AFTER = ('if [ "$size" -gt 40000 ]; then part "$f" || true; else add "$f" || true; fi\n'
              '          done < "$t/touched.txt"\n')
LINK_HTML = ('<script src="hosting/queue.js?v=3"></script>\n<script src="/app.js"></script>\n'
             '<script src="https://cdn.example/x.js"></script><script src="//cdn.example/y.js"></script>\n'
             '<script type="module">import { l } from \'./hosting/lib.js\'</script>\n')
LINK_SAID = re.compile(r"^linked: \d+ file\(s\) imported by the \d+ touched code file\(s\) read\n$")
LINK_JS = ("import a from './a'\nimport React from 'react'\nimport { lib } from \"../lib\"\n"
           "import gone from './gone'\nexport { u } from './util'\nconst b = require('./b')\n"
           "const c = await import( './c' )\nimport './side.css'\n")
LINK_PY = ("from .x import y\nfrom .. import z\nimport pkg.mod\nimport os, json as j\n"
           "from . import (w,\n    v as vv, gone)\nfrom pkg.sub import x as xx\nfrom .... import far\n"
           "from pkg.sub import only\n")
# (the tree, the files touched, the touched code and its text, the files linked).
# The tree holds `app/react.js` beside the importer so that a bare `react`
# followed as if it were relative is caught, and `pkg/sub/z.py` is absent so
# that `from .. import z` read one level short finds nothing.
LINK_CASES = (
    (["app/main.js", "app/a.js", "app/react.js", "app/b.cjs", "app/c.tsx", "app/side.css",
      "app/util.js", "lib/index.ts", "lib/other.ts"],
     ["app/main.js", "app/util.js"],
     [("app/main.js", LINK_JS), ("app/util.js", "import { a } from './a.js'\n")],
     ["app/a.js", "lib/index.ts", "app/b.cjs", "app/c.tsx", "app/side.css"]),
    (["pkg/__init__.py", "pkg/sub/__init__.py", "pkg/sub/m.py", "pkg/sub/x.py", "pkg/z.py",
      "pkg/mod.py", "pkg/sub/w.py", "pkg/sub/v/__init__.py", "json.py", "pkg/sub/only.py"],
     ["pkg/sub/m.py"],
     [("pkg/sub/m.py", LINK_PY)],
     ["pkg/sub/x.py", "pkg/z.py", "pkg/sub/w.py", "pkg/sub/v/__init__.py", "pkg/sub/__init__.py",
      "pkg/sub/only.py", "pkg/mod.py", "json.py"]),
    (["app/main.ts", "app/a.ts", "README.md"], ["README.md", "app/main.ts"],
     [("app/main.ts", "// imports nothing\n")], []),
    (["app/main.ts", "app/a.ts"], ["app/main.ts", "app/a.ts"],
     [("app/main.ts", "import { a } from './a'\n")], []),
    (["README.md"], ["README.md"], [], []),
    # `https:/cdn.example/x.js` is what a remote src collapses to if followed as a path.
    (["the-quote.html", "hosting/queue.js", "hosting/lib.js", "app.js", "https:/cdn.example/x.js"],
     ["the-quote.html"],
     [("the-quote.html", LINK_HTML)], ["hosting/lib.js", "hosting/queue.js", "app.js"]),
)


def links(program, cases):
    """Run the linker on each case. Per case, (exit status, what it printed, the files it linked)."""
    with tempfile.TemporaryDirectory() as d:
        argvs = []
        for n, (tree, touched, sources, _) in enumerate(cases):
            names = [os.path.join(d, "%s%d" % (k, n)) for k in ("tree", "touched", "sources", "out")]
            os.mkdir(names[2])
            for name, paths in ((names[0], tree), (names[1], touched),
                                (os.path.join(names[2], "names"), [s[0] for s in sources])):
                with open(name, "w", encoding="utf-8") as f:
                    f.write("".join(p + "\0" for p in paths))
            for i, (_, body) in enumerate(sources):
                with open(os.path.join(names[2], str(i)), "w", encoding="utf-8") as f:
                    f.write(body)
            argvs.append(names)
        for name, body in (("program", program), ("cases", json.dumps(argvs)),
                           ("harness", PICK_HARNESS)):
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(body)
        try:
            p = subprocess.run([sys.executable, os.path.join(d, "harness"), os.path.join(d, "program"),
                                os.path.join(d, "cases")], capture_output=True, text=True, timeout=60)
            said = json.loads(p.stdout)
        except (OSError, subprocess.SubprocessError, ValueError):
            return [None] * len(cases)
        got = []
        for (rc, printed), argv in zip(said, argvs):
            try:
                linked = [l for l in open(argv[3], encoding="utf-8").read().split("\0") if l]
            except OSError:
                linked = None
            got.append((rc, printed, linked))
    return got


def link_faults(text):
    """What a product read has lost of carrying the source the change imports, one hop."""
    lost = []
    gather, read = _step_span(text, "Gather what the reviewer reads"), _step_span(text, "Read it")
    g = text[gather[0]:gather[1]] if gather else ""
    if LINK_TREE not in g:
        lost.append("the tree listed from the head the read is of (`%s`)" % LINK_TREE)
    for line, why in ((LINK_MARK, "the reader told where the linked source starts and what it is not"),
                      (LINK_TAKEN, "the linked files carried through `add`, under the same budget"),
                      (LINK_FAILED, "a failed link said, in words that name nothing of the product's"),
                      (LINK_FAILED_READ, "a failed link said to the reader too, not only the log"),
                      (LINK_KINDS, "the touched code of every kind the linker reads handed to it"),
                      (LINK_FEED, "the touched code read from the head the read is of")):
        if line not in g:
            lost.append("%s (`%s`)" % (why, line))
    if LINK_TAKEN in g and (LINK_AFTER not in g or g.index(LINK_TAKEN) < g.index(LINK_AFTER)):
        lost.append("the touched files carried before the linked ones, so the budget spends on the change first")
    if not read or LINK_TOLD not in text[read[0]:read[1]]:
        lost.append("the reviewer told to name eligible missing evidence (`%s`)" % LINK_TOLD)
    program = _picker(text, LINK_CALL)
    if program is None:
        lost.append("the linker, called as `%s` — the tree's names and the touched code, "
                    "its errors kept out of this public log" % LINK_CALL)
        return lost
    runs = links(program, LINK_CASES)
    for n, ((tree, touched, sources, want), got) in enumerate(zip(LINK_CASES, runs), 1):
        case = "in case %d" % n
        if got is None:
            lost.append("a linker that can be run %s" % case)
            continue
        rc, printed, linked = got
        if rc != 0 or linked is None:
            lost.append("a link made %s (it exited %s)" % (case, rc))
            continue
        if not LINK_SAID.match(printed) or [p for p in tree + touched if p in printed]:
            lost.append("a summary of numbers alone %s (it printed %r)" % (case, printed))
        if linked != want:
            lost.append("exactly the files imported, one hop, each once and none touched, %s "
                        "(it linked %s, not %s)" % (case, linked, want))
    return lost


# Each must turn the link's hold red on review-product.yml.
LINK_LOOSENINGS = (
    ("a bare package followed as if relative", lambda t: t.replace(r"""(\.\.?/[^"'\n]*)\1""", r"""([^"'\n]*)\1""", 1)),
    ("a folder's index not tried", lambda t: t.replace(' + [path + "/index" + e for e in JS])', ")", 1)),
    ("the extensions not tried", lambda t: t.replace('first([path] + [path + e for e in JS] + ', "first([path] + ", 1)),
    ("a path the tree does not hold linked", lambda t: t.replace("if c in tree), None)", "if c in tree), candidates[0])", 1)),
    ("a Python import's level ignored", lambda t: t.replace('base = "/".join(here[:len(here) - (len(dots) - 1)])', 'base = "/".join(here)', 1)),
    ("the names of `from . import` not read as modules", lambda t: t.replace("found.append(module(base, words[0]))", "pass", 1)),
    ("an absolute from-import's names not read as modules", lambda t: t.replace('found.append(module("", dotted + "." + words[0]))', "pass", 1)),
    ("the linker unbounded", lambda t: t.replace(LINK_CALL, LINK_CALL.replace("timeout 60 ", ""), 1)),
    ("an absolute Python import ignored", lambda t: t.replace("found.append(module(\"\", words[0]))", "pass", 1)),
    ("a touched file linked again", lambda t: t.replace(" and path not in touched", "", 1)),
    ("a linked file's path printed", lambda t: t.replace("% (len(chosen), importers))", "% (len(chosen), importers), *chosen)", 1)),
    ("the linker's errors printed", lambda t: t.replace(LINK_CALL, LINK_CALL.replace(" 2>/dev/null", ""), 1)),
    ("the tree listed from main", lambda t: t.replace(LINK_TREE, LINK_TREE.replace('"$SHA"', '"origin/$MAIN"'), 1)),
    ("the linked files dropped", lambda t: t.replace(LINK_TAKEN, "true", 1)),
    ("the marker line removed", lambda t: t.replace(LINK_MARK, "true", 1)),
    ("a failed link unsaid", lambda t: t.replace(LINK_FAILED, "true", 1)),
    ("the reviewer not told", lambda t: t.replace(LINK_TOLD, 'echo "."', 1)),
    ("a failed link unsaid to the reader", lambda t: t.replace(LINK_FAILED_READ, "true", 1)),
    ("Python not handed to the linker", lambda t: t.replace(LINK_KINDS, LINK_KINDS.replace("|*.py", ""), 1)),
    ("a page not handed to the linker", lambda t: t.replace(LINK_KINDS, LINK_KINDS.replace("|*.html", ""), 1)),
    ("the touched code read from main", lambda t: t.replace(LINK_FEED, LINK_FEED.replace('"$SHA:$f"', '"origin/$MAIN:$f"'), 1)),
    ("a page's own script src ignored", lambda t: t.replace("for quote, src in SRC.findall(text):", "for quote, src in []:", 1)),
    ("a remote script followed", lambda t: t.replace(' or ":" in src.split("/")[0]:', ":", 1)),
    ("the linked files carried before the touched ones", lambda t: _link_first(t)),
)


def _link_first(t):
    """The linker's block moved ahead of the touched files' own loop."""
    start = t.find('          carried=" roadmap.json PRODUCT.md "\n')
    end = t.find(LINK_AFTER, start)
    link_end = t.find('          rm -rf "$t/tree.txt"', end)
    if min(start, end, link_end) < 0:
        return t
    loop = t[start:end + len(LINK_AFTER)]
    return t[:start] + t[end + len(LINK_AFTER):link_end] + loop + t[link_end:]


def _check_link_loosenings():
    """Every loosening above, applied to review-product.yml, must be refused."""
    try:
        product = _read(PRODUCT_WORKFLOW)
    except OSError as e:
        print("  wiring: %s" % e)
        return 1
    if link_faults(product):
        return 1  # the wiring checks say what
    bad = 0
    for what, loosen in LINK_LOOSENINGS:
        changed = loosen(product)
        if changed == product:
            print("  wiring: the loosening '%s' no longer applies to %s — rewrite it against the "
                  "file as it stands, or it proves nothing" % (what, PRODUCT_WORKFLOW))
            bad += 1
        elif not link_faults(changed):
            print("  wiring: %s with %s passes the link's hold — the guard for it is gone"
                  % (PRODUCT_WORKFLOW, what))
            bad += 1
    if not bad:
        print("ok: a product read carries, beside the files a change touches, the source they "
              "import directly, one hop, resolved against the head's tree alone and printing "
              "numbers alone; the linker was run on %d case(s), and each of %d loosenings was "
              "refused" % (len(LINK_CASES), len(LINK_LOOSENINGS)))
    return bad


# canary_red loosened: each must fail one of _check_main's cases.
CANARY_RED_LOOSENINGS = (
    ("a merged-in commit walked to", lambda t: t.replace('if want is not None and c.get("sha") != want:',
                                                         "if False:", 1)),
    ("a merge's second parent followed", lambda t: t.replace('(c.get("parents") or [None])[0]',
                                                             '(c.get("parents") or [None])[-1]', 1)),
    ("a push head with no canary passed over", lambda t: t.replace("                return c.get(\"sha\")\n            continue",
                                                                   "                continue\n            continue", 1)),
)


# What owes a read, loosened: (the function, what is lost, how). Each must fail one of _check_main's cases.
OWED_LOOSENINGS = (
    ("owes_read", "the risky classes dropped", lambda t: t.replace("risky(path) or ", "", 1)),
    ("owes_read", "the session's own locks dropped", lambda t: t.replace("p.startswith(LOCK_DIRS) or ", "", 1)),
    ("owes_read", "the lock pages dropped", lambda t: t.replace(" or p in {name.lower() for name in LOCK_PAGES}", "", 1)),
    ("owes_read", "case telling two names apart", lambda t: t.replace("p = path.lower()", "p = path", 1)),
    ("read_owed", "an empty list owing nothing", lambda t: t.replace("not listed or ", "", 1)),
    ("read_owed", "the cap ignored", lambda t: t.replace(" or len(listed) >= FILES_CAP", "", 1)),
    ("read_owed", "the old name of a renamed file ignored",
     lambda t: t.replace('            got.append(f.get("previous_filename"))\n', "            pass\n", 1)),
    ("read_owed", "a rename with no old name trusted", lambda t: t.replace('f.get("status") == "renamed" or ', "", 1)),
    ("read_owed", "an unreadable name passed over", lambda t: t.replace(
        "            return OWED_LIST\n        names", "            continue\n        names", 1)),
    ("read_owed", "one owing file outvoted by the rest", lambda t: t.replace("if any(", "if all(", 1)),
    ("lands_as_listed", "another branch taken for main", lambda t: t.replace(
        '(pull.get("base") or {}).get("ref") == "main"', "bool(pull)", 1)),
    ("lands_as_listed", "a head that moved taken for this one", lambda t: t.replace(
        '(pull.get("head") or {}).get("sha") == head', "bool(pull)", 1)),
    ("main", "where it lands never asked", lambda t: t.replace(" if lands_as_listed(json.load(r), head) else OWED_BASE", "", 1)),
    ("main", "a finding outranked by a change that owes no read",
     lambda t: t.replace("if owed is None and answer != FINDINGS:\n        print", "if owed is None:\n        print", 1)),
    ("main", "an owed read waived", lambda t: t.replace("owed = read_owed(listed)", "owed = None", 1)),
    ("main", "the log's line owed only beside a read",
     lambda t: t.replace("if unlogged(files):", "if owed is not None and unlogged(files):", 1)),
)


# main_red loosened: each must fail one of _check_selftest_plan's cases of main's walk.
MAIN_RED_LOOSENINGS = (
    ("a merged-in commit walked to", lambda t: t.replace("if want is not None and sha != want:", "if False:", 1)),
    ("a merge's second parent followed", lambda t: t.replace("((parents or [None])[0] or [None])[0]",
                                                             "((parents or [None])[0] or [None])[-1]", 1)),
    ("a push head with no check passed over", lambda t: t.replace('return "has not run on %s" % sha[:12]',
                                                                  "continue", 1)),
    ("the parents GitHub lists dropped", lambda t: t.replace('[(p or {}).get("sha") for p in c.get("parents") or []]',
                                                             "[]", 1)),
)


def _run(conclusion=None, status="completed", app=REVIEWER_APP_ID, name=REVIEWER_CHECK, sha=None):
    return {"app": None if app is None else {"id": app}, "name": name,
            "head_sha": sha, "status": status, "conclusion": conclusion}


def _check_main():
    """main() is RUN, against a GitHub that answers from a dictionary.

    Every case above hands verdict() a list. main() is what actually runs in CI,
    and it chooses which endpoints to ask for — so a rule only main() calls is a
    rule no case above reaches, and an endpoint that quietly stops being fetched
    is the same failure wearing a different coat. Both were findings on #46, and
    the proofs that answered them lived in a session's scratchpad and died with
    its container. These live here, and run on every push.

    It asserts WHAT MAIN ASKED GITHUB FOR as well as what it concluded. The fake
    checks the two PR endpoints and the protected assignment, so the day somebody reinstates the
    reviews or comments fetch — the routes retired with Codex — this goes red
    rather than quietly reading prose again.
    """
    head = "090e429a31cd5f0b2e4d7a1c9b8e6f4d2a1c3b5e"
    ok, findings = _run("success", sha=head), _run("failure", sha=head)
    ok["external_id"] = "a" * 40
    # files, check runs, exit code, must appear in the output, what it is
    cases = [
        ([{"filename": "library/money.md"}], [dict(ok, external_id="b" * 40)], 1, "stale", "old configuration"),
        ([{"filename": "library/money.md"}], [dict(ok, external_id=None)], 1, "missing", "no assignment proof"),
        ([{"filename": "README.md"}], [findings, ok], 1, "blocking finding", "a switch never erases a blocker"),
        ([{"filename": "review-gate.py"}], [ok], 0, "note:",
         "a change to the gate itself, read clean, opens — the deadlock his ruling created"),
        ([{"filename": ".github/workflows/check.yml"}], [ok], 0, "note:",
         "and so does a change to a workflow"),
        ([{"filename": "README.md"}], [ok], 0, "ok:", "an ordinary change opens"),
        ([{"filename": "review-gate.py"}], [findings], 1, "note:",
         "findings on a gate change are red, and it is still announced as one"),
        ([{"filename": "library/money.md"}], [], 1, "no reviewer has read", "an unread commit that owes a read is red"),
        ([{"filename": "library/money.md"}], [_run("success", app=ACTIONS_APP, sha=head)], 1,
         "no reviewer has read",
         "and so is a clean run from the App every workflow token here holds"),
        ([{"filename": "library/money.md"}], [_run(status="in_progress", sha=head)], 1,
         "no reviewer has read", "a run that has not finished is not a read, and is red"),
        ([{"filename": "review-gate.py"}], [], 1, "note:",
         "an unread change to the gate is red, and still announced as one"),
        ([{"filename": ".github/workflows/a\n::stop-commands::x.yml"}], [ok], 0, "note:",
         "a workflow whose name carries a line break is announced, and starts no command"),
    ]
    # THE CANARY HOLD: main's newest commits, newest first, each with its
    # canary check runs. The newest canary that ran decides; one skipped or
    # cancelled says nothing.
    canary = lambda c, at="2026-10-06T20:00:00Z": dict(_run(c, app=ACTIONS_APP), name=CANARY_CHECK, completed_at=at)
    # Both pushes are dated from now, so the cases mean the same whenever they run (#162's read).
    young = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 60))
    old = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 86400))
    red, green = [("m2", [canary("failure")])], [("m2", [canary("success")])]
    cases += [
        ([{"filename": "review-gate.py"}], [ok], 1, "the canary failed on main at m2",
         "a machinery change read clean is held while the newest canary on main is red", red),
        ([{"filename": "README.md"}], [ok], 0, "ok:",
         "an ordinary change is not held by a red canary, nor asks after one", red),
        ([{"filename": "review-gate.py"}], [ok], 0, "note:", "a green canary holds nothing", green),
        ([{"filename": "model-registry/registry.json"}], [ok], 1, "the canary failed on main at m1",
         "a canary skipped on the newest commit says nothing; the one before it, red, holds",
         [("m3", [canary("skipped")]), ("m2", [canary("skipped")]), ("m1", [canary("failure")])]),
        ([{"filename": "review-gate.py"}], [ok], 1, "the canary failed on main at m2",
         "a push to main with no canary at all, past the minutes one takes to appear, holds: canary.yml did not run",
         [("m2", []), ("m1", [canary("success")])]),
        ([{"filename": "review-gate.py"}], [ok], 0, "note:",
         "a push of a minute ago whose canary has not appeared yet says nothing; the green before it decides",
         [("m2young", []), ("m1", [canary("success")])]),
        ([{"filename": "board/build.py"}], [ok], 0, "note:",
         "a red canary re-run green on the same commit holds nothing",
         [("m2", [canary("failure", "2026-10-06T20:00:00Z"), canary("success", "2026-10-06T21:00:00Z")])]),
        ([{"filename": "review-gate.py"}], [ok], 0, "note:",
         "a canary job skipped on a words-only merge, named by its unevaluated expression, says nothing; the green before it decides",
         [("m2", [dict(canary("skipped"), name="(inputs.probe == '' || inputs.probe == 'none') && 'canary' || "
                                                  "format('canary probe {0}', inputs.probe)")]),
          ("m1", [canary("success")])]),
        ([{"filename": "review-gate.py"}], [ok], 1, "the canary failed on main at m2",
         "a failure under the unevaluated expression is no green either: only a skipped one is passed over",
         [("m2", [dict(canary("failure"), name="(inputs.probe == '' || inputs.probe == 'none') && 'canary' || x")]),
          ("m1", [canary("success")])]),
        ([{"filename": ".github/workflows/review.yml"}], [ok], 0, "note:",
         "a failure under another name, or from another app, is no canary",
         [("m2", [dict(canary("failure"), name="canary probe"), dict(canary("failure"), app={"id": 1}),
                  canary("success")])]),
        # A MERGED-IN COMMIT WAS NEVER PUSHED (13 October 2026): a merge's second
        # parent gets no canary, and held every machinery pull request (#201's
        # 453b128 bringing in 5bb0410). Listed by date, it sits among the first parents.
        ([{"filename": "review-gate.py"}], [ok], 0, "note:",
         "a merge head whose canary skipped says nothing, and its second parent, never pushed, has none to say; "
         "the first parent's green decides",
         [("m3", [canary("skipped")], ["m1", "m2side"]), ("m2side", []), ("m1", [canary("success")])]),
        ([{"filename": "review-gate.py"}], [ok], 1, "the canary failed on main at m3",
         "a merge head with no canary at all, past the grace, still holds; a green merged in under it vouches for nothing",
         [("m3", [], ["m1", "m2side"]), ("m2side", [canary("success")]), ("m1", [canary("success")])]),
        ([{"filename": "review-gate.py"}], [ok], 1, "the canary failed on main at m1",
         "and the first parent's red under a merge head whose canary skipped still holds",
         [("m3", [canary("skipped")], ["m1", "m2side"]), ("m2side", [canary("success")]), ("m1", [canary("failure")])]),
    ]
    # Every case above that changes what runs carries its upgrade-log line, so each says what
    # it said before; the cases after hold the log itself (#222).
    log = {"filename": UPGRADE_LOG}
    cases = [(c[0] + [log] if unlogged([f["filename"] for f in c[0]]) else c[0],) + tuple(c[1:]) for c in cases]
    nolog = "adds no line to %s" % UPGRADE_LOG
    cases += [
        ([{"filename": "review-gate.py"}], [ok], 1, nolog, "a gate change read clean with no upgrade-log line is red"),
        ([{"filename": ".github/workflows/build-board.yml"}], [findings], 1, "note:",
         "and an unlogged workflow change with findings is red, announced as a gate change"),
        ([{"filename": "board/robots.txt"}], [ok], 1, nolog, "a change to the Roadmap needs its line too"),
        ([{"filename": "model-registry/registry.json"}], [ok], 1, nolog, "and so does a change to the model registry"),
        ([{"filename": "product-reads/reads.py"}], [ok], 1, nolog, "and to the product reads"),
        ([{"filename": "board/build.py"}, log], [ok], 0, "note:", "with its line, a change to what runs opens"),
        ([{"filename": "library/money.md"}], [ok], 0, "ok:", "a page alone needs no line"),
        ([{"filename": ".github/workflows/a\n::stop-commands::x.yml"}], [ok], 1, nolog,
         "an unlogged change says so without printing a name it carries"),
    ]
    # WHICH CHANGES OWE A READ (R-2026-12-29u, the fourth): each file is spelt out here,
    # never taken from the rule, so a lock dropped from it fails a case.
    free, owes, unsure = "owes no paid read", OWED_FILE, OWED_LIST
    page = {"filename": "README.md"}
    aimed = {"base": {"ref": "main"}, "head": {"sha": head}}
    cases += [
        ([page], [], 0, free, "a page that is no lock, unread, goes green on the free checks and says so"),
        ([page, {"filename": "library/hypersolid.md"}, {"filename": "library/juku-style.css"},
          {"filename": "library/board-proposals-card.png"}, {"filename": "juku-library/DECISION-0001.md"}], [], 0, free,
         "and so do several, a picture and a stylesheet among them"),
        ([page], [_run("neutral", sha=head)], 0, free, "a read that could not be made holds nothing nobody owed"),
        ([page], [dict(ok, external_id="b" * 40)], 0, free, "nor does an old clean read"),
        ([page], [findings], 1, "blocking finding", "a finding left on the commit keeps it red, owed or not"),
        ([page, {"filename": "review-gate.py"}, log], [], 1, owes, "one file that owes a read among others owes it for all"),
        ([{"filename": "board/robots.txt"}], [], 1, nolog, "a change that owes no read still owes its upgrade-log line"),
        ([{"filename": "board/robots.txt"}, log], [], 0, free, "and with it goes green on the free checks"),
        ([], [], 1, unsure, "an empty file list owes a read"),
        ([{"filename": None}], [], 1, unsure, "a file with no name owes a read"),
        (["README.md"], [], 1, unsure, "a list in a shape GitHub does not give owes a read"),
        ([{"filename": "library/p%d.md" % i} for i in range(3000)], [], 1, unsure, "a list at GitHub's cap owes a read"),
        ([{"filename": "library/p%d.md" % i} for i in range(2999)], [], 0, free, "one short of the cap is whole"),
        ([], [ok], 0, "ok:", "and a clean read opens any of them"),
        ([dict(page, status="renamed", previous_filename="library/money.md")], [], 1, owes,
         "a lock page renamed away owes a read under its old name"),
        ([{"filename": "library/money.md", "status": "renamed", "previous_filename": "library/old.md"}], [], 1, owes,
         "a page renamed into a lock owes one under its new name"),
        ([dict(page, status="renamed", previous_filename="library/old.md")], [], 0, free, "a page renamed to a page owes none"),
        ([dict(page, status="renamed")], [], 1, unsure, "a rename whose old name is missing owes a read"),
        ([page], [], 1, OWED_BASE, "a pull request aimed at another branch lists less than main would get",
         [], dict(aimed, base={"ref": "work"})),
        ([page], [], 1, OWED_BASE, "one whose head has moved lists another commit's files", [], dict(aimed, head={"sha": "0" * 40})),
        ([page], [], 1, OWED_BASE, "one GitHub answers with nothing about proves nothing", [], []),
        ([page], [ok], 0, "has read", "and a clean read opens one aimed at another branch", [], dict(aimed, base={"ref": "work"})),
    ]
    for lock in ("HOW-WE-BUILD.md", "CHARTER.md", "RICH-DATA.md", "library/reviewer.md", "library/session-changeover.md",
                 "library/changing-the-rulebook.md", "library/money.md", "library/model-registry.md", "library/two-stacks.md",
                 ".claude/size.py", ".claude/settings.json", ".claude/anything-new.md", ".Claude/Size.py"):
        cases.append(([{"filename": lock}], [], 1, owes, "%s is a safety lock, and owes a read" % lock))
    for lock in ("AGENTS.md", "library/deploy.md", "library/carries-sessions.md", "library/his-opener.md", "till.html",
                 "customer-list.js", "login.html", "supabase/a.sql", "app/deploy.sh", "a-kind-nobody-named.xyz"):
        cases.append(([{"filename": lock}], [], 1, owes, "%s is risky by name, and owes a read" % lock))
    real = urllib.request.urlopen

    def run(files, runs, code, must, what, *rest, say=print):
        bad = 0
        main_commits = rest[0] if rest else []
        pull = rest[1] if len(rest) > 1 else aimed
        named = [f["filename"] for f in files if isinstance(f, dict) and f["filename"]]
        machine = machinery(named)
        # The changed files and the head's check runs, the pull request itself when
        # it could go green with no read, and on a machinery change main's commits
        # and their canaries; never anything else.
        need = {"/repos/o/r/commits/%s/check-runs" % head, "/repos/o/r/pulls/7/files"}
        if must in (free, OWED_BASE) or pull is not aimed:
            need.add("/repos/o/r/pulls/7")
        allowed = need | (set() if must in (owes, unsure, "blocking finding") else {"/repos/o/r/pulls/7"}) | {REGISTRY_PATH} | ({"/repos/o/r/commits"} | {"/repos/o/r/commits/%s/check-runs" % m[0] for m in main_commits}
                          if machine else set())
        # Each commit's first parent is the next listed, unless the case names its parents.
        parents = {m[0]: m[2] if len(m) > 2 else [n[0] for n in main_commits[i + 1:i + 2]]
                   for i, m in enumerate(main_commits)}
        asked = []

        def fake(req, *a, **k):
            parts = urllib.parse.urlsplit(req.full_url)
            if parts.path == REGISTRY_PATH:
                assert req.full_url == "https://api.github.com" + REGISTRY_PATH + "?ref=main"
                assert not req.has_header("Authorization")
                asked.append(parts.path)
                return io.BytesIO(json.dumps({"sha": "a" * 40}).encode())
            asked.append(parts.path)
            # Page two onwards is empty, or _pages() would paginate for ever.
            first = urllib.parse.parse_qs(parts.query).get("page", ["1"])[0] == "1"
            if parts.path.endswith("/files"):
                body = files if first else []
            elif parts.path == "/repos/o/r/pulls/7":
                body = pull
            elif parts.path == "/repos/o/r/commits":
                body = [{"sha": m[0], "commit": {"committer": {"date": young if m[0].endswith("young") else old}},
                         "parents": [{"sha": p} for p in parents[m[0]]]} for m in main_commits]
            elif parts.path.endswith("/check-runs") and head not in parts.path:
                body = {"check_runs": {m[0]: m[1] for m in main_commits}[parts.path.split("/")[-2]] if first else []}
            elif parts.path.endswith("/check-runs"):
                body = {"check_runs": runs if first else []}
            else:
                raise AssertionError("main() asked GitHub for %s, which this gate does not "
                                     "read — the prose routes went with Codex" % parts.path)
            return io.BytesIO(json.dumps(body).encode())

        out = io.StringIO()
        stdout = sys.stdout
        urllib.request.urlopen = fake
        sys.stdout = out
        try:
            got = main(["review-gate.py", "o/r", "7", head, "token"])
        except AssertionError as e:
            urllib.request.urlopen, sys.stdout = real, stdout
            say("  main: %s — %s" % (what, e))
            return 1
        finally:
            urllib.request.urlopen, sys.stdout = real, stdout
        said = out.getvalue()
        if got != code:
            say("  main: %s — expected exit %d, got %d (%s)" % (what, code, got, said.strip()))
            bad += 1
        if must not in said:
            say("  main: %s — expected %r in the output, got %r" % (what, must, said.strip()))
            bad += 1
        # A gate change is announced on the check as well as in its log, and
        # nothing else is: an annotation on every change would teach the same
        # blindness a green tick does.
        noticed = any(l.startswith("::notice ") for l in said.splitlines())
        gate = bool(touches_the_gate(named))
        if noticed != gate or gate != ("note:" in said):
            say("  main: %s — %s" % (what, "announced in the log but not on the check"
                                     if gate else "annotated, and it is not a gate change"))
            bad += 1
        # And nothing else it prints is a runner command: the file names are the
        # pull request's writing, and one could otherwise start its own.
        stray = [l for l in said.splitlines()
                 if l.startswith("::") and not l.startswith("::notice title=")]
        if stray:
            say("  main: %s — a line the runner would obey: %r" % (what, stray[0]))
            bad += 1
        if not need <= set(asked) <= allowed or machine != ("/repos/o/r/commits" in asked):
            say("  main: %s — asked GitHub for %s; it must ask for %s, and on a machinery change "
                "main's commits, within %s" % (what, sorted(set(asked)), sorted(need), sorted(allowed)))
            bad += 1
        return bad

    bad = sum(run(*c) for c in cases)
    for p in LOCK_PAGES:
        if not os.path.isfile(p):
            print("  main: %s is a lock page this repository does not have, so whatever took its place is unguarded" % p)
            bad += 1
    # Each loosening of canary_red, and of the rule that says which changes owe a
    # read, is run, on a copy, against the cases above, and one of them must
    # fail, or the case that guards it proves nothing.
    gate = _read("review-gate.py")
    loosenings = [("canary_red",) + c for c in CANARY_RED_LOOSENINGS] + list(OWED_LOOSENINGS)
    for name, what, loosen in loosenings:
        start = gate.index("\ndef %s(" % name) + 1
        source, kept = gate[start:gate.index("\n\n\n", start)], globals()[name]
        changed = loosen(source)
        if changed == source:
            print("  main: the loosening '%s' no longer applies to %s — rewrite it against the "
                  "function as it stands, or it proves nothing" % (what, name))
            bad += 1
            continue
        loose = dict(globals())
        exec(compile(changed, name, "exec"), loose)
        globals()[name] = loose[name]
        try:
            caught = sum(run(*c, say=lambda *_: None) for c in cases)
        finally:
            globals()[name] = kept
        if not caught:
            print("  main: %s with %s passes every case — the case for it is gone" % (name, what))
            bad += 1
    if not bad:
        print("ok: main() was run against a GitHub answering from a dictionary in %d case(s) — "
              "it checked files, runs, where the change lands when it could go green unread, the assignment "
              "behind a clean read, and on a machinery change main's "
              "newest canary, and nothing else; a change that owes no paid read opens on the free checks, "
              "one that owes it, or whose file list cannot be trusted, only on the one "
              "reviewer's clean read, no machinery change opens while that canary is red, and none that "
              "changes what runs opens without its upgrade-log line; each of %d "
              "loosenings of the canary's hold and of what owes a read was refused" % (len(cases), len(loosenings)))
    return bad


def _url_cases():
    """The URLs the gate asks GitHub for, and the one that was wrong.

    Codex's P1 on `a706799`: every verdict case in the selftest passed while the
    live fetch asked a different question, because nothing here had ever built a
    URL. A rule proved only against hand-made dictionaries is proved against the
    wrong thing.
    """
    runs = "https://api.github.com/repos/o/r/commits/abc/check-runs"
    return [
        (runs, 1, {"filter": "all"},
         {"filter": ["all"], "per_page": ["100"], "page": ["1"]},
         "the check runs, with the filter passed as a parameter"),
        (runs + "?filter=all", 2, None,
         {"filter": ["all"], "per_page": ["100"], "page": ["2"]},
         "the same filter arriving in the URL — the shape that gave "
         "filter='all?per_page=100' and silently fell back to `latest`"),
        ("https://api.github.com/repos/o/r/pulls/7/files", 3, None,
         {"per_page": ["100"], "page": ["3"]},
         "a plain endpoint with no query of its own — the changed files, which is "
         "the other fetch the gate still makes"),
    ]


def _selftest(funcs=None):
    """The gate's own cases, always, then the parts named (every part when None): 0 clear, 1 not."""
    head = "090e429a31cd5f0b2e4d7a1c9b8e6f4d2a1c3b5e"
    other = "29d7b5435bf968d75ac7451c5457d440fcba5a0c"
    # The badge, and every way a looser test would be talked into one. Only the
    # first two are the reviewer speaking; the rest are what a branch, a tidy-up
    # or GitHub itself can put on the same commit.
    badge_cases = [
        (_run("success", sha=head), CLEAN, "the badge's clean verdict on this commit"),
        (_run("failure", sha=head), FINDINGS, "its findings on this commit"),
        (_run("success", sha=other), None, "its clean verdict on another commit"),
        (_run("success", status="queued", sha=head), None,
         "a run queued on this commit, whatever its conclusion field says"),
        (_run("success", status="in_progress", sha=head), None, "or one still running"),
        (_run("neutral", sha=head), None, "the shape it writes when it ran and could not read"),
        (_run("cancelled", sha=head), None, "a run somebody cancelled"),
        (_run("timed_out", sha=head), None, "one GitHub timed out"),
        (_run("action_required", sha=head), None, "one asking for a hand"),
        (_run("skipped", sha=head), None, "one that never ran"),
        (_run("stale", sha=head), None, "one GitHub called stale"),
        (_run("success", app=ACTIONS_APP, sha=head), None,
         "the same verdict from the GitHub Actions app — the token every workflow here holds"),
        (_run("success", app=None, sha=head), None, "a check run with no app at all"),
        (_run("success", app="5000405", sha=head), None, "the app id as a string, not the id"),
        (_run("success", name="Claude Review", sha=head), None,
         "the right app under a name this gate does not read"),
    ]
    # What the whole gate answers, given everything on one commit. With one
    # reviewer answering by one route these are short, and the shortness is the
    # point: what used to be reachable through a comment, a submitted review, a
    # summary table and a check run is now reachable one way.
    gate_cases = [
        ([_run("success", sha=head)], (CLEAN, "claude"), "the badge clean and nothing else"),
        ([_run("failure", sha=head)], (FINDINGS, "claude"), "the badge's findings on the head"),
        ([_run("failure", sha=head), _run("success", sha=head)], (FINDINGS, "claude"),
         "asked twice on one commit, the findings stand — the answer to a finding is a push"),
        ([_run("success", sha=head), _run("failure", sha=head)], (FINDINGS, "claude"),
         "and in either order, because worst wins per reviewer rather than last"),
        ([_run(status="in_progress", sha=head)], (UNREAD, None), "a run not yet finished is no read"),
        ([_run("failure", sha=head), _run(status="in_progress", sha=head)], (FINDINGS, "claude"),
         "a fresh read in flight does not retire the findings already on the commit"),
        ([_run("success", sha=other)], (UNREAD, None), "a clean verdict on another commit"),
        ([_run("success", app=ACTIONS_APP, sha=head)], (UNREAD, None),
         "a clean check run from the app every workflow token here holds"),
        ([], (UNREAD, None), "an empty pull request"),
    ]
    # A GATE CHANGE IS NOW JUDGED EXACTLY AS AN ORDINARY ONE IS, and these cases
    # are here to say so rather than to prove a door. The door was
    # `GATE_REVIEWER`, its only value was Codex, and it went with him; what is
    # left is `gate_note()`, which shuts nothing and is held on its own below.
    # Before the ruling the first four of these answered CROSS_VENDOR — red — and
    # the only thing that opened them was a Codex read, which is why the change that
    # retires Codex could not merge until this rule went.
    gate_file_cases = [
        (["review-gate.py"], [_run("success", sha=head)], (CLEAN, "claude"),
         "the badge clears a change to the gate itself"),
        (["check.sh"], [_run("success", sha=head)], (CLEAN, "claude"), "and to the check that runs it"),
        ([".github/workflows/review.yml"], [_run("success", sha=head)], (CLEAN, "claude"),
         "and to the reviewer it is"),
        ([".github/workflows/anything-new.yml"], [_run("success", sha=head)], (CLEAN, "claude"),
         "and to a workflow a branch adds"),
        (["review-gate.py"], [_run("failure", sha=head)], (FINDINGS, "claude"),
         "findings on a gate change still shut it"),
        (["review-gate.py"], [], (UNREAD, None), "and an unread gate change is still unread"),
        (["README.md"], [_run("success", sha=head)], (CLEAN, "claude"), "an ordinary change still clears"),
        (["library/hypersolid.md", "README.md"], [_run("success", sha=head)], (CLEAN, "claude"),
         "and so does one touching several ordinary files"),
    ]
    # gate_note() is the whole of what a gate change now buys, so it is held to
    # saying something on one and nothing on the other. A note that quietly
    # stopped appearing would be this change's own failure mode.
    note_cases = [
        (["review-gate.py"], True, "a gate change is announced"),
        ([".github/workflows/door.yml"], True, "and so is a change to any workflow"),
        ([], False, "an ordinary change is not"),
    ]
    bad = 0

    def hold(got, want, what):
        if got == want:
            return 0
        print("  selftest: %s — expected %s, got %s" % (what, want, got))
        return 1

    for run, want, what in badge_cases:
        bad += hold(check_run_verdict(run, head), want, what)
    for runs, want, what in gate_cases:
        bad += hold(verdict(runs, head), want, what)
    for paths, runs, want, what in gate_file_cases:
        # touches_the_gate() is still computed, because what it answers is what
        # the note below is built from — it simply no longer changes the verdict.
        bad += hold(verdict(runs, head), want, what + " (gate files: %s)" % touches_the_gate(paths))
    for paths, want, what in note_cases:
        bad += hold(gate_note(touches_the_gate(paths)) is not None, want, what)
    # touches_the_gate says which files are the gate, so it is held on its own
    # rather than only through the cases above.
    bad += hold(touches_the_gate(["README.md", "check.sh", ".github/workflows/x.yml"]),
                [".github/workflows/x.yml", "check.sh"], "which files are the gate")
    bad += hold(touches_the_gate(["board/build.py", "board/vercel.json"]), ["board/build.py"],
                "the Roadmap's build is the gate, its other files are not (#113's fifth read)")
    # Every file the gate counts as itself is read as risky, so `GATE_FILES`
    # cannot drift from the class (#113's sixth read): each needs a class case
    # of its own. `GATE_DIRS` is held by the class's own directory arms.
    bad += hold(sorted(f for f in GATE_FILES if ([f], "risky") not in CLASS_CASES), [],
                "every gate file has a class case that reads it as risky")
    bad += hold(touches_the_gate(["design/NOTES.md", "AGENTS.md"]), [], "and which are not")
    # machinery() reads a change as both reviewers' class does: the canary and
    # its hold never call machinery what a reviewer reads as ordinary, or the
    # other way round.
    bad += hold([p for p, w in CLASS_CASES if p is not None and machinery(p) != (w == "risky")], [],
                "machinery() agrees with every class case")
    # THE RETIRED ROUTES ARE HELD SHUT, not merely deleted. A later session
    # restoring a prose reader would have to get past these: the gate reads check
    # runs, so nothing a person or a bot can type is an answer.
    for name in ("comment_verdict", "review_verdict", "_codex_comment_verdict", "_key_for",
                 "_says_clean", "CLEAN_VERDICT", "SUMMARY_MARKER", "GATE_REVIEWER", "CODEX",
                 "CODEX_ASK"):
        bad += hold(hasattr(sys.modules[__name__], name), False,
                    "%s is gone — the gate reads no prose" % name)
    # And the two answers no input reached, held shut the same way: written
    # back with a case asserting it, either is the guard over nothing #46 was
    # caught by.
    for name in ("CROSS_VENDOR", "NO_VERDICT"):
        bad += hold(hasattr(sys.modules[__name__], name), False,
                    "%s is gone — no input reaches it" % name)
    bad += hold([k for k, w in REVIEWERS.items() if w["login"] or w["comment"]], [],
                "no reviewer on the register answers by a route the gate stopped reading")
    for url, page, params, want, what in _url_cases():
        built = _page_url(url, page, params)
        bad += hold(urllib.parse.parse_qs(urllib.parse.urlsplit(built).query), want, what)
        # One query string, and the path untouched: a second `?` is how the
        # parameters got swallowed in the first place.
        bad += hold(built.count("?"), 1, what + " — exactly one query string")
        bad += hold(urllib.parse.urlsplit(built).path, urllib.parse.urlsplit(url).path,
                    what + " — the path unchanged")
    if bad:
        print("review-gate selftest failed: %d case(s)" % bad)
        return 1
    # A fake is anything that is not this reviewer's verdict on this commit and
    # would open the gate if the test were looser: another App's run, no App at
    # all, the id as a string, the right App under another name, a conclusion
    # GitHub wrote rather than the reviewer, a verdict on a different commit.
    # The count fell when Codex went, and it fell because the surface did: every
    # fake it counted lived in prose the gate no longer reads.
    fakes = (sum(1 for b in badge_cases if b[1] is None)
             + sum(1 for g in gate_cases if g[1] == (UNREAD, None)))
    print("ok: review gate reads a verdict only from the %d reviewer(s) on the register, only "
          "as a check run they signed, and only on the commit in front of it; it counts no "
          "comment and no submitted review, so the routes Codex answered by are shut rather "
          "than idle; it asks GitHub for %d URL(s) that carry the parameters they say they do; "
          "and it is fooled by none of the %d fakes"
          % (len(REVIEWERS), len(_url_cases()), fakes))
    # Every part asked for runs, always: `or` stopped at the first failure and
    # hid the second until the next push. Which parts: SELFTEST_PARTS, whole by
    # default, or what the plan chose (#187).
    failed = 0
    for name in funcs if funcs is not None else selftest_functions("all"):
        failed += globals()[name]()
    return 1 if failed else 0


# Which fetch is in flight — the changed files, the check runs, or the pull request
# itself — and an error that names the wrong one sends the next session looking behind
# the wrong door. It was four while Codex's reviews and comments were read.
_asking = [""]


def _page_url(url, page, params=None):
    """`url`, keeping any query it already carries, plus `params` and this page.

    Codex's P1 on `a706799`, and it was live rather than theoretical. The old
    form pasted `?per_page=…` onto a URL that already carried `?filter=all`,
    giving `?filter=all?per_page=100&page=1`. That parses as
    `filter="all?per_page=100"` with no `per_page` at all — and GitHub does not
    refuse it, it ignores the unrecognised filter and falls back to the default,
    `latest`. So the live fetch quietly asked for only the newest check run per
    name while this file documented, and its selftest proved, a worst-wins rule
    over every run on the commit. A findings verdict could have been retired by
    asking again until the answer came out differently: the exact hole the
    caller's comment says it closes. Nothing in the selftest could see it,
    because the selftest never built a URL.

    So the query is assembled rather than concatenated, and a URL that arrives
    with a query of its own keeps it. Both are held by _url_cases() below.
    """
    parts = urllib.parse.urlsplit(url)
    query = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
    query += sorted((params or {}).items())
    query += [("per_page", "100"), ("page", str(page))]
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(query)))


def _pages(url, token, key=None, params=None):
    """Every page of a GitHub list, whether it answers bare or in a wrapper."""
    _asking[0] = urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1]
    page = 1
    while True:
        req = urllib.request.Request(
            _page_url(url, page, params),
            headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"},
        )
        with urllib.request.urlopen(req) as r:
            body = json.load(r)
        batch = body if key is None else body.get(key, [])
        if not batch:
            return
        for item in batch:
            yield item
        page += 1


# THE CANARY HOLDS THE MACHINERY (decision 0014's recovery, agreed with Astra,
# 6 October 2026). `.github/workflows/canary.yml` sends one tiny real read
# after every merge to main that touches the review machinery. While the newest
# canary that ran on main is red, no pull request touching the machinery goes
# green here: a broken rollout stops the next one. The revert, or a repair shown
# safer, lands by the emergency route (`library/reviewer-parking.md`), and the
# canary that runs after it lifts the hold. A canary skipped or cancelled says
# nothing, so the newest that ran is looked for, back CANARY_LOOKBACK commits.
#
# MAIN'S FIRST PARENTS ONLY (13 October 2026): a commit that reaches main as a
# merge commit's second parent was never a push head, so no canary starts for
# it; walked to, its silence held every machinery pull request red (#201's
# merge 453b128 brought in 5bb0410, cleared by a canary dispatched by hand).
# So the walk follows each commit's first parent, every one of which a merge to
# main pushed; one GitHub lists without parents is followed by the next listed.


def canary_red(api, token):
    """The main commit whose canary failed, when the newest canary that ran on main did; else None."""
    req = urllib.request.Request("%s/commits?sha=main&per_page=%d" % (api, CANARY_LOOKBACK),
                                 headers={"Authorization": "Bearer " + token,
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        commits = json.load(r)
    want = None
    for c in commits if isinstance(commits, list) else []:
        if want is not None and c.get("sha") != want:
            continue
        want = ((c.get("parents") or [None])[0] or {}).get("sha")
        # A SKIPPED CANARY KEEPS ITS NAME UNEVALUATED (9 October 2026): canary.yml
        # names the job by an expression, and GitHub does not evaluate it for a
        # job it skips, so a words-only merge left a run named by the expression
        # itself; asked for by name, it was missing, and every machinery pull
        # request was held on a canary that was never red (#173 on cb01d64). So
        # every run is fetched, and a skipped one under that expression counts
        # as the skipped canary it is.
        mine = [r for r in _pages("%s/commits/%s/check-runs" % (api, c.get("sha")), token, key="check_runs",
                                  params={"filter": "all"})
                if (r.get("name") == CANARY_CHECK or (r.get("conclusion") == "skipped"
                                                      and CANARY_UNEVALUATED in (r.get("name") or "")))
                and (r.get("app") or {}).get("id") == ACTIONS_APP]
        # A CANARY THAT DID NOT RUN AT ALL IS RED (#161's read, advisory 3): every
        # push to main starts one, skipped or not, so a commit with none, past
        # the minutes one takes to appear, is a canary.yml GitHub would not load.
        if not mine:
            pushed = ((c.get("commit") or {}).get("committer") or {}).get("date") or ""
            if pushed and pushed < time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - CANARY_GRACE)):
                return c.get("sha")
            continue
        ran = [r for r in mine if r.get("status") == "completed" and r.get("conclusion") not in ("skipped", "cancelled")]
        if ran:
            newest = max(ran, key=lambda r: r.get("completed_at") or "")
            return None if newest.get("conclusion") == "success" else c.get("sha")
    return None


# MAIN'S OWN CHECK (#187, item 3): the whole self-test runs on every push to
# main, and a pull request that runs only parts trusts that run. So while it
# cannot be trusted nothing runs less than the whole: the plan runs every part
# (selftest_plan), and the gate holds nothing on it (#190's third read: a hold
# at the gate deadlocked the repair, a page change held for the very red it
# repairs; so the repair runs whole and passes on its own showing). The newest
# of main's last commits whose `check` has finished decides, as the canary's
# does: a run still going on the tip is passed over to the commit before it, a
# cancelled or skipped one says nothing, a commit with no run at all past the
# minutes one takes to appear is a check.yml GitHub would not load, and red is
# any finish but success. When none has finished there is no run to trust.
# Main's first parents only, as the canary's walk (#209): a commit merged in as
# a merge commit's second parent was never a push head, so no `check` starts for
# it, and walked to past the grace it read as a check.yml that would not load.
MAIN_CHECK = "check"
MAIN_LOOKBACK = CANARY_LOOKBACK
MAIN_GRACE = CANARY_GRACE


def main_red(api, token):
    """Why main's check is not to be trusted, or None when its newest finished run passed."""
    req = urllib.request.Request("%s/commits?sha=main&per_page=%d" % (api, MAIN_LOOKBACK),
                                 headers={"Authorization": "Bearer " + token,
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        commits = json.load(r)

    def seen():
        # Each commit's runs are fetched only when the walk reaches it and the newer ones did not decide.
        for c in commits if isinstance(commits, list) else []:
            if c.get("sha"):
                yield (c["sha"], ((c.get("commit") or {}).get("committer") or {}).get("date") or "",
                       _pages("%s/commits/%s/check-runs" % (api, c["sha"]), token, key="check_runs",
                              params={"check_name": MAIN_CHECK, "filter": "all"}),
                       [(p or {}).get("sha") for p in c.get("parents") or []])
    return main_red_from(seen())


def main_red_from(commits, now=None):
    """The rule alone, on main's commits newest first as (sha, pushed at, check runs[, parents]): None
    when the newest finished `check` by Actions passed, else why not. The walk follows each commit's
    first parent; a commit listed without parents is followed by the next listed."""
    cutoff = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime((now or time.time()) - MAIN_GRACE))
    n, want = 0, None
    for sha, pushed, check_runs, *parents in commits:
        if want is not None and sha != want:
            continue
        want = ((parents or [None])[0] or [None])[0]
        n += 1
        mine = [r for r in check_runs if r.get("name") == MAIN_CHECK and (r.get("app") or {}).get("id") == ACTIONS_APP]
        if not mine:
            if pushed and pushed < cutoff:
                return "has not run on %s" % sha[:12]
            continue
        ran = [r for r in mine if r.get("status") == "completed" and r.get("conclusion") not in ("skipped", "cancelled")]
        if ran:
            newest = max(ran, key=lambda r: r.get("completed_at") or "")
            return None if newest.get("conclusion") == "success" else "is red at %s" % sha[:12]
    return "has not finished on any of main's newest %d commit(s)" % n


# THE SELF-TEST, RUN ONLY WHEN IT CAN SAY SOMETHING NEW (his ask, 7 October
# 2026: the full `--selftest` ran on every pull request and again when the
# verdict landed, about 22 minutes each), AND ONLY THE PARTS A CHANGE TOUCHES
# (#187, item 3: it still ran whole, 15 to 21 minutes on CI, on every words-only
# pull request). check.yml runs check.sh in two steps, `selftest` and then
# `gate`, and the first asks `--selftest-plan` before the heavy run. The plan
# answers one of three ways:
#   - skip: an earlier attempt of this very run passed its `selftest` step (a
#     re-run is the same run, so the same commit and the same files: the wake
#     re-runs a check to read a verdict that has landed, and the self-test it
#     would repeat has already passed on exactly this tree), or no file the
#     pull request changes is one the self-test reads (SELFTEST_NOT_READ);
#   - run all: not a pull request (a push to main, a run by hand); main's own
#     check red, unfinished or unreadable (main_red: a run of parts trusts
#     main's whole run, so while that cannot be trusted nothing runs less than
#     the whole, the repair of a red main included); the files unread, no file
#     listed, a change to the gate itself (check.sh, review-gate.py, the
#     Roadmap's build, any workflow: a change to what runs the parts is judged
#     by every part), or a file no part is measured to read: anything never
#     measured runs the whole, as before;
#   - run core,…: the core, and every part measured to read a file the pull
#     request changes. The core is every part that takes seconds; the parts
#     named apart are the loosening suites and runs that take minutes, each
#     with every file of this repository any process of it opened, measured on
#     11 October 2026 by running each part alone under `strace -f` in this
#     checkout, children included (a log of the parent's opens alone had
#     missed README.md, which the asker's child opens by itself; found on
#     #190's first read). Every part loads review-gate.py, which is the gate
#     and runs the whole anyway, so the lines below leave it out. A part that
#     later starts reading a file its line does not name is caught by the
#     whole suite, which runs on every push to main; while that run is red
#     every pull request runs the whole, the repair among them, so a red main
#     is repaired by an ordinary pull request and held by nothing.
SELFTEST_STEP = "selftest"
SELFTEST_JOB = "check"
# check.sh's lines that ask the plan and act on it, held by _check_selftest_plan.
PLAN_ASK = 'plan=$(python3 review-gate.py --selftest-plan 2>/dev/null | tail -n 1) || plan="run all: the plan could not be made"'
PLAN_SKIP = '  "skip: "*) echo "selftest: not run, ${plan#skip: }" ;;'
PLAN_PARTS = '  "run "*": "*) parts=${plan%%:*}; parts=${parts#run }; echo "selftest: run $parts, ${plan#*: }" ;;'
PLAN_ELSE = '  *) parts=all; echo "selftest: run all, the plan could not be read: $plan" ;;'
PLAN_RUN = '[ -z "$parts" ] || python3 review-gate.py --selftest "$parts" || fail_gate=1'
PLAN_GATE = '[ "$part" = selftest ] || case "${GITHUB_EVENT_NAME:-}" in push|"") : ;; *)'
SELFTEST_NOT_READ = ("board/robots.txt", "board/vercel.json")
# What the plan treats as the gate: a change to any of these runs every part.
PLAN_GATE_FILES = GATE_FILES
PLAN_GATE_DIRS = (".github/workflows/",)
# THE PARTS: (name, the functions it runs, in order; the files it reads, as
# paths or fnmatch patterns). The core runs on every plan that runs anything,
# and names its files too, so a page is a measured input and not an unknown.
# The order here is the order the whole suite runs in.
SELFTEST_CORE = "core"
SELFTEST_PARTS = (
    (SELFTEST_CORE, ("_check_main", "_check_wiring", "_check_product_wiring", "_check_preflight_run",
                     "_check_ask_wiring", "_check_ask_loosenings", "_check_ask_program", "_check_kit",
                     "_check_review_loosenings", "_check_registry", "_check_selftest_plan", "_check_conversation",
                     "_check_caller", "_check_context", "_check_brief", "_check_canary", "_check_alert",
                     "_check_expressions", "_check_rulebook_pages", "_check_context_loosenings",
                     "_check_pick_loosenings", "_check_brick_loosenings", "_check_link_loosenings",
                     "_check_fanned"),
     # The selector is run on the real tree, so the core reads every page, paper and script.
     ("*.md", "library/*.md", "juku-library/*.md", "model-registry/ask.py", "model-registry/context.py",
      "model-registry/registry.json", "model-registry/resolve.py", "product-reads/ask.py", "product-reads/reads.py",
      "product-reads/setup.py", "product-reads/kit/*", "board/build.py", "check.sh", "review-gate.py",
      ".github/workflows/*")),
    # The re-read block reads only these files, and runs some 200 git repositories, so
    # it is measured here rather than in the core every pull request runs.
    ("product", ("_check_product_loosenings", "_check_since"),
     (".github/workflows/review-product.yml", ".github/workflows/review.yml", "README.md",
      "model-registry/ask.py", "model-registry/resolve.py", "product-reads/reads.py")),
    ("preflight", ("_check_preflight_loosenings",),
     (".github/workflows/review-product.yml", "README.md", "product-reads/reads.py")),
    ("asker", ("_check_ask_run", "_check_ask_run_loosenings"),
     (".github/workflows/ask-product-reads.yml", "README.md", "product-reads/ask.py", "product-reads/reads.py")),
    ("kit", ("_check_kit_loosenings",),
     (".github/workflows/wake.yml", "AGENTS.md", "board/build.py", "product-reads/kit/*",
      "product-reads/reads.py")),
    ("board", ("_check_board_loosenings",),
     (".github/workflows/*", "README.md", "board/build.py", "board/middleware.js")),
    ("reviewers", ("_check_evidence", "_check_read_loosenings", "_check_class_loosenings", "_check_route_loosenings",
                   "_check_reviewer_routes",
                   "_check_attempt_loosenings"),
     (".github/workflows/review-product.yml", ".github/workflows/review.yml", "AGENTS.md", "CHARTER.md",
      "HOW-WE-BUILD.md", "README.md", "check.sh", "library/deploy.md", "library/reviewer.md",
      "library/rulebook-files.md", "model-registry/ask.py", "model-registry/context.py",
      "model-registry/registry.json", "model-registry/resolve.py", "product-reads/reads.py")),
    ("caller", ("_check_caller_loosenings",),
     ("model-registry/ask.py", "model-registry/registry.json", "model-registry/resolve.py")),
    ("monitor", ("_check_monitor",),
     (".github/workflows/monitor.yml", ".github/workflows/review.yml")),
    ("glm", ("_check_product_glm",),
     (".github/workflows/review-product.yml", "model-registry/ask.py", "model-registry/registry.json",
      "model-registry/resolve.py")),
)


def selftest_input(path):
    """Whether the full self-test reads `path`, so a change to it must run it: all but the measured few."""
    return path not in SELFTEST_NOT_READ


def selftest_parts_for(path):
    """The parts measured to read `path`, by name; [] for a file no part names."""
    return [name for name, _, files in SELFTEST_PARTS
            if any(path == f or fnmatch.fnmatchcase(path, f) for f in files)]


def selftest_functions(spec):
    """The functions `--selftest SPEC` runs, in the suite's order: `all`, or a comma-separated list of parts."""
    wanted = None if spec == "all" else set(spec.split(","))
    known = {name for name, _, _ in SELFTEST_PARTS}
    if wanted is not None and (not wanted or not wanted <= known):
        raise ValueError("no such part: %s" % ", ".join(sorted(wanted - known) or ["(none)"]))
    return [f for name, funcs, _ in SELFTEST_PARTS if wanted is None or name in wanted for f in funcs]


def selftest_plan(event, files, earlier_steps, main=None):
    """("run" or "skip", what to run, why). `files`: the pull request's changed paths, or
    None when they could not be read; `earlier_steps`: the previous attempt's (name,
    conclusion) steps of this job, or None when there is none or it could not be read;
    `main`: why main's own check cannot be trusted (main_red), or None when it can.
    What to run is "all", or the parts to run as "core,…"; on a skip it is "".
    Every name in the reason is printed on the one line check.sh reads (a file name
    may carry a line break, and the last line is the plan)."""
    if event != "pull_request":
        return "run", "all", "not a pull request (%s)" % (event or "a run by hand")
    if main:
        return "run", "all", "main's own check %s, and a run of parts would trust main's whole run" % main
    if earlier_steps and (SELFTEST_STEP, "success") in earlier_steps:
        return "skip", "", "an earlier attempt of this same run passed the self-test on this same commit"
    if files is None:
        return "run", "all", "the pull request's files could not be read"
    if not files:
        return "run", "all", "GitHub listed no changed file"
    hit = sorted(set(" ".join(f.split()) for f in files if selftest_input(f)))
    if not hit:
        return "skip", "", "none of its %d changed file(s) is read by the self-test" % len(files)
    gate = sorted(f for f in hit if f in PLAN_GATE_FILES or f.startswith(PLAN_GATE_DIRS))
    if gate:
        return "run", "all", "it changes the gate itself: %s" % ", ".join(gate[:6])
    unmeasured = sorted(f for f in hit if not selftest_parts_for(f))
    if unmeasured:
        return "run", "all", "it changes a file no part is measured to read: %s%s" % (
            ", ".join(unmeasured[:6]), " and %d more" % (len(unmeasured) - 6) if len(unmeasured) > 6 else "")
    parts = [name for name, _, _ in SELFTEST_PARTS
             if name == SELFTEST_CORE or any(name in selftest_parts_for(f) for f in hit)]
    return "run", ",".join(parts), "it changes %s, read by %s" % (
        ", ".join(hit[:6]) + (" and %d more" % (len(hit) - 6) if len(hit) > 6 else ""),
        "the core alone" if parts == [SELFTEST_CORE] else "the core and " + ", ".join(parts[1:]))


def _selftest_plan_main(env):
    """The plan for this run, from the environment check.yml sets. Prints one line."""
    event, repo, num = env.get("GITHUB_EVENT_NAME", ""), env.get("GITHUB_REPOSITORY", ""), env.get("PR_NUMBER", "")
    token, run, attempt = env.get("GH_TOKEN", ""), env.get("GITHUB_RUN_ID", ""), env.get("GITHUB_RUN_ATTEMPT", "")
    api = "https://api.github.com/repos/%s" % repo
    earlier = None
    if token and repo and run.isdigit() and attempt.isdigit() and int(attempt) > 1:
        try:
            for job in _pages("%s/actions/runs/%s/attempts/%d/jobs" % (api, run, int(attempt) - 1), token, key="jobs"):
                if job.get("name") == SELFTEST_JOB:
                    earlier = [(st.get("name"), st.get("conclusion")) for st in job.get("steps") or []]
        except Exception:  # noqa: BLE001 — unread is "run", never "skip"
            earlier = None
    files = None
    if event == "pull_request" and token and repo and num.isdigit():
        try:
            files = []
            for f in _pages("%s/pulls/%s/files" % (api, num), token):
                files += [n for n in (f.get("filename"), f.get("previous_filename")) if n]
            # GitHub lists at most 3,000 files; at that size, read them all.
            if len(files) >= FILES_CAP:
                files = None
        except Exception:  # noqa: BLE001
            files = None
    main = None
    if event == "pull_request" and token and repo:
        try:
            main = main_red(api, token)
        except Exception:  # noqa: BLE001 — unread is "run all", never a run of parts
            main = "could not be read"
    what, run, why = selftest_plan(event, files, earlier, main)
    print("%s: %s" % (" ".join(x for x in (what, run) if x), why))
    return 0


REGISTRY_PATH = "/repos/Adonis80/how-we-build/contents/model-registry/registry.json"


def current_assignment(runs, head, repo, num):
    """An extra condition on success only. Never filter away an earlier refusal."""
    url = "https://api.github.com" + REGISTRY_PATH + "?ref=main"
    # Public metadata only. No product token or PR-controlled URL crosses repositories.
    with urllib.request.urlopen(urllib.request.Request(url), timeout=12) as response:
        blob = json.load(response).get("sha")
    if not isinstance(blob, str) or not re.fullmatch("[0-9a-f]{40}", blob):
        return False
    approvals = [r.get("external_id") for r in runs if check_run_verdict(r, head) == CLEAN]
    # The incumbent cannot stamp the new field. Only its existing exact
    # signature on the transition PR can bootstrap this protocol, while
    # both the protected registry and main still match the frozen baseline.
    if (repo == "Adonis80/how-we-build" and num == "456"
            and blob == "52e3e657a496f832ed236f3156e6b91d3d124a3c"
            and approvals and all(v in (None, "") for v in approvals)):
        url = "https://api.github.com/repos/Adonis80/how-we-build/commits/main"
        with urllib.request.urlopen(urllib.request.Request(url), timeout=12) as response:
            return json.load(response).get("sha") == "0edc0e15da1a51cde740bff106224d2024ab5c43"
    return blob in approvals


def main(argv):
    if len(argv) in (2, 3) and argv[1] == "--selftest":
        try:
            funcs = selftest_functions(argv[2] if len(argv) == 3 else "all")
        except ValueError as e:
            print("review-gate selftest: %s" % e)
            return 2
        return _selftest(funcs)
    if len(argv) == 2 and argv[1] == "--selftest-plan":
        return _selftest_plan_main(os.environ)
    if len(argv) == 2 and argv[1] == "machinery":
        print("yes" if machinery([l for l in sys.stdin.read().splitlines() if l]) else "no")
        return 0
    if len(argv) != 5:
        print("usage: review-gate.py <owner/repo> <pr-number> <head-sha> <token> | --selftest")
        return 2
    repo, num, head, token = argv[1:5]
    api = "https://api.github.com/repos/%s" % repo

    try:
        # The reviews and the issue comments were Codex's two voices and are not
        # asked for at all now — not fetched and ignored, which would leave a
        # reader wondering which of them still counted. The changed files decide
        # whether the change owes a paid read, and what the note below says.
        listed = list(_pages("%s/pulls/%s/files" % (api, num), token))
        owed = read_owed(listed)
        files = [f["filename"] for f in listed if isinstance(f, dict) and isinstance(f.get("filename"), str)]
        # `filter=all`, not the default `latest`: every run the badge has made on
        # this commit counts, worst first. On `latest` a findings verdict could be
        # retired by asking again until the answer came out differently, and the
        # gate's own rule is that the answer to a finding is a push.
        runs = list(_pages("%s/commits/%s/check-runs" % (api, head), token,
                           key="check_runs", params={"filter": "all"}))
        gate_files = touches_the_gate(files)
        answer, who = verdict(runs, head)
        held = canary_red(api, token) if machinery(files) else None
        # Asked only when it could open the gate with no read.
        if owed is None and answer != FINDINGS:
            _asking[0] = "pull request"
            with urllib.request.urlopen(urllib.request.Request(
                    "%s/pulls/%s" % (api, num), headers={"Authorization": "Bearer " + token,
                                                         "Accept": "application/vnd.github+json"})) as r:
                owed = None if lands_as_listed(json.load(r), head) else OWED_BASE
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            why = ("the workflow's token may not read this (it needs pull-requests: read and "
                   "checks: read), or GitHub is rate-limiting")
        elif e.code == 404:
            why = "GitHub found no such repository, pull request or commit — check GITHUB_REPOSITORY, PR_NUMBER and HEAD_SHA"
        elif e.code >= 500:
            why = "GitHub itself answered with an error — re-run the check"
        else:
            why = "GitHub refused the request"
        print("reason: HTTP %s when asked for the %s — %s" % (e.code, _asking[0] or "changed files", why))
        return 2
    # Said on the way past, green or red: the tree that judged this pull request
    # is the tree it proposes, and there is no second reviewer to catch that.
    note = gate_note(gate_files)
    if note:
        print("note: " + note)
        # And as an annotation, so it sits on the check itself rather than only
        # in a log that a green tick gives nobody a reason to open (found on
        # #56). A workflow command's data escapes %, CR and LF and nothing
        # else, and the note carries file names, which the pull request writes.
        print("::notice title=A change to the review machinery::"
              + note.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A"))
    if held:
        print("reason: the canary failed on main at %s, so no change to the review machinery goes green "
              "until one passes: revert that change, or repair it, by the emergency route in "
              "library/reviewer-parking.md" % held[:12])
        return 1
    # The names are not printed: they are the pull request's writing (see gate_note).
    if unlogged(files):
        print("reason: this changes what runs (the gate, a workflow, the registry, the product reads or the "
              "Roadmap) and adds no line to %s: one line, the date, what changed, why, its proof and this pull "
              "request, in this pull request" % UPGRADE_LOG)
        return 1
    if owed is None and answer != FINDINGS:
        print("ok: this change owes no paid read: none of its %d changed file(s) is a price, customer data, a login, "
              "a live release or a safety lock, so %s goes green on the free checks" % (len(listed), head))
        return 0
    if answer == CLEAN:
        try:
            current = current_assignment(runs, head, repo, num)
        except (OSError, ValueError, AttributeError, TypeError):
            current = False
        if not current:
            print("reason: missing, stale or unverified reviewer assignment")
            return 1
        print("ok: %s has read %s and left nothing on it" % (REVIEWERS[who]["name"], head))
        return 0
    print("reason: " + reason(answer, who, head, owed))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
