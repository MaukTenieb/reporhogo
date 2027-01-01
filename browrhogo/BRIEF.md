Développe BrowRhogo (alias KorhoNet, HivOnet, NetRhogo, FaunaNet), navigateur libre pour IA. Pars du dépôt https://github.com/MaukTenieb/reporhogo, dossier browrhogo/. Lis AGENTS.md, README.md et le code avant d'écrire. Garde ce qui fonctionne.

BUT
Une IA confie à BrowRhogo un travail entier en une phrase : étude, mise à jour, actualisation de contenu, prise en main, consultation, audit SEO/GEO, dossier encyclopédique, bilan de situation. BrowRhogo cherche, lit, recoupe et rend un résultat sourcé et probant. Un manque relance la recherche : l'outil fouille Reporhogo, puis tout l'open source, y compris les ressources inattendues, dès lors qu'elles sont publiques, essaie ce qu'il trouve et recommence. La personne reçoit le résultat probant, le succès, jamais le problème.

QUALITÉS EXIGÉES
Pratique comme TinyFish : une phrase suffit, le résultat arrive structuré.
Gratuit : zéro crédit, zéro abonnement, zéro clé payante. Il tourne sur GitHub Actions et depuis n'importe quelle machine.
Léger et rapide comme Obscura : requête simple, puis moteur JavaScript léger, puis Chrome. Les voies partent en parallèle, la première réponse valable arrête les autres.
Ouvert à toute IA : ligne de commande, serveur MCP, page web, AGENTS.md. Licence MIT.

BOUCLE DE SOLUTIONS (cœur du programme)
1. Diagnostiquer la cause exacte du blocage.
2. Essayer les chemins déjà appris, notés dans sites.json.
3. Chercher dans Reporhogo, GitHub, GitLab, Codeberg, Gitee, PyPI, npm, Docker Hub, Hugging Face, Stack Overflow, Hacker News et les forums spécialisés les projets qui lisent ce site. Classer par fraîcheur, licence, tests, tickets récents.
4. Essayer les grandes collections : yt-dlp, gallery-dl, RSSHub, RSS-Bridge, connecteurs Singer et Airbyte, bibliothèques propres au site.
5. Lire le code des projets, en tirer adresses et méthode. Installer et lancer les meilleurs.
6. Vérifier le contenu : nom exact, type de données, date. Une page d'erreur ou de contrôle compte comme un échec.
7. Garder le chemin gagnant avec date, source et preuve. Le retester à l'usage, le remplacer s'il casse.
8. Changer de voie après chaque échec. Élargir ensuite : autre langue, autre pays, autre base, autre format, autre détenteur de la même donnée. Une recherche inachevée reprend au lancement suivant, là où elle s'arrête.

BLOCAGES À TRAITER, CHACUN AVEC SES VOIES ET SON TEST
Contrôle humain (Cloudflare, DataDome, Akamai, PerimeterX, reCAPTCHA, hCaptcha) : API, flux, plan de site, données ouvertes, archives, index, bases qui publient la même donnée.
Refus 403, adresse de centre de données, blocage par pays : copie publique, miroir officiel, CDN ouvert, autre détenteur de la donnée.
Limite 429 : file d'attente, respect de Retry-After, cache, requêtes groupées.
Page vide sans JavaScript, défilement infini, contenu en images : données JSON de la page, moteur léger, Chrome, lecture optique.
Connexion exigée : partie publique, API officielle, oEmbed, flux ; compte de la personne quand elle le branche elle-même.
Article payant : version en accès libre (Unpaywall, OpenAlex, HAL, arXiv), jamais résumé, communiqué, dépôt de l'auteur seuls. Toujours le contenu.
Page disparue ou modifiée : Wayback Machine, Common Crawl, archives nationales, captures publiques, sites, blogs, enregistrements en ligne.
Formats : PDF, tableur, vidéo et sous-titres, podcast, carte, base interrogeable.

SITES OBLIGATOIRES
Google : Search Console pour les rangs des sites de la personne, Google Actualités en RSS, Trends, YouTube par flux et API, Books, Scholar par OpenAlex et Crossref. Pour les rangs d'un nom tiers, chercher les accès officiels en vigueur et les jeux de données ouverts ; nommer la source de chaque rang.
Reddit : API officielle avec l'accès gratuit de la personne, flux, jeux de données et archives publiques autorisés.
Bing, Google, DuckDuckGo, Brave, Mojeek, Marginalia, Common Crawl, index ouverts.
Instagram, Facebook, Threads, TikTok, X, LinkedIn, Pinterest, Quora, Bluesky, Mastodon, Telegram public, Discord public, Reddit.
Vimeo, Twitch, Spotify, SoundCloud, Bandcamp, Last.fm, Genius, Discogs, Rate Your Music, MusicBrainz, ListenBrainz, Sputnikmusic ainsi que toute curation, tout agrégateur, tout service en lien avec la production culturelle ou sa diffusion multimédia ou sa critique en ligne.
IMDb, Letterboxd, Goodreads, BoardGameGeek, Etsy, Amazon, eBay, Leboncoin, Booking, Airbnb, Tripadvisor, Glassdoor, presse, universités, administrations.
Pour chacun : au moins trois voies éprouvées, ou la preuve datée des essais.

CLÉS GRATUITES
L'outil marche d'abord sans clé. Quand un accès officiel gratuit exige une clé, il l'accepte en option, rangée dans les secrets GitHub. Il la demande une seule fois, avec le lien exact.

VALIDATION HUMAINE UNIQUE
L'outil rassemble toutes ses demandes de validation en une seule, présentée au tout premier lancement, avant le moindre travail. Elle énonce en une page ce que la personne autorise : lire les sources publiques, chercher et lancer les programmes libres en conteneur jetable, garder les chemins appris, publier les résultats, utiliser les clés gratuites qu'elle fournit. La personne valide une fois. L'outil enregistre cet accord et s'y réfère à chaque étude, sans rien redemander.
Avant une étude longue, l'outil dresse d'emblée la liste complète de ses besoins et la compare à l'accord. Ce qui entre dans l'accord s'exécute. Ce qui en sort est laissé de côté, noté au journal, et le travail continue par une autre voie.
L'accord reste révocable à tout moment. Il s'élargit seulement par une nouvelle validation de la personne. Achat, envoi de message, publication en son nom, suppression et mot de passe restent hors de l'accord.

PROGRAMMES TIERS
Chaque programme tourne dans un conteneur jetable : zéro secret, zéro accès à la machine, durée, mémoire et disque limités, version figée. Respecter et citer les licences.

ÉTUDES
Comprendre la phrase, fixer sujet et angles, chercher, lire, recouper sur des sources indépendantes, repérer les trous, relancer une tournée par trou. Rendre : réponse, tableau, sources, dates, CSV et JSON. Audit SEO/GEO : rangs, fiches dans les bases, comptes, tiers, état technique des sites, corrections par importance.

LIMITES
Passer par des voies publiques, officielles ou autorisées. Contourner les CAPTCHA, donner une identité de prolongement d'humain à l'œuvre, écarter les identifiants et les clés d'autrui. Refuser toute donnée privée dans un dépôt public. Zéro résultat inventé. Le journal des essais va dans un fichier, hors de la réponse. Il sert de base de travail à chaque nouvelle enquête, pour que le programme de surpasse dans ses champs de possibilité à chaque reprise. De façon apprenante infinie. Le programme, de tous des apprentissages, livre des versions abouties.

PREUVE
Composer un banc de 200 pages réparties sur tous les blocages et sites ci-dessus, et 30 travaux entiers. Le rejouer trois fois, à trois moments différents. Mesurer contenu exact, durée médiane, mémoire, coût. Comparer à TinyFish et à Obscura. Publier les chiffres, échecs provisoires compris.
Livrer quand BrowRhogo dépasse les deux autres en réussite, égale Obscura en mémoire sur une page simple, passe sous la durée médiane de TinyFish, coûte zéro et varie de moins de 3 points d'un passage à l'autre.

MÉTHODE
Mesurer, corriger la plus grosse cause d'échec, tester, mettre en ligne, mesurer encore, tester en itération continue, trouver d'autres solutions.