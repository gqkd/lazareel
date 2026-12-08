# My context

Copy this file to `context.md` (gitignored) and describe your own projects. Only the second step of each report reads it: that step has no tools and no network access, and adapts the research to your projects ("Fit with my projects" and the minimal experiment in the test plan). The research step never sees this file.

Keep it short and factual: one card per project is enough. Leave out secrets, customer names and anything you would not want quoted in a report.

## Projects

### invoice-parser (example)
- What: internal service that extracts fields from PDF invoices for the accounting team.
- Stack: Python 3.12, FastAPI, PostgreSQL, one Linux VM.
- Constraints: data must stay in the EU; only permissive open source licenses (MIT, Apache 2.0, BSD).
- Open problems: poor OCR on scanned invoices, batch jobs that take hours.

### personal-blog (example)
- What: static site with notes on what I learn.
- Stack: Astro, Markdown, deployed on a free static hosting plan.
- Open problems: no search, publishing takes too many manual steps.

## About me
- Role and skills: backend developer, comfortable with Python and SQL, beginner with frontend.
- Interests: AI agents for coding, automation of repetitive work, self-hosting.
- Time for an experiment: about two hours on a weekday evening.
- Hardware: laptop with Linux (WSL), 16 GB RAM, no GPU.
