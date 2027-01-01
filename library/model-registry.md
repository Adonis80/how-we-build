# The model registry

Scope: every repository under this rulebook, in either stack. Open when: asking which model holds a role, or switching the model behind a role.

**One file names models: `model-registry/registry.json`** ([decision 0008](https://github.com/Adonis80/how-we-build/issues/103)). Everything else asks for a role: `reviewer-main`, `reviewer-risky`, `reviewer-frontend`, `coder-fast`, `coder-max`, `frontend-fast`, `frontend-max`, `agent-fast`, `max-subagent`, the session seats `lead-session` and `assistant` (below), and the debate's seats, conversation roles no caller calls (decision 0015, `library/consultant.md`). The size hook's `size-hook/limits.json` lists models only by their context size. Each fact in the registry carries the date it was checked and its source.

**Session adapters.** The registry's session_adapters lists existing tool preferences and local picker aliases by capability; `resolve.py`'s session_routes orders the ones available. An alias proves neither the underlying model nor permission to use it.

**The session seats.** `lead-session` is the lead's seat in a working cloud session and `assistant` the seat of a session that relays for him (`library/session-changeover.md`, *An assistant relays*). No caller calls either: a session's model is set when it is started. **At the lead's weekly limit** the next lead session is started on `lead-session`'s fallback, by whichever session starts it, never on the assistant's model (his word, 19 November 2026, 09:41 UTC, in the coordinator's chat, filed on [#433](https://github.com/Adonis80/how-we-build/issues/433#issuecomment-7005596859): *"if we hit further weekly fable limits we will switch to opus. 5.5"*); when the limit lifts, the role's own model again.

**Asking for a role.** `python3 model-registry/resolve.py model-registry/registry.json <role>` prints what the role resolves to: the model, provider, calling interface, credential, effort and fallback role. Add a field's name for that field alone. A role that cannot resolve cleanly (unknown, a blocked model, an effort the model does not take) is an error, never a default.

**Calling the builder.** `python3 model-registry/build.py --brief B.md --read FILE ... --into DIR --cap 0.10 --log LOG` sends one piece to `coder-fast` and writes the files it returns inside DIR. `--balance` says what is left. The cap is in dollars and is checked before anything is sent (`library/two-stacks.md`, *Two designs, one builder*).

**Who pays.** Each provider in the registry says its `funding`: `cash` billed per request, `credit` a free balance with the day it lapses, or `plan` a subscription's allowance. His ruling, 23 December 2026: “make models and funding routes independently interchangeable” and “Prioritise expiring free credits and never silently fall back to paid usage” ([Hemz-OS #579](https://github.com/Adonis80/Hemz-OS/issues/579#issuecomment-8018533984)).

**No independent reviewer runs** (his order, 29 December 2026). The registry's `reviewer-` roles are called by nothing here. Myst's gate, and Fixed's and Phena's pages that called it, come out with one pull request each, opened 31 December 2026; two older drafts, Fixed's #1 and Phena's #3, still hold a copy and are not merged with it in.

**Switching.** Change the role's `model` in the registry to another on its approved list, raise the revision, add an upgrade log line, and run `resolve.py REGISTRY --check`. A model new to the approved list is its own choice, with its source and date.

**A product's code goes to the registry's provider** (his ruling, 6 October 2026: *"remove this rule where Anthropic is the only provider that is allowed the products private code"*). Any call that carries it asks the provider not to store or train on it: a promise, not proof.
