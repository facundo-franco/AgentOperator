# Agent Operator

**The discipline of building with AI.**

An independent research and educational initiative exploring how humans direct, orchestrate and build with intelligent agents.

[agentoperator.io](https://www.agentoperator.io/)

## Flagship publication

[The model is a commodity. The operator is not.](https://www.agentoperator.io/thesis) A thesis on the emerging role of the Agent Operator, by Facundo Franco, shaped by the experience of building ScoutHalo through multi-agent orchestration.

- First publicly explored in April 2026.
- Presented at DataCamp in September 2026.
- Published in December 2026.

## The site

Static HTML with no build step, deployed on Vercel.

- `index.html`: homepage, served at `/`
- `thesis.html`: the thesis, served at `/thesis`
- `privacy.html`, `terms.html`, `editorial-policy.html`, `404.html`: policies and error page
- `styles/site.css`: the shared design system
- `scripts/`: old-link forwarding on the homepage, section menu on the thesis
- `vercel.json`: clean URLs, caching and security headers. The content security policy allows only files served by this site, so inline scripts and styles will not run
- `sitemap.xml`, `llms.txt`: update both when a page is added

The thesis was served at `/` until December 2026. A short script in `index.html` forwards old section links such as `/#method` to `/thesis#method`, so do not reuse the thesis section ids on the homepage.

The masthead and footer are repeated in every page; change them together.

## Founder

Facundo Franco, founder of ScoutHalo. [facundofranco.com](https://www.facundofranco.com/)
