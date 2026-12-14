# La méthode du sourcing

Comment trouver, qualifier, proposer et suivre des sources : critères, méthode, pièges. Le déroulé
d'un passage est dans `PROMPT.md`, l'API et les primitives dans `outils.md`. Ce document se lit
avant chaque passage. Ce qu'un passage apprend qui reste vrai, il le propose dans son message, et
Thomas l'écrit ici ; ce qu'il a fait n'y va pas (« La trace d'un passage »).

Une source se cherche parfois pour un bot (les comptes d'un métier pour le bot qui le suit), mais
elle sert ensuite tout le système. Le propriétaire fixe ce qu'est la qualité ; l'agent propose, agit
par l'API du catalogue et mesure.

## Ce qu'est une bonne source

Une source donne un signal propre si elle :

- partage des liens, régulièrement : sans lien, pas de document ;
- pointe vers des analyses, des opinions sourcées, de la vulgarisation de qualité, des blogs, des
  carnets de recherche, des rapports, plutôt que vers les grands médias ou un fil d'actualité ;
- a un goût reconnaissable, qui rend ses co-partages informatifs ;
- n'est pas militante (mobilisation, pamphlet) ; la désinformation, la mouvance, le spam et la
  faible qualité s'excluent (`excluded_reason` `disinformation`, `fringe`, `spam` ou
  `low_quality`) ;
- est active ce mois-ci.

Un site qui publie bien mais dont le compte social partage peu se suit par son flux RSS.

La liste de référence (`reference/domains.txt`) ne contient pas de domaines militants : ils
attiraient des comptes militants parmi les sources de confiance. Les relais servent surtout à
découvrir des domaines, que le propriétaire valide avant de les ajouter à la référence
(`candidates.txt`) ; comme filtre de documents, ils sont bruités.

## Les bots, une direction

Un bot donne au sourcing un sujet et des langues, pas un jugement de qualité.

- Le nom d'un bot ne dit pas sa ligne (un bot nommé d'un sigle peut suivre tout autre chose que
  l'entreprise du même nom) : lire ses MATCH et ses `langs` avant de sourcer pour lui (une source
  anglaise n'atteint pas un bot en français seul).
- Une source n'a de lecteur que dans les langues des bots : si tous les bots actifs sont en français
  et en anglais, une source en portugais, en allemand ou en arabe n'en atteint aucun. Vérifier les
  `langs` des bots avant de l'ajouter : la liste (`GET /api/bots`) ne les rend pas, la fiche (`GET
  /api/bots/<id>`) si.
- Les clients entraînent souvent mal leurs bots : leurs samples et leurs lettres disent leur sujet,
  pas la qualité d'un producteur, et ne servent pas de curateur. Un domaine de leurs MATCH est un
  candidat à qualifier comme un autre : des clients marquent MATCH des agrégateurs à fort débit.
- Des centaines de samples créés dans la même seconde sont une copie, un import ou une
  initialisation, pas autant de décisions. Quelques MATCH sur les pages d'accueil ou d'actualités de
  sites, marqués en une minute, demandent au contraire à suivre ces sites.
- Ajouter des sources ne corrige pas une ligne mal apprise : elle se corrige par les samples, hors
  du sourcing.

## Les sources

On cherche des sources de qualité, et des sources de qualité qui en font trouver d'autres. Les mots
de la méthode :

- un *producteur* publie ce qu'il écrit ; une *source* est ce que la collecte suit (un flux, une
  page, un compte) ;
- un *curateur* n'est pas un genre mais un rôle : toute source de qualité dont on lit les citations
  pour trouver d'autres sources (une revue de liens, un blog d'essais, une institution, un compte
  social), en deux commandes ;
- son *sillage* est ce qu'il cite et que nous ne suivons pas encore ;
- un *candidat* est un domaine ou un compte du sillage, à qualifier avant d'être ajouté.

### Trouver des candidats

**Par les meilleures sources.** Partir des meilleures sources actuelles, mesurées sur nos propres
partages (diversité des domaines, part des grands médias) ; lire leurs abonnements ; garder les
comptes suivis par plusieurs ; lire les publications récentes de chaque candidat (activité sur 30
jours, liens, domaines distincts, part des grands médias, langue).

**Par un curateur et son sillage.** Le rendement d'un sillage dépend de ce que cite le curateur, pas
de son genre : une revue de liens (une veille, une newsletter comme les TLDR, une bibliographie
commentée) en rend le plus ; un producteur qui cite peu rend un sillage maigre (une lettre
d'essais : 82 liens en un an, aucun domaine cité deux fois), mais le passage qui le sille le
qualifie lui-même, et ses publications voisines. `wake.py` compte les domaines cités, retire ceux
qu'une source suit déjà, les grands médias, les ignorés et les rejetés, et dit combien de nos
partageurs les citent déjà. Les liens viennent de nos documents quand nous suivons déjà le curateur
lien par lien (une source `web`, un compte social, un flux dont chaque entrée pointe ailleurs) ;
sinon `entries.py` lit ceux de ses entrées (un flux, un plan du site, WordPress) et `links.py` ceux
d'une page : une revue publiée en billets (le billet nous arrive par son flux, pas ses liens), une
newsletter pas encore suivie, lue dans ses archives. Les curateurs déclarés, avec leur recette, sont
dans `curateurs.md`. Le sillage d'un curateur contient souvent d'autres curateurs (une veille
hebdomadaire, un blog de liens commentés) : chacun s'ajoute comme source, puis se sille à son tour.

**Par ceux qui partagent le sillage.** Les domaines de qualité qu'un sillage révèle désignent à leur
tour des comptes : ceux qui les partagent, sans être attachés à aucun. `sharers.py` cherche sur
Bluesky qui partage chacun d'eux et garde les comptes qui en partagent plusieurs ;
`bsky_accounts.py` juge ensuite chacun (activité, diversité des domaines, part des grands médias).
Le haut de la liste est fait de robots (les miroirs de Hacker News, les ponts `brid.gy`) qui
partagent tout : ce sont des agrégateurs, pas des curateurs.

Restent à juger à la main :

- un lien n'est pas un producteur : sponsor (une newsletter vend des liens : salons, livres blancs,
  tarifs ; le blog d'une newsletter peut ne publier que des billets sponsorisés), agrégateur
  (threadreaderapp, GitHub, arXiv), dépôt, documentation, outil, affiliation, blogroll répété ;
- un domaine absent du catalogue n'est pas une source absente : chercher par nom, sous-domaine,
  ancien domaine (Brain Pickings est devenu The Marginalian) ; `wake.py` marque `~` un nom déjà
  présent dans un identifiant ;
- un bon article ne fait pas un bon canal : qualifier le canal actuel du producteur sur trois textes
  récents, pas sur le texte cité ; un proche du curateur (même auteur, même éditeur) n'est pas une
  corroboration ;
- chaque refus, domaine ou compte, se note avec sa raison dans `reference/rejected.txt`, pour ne pas
  le rejuger.

Une bibliographie commentée ou une veille de praticien rend deux à cinq producteurs absents du
catalogue, un carnet de liens commentés davantage (Michael Tsai : neuf blogs sur vingt candidats) ;
un agrégateur volumineux (1 500 liens, 400 domaines) rend surtout des médias déjà suivis. Un sillage
lu sur un an mène souvent à des producteurs arrêtés (le blog d'un expert en sécurité : sept
candidats sur vingt, des Substack surtout) : la date du dernier texte se lit en premier. Les liens
d'un curateur francophone sont souvent en anglais. Les comptes sociaux d'un auteur qui cite beaucoup
renvoient surtout à ses propres billets : son sillage est dans son carnet de liens, quand il en
tient un, et les `via` de ce carnet désignent d'autres curateurs. Un blog d'institution renvoie
surtout à sa maison (l'Insee : plus de la moitié de ses liens), le reste à des pairs publics dont
les sites ont rarement un flux sain. Un carnet éclectique rend ses producteurs dans la longue
traîne, les domaines cités une seule fois (`wake.py --min 1`), pas dans le haut de la liste, fait de
presse et de boutiques. Une veille qui commente la recherche cite surtout des livres et des revues
savantes, qui ne se suivent pas : ses producteurs sont les blogs et les lettres de leurs auteurs. Le
goût d'un curateur se lit dans le haut de son sillage : quand il est militant, ses producteurs
utiles (revues, enquête) sont plus bas ; le sillage d'un curateur engagé se trie plus qu'il ne se
prend. Celui d'un économiste anglophone (Marginal Revolution) mène aux newsletters de ses pairs, sur
Substack pour la plupart : leur flux est `<auteur>.substack.com/feed`, et un domaine de plateforme
se juge par son auteur. Le blog d'un chercheur tenu depuis longtemps a un sillage académique et
vieilli (pages de labos, conférences, articles, carnets de pairs arrêtés), dont quelques pairs
encore actifs sont les producteurs. Une autorité technique (le CERT-FR) cite des bulletins
d'éditeurs et des CVE, pas des producteurs : son sillage est vide pour nous, sa valeur est dans ses
propres textes.

**Par les listes de producteurs.** Un registre ou un annuaire a déjà trié par site : on passe du
domaine au flux (`rss.py`) sans sillage. La liste CPPAP du ministère de la Culture (data.gouv) tient
les services de presse en ligne reconnus ; qualifiée IPG, une entrée est de l'information générale,
sinon de la presse thématique, la plus utile aux bots des clients (sujets B2B), mêlée de people, de
sport, de local et de lettres boursières : trier sur les sujets des bots (`GET /api/bots`), pas sur
le volume de partages, qui fait remonter le people. La presse professionnelle payante n'a souvent
pas de flux : deux titres sur trois. Les autres listes (Wikidata, `P1019` le flux d'un média ; les
recommandations Substack ; les *starter packs* Bluesky) restent à essayer.

**Par les canons.** Un *canon* est une URL que de nouvelles personnes continuent de partager pendant
des mois ; les canons découvrent des producteurs, ils ne filtrent pas des documents.

**Par les requêtes** (la recherche d'actualités). Une requête s'essaie par le RSS public de Google
News : ça sert à la reformuler et à découvrir des domaines, pas à mesurer ce que rendra le
collecteur, qui ne cherche que sur 24 heures ; zéro résultat ne prouve pas l'absence de
publications. Le budget de la recherche d'actualités cherche chaque requête à peu près une fois par
jour, un appel quel que soit ce qu'elle rend : en retirer sans en ajouter fait chercher deux fois
les autres sur la même fenêtre, pour des doublons. Ce qui rend le plus par appel est un mot français
qui nomme un thème (`rse`, `transition`, `hydrogène`, `numérique`) : chacun sert des dizaines de
bots. Un mot polysémique ramène la météo, le sport et les villes homonymes (`demain`, `temps`,
`sens`) ; un mot anglais ramène la presse locale américaine (`green`, `city`, `success`), et cherché
en français, du spam (`analysis`). Une intention étroite (`(réemploi OR réparabilité) (industrie OR
fabrication OR matériaux)`) sert un bot précis, mais rend souvent zéro sur 24 heures ;
`site:domaine` seul ramène navigation, offres d'emploi, agendas et archives datées du jour,
`site:domaine/chemin-des-actualités` est plus précis. Une requête se juge à ce que les bots en font
(`query_yield.py`), pas à ce qu'elle trouve. Une recherche rend une page, une dizaine d'articles du
dernier jour par pertinence, et une requête large plafonne là : la plupart des requêtes rendent de
10 à 19 articles sur quelques jours, très peu plus de 20. Élargir la fenêtre au-delà du dernier jour
rendrait d'autres articles à la place, plus vieux et en partie déjà vus. Pas de requête pour un site
qui a un flux valide, pas de quota par bot : le budget des requêtes est partagé.

### Qualifier un candidat

On juge d'abord le producteur, puis ses canaux. Un producteur de qualité a souvent plusieurs
canaux : un flux, une page qui liste ses textes, un compte social qui partage aussi ceux des autres.
Il ne s'écarte faute de canal qu'après les avoir tous essayés, et ce refus se revérifie :
darioamodei.com, sans flux, se suit en page ; le compte Bluesky d'un chercheur dont le blog est
suivi apporte ses entretiens et ce qu'il recommande. Un canal mort (flux arrêté, compte muet) ne
condamne pas les autres.

**Un flux** (`rss.py`) : le lire en entier, vérifier qu'il est bien formé et qu'il publie encore.

- Un flux à fort débit sans goût (fil de communiqués, agrégateur qui recopie, portail de dépêches)
  noie le reste : un passage a ajouté un fil de communiqués boursiers, des milliers de documents par
  semaine, exclu ensuite en `spam`. Compter les entrées par jour avant de proposer.
- Un flux valide peut être vide, ne tenir que « Hello world » (le site a quitté WordPress) ou
  s'arrêter en 2023 quand le site publie ; un flux de catégorie rend souvent les entrées du flux
  racine ; un flux de mille entrées est une archive : compter celles des trente derniers jours.
- Un flux vit souvent ailleurs que son site (feedburner, feeds.hbr.org, prismamediadigital pour HBR
  France, moneyvox pour cbanque) : comparer ses hôtes au catalogue avant de le croire absent ;
  `propose.py` répond `existing` sans rien créer.
- Un site sans flux annoncé se vérifie avant d'être dit sans flux : l'autodécouverte (`<link
  rel="alternate" type="application/rss+xml">`), les chemins usuels (`/feed`, `/rss`, `/rss.xml`),
  la page « flux RSS » du site. Squarespace donne un flux par collection (`/articles?format=rss`),
  pas à la racine. Un chemin deviné qui répond 404, 403 ou du HTML ne prouve ni l'absence de flux ni
  l'inactivité. Le blog d'un site personnel vit souvent sous un chemin que l'accueil lie
  (jesperjuul.net/ludologist/) : `rss.py` sur ce chemin, pas sur la racine. Une page qui pose un
  cookie puis se recharge (lehollandaisvolant.net) cache ses `<link>` ; le flux, lui, répond souvent
  directement (`/rss.php`).
- Jamais de flux de commentaires (`/comments/feed`). Un site WordPress peut annoncer d'abord un flux
  de podcasts (Next : `/feed/mp3/`) : prendre le flux complet.
- Un blanc avant la déclaration XML ou des octets après la racine font refuser le flux par un
  parseur strict.
- Un 403 a trois causes. L'agent par défaut d'un outil (`curl/`, `Python-urllib`, un `Mozilla/5.0`
  nu) est refusé par des sites qui servent tout autre agent (Dans les algorithmes, le Framablog,
  Arts & Letters Daily) : les primitives partagent l'agent nommé de `rss.py` (`Mozilla/5.0 (<nom>;
  feed check)`), et un `curl` à la main le prend par `-A`. Un défi Cloudflare en JavaScript
  (`cf-mitigated: challenge`, que les primitives nomment) arrête tout client HTTP, Superfeedr et la
  collecte compris : openai.com, l'OCDE, l'IRENA, Légifrance ; leur flux répond souvent
  (`openai.com/news/rss.xml`), sinon ils ne se suivent que par ceux qui les partagent, ou leurs
  pages par Firecrawl. Le CDN d'Automattic (`server-timing: a8c-cdn`, un cookie `_hcc`, « Checking
  your browser… » en 403) peut fermer tout un site, flux compris, à tout agent, même après des
  semaines de suivi en `page`. Une source `page` qui échoue soudain par « lists no link matching »
  lit souvent un tel défi, et non un balisage changé. Anubis (l'ANACT) fait l'inverse : il répond
  200 avec une page de défi aux seuls agents qui contiennent « Mozilla », le nôtre et celui des
  sources `page` compris, et laisse passer Superfeedr ; les primitives et l'aperçu des pages le
  nomment. Un refus passager après une rafale de requêtes (Orient XXI, la DREES derrière F5) se
  revérifie plus tard avant d'être cru. Un 403 ne prouve pas non plus que la collecte échoue : le
  flux de Carbon Brief refuse nos primitives et produit pour Superfeedr ; quand le flux est déjà au
  catalogue, son `last_content_at` tranche. Imiter un navigateur de plus près ne sert pas : on
  verrait ce que Flint ne verra pas.

**Une page**, pour un site qui n'a vraiment pas de flux (`type: page`, l'URL d'une page qui liste
ses articles) : l'accueil quand il liste les articles, sinon chaque rubrique (`/news`, `/research`),
une source par page. Les articles doivent déclarer leur date de publication ; un `url_pattern`
(expression régulière sur l'URL des liens, `/research/`) écarte le menu et les autres rubriques.
L'aperçu des pages, un outil du produit sur le poste de Thomas, montre ce qu'un passage publierait ;
« 0 article » veut souvent dire rien depuis deux jours, `--days 30` et le compte des liens datés
tranchent (l'INRS, jugé à tort illisible). Le `url_pattern` décide souvent de tout : sur la page des
publications de l'Ifri, 2 liens datés sur 30 sans lui, 8 sur 8 avec. Une page fabrique de faux
articles quand ses liens mènent à des pages génériques datées par leur modification (la BCEAO :
organigramme, recrutement) ou quand elle ne montre que des articles mis en avant, vieux de plusieurs
mois (l'ACLED). Une page qui ne date ses articles que dans le texte visible, sans métadonnée (le
NCDC nigérian), ne se suit pas : l'aperçu les compte non datés. Une page fixe qui ne liste que des
PDF sans date (les enquêtes du CEVIPOF) non plus : le producteur s'y suit par son compte social, qui
annonce chaque publication. Une page de liste dont l'URL porte des filtres (`?f[0]=…`) se règle par
un `url_pattern` ancré (`$`) et un lookahead négatif qui écarte la liste elle-même. Une page qui ne
liste aucun lien sans JavaScript ne se suit pas ainsi. Un plan du site (sitemap) n'est pas une
source : ses dates sont des modifications ; il sert à lire les entrées d'un curateur (`entries.py`),
pas à collecter un producteur, qui se suit par son flux, une page datée ou son compte. Une source
`web` est réservée aux listes de liens qui ont un scraper dédié dans la collecte. Reddit ne se
collecte plus : il a fermé ses flux RSS le 13 novembre 2026 et ferme son API publique en mars 2027,
sauf contrat commercial ; ses relais (lemmit.online, les bots Mastodon) sont arrêtés. Lemmy, son
équivalent fédéré, est écarté : un public plus petit et plus orienté, et des flux dont chaque entrée
mène à la discussion, l'article n'étant que dans `enclosure`.

**Un compte social** se suit s'il est lié depuis le site officiel du producteur ou si son handle est
son domaine (l'enregistrement `_atproto` le prouve) ; ni le nom, ni la biographie, ni un lien de
partage (`intent/compose`) ne suffisent, les homonymes sont fréquents (INRS québécois, AFT syndicat
américain). Un compte qui ne fait que relayer le flux RSS, ou ne partage que des liens `dlvr.it`
(Next, JournalismUK) : le RSS suffit. Le compte d'un auteur qui partage aussi d'autres liens que les
siens se juge sur ceux-là, pas sur la part de son blog. Pour une institution sans flux ni page
datée, son compte au nom de domaine est souvent le seul canal collectable (l'AIE, Ember, l'OMS,
Santé publique France, le Nuffield Trust) ; il partage par des raccourcisseurs (`iea.li`, `buff.ly`,
`bit.ly`) que la collecte suit, mais que `bsky_accounts.py` compte parmi les ignorés : il
sous-estime ces comptes, dont les liens se lisent à la main. Le handle peut être un sous-domaine
(`enb.iisd.org` pour l'Earth Negotiations Bulletin) : essayer `resolveHandle` sur le sous-domaine du
site, pas seulement sur le domaine racine. Bluesky : `public.api.bsky.app` répond 403 à la recherche
de publications, `api.bsky.app` l'accepte sans compte, avec un filtre par domaine ; les abonnements
(`getFollows`) et les fils (`getAuthorFeed`) restent ouverts, sans crawl large. Un lien Bluesky est
dans le texte (`facets`) ou dans la carte (`embed`) : le collecteur lit les deux, un outil qui n'en
lit qu'un voit un curateur sans liens. La recherche Mastodon ne voit que les instances interrogées.

### Proposer et suivre

Proposer par `propose.py` (`POST /api/sources`, 20 au plus par lot) : la source porte le tag
`sourcing:auto` et `created_by`, le compte de la clé (`GET /api/sources?created_by=me`).

- `description` est limitée à 1 024 caractères : au-delà, la source revient dans `invalid` et les
  autres du lot sont créées. Après une erreur réseau, relire le catalogue avant de relancer, ne pas
  supposer absence ou création.
- Un flux valide peut revenir dans `invalid` avec « Superfeedr refused the feed » : le reproposer
  plus tard. Un abonnement accepté ne prouve pas l'ingestion : quelques jours après, relire
  `last_content_at` (`last_checked_at` pour une page) et les documents arrivés (texte, date,
  langue).
- `GET /api/sources` rend un schéma minimal (id, type, identifiant, exclusion), sauf avec
  `?created_by=me`, qui rend aussi `created_at`, `last_content_at`, `description` et `tags` : relire
  la fiche de la source pour ses `stats`.
- Exclure une source coupe son flux, pas son domaine (il revient par la recherche d'actualités), ni
  ses documents déjà dans la recherche, les recommandations des bots et les samples.

### Écarter un producteur pourri

Une ferme de contenu, un fil de communiqués, une satire, une désinformation : on écarte le domaine,
sous-domaines compris (`POST /api/blocked_domains`), quel que soit le chemin par lequel il arrive
(une requête, un de nos flux, des comptes). C'est le passage du jeudi qui l'écarte, parmi les
candidats de `rotten.py candidates` ; un passage qui en croise un ailleurs (un MATCH, un sillage) le
propose dans son message, avec le domaine, le motif et ce qu'il a lu. Quand il n'arrive que par
notre flux, exclure aussi la source (`low_quality`, `spam`) n'épargne que sa collecte : Thomas le
décide sur le message (un même flux est parfois suivi deux fois). L'export suivant marque
`authorized` à faux sur les sept derniers jours, et les recommandations, les éditions et la
recherche l'écartent ; les jours plus anciens gardent leur valeur. `GET /api/blocked_domains` dit ce
qui l'est déjà. Un fil de communiqués de la recherche (newswise.com, comme phys.org) reste sain ;
une reprise d'autres sites, même attribuée, s'écarte en `low_quality`.

Les candidats viennent du volume : les fermes publient de 4 à 30 articles par jour et se tiennent
loin dans le classement des domaines par volume, sous les grands médias. `rotten.py candidates` les
lit par l'API, au passage de la routine (les plus partagés de la semaine, pas encore jugés, avec
leurs exemples). Sur le poste, `rotten.py volume` et `judge` font une passe plus large par l'API
Decisions d'OpenAI : quelques centaines de domaines en quelques minutes, pour quelques centimes,
chaque mois. Les DONT_MATCH récents et les recommandations des bots en donnent d'autres, plus
bruités : presque tous les DONT_MATCH sont de bons sites hors sujet.

Deux `predicate` séparent : `press_release` et `generated`, « generic sentences, no named sources,
no detail that could only come from someone who checked » (0,1 sur next.ink et le Guardian, 0,6 à
0,9 sur une ferme, en moyenne sur six corps) ; des témoins connus, bons et mauvais, passent avec les
candidats. `satire` ne sert pas : il monte à 0,8 et plus sur tout texte ironique ou d'opinion
(Citation Needed, Village de la Justice, Motley Fool). La presse spécialisée B2B (satellites,
quantique, fusions-acquisitions derrière paywall) monte aussi en `generated` : un domaine signalé
sur trois seulement est une ferme, et chaque signalé se relit sur ses titres avant d'être exclu. Un
tiers à la moitié des domaines refusent la lecture (403, paywall) et restent sans verdict.

## Lire et mesurer

- Un partage (`/api/shares/<date>`) date le partage, pas la publication : un article de 2016 partagé
  aujourd'hui y est du jour. Seule la page (ses métadonnées) donne la date réelle : le `pubDate`
  d'un flux peut être une mise à jour, ou différer de la page de plusieurs mois.
- Firecrawl (sur le poste, `firecrawl scrape <url> --only-main-content -f markdown` ; dans le cloud,
  le connecteur `firecrawl_scrape`), un crédit par page, lit une page que le HTTP simple n'obtient
  pas ; `-f links --json` donne ses métadonnées, dont `article:published_time`. Moins de 300 mots de
  texte : une brève ou une page fermée. Ce qui se sait d'un domaine (fermé, illisible) se note une
  fois, pour ne pas repayer.
- Paywalls : le FT (souvent un teaser, parfois le texte entier), AOC (le chapeau seul), 404 Media
  (inscription gratuite, environ 100 mots sans elle). Firecrawl refuse The Atlantic. Substack dit
  l'accès dans les métadonnées de la page (`audience: everyone` ou `only_paid`) ; Ghost, par la
  classe de l'article (`post-access-paid`), pas par une chaîne : son CSS contient
  `gh-post-upgrade-cta` même sans barrière.
- Un lien vers `static.klipy.com` ou `media.tenor.com` est un GIF, pas un document.
- L'attribution aux requêtes dans les exports est censurée : `query` garde la première ligne d'un
  `(id, sharer)` sur sept jours, et Google News et le RSS du domaine partagent le même
  pseudo-compte. Les lignes d'une requête ne comptent donc ni ses appels ni tous ses résultats, et
  ne prouvent pas son exclusivité ; son apport marginal se mesure par une trace avant dédoublonnage
  ou par une observation avant et après retrait.

## La trace d'un passage

Ce qu'un passage a fait est en production, et se relit par l'API : une source porte sa `description`
(le pourquoi), `created_by`, le tag `sourcing:auto` et `excluded_reason`. Ce qui reste à juger se
retrouve par une requête, pas par une liste : les sources `sourcing:auto` encore collectées, avec
leur `last_content_at` et leurs statistiques. Ce qu'un passage apprend qui reste vrai va ici, un
défaut du système dans la liste des dettes de Thomas.
