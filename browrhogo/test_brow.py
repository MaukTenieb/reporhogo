"""Offline tests: a local site, a real Chrome. python3 -m unittest test_brow"""
import asyncio, http.server, json, os, tempfile, threading, unittest
os.environ["BROW_LOCAL"] = "1"
import brow

ART = "<html><head><title>Art</title></head><body><nav>menu</nav><article><h1>Art</h1>" + "<p>The lizard crosses the road at noon and the town sleeps under the dust.</p>" * 12 + "</article></body></html>"
LIST = "<html><title>List</title><body><ul>" + "".join(f"<li class=i><h3><a href='/p/{n}'>Lamp {n}</a></h3> <b>{n},50 €</b> brass lamp from the depot</li>" for n in range(9)) + "</ul></body></html>"
JS = "<html><title>JS</title><body><div id=a></div><script>setTimeout(()=>{a.innerHTML='<p>'+'drawn by script '.repeat(60)+'</p>'},200)</script></body></html>"
CHECK = "<html><title>Just a moment...</title><body>Verify you are human<div class='cf-turnstile'></div></body></html>"
APP = """<html><title>App</title><body><label>City <input id=c></label><label>Secret <input type=password></label>
<label>Size <select><option>small</option><option>large</option></select></label><button onclick="o.textContent='Hello '+c.value">Go</button><p id=o></p>
<button id=m onclick="n=(window.n||0)+1;l.innerHTML+='<li><a href=/r/'+n+'>Row number '+n+' of the list</a></li>';if(n>=5)m.remove()">Load more</button><ol id=l></ol>
<script>var o=document.getElementById('o'),l=document.getElementById('l'),m=document.getElementById('m'),c=document.getElementById('c')</script></body></html>"""
MIND = []


class M(http.server.BaseHTTPRequestHandler):
    """Stands for the model: silent, so the walk alone finds the answers."""
    def do_POST(self):
        MIND.append(json.loads(self.rfile.read(int(self.headers["content-length"]))))
        body = json.dumps({"choices": [{"message": {"content": json.dumps({"found": False, "value": ""})}}]}).encode()
        self.send_response(200)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


QUOTES = "<html><title>Quotes</title><body>" + "".join(f"<div><p>A saying number {i} by {n}</p><a href=/who/{i}>(about)</a></div>" for i, n in enumerate(("Ada Byron", "Jane Doe", "Max Born"))) + "</body></html>"
WHO = "<html><title>Quotes</title><body><h3>%s</h3><p>Born: December %d, 1775 in Ulm</p><p>Site built on May 3, 2020</p></body></html>"
GATE = """<html><title>Just a moment...</title><body>Verify you are human<div class='cf-turnstile'></div>
<script>setTimeout(()=>{document.title='Inside';document.body.innerHTML='<article><p>'+'behind the door the page speaks. '.repeat(40)+'</p></article>'},2500)</script></body></html>"""
state = {"watch": "one line of text about lizards. " * 30}


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = self.path
        body, code = {"/art": (ART, 200), "/list": (LIST, 200), "/js": (JS, 200), "/check": (CHECK, 403), "/quotes": (QUOTES, 200), "/who/0": (WHO % ("Ada Byron", 10), 200), "/who/1": (WHO % ("Jane Doe", 11), 200), "/who/2": (WHO % ("Max Born", 12), 200), "/gate": (GATE, 403), "/app": (APP, 200),
                      "/robots.txt": ("User-agent: *\nDisallow: /secret", 200),
                      "/watch": (f"<html><body><article><p>{state['watch']}</p></article></body></html>", 200),
                      "/site": ("<html><body><a href=/art>a</a><a href=/list>b</a><a href=/secret>c</a>" + "<p>home page text</p>" * 40 + "</body></html>", 200)}.get(p, ("gone", 404))
        self.send_response(code)
        self.send_header("content-type", "text/plain" if p.endswith(".txt") else "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *a):
        pass


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=cls.s.serve_forever, daemon=True).start()
        cls.u = f"http://127.0.0.1:{cls.s.server_port}"
        cls.d = tempfile.mkdtemp()
        m = http.server.ThreadingHTTPServer(("127.0.0.1", 0), M)
        threading.Thread(target=m.serve_forever, daemon=True).start()
        brow.mind.MODEL = f"http://127.0.0.1:{m.server_port}"

    def go(self, text):
        return asyncio.run(brow.run(text.replace("@", self.u), self.d, self.d + "/mem", 2))[0]

    def test_read(self):
        a, j, c = self.go("@/art @/js @/check")
        self.assertTrue(a["ok"] and a["way"] == "http" and "lizard" in a["text"] and "menu" not in a["text"])
        self.assertTrue(j["ok"] and j["way"] == "chrome" and "drawn by script" in j["text"])
        self.assertEqual((c["ok"], c["closed"], c["way"]), (False, "human check", ""))

    def test_mine_waits_for_the_person(self):
        """The script of /gate stands for the person who passes the check."""
        os.environ.update(BROW_HEADLESS="1", BROW_WAIT="8")
        text = f"{self.u}/gate\nopen {self.u}/gate\nexpect behind the door\ntext\n\n{self.u}/check"
        d = tempfile.mkdtemp()
        r = asyncio.run(brow.run(text, d, d + "/mem", 2, mine=self.d + "/profile"))[0]
        self.assertTrue(r[0]["ok"] and "behind the door" in r[0]["text"], r[0])
        self.assertTrue(r[1]["ok"] and "behind the door" in r[1]["texts"][0], r[1])
        self.assertEqual((r[2]["ok"], r[2]["closed"]), (False, "human check"))

    def test_records(self):
        r = self.go("records @/list")[0]["records"]
        self.assertEqual((len(r), r[2]["title"], r[2]["price"], r[2]["url"]), (9, "Lamp 2", "2,50 €", self.u + "/p/2"))

    def test_crawl_robots(self):
        r = self.go("crawl @/site 10")[0]
        urls = [p["url"] for p in r["pages"]]
        self.assertIn(self.u + "/art", urls)
        self.assertNotIn(self.u + "/secret", urls)

    def test_watch(self):
        self.assertEqual(self.go("watch @/watch")[0]["change"], "first reading")
        self.assertEqual(self.go("watch @/watch")[0]["change"], "same text")
        state["watch"] = "another text about dust. " * 30
        self.assertIn("differ", self.go("watch @/watch")[0]["change"])

    def test_recipe(self):
        a, b = self.go("open @/app\nfill City = Korhogo\nselect Size = large\nclick Go\nexpect Hello Korhogo\nmore Load more x9\nrecords\nshot\n\nopen @/app\nfill Secret = abc")
        self.assertTrue(a["ok"], a)
        self.assertEqual(len(a["records"]), 5)
        self.assertEqual((b["ok"], b["closed"]), (False, "secret field"))

    def test_goal_walks_then_replays(self):
        q = "goal @/quotes | the birth date of the author Jane Doe"
        a = self.go(q)[0]
        self.assertEqual((a["ok"], a["answer"], a["way"]), (True, "December 11, 1775", "walk, zero model"), a)
        b = self.go(q)[0]
        self.assertEqual((b["answer"], b["way"]), ("December 11, 1775", "learned path, zero model"), b)

    def test_shape(self):
        m = brow.mind
        for q, s, k in (("the karma of the user pg", "pg", "number"), ("the release date of the ebook Frankenstein by Mary Shelley", "Frankenstein", "date"), ("the runtime of the film Night of the Living Dead", "Night of the Living Dead", "duration"), ("the birth place of the author Albert Einstein", "Albert Einstein", "place")):
            self.assertEqual((m.topic(q), m.shape(q, s)[0]), (s, k))
        for q, w in (("la durée du film La Jetée", "La Jetée"), ("l'année de parution du livre La Maison des feuilles", "La Maison des feuilles"), ("the number of stars of the repository httpx", "httpx"), ("la date de naissance de Moebius", "Moebius")):
            self.assertEqual(m.topic(q), w)
        k = m.shape("la durée du film La Jetée", "La Jetée")
        c = m.cards(['{"@type":"Movie","name":"La Jetée","duration":"PT0H29M","actor":[{"name":"X"}]}'], "La Jetée")
        self.assertEqual(m.harvest(c, "La Jetée", k[1], k[2], True)[0][1], "PT0H29M")
        self.assertTrue(m.exact("Night of the Living Dead (1968) - IMDb", "Night of the Living Dead") and not m.exact("Night of the Living Dead: Reanimated", "Night of the Living Dead"))
        k = m.shape("la date de naissance de Moebius", "Moebius")
        self.assertEqual(m.harvest("Moebius, pseudonyme de Jean Giraud (1938-2012), dessinateur né en France", "Moebius", k[1], k[2], True)[0][1], "1938")
        k = m.shape("the birth place of Bill Laswell", "Bill Laswell")
        self.assertEqual(m.harvest("Born\nWilliam Otis Laswell\nFebruary 12, 1955 (age 71)\nSalem, Illinois, U.S.\nGenres\nDub, funk", "Bill Laswell", k[1], k[2], True)[0][1], "Salem, Illinois")
        k = m.shape("the latest version of the package httpx", "httpx")
        self.assertEqual(m.harvest(m.flat_lines({"info": {"name": "httpx", "version": "0.29.0", "requires": [1]}}), "httpx", k[1], k[2], True)[0][1], "0.29.0")
        self.assertFalse(m.exact("Disco Elysium - Soundtrack on Steam\nDisco Elysium - Soundtrack", "Disco Elysium"))
        self.assertTrue(m.exact("Disco Elysium on Steam\nDisco Elysium", "Disco Elysium"))
        for u, s, w in (("https://github.com/adbar/trafilatura", "trafilatura", True), ("https://github.com/nchapman/trafilatura-rs", "trafilatura", False), ("https://x.org/app/75/Hades_Star/", "Hades", False),
                        ("https://m.bandcamp.com/album/stable-of-korhogo-album", "Stable of Korhogo", True), ("https://books.toscrape.com/catalogue/sharp-objects_997/index.html", "Sharp Objects", True)):
            self.assertEqual(m.exact("trafilatura\n" + s, s, u), w, u)
        k = m.shape("the birth date of William S. Burroughs", "William S. Burroughs")
        page = "Born\nWilliam Seward Burroughs II\nFebruary 5, 1914\nSt. Louis, Missouri\n" + "He wrote novels. " * 200 + "\nHis father Mortimer, born June 16, 1885, sold plate glass."
        self.assertEqual(m.harvest(page, "William S. Burroughs", k[1], k[2], True)[0][1], "February 5, 1914")
        self.assertFalse(m.near("13 principles for a welcoming movement", "MOVEMENT 4"))
        born = "Born: March 14, 1879 in Ulm, Germany\nHe moved to Bern in 1900."
        q = "the birth place of the author Albert Einstein"
        k = m.shape(q, "Albert Einstein")
        self.assertEqual((k[0], m.harvest(born, "Albert Einstein", k[1], k[2], True)[0][1]), ("place", "Ulm, Germany"))
        k = m.shape("the release date of the ebook Frankenstein", "Frankenstein")
        self.assertEqual(m.harvest("A novel published in 1818.\nRelease Date Oct 1, 1993", "x", k[1], k[2], True)[0][1], "Oct 1, 1993")
        self.assertEqual(m.harvest("Price £47.82\nAvailability\nIn stock (20 available)\nNumber of reviews 0", "x", m.shape("the number of copies in stock of the book X", "X")[1], m.shape("the number of copies in stock of the book X", "X")[2], True)[0][1], "20")

    def test_osint_two_sites(self):
        """Two sites with the same quote establish the fact; an invented quote falls."""
        pages = {"https://a.org/1": "WordSound opened in 1994 in Brooklyn.", "https://b.org/2": "The label WordSound, born 1994.", "https://c.org/3": "WordSound sells cheese."}

        class B:
            root, http = __import__("pathlib").Path(tempfile.mkdtemp()), None
            async def search(self, q, f):
                return {"results": [{"url": u, "title": "WordSound", "text": ""} for u in pages], "engines": {}}
            async def read(self, u, hunt=True):
                return {"ok": True, "way": "http", "title": "", "text": pages[u], "links": []}

        async def ask(http, system, user, schema, tokens=0):
            if "queries" in schema["properties"]:
                return {"subject": "WordSound", "queries": ["a", "b", "c"]}
            out = [{"page": i, "quote": q, "answer": "1994"} for i in range(3) for q in ("WordSound opened in 1994", "The label WordSound, born 1994", "invented 1994") if q in user.split(f"[PAGE {i}]")[1].split("[PAGE")[0] or q[0] == "i"]
            return {"found": out}
        old, brow.mind.ask = brow.mind.ask, ask
        try:
            r = asyncio.run(brow.mind.osint(B(), "When did WordSound open?"))
        finally:
            brow.mind.ask = old
        self.assertEqual((r["ok"], r["answer"], r["state"], len(r["proof"])), (True, "1994", "established", 2), r)

    def test_variants(self):
        h = brow.chase
        ids, names = h.idents("https://www.ouvrages.gouv.fr/codes/texte_lc/ITEMTEXT000006072050/")
        self.assertEqual((h.brand("https://www.ouvrages.gouv.fr/x"), ids), ("ouvrages", ["ITEMTEXT000006072050"]))
        self.assertIn("https://x.org/data/ITEMTEXT000006072050.json", h.variants("https://x.org/data/ITEMTEXT000006070721.json", ids, names))
        ids, names = h.idents("https://www.reddit.com/r/illbient/")
        self.assertIn("https://a.org/api?subreddit=illbient&limit=5", h.variants("https://a.org/api?subreddit=videos&limit=5", ids, names))
        self.assertIn("https://a.org/feed/illbient", h.variants("https://a.org/feed/{subreddit}", ids, names))
        self.assertTrue(h.OUT.search("https://r.jina.ai/https://x.org"))
        self.assertTrue(h.ACTS.search("https://api.telegram.org/botx/sendMessage") and h.ACTS.search("https://a.org/api/delete/3") and not h.ACTS.search("https://a.org/api/posts/search?subreddit=x"))
        self.assertEqual(h.proof("https://www.discogs.com/artist/9104440-Mauk-Tenieb"), ["mauk", "tenieb"])

    def test_topic(self):
        for q, a in (("In what year was the record label WordSound founded, and by whom?", "WordSound"), ("the birth date of the author Jane Austen", "Jane Austen"),
                     ("the price of the book Sharp Objects in the Mystery category", "Sharp Objects"), ("the latest version number of the package trafilatura", "trafilatura"),
                     ("Qui a fondé l'éditeur Allia ?", "Allia"), ("What is the closing date of the club The Cooler in Manhattan?", "The Cooler"), ("How tall is the Eiffel Tower in Paris?", "Eiffel Tower"), ("Quel studio a travaillé sur l'album Crooklyn Dub Consortium Vol. 1 ?", "Crooklyn Dub Consortium Vol. 1")):
            self.assertEqual(brow.mind.topic(q), a)

    def test_twin(self):
        self.assertTrue(brow.mind.twin("Certified Dope Vol 1", "certified-dope-vol-2"))
        self.assertFalse(brow.mind.twin("Certified Dope Vol 1", "Certified Dope Vol. 1"))
        self.assertFalse(brow.mind.twin("WordSound", "vol 2"))

    def test_look(self):
        self.assertIn("City", [r["name"] for r in self.go("look @/app")[0]["records"]])

    def test_parse(self):
        j = brow.parse("two words\nsearch[code] x y\ncrawl https://a.b 5 blog\nopen https://a.b\nclick X\n\nhttps://c.d https://e.f")
        self.assertEqual([x[0] for x in j], ["search", "search", "crawl", "open", "read", "read"])
        self.assertEqual((j[1][2], j[2][2], j[3][2]), (["code"], [5, "blog"], ["click X"]))

    def test_private(self):
        os.environ.pop("BROW_LOCAL")
        try:
            self.assertFalse(any(map(brow.public_host, ("http://127.0.0.1/", "http://169.254.169.254/", "file:///etc/passwd"))))
            self.assertTrue(brow.public_host("https://example.org/"))
        finally:
            os.environ["BROW_LOCAL"] = "1"


class Ways(unittest.TestCase):
    """The modules of 2027, offline."""
    def test_data_of_the_page(self):
        import state
        html = '<html><title>Dub plates - YouTube</title><script>var ytInitialData = {"contents":[{"title":{"runs":[{"text":"Dub plates of Brooklyn"}]},"description":"' + "A long talk about dub plates and basements in the city. " * 12 + '","trackingParams":"CAAQ123456789012345678901234"}]};</script></html>'
        text = state.read(html, "Dub plates")
        self.assertIn("Dub plates of Brooklyn", text)
        self.assertNotIn("CAAQ", text)
        self.assertEqual(state.read(html, "Quantum gardening manual"), "")
        x = brow.given(html, "https://example.org/")
        self.assertTrue(x and "basements" in x["text"])

    def test_gone_pages(self):
        import holders
        self.assertTrue(holders.lost("http://a.com/deep/page", "https://www.b.com/", "news " * 900))
        self.assertTrue(holders.lost("http://suck.com/", "http://suck.com/", "The domain suck.com is for sale"))
        self.assertFalse(holders.lost("https://a.com/x", "https://www.a.com/x", "An article. " * 400))

    def test_doors(self):
        self.assertIn("discord.com/api/v10/invites/python", brow.door_for("https://discord.com/invite/python"))
        self.assertIn("trending/rss?geo=FR", brow.door_for("https://trends.google.com/trending?geo=FR"))
        self.assertIn("isbn=0143039431", brow.door_for("https://www.amazon.com/dp/0143039431"))

    def test_boxes(self):
        import kits
        self.assertEqual(kits.spoken("WEBVTT\nKind: captions\n\n1\n00:00.000 --> 00:02.000\n<c>Good</c> morning\n\n00:02.000 --> 00:03.000\nGood morning\nHow are you"), "Good morning\nHow are you")
        self.assertTrue(kits.VIDEO.search("https://www.ted.com/talks/x") and not kits.VIDEO.search("https://example.org/talks"))

    def test_facts(self):
        import facts
        e = {"claims": {"P571": [{"rank": "normal", "mainsnak": {"datavalue": {"value": {"time": "+1991-02-20T00:00:00Z", "precision": 11}}}}],
                        "P1082": [{"rank": "normal", "mainsnak": {"datavalue": {"value": {"amount": "+10"}}}, "qualifiers": {"P585": [{"datavalue": {"value": {"time": "+1990"}}}]}},
                                  {"rank": "normal", "mainsnak": {"datavalue": {"value": {"amount": "+20"}}}, "qualifiers": {"P585": [{"datavalue": {"value": {"time": "+2020"}}}]}}]}}
        self.assertEqual(facts.values(e, facts.pids("année de création")), ("P571", ["1991-02-20"]))
        self.assertEqual(facts.values(e, facts.pids("population")), ("P1082", ["20"]))

    def test_a_name_and_its_neighbours(self):
        """« Centre Pompidou » is an alias of its museum: the director of the museum answers another question."""
        import facts
        class R:
            status_code = 200
            def __init__(self, d): self.d = d
            def json(self): return self.d
        off = lambda q: {"rank": "normal", "mainsnak": {"datavalue": {"value": {"id": q}}}}
        ents = {"Q1": {"id": "Q1", "labels": {"fr": {"value": "Centre national d'art"}}, "aliases": {"fr": [{"value": "Centre Pompidou"}]}, "descriptions": {"fr": {"value": "centre culturel parisien"}}, "sitelinks": {"frwiki": {"title": "Centre Pompidou"}}, "claims": {}},
                "Q2": {"id": "Q2", "labels": {"fr": {"value": "Musée"}}, "aliases": {"fr": [{"value": "Centre Pompidou"}]}, "descriptions": {"fr": {"value": "musée parisien"}}, "sitelinks": {"frwiki": {"title": "Musée"}, "enwiki": {"title": "M"}}, "claims": {"P1037": [off("Q3")]}}}
        class B:
            text = "{{Infobox\n | président = [[Laurent Le Bon]]<ref>x</ref>\n}}"
            async def get(self, u, **k):
                if "wbsearchentities" in u: return R({"search": [{"id": "Q1"}, {"id": "Q2"}]})
                if "wbgetentities" in u: return R({"entities": {q: e for q, e in ents.items() if q in u.split("ids=")[1].split("|")}})
                if "pageprops" in u: return R({"query": {"pages": {"1": {"pageprops": {"wikibase_item": "Q1"}}}}})
                return R({"query": {"pages": {"1": {"extract": "", "revisions": [{"slots": {"main": {"*": self.text}}}]}}}})
        x = asyncio.run(facts.answer(B(), "Qui dirige le Centre Pompidou ?", ["Centre Pompidou"]))
        self.assertEqual((x["answer"], x["state"]), ("Laurent Le Bon", "one source"))
        B.text = "{{Infobox\n| ville = Paris\n}}\n== Histoire ==\n* Depuis 1970 : [[Autre Nom]]\n=== Présidents du centre ===\n* 2015-2021 : [[Serge Lasvignes]]\n* Depuis 2021 : [[Laurent Le Bon]]{{Article}}\n=== Budget ===\n"
        x = asyncio.run(facts.answer(B(), "Qui dirige le Centre Pompidou ?", ["Centre Pompidou"]))
        self.assertEqual(x["answer"], "Laurent Le Bon")

    def test_the_press_votes(self):
        import facts
        t = lambda n, title, text="": {"url": f"https://site{n}.fr/a", "title": title, "text": text}
        top = facts.holders_met([t(1, "Jeanne Martin nommée présidente du musée du Fleuve"), t(2, "Le musée du Fleuve a un nouveau patron", "Jeanne Martin remplace Paul Durand à la tête du musée du Fleuve."),
                                 t(3, "Jeanne Martin, présidente du musée du Fleuve, ouvre l'exposition"), t(4, "Après la démission de Paul Durand, le musée du Fleuve attend"), t(5, "Paul Durand, directeur du musée du Fleuve, parle")], "musée du Fleuve")
        self.assertEqual((len(top[0]), list(top[0].values())[0]["answer"], len(top[1])), (3, "Jeanne Martin", 1))

    def test_kinds(self):
        self.assertEqual(brow.work.guess("Bilan de situation de la musique de Muslimgauze : labels")[0], "study")
        self.assertEqual(brow.work.guess("Trouve la transcription de la conférence TED de Ken Robinson")[0], "transcript")
        self.assertEqual(brow.work.guess("Comment télécharger les sous-titres d'une vidéo ?")[0], "howto")

    def test_race(self):
        """A full copy stops Chrome; a slow copy lets Chrome answer."""
        async def go():
            async with brow.Brow(tempfile.mkdtemp(), None, 1) as b:
                async def slow(url):
                    await asyncio.sleep(9)
                b.render = slow
                t = asyncio.get_event_loop().time()
                async def copies():
                    return [{"text": "x" * 2000, "way": "public index"}, None]
                got = await b.race("https://example.org/", asyncio.ensure_future(copies()))
                return got, asyncio.get_event_loop().time() - t
        got, took = asyncio.run(go())
        self.assertIsNone(got)
        self.assertLess(took, 5)


class Elsewhere(unittest.TestCase):
    def test_words(self):
        import elsewhere as e
        self.assertEqual(e.words("https://www.isfdb.org/cgi-bin/ea.cgi?William_S._Burroughs"), "William S Burroughs")
        self.assertEqual(e.words("https://letterboxd.com/director/david-lynch/"), "david lynch")
        self.assertEqual(e.words("https://www.imdb.com/title/tt0074486/"), "")
        self.assertEqual(e.asked("https://bandcamp.com/search?q=Mauk%20Tenieb"), "Mauk Tenieb")

    def test_parts(self):
        self.assertEqual(brow.parse("pick https://a.org | h2.t, a\njs https://a.org | document.title\npdf https://a.org"),
                         [("pick", "https://a.org", "h2.t, a"), ("js", "https://a.org", "document.title"), ("pdf", "https://a.org", None)])
        rows = brow.picked("<body><h2 class=t>One <a href=/x>go</a></h2><h2>Two</h2></body>", "https://a.org/", "h2.t")
        self.assertEqual(rows, [{"text": rows[0]["text"], "url": "https://a.org/x"}])
        self.assertIn("One go", rows[0]["text"])
        x = brow.extract("<body><h3><a href=/b title='A Light in the Attic'>A Light in the ...</a></h3></body>", "https://a.org/")
        self.assertIn("A Light in the Attic", x["text"])

    def test_server_for_assistants(self):
        import asyncio, io, json, serve
        out = io.StringIO()
        src = io.StringIO("\n".join(json.dumps(x) for x in ({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}, {"jsonrpc": "2.0", "method": "notifications/initialized"}, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})) + "\n")
        asyncio.run(serve.main(source=src, sink=out))
        a, b = [json.loads(l) for l in out.getvalue().splitlines()]
        self.assertEqual(a["result"]["serverInfo"]["name"], "browrhogo")
        self.assertEqual({t["name"] for t in b["result"]["tools"]}, {"do", "read", "search", "study", "presence", "seo", "orders"})

    def test_every_forge(self):
        import hunt
        names = [n for n, _, _ in hunt.sources("bandcamp")]
        self.assertEqual(len(names), len(set(names)))
        for n in ("GitHub", "gitlab.com", "framagit.org", "codeberg.org", "Gitee", "Launchpad", "Radicle", "Pagure", "Software Heritage"):
            self.assertIn(n, names)
        f = {n: f for n, _, f in hunt.sources("bandcamp")}
        x = f["notabug.org"]({"data": [{"full_name": "a/b", "description": None, "stars_count": 1}]})[0]
        self.assertEqual((x["url"], x["about"], x["readme"]), ("https://notabug.org/a/b", "", "https://notabug.org/a/b/raw/branch/master/README.md"))

    def test_addresses_in_a_source(self):
        import hunt
        self.assertTrue(hunt.KEYED.search("https://a.org/x?api_key=8d7f6a5b4c"))
        self.assertFalse(hunt.KEYED.search("https://a.org/x?id={key}&objecttype=thing"))
        x = hunt.paths('BASE = "https://api.geekdo.com/api"\nget(f"/geekitems?objectid={id}&objecttype=thing")')
        self.assertIn('"https://api.geekdo.com/api/geekitems?objectid={id}&objecttype=thing"', x)
        u = [v for w in hunt.URL.findall(x) for v in hunt.variants(w, ["174430"], [])]
        self.assertIn("https://api.geekdo.com/api/geekitems?objectid=174430&objecttype=thing", u)

    def test_jobs(self):
        import work
        for aim, kind in (("Fais l'audit SEO de https://a.org/", "audit"), ("Comment télécharger des sous-titres YouTube ?", "howto"), ("Liste les albums de Ann Lee avec date et pistes", "list"),
                          ("Trouve le PDF de The Long Work", "file"), ("En quelle année sort Ghosts ?", "fact"), ("Qui a écrit sur Esiön de Mauk Tenieb ?", "study"), ("Où parle-t-on de Ann Lee ?", "presence"), ("Dresse la situation SEO/GEO de Ann Lee", "situation"), ("Étudie la présence Internet de Ann Lee", "situation")):
            self.assertEqual(work.guess(aim)[0], kind, aim)
        for aim, n in (("Qui a écrit sur l'album Esiön de Mauk Tenieb, et que disent-ils ?", ["Esiön", "Mauk Tenieb"]), ("Sur Letterboxd, liste les films réalisés par Andrei Tarkovsky avec titre et année", ["Andrei Tarkovsky"]),
                       ("Trouve le PDF de l'article Attention Is All You Need", ["Attention Is All You Need"]), ("Compare Reaper, Bitwig Studio et Ableton Live : prix, systèmes, licence", ["Reaper", "Bitwig Studio", "Ableton Live"]),
                       ("En quelle année sort l'album Ghosts de Techno Animal ?", ["Ghosts", "Techno Animal"]), ("Dresse la situation SEO/GEO de Mauk Tenieb", ["Mauk Tenieb"]), ("Étudie la présence Internet de Mauk Tenieb", ["Mauk Tenieb"]), ("Donne le catalogue complet du label WordSound avec artiste, titre et année", ["WordSound"])):
            self.assertEqual(work.names(aim), n)
        self.assertEqual(work.fields("Compare Reaper et Live : prix, systèmes, licence"), ["prix", "systèmes", "licence"])
        self.assertEqual(work.fields("Liste les albums de Ann Lee avec la date de sortie et le nombre de pistes"), ["date de sortie", "nombre de pistes"])
        rows = work.fit([{"Title": "One", "Year": "1999", "c3": "x"}, {"Title": "Two", "Year": "2001"}], ["titre", "année"], "s")
        self.assertEqual([(r["titre"], r["année"]) for r in rows], [("One", "1999"), ("Two", "2001")])
        rows = work.fit([{"Cat": "WSCD001", "Artist": "Scarab", "c3": "Long Dub"}, {"Cat": "WSCD002", "Artist": "Spectre", "c3": "The Illness"}], ["titre", "artiste"], "s")
        self.assertEqual([(r["titre"], r["artiste"]) for r in rows], [("Long Dub", "Scarab"), ("The Illness", "Spectre")])
        x = work.tables("<table><tr><th>Year<th>Title</tr><tr><td rowspan=2>1972<td>A</tr><tr><td>B</tr><tr><td>1979<td>C</tr></table><ul><li><i>One</i> (1962)<li><i>Two</i> (1966)<li><i>Three</i> (1972)<li><i>Four</i> (1975)</ul>", "https://a.org/")
        self.assertEqual(([r["Year"] for r in x[0]], [(r["title"], r["date"]) for r in x[1]][:2]), (["1972", "1972", "1979"], [("One", "1962"), ("Two", "1966")]))
        self.assertEqual(work.fit(work.tables("<h2>References</h2><ul><li><i>One</i> (1962)<li><i>Two</i> (1966)<li><i>Three</i> (1972)<li><i>Four</i> (1975)</ul>", "https://a.org/")[0], ["titre", "année"], "s"), [])
        self.assertEqual(work.names("En quelle année sort l'album Selected Ambient Works 85-92 d'Aphex Twin ?"), ["Selected Ambient Works 85-92", "Aphex Twin"])
        g = work.grid("<li class='music-grid-item'><a href='/album/x'><p class='title'>Long Dub <br><span class='artist-override'>Scarab</span></p></a></li>", "https://l.bandcamp.com/music")
        self.assertEqual((g[0]["title"], g[0]["artist"], g[0]["url"]), ("Long Dub", "Scarab", "https://l.bandcamp.com/album/x"))
        work.WISH.set("films réalisés par X")
        rows = work.fit([{"Year": "1956", "Title": "One", "Director": "Yes"}, {"Year": "1968", "Title": "Two", "Director": "No"}, {"Year": "1972", "Title": "Three", "Director": "Yes"}], ["titre", "année"], "s")
        self.assertEqual([r["titre"] for r in rows], ["One", "Three"])
        work.WISH.set("films réalisés par X")
        x = work.tables("<table><tr><th rowspan=2>Year<th rowspan=2>Title<th colspan=2>Credited as<th rowspan=2>Notes</tr><tr><th>Director<th>Writer</tr><tr><td>1956<td>One<td>Yes<td>Yes<td></tr><tr><td>1968<td>Two<td>No<td>Yes<td>a</tr><tr><td>1972<td>Three<td>Yes<td>No<td></tr></table>", "https://a.org/")
        self.assertEqual([(r["titre"], r["année"]) for r in work.fit(x[0], ["titre", "année"], "s")], [("One", "1956"), ("Three", "1972")])
        rows = work.fit([{"Title": n, "Written": "1961", "Published": "1962"} for n in ("One", "Two", "Three")], ["titre", "année"], "s")
        self.assertEqual({r["année"] for r in rows}, {"1962"})
        self.assertEqual(work.labelled("Operating system | Windows, macOS, Linux\nLicense | Proprietary", work.ASPECT[1][1], work.ASPECT[1][2]), "Windows, macOS, Linux")
        rows = work.fit([{"Title": "One", "Year": "1999", "c3": "x"}, {"Title": "Two", "Year": "2001"}], ["titre", "année"], "s")
        m = work.merge([[{"titre": "One (EP)", "année": "", "url": "", "source": "a"}], rows], ["titre", "année"])
        self.assertEqual((len(m), m[0]["année"]), (2, "1999"))
        self.assertEqual(work.ld_value([{"@type": "MusicAlbum", "byArtist": {"name": "Ann"}, "numTracks": 8}], ("numTracks",)), "8")

    def test_study_orders(self):
        import study
        self.assertEqual(brow.parse("study dub | origin, studios\npresence Ann Lee | https://ann.org | music\nseo https://ann.org 9"),
                         [("study", "dub", [["origin", "studios"]]), ("presence", "Ann Lee", [["https://ann.org"], ["music"]]), ("seo", "https://ann.org", 9)])
        self.assertTrue(study.exact_name("by ann-lee, 2020", "Ann Lee"))
        self.assertFalse(study.exact_name("Ann Smith and Bob Lee", "Ann Lee"))
        _, _, f = study.page_faults({"html": "<html><title>A</title><h1>x</h1><img src=a></html>", "meta": {}, "way": "chrome"})
        self.assertIn("description absent", f)
        self.assertIn("1 of 1 images without alt", f)

    def test_door_page_without_script(self):
        self.assertEqual(brow.closed(200, {}, "<p>To protect our website, our security firewall has flagged this request.</p>"), "human check")
        x = brow.extract("<body><h1>todos</h1><input placeholder='What to do?'><script>1</script></body>", "https://a.org/")
        self.assertIn("todos", x["text"])
        self.assertIn("What to do?", x["text"])
        self.assertEqual(brow.closed(200, {}, "<p>JavaScript is disabled in your browser. Please enable JavaScript to proceed.</p>"), "human check")

    def test_twins_and_lessons(self):
        import json, lessons, tempfile, twins
        from pathlib import Path
        p = twins.shape("https://www.last.fm/music/$1")
        self.assertEqual(brow.re.search(p, "https://www.last.fm/music/Techno+Animal")[1], "Techno+Animal")
        self.assertEqual(twins.shape("https://a.org/"), "")
        self.assertEqual(brow.parse("teach last.fm | see https://a.org/{0}"), [("teach", "last.fm", "see https://a.org/{0}")])
        with tempfile.TemporaryDirectory() as f:
            b = brow.Brow.__new__(brow.Brow)
            b.sites = {"shut.org": {"closed": "human check", "way": "Wayback Machine", "at": 1, "twins": {"P1": {"host": "twin.org", "win": 2, "share": 9}, "P2": {"host": "dead.org", "loss": 1}}}, "open.org": {"closed": "", "way": "http"}}
            self.assertTrue(b.teach("other.org", "https://api.other.org/{0}.json gives all")["ok"])
            self.assertEqual(b.sites["other.org"]["routes"][0]["route"], "https://api.other.org/{0}.json")
            self.assertFalse(b.teach("other.org", "password: abc")["ok"])
            Path(f, "sites.json").write_text(json.dumps(b.sites))
            rows = {l["site"]: l for l in lessons.write(f)}
            self.assertEqual(set(rows), {"shut.org", "other.org"})
            self.assertTrue(rows["shut.org"]["solved"])
            md = Path(f, "LESSONS.md").read_text()
            self.assertIn("twin.org", md)
            self.assertIn("dead.org", md)

    def test_live(self):
        import live
        self.assertEqual(live.kind("https://www.last.fm/music/Techno+Animal"), ("music", "Techno Animal", ""))
        self.assertEqual(live.kind("https://www.last.fm/music/Scorn/Evanescence"), ("music", "Scorn", "Evanescence"))
        self.assertEqual(live.kind("https://rateyourmusic.com/release/album/scorn/evanescence/"), ("music", "scorn", "evanescence"))
        self.assertEqual(live.kind("https://www.instagram.com/nasa/"), ("threads", "nasa", ""))
        self.assertIsNone(live.kind("https://www.instagram.com/p/abc/"))
        self.assertEqual(live.kind("https://vimeo.com/76979871"), ("vimeo", "76979871", ""))
        band, rap = ({"name": "Scorn", "groups": [{"title": t} for t in g]} for g in (["Evanescence", "Gyral"], ["Necrosis Cypher", "Blade Work"]))
        self.assertIs(live.pick([rap, band], "Scorn: Evanescence, Gyral and more"), band)
        self.assertIsNone(live.pick([band], "SCORN, rapper: Necrosis Cypher"))

    def test_mandate(self):
        import os
        from unittest import mock
        import trial
        for v, want in (("", False), ("non", False), ("oui", True), ("yes", True)):
            with mock.patch.dict(os.environ, {"BROW_MANDATE": v}), mock.patch.object(trial.shutil, "which", return_value="/usr/bin/docker"):
                self.assertEqual(trial.able(), want)

    def test_trial(self):
        import trial
        md = "```python\nimport lib\nc = lib.Client()\nr = c.artist(\"Radiohead\")\n```"
        e = trial.blocks(md, "python")[0]
        u = "https://www.last.fm/music/Scorn"
        x = trial.turned(e, u, "last")
        self.assertIn('c.artist("Scorn")', x)
        self.assertIn('c.artist("Techno Animal")', trial.filled(trial.held(x, u), "https://www.last.fm/music/Techno+Animal"))
        self.assertNotIn('evil"', trial.filled('get("{url}")', 'https://a.org/x");evil"'))
        self.assertTrue(trial.holds("Scorn, band from Birmingham. " * 20, x, u))
        self.assertFalse(trial.holds("Scorn verify you are human " * 20, x, u))
        self.assertTrue(trial.NEEDS.search("Client(api_key=K)"))

if __name__ == "__main__":
    unittest.main()
