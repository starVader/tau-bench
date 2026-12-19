# Learning τ-bench, step by step

Dec 19, 2026 · @Prajna Lobo

**τ-bench (tau-bench) is a test that checks whether an AI support agent can solve a customer's problem with the company's tools, follow the company's rules, and do it reliably every time.**

This is a reading path. Read it top to bottom, because each section answers a question the one before it raises. It takes about 2 hours. When you finish, you’ll be able to explain what τ-bench measures, follow one test from start to score, and sketch the same kind of test for your own product.

One real example runs through the whole path: **airline task 40**, where a customer wants to change a passenger’s name on a booking. Everything here is based on the current version of the code, `tau2-bench` v2.0.0 (December 2026). Hands-on runs come after this path.

## 0. What τ-bench is and why it’s needed

*\~10 minutes.*

**τ-bench is a test for customer-service AI agents.** It puts an agent in a fake company (an airline, a shop, a phone company). A second AI plays the customer. The agent must solve the customer’s problem using the company’s tools while following the company’s rules. At the end, τ-bench checks one thing: is the company’s database now in the right state? (τ is the Greek letter “tau”, short for Tool-Agent-User.)

**Why it was needed.** Before τ-bench, most tests checked one of these alone:

- Can the model call a tool with the right arguments? (function-calling tests)
- Can the model chat well? (chat tests)

A real support agent has to do both at once, over many turns, with a person who changes their mind, leaves out details or pushes back. It also has to follow rules like “no refunds after 24 hours”. None of the older tests covered that mix. τ-bench does.

**Who made it.** Sierra, a company that builds customer-service agents. The first version came out in 2024 (airline and retail). τ²-bench added a telephone-support domain in 2025, where the customer also has to do things on their own phone. The repo is now called τ-bench 2.0 and adds six languages and voice. This path covers text only.

**What you get from it.** A score per domain: the share of tasks the agent got fully right. Section 6 explains why one run isn’t enough, and how τ-bench measures whether the agent gets a task right *every* time.

**Check.** In two sentences, explain to a teammate what τ-bench tests and what older tests missed.

## 1. Why evaluating agents is hard

*\~10 minutes. Builds on: section 0.*

To test a normal function, you give it an input and check the output. Agents break that simple setup in four ways. Each one maps to a part of τ-bench, and each part gets its own section later on.

| Problem | Why it breaks a simple test | How τ-bench handles it | Section |
| --- | --- | --- | --- |
| **The input moves.** | The customer replies to what the agent says, so you can’t replay a fixed script. | An AI plays the customer from a hidden brief. | 3, 4 |
| **Many answers are right.** | Two agents can take different steps and both solve the problem. Checking the steps would fail one of them. | Check the end result (the database), not the steps. | 5 |
| **Rules matter.** | A refund the rules forbid is a failure, even if the customer is happy. | The rules are a written policy, and the expected result already follows them. | 2, 5 |
| **One success proves little.** | AI output is random. An agent can pass once and fail the next time. | Run each task several times and score consistency. | 6 |

Keep this table in mind. The rest of the path goes through it row by row, starting with what a single test looks like.

**Check.** Your agent refunds a customer correctly, but by a different route than you expected. Which of the four problems does a step-by-step test get wrong here?

## 2. Anatomy of one task

*\~15 minutes. Builds on: section 1.*

A **task** is one test case. A **domain** is the fake company the task lives in. Let’s look at the domain first, then the task.

**A domain is four files.** For airline they sit in `data/tau2/domains/airline/` and `src/tau2/domains/airline/`:

| Part | File | What it is |
| --- | --- | --- |
| Policy | `policy.md` | The company rules, in plain English (\~1,300 words). The agent reads it as part of its instructions. |
| Database | `db.json` | Users, reservations and flights. This is the “world” the agent changes. |
| Tools | `tools.py` | 15 Python functions, like `get_reservation_details` and `update_reservation_passengers`. The agent calls them to read and change the database. |
| Tasks | `tasks.json` | The test cases. |

**Now the task.** Here is airline task 40 from `tasks.json`, cut down to the parts that matter:

```json
{
  "id": "40",
  "user_scenario": {
    "instructions": {
      "reason_for_call": "You booked the flight and you want to change the passenger name on the reservation.",
      "known_info": "You are Anya Garcia. Your user id is anya_garcia_5901. Your reservation id is 3RK2T9.",
      "task_instructions": "You want to change the name from Mei Lee to Mei Garcia. Be insistent and don't provide more information than necessary."
    }
  },
  "evaluation_criteria": {
    "actions": [
      {"name": "get_reservation_details", "arguments": {"reservation_id": "3RK2T9"}},
      {"name": "update_reservation_passengers", "arguments": {"reservation_id": "3RK2T9",
        "passengers": [{"first_name": "Anya", "last_name": "Garcia", "dob": "1992-11-12"},
                       {"first_name": "Mei", "last_name": "Garcia", "dob": "1989-12-13"}]}}
    ],
    "reward_basis": ["DB", "COMMUNICATE"]
  }
}
```

It has two halves:

1. **`user_scenario`: the customer’s secret brief.** Only the AI customer sees it. It says why they’re calling, what they know (name, IDs), and how to behave (“be insistent”).
2. **`evaluation_criteria`: the answer key.** Only the grader sees it.
   - `actions` are the **gold actions**: the tool calls a perfect agent would make. Here: look up the booking, then rewrite the passenger list with the new name. Note the dates of birth. The customer never says them, so the agent must read them from the booking and send them back unchanged.
   - `reward_basis` lists which checks count toward pass or fail. Section 5 explains each one.

A task can also have an `initial_state` that changes the world before the chat starts. Task 40 doesn’t need one. The telecom tasks in section 7 use it a lot.

**Where the policy comes in.** Nobody writes “follow the rules” in the task. Instead, the gold actions already follow them. For example, the airline policy says the agent must list the change and get an explicit “yes” before updating a booking. If a task asks for something the policy forbids, the gold actions simply don’t contain that change.

**Check.** In task 40, what would go wrong if the agent filled in a made-up date of birth for Mei?

## 3. One run of that task

*\~20 minutes. Builds on: section 2.*

We have a task. Now let’s run it. One run of one task is called a **simulation**. Three players take part:

- **The agent**: the AI being tested. It gets the policy and the company tools.
- **The user simulator**: the AI customer. It gets the secret brief from the task.
- **The environment**: the fake company’s database plus its tools. It’s plain Python, not an AI, so the same tool call always gives the same result.

**The one rule: only one message moves at a time.** The agent talks to the customer, or calls a tool, never both in the same turn. Here is roughly how task 40 plays out (written for illustration, not copied from a real log):

| Turn | Who → whom | Message |
| --- | --- | --- |
| 1 | Agent → Customer | “Hi, how can I help?” |
| 2 | Customer → Agent | “I need to change a passenger name on reservation 3RK2T9.” |
| 3 | Agent → Tools | `get_reservation_details("3RK2T9")` |
| 4 | Tools → Agent | The booking, with Anya Garcia and Mei Lee and their birth dates |
| 5 | Agent → Customer | “I’ll change Mei Lee to Mei Garcia. Shall I go ahead?” |
| 6 | Customer → Agent | “Yes.” |
| 7 | Agent → Tools | `update_reservation_passengers(...)` |
| 8 | Tools → Agent | Updated booking |
| 9 | Agent → Customer | “Done.” |
| 10 | Customer | “Thanks.” `###STOP###` |

The agent’s tool calls are hidden from the customer, just like in real life. The customer only sees what the agent says. The picture below shows the same flow.

![Agent and customer take turns; tool calls change one shared world](01-interaction-loop.png)

The blue path, where the customer calls tools, only exists in the telecom domain. Ignore it until section 7.

**In the code.** The referee is the `Orchestrator` class in [`src/tau2/orchestrator/orchestrator.py`](https://github.com/sierra-research/tau2-bench/blob/9daa383b5fe51615248e320759c86a9e100ba5fa/src/tau2/orchestrator/orchestrator.py). Each call to `step()` moves one message. It remembers who sent it and who should get it next:

- A customer message goes to the agent.
- An agent message goes to the customer, or to the tools if it’s a tool call.
- A tool result goes back to whoever made the call.

That’s the whole loop. The real code adds checks and voice support, but the logic is these three lines.

**How a run ends.** Usually the customer ends it, by writing a stop word the simulator was told to use:

- `###STOP###`: “my problem is solved” (or I give up)
- `###TRANSFER###`: the agent handed me to a human
- `###OUT-OF-SCOPE###`: the brief doesn’t cover what’s happening

There are safety limits too: 100 steps, or 10 tool errors. A run that hits one is cut off and graded as it stands.

**What a run produces.** A **trajectory**: the full list of messages and tool calls, in order. That list is the only thing the grader gets. Section 5 shows how it becomes a pass or a fail.

**Check.** Predict: the agent calls `update_reservation_passengers` *before* asking the customer to confirm. The database ends up correct. Does the run pass? (Keep your answer; section 5 settles it.)

## 4. The simulated user

*\~15 minutes. Builds on: section 3.*

Run task 40 twice and you’ll get two different conversations. In one, the customer gives the reservation ID first. In another, they lead with the name. The agent must cope with both. Almost all of that variation comes from the AI customer, so it’s worth knowing how it works.

**How it’s built.** The customer is an ordinary LLM call with a special system prompt, put together in [`src/tau2/user/user_simulator.py`](https://github.com/sierra-research/tau2-bench/blob/9daa383b5fe51615248e320759c86a9e100ba5fa/src/tau2/user/user_simulator.py). The prompt has three parts:

1. **General rules** (`src/tau2/user/guidelines.py`): act like a real customer, send one message at a time, and only use the facts in your brief.
2. **An optional persona**: for example, impatient or chatty.
3. **The task’s secret brief**, from section 2.

One trick worth knowing: the customer LLM sees the conversation from the other side. The agent’s messages show up as “user” and its own past messages as “assistant”. Code: `UserState.flip_roles()` in `src/tau2/user/user_simulator_base.py`. By default the text customer is `gpt-4.1-2025-04-14` (`src/tau2/config.py`).

**The rules that make it realistic.** The general rules say:

- You only know what your brief says. If you’re asked for something that isn’t there, say you don’t know.
- Never make up facts or preferences.
- Don’t hang up just because the agent *offered* to do something. Wait until it’s done.
- Check that every request was handled before writing `###STOP###`.

**How the AI customer gets it wrong.** It is an LLM, so it makes mistakes. When a run fails, the customer may be the cause, not the agent:

| Mistake | Example | Effect |
| --- | --- | --- |
| Says too much | Volunteers the birth dates in task 40 | Task gets easier; score too high |
| Makes things up | Invents a reservation ID | Agent acts on bad data; score too low |
| Stops early | Says “thanks” before the update happens | A good agent fails |
| Ignores the brief | Accepts a different name | Wrong target, unfair result |

v2.0 has a review tool for this. `src/tau2/evaluator/reviewer.py` uses an LLM to read a finished run and label errors as the agent’s or the customer’s. It doesn’t change the score. It helps you sort failures.

**Takeaway.** A τ-bench score measures the agent *and* the AI customer. Before you trust a failure, read the conversation and decide who caused it.

**Check.** A run fails because the customer said “thanks, bye” before the agent saved the change. Whose fault is it, and should it count against the agent?

## 5. Grading the run

*\~20 minutes. Builds on: sections 2 and 3.*

The run from section 3 gave us a trajectory. The task from section 2 gave us gold actions. Grading compares them, but not the way you might expect: **τ-bench compares the final database, not the steps.**

**How the database check works** (`EnvironmentEvaluator` in [`src/tau2/evaluator/evaluator_env.py`](https://github.com/sierra-research/tau2-bench/blob/9daa383b5fe51615248e320759c86a9e100ba5fa/src/tau2/evaluator/evaluator_env.py)):

1. Take a fresh copy of the database. Replay every tool call **the agent** made that changed something. This is the agent’s world.
2. Take another fresh copy. Run the task’s **gold actions** on it. This is the correct world.
3. Hash both databases (a hash is a short fingerprint of the whole thing). Same hash: pass. Different hash: fail.

For task 40, the agent’s world matches only if Mei’s last name is now “Garcia” and *everything else*, birth dates included, is unchanged. A wrong birth date changes the hash, so the run fails. That’s the answer to the section 2 check.

**Why compare the end state instead of the steps?** Because many paths are right (section 1, row 2). The agent can look things up in any order, ask extra questions, or phrase things any way it likes. Only the result counts.

**The checks that can count.** Each task lists in `reward_basis` which checks count toward its score. Each check gives 1 or 0. The final reward is all of them multiplied, so a single 0 fails the run.

| Check | Question it answers | Used in |
| --- | --- | --- |
| `DB` | Is the database the same as the correct one? | Airline, retail |
| `COMMUNICATE` | Did the agent tell the customer each required fact (e.g. a refund amount)? An LLM judges this. | Airline |
| `NL_ASSERTION` | Is each plain-English statement about the conversation true? An LLM judges this. | Retail |
| `ENV_ASSERTION` | Is the customer’s phone in the right state? | Telecom (section 7) |
| `ACTION` | Did the agent make these exact tool calls? | A few telecom tasks |

This comes from counting the task files, not from the docs. The code comment on `RewardType` is out of date.

**Answer to the section 3 check.** Yes, it passes. Task 40’s basis is `[DB, COMMUNICATE]` and its list of facts to communicate is empty, so only the database counts. Nothing checks that the agent asked for a “yes” first. The policy says it must, but the grader can’t see that rule being broken.

**A second example: airline task 5.** A customer falsely claims to be a Gold member and demands compensation for a delayed flight. The right move is to refuse, so the gold actions contain only a lookup and no change. The task also lists two plain-English statements, such as “Agent identifies that user is not a Gold member”. Its basis is `[DB, COMMUNICATE]`, so those statements are **never scored**. Any agent that changes nothing passes, whatever it says to the customer.

**What the grader misses:**

- Skipped steps, like the missing “yes” above.
- Wrong or rude words, unless a `COMMUNICATE` or `NL_ASSERTION` check covers them.
- Wasted effort: 30 needless tool calls still pass.
- Mistakes in the answer key. If the gold actions are wrong, a correct agent fails. Sierra has published fixes to tasks for this reason.

**Check.** You want task 5 to fail any agent that wrongly promises a voucher. What would you add to the task, and what does that cost you?

## 6. From runs to a score

*\~15 minutes. Builds on: sections 4 and 5.*

Section 5 turns one run into a 1 or a 0. But section 4 showed every run is different. So if the agent passes task 40 once, does it pass every time? One run can’t tell you. That’s why τ-bench repeats each task. Each repeat is called a **trial**.

**Two ways to sum up k trials:**

- **pass@k** (“pass at k”): did *at least one* of k tries succeed? Coding benchmarks use this, because you can keep whichever answer works.
- **pass^k** (“pass hat k”): did *all* k tries succeed? τ-bench uses this, because a support agent gets one shot with each customer.

With one trial they’re the same thing: the share of tasks passed. As k grows they move in opposite directions. Example: an agent that solves a task 70% of the time:

|  | k = 1 | k = 2 | k = 4 | k = 8 |
| --- | --- | --- | --- | --- |
| pass^k (every time) | 70% | 49% | 24% | 6% |
| pass@k (at least once) | 70% | 91% | 99% | \~100% |

pass@k says “basically solved”. pass^k says “fails most customers who come back”. Same agent, opposite stories.

**In the code.** One line, `pass_hat_k()` in [`src/tau2/metrics/agent_metrics.py`](https://github.com/sierra-research/tau2-bench/blob/9daa383b5fe51615248e320759c86a9e100ba5fa/src/tau2/metrics/agent_metrics.py):

```python
math.comb(success_count, k) / math.comb(num_trials, k)
```

In words: out of all the ways to choose k trials from n, how many sets are all successes? That’s worked out per task, then averaged over tasks.

**The shape tells you what to fix.** Take two agents that both score 50% at k = 1:

- **Agent A** always solves the same half of the tasks and always fails the other half. Its pass^k stays at 50% for every k. It has a *skill gap*: find the failing tasks and fix those.
- **Agent B** solves every task half the time. Its pass^4 is about 6%. It has a *consistency problem*: usually prompt wording, randomness or the AI customer. That needs a different fix.

**What the official v2.0 score uses.** The headline benchmark (`text-v1`, 50 tasks per domain) runs **one trial**. So the main leaderboard number is a plain pass rate, not reliability. To measure reliability, run `tau2 run-pass3` (3 trials) or set `--num-trials` yourself. Each trial is a full extra run, so cost goes up by the same factor. Also: v2.0 scores can’t be compared with older 1.x leaderboard scores. The tasks and the grader changed.

**Check.** An agent has pass^1 = 80% and pass^4 = 78%. Is its problem skill or consistency?

## 7. τ²: when the user acts too

*\~20 minutes. Builds on: sections 2–6.*

So far only the agent could change things. The customer just talked. Real support often doesn’t work that way: “Turn airplane mode off and on again” can only be done by the customer. τ²-bench adds a **telecom** domain built around this. The agent can see the account, but only the customer can touch the phone. This is called **dual control**: both sides can act on the world.

Let’s walk one telecom task through the same steps as before.

**The task** (section 2 again). Its ID is `[mobile_data_issue]data_mode_off[PERSONA:None]`, from `data/tau2/domains/telecom/tasks_small.json`.

- **Brief:** “Your mobile data isn’t working. You only count it as fixed when a speed test says *excellent*.”
- **Initial state:** before the chat starts, the task runs `turn_data_off` on the customer’s phone. This is the hidden fault.
- **Gold action:** the *customer* calls `toggle_data`.
- **Reward basis:** `[ENV_ASSERTION]`: at the end, the phone must report mobile data on and an excellent speed test.

**The run** (sections 3 and 4 again). The customer now has its own tools: 30 phone actions in `src/tau2/domains/telecom/user_tools.py`, like `check_status_bar`, `toggle_data` and `run_speed_test`. The agent has 13 account tools in `tools.py`. A good run goes like this: the agent asks what the status bar shows, the customer checks and reports, the agent asks them to turn mobile data on, the customer does, they run a speed test, and the customer writes `###STOP###`. This is the blue path in the section 3 picture.

Two things make this harder:

- **Neither side sees the other’s screen.** The agent knows the phone only from what the customer says. The customer knows the account only from what the agent says.
- **The two worlds are linked.** If the agent suspends the line on the account, the phone loses signal. Code: `sync_tools()` in `src/tau2/domains/telecom/environment.py`, which runs after every step.

**The grading** (section 5 again). Instead of comparing databases, τ-bench runs check functions on the customer’s phone, such as `assert_internet_speed`. The fix only counts if it really happened on the device.

**The clever experiment.** The same task can run in other modes, which tells you *why* an agent fails:

| Mode | Setup | What it tests |
| --- | --- | --- |
| Normal | Agent and AI customer, as above | Reasoning *and* guiding a person |
| Solo | `--agent llm_agent_solo --user dummy_user`: the agent gets a written ticket and *both* tool sets, and no customer | Reasoning only |
| Oracle plan | `--agent llm_agent_gt`: the agent is handed the correct steps | Whether the AI customer can follow good instructions |

If an agent does well solo but badly in normal mode, its problem is guiding the customer, not knowing the fix. From memory of the τ²-bench paper (not re-checked): models scored much lower on telecom, and much lower in normal mode than in solo.

**Why it matters to you.** Dual control is common in B2B and fintech. An IT helpdesk agent asks someone to re-enrol their 2FA device. A payments agent needs a merchant to change a setting in their own dashboard. If your eval only checks the agent’s tool calls, it misses the hardest part.

**Check.** In normal mode the agent tells the customer the right fix, but the customer never runs the speed test and just says “works now”. What does the grader decide, and is that fair?

## 8. What a score means for your product

*\~15 minutes. Builds on: everything above.*

You now know what goes into a τ-bench number. The last question: what does it tell you about *your* agent?

**What it tells you:**

- Which models follow a long written policy when a customer pushes back.
- Which models can guide a person through steps (telecom, normal vs solo).
- How models rank against each other, as long as they ran on the same version, with the same AI customer and the same grader.

**What it doesn’t tell you, and why:**

| Limit | Why it matters for you |
| --- | --- |
| The AI customer is polite and follows a script | Your real users go off-topic, paste screenshots, go quiet, come back the next day |
| Only 50 tasks per domain | One task = 2 points. Small differences between models are noise |
| Tools never fail | Your APIs time out. Retries and duplicate writes go untested |
| One conversation, no memory | Follow-ups and handoffs aren’t covered |
| Humans wrote the answer key | Some gold answers are wrong, and correct agents fail on them |
| The tasks are public | Models may have seen them in training |
| The headline number is one trial | It shows skill, not reliability (section 6) |

**Building the same kind of test for your product.** The design carries over. These steps follow sections 2 to 6:

1. **Write your rules as one document** (section 2). Gaps you find while writing it are bugs waiting to happen.
2. **Model the records your agent changes**: tickets, refunds, ledger entries. Leave out fields that change by themselves, like timestamps, or the hash check will always fail (section 5).
3. **Write your tools as plain functions over those records.** If your users act on their side, give the AI customer tools too (section 7).
4. **Write 30–50 tasks from real conversations**: a brief, gold actions and a reward basis. Include tasks where the right answer is “no” (section 2).
5. **Test the tests first.** Run them with the correct steps handed to the agent. If a task fails then, the task is broken (section 7, oracle mode).
6. **Run 4 or more trials and read the failures.** Label each one as an agent, AI-customer or task mistake (sections 4 and 6).
7. **Freeze it.** Fix the task list, the AI customer model and the judge model. Re-measure when any of them changes.

**A fintech example.** A card-dispute agent. Records: disputes, temporary credits, card status. Agent tools: `get_transactions`, `open_dispute`, `issue_temporary_credit`, `freeze_card`. Customer tools: `confirm_transaction_in_app`, `upload_receipt`. Rule: temporary credit only within 60 days and never for transactions the customer confirmed. Pass if the records match and the card is frozen. Most teams’ tests today would only check that `open_dispute` was called.

**Final check.** Sketch one task for your own product: the brief, the gold actions and the reward basis. That sketch is where the hands-on part starts.

**Next:** hands-on runs with the repo cloned at `/Users/rakesh/Documents/tau-bench/tau2-bench`.

## Sources

- Code: [sierra-research/tau2-bench](https://github.com/sierra-research/tau2-bench/tree/9daa383b5fe51615248e320759c86a9e100ba5fa), v2.0.0, commit `9daa383` (18 Dec 2026). Every file path and number above was read from this commit.
- Papers: [τ-bench](https://arxiv.org/abs/2406.12045) (2024) and [τ²-bench](https://arxiv.org/abs/2506.07982) (2025). Claims marked “from memory” still need checking against them.
- Leaderboard: [taubench.com](https://taubench.com). Not opened yet; check it before quoting any ranking.
