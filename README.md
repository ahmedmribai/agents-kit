# Agents Kit — Python Reliability Primitives for Autonomous Agents

**Dependency-free Python building blocks for reliable agent workflows.**

[![CI](https://github.com/ahmedmribai/agents-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/ahmedmribai/agents-kit/actions/workflows/ci.yml)
[![CodeQL](https://github.com/ahmedmribai/agents-kit/actions/workflows/codeql.yml/badge.svg)](https://github.com/ahmedmribai/agents-kit/actions/workflows/codeql.yml)
[![PyPI version](https://img.shields.io/pypi/v/agents-toolkit)](https://pypi.org/project/agents-toolkit/)
[![Python versions](https://img.shields.io/pypi/pyversions/agents-toolkit)](https://pypi.org/project/agents-toolkit/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)


**Five things an autonomous agent gets wrong silently, and the code that stops each one.**

Every module here came out of a system that ran continuously for months, made real decisions,
published real pages, sent real email — and earned exactly **$0**. Not because it crashed.
Because each of these five failures is invisible from the outside: the logs stay green, the
uptime stays 100%, the dashboards keep moving, and nothing works.

This is not a guide to building agents. There are plenty of those. This is the list of ways
mine failed *while reporting success*, each one reduced to a standalone module with tests.

Every module is dependency-free standard library. Install it, or copy the one file you need —
both are fine, it's MIT.

```bash
pip install agents-toolkit
```

The distribution is `agents-toolkit`; the import is `agents_kit`.

```
agents_kit.webhook_rail   signed webhook verification, retry deduplication, explicit ledger contracts
agents_kit.gates          quality gates with explicit UNKNOWN allow/block policy
agents_kit.staleness      catch loops that run forever and produce nothing
agents_kit.attention      budget arbitration with starvation visibility
agents_kit.delivery       validated HTTPS links and explicit fulfilment outcomes
```

56 tests cover the five reliability modules, optional adapter decisions, and security edge cases:

```bash
pip install pytest && python -m pytest tests/ -q
```

---

## The first incident, in full

Below is one of the five, complete — the diagnosis, not just the fix — so you can judge the
rest by it.

### 1. The money rail that had never once fired

**Symptom:** a live product, a working checkout, a correct webhook handler, and $0 recorded.

Four independent breaks, each individually silent, stacked:

- The webhook was registered against **the wrong service** — a sibling backend that did not
  own fulfilment. `last_sent_at: null`. It had never fired in its life.
- It was registered in **test mode**, so a real purchase would fire nothing at all.
- The signing secret was **empty** in the app's vault. `verify()` returned False for every
  call, so even correctly-routed webhooks 401'd. The secret existed — in a `.env` file forty
  feet away, under a different key name.
- Retries were **not deduplicated**, so anything that did get through would double-count.

Any monitoring you would plausibly have — endpoint uptime, error rate, latency — was green
throughout. The endpoint was *up*. Nothing ever asked it to do anything.

**The fix is an order of operations**, in `agents_kit/webhook_rail.py`:

```
verify -> parse -> dedupe -> record -> fulfil
```

Fulfilment runs **last**, and its failure does not roll back the recording:

> A sale you recorded but failed to deliver is a support ticket.
> A sale you delivered but failed to record is a hole in your books that nothing will surface.

Three rules inside `verify()` that are each easy to get wrong:

- Verify the **raw bytes**, never a re-serialised dict. `json.loads` then `json.dumps`
  reorders keys and changes whitespace; the signature will never match again.
- An **empty secret returns False**. It must never mean "skip the check" — an internet-facing
  revenue route that mints on an unverified call is a free-money endpoint for whoever finds it.
- Compare with `hmac.compare_digest`, not `==`, so you do not leak the expected digest
  one byte at a time.

**Test-mode money must never be income.** `Event.live` is the most important field on the
struct. Processor test orders, sandbox checkouts and your own smoke tests have to land in a
separate ledger. Mine did not, once: a hand-fired test webhook put **$98.99** into the
briefings, the P&L and the fitness function that decided what to build next. The system spent
weeks optimising toward a number that was a rehearsal.

**How to verify yours actually works — do this today:**

```bash
# 1. bad signature must be rejected
curl -s -o /dev/null -w "%{http_code}\n" -X POST https://your-host/webhook/provider \
  -H "X-Signature: deadbeef" --data-binary @payload.json     # expect 401

# 2. good signature must record exactly one row
#    (compute the HMAC over the exact bytes you send)
```

Then check your processor's webhook list for `last_sent_at`. If it is null, your rail has
never run, regardless of how good the handler code is.

> **Trap I lost an hour to:** if your endpoint is behind Cloudflare, it may return **403 error
> 1010** to `Python-urllib` while accepting browsers and your processor perfectly well. Test
> with a realistic `User-Agent` or you will debug a rail that was fine.

---

## The other four

Same shape, all of them: the system reported success and produced nothing.

- **The gate that fails closed and deadlocks everything** — why "the user said no" and "I could
  not ask the user" must be different verdicts, and what happens for months when they aren't.
- **The loop that ran for three weeks and produced nothing** — health checks answer *did it
  run?*. The question that matters is *did running it change anything?*
- **The tunable that was secretly an off-switch** — one number quietly starved a third of the
  system, and no error was ever raised.
- **Delivering the sales page to the person who just bought it** — the fulfilment bug that is
  invisible until someone has actually paid you.

The code for all four is in this package, free, above. The full write-ups — the specific
diagnoses, the numbers each was caught by, and the method that found them — are the paid
post-mortem:

**→ [Get the full post-mortem](https://get-agents-kit.com/agents-kit/)**

That is the part that isn't reproducible from the code: what the symptom looked like, every
wrong theory ruled out first, and the one measurement that finally showed what was happening.

---

## Licence

Code (`agents_kit/`, `tests/`): **MIT** — copy it, ship it, sell what you build with it.
The written post-mortem is sold separately and is not MIT; see `LICENSE-POSTMORTEM.txt`.


## Try the examples

The repository includes a runnable walkthrough of the public APIs:

```bash
python examples/basic_usage.py
```

The examples use in-memory adapters and synthetic data. They are for learning and local
experimentation, not production persistence or payment processing.

## Production integration notes

These modules are deliberately small primitives. They do not replace durable storage,
database transactions, provider-specific webhook verification, distributed coordination,
or end-to-end monitoring. Before using them in a live system, read
[Production integration boundaries](docs/production-integration.md). In particular:

- A webhook ledger must enforce event uniqueness with an atomic database constraint, and
  fulfilment needs a durable recovery path such as an outbox.
- `Verdict.UNKNOWN` is allowed by the quality-gate helper; security-sensitive callers
  must decide whether that policy is appropriate.
- The included staleness monitor is in-memory, and the attention arbiter does not guarantee
  strict fairness.
- Delivery idempotency depends on the caller's store and downstream provider behavior.


## Community and support

- [Contributing](CONTRIBUTING.md)
- [Support](SUPPORT.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security policy](SECURITY.md)
- [Citing Agents Kit](CITATION.cff)
- [Changelog](CHANGELOG.md)
- [Release process](docs/releasing.md)

Integration guides: [OpenAI Agents SDK](docs/integrations/openai-agents-sdk.md), [LangChain / LangGraph](docs/integrations/langchain.md), and [CrewAI](docs/integrations/crewai.md).

Bug reports and focused feature requests are welcome through the repository's issue templates.


## Early external use and more adopters wanted

Agents Kit has an initial **community-reported external experiment**. On 25 November 2026,
the maintainer of [DSHCorrectover/guard-sdk](https://github.com/DSHCorrectover/guard-sdk)
reported installing Agents Kit from `main` in a clean virtual environment and checking
PASS and fail-closed UNKNOWN behavior. Their public
[guard-sdk v0.2.0 commit](https://github.com/DSHCorrectover/guard-sdk/commit/4c333668d14803f09782a4357927af01e4f89611)
explicitly credits Agents Kit's gate semantics and adapts related decision concepts into a
separate JavaScript implementation.

This is a useful reported experiment and downstream adaptation—not a direct dependency,
official integration, production deployment claim, or verified CrewAI pre-tool hook.
Agents Kit has not independently run the downstream project's test suite. The scope,
evidence, and a source-review caveat about malformed expiry values are documented in
[the guard-sdk interoperability note](docs/interop/guard-sdk.md).

A staged independent verification was reported by [@hummbl-dev in CrewAI #5888](https://github.com/crewAIInc/crewAI/issues/5888#issuecomment-7201300274). The developer reported Python 3.12.3, a clean venv, Agents Kit 1.1.0 from a local clone pinned to commit `a1c76cb9db8edc7879ec085dc7d9d931a548b9cc`, PASS/BLOCK behavior, evaluator-fault UNKNOWN blocked under `unknown_policy="block"`, and **56/56 repository tests passing**. That first run verified adapter symbols and direct gate calls, not a CrewAI task execution.

The subsequent [real CrewAI runtime test](https://github.com/crewAIInc/crewAI/issues/5888#issuecomment-7228035688) used `crewai==1.15.45`, native function-calling dispatch, a localhost stub LLM, and a disk-backed side-effect counter. It found that the adapter as shipped was rejected at Task construction because of its return annotation; after a one-line delegating wrapper allowed the behavior test to run, PASS executed the tool once, while BLOCK only rejected task output after the tool had already run and retried (counter = 4). This is external developer-reported evidence, not maintainer-reproduced.

**Important:** the current CrewAI adapter is a task-output guardrail, not a pre-tool authorization mechanism. It does not stop tool side effects. Guardrail retries can repeat side effects. The annotation compatibility defect and pre-tool dispatch enforcement are separate problems; correcting the former does not solve the latter. No universal tool-dispatch coverage or production-deployment claim is made.

More independent developers are welcome to try the framework adapters in small, real
workflows and report what works, what fails, and what should change.

Until version 1.1.0 is published on PyPI, install the merged release candidate directly from
GitHub:

```bash
python -m pip install "git+https://github.com/ahmedmribai/agents-kit.git@main"
```

Install only the framework you plan to use (for example, `langchain`, `openai-agents`, or
`crewai`) separately.

- [Try the integrations](docs/integrations/)
- [Help validate the first integrations](https://github.com/ahmedmribai/agents-kit/issues/3)
- [Contribute an offline CrewAI tool-authorization example](https://github.com/ahmedmribai/agents-kit/issues/10)
- [Contribute audit and authorization-lineage tests](https://github.com/ahmedmribai/agents-kit/issues/11)
- [Report a reproducible bug](https://github.com/ahmedmribai/agents-kit/issues/new?template=bug_report.yml)

A minimal reproduction with package/framework versions is more useful than a star. Please
do not share secrets, customer data, or private production payloads.
