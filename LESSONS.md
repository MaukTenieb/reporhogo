# Lessons of BrowRhogo, 2027-01-01

BrowRhogo writes this page after each run. A session reads it before a job, then sends the order; BrowRhogo replays what works and searches on for the rest.

```
browrhogo/ask.sh "do <the whole job>"            # the way learned for each site applies by itself
browrhogo/ask.sh "osint https://closed.site/page"  # another round of search for one site
browrhogo/ask.sh "teach closed.site | what works"  # a session hands on what it found
browrhogo/ask.sh --lessons closed.site             # this page, for one site
```

## What gives an answer, by blockage

| blockage | answers |
|---|---|
| human check | 61 × copy of an open index, 48 × nothing yet, 6 × official access, 2 × same subject on other pages, 1 × record in Wikidata, 1 × drawn page |
| refused (403) | 10 × copy of an open index, 4 × nothing yet, 1 × official access, 1 × plain request, 1 × free program of a forge, 1 × same subject on other pages |
| too many requests (429) | 4 × nothing yet, 3 × copy of an open index |
| unavailable (503) | 1 × nothing yet |

## Sites with a live way: 12

### boardgamegeek.com

Blockage: human check. Last seen 2027-01-01.
- works: address `https://api.theboardgamedb.com/v1/search?q={1}` (from https://theboardgamedb.com/blog/boardgamegeek-api-alternatives)
- works: last answer: public index, Exa

### genius.com

Blockage: human check. Last seen 2027-01-01.
- works: live source: MusicBrainz, ListenBrainz, Deezer (2027-01-01)
- works: last answer: record of the same identifier, Wikidata Q304675

### rateyourmusic.com

Blockage: human check. Last seen 2027-01-01.
- works: live twins: open.spotify.com, musicbrainz.org, deezer.com, songkick.com, musik-sammler.de
- works: last answer: public index, Exa
- failed: twins without the content: bbc.co.uk, viaf.org, d-nb.info, catalogue.bnf.fr, myspace.com

### vimeo.com

Blockage: human check. Last seen 2027-01-01.
- works: live source: Vimeo, official player and oEmbed (2027-01-01)

### www.allmusic.com

Blockage: human check. Last seen 2027-01-01.
- works: live twins: musicbrainz.org, musik-sammler.de, idref.fr
- works: last answer: public index, Exa
- failed: twins without the content: bbc.co.uk, open.spotify.com, viaf.org, d-nb.info, catalogue.bnf.fr, deezer.com, myspace.com, songkick.com

### www.britannica.com

Blockage: human check. Last seen 2026-12-30.
- works: live twins: larousse.fr, facebook.com, universalis.fr, openstreetmap.org, lefigaro.fr
- failed: twins without the content: viaf.org, data.gouv.fr, songkick.com, tiktok.com

### www.goodreads.com

Blockage: refused (403). Last seen 2027-01-01.
- works: live twins: universalis.fr, allocine.fr, spiegel.de, openlibrary.org, x.com
- works: last answer: http
- failed: twins without the content: viaf.org, sf-encyclopedia.com, bbc.co.uk, allmovie.com, catalogue.bnf.fr, idref.fr, nobelprize.org, babelio.com

### www.imdb.com

Blockage: refused (403). Last seen 2027-01-01.
- works: address `https://v3.sg.media-imdb.com/suggestion/x/{0}.json` (from https://cors.dev/guides/free-movie-api)
- works: live twins: rottentomatoes.com, allocine.fr, idref.fr, allmovie.com
- works: last answer: public index, Exa
- failed: twins without the content: sf-encyclopedia.com, bbc.co.uk, open.spotify.com, x.com, facebook.com, viaf.org, youtube.com, catalogue.bnf.fr

### www.instagram.com

Blockage: too many requests (429). Last seen 2027-01-01.
- works: live source: Threads, same account (2027-01-01)

### www.last.fm

Blockage: human check. Last seen 2027-01-01.
- works: live source: MusicBrainz, ListenBrainz (2027-01-01)
- works: 2027-01-01, taught by a session: The free API key ended on 1 December 2026: a key requires a Last.fm Pro subscription. ListenBrainz gives listens and listeners without a key, with the MusicBrainz identifier of the artist.
- works: last answer: obscura

### www.metmuseum.org

Blockage: human check. Last seen 2027-01-01.
- works: address `https://collectionapi.metmuseum.org/public/collection/v1/objects/{0}` (from https://freeapihub.com/apis/met-museum-api)
- works: last answer: public API

### www.themoviedb.org

Blockage: human check. Last seen 2027-01-01.
- works: live twins: rottentomatoes.com, allocine.fr, allmovie.com, youtube.com
- works: last answer: public index, Exa
- failed: twins without the content: sf-encyclopedia.com, bbc.co.uk, open.spotify.com, x.com, facebook.com, viaf.org


## Sites still without a live way: copies and records answer, the search goes on: 133

### academic.oup.com

Blockage: human check. Last seen 2026-12-30.

### allmedianetwork.helprace.com

Blockage: human check. Last seen 2026-12-31.

### api.pullpush.io

Blockage: human check. Last seen 2026-12-30.

### apnews.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### app.postbox.so

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### apple.stackexchange.com

Blockage: human check. Last seen 2026-12-30.

### archive.is

Blockage: human check. Last seen 2026-12-30.
- works: last answer: public index, neighbouring pages

### audio.com

Blockage: human check. Last seen 2026-12-30.
- works: last answer: public index, Exa

### bytetools.bytevancer.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### careers.quora.com

Blockage: human check. Last seen 2026-12-31.

### catalog.afi.com

Blockage: human check. Last seen 2026-12-31.

### chrome-stats.com

Blockage: human check. Last seen 2027-01-01.

### commonslibrary.parliament.uk

Blockage: human check. Last seen 2026-12-30.

### concordbookshop.com

Blockage: human check. Last seen 2026-12-30.

### creditonline.hu

Blockage: human check. Last seen 2026-12-31.

### deepwiki.com

Blockage: too many requests (429). Last seen 2026-12-31.

### djolive.substack.com

Blockage: human check. Last seen 2027-01-01.

### docs.genius.com

Blockage: human check. Last seen 2026-12-31.
- failed: addresses tried: 11 × answers beside the target, 1 × HTTP 405

### electronicmusic.fandom.com

Blockage: human check. Last seen 2026-12-30.

### embed.letterboxd.com

Blockage: human check. Last seen 2026-12-31.

### english.elpais.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### es.quora.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Parallel

### exa.ai

Blockage: too many requests (429). Last seen 2027-01-01.

### faroutmagazine.co.uk

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Parallel

### fr.quora.com

Blockage: human check. Last seen 2026-12-31.

### git.tricoteuses.fr

Blockage: human check. Last seen 2026-12-30.

### hackerneue.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### help.ableton.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### hordalek.substack.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: same subject, en.wikipedia.org, www.oxfordlearnersdictionaries.com, dictionary.cambridge.org

### hypermuse.net

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, neighbouring pages

### id.loc.gov

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### id.quora.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, neighbouring pages

### isfdb.org

Blockage: human check. Last seen 2026-12-31.

### isni.org

Blockage: human check. Last seen 2027-01-01.

### it.quora.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, neighbouring pages

### jp.quora.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Parallel

### koramusic.app

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, neighbouring pages

### korhogo.substack.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### lemmy.world

Blockage: human check. Last seen 2026-12-31.

### libraries.io

Blockage: refused (403). Last seen 2026-12-30.

### llm.dataforseo.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Parallel

### m.famousfix.com

Blockage: human check. Last seen 2026-12-30.

### mauktenieb.medium.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### mdwiki.org

Blockage: human check. Last seen 2026-12-31.

### media.bandthewest.com

Blockage: human check. Last seen 2026-12-30.

### medium.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public API

### metin2.fandom.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, neighbouring pages

### metropole.toulouse.fr

Blockage: refused (403). Last seen 2026-12-31.
- works: last answer: public index, Exa

### mixmag.net

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### moma.org

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### musicbase.net

Blockage: human check. Last seen 2026-12-30.

### newreleases.discogs.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, neighbouring pages

### news.rapgenius.com

Blockage: refused (403). Last seen 2027-01-01.

### observablehq.com

Blockage: too many requests (429). Last seen 2027-01-01.
- works: last answer: public index, Exa

### orcid.org

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public API

### orlando.cambridge.org

Blockage: human check. Last seen 2026-12-30.
- works: last answer: public index, neighbouring pages

### pares.cultura.gob.es

Blockage: too many requests (429). Last seen 2026-12-30.

### play-track.com

Blockage: human check. Last seen 2026-12-30.

### pt.quora.com

Blockage: human check. Last seen 2026-12-31.

### pyrank.org

Blockage: human check. Last seen 2026-12-30.

### raygum.com

Blockage: refused (403). Last seen 2026-12-31.
- works: last answer: public index, Exa

### record.club

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### releasealert.dev

Blockage: human check. Last seen 2026-12-30.
- works: last answer: public index, neighbouring pages

### retrocomputing.stackexchange.com

Blockage: human check. Last seen 2026-12-30.

### scispace.com

Blockage: human check. Last seen 2026-12-31.

### skizfernando.substack.com

Blockage: human check. Last seen 2027-01-01.

### sputnikmusic.com

Blockage: human check. Last seen 2027-01-01.

### stableaccount.com

Blockage: refused (403). Last seen 2026-12-31.
- works: last answer: public index, Exa

### stackshare.io

Blockage: too many requests (429). Last seen 2026-12-30.
- works: last answer: public index, Exa

### streema.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### support.discogs.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, neighbouring pages

### support.letterboxd.com

Blockage: human check. Last seen 2026-12-31.

### thecoolerkeg.com

Blockage: human check. Last seen 2026-12-30.
- works: last answer: public index, Parallel

### thequietus.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### thesoundatlas.org

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### ticket.louvre.fr

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### twitter.com

Blockage: refused (403). Last seen 2026-12-30.
- works: last answer: public API

### venturebeat.com

Blockage: too many requests (429). Last seen 2026-12-31.
- works: last answer: public index, Exa

### wikidata-externalid-url.toolforge.org

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, neighbouring pages

### www.acronymfinder.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### www.allaboutjazz.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### www.allapi.io

Blockage: human check. Last seen 2026-12-31.

### www.amazon.fr

Blockage: unavailable (503). Last seen 2026-12-30.

### www.amctheatres.com

Blockage: human check. Last seen 2026-12-31.

### www.amoeba.com

Blockage: human check. Last seen 2027-01-01.

### www.arcanum.com

Blockage: human check. Last seen 2026-12-31.

### www.booking.cn

Blockage: human check. Last seen 2026-12-31.

### www.booking.com

Blockage: human check. Last seen 2026-12-30.

### www.computerhope.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### www.criterion.com

Blockage: human check. Last seen 2026-12-31.

### www.dickssportinggoods.com

Blockage: refused (403). Last seen 2026-12-30.

### www.discogs.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public API

### www.etsy.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### www.flickchart.com

Blockage: human check. Last seen 2027-01-01.

### www.fnac.com

Blockage: refused (403). Last seen 2027-01-01.
- works: last answer: public index, Parallel

### www.glassdoor.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, neighbouring pages
- failed: https://github.com/macctown/node-glassdoor: Node.js v22.24.0
- failed: addresses tried: 4 × sign-in, 4 × refused (403), 2 × HTTP 404

### www.hypermuse.net

Blockage: human check. Last seen 2027-01-01.

### www.isfdb.org

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### www.jstor.org

Blockage: human check. Last seen 2026-12-31.
- works: last answer: same subject, en.wikipedia.org, www.collinsdictionary.com, dictionary.cambridge.org

### www.lafabriquedunet.fr

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### www.leboncoin.fr

Blockage: human check. Last seen 2026-12-30.

### www.legifrance.gouv.fr

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, neighbouring pages

### www.marketwatch.com

Blockage: human check. Last seen 2026-12-30.

### www.mea.gov.in

Blockage: refused (403). Last seen 2027-01-01.
- works: last answer: open program, gallery-dl

### www.merriam-webster.com

Blockage: human check. Last seen 2026-12-30.

### www.metal-archives.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### www.mojeek.com

Blockage: refused (403). Last seen 2027-01-01.
- works: last answer: public index, Parallel

### www.moma.org

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### www.nature.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### www.npmjs.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public API

### www.nytimes.com

Blockage: human check. Last seen 2026-12-30.
- works: last answer: public index, Parallel

### www.poetryfoundation.org

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### www.premiere.fr

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### www.qobuz.com

Blockage: refused (403). Last seen 2027-01-01.
- works: last answer: public index, Exa

### www.quora.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Parallel

### www.reddit.com

Blockage: refused (403). Last seen 2026-12-30.

### www.researchgate.net

Blockage: human check. Last seen 2026-12-31.

### www.reuters.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Parallel

### www.rogerebert.com

Blockage: refused (403). Last seen 2026-12-30.
- works: last answer: public index, Exa

### www.roughtrade.com

Blockage: refused (403). Last seen 2026-12-31.
- works: last answer: public index, Exa

### www.sensesofcinema.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### www.shazam.com

Blockage: refused (403). Last seen 2027-01-01.
- works: last answer: same subject, mauktenieb.github.io, mauktenieb.bandcamp.com, github.com

### www.simonandschuster.com

Blockage: human check. Last seen 2026-12-30.

### www.sitepoint.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### www.sncf-connect.com

Blockage: human check. Last seen 2026-12-30.

### www.spin.com

Blockage: human check. Last seen 2026-12-30.
- works: last answer: public index, neighbouring pages

### www.sport-histoire.fr

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Exa

### www.thecoolerkeg.co.uk

Blockage: human check. Last seen 2026-12-30.
- works: last answer: public index, Exa

### www.tripadvisor.fr

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### www.whatdotheyknow.com

Blockage: human check. Last seen 2026-12-31.

### www.whosampled.com

Blockage: human check. Last seen 2027-01-01.
- works: last answer: public index, Parallel

### www.wikiwand.com

Blockage: human check. Last seen 2026-12-31.
- works: last answer: public index, Exa

### www.zeit.de

Blockage: refused (403). Last seen 2027-01-01.
- works: last answer: public index, Exa
