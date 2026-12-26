#!/usr/bin/env python3
"""One read through an OpenAI-compatible endpoint, for a role the registry resolves.

    ask.py REGISTRY ROLE SYSTEM_FILE SCHEMA_JSON SECONDS < prompt > answer.json
    ask.py derive ANSWER_FILE
    ask.py incomplete ANSWER_FILE
    ask.py request ANSWER_FILE                          prints requested names, one a line; `?` for an unavailable name
    ask.py supplement ANSWER ROOT HEAD PROMPT SYSTEM [RULEBOOK]
    ask.py record open LEDGER ROLE MODEL INTERFACE [PROVIDER]   prints the attempt's id
    ask.py billing MODEL INTERFACE [PROVIDER]           prints cash, credit, plan or unknown
    ask.py unavailable EXIT ANSWER_FILE ERR_FILE        exit 0 when the route was out and no model answered
    ask.py record close LEDGER ATTEMPT EXIT ANSWER_FILE
    ask.py record summary LEDGER
    ask.py record unsent LEDGER                         exit 0 when the job sent no request at all

The interface is the chat-completions one that OpenRouter, a LiteLLM proxy and
most direct providers all speak, so the provider is an entry in the registry and
never code (decision 0008). Where a provider takes the effort, and anything else
it wants in the body, is the registry's too (`effort_param`, `extra`).

The answer is written in the Claude Code tool's own shape, so the reviewer
workflows read either caller the same way: on success
{"result": <the model's answer, as written>, "model", "usage": {"input_tokens",
"output_tokens"}, "total_cost_usd"}, exit 0, with "stop_reason": "max_tokens"
when the provider cut it off for length; otherwise {"is_error": true,
"subtype", "result": <what went wrong, in the provider's words>}, exit 1.

No silent substitution: an answer from any model but the one pinned is refused,
exactly as if the provider had not answered. Nothing here prints the prompt, the
answer or the key. Standard library only.

THE VERDICT IS DERIVED, NEVER GIVEN (decision 0014, position C, replacing the
model's own verdict word, whose last signed value on #148's round 4 said
blocking over a text that said nothing blocks). The model returns findings,
each with a severity, blocking or advisory, and a review; `ask.py derive FILE`
rewrites an answer file, whichever caller wrote it, so that its `result` is the
verdict the findings make: any blocking finding, blocking; else any finding,
advisory; else clean. It is the one place a verdict is made. A field called
`verdict` in the model's answer is ignored, and the summary says so, except
that one saying blocking over findings that do not is a clearance not taken.
Nothing in the prose is read for meaning.

It fails closed. A missing, malformed, unknown-severity or cut-off answer
signs no clearance. A refusal is never handed to a
reader who might clear the change (#110): every blocking finding is found
however the answer is wrapped (braces in the prose around it, a raw line break
inside it, a wrapper object around it), the worst speaks, the refusal keeps
every other word of the answer, and an answer that says `"severity":
"blocking"` in the open but will not decode (cut off inside it, or broken by an
unescaped quote) is signed as a refusal with the whole answer for its review
(#115, #116, #119). A clearance is taken only when it is the one answer, whole,
with nothing beside it but fences. The job's summary gets the answer's shape.

A READ THAT NEEDS MORE SAYS SO (decision 0014, F(2)). A finding of severity
`needs-context` names the files the read was not given. With no blocking
finding beside it, the verdict is `needs-context`, and its `needs` keep every
file asked for. One naming no file, because what it lacks cannot be fetched, is
kept there in its own words and can only end as an incomplete read. Only a pure request can continue once with every unit supplied.
`ask.py incomplete FILE` turns any remaining shortfall into a refusal,
"incomplete read: needed X", so a clean answer never stands on a request the
reader says was not met. A real blocking finding always speaks first.

ONE RECORD PER ATTEMPT (decision 0014, A). `record open` writes an attempt to
the job's ledger before its request is sent; the caller writes what the
provider returned, usage and generation id, before the answer is parsed; and
`record close` ends it with its outcome. A record never closed, or closed with
its response lost, is unresolved. Cash (a provider billed per request) and plan
(an allowance) are kept apart and never added; a cost not known is `unknown`,
never 0. A route refused before sending opens no record.

THE SPENDING CHECK (decision 0014, D). Before any cash request: settled cash this week, from the provider's own key endpoint, plus
what is reserved in flight, plus an estimate of this request's most, must not
pass the weekly limit (the secret REVIEW_CASH_WEEKLY), nor the key's own
remaining limit. Every request carries the registry's output-token cap, which
the provider enforces; its price is the registry's, which no request enforces,
so the most is an estimate until a price filter is proved. No request leaves
past READ_MOST bytes, so a read in flight elsewhere is reserved at a read of
that size, never at the model's whole context. Unknown headroom means no
request. A refusal, here or the provider's own limit, is `budget_refused` and
names which limit refused it, never its amount: the read parks, and nothing
falls back. A job whose every request the check refused sent nothing and spent
nothing (`record unsent`), so asking for its read again is free. What the
Chairman holds privately, the weekly limit, the key's limit, the headroom and
the week's settled spend, reaches no log from here;
each request's own reported cost does, on the spend line, as it has since
decision 0008.

ITS LIMIT (#116's third read). If #115's findings were in the model's
reasoning rather than its answer, nothing here recovers them, and a stub is
still published as a refusal without them: which it was is not established
until a shape line shows it, so #115 is not closed by this file.
"""
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import resolve  # noqa: E402  (the registry's own resolver, beside this file)


def _set(body, dotted, value):
    """body[a][b] = value for dotted 'a.b'."""
    keys = dotted.split(".")
    for k in keys[:-1]:
        body = body.setdefault(k, {})
    body[keys[-1]] = value


def _merge(into, extra):
    for k, v in extra.items():
        if isinstance(v, dict) and isinstance(into.get(k), dict):
            _merge(into[k], v)
        else:
            into[k] = v


def served_is_pinned(served, pinned):
    """The model that answered is the one pinned, or its own dated snapshot of it."""
    return bool(re.fullmatch(re.escape(pinned) + r"(-\d{8})?", served or ""))


SEVERITIES = ("blocking", "advisory", "needs-context")
# A read that needs more is given at most this many files, once; the protected
# evidence loader holds the count and refuses partial delivery.
NEEDED = 3
# What the workflow publishes is cut here, on every path: one comment holds the
# review, the findings beneath it and a spend line, and GitHub refuses a comment
# past 65,536 characters (#116's third read; #119's first read: a comment it
# refused skips the wake, and a blocking verdict sits unseen under a green). So a
# review is cut at REVIEW_CAP, a finding's text at FINDING_CAP, and no more than
# FINDINGS_SHOWN findings go in, blocking ones first; the verdict counts them all.
REVIEW_CAP = 40000
FINDING_CAP = 500
FINDINGS_SHOWN = 30
# `"severity": "blocking"` in the open, its first quote not escaped: inside any
# JSON string it could only appear escaped, so a review that quotes it does not
# match. The retired `"verdict": "blocking"` counts too, for an answer that
# will not decode: a refusal in either spelling is never lost.
REFUSAL_SAID = re.compile(r'(?<!\\)"(?:severity|verdict)"\s*:\s*"blocking"', re.I)


def severity(f):
    """A finding's severity, whatever its case ("Blocking" is a refusal); "" for what is no finding."""
    return str(f.get("severity", "")).strip().lower() if isinstance(f, dict) else ""


def _carrying(obj):
    """Every object carrying findings, at any depth: a wrapper hides none."""
    if isinstance(obj, dict):
        if "findings" in obj:
            yield obj
        for v in obj.values():
            yield from _carrying(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _carrying(v)


def answers(content):
    """(every object carrying findings, in order; the text around them, as written).

    Each `{` is decoded where it stands, leniently — a raw line break inside a
    string is read rather than refused — so a brace in the prose neither hides
    an object nor spoils it.
    """
    if not isinstance(content, str):
        return [], ""
    dec, found, prose, i, kept = json.JSONDecoder(strict=False), [], [], 0, 0
    while True:
        j = content.find("{", i)
        if j < 0:
            break
        try:
            obj, end = dec.raw_decode(content, j)
        except ValueError:
            i = j + 1
            continue
        inner = list(_carrying(obj))
        if inner:
            found.extend(inner)
            prose.append(content[kept:j])
            kept = end
        i = end
    prose.append(content[kept:])
    return found, "\n\n".join(p.strip() for p in prose if p.strip())


def beside(prose):
    """What was written beside the answer, fences and whitespace aside: weighed, never published so."""
    return re.sub(r"\s", "", re.sub(r"```[A-Za-z]*", "", prose or ""))


def _listed(answer):
    """The findings an answer carries, as a list: anything else is no list."""
    fs = answer.get("findings")
    return fs if isinstance(fs, list) else []


def _cut(text, cap):
    """The text, cut to `cap` characters with a marker where it was."""
    return text if len(text) <= cap else text[:cap] + "\n\n*The rest is cut by the caller: a comment holds only so much.*"


def _shown(findings):
    """(the findings as they are posted, how many are left out): severity and text, nothing the model added.

    Blocking ones first, so a long list never hides one; each text is cut, and
    only so many go in. The verdict is made from all of them, before this.
    """
    typed = [{"severity": severity(f) or "unknown",
              "text": str(f.get("text") or "") if isinstance(f, dict) else str(f)} for f in findings]
    typed.sort(key=lambda f: {"blocking": 0, "needs-context": 1, "advisory": 2}.get(f["severity"], 3))
    for f in typed[:FINDINGS_SHOWN]:
        if len(f["text"]) > FINDING_CAP:
            f["text"] = f["text"][:FINDING_CAP] + " [cut]"
    return typed[:FINDINGS_SHOWN], max(0, len(typed) - FINDINGS_SHOWN)


# A path the read may ask for: relative, inside the repository, plain characters;
# or one unit of a file, `path#name` (decision 0018): a heading, a step's name, a
# definition's or a roadmap item's id, in printable characters a shell cannot
# expand or split on.
PATH = re.compile(r"(?!/)(?!.*(?:^|/)\.\.(?:/|$))[A-Za-z0-9._/-]{1,200}(?:#[^\x00-\x1f\x7f#*?\[\]`$\\\"]{1,120})?")


def _files(f):
    """The files a finding names, as a list of strings; [] for none or a shape that is no list."""
    fs = f.get("files") if isinstance(f, dict) else None
    return [str(x) for x in fs if isinstance(x, str) and x.strip()] if isinstance(fs, list) else []


def needed(findings):
    """Every file the needs-context findings name, each once, in order: none dropped.

    The list stays the request as made, so a refusal names everything the reader
    asked for, even when protected selection cannot supply it.
    """
    out = []
    for f in findings:
        # A finding that names no file asks for something all the same: kept in
        # its own words, whose spaces no fetchable path holds, so `supplement`
        # refuses the whole request and the read is signed incomplete.
        for p in _files(f) or ["(no file named) " + _cut(" ".join(str(f.get("text")).split()), 300)]:
            p = p.strip()
            if p not in out:
                out.append(p)
    return out


def request(needs):
    """(every name a re-read tries, in order, None), or (None, why) when none of them may be fetched.

    A name a read may not fetch is handed on as UNFETCHABLE, never as itself, so
    diagnostics never echo it. The evidence loader refuses the entire
    request if even one name cannot be supplied in full.
    """
    fetchable = [isinstance(p, str) and bool(PATH.fullmatch(p)) for p in needs]
    if not any(fetchable):
        return None, "it named no path a read may fetch (%d named)" % len(needs)
    return [p if ok else UNFETCHABLE for p, ok in zip(needs, fetchable)], None


# What `request` prints for a name a read may not fetch: a character PATH never
# admits, so it cannot become a filename.
UNFETCHABLE = "?"


def kept_refusal(found, prose, cut, content):
    """The refusal to sign, carrying every word of the answer it came in (cut to what a comment holds)."""
    refusals = [a for a in found if any(severity(f) == "blocking" for f in _listed(a))]
    if not refusals:
        review = ("*The answer said blocking, but its findings did not decode%s. The caller signs it "
                  "as a refusal and keeps the whole answer as its review:*\n\n%s"
                  % (", and the provider cut it off for length" if cut else "", content.strip()))
    else:
        review = str(refusals[0].get("review") or "")
        others = [str(a.get("review") or "").strip() for a in refusals[1:] + [a for a in found if a not in refusals]]
        words = "\n\n".join(w for w in others + [prose] if w)
        if words or cut:
            review = "%s\n\n---\n*%s*%s" % (
                review,
                "Written beside the findings, and kept by the caller so the refusal carries its findings"
                + (", as far as the answer went before the provider cut it off for length" if cut else "") + ":"
                if words else "The provider cut this answer off for length after the words above.",
                "\n\n" + words if words else "")
    shown, omitted = _shown([f for a in found for f in _listed(a)])
    # No review at all stays no review: the signer fails a refusal with none, as it
    # did before #110, and an empty string would read as one.
    return dict({"verdict": "blocking", "findings": shown, "omitted": omitted},
                **({"review": _cut(review, REVIEW_CAP)} if review else {}))


def misfit(found):
    """Which rule of the schema the answers break, or None when they keep every one.

    Fixed words, never the model's: the reason goes on a public check run. And no
    number, nor a word the workflow's why() reads as a provider's own refusal.
    """
    for a in found:
        if not isinstance(a.get("findings"), list):
            return "findings is not a list"
        if "review" not in a:
            return "missing field review"
        if not isinstance(a["review"], str):
            return "review is not text"
    for f in (f for a in found for f in _listed(a)):
        if not isinstance(f, dict):
            return "a finding is not an object"
        if "severity" not in f:
            return "missing field severity"
        if severity(f) not in SEVERITIES:
            return "unknown severity"
        if "text" not in f:
            return "missing field text"
        if not str(f["text"] or "").strip():
            return "blank finding text"
        # No files at all is an honest shortfall (needed() keeps it); a list that
        # cannot be read as names is not.
        if severity(f) == "needs-context" and "files" in f:
            if not isinstance(f["files"], list):
                return "needs-context files is not a list"
            if any(not isinstance(p, str) or not p.strip() for p in f["files"]):
                return "needs-context names a blank file"
    return None


def derive(content, cut=False):
    """(the verdict object, None), or (None, (subtype, why)) for an answer that clears nothing.

    The verdict is made here from the findings alone. No number goes in a
    `why`: the workflow's why() reads 401, 403, 429 and 529 in it as the
    provider's own refusals (#116's first read).
    """
    content = content if isinstance(content, str) else ""
    found, prose = answers(content)
    if not found:
        if REFUSAL_SAID.search(content):
            return kept_refusal(found, prose, cut, content), None
        if cut:
            return None, ("truncated", "the model ran out of room before its answer ended, so its verdict is not taken")
        return None, ("no_verdict", "the model answered no findings object")
    own = [str(a["verdict"]).strip().lower() for a in found if "verdict" in a]
    blocked = any(severity(f) == "blocking" for a in found for f in _listed(a))
    if blocked:
        # The worst speaks, and keeps every word of the answer (#110, #116).
        return dict(kept_refusal(found, prose, cut, content), ignored=["verdict"] if own else []), None
    if cut:
        return None, ("truncated", "the model ran out of room before its answer ended, so its verdict is not taken")
    findings = [f for a in found for f in _listed(a)]
    wrong = misfit(found)
    if wrong:
        return None, ("malformed", wrong)
    if len(found) > 1 or beside(prose):
        return None, ("outside", "the model wrote beside its answer object, so a verdict that would clear "
                                 "the change is not taken")
    if "blocking" in own:
        return None, ("disagrees", "the model's own word was blocking over findings that do not make it so, "
                                   "so a verdict that would clear the change is not taken")
    shown, omitted = _shown(findings)
    # A read short of context clears nothing and refuses nothing yet: it names
    # what it needed, and is read once more with it (F(2)).
    short = [f for f in findings if severity(f) == "needs-context"]
    if short:
        return {"verdict": "needs-context", "needs": needed(short), "review": _cut(str(found[0]["review"]), REVIEW_CAP),
                "findings": shown, "omitted": omitted, "ignored": (["verdict"] if own else [])}, None
    return {"verdict": "advisory" if findings else "clean", "review": _cut(found[0]["review"], REVIEW_CAP),
            "findings": shown, "omitted": omitted, "ignored": ["verdict"] if own else []}, None


def build(got, provider, system, prompt, schema, lim=None):
    """The request body for one read; with the registry's limits, its output-token cap too."""
    body = {
        "model": got["model"],
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": "verdict", "strict": True, "schema": schema}},
    }
    _set(body, provider.get("effort_param") or "reasoning_effort", got["effort"])
    _merge(body, provider.get("extra") or {})
    # THE OUTPUT CAP GOES WITH THE REQUEST, AND THE PRICE FILTER DOES NOT (PR 3's
    # cap probe, 6 October 2026, one variable at a time through the canary on
    # main). The cap alone was served (run 37539011607: every GLM 5.3 endpoint
    # lists max_tokens and writes at least 128,000), so the provider stops a
    # read at the registry's output ceiling. The price filter alone, at the
    # registry's price, was refused with #154's HTTP 404 (run 37539116285): it
    # was #153's outage. So the price half of a request's most is the
    # registry's figure, an estimate the provider does not enforce.
    if lim:
        body["max_tokens"] = lim["output_tokens"]
    return body


def outgoing(body, got):
    """Why the request may not leave as built, or None.

    Checked on the body exactly as it would be sent, after the provider's own
    settings are merged in (decision 0014, E; the Chairman's condition of 6
    October 2026), so a registry edit cannot widen what leaves: the pinned model
    and no other, no list of models to substitute, and the ask for providers who
    promise not to store or train on the prompt. That is the provider's promise,
    not proof of what it does.
    """
    if body.get("model") != got["model"]:
        return "the request names another model than the one pinned"
    for k in ("models", "route"):
        if k in body:
            return "the request carries %s, which would let the provider serve another model" % k
    if (body.get("provider") or {}).get("data_collection") != "deny":
        return "the request does not ask for providers who promise not to store or train on it"
    return None


# THE CAP PROBE (decision 0014's recovery, PR 3). The canary, dispatched by hand
# on main, may add one limit to a read to learn whether an endpoint serves it:
# the output-token cap or the price filter, from the registry. No reviewer sets
# CANARY_PROBE; a probe this list does not know is refused before sending.
PROBES = {
    "output-cap": lambda body, lim: body.__setitem__("max_tokens", lim["output_tokens"]),
    "price-cap": lambda body, lim: _set(body, "provider.max_price",
                                        {"prompt": lim["input_price"], "completion": lim["output_price"]}),
}


# One review plus at most one recovery call for blank or missing evidence; account for both.
RUN_ATTEMPTS = 2
# Tokens a request's framing adds beyond its bytes: a token is at least a byte.
FRAMING_TOKENS = 1000
# THE MOST A READ MAY CARRY, in bytes as sent (the reserve cut, 9 October
# 2026). A read in flight elsewhere was reserved at the model's whole context,
# 1,048,576 tokens, twice: on GLM 5.3 3.82 USD each, beside reads that cost
# 0.19 to 0.38. Since decision 0018 a read is a selection, 100 to 200 KB on
# 9 October (#178, #179, Adonis80/Hemz-OS#143, Adonis80/myst#29), and a diff
# past 600 KB is already refused as a slice that wants splitting. So no request
# leaves past this, and every other read is reserved at a read of this size: a
# token is at least a byte, so it is the most such a read can be sent.
READ_MOST = 600000


def limits(reg, model_id):
    """(the model's output-token limit and price limit, its context), or None when the registry does not give them all."""
    m = (reg.get("models") or {}).get(model_id) or {}
    price = m.get("price_usd_per_million") or {}
    out, ctx = m.get("max_output_tokens"), m.get("context_tokens")
    if not (_number(price.get("input")) and _number(price.get("output")) and isinstance(out, int) and out > 0
            and isinstance(ctx, int) and ctx > 0):
        return None
    return {"input_price": price["input"], "output_price": price["output"], "output_tokens": out, "context": ctx}


def bound(lim, body_bytes):
    """An estimate of the most one request can cost: every byte a token at the input price, every allowed output token at the output price.

    The output tokens are capped by the provider (max_tokens goes with the
    request); the prices are the registry's, which no request enforces yet, so
    the figure is an estimate, never a guarantee, until a price filter is proved.
    """
    tokens_in = min(body_bytes + FRAMING_TOKENS, lim["context"])
    return (tokens_in * lim["input_price"] + lim["output_tokens"] * lim["output_price"]) / 1e6


def admit(base_url, key, lim, body_bytes, ledger, attempt, weekly, inflight, fetch=None):
    """(the request's bound, None, what it was checked against) when admitted, else (None, why, ""). Neither carries any figure: no limit, headroom or settled spend.

    Settled cash this week comes from the provider's own key endpoint; in-flight
    reservations are this job's unresolved cash attempts at their bounds, and
    every other read in flight at the most a read can send; then this request's
    bound. This job's finished cash attempts are counted too, at their cost (or
    bound, if none came back), and in full: a rise in the provider's figure may
    be another job's, and nothing it reports ties a rise to this job's own
    requests, so none is credited. A request already shown is counted twice
    for the rest of the job, which errs toward refusing. All of it must fit
    under the weekly limit, when it is set, and the key's own remaining limit,
    when the key has one. Unknown anything is no call.
    """
    fetch = fetch or urllib.request.urlopen
    if lim is None:
        return None, "the registry gives this model no output-token limit, price limit or context, so its most is unknown", ""
    this = bound(lim, body_bytes)
    try:
        others = int(inflight)
        if others < 0:
            raise ValueError
    except (TypeError, ValueError):
        return None, "the reads in flight elsewhere could not be counted, so the headroom is unknown", ""
    reserved = others * RUN_ATTEMPTS * bound(lim, READ_MOST)
    finished = 0.0
    for a in attempts(ledger):
        # Only a plan's allowance or a live credit is left out. A lapsed credit is
        # recorded as cash, and a read whose payer is unknown is counted as cash
        # too: an unknown payer is never a free one.
        if a["attempt"] == str(attempt) or a.get("billing") in ("plan", "credit") or not a.get("sent", True):
            continue
        if a["unresolved"]:
            if not _number(a.get("bound")):
                return None, "an earlier attempt in this job is unresolved with no bound, so the headroom is unknown", ""
            reserved += a["bound"]
            continue
        cost = a["cost"] if _number(a.get("cost")) else a.get("bound")
        if not _number(cost):
            return None, "an earlier attempt in this job finished with no cost and no bound, so the headroom is unknown", ""
        finished += cost
    try:
        req = urllib.request.Request(base_url.rstrip("/") + "/key", headers={"Authorization": "Bearer " + key})
        with fetch(req, timeout=30) as r:
            data = json.load(r).get("data")
    except Exception:  # noqa: BLE001  (any failure to ask is headroom unknown)
        return None, "the provider's key endpoint did not answer, so the cash settled this week is unknown", ""
    if not isinstance(data, dict):
        return None, "the provider's key endpoint answered no data, so the cash settled this week is unknown", ""
    caps, basis, names = [], [], []
    if weekly not in (None, ""):
        try:
            limit = float(weekly)
            if not limit > 0:
                raise ValueError
        except ValueError:
            return None, "the weekly limit is set but is not a positive amount", ""
        if not _number(data.get("usage_weekly")):
            return None, "the provider did not say what was spent this week", ""
        caps.append(limit - data["usage_weekly"] - finished)
        basis.append("the week's spend the provider reported against the weekly limit")
        names.append("the weekly limit, REVIEW_CASH_WEEKLY,")
    if data.get("limit_remaining") is not None:
        if not isinstance(data["limit_remaining"], (int, float)) or isinstance(data["limit_remaining"], bool):
            return None, "the provider's remaining limit is not an amount", ""
        caps.append(data["limit_remaining"] - finished)
        basis.append("the key's own remaining limit")
        names.append("the key's own limit at the provider")
    if not caps:
        return None, "no weekly limit is set and the key has no limit of its own, so the headroom is unknown", ""
    if reserved + this > min(caps):
        # Which limit refused it, first and by name, never the amount: the amount is his, held privately.
        return None, ("%s admits no read now: this request at its most, with what is in flight, would pass it"
                      % names[caps.index(min(caps))]), ""
    return this, None, " and ".join(basis)


def answer(resp, pinned):
    """(answer dict, exit status) from a provider's parsed response."""
    if not isinstance(resp, dict):
        return {"is_error": True, "subtype": "no_answer", "result": "the provider answered no object"}, 1
    if resp.get("error"):
        e = resp["error"]
        said = e.get("message", "") if isinstance(e, dict) else str(e)
        code = e.get("code", "") if isinstance(e, dict) else ""
        if limited(code, said):
            return {"is_error": True, "subtype": "provider_limit",
                    "result": "budget refused: the key's own limit at the provider refused the request"}, 1
        return {"is_error": True, "subtype": "provider_error",
                "result": "the provider refused (%s): %s" % (code, said)}, 1
    served = str(resp.get("model", ""))
    if not served_is_pinned(served, pinned):
        return {"is_error": True, "subtype": "wrong_model",
                "result": "answered by %r, not the pinned %r" % (served, pinned)}, 1
    try:
        choice = resp["choices"][0]
        content = choice["message"]["content"]
    except (KeyError, IndexError, TypeError):
        choice, content = {}, None
    usage = resp.get("usage") or {}
    cut = isinstance(choice, dict) and choice.get("finish_reason") == "length"
    # What the model wrote is handed on as written; the verdict is made from it
    # by derive(), the same way for either caller. No number in a `result`
    # below: why() reads 401, 403, 429 and 529 in it as the provider's own
    # refusals (#116's first read).
    if not isinstance(content, str) or not content.strip():
        return {"is_error": True, "subtype": "no_verdict",
                "result": "the model answered no content"}, 1
    out = {"result": content, "model": served, "provider": resp.get("provider", ""),
           "usage": {"input_tokens": usage.get("prompt_tokens"),
                     "output_tokens": usage.get("completion_tokens")},
           "total_cost_usd": usage.get("cost")}
    if cut:
        out["stop_reason"] = "max_tokens"
    return out, 0


def limited(code, said):
    """A refusal by a spending limit, the key's or the account's: HTTP 402, or the key's limit by name."""
    return str(code) == "402" or bool(re.search(r"key limit exceeded|insufficient credits", str(said), re.I))


def derive_file(path):
    """Rewrite an answer file in place: its `result` becomes the derived verdict, or says why none is.

    Whichever caller wrote the file, a read the tool failed is left as the tool
    left it, and anything else is judged by derive() alone. Whatever goes wrong
    here is an answer with no verdict, never an answer the model's own words
    could pass for one.
    """
    try:
        with open(path, encoding="utf-8") as f:
            obj = json.load(f)
    except (OSError, ValueError):
        obj = None
    if not isinstance(obj, dict):
        obj = {"is_error": True, "subtype": "no_answer", "result": "the read left no answer to make a verdict from"}
    elif obj.get("is_error"):
        # A read the tool failed carries the tool's words and no object the model
        # could have written a verdict in: that is no answer, whatever it holds.
        try:
            if isinstance(json.loads(obj.get("result")), (dict, list)):
                obj["result"] = ""
        except (TypeError, ValueError):
            pass
    else:
        # The tool's own schema-checked answer, where it gives one, is what the
        # model answered; the text beside it is not.
        structured = obj.get("structured_output")
        content = json.dumps(structured) if isinstance(structured, dict) else obj.get("result")
        got, why = derive(content, obj.get("stop_reason") == "max_tokens")
        if got is None:
            obj = dict({k: v for k, v in obj.items() if k not in ("result", "structured_output")},
                       is_error=True, subtype=why[0], result=why[1])
            note("derived no verdict: the answer was %s%s" % (why[0], ": " + why[1] if why[0] == "malformed" else ""))
        else:
            obj = dict({k: v for k, v in obj.items() if k not in ("structured_output", "result")}, result=json.dumps(got))
            note("derived %s from %d finding(s)%s" % (
                got["verdict"], len(got["findings"]) + got.get("omitted", 0),
                "; the model's own verdict field was ignored" if got.get("ignored") else ""))
    tmp = path + ".derived"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f)
        f.write("\n")
    os.replace(tmp, path)


def incomplete_file(path):
    """A read short of context: its needs-context verdict becomes a refusal.

    "incomplete read: needed X" goes first among its findings and its review, so
    the refusal says what it lacked. Any other answer file is left as it is.
    """
    try:
        with open(path, encoding="utf-8") as f:
            obj = json.load(f)
        got = json.loads(obj.get("result") or "")
    except (OSError, ValueError, TypeError, AttributeError):
        return
    if not isinstance(got, dict) or got.get("verdict") != "needs-context":
        return
    files = [str(x) for x in got.get("needs") or []]
    said = _cut("incomplete read: needed %s" % (", ".join(files) if files else "files it did not name as paths"),
                FINDING_CAP)
    got = dict(got, verdict="blocking",
               findings=[{"severity": "blocking", "text": said}] + list(got.get("findings") or []),
               review=_cut("%s.\n\n%s" % (said[0].upper() + said[1:], got.get("review") or ""), REVIEW_CAP))
    got.pop("needs", None)
    obj["result"] = json.dumps(got)
    tmp = path + ".derived"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f)
        f.write("\n")
    os.replace(tmp, path)
    # Counted, never named: a product's file names are its own, and this summary is public.
    note("signed blocking: an incomplete read, %d item(s) asked for" % len(files))


# ONE RECORD PER ATTEMPT (decision 0014, A): an append-only ledger, one JSON
# event a line. Cash is what a provider bills per request; plan is an
# allowance; credit is a free balance until the day it lapses. They are never
# added together. BILLING is the word for a model the registry does not list.
BILLING = {"openai-compatible": "cash", "claude-code": "plan"}


# What an attempt's exit or its answer's subtype says happened: (the outcome,
# whether the request was sent, whether what it cost is settled).
OUTCOMES = {
    "budget_refused": ("budget refused", False, True),
    "too_big": ("not sent: past the most a read may carry", False, True),
    "provider_limit": ("budget refused by the provider's limit", True, True),
    "unreachable": ("unreachable, response lost", True, False),
    "no_credential": ("not sent: no credential", False, True),
    "unresolved": ("not sent: unresolved", False, True),
    "request_refused": ("not sent: the request failed its check before sending", False, True),
}


def billing_of(model, interface, registry=None, today=None, provider=None):
    """Who pays for a read by `model`: its provider's own `funding` in the registry
    beside this file (his ruling, 23 December 2026). It is a label for the spend
    line and the cash check, not the money's route: which key a caller holds is
    still the workflow's.

    A credit past the day it lapses is cash: the read is paid use from then on,
    so it is said and counted as cash, never as free. A registry that is there
    and cannot be read, or a listed model whose provider does not say who pays,
    is `unknown`, never a guess. Only where the registry knows nothing of the
    model, or there is no registry beside this file, does the interface tell it
    as it did before. `provider` is the route's own, where a role names one
    for the model; without it, the model's."""
    path = registry or os.path.join(os.path.dirname(os.path.abspath(__file__)), "registry.json")
    if not os.path.exists(path):
        return BILLING.get(interface, "unknown")
    try:
        with open(path, encoding="utf-8") as f:
            reg = json.load(f)
        models = reg["models"]
        if model not in models:
            return BILLING.get(interface, "unknown")
        provider = reg["providers"][provider or models[model]["provider"]]
        funding = provider["funding"]
        if funding == "credit":
            lapses = str(provider["funding_expires"])
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", lapses):
                return "unknown"
            day = today or time.strftime("%Y-%m-%d", time.gmtime())
            return "cash" if day > lapses else "credit"
        if funding in ("cash", "plan"):
            return funding
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return "unknown"


def _events(ledger):
    """Every event in the ledger, in order; a line that is not an event is skipped."""
    out = []
    try:
        with open(ledger, encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if isinstance(e, dict) and e.get("attempt"):
                    out.append(e)
    except OSError:
        pass
    return out


def log_event(ledger, event):
    """Report durable append success. Losing a close leaves the open attempt unresolved."""
    if not ledger:
        return
    try:
        with open(ledger, "a", encoding="utf-8") as f:
            f.write(json.dumps(dict(event, at=int(time.time()))) + "\n")
            f.flush()
            os.fsync(f.fileno())
            return True
    except OSError:
        return False


def attempts(ledger):
    """Each attempt, folded from its events: open, reserve, returned, close."""
    got = {}
    for e in _events(ledger):
        a = got.setdefault(str(e["attempt"]), {"attempt": str(e["attempt"])})
        kind = e.get("event")
        if kind == "open":
            a.update(role=e.get("role"), model=e.get("model"), billing=e.get("billing", "unknown"))
        elif kind == "reserve":
            a.update(bound=e.get("bound"), basis=e.get("basis"))
        elif kind == "returned":
            a.update(returned=True, generation=e.get("generation"), usage=e.get("usage"))
            if _number(e.get("cost")):
                a["cost"] = e["cost"]
        elif kind == "close":
            a.update(closed=True, outcome=e.get("outcome"), sent=e.get("sent", True),
                     settled=e.get("settled", True))
            if _number(e.get("cost")):
                a["cost"] = e["cost"]
    for a in got.values():
        a["unresolved"] = not a.get("closed") or not a.get("settled", True)
    return [got[k] for k in sorted(got, key=int)]


def _number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0


def record_open(ledger, role, model, interface, registry=None, provider=None):
    n = str(len([e for e in _events(ledger) if e.get("event") == "open"]) + 1)
    if not log_event(ledger, {"attempt": n, "event": "open", "role": role, "model": model,
                              "route": interface, "billing": billing_of(model, interface, registry, provider=provider)}):
        raise OSError("attempt log unavailable")
    return n


def record_close(ledger, attempt, rc, answer_file):
    """Decision 0014 A/D. Charge each attempt, including the evidence continuation.

    A pre-send refusal costs zero. A timeout after dispatch stays unresolved.
    Never assume a missing charge was zero.
    """
    try:
        with open(answer_file, encoding="utf-8") as f:
            obj = json.load(f)
    except (OSError, ValueError):
        obj = None
    obj = obj if isinstance(obj, dict) else {}
    sub = str(obj.get("subtype") or "")
    if rc == 0:
        outcome, sent, settled = "answered", True, True
    elif rc in (124, 137):
        outcome, sent, settled = "stopped, response lost", True, False
    elif sub in OUTCOMES:
        outcome, sent, settled = OUTCOMES[sub]
    elif obj:
        outcome, sent, settled = "failed: %s" % (re.sub(r"[^a-z_]", "", sub.lower())[:30] or "no subtype"), True, True
    else:
        outcome, sent, settled = "no answer left", True, False
    event = {"attempt": str(attempt), "event": "close", "outcome": outcome, "sent": sent, "settled": settled}
    if not sent:
        event["cost"] = 0
    elif _number(obj.get("total_cost_usd")):
        event["cost"] = obj["total_cost_usd"]
    log_event(ledger, event)


# WHEN THE NEXT ROUTE MAY BE ASKED (his order, 26 December 2026): only when this
# one was out before any model answered: its credit, quota or limit spent, its key
# or billing refused, or no connection made at all (refused, or no such host).
# Once a request may have reached a model it may be paid for, so a timeout, a
# lost connection, a server error, an empty or malformed answer, a wrong model
# and any verdict stay with the route that gave them: one read is never paid for
# twice, nor a second reader asked because of what the first one said.
ROUTE_OUT = ("budget_refused", "provider_limit", "no_credential")
# This caller's own HTTP refusals that mean the same: the key, the billing, the quota.
HTTP_OUT = (401, 402, 403, 429)
TOOL_OUT = re.compile(r"credit balance|insufficient credits|usage limit|session limit|weekly limit|hit your .{0,20}limit|"
                      r"limit reached|quota|rate.?limit|unauthori[sz]ed|authentication|oauth token|"
                      r"invalid.{0,20}(?:token|key)|\b(?:401|402|403|429)\b|ECONNREFUSED|ENOTFOUND|EAI_AGAIN|"
                      r"connection refused", re.I)
TOOL_SENT = re.compile(r"time[d-]?.?out|ETIMEDOUT|ECONNRESET|socket hang up", re.I)


def never_connected(e):
    """True when the connection was refused or the host had no address, so no request left."""
    return isinstance(getattr(e, "reason", None), (ConnectionRefusedError, socket.gaierror))


def unavailable(rc, answer_file, err_file):
    """True when the route could not be used and nothing it returned is a model's answer."""
    if rc in (0, 124, 137):
        return False
    try:
        with open(answer_file, encoding="utf-8", errors="replace") as f:
            raw = f.read()
    except OSError:
        raw = ""
    try:
        obj = json.loads(raw) if raw.strip() else {}
    except ValueError:
        obj = None
    if not isinstance(obj, dict):
        return False  # something came back, and it is malformed
    usage = obj.get("usage") if isinstance(obj.get("usage"), dict) else {}
    said = obj.get("result") if isinstance(obj.get("result"), str) else ""
    if usage.get("output_tokens") or obj.get("structured_output") or answers(said)[0] or REFUSAL_SAID.search(said):
        return False
    if obj.get("subtype") in ROUTE_OUT:
        return True
    if obj.get("subtype") in ("http_error", "unreachable"):
        return obj.get("route_out") is True  # this caller's own word, set where it saw the failure
    if obj and obj.get("is_error") is not True:
        return False
    # The caller's own refusals each carry a subtype, and one not listed above
    # stays here. What is left is the pinned tool's, which says why in words.
    if obj.get("subtype") not in (None, "", "success", "error_during_execution"):
        return False
    try:
        with open(err_file, encoding="utf-8", errors="replace") as f:
            said += "\n" + f.read()[-4000:]
    except OSError:
        pass
    return bool(TOOL_OUT.search(said)) and not TOOL_SENT.search(said)


def unsent(ledger):
    """True when the job opened attempts and sent none of them: whatever it was refused, it cost nothing."""
    got = attempts(ledger)
    return bool(got) and all(a.get("closed") and not a.get("sent", True) for a in got)


def continuation_budget_refused(ledger, subtype):
    """Recognise the exact recorded refusal after one answered read."""
    got = attempts(ledger)
    if len(got) != 2:
        return False
    first, last = got
    if not (first.get("closed") and first.get("settled") and first.get("sent")
            and first.get("outcome") == "answered" and last.get("closed") and last.get("settled")):
        return False
    if subtype == "budget_refused":
        return (last.get("sent") is False and last.get("cost") == 0
                and last.get("outcome") == OUTCOMES[subtype][0])
    return (subtype == "provider_limit" and last.get("sent") is True
            and last.get("outcome") == OUTCOMES[subtype][0])


def _usd(x):
    return ("%.6f" % x).rstrip("0").rstrip(".") if _number(x) else "unknown"


def summary(ledger):
    """The spend line's attempts: each one, the cash total of all of them, the plan's apart, and how many are unresolved."""
    rows, totals = [], {}
    for a in attempts(ledger):
        cost = a.get("cost") if a.get("sent", True) else 0
        if a["unresolved"]:
            cost = None
        rows.append("#%s %s %s %s: %s, %s" % (a["attempt"], a.get("role") or "?", a.get("model") or "?",
                                             a.get("billing") or "unknown",
                                             a.get("outcome") or "unresolved", "%s USD" % _usd(cost)
                                             if cost is not None else "cost unknown")
                    + (", checked on %s" % a["basis"] if a.get("basis") else ""))
        t = totals.setdefault(a.get("billing") or "unknown", [0.0, 0])
        if _number(cost):
            t[0] += cost
        else:
            t[1] += 1

    def total(kind):
        t = totals.get(kind)
        if not t:
            return "0 USD, no %s attempt" % kind
        return "%s USD" % _usd(t[0]) if not t[1] else "unknown (%s USD known, %d attempt(s) unknown)" % (_usd(t[0]), t[1])
    unresolved = sum(1 for a in attempts(ledger) if a["unresolved"])
    # A free credit is said apart, and only when a read drew on one: it is
    # neither cash nor a plan's allowance, and is never added to either.
    credit = "; credit, all attempts: %s (free credit, never added to cash)" % total("credit") if "credit" in totals else ""
    # And a read whose payer is unknown is totalled apart when there is one:
    # the cash check counts it as cash, so the line never leaves it out.
    if "unknown" in totals:
        credit += "; payer unknown, all attempts: %s (counted as cash by the cash check)" % total("unknown")
    return "attempts: %s; cash, all attempts: %s; plan, all attempts: %s (allowance, never added to cash)%s; unresolved: %d" % (
        "; ".join(rows) or "none", total("cash"), total("plan"), credit, unresolved)


def note(text):
    """A line to the job's summary alone, never to stderr and never at the cost of a verdict."""
    try:
        path = os.environ.get("GITHUB_STEP_SUMMARY")
        if path:
            with open(path, "a", encoding="utf-8") as f:
                f.write("caller: %s\n" % text)
    except Exception:  # a diagnostic never costs a verdict
        pass


def request_file(path):
    """Print the names a needs-context answer's re-read tries to add, one a line: exit 0; 1 when none may be fetched."""
    try:
        with open(path, encoding="utf-8") as f:
            got = json.loads(json.load(f).get("result") or "")
        needs = got.get("needs") if isinstance(got, dict) and got.get("verdict") == "needs-context" else None
    except (OSError, ValueError, TypeError, AttributeError):
        needs = None
    paths, why = request(needs if isinstance(needs, list) else [])
    if paths is None:
        # Counted, never named: a product's file names are its own, and this summary is public.
        note("no re-read: %s" % why)
        return 1
    print("\n".join(paths))
    return 0


EVIDENCE_EXTENSIONS = "md|py|sh|yml|yaml|js|mjs|ts|tsx|jsx|html|css"
EVIDENCE_GUIDANCE = (
    "Use exact paths for omitted, regular tracked text files only: "
    + ", ".join("." + ext for ext in EVIDENCE_EXTENSIONS.split("|"))
    + " or the root roadmap.json. Do not request secret-like names, hidden paths "
      "(except .github/workflows/ and .claude/guard.py, .claude/queue.py, .claude/size.py, .claude/start.py, .claude/test-start.py), or evidence you already have. A product may also name an "
      "omitted public library/*.md page. If essential evidence falls outside this scope, say so "
      "as needs-context: this read stays incomplete; a lead must narrow or prepare a reviewable "
      "slice, not substitute evidence inside the review."
)


def supplement(answer, root, revision, prompt, system, rulebook=None):
    """Add only complete evidence from the exact Git tree. Never execute a head file."""
    from pathlib import Path
    import subprocess
    import context as selector

    obj = json.loads(Path(answer).read_bytes())
    result = json.loads(obj["result"])
    if (obj.get("is_error") or result["verdict"] != "needs-context" or result.get("omitted")
            or not result["findings"] or not result["review"].strip() or result.get("ignored")
            or any(f["severity"] != "needs-context" for f in result["findings"])
            or not re.fullmatch("[0-9a-f]{40}", revision)):
        raise ValueError("not a pure context request")
    names = result["needs"]
    original = Path(prompt).read_bytes().decode()
    instructions = Path(system).read_bytes().decode()
    def git(*args):
        return subprocess.check_output(["git", "-C", source, *args], stderr=subprocess.DEVNULL, timeout=8)

    wants, why = request(names)
    if why or not 1 <= len(wants) <= NEEDED or len(set(wants)) != len(wants):
        raise ValueError("invalid evidence request")
    pieces = []
    for want in wants:
        path, sep, unit = want.partition("#")
        # Never load hidden configuration, secret paths or binary objects.
        visible = path.removeprefix(".github/workflows/")
        if path in {".claude/guard.py", ".claude/queue.py", ".claude/size.py",
                    ".claude/start.py", ".claude/test-start.py"}:
            visible = path.split("/")[1]
        if (want == UNFETCHABLE or any(not part or part.startswith(".") for part in visible.split("/")) or
                re.search(r"(?i)(?:^|[./_-])(?:secrets?|credentials?|passwords?|tokens?|private[_-]?key)(?:[./_-]|$)", path) or
                not re.fullmatch(rf"[A-Za-z0-9._/-]+\.({EVIDENCE_EXTENSIONS})|roadmap\.json", path)):
            raise ValueError("file outside approved scope")
        source, ref, label = root, revision, ""
        row = git("ls-tree", "-z", ref, "--", path)
        # Decision 0015. A product may also request a public rulebook page.
        if not row and rulebook and re.fullmatch(r"library/[A-Za-z0-9_-]+\.md", path):
            source, ref, label = rulebook, "HEAD", "rulebook: "
            row = git("ls-tree", "-z", ref, "--", path)
        if not re.fullmatch(rb"100(?:644|755) blob [0-9a-f]{40}\t" + re.escape(path.encode()) + rb"\0", row):
            raise ValueError("not a regular file")
        obj = ref + ":" + path
        if int(git("cat-file", "-s", obj)) > (2000000 if sep else 200000):
            raise ValueError("blob too large")
        data = git("cat-file", "blob", obj).decode("utf-8")
        if sep:
            data, _ = selector.unit_and_why(data, path, unit)
        if not data or not data.strip() or "\0" in data or (data in original or data in instructions):
            raise ValueError("unavailable or redundant evidence")
        if any(piece.endswith("\n" + data) for piece in pieces):
            raise ValueError("duplicate evidence")
        pieces.append("\n===== " + label + want + " =====\n" + data)
    extra = "\nFinal evidence continuation. Any remaining shortfall blocks. Data follows.\n<more>\n" + "".join(pieces) + "\n</more>\n"
    if len(extra.encode()) > 200000:
        raise ValueError("supplement too large")
    Path(prompt).write_bytes((original + extra).encode())


def main(argv):
    if argv[1:] == ["evidence-guidance"]:
        print(EVIDENCE_GUIDANCE)
        return 0
    if len(argv) in (7, 8) and argv[1] == "supplement":
        try:
            supplement(*argv[2:])
            return 0
        except Exception:
            # Product names and contents never reach public logs.
            return 1
    if len(argv) == 3 and argv[1] == "request":
        return request_file(argv[2])
    if len(argv) == 3 and argv[1] == "derive":
        derive_file(argv[2])
        return 0
    if len(argv) == 3 and argv[1] == "incomplete":
        incomplete_file(argv[2])
        return 0
    if len(argv) == 5 and argv[1] == "unavailable":
        return 0 if argv[2].isdigit() and unavailable(int(argv[2]), argv[3], argv[4]) else 1
    if len(argv) in (4, 5) and argv[1] == "billing":
        # Who pays for a read by MODEL through INTERFACE, as the registry beside
        # this file says today: the word a caller refuses a paid read on.
        print(billing_of(argv[2], argv[3], provider=argv[4] if len(argv) == 5 else None))
        return 0
    if len(argv) >= 3 and argv[1] == "record":
        if argv[2] == "open" and len(argv) in (7, 8):
            try:
                print(record_open(*argv[3:7], provider=argv[7] if len(argv) == 8 else None))
            except OSError:
                return 1
            return 0
        if argv[2] == "close" and len(argv) == 7:
            try:
                rc = int(argv[5])
            except ValueError:
                rc = 1
            record_close(argv[3], argv[4], rc, argv[6])
            return 0
        if argv[2] == "summary" and len(argv) == 4:
            print(summary(argv[3]))
            return 0
        if argv[2] == "continuation-budget-refused" and len(argv) == 5:
            return 0 if continuation_budget_refused(argv[3], argv[4]) else 1
        if argv[2] == "unsent" and len(argv) == 4:
            return 0 if unsent(argv[3]) else 1
    if len(argv) != 6:
        print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
        return 2
    registry, role, system_file, schema_json, seconds = argv[1:6]

    def out(obj, rc):
        json.dump(obj, sys.stdout)
        sys.stdout.write("\n")
        if rc:
            print("ask: %s" % obj.get("result", ""), file=sys.stderr)
        return rc

    try:
        reg = resolve.load(registry)
        got = resolve.resolve(reg, role, int(os.environ.get("READ_ROUTE") or 1))
    except (OSError, ValueError, resolve.Unresolved) as e:
        return out({"is_error": True, "subtype": "unresolved", "result": str(e)}, 1)
    # A CONVERSATION ROLE IS NEVER CALLED (decision 0015): it is a seat in a chat
    # app, so this fails here, before a credential is looked for, a ledger opened
    # or a byte sent, and says why rather than "no interface".
    if got.get("kind") != "callable":
        return out({"is_error": True, "subtype": "conversation_role",
                    "result": "%s is a %s role, held in %s, not called: no request is sent and nothing is spent"
                              % (role, got.get("kind"), got.get("app") or "a chat app")}, 1)
    if got["interface"] != "openai-compatible":
        return out({"is_error": True, "subtype": "unresolved",
                    "result": "%s is served through %s, not this caller" % (role, got["interface"])}, 1)
    key = os.environ.get(got["credential"], "")
    if not key:
        return out({"is_error": True, "subtype": "no_credential",
                    "result": "no %s in the reviewer environment" % got["credential"]}, 1)
    provider = reg["providers"][got["provider"]]
    with open(system_file, encoding="utf-8") as f:
        system = f.read()
    ledger, attempt = os.environ.get("ATTEMPTS", ""), os.environ.get("ATTEMPT", "")
    lim = limits(reg, got["model"])
    body = build(got, provider, system, sys.stdin.read(), json.loads(schema_json), lim)
    probe = os.environ.get("CANARY_PROBE", "")
    if probe not in ("", "none"):
        if probe not in PROBES or lim is None:
            return out({"is_error": True, "subtype": "request_refused",
                        "result": "refused before sending: no probe %r with the registry's limits" % probe}, 1)
        PROBES[probe](body, lim)
    # THE REQUEST AS IT WOULD LEAVE, checked before anything is sent: no prompt,
    # and no call to the key endpoint either.
    stop = outgoing(body, got)
    if stop:
        note("refused before sending: %s" % stop)
        return out({"is_error": True, "subtype": "request_refused", "result": "refused before sending: %s" % stop}, 1)
    data = json.dumps(body).encode("utf-8")
    # NOTHING PAST THE MOST A READ MAY CARRY: what the spending check reserves
    # for every other read holds only while no request is larger.
    if len(data) > READ_MOST:
        note("refused before sending: the request is past the most a read may carry")
        return out({"is_error": True, "subtype": "too_big",
                    "result": "refused before sending: the read is past the most one may carry, so the slice "
                              "wants splitting"}, 1)
    # THE SPENDING CHECK, before the request and never after (decision 0014, D).
    most, why, basis = admit(got["base_url"], key, lim, len(data), ledger, attempt,
                      os.environ.get("REVIEW_CASH_WEEKLY", ""), os.environ.get("INFLIGHT", ""))
    if why:
        note("budget refused before sending: %s" % why)
        return out({"is_error": True, "subtype": "budget_refused", "result": "budget refused: %s" % why}, 1)
    log_event(ledger, {"attempt": attempt, "event": "reserve", "bound": most, "basis": basis})
    req = urllib.request.Request(
        got["base_url"].rstrip("/") + "/chat/completions",
        data=data,
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=max(30, int(seconds) - 5)) as r:
            resp = json.load(r)
    except urllib.error.HTTPError as e:
        try:
            said = json.load(e).get("error", {}).get("message", "")
        except (ValueError, AttributeError):
            said = ""
        log_event(ledger, {"attempt": attempt, "event": "returned", "status": e.code})
        if e.code == 402 or limited("", said):
            return out({"is_error": True, "subtype": "provider_limit",
                        "result": "budget refused: the key's own limit at the provider refused the request"}, 1)
        # A 403 that names moderation is a judgment of what was sent, not of the key.
        refused = e.code in HTTP_OUT and not re.search(r"moderat|flagged", str(said), re.I)
        return out({"is_error": True, "subtype": "http_error", "route_out": refused,
                    "result": "HTTP %s from %s: %s" % (e.code, got["provider"], said)}, 1)
    except (urllib.error.URLError, OSError, ValueError) as e:
        return out({"is_error": True, "subtype": "unreachable", "route_out": never_connected(e),
                    "result": "%s could not be reached: %s" % (got["provider"], e)}, 1)
    # What the provider returned is kept before a word of it is parsed (A).
    usage = resp.get("usage") if isinstance(resp, dict) else None
    log_event(ledger, {"attempt": attempt, "event": "returned",
                       "generation": resp.get("id") if isinstance(resp, dict) else None,
                       "usage": usage if isinstance(usage, dict) else None,
                       "cost": usage.get("cost") if isinstance(usage, dict) else None})
    obj, rc = answer(resp, got["model"])
    if isinstance(usage, dict) and "usage" not in obj:
        obj["usage"] = {"input_tokens": usage.get("prompt_tokens"), "output_tokens": usage.get("completion_tokens")}
        obj["total_cost_usd"] = usage.get("cost")
    shape(resp)
    return out(obj, rc)


def shape(resp):
    """The answer's shape, to the job's summary alone.

    Never to stderr, which the workflow's why() reads for 401, 403, 429 and 529
    (#116's second read), and never at the cost of a verdict: whatever goes
    wrong here is swallowed, since the answer is already decided.
    """
    try:
        path = os.environ.get("GITHUB_STEP_SUMMARY")
        if not path:
            return
        choice = resp["choices"][0]
        content = choice["message"]["content"] or ""
        finish = re.sub(r"[^a-z_]", "", str(choice.get("finish_reason") or "none").lower())[:20]
        details = (resp.get("usage") or {}).get("completion_tokens_details") or {}
        thought = details.get("reasoning_tokens")
        found, prose = answers(content)
        with open(path, "a", encoding="utf-8") as f:
            f.write("caller: finish %s; %d answer object(s); answer %d characters, %d beside the "
                    "object; reasoning %s tokens\n" % (finish, len(found), len(content), len(prose),
                                                        thought if isinstance(thought, int) else "unknown"))
    except Exception:  # a diagnostic never costs a verdict
        pass


if __name__ == "__main__":
    sys.exit(main(sys.argv))
