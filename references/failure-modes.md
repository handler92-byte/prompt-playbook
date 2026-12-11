# Failure modes — the recurring catalogue

Check here before inventing a diagnosis. Each entry: what you see, why the
prompt made it reasonable, and the fix that generalises.

---

## 1. Defensive patch read as a top-level objective
**Symptom.** The model withholds or hedges information it demonstrably has. It
refers the user to a URL, or says it cannot be sure, when the answer is sitting
in the context you passed it.

**Cause.** A ban written for an older, hallucination-prone model —
*"never give a customer the wrong plan details; point them to the URL instead"* —
is now read by a strongly instruction-following model as a **goal**, not a
guard-rail. It outranks the task. This looks exactly like a capability
regression and is not one.

**Fix.** Replace the blanket negative with balanced guidance that names the
source of truth: *the context you were given is accurate for this customer, and
legacy allowances do exist.* Do not simply soften the ban — say what IS true.

**Prevention.** Track defensive patches in version control with the date and the
model they were added for, so they can be audited out on the next migration.
Patches accumulate quickly and start contradicting each other.

---

## 2. Missing method, supplied emphasis
**Symptom.** Arithmetic, date maths, proration, unit conversion or a lookup is
wrong or vague. The model shows its working in prose and the working is bad.

**Cause.** The prompt says the task is critical but never says *how*.
**Instructions do not add capabilities.** Emphasis is not a method.

**Fix.** Provide a tool, define its schema, and run the logic deterministically
in code. Then change the prompt line from exhortation to routing:
*"call the tool — do not estimate."* Where a tool is overkill, at minimum give a
`<reasoning>` field so the model has somewhere to work before it answers.

---

## 3. One-sided cost
**Symptom.** The model refuses to escalate, refuses to ask a clarifying
question, or refuses to stop — in the direction of whichever cost the prompt
named.

**Cause.** The prompt priced one error and not the other. *"Each escalation
costs about $8 and counts against first-contact resolution"* gives the model one
number to minimise and no number for the cost of getting a billing dispute
wrong. It optimises exactly what you gave it.

**Fix.** State both sides. *Escalation costs $8 in agent time; a wrong answer on
a dispute costs a refund plus customer trust.* Then give the routing rule. More
capable models navigate the nuance well **once they have the full picture** —
and badly when handed half of it.

**Prevention.** Grep your prompts for one-sided targets: any number, any "avoid
X unless absolutely necessary", any metric named without its counterweight.

---

## 4. No output contract
**Symptom.** Shape varies run to run. Parsing is flaky. Sometimes there is
preamble, sometimes not. Occasionally the closing tag never arrives.

**Cause.** The format was requested in prose. A request is not a constraint.

**Fix.** Enforce in the harness: a designated `<response>` block, a **stop
sequence on the closing tag**, or native structured output. Prose instructions
are the fallback, not the mechanism.

---

## 5. Prompt debris
**Symptom.** Diffuse weirdness — odd tone, irrelevant references, the model
mentioning things that are not part of the task.

**Cause.** Content pasted from a web page or a knowledge base, with its
navigation headers, hero-image captions, cookie notices, author bylines and
"related articles" lists still attached. Or a false persona the prompt asserts
and the task contradicts.

**Fix.** Clean it, and tag what remains: `<role>`, `<guidelines>`, `<policy>`,
`<tone_of_voice>`, `<data>`. **If a human cannot tell data from policy from
guidelines by reading the prompt, the model cannot either.**

---

## 6. Monolithic self-check
**Symptom.** Output truncates, latency balloons, token count hits the ceiling,
and quality is *worse* than the simpler version.

**Cause.** You told one prompt to do the task and then audit itself. It has to
hold the whole problem and the whole rubric in one generation.

**Fix.** Decompose into generator → evaluator → repair as separate calls. In the
source talk this was the difference between 2/5 at 16,000 tokens and 5/5 at
6,449 — on the same model.

---

## 7. Fitted to the eval set
**Symptom.** Training grid fully green; held-out cases fail.

**Cause.** Changes addressed the specific test rows rather than the failure
modes behind them.

**Fix.** For each past version, ask what the general statement of the failure
was. Where the answer is "this input", that version is suspect. Re-derive the
fix at the level of the mode, and re-run both sets.
