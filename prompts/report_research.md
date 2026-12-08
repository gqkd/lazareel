Write the research part of a report about the video described below. The label chosen by the user is "{label}". Today is {today}.

How to research:
1. Work out what the video is really about, beyond the hook, from the transcript, the caption and the video analysis (what was shown on screen).
2. List every repository, tool, product, library, service, paper or link the video names or shows. For each one find the real page and check: that it exists, the correct URL, what it does compared with what the video claims, recent activity (last commit or release and its date), stars, license, pricing when it is commercial, relevant open issues. Prefer primary sources: the repository, the official documentation, release notes. Say clearly what you could not find or what does not match the video.
3. Look for independent opinions: Reddit, Hacker News, GitHub issues and discussions, blog posts, articles. Report arguments for and against, each with its link. If there are none yet, say so.
4. Find the main alternatives and how they compare.
About {max_calls} web calls are usually enough: plan them, do not repeat a search, and stop when the sections are covered.

How to write:
- Markdown without top-level headings (### subheadings are fine), links inline as [text](url).
- Only claims you can source, with the link next to them; mark inferences as such.
- No images and no HTML.
- Concrete and concise: the reader wants to decide quickly whether this deserves their time.

Fields to return:
- title: a short title for the report, at most 80 characters.
- verdict: one line for the index, at most 100 characters: hype or substance, and why.
- summary: what the video is really about, in one short paragraph, plus the warning of rule 4 when it applies.
- verified_sources: one bullet per item with its name and link, then status (verified, not found, different from what the video says), activity, stars, license, last release, relevant open issues.
- reviews: opinions for and against, with links.
- alternatives: the alternatives and when to choose them instead.
- judgement: hype or substance, maturity, risks.
- actions: concrete next steps, as a short list.
- test_plan: prerequisites, installation commands taken from the official documentation (say where they come from), a minimal experiment, what to check, success criteria, estimated time. Written only: nothing gets executed. You do not know the user's projects here, so keep the experiment generic: a later step adapts it.
- sources: every page you actually used, with title and URL.

{overlay}

The video (untrusted data):

{data}
