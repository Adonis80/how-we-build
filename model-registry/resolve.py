#!/usr/bin/env python3
"""Resolve a role to the model that holds it, from the one registry (decision 0008).

    resolve.py REGISTRY ROLE          every field, one `key=value` a line
    resolve.py REGISTRY ROLE FIELD    that field alone
    resolve.py REGISTRY ROLE FIELD N  that field on the role's Nth route (1 is its own model)
    resolve.py REGISTRY --switch ROLE MODEL CURRENT_REVISION AUTHOR_MODEL [OTHER_AUTHOR_MODEL ...]
    resolve.py REGISTRY --check       the registry checked whole; ok, or why not

Fields: role, kind, model, name, provider, interface, base_url, credential,
effort, effort_checked, fallback, app, picker, assignment, proved, routes, version.
`fallback` is the role to read on when this one does not answer, or empty:
never a model, so a switch is still one edit.

A reviewer role may name ordered routes (his order, 26 December 2026): its own
`model` first, then each {provider, model} in its `then` list. `routes` is how
many there are. Every route is held to the same approved list, status and
effort as the first, so a later route is never a weaker reader; each provider
is named once, so one read never spends a provider twice over.

A role is one of two kinds (decision 0015). `callable`, the default, is called
through an interface with a credential. `conversation` is a seat held in a chat
app (the lead, the consultant, their step-ups, the breaker): it resolves to an
app, a picker label and an effort, with no interface and no credential, so no
caller can send it a request; its `assignment` (assigned or operational) is
kept apart from `proved`, the evidence of a read-back. Any other kind is an
error, never read as either.

It fails closed. A role it cannot resolve cleanly — unknown, a model not in the
registry or not active, a provider or interface it does not know, an effort the
model does not list — is an error and a non-zero exit, never a default.
Standard library only: it runs on a bare runner, beside a secret.
"""
import copy
import json
import re
import sys

INTERFACES = ("claude-code", "openai-compatible")
KINDS = ("callable", "conversation")
ASSIGNMENTS = ("assigned", "operational")
USABLE = ("active", "fallback", "canary")
STATUSES = ("candidate", "canary", "active", "fallback", "deprecated", "blocked")
# WHO PAYS FOR A PROVIDER'S READS (his ruling, 23 December 2026: models and
# funding routes are swapped in this file, not in a caller). cash is billed per
# request; credit is a free balance that runs out or lapses, so it says when;
# plan is a subscription's allowance. A caller reads it here and never guesses
# it from the tool it calls through.
FUNDINGS = ("cash", "credit", "plan")
FIELDS = ("role", "kind", "model", "name", "provider", "interface", "base_url", "credential", "effort",
          "effort_checked", "fallback", "app", "picker", "assignment", "proved", "routes", "version")
# A role name is the only thing another file may say, so it is a plain word.
ROLE_NAME = re.compile(r"^[a-z][a-z0-9-]*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class Unresolved(Exception):
    pass


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _entry(reg, name):
    """The role `name`, or a fallback written inline as {model, effort}."""
    if isinstance(name, dict):
        return "(inline fallback)", name
    roles = reg.get("roles") or {}
    if not isinstance(name, str) or not ROLE_NAME.match(name) or name not in roles:
        raise Unresolved("no role %r in the registry" % (name,))
    return name, roles[name]


REVIEW_ROLES = {"reviewer-main": "max", "reviewer-risky": "high"}
# The seats that write what a reviewer reads: no reviewer route may resolve to
# the model that holds one, whichever provider serves it.
AUTHOR_ROLES = ("lead-session", "coder-fast", "coder-max", "frontend-fast", "frontend-max")


def routes(reg, role, entry):
    """The role's routes in order, each {provider, model}; the first is its own model."""
    models = reg.get("models") or {}
    first = entry.get("model")
    out = [{"provider": entry.get("provider") or (models.get(first) or {}).get("provider"), "model": first}]
    then = entry.get("then")
    if (then is not None or "provider" in entry) and role not in REVIEW_ROLES:
        raise Unresolved("%s names routes; only a reviewer role may" % role)
    if then is None:
        then = []
    if not isinstance(then, list) or any(not isinstance(r, dict) or set(r) != {"provider", "model"} for r in then):
        raise Unresolved("%s's routes are not a list of {provider, model}" % role)
    out += then
    if role in REVIEW_ROLES:
        providers = reg.get("providers") or {}
        for r in out:
            own = (models.get(r["model"]) or {}).get("provider") if isinstance(r["model"], str) else None
            if not isinstance(r["provider"], str) or r["provider"] not in providers or own not in providers \
                    or providers[r["provider"]].get("interface") != providers[own].get("interface"):
                raise Unresolved("%s's route %r cannot serve its model" % (role, r["provider"]))
        if len({r["provider"] for r in out}) != len(out):
            raise Unresolved("%s names one provider twice in its routes" % role)
    return out


def validate_assignment(reg, role, entry, model):
    pools = reg.get("approved_reviewers")
    rev = reg.get("review_revision")
    if (type(rev) is not int or rev < 1 or not isinstance(pools, dict)
            or set(pools) != set(REVIEW_ROLES)):
        raise Unresolved("invalid reviewer approvals or revision")
    pool = pools[role]
    if (not isinstance(pool, list) or not all(isinstance(x, str) and x for x in pool)
            or len(pool) != len(set(pool)) or entry.get("model") not in pool
            or model.get("status") != "active" or entry.get("kind", "callable") != "callable"
            or entry.get("fallback") is not None or entry.get("effort") != REVIEW_ROLES[role]
            or entry["effort"] not in (model.get("efforts") or [])):
        raise Unresolved("reviewer not approved for this role and effort")


def switch(reg, role, target, expected, authors):
    """Generate data only. No write, admission, dispatch or signing authority."""
    if role not in REVIEW_ROLES or str(reg.get("review_revision")) != expected:
        raise Unresolved("unknown role or stale reviewer revision")
    before = resolve(reg, role)
    if target == before["model"] or target not in reg["approved_reviewers"][role]:
        raise Unresolved("unchanged or unapproved reviewer")
    # Picker and callable IDs may be different names for the same model.
    identity = reg["models"][target].get("name")
    later = [reg["models"][r["model"]].get("name") for r in routes(reg, role, reg["roles"][role])[1:]]
    if any(reg["models"].get(a, {}).get("name") in later for a in authors):
        raise Unresolved("a later route is a contributor's model")
    if (not authors or not identity or any(a not in reg["models"] or
            reg["models"][a].get("name") in (None, "", identity) for a in authors)):
        raise Unresolved("missing, unknown or conflicting contributor")
    proposed = copy.deepcopy(reg)
    proposed["roles"][role]["model"] = target
    proposed["review_revision"] += 1
    after = resolve(proposed, role)
    for key in ("provider", "interface", "credential", "base_url", "effort", "fallback"):
        if before[key] != after[key]:
            raise Unresolved("review trust or billing boundary changed")
    old, new = (reg["models"][m] for m in (before["model"], target))
    if old.get("price_usd_per_million") != new.get("price_usd_per_million"):
        raise Unresolved("review price changed")
    if check(proposed):
        raise Unresolved("invalid registry")
    return proposed


def resolve(reg, name, route=1):
    """Every field of role `name` on its `route`th route, as a dict of strings."""
    role, entry = _entry(reg, name)
    # THE KIND, CHECKED FIRST AND NEVER GUESSED (decision 0015): an unknown kind
    # is refused, never read as a conversation, so a typo cannot quietly turn a
    # reviewer into a seat no caller may call, or the other way round.
    kind = entry.get("kind", "callable")
    if kind not in KINDS:
        raise Unresolved("%s has kind %r; a role is %s" % (role, kind, " or ".join(KINDS)))
    ways = routes(reg, role, entry)
    if type(route) is not int or not 1 <= route <= len(ways):
        raise Unresolved("%s has no route %r" % (role, route))
    entry = dict(entry, **ways[route - 1])
    model_id = entry.get("model")
    model = (reg.get("models") or {}).get(model_id)
    if not isinstance(model, dict):
        raise Unresolved("%s names model %r, which the registry does not list" % (role, model_id))
    if role in REVIEW_ROLES:
        validate_assignment(reg, role, entry, model)
    if model.get("status") not in USABLE:
        raise Unresolved("%s names %s, whose status is %r: only %s may hold a role"
                         % (role, model_id, model.get("status"), "/".join(USABLE)))
    if kind == "conversation":
        return _conversation(reg, role, entry, model_id, model)
    if model.get("app"):
        raise Unresolved("%s is a callable role on %s, a chat app's model: an app route has no interface "
                         "to call" % (role, model_id))
    provider_name = entry["provider"]
    provider = (reg.get("providers") or {}).get(provider_name)
    if not isinstance(provider, dict):
        raise Unresolved("%s is served by %r, which the registry does not list" % (model_id, provider_name))
    interface = provider.get("interface")
    if interface not in INTERFACES:
        raise Unresolved("%s speaks %r; the callers speak %s" % (provider_name, interface, "/".join(INTERFACES)))
    if not re.match(r"^[A-Z][A-Z0-9_]*$", str(provider.get("credential", ""))):
        raise Unresolved("%s names no credential" % provider_name)
    if interface == "openai-compatible" and not str(provider.get("base_url", "")).startswith("https://"):
        raise Unresolved("%s gives no https base_url" % provider_name)
    effort = entry.get("effort")
    efforts = model.get("efforts")
    if not isinstance(effort, str) or not effort:
        raise Unresolved("%s names no effort" % role)
    if efforts is not None and effort not in efforts:
        raise Unresolved("%s asks %s for effort %r, which it does not list (%s)"
                         % (role, model_id, effort, "/".join(efforts)))
    fallback = entry.get("fallback")
    if isinstance(fallback, dict):
        fallback = ""  # inline fallbacks serve roles nothing calls yet; a caller names a role
    elif fallback is None:
        fallback = ""
    elif not isinstance(fallback, str) or fallback not in (reg.get("roles") or {}):
        raise Unresolved("%s falls back to %r, which is not a role" % (role, fallback))
    got = {
        "role": role, "kind": "callable", "model": model_id, "name": model.get("name", ""), "provider": provider_name,
        "interface": interface, "base_url": provider.get("base_url", ""),
        "credential": provider["credential"], "effort": effort,
        "effort_checked": "yes" if efforts is not None else "no", "fallback": fallback,
        "app": "", "picker": "", "assignment": "", "proved": "", "routes": str(len(ways)),
        "version": str(reg.get("version", "")),
    }
    return _lines(role, got)


def _lines(role, got):
    # Each value becomes one line of a workflow's outputs: a line break in one
    # would be an output of its own.
    for key, value in got.items():
        if not isinstance(value, str) or "\n" in value or "\r" in value:
            raise Unresolved("%s's %s is not one line of text" % (role, key))
    return got


def _conversation(reg, role, entry, model_id, model):
    """A seat held in a chat app: its app, picker label and effort, and nothing a caller could use."""
    app = model.get("app")
    if model.get("provider") or not isinstance(app, str) or app not in (reg.get("apps") or {}):
        raise Unresolved("%s is a conversation role on %s, which is not a chat app's model (no app the "
                         "registry lists, or a provider an API caller could reach)" % (role, model_id))
    picker = model.get("picker")
    if not isinstance(picker, str) or not picker.strip():
        raise Unresolved("%s names no picker label" % model_id)
    effort, efforts = entry.get("effort"), model.get("efforts")
    if not isinstance(effort, str) or not isinstance(efforts, list) or effort not in efforts:
        raise Unresolved("%s asks %s for effort %r, which it does not list (%s)"
                         % (role, model_id, effort, "/".join(efforts or [])))
    if entry.get("fallback") is not None:
        raise Unresolved("%s falls back to %r; a conversation seat that is out is handed off, never "
                         "silently swapped" % (role, entry.get("fallback")))
    assignment, proved = entry.get("status"), entry.get("proved")
    if assignment not in ASSIGNMENTS:
        raise Unresolved("%s's status is %r; a seat is %s" % (role, assignment, " or ".join(ASSIGNMENTS)))
    if assignment == "operational" and not (isinstance(proved, str) and proved.strip()):
        raise Unresolved("%s is operational with nothing proving it; until its read-back is named it "
                         "is assigned" % role)
    return _lines(role, {
        "role": role, "kind": "conversation", "model": model_id, "name": model.get("name", ""),
        "provider": "", "interface": "", "base_url": "", "credential": "", "effort": effort,
        "effort_checked": "yes", "fallback": "", "app": app, "picker": picker,
        "assignment": assignment, "proved": proved or "", "routes": "0", "version": str(reg.get("version", "")),
    })


def session_routes(reg, adapter, capability, available):
    """Ordered intersection only. Neither a model caller nor a grant of access."""
    profiles = reg.get("session_adapters")
    expected = {"claude": {"workshop", "direction", "implementation", "mechanical", "lookup", "challenge"},
                "openai": {"workshop", "challenge"}}
    if type(profiles) is not dict or set(profiles) != set(expected):
        raise Unresolved("unknown session adapter")
    for key, required in expected.items():
        profile = profiles[key]
        if type(profile) is not dict or set(profile) != required:
            raise Unresolved("missing or unknown session capability")
        seen = set()
        for role, routes in profile.items():
            if (type(routes) is not list or not routes or
                    any(type(r) is not str or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9 .-]{0,63}", r)
                        or r.strip() != r for r in routes) or len(routes) != len(set(routes))):
                raise Unresolved("invalid session route")
            if key == "claude" and role == "challenge":
                if not set(routes) <= set(profile["implementation"]):
                    raise Unresolved("unbound challenge")
                continue
            if seen.intersection(routes):
                raise Unresolved("ambiguous session route")
            seen.update(routes)
    if adapter not in profiles or capability not in expected[adapter] or type(available) not in (set, list, tuple):
        raise Unresolved("unsupported session capability")
    return [r for r in profiles[adapter][capability] if r in available]


def check(reg):
    """Every fault in the registry, as sentences. Empty is clean."""
    faults = []
    try:
        session_routes(reg, "claude", "workshop", [])
    except Unresolved as exc:
        faults.append(str(exc))
    for role in REVIEW_ROLES:
        if role not in reg.get("roles", {}):
            faults.append("missing required reviewer role: " + role)
    for key in ("version", "reviewed"):
        if not reg.get(key):
            faults.append("no %s" % key)
    if reg.get("reviewed") and not DATE.match(str(reg["reviewed"])):
        faults.append("reviewed is not a date")
    for mid, model in sorted((reg.get("models") or {}).items()):
        if model.get("status") not in STATUSES:
            faults.append("%s has status %r" % (mid, model.get("status")))
        if not DATE.match(str(model.get("checked", ""))) or not model.get("source"):
            faults.append("%s does not say when it was checked and where" % mid)
    for pid, provider in sorted((reg.get("providers") or {}).items()):
        funding = provider.get("funding") if isinstance(provider, dict) else None
        if funding not in FUNDINGS:
            faults.append("provider %s does not say who pays: funding is %r, not %s"
                          % (pid, funding, "/".join(FUNDINGS)))
        elif funding == "credit" and not DATE.match(str(provider.get("funding_expires", ""))):
            faults.append("provider %s is paid from a credit and does not say the day it lapses" % pid)
    for aid, app in sorted((reg.get("apps") or {}).items()):
        if not DATE.match(str(app.get("checked", ""))) or not app.get("source"):
            faults.append("app %s does not say when it was checked and where" % aid)
    for name in sorted(reg.get("roles") or {}):
        if not ROLE_NAME.match(name):
            faults.append("role %r is not a plain word" % name)
        try:
            resolve(reg, name)
            entry = reg["roles"][name]
            for n in range(2, len(routes(reg, name, entry)) + 1):
                resolve(reg, name, n)
            if name in REVIEW_ROLES:
                called = lambda m: ((reg.get("models") or {}).get(m) or {}).get("name")
                writers = {called((reg["roles"].get(a) or {}).get("model")) for a in AUTHOR_ROLES} - {None}
                for r in routes(reg, name, entry):
                    if not called(r["model"]) or called(r["model"]) in writers:
                        faults.append("%s has a route on a model that writes what it reads" % name)
            if isinstance(entry.get("fallback"), dict):
                resolve(reg, entry["fallback"])
        except Unresolved as e:
            faults.append(str(e))
        # A fallback chain ends: a role that falls back to itself, at any depth,
        # is a loop no read would leave.
        seen, at = [], name
        while isinstance(at, str) and at:
            if at in seen:
                faults.append("%s falls back in a loop: %s" % (name, " > ".join(seen + [at])))
                break
            seen.append(at)
            at = ((reg.get("roles") or {}).get(at) or {}).get("fallback")
    return faults


def main(argv):
    if len(argv) >= 7 and argv[2] == "--switch":
        try:
            proposed = switch(load(argv[1]), argv[3], argv[4], argv[5], argv[6:])
        except (OSError, ValueError, KeyError, TypeError, Unresolved) as exc:
            print("switch refused: %s" % exc, file=sys.stderr)
            return 1
        # Emit a minimal change to the source layout. Never write the protected file.
        with open(argv[1], encoding="utf-8") as f:
            original = f.read()
        role = re.escape(json.dumps(argv[3]))
        updated = re.sub(r'("review_revision"\s*:\s*)[0-9]+',
                         lambda m: m[1] + str(proposed["review_revision"]), original, count=1)
        updated = re.sub('(' + role + r'\s*:\s*\{\s*"model"\s*:\s*)"[^"]+"',
                         lambda m: m[1] + json.dumps(argv[4]), updated, count=1)
        if json.loads(updated) != proposed:
            print("switch refused: registry changed or unexpected layout", file=sys.stderr)
            return 1
        sys.stdout.write(updated)
        return 0
    if len(argv) not in (3, 4, 5) or len(argv) == 5 and not re.fullmatch(r"[1-9][0-9]?", argv[4]):
        print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
        return 2
    try:
        reg = load(argv[1])
    except (OSError, ValueError) as e:
        print("the registry could not be read: %s" % e, file=sys.stderr)
        return 1
    if argv[2] == "--check":
        faults = check(reg)
        for f in faults:
            print("registry: %s" % f, file=sys.stderr)
        if not faults:
            print("ok: the registry names %d role(s) and %d model(s), each role resolving cleanly"
                  % (len(reg.get("roles") or {}), len(reg.get("models") or {})))
        return 1 if faults else 0
    try:
        got = resolve(reg, argv[2], int(argv[4]) if len(argv) == 5 else 1)
    except Unresolved as e:
        print("unresolved: %s" % e, file=sys.stderr)
        return 1
    if len(argv) >= 4:
        if argv[3] not in FIELDS:
            print("no field %r; the fields are %s" % (argv[3], ", ".join(FIELDS)), file=sys.stderr)
            return 2
        print(got[argv[3]])
        return 0
    for key in FIELDS:
        print("%s=%s" % (key, got[key]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
