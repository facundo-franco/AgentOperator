---
published: 2026-12-31
approved_by: Facundo Franco
approved_on: 2026-12-31
title: How AI agents change the *economics* of building a company
seo_title: How AI Agents Change the Economics of Building Companies
description: AI agents make building cheaper, but two large studies find that far less reaches users. Where the cost goes, and how founders can find it.
dek: Building got cheaper. Being wrong did not. The difference shows up as work waiting to be checked.
brief: Two large studies from 2026 find that AI agents greatly increase the code people write and only modestly increase what gets finished. The work piles up in front of whoever has to check it. A founder can build far more alone than before, and should run the company around the resource that has not grown, which is careful attention.
category: business-and-automation
type: Perspective
author: facundo-franco
order: 2
plate: hourglass
caption: Above, work waits in quantity. The neck of the glass is as narrow as it was, and only what has passed through it counts.
related: [how-to-operate-ai-agents-safely]
basis:
  firsthand: Running daily operations for an online seller in Montevideo, and building two products alone with agents. The figures are self-reported.
  research: Two working papers from 2026, one on open-source developers and one on software teams inside companies.
  argument: The capacity calculation, and what a founder should do about it.
disclosure: The author is founder and CEO of ScoutHalo, Inc., which is used as an example.
---

For about a year and a half I ran daily operations for an online seller in Montevideo. We shipped 30 to 50 orders on a normal day. When I started, finding a single product in the warehouse could take up to an hour. The bottleneck was physical. I helped reorganize the warehouse, and later the day’s orders were usually ready by around eleven in the morning.

AI agents have given young companies a very fast sales desk and left the warehouse as it was.

I have seen the fast part up close. In about five months of 2026 I built [ScoutHalo](https://www.scouthalo.com/), the AI-powered discovery platform for real-world places. It has more than 275,000 lines of code, and I built it by directing up to five coding agents at once and occasionally seven. One person can now take on work that used to need a team. This article is about what that does to the rest of the company.

## Where the gains go

Economists Mert Demirer, Leon Musolff and Liyuan Yang followed more than 500,000 developers on GitHub as three generations of AI tools arrived. By the third, autonomous agents, developers were saving 240% more individual changes to their code. The number of projects they worked on rose by 80%. The number of releases, the versions actually handed to users, rose by 30%. In four software marketplaces, new apps increased sharply and total usage did not increase.[^nber]

That study covers open-source work. Fiona Chen and James Stratton of Harvard looked inside companies, using activity records from 655 firms. A year after adopting coding agents, teams were submitting 36% more pieces of code for review. They were finishing about 14% more of the tasks on their lists, a result the authors describe as borderline.[^chen]

So where did the rest go? Into a queue. The time from submitting code to having it accepted grew by 56%. Work waited longer for a reviewer, and then took longer to review.[^chen]

There is simple arithmetic underneath. Chen and Stratton estimate that engineers spend 30 to 40% of their time writing code.[^chen] Suppose agents made that part instant and changed nothing else. The whole job would still take 60 to 70% as long as before.

In May I put it this way: “AI lowers the cost of creation. It doesn’t lower the cost of being wrong.”[^may] The studies show what that second cost looks like from inside a company. It looks like somebody reading.

## Your review capacity is a number

Founders track how much money they have left. The hours they have for checking work can run out first, and you can estimate them in a minute.

Say you have eight hours a week for careful review, once customers, email and everything else have taken their share. A proper look at one finished piece of work takes thirty minutes. Your capacity is sixteen pieces a week.

Now let your agents finish twenty-five. Nine are left over in the first week. After four weeks there are thirty-six, more than two weeks of review, and the options are poor: approve without reading, or let the queue age while the product changes around it.

Adding an agent makes this worse. Three things make it better:

- **Make each check shorter.** Ask for one change at a time, with the evidence attached: what changed, what was measured, what is still uncertain.
- **Let machines check what must never break.** Tests can do that. Keep your own hours for whether the result is good.
- **Start less.** Do not start another agent when nobody has time to review what comes back.

AI reviewers help too, and people still do most of the reviewing. In the Harvard data 79% of firms had used AI tools in code review by July 2026, while about 11% of submissions received even one comment from them.[^chen]

::: practice Two products, one reviewer
In December 2026 I started a second product, KYRON ONE. Its core was built in about two days, 22 and 23 December. On those same two days, ScoutHalo’s repository recorded no new work at all.

More agents would not have changed that. Both products wait on the same reviewer. [The practice record](/practice#parallel) has the detail.
:::

## Four rules for a company built this way

**Take the first version to customers.** A product that works is not the same as a product people need, and agents only shorten the way to the first. My first AI product, a sales assistant called Sella, went to potential customers as a working demonstration. Its backend had taken three days to build.

**Decide what to leave out.** When a feature took a team a month, its cost did the refusing for you. That is now a job for a person. Before an agent starts, someone who missed the conversation should be able to tell what success would look like. If they cannot, the feature is not ready to be built.

**Look for people who can own something.** In April I wrote that the most valuable hires would be “people who understand both the business function AND the tooling”.[^april] The studies suggest why. Someone who can take a whole area, and decide in it, opens a second way through. Someone who only adds output joins the queue behind you.

**Count what arrived.** In a warehouse nobody is paid for activity. Orders shipped, customers answered, reputation kept: those are the numbers. Lines of code, including my 275,000, show how much was built and nothing about how well.

::: use Find your narrow place this week
1. List the last ten things your agents finished.
2. Beside each, write three dates: when it was finished, when someone checked it, when a customer could use it.
3. Find the longest gap. That is where work is waiting.
4. For two weeks, put any new effort there, and start nothing that would lengthen the queue.
5. Make the list again and compare.
:::

## What could change this

The argument depends on review staying slow, and it may not. Chen and Stratton modeled both futures to 2031. If the productivity of review stays where it is, output grows by about 58%, then levels off. If review speeds up as fast as coding, output grows by about 341%, and employment falls far more steeply too.[^chen] These are simulations. The distance between them shows how much depends on whether checking can be automated as well as making.

Part of it already can: whether a payment reconciles, whether a page loads, whether a total is right. What is worth building, and whether it is good enough to ship, are different questions. My view is that those stay with a person. If so, the capacity to make decisions well could become the next bottleneck in some companies, after review. It will not be the same everywhere: a company may be held back by demand, money or regulation long before that. The three dates above are a way to find out which limit is yours.

[^nber]: Demirer, Mert, Leon Musolff and Liyuan Yang. “[Writing Code vs. Shipping Code: Productivity Effects Across Generations of AI Coding Tools](https://www.nber.org/papers/w35275).” NBER Working Paper 35275, version of September 2026. The percentages are cumulative across the three generations of tools.
[^chen]: Chen, Fiona, and James Stratton. “[Artificial Intelligence in the Firm: Bottlenecks in Software Production](https://fion.ac/jellyfish.pdf).” Working paper, Harvard University, version of 16 December 2026. Data from the analytics company Jellyfish. The effects of agents are additional to those of earlier AI assistants.
[^may]: Franco, Facundo. Post on LinkedIn, 28 May 2026. Dated and linked in [the thesis](/thesis#origin-2026-05-28-judgment).
[^april]: Franco, Facundo. Post on X, 21 April 2026. Dated and linked in [the thesis](/thesis#origin-2026-04-21).
