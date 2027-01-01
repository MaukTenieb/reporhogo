# BrowRhogo

By Mauk Tenieb & Korhogo. BrowRhogo, aka KorhoNet, HivOnet, NetRhogo and FaunaNet, reads, searches, crawls, watches and operates web pages. GitHub Actions runs it on demand in this public repository, with Chrome, free of charge.

Online: https://mauktenieb.github.io/browrhogo/

## Orders

One order per line. All the orders of a file run at the same time.

| order | result |
|---|---|
| `https://example.org` or `read https://…` | title, text as Markdown, links, metadata, JSON-LD; PDF and feeds too |
| `some words` | web and news search |
| `search[web,news,code,science,music,social] some words` | search in the chosen fields |
| `crawl https://example.org 30 blog` | up to 30 pages of the site whose address matches `blog`; robots.txt and sitemap apply |
| `records https://example.org/list` | tables and repeated blocks as rows, in CSV and JSON |
| `watch https://example.org` | the lines that differ from the previous reading |
| `shot https://example.org` | a picture of the whole page |
| `phone https://example.org` | the same picture on a 390 × 844 touch screen |
| `osint https://closed.site/page` | searches GitHub, GitLab, Codeberg, npm, Stack Overflow, Hacker News and the web for another entrance to the same content, tries each address and keeps the one that works |
| `osint a task in plain words` | the tools and methods that forges and forums propose for it |
| `study a subject \| question, question` | asks every engine, reads up to 60 pages, keeps those that name the subject: passages per question, sources with their quotes, one file per page, a CSV |
| `presence A Name \| own-site.org, other.org \| angle, angle` | the ranks of the name per engine, its records in Wikidata, MusicBrainz, Wikipedia, Internet Archive and OpenAlex, its accounts, what third parties say |
| `seo https://example.org 25` | robots.txt, sitemap, llms.txt, admitted robots, then the faults of each page: title, description, h1, canonical, JSON-LD, picture, alt |
| `pick https://example.org \| h2, .price` | the parts that a CSS selector names, one row each, a CSV |
| `js https://example.org \| document.title` | the value of a script that Chrome runs in the page |
| `pdf https://example.org` | the page as an A4 PDF |
| `assets https://example.org` | the files the page calls: kind, status, size, address |
| `do a whole job in one sentence, French or English` | the job done: a list, a comparison, a fact, a file, a way to do something, a study, an audit, a presence; then what is missing and the steps |
| `ask a question with a proper name` | changes words, engines and sources for up to four rounds, until two independent sites agree; the dossier stays and the next call resumes it |
| `goal https://example.org \| the release date of the album X` | walks the site to the page of X, reads the value beside its label, then replays the learned path |
| `table 8 \| subject \| field, field` | searches, reads up to 8 pages and fills one row per page, with its source |
| `look https://example.org` | the buttons, links and fields of a page |
| `open https://example.org` | a recipe: the lines that follow, up to an empty line, operate the page |

## For an AI

[AGENTS.md](../AGENTS.md) tells an AI when to call BrowRhogo and how. One command sends the orders, waits and prints the result:

```
browrhogo/ask.sh "do Dresse la situation SEO/GEO de Mauk Tenieb"
```

`do` with a name and SEO, GEO, référencement, visibilité or présence Internet gives the whole situation: what to do by weight, sixteen platforms, ranks per engine, records in the bases, third parties, audit of the own sites.

## Lessons

A shut page often has an open twin: the same artist, film, book or company in another catalogue. BrowRhogo asks Wikidata which catalogue the site is, opens the other addresses of the same entry, keeps those that share names, dates and titles with the last public copy, and starts with them next time. After each run it writes [LESSONS.md](https://github.com/MaukTenieb/reporhogo/blob/brow/LESSONS.md): blockages, ways that work, failures, orders. `teach site | what works` adds the finding of a session.

## One agreement

BrowRhogo asks its owner for a single agreement, before the first job: [MANDATE.md](MANDATE.md). With it, BrowRhogo installs and runs the free programs of the forges in throwaway containers, and keeps those that work. Until then these programs stay off, and the rest works.

## Recipes

BrowRhogo finds an element by the words a person sees: name, label, placeholder, text. `#2` after the words takes the second match; `css=…` takes a CSS selector.

```
open https://quotes.toscrape.com/js/
next Next x20
shot
```

| step | action |
|---|---|
| `click Words` · `hover Words` · `drag A = B` | mouse |
| `fill Label = value` · `press Enter` | keyboard |
| `select Label = option` · `check Label` · `uncheck Label` | form |
| `scroll` · `scroll 3` | to the end, or three screens |
| `more Load more x10` | clicks until the button disappears |
| `next Next x10` | turns the pages and collects the rows of each |
| `go /path` · `back` · `wait Words` · `wait 2` | movement |
| `expect Words` | stops when the words are absent |
| `dialogs accept` | accepts the dialogs that follow; BrowRhogo dismisses them by default |
| `text` · `text css` · `records` · `shot` · `shot full` | collection |

## Three ways to send orders

- The page: write the orders, then the arrow opens a prefilled issue. The answer arrives as a comment and BrowRhogo closes the issue.
- The Actions tab: BrowRhogo, Run workflow.
- Your own Windows computer, for the sites that ask for a human: save [brow.cmd](https://raw.githubusercontent.com/MaukTenieb/reporhogo/main/browrhogo/brow.cmd) and double-click it. It opens Brave, Chrome or Edge in a visible window with a profile of its own. At a human check or a sign-in, BrowRhogo waits up to five minutes for you, then goes on; the profile keeps your sessions. Orders, results and sessions stay on the computer.
- A computer: `pip install -r requirements.txt && python3 brow.py orders.txt --out out`. Chrome needs to be present.

BrowRhogo runs the orders of the repository owner only. A fork gives its own owner the same rights. The results go to the branch `brow`, folder `runs/`; the forty latest stay. Orders and results are public.

## How it works

1. A plain request, sixty-four at once, four per site. Ten pages advance side by side.
2. The data that a page carries for its own script (`state.py`): YouTube, Next.js, Nuxt, Apollo and lists hidden in an attribute give their text in under a second, browser asleep. Obscura, then Chrome, draw the others.
3. The official public interface of the service, asked at the same time: YouTube, Vimeo, Spotify, SoundCloud, TikTok, X, Flickr, Bluesky, Mastodon, Hacker News, GitHub, Stack Overflow, Internet Archive, MusicBrainz, Discogs, Deezer, Apple, Wikidata, Crossref, npm, PyPI, Steam, ORCID, Medium, Substack.
4. The nearest Wayback Machine copy, with its date, for an address that answers dead.

   When the site itself has lost the page (domain on sale, « not found », address sent elsewhere), BrowRhogo takes one copy a year and gives the most recent that still holds it.

5. The copy that the public search indexes Parallel and Exa hold, for a page that closes its door. BrowRhogo remembers each site: the way that works, the door that closes.

6. The hunt: when a page stays closed, BrowRhogo runs `osint` by itself, once a week per site, and remembers the entrance it finds. Trials read only.

7. When a page stays shut: its archived copy, the Wikidata record of its identifier, the pages of the same site that open engines hold, then the same subject on open pages. The result names which of these it gives, with the address and the date of the copy.

The page, the official interface, Chrome and the public copies start side by side. The first full answer leaves the others three seconds, then stops them.

`holders.py` names who else publishes the same data: Discord invitations, Google News and Trends by feed, Scholar through OpenAlex, Semantic Scholar, Google Books, HAL, OpenStreetMap, Shazam through Apple, IMDb's own suggestions, Spotify's player. For a scientific article it reads the DOI and gives the whole text of an open version, from OpenAlex and Europe PMC, or says that zero open version exists. For Google, DuckDuckGo and other engines that receive people only, it puts the same question to the open engines and names the engine of each rank.

`kits.py` runs yt-dlp and gallery-dl in a container thrown away after use: zero secret, zero folder of the machine, 384 MB, one processor, 45 seconds, fixed versions. Subtitles come with the videos.

`facts.py` asks Wikidata for comparisons, the works of a person and plain facts, then looks for the same value in the Wikipedia article. Both addresses stand beside the value.

A search for a way in resumes where it stopped: `hunts.json`, on the branch `brow`, holds the addresses already tried and the round of words reached, from « api, scraper » to the Chinese, Russian, Japanese, Spanish and Korean words for it.

`ask`, `goal` and `table` use an open model, Qwen3-4B, that llama.cpp runs on the GitHub machine itself. An answer counts when the page holds it word for word, and `ask` gives the quote and the address. A learned path replays in seconds, model asleep. Clicks that spend, send or erase stay with a person.

Search asks up to twenty-one public sources at once and merges their rankings. The web field uses Parallel, Exa, Mwmbl, Bing, Marginalia and Wikipedia, through the access each opens to anonymous visitors.

## Limits

- BrowRhogo gives its own name to every site. It stops at a human check, a sign-in, a payment or a refusal, and the result names the closed door.
- It leaves passwords, codes and card numbers to a person.
- `presence` measures the engines that answer anonymous visitors. Google ranks, traffic figures and the answers of ChatGPT or Gemini stay outside its reach.
- A run takes about fifteen seconds to start, and the open model needs one to five minutes per question. Several questions go faster as several runs.
- GitHub reserves Actions for work tied to the repository and forbids their use as a public server; BrowRhogo runs on demand, for its owner.

## Server for an assistant

`python brow.py --mcp` serves six tools (read, search, study, presence, seo, orders) to Claude, Cursor or any MCP client, over standard input and output:

```json
{"mcpServers": {"browrhogo": {"command": "python", "args": ["/path/to/browrhogo/brow.py", "--mcp"]}}}
```

## One order for a whole job

`do` takes a sentence: « Donne le catalogue complet du label WordSound avec artiste, titre et année ». BrowRhogo reads the kind of job, the names, the fields and the site out of the sentence; an open model helps when the sentence leaves them vague. It asks the engines and the specialised bases, reads the pages side by side, keeps the lists whose heading and rows answer, joins them, then opens the page of each item for the empty fields. A means that fails gives way to another: copies for a shut site, the forges and the forums for a method, a study for the rest. Each value comes from a page that the result names. The last line says what is missing. A job has eight minutes at most.

On 1 January 2027, over ten jobs of the last series, all ten give a result and nine answer the sentence, in 28 to 137 seconds. The tenth lists films that Andrei Tarkovsky leaves unmade; a correction follows.

## Ways learned in the forges

When a site gives a copy or a record in place of its page, the answer leaves at once. BrowRhogo then asks the forges of [Reporhogo](https://mauktenieb.github.io/reporhogo/) how others read that site: GitHub, GitLab, Codeberg, Gitee, Framagit, Launchpad, Radicle, Software Heritage and ten more, with open engines for the forges that receive people only. It reads the manuals and the sources of the projects, draws the addresses they call, tries each one and checks that the answer speaks of the target. It runs none of these projects. Addresses that bear a key, sign in, write, or pass through a disguise stay out. A way that works enters `sites.json` on the branch `brow`, with its source and its date; the next reading takes it first. `learned.json` gives the log of the last search.

On 1 January 2027, over sixteen shut sites, the search finds two ways by itself: the open data of the Metropolitan Museum, and a board game database that completes BoardGameGeek. The projects it reads for the others ask for a key, an account or a disguise.

## Engines

One plain page takes about 35 MB of memory, an article about 65 MB; Chrome, close to 350 MB, starts for the pages that need it. Plain HTTP comes first, then [Obscura](https://github.com/h4ckf0r0day/obscura) 0.3.0 (Apache-2.0, standard build, disguise left aside) for pages that scripts draw, then Chrome. In front of a human check, Chrome waits eight seconds and touches nothing; public copies load meanwhile. Set `BROW_OBSCURA` to the path of the binary to use it on your own computer.

## Measure of 1 January 2027, midday

Two hundred pages (`versus/bench200.tsv`) cover human checks, refusals, limits, scripts, pictures, sign-ins, paid articles, lost pages, formats, Google, culture, shops and institutions. `versus/bench.py` applies one rule to all: the expected words stand in the text, outside the addresses. A neighbouring page, or the same subject elsewhere, counts as a failure.

| 200 pages | pass A, 12:17 | pass B, 12:36 | pass C, 12:56 | TinyFish Fetch | Obscura 0.3.0, A / B / C |
|---|---|---|---|---|---|
| exact content | 192 | 193 | 194 | 147 | 89 / 89 / 90 |
| median time | 4.1 s | 4.1 s | 4.2 s | 4.7 s | 5.1 / 4.6 / 4.3 s |
| cost | zero | zero | zero | zero on this account, rate-limited | zero |

Of the 194 answers of pass C, 94 come from the page itself, 80 from a public copy, 13 from a record of the official interface or of another base, 7 from open sources of the day joined to the copy. TinyFish reads its 147 on the live pages. BrowRhogo counts the time of each page from its turn, ten pages at once; a run adds fifteen to twenty seconds of start. TinyFish has one pass, its time covers the pages it answers.

Fifty other pages (`versus/fresh50.tsv`), written before their first reading and left as they are, check that the engine answers beyond its own list: BrowRhogo 48, TinyFish 40, Obscura 19; medians 4.2 s, 4.9 s and 5.4 s.

Memory, peak of one process: the first page of the web, BrowRhogo 36 MB, Obscura 36 to 39 MB; a Wikipedia article, BrowRhogo 66 MB, Obscura 166 MB; example.com, whose text a script draws, BrowRhogo 51 MB, with Obscura beside it.

Thirty whole jobs (`versus/jobs30.tsv`): 28, 27 and 28 in passes A, B and C. Corrections follow, and five more passes give 28, 29, 29, 28 and 30, the last in 46 seconds at the median. The rule looks for a few key facts in each answer; a person still judges the whole.

The first pass of the morning gives 161 pages, before the corrections. Seventeen addresses or expectations of the list were wrong and received a correction after that pass, for the three tools alike.

Eight pages resist in at least one pass: a Google and a DuckDuckGo results page, an AllMusic album, a Gallica book, a lost MySpace profile, a Discogs label, a Semantic Scholar record and an IEEE article. The version of 13:40 gives 193 pages. Still to come: Search Console, reading of text in pictures, Common Crawl, a dated record of three ways for each site of the brief. To replay: Actions tab, Bench, Run workflow; the results go to the branch `bench`.

## Free keys, as an option

BrowRhogo works without a key. Two free keys widen it, in https://github.com/MaukTenieb/reporhogo/settings/secrets/actions/new:

| secret | what it opens | where the owner gets it |
|---|---|---|
| `REDDIT_ID`, `REDDIT_SECRET` | the official interface of Reddit | https://www.reddit.com/prefs/apps |
| `DISCOGS_TOKEN` | the official interface of Discogs | https://www.discogs.com/settings/developers |

## Measure of the night of 1 January 2027

BrowRhogo, Obscura 0.3.0 and TinyFish Fetch read the same addresses the same night. One rule applies to all: the expected passage is in the text (`versus/score.py`). BrowRhogo's engines get corrections between the lists; each list is new to it.

| List | BrowRhogo | TinyFish | Obscura | TinyFish or Obscura |
|---|---|---|---|---|
| `pages2.tsv`, 40 pages | 37 | 34 | 22 | 37 |
| `pages3.tsv`, 39 pages | 39 | 33 | 26 | 37 |
| `pages3.tsv`, median time | 1.9 s | 3.6 s | 5.4 s | |

Of its 39 answers on the last list, BrowRhogo takes 27 from the page itself and 12 from a public copy, with the date of each archived copy. TinyFish takes its 33 from the pages themselves.

## Measure of 31 December 2026

BrowRhogo reads fifty addresses, most of them behind a human check or a sign-in, on one GitHub machine, in 186 seconds. Forty-eight give an answer: 6 pages read directly, 24 public copies, 7 records, 11 answers from neighbouring pages of the same site. Two give nothing: a Quora question and a Substack address without owner.

## Measure of 30 December 2026

Forty addresses, read by BrowRhogo and by the TinyFish Fetch API on the same morning. A page counts as read from 250 characters of its own text.

| | BrowRhogo | TinyFish Fetch |
|---|---|---|
| pages read | 26 | 30 |
| median time per page, on the 21 that both read | 1.1 s | 2.9 s |
| slowest page | 19.5 s | 32.8 s |
| start of a run | about 15 s | immediate |

BrowRhogo alone reads Bandcamp, YouTube, Spotify, Bluesky and LinkedIn in this list. TinyFish alone reads Substack, Reddit, Discogs, Leboncoin, Instagram, TikTok, the New York Times, Booking and SNCF Connect. The forty addresses include one dead link.

Tests: `python3 -m unittest test_brow`, offline, with a local site and Chrome.
