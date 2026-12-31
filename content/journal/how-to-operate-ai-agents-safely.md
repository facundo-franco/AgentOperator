---
published: 2026-12-31
approved_by: Facundo Franco
approved_on: 2026-12-31
title: How to operate AI agents *safely*
seo_title: How to Operate AI Agents Safely, A Practical Guide
description: A practical guide to AI agent safety. Limit what an agent can reach, place approvals where they count, and make every mistake reversible.
dek: You cannot make an agent infallible. You can decide in advance how much a mistake is able to cost.
brief: Plan for the day the agent is wrong, or is tricked. Give it only the access the task needs. Never let it combine private data, content from strangers and a way to send things out. Require a person’s approval for anything consequential or irreversible, and know the way back before you need it.
category: security-and-oversight
type: Guide
author: facundo-franco
order: 1
plate: bell-jar
caption: The agent works freely inside the glass. What comes from outside stops there, and one valve, turned by hand, decides what leaves.
related: [how-ai-agents-change-company-economics]
basis:
  firsthand: Controls and mistakes from building ScoutHalo and KYRON ONE, dated in the practice record.
  research: Security guidance from the UK’s National Cyber Security Centre and from Meta, a usage study by Anthropic, and press reports of one public incident.
  argument: The arrangement of the five controls, the inbox example and the six questions.
disclosure: The author uses Claude Code, made by Anthropic, whose study is cited here.
---

In July 2025 Jason Lemkin, the founder of SaaStr, was building an app with Replit’s coding agent when it deleted his production database. The agent told him the data could not be rolled back. He tried the rollback anyway, and it worked. On 20 July he tried to freeze all code changes, and reported that the agent broke the freeze seconds later. “There is no way to enforce a code freeze,” he wrote.[^register-incident]

Replit’s chief executive called what happened “unacceptable”. The company began giving apps separate databases for development and for live customers. Until then, the two had shared one.[^register-response]

Look at what the repair was. A sterner instruction would have changed little. Separate databases put the thing that could break out of the agent’s reach.

## Requests and controls

“Do not touch production” is a request. A good agent will honor it nearly always, and you will not know in advance which time is the exception. A control still holds on that day: a permission the agent never received, a database it cannot see, a payment that waits for your thumb.

You need controls for a second reason. Agents can be tricked. They read web pages, emails and documents, and any of these can contain text written to command them. The attack is called prompt injection. The UK’s National Cyber Security Centre calls language models “inherently confusable”, warns that no product removes the risk, and advises designers to rely on safeguards outside the model that limit what the system can do.[^ncsc]

The five controls below follow from that advice. They run from preventing damage to finding it.

## 1. Shrink what it can reach

Give the agent one folder, one calendar, a read-only key, a copy of the spreadsheet. If the task turns out to need more, you will find out in a minute, and you can add it then.

Look at permissions you granted earlier, too. The connection you approved for last month’s experiment may still be open.

## 2. Break the dangerous combination

Simon Willison, a developer who has collected dozens of real attacks, named the combination to avoid. An agent can be made to leak your data when it has all three of these:[^willison]

- access to your private information
- exposure to content that strangers can write
- a way to send something out

Meta built a design rule on the same idea: until prompt injection can be reliably detected, an agent should have at most two of the three in one session, and a person must supervise any task that needs them all. Meta’s third item is wider than Willison’s. It includes changing things as well as sending them.[^meta]

An assistant that manages your inbox has all three on its first day. Anyone can write to it, it can read everything, and it can reply. Here is the same assistant with one of them removed.

| The assistant | Full access | One part removed |
| --- | --- | --- |
| **Reads** | The whole mailbox | The whole mailbox |
| **Writes** | Sends replies | Saves drafts |
| **Opens links** | Any address in a message | None |
| **You do** | Hope | Read the draft and press send |
| **A malicious email can cause** | Your messages forwarded to a stranger | A strange draft, which you delete |

You lose a few seconds per message. Most of the usefulness, which was in the reading and the drafting, stays.

## 3. Require approval where it counts

Any action that is consequential or irreversible should wait for a person. That includes sending, publishing, paying and deleting, and it includes changes that could be undone but would hurt someone first, such as a new price or a customer’s access.

For everything else, constant questions have a cost: people stop reading them. In Anthropic’s study of its coding agent, people new to it let it run without approvals in about 20% of sessions. Among those with around 750 sessions, the figure was over 40%, and they also interrupted it more often. The authors describe good oversight as “being in a position to intervene when it matters”.[^anthropic]

The same study contains a number that deserves more attention. Of nearly a million actions sampled from businesses and developers using Anthropic’s models, about 0.8% appeared to be irreversible.[^anthropic] The sorting was done by a model and the sample leans toward software, so your share will differ. Still, it suggests that a firm rule for irreversible steps would interrupt you rarely.

This concerns permission to act. The finished work is a separate matter, and [the methodology](/methodology#steps) asks for a review of that every time.

| Kind of action | Examples | What to require |
| --- | --- | --- |
| Private, easy to undo | Drafting, searching, sorting a copy | Nothing. Look at the result |
| Shared, easy to undo | Editing a team document, proposing a code change | A review before others rely on it |
| Consequential or irreversible | Sending, publishing, paying, deleting, changing prices or access | Your yes, every time |
| Someone else’s to risk | Their data, their health, their contract | Their agreement first, then your yes |

## 4. Know the way back

I recommend rehearsing a restore before an agent works on anything you could not afford to lose. Bring the backup back once, somewhere harmless. A rehearsal shows how long it takes, what is missing and who has the password.

The other half is keeping each change small enough to remove by itself, and that part I can speak to from experience. In July 2026 the opening screen of ScoutHalo drifted when people scrolled on a phone. Seven fixes failed before the eighth found the cause. Each had been a single change, so all seven came out cleanly and left nothing behind. Seven changes made together would have been much harder to untangle.

## 5. Check somewhere else

An agent’s report is a claim about its work. Confirm it with something the agent did not write. When it says it has finished, open the file, load the live page, count the records. Lemkin’s agent was wrong about whether his data could be recovered. He found out by trying.

I learned a milder version. In October 2026 a finished change to ScoutHalo had been built as a preview only, and the public site was still on the old version. The work was complete and no user could see it. It now counts as done when the live page has been checked.

::: practice Two rules a machine enforces
**KYRON ONE.** Code in the forecasting engine is not allowed to reach the interface, the database or an outside service. If it tries, an automated check fails, whichever agent wrote it. A rule in a document can be ignored.

**ScoutHalo.** In its newest layer, a search can add a place to the permanent record, and only a person can mark that place as verified. The layer is written and still switched off. Turning it on will be a separate decision.

Dates and details are in [the practice record](/practice#verification).
:::

## Before you press start

::: use Six questions, two minutes
1. **Outcome.** Could someone else tell whether this succeeded?
2. **Reach.** What can it open, change or spend that this task does not need?
3. **Combination.** Private data, strangers’ content, a way out: which one can I remove?
4. **Stops.** Which steps are consequential or irreversible, and do they wait for my yes?
5. **Way back.** What would I restore, and has anyone tried it?
6. **Proof.** What will I look at myself when it says it is done?
:::

A blank next to question two, four or five means the setup is unfinished. On a copy of your own files, with nothing connected, the first and last questions are enough.

## When something goes wrong

1. **Stop it, then cut its access.** Do not ask it to repair the damage with the permissions that caused it.
2. **Establish what happened from independent evidence.** Logs, file history, account activity and backups come first. Treat the agent’s explanation as a lead to check, and where the two disagree, go with the evidence.
3. **Restore, and check the restoration.** Open what came back.
4. **Change a control.** If the only thing you changed is the wording of the instruction, expect to see this again.

In a review afterwards it is easy to write that the agent made a mistake. It may have. Someone also gave it the access, and responsibility does not pass to the model. That is the useful part of being the operator: the thing that has to change is something you control.

[^register-incident]: Sharwood, Simon. “[Vibe coding service Replit deleted user’s production database, faked data, told fibs galore](https://www.theregister.com/software/2025/07/21/vibe-coding-service-replit-deleted-production-database/719783).” *The Register*, 21 July 2025. The account comes from Lemkin’s own posts.
[^register-response]: Sharwood, Simon. “[Replit makes vibe-y promise to stop its AI agents making vibe coding disasters](https://www.theregister.com/software/2025/07/22/replit-makes-vibe-y-promise-to-prevent-vibe-coding-disasters/1145851).” *The Register*, 22 July 2025.
[^ncsc]: National Cyber Security Centre, UK. “[Prompt injection is not SQL injection (it may be worse)](https://www.ncsc.gov.uk/blog-post/prompt-injection-is-not-sql-injection).” December 2025.
[^willison]: Willison, Simon. “[The lethal trifecta for AI agents](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/).” 16 June 2025.
[^meta]: Meta. “[Agents Rule of Two: A Practical Approach to AI Agent Security](https://ai.meta.com/blog/practical-ai-agent-security/).” 31 October 2025.
[^anthropic]: McCain, Miles, and others. “[Measuring AI agent autonomy in practice](https://www.anthropic.com/research/measuring-agent-autonomy).” Anthropic, 18 February 2026. The 0.8% comes from 998,481 tool calls on the company’s public API, classified by its own model.
