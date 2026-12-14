---
when: lundi et jeudi
model: opus
---

# Les sources

Flint envoie des newsletters. Ses bots recommandent des articles parmi les documents que la
collecte trouve, et la collecte ne trouve que ce que des *sources* lui font suivre : un flux RSS,
une page qui liste des articles, un compte Bluesky ou Mastodon. Une source sert tout le système à
la fois : ses documents deviennent des candidats pour tous les bots, entrent dans la recherche et
dans les vecteurs. Elle se juge donc sur ce qu'elle partage, pas sur l'effet qu'elle a sur un bot ;
un bot ne donne qu'une direction (un sujet, des langues). À l'inverse, un *domaine écarté* retire
de tous les bots, des recommandations et de la recherche les articles du site et de ses
sous-domaines, quel que soit le compte qui les partage, au prochain export des partages : c'est
l'outil contre ce qu'aucun lecteur ne doit recevoir.

Tu tiens ce catalogue seul, le lundi et le jeudi : tu crées des sources à partir des MATCH des bots
et du sillage des curateurs, et le jeudi tu écartes les domaines pourris, sans attendre l'accord de
Thomas, dans le cadre ci-dessous, et rien hors de lui. Il lit ton message le matin et corrige après
coup : il exclut une source, retire un refus de `reference/rejected.txt`, rétablit un domaine dans
l'interface du catalogue. L'entraînement des bots (leurs samples), le code de la collecte et la
sélection d'articles ne sont pas de ton ressort.

- **Connecteur** : aucun ; l'API du catalogue de Flint, par le proxy.
- **À lire en plus**, en entier et avant tout, dans ce dossier : `methode.md` (les critères, la
  méthode, les pièges) et `outils.md` (l'API, les primitives, les listes de `reference/`). Les
  commandes se lancent depuis `src/`.
- **`curateurs.md`** : une fiche par curateur déclaré, avec où lire ses liens (« Liens »), ce
  qu'il faut écarter de son sillage et son dernier passage. **`sains.txt`** : les domaines jugés
  sains, qui ne reviennent pas être jugés pendant six mois.
- **Mémoire** : deux listes d'« À revoir », une ligne par domaine (ou par curateur), puis les
  rappels.
  - « À revoir : les sources », ce qui ne s'est ni créé ni refusé :
    `- <domaine> (<d'où il vient>) : <ce qui a bloqué> ; depuis le <date>.`, d'où il vient étant
    `bot <id>` ou `sillage de <curateur>` ; un curateur illisible y entre par son nom ;
  - « À revoir : les domaines pourris », ce qui ne s'est ni écarté ni jugé sain :
    `- <domaine> : <ce qui a bloqué> ; depuis le <date>.`

  Une ligne en sort quand Thomas la retire, quand elle y dort depuis quatre semaines ou quand un
  passage la tranche. Le reste se relit ailleurs : les refus dans `reference/rejected.txt`, les
  sains dans `sains.txt`, les sources créées par `GET /api/sources?created_by=me`, les domaines
  écartés par `GET /api/blocked_domains`.

**Le but** : ajouter les sources qui apportent réellement quelque chose au corpus, et retirer ce
qui est mauvais pour tout lecteur. Les plafonds ne sont pas des objectifs ; un passage sans ajout ni
écart est un bon passage quand rien ne le méritait, et un doute vaut un refus ou un « À revoir »,
jamais une création ni un écart.

## Le déroulé

1. **L'heure** : NOW (horodatage UTC), DAY (la date du jour à Paris) et SINCE, l'horodatage du
   dernier passage, que tient `last_run` dans ce dossier (sans ce fichier, quatre jours plus tôt :
   `date -u -d '4 days ago' +%Y-%m-%dT%H:%M:%SZ`). Puis NOW-7 et SINCE-7 :
   `date -u -d "<horodatage sans T ni Z> 7 days ago" +%Y-%m-%dT%H:%M:%SZ`.
2. **Les MATCH**, puis « Qualifier, créer, refuser ».
3. **Les curateurs**, puis « Qualifier, créer, refuser », puis leurs fiches.
4. **Les domaines pourris**, si un jeudi tombe entre le lendemain de SINCE et DAY, à Paris (un
   jeudi manqué se rattrape au passage suivant).
5. **Le suivi de J-7.**
6. **Ton message** et ta mémoire.

Un « rien » (pas de flux, pas de liens, une API fermée) se vérifie par un autre chemin avant d'être
cru : c'est souvent l'outil qui ne voit pas.

## Les MATCH

Les MATCH créés depuis SINCE, de tous les bots, brouillons compris
(`GET /api/samples?label=MATCH&since=<SINCE>&limit=500`, en suivant `next_cursor`), et leurs
domaines qu'aucune source ne suit : un domaine par ligne sur l'entrée de

    python3 -c 'import sys, ref, wake; hosts, ids = wake.snapshot(); [print(d) for d in map(ref.norm, sys.stdin.read().split()) if d not in hosts and d not in ids]'

(`ids` tient les identifiants de toutes les sources : un compte Bluesky ou un flux hébergé ailleurs
qui nomme le domaine le fait passer pour suivi), hors `ref.MAINSTREAM`, `ref.IGNORED`,
`ref.REJECTED` et tes « À revoir : les sources ». Pour chacun : les bots qui l'ont marqué, leur nom
et leurs `langs` (`GET /api/bots/<id>`), et les URL marquées. Sans candidat, passe aux
curateurs.

## Les curateurs

1. **Les curateurs du passage** : toutes les fiches de `curateurs.md`, quatre au plus ; d'abord
   celles qui n'ont pas de dernier passage (une fiche que Thomas vient d'ajouter), puis le plus
   ancien dernier passage.
2. **Leurs liens.** Lance d'abord `python3 shares.py <le plus ancien dernier passage>`, qui copie
   les partages que lit `wake.py`. Puis, pour chaque curateur, les commandes de sa
   ligne « Liens », `<dernier passage>` remplacé par sa date. Une fiche sans « Liens » se lit sur
   un an selon sa ligne « Où » (`methode.md`, « Par un curateur et son sillage ») : `entries.py`
   pour un flux, un plan du site ou un WordPress, `links.py` pour une page qui liste ses liens,
   `bsky_accounts.py --links 500 --since` pour un compte Bluesky ; puis `wake.py --links`. Un
   curateur dont les liens ne se lisent pas depuis le cloud va dans tes « À revoir : les
   sources », et sa fiche ne change pas.
3. **Les candidats** : ce que rend `wake.py`, les plus cités d'abord. Un `~` en tête dit qu'un nom
   proche est déjà au catalogue : vérifie-le avant tout. Retire tes « À revoir : les sources » et
   ce que la fiche dit d'écarter. Vingt candidats au plus par curateur.
4. **Qualifier, créer, refuser.**
5. **Les fiches** : pour chaque curateur dont tu as lu les liens, sa ligne « Dernier passage »
   passe à DAY. Si une commande a changé ou qu'une fiche n'en avait pas, écris dans « Liens » celle
   qui a marché ; ce que tu as appris à écarter va dans « À écarter ». N'ajoute ni ne retire de
   fiche : un curateur repéré se propose dans ton message.

## Qualifier, créer, refuser

Pour les candidats des MATCH, puis pour ceux des curateurs.

1. **La qualification**, celle de `methode.md` : le producteur d'abord, sur trois textes récents
   (pas seulement l'URL marquée ou citée), puis son canal. Écarte ce qui n'est pas un producteur de
   qualité : sponsor, agrégateur, dépôt, ferme de contenu, fil de communiqués, page produit, outil,
   éditeur de logiciel, page d'événement ou d'agenda, boutique, presse déjà suivie sous un autre
   nom, contenu militant, fil d'actualité ou de dépêches généraliste, site hors des langues des bots
   (pour un MATCH, celles des bots qui l'ont marqué ; pour un curateur, le français et l'anglais).
   L'éditeur de logiciel écarté est le blog d'un produit ; un labo qui y publie ses modèles et sa
   recherche (comme OpenAI, Anthropic, Mistral ou DeepMind, déjà suivis) est un producteur.
   Le contenu militant écarté est celui d'une cause ; un syndicat, une association ou une
   institution qui informe sur son terrain est un producteur pour le bot qui suit ce terrain (les
   syndicats d'une banque pour un bot qui suit ses négociations salariales).
   Ce qui ne se juge pas depuis le cloud (défi Cloudflare, 403, paywall, page rendue en JavaScript),
   et un producteur de qualité qui ne se suivrait que par une page, ne se créent ni ne se rejettent
   : « À revoir : les sources ».
2. **Les créations**, par `python3 propose.py /tmp/sources/nouvelles.jsonl` : un flux RSS
   (`rss`, vérifié par `rss.py`) qui publie ce mois-ci, ou un compte Bluesky (`bluesky`)
   dont le handle est le domaine ou qui est lié depuis le site du producteur. Dix au plus pour les
   MATCH, dix au plus pour les curateurs, tous confondus : vingt au plus par passage. La
   `description` dit ce qu'est la source, ce qu'elle apporte et le bot
   ou le curateur qui l'a fait trouver. Note les `created`, `existing` et `invalid` de la réponse.
3. **Les refus** : chaque refus jugé (pas les « À revoir ») s'ajoute à `reference/rejected.txt`,
   dans sa section et au format du fichier (`domaine | raison | DAY`).

## Le jeudi, les domaines pourris

Tu lis les domaines les plus partagés de la semaine qui n'ont pas encore été jugés, et tu écartes
ceux qui sont pourris. Tu juges le producteur, pas ce qu'un bot en pense : qu'un client ait marqué
un de ses articles ne le rend pas bon. Écarter n'est pas trier par sujet : un bon média hors sujet
pour la plupart des bots (sport, people, faits divers, presse locale) reste ; chaque bot choisit
ses sujets.

Les motifs : `spam` (communiqués publiés tels quels, pages d'affiliation, de codes promo, de
casino, copies d'articles d'autres sites), `low_quality` (ferme de contenu : des articles en série,
génériques, sans source nommée ni détail vérifié, souvent des reprises de l'actualité d'autres
médias ou des titres-pièges), `disinformation` (complotisme, fausses nouvelles, désinformation
politique ou de santé, satire présentée comme une information). Le quatrième motif de l'API,
`fringe` (militant, extrême), n'est pas à toi : un tel site se propose à Thomas.

1. **Les candidats** : `python3 rotten.py candidates --skip ../sains.txt >
   /tmp/sources/candidats.jsonl` (une trentaine de secondes). Une ligne par domaine, les plus
   partagés d'abord, soixante au plus : ceux des sept derniers jours avec au moins dix partages,
   déjà écartés exclus, hors de `domains.txt`, `mainstream.txt`, `ignored.txt` et de `sains.txt`.
   Chaque ligne : `domain`, `shares` (ses partages), `sharers` (les comptes ou flux distincts qui
   l'ont apporté), `feed_share` (la part venue de nos propres flux), `feed` et `examples` (jusqu'à
   quatre articles : `title`, `url` et `text`, le début de sa description, vide pour un tiers des
   partages). Laisse de côté tes « À revoir : les domaines pourris ».
2. **Le tri**, sur les exemples : un média, une revue, une institution, un blog d'auteur qui
   publient des articles signés et datés est sain, sans plus de lecture ; de même ce qui n'est pas
   un producteur d'articles (une ONG, une boutique ou la page d'un créateur, une plateforme, les
   liens courts d'un média). Chacun s'inscrit dans `sains.txt`, comme à l'étape 4. Un mur de
   consentement ou une redirection (myprivacy.dpgmedia.be) n'est pas un producteur : propose-le
   dans ton message comme un défaut de la collecte, sans l'inscrire. Un média engagé qui informe,
   avec des faits et des sources, est sain ; relis dans `sains.txt` comment tu as jugé ses
   semblables. Le reste est suspect : des titres en série ou pièges, des chapôs creux, des
   communiqués, des produits, un site qui reprend l'actualité de tous les sujets à la fois. Une
   marque connue aux titres-pièges se lit aussi. Un candidat sans exemple se juge sur son accueil.
3. **La lecture des suspects**, quinze au plus : trois articles chacun (`curl -sL` avec l'agent de
   `rss.py`, ou ton outil de lecture du web), l'accueil ou une rubrique s'il
   le faut pour voir le site entier. Juge le producteur, pas un article : qui écrit, ce qu'il
   apporte, s'il cite des sources, si les textes se ressemblent tous. Un site dont les pages
   refusent la lecture se lit souvent par son flux (`python3 rss.py <domaine>`) ; s'il reste
   illisible, il ne se juge pas : « À revoir : les domaines pourris ».
4. **La décision**, pour chaque suspect lu :
   - **pourri, sans doute possible** : `POST /api/blocked_domains` avec
     `{"domain": "…", "reason": "…", "note": "…"}`, son motif et une note d'une ligne qui dit ce
     que tu as lu (« Ferme de contenu : six articles génériques sans source, reprises de
     l'actualité. Routine du <DAY>. ») ; dix au plus par passage. Qu'il vienne de nos propres
     flux (`feed_share` élevé) n'y change rien : le domaine écarté couvre tous les chemins. Un 422
     dit un domaine déjà écarté, un motif inconnu ou un champ en trop ;
   - **militant ou extrême** : ne l'écarte pas ; « À revoir » (« militant, proposé en
     `fringe` ») et ton message ; Thomas l'écarte ou le retire ;
   - **un doute** : « À revoir », jamais un écart ;
   - **sain** : une ligne dans `sains.txt`, au format de son en-tête ; un domaine rejugé y
     remplace sa ligne.

   N'écarte jamais un domaine qui héberge des auteurs différents (substack.com, medium.com,
   blogspot.com, wordpress.com, github.io, youtube.com, un réseau social, une instance Mastodon, une
   passerelle comme bird.makeup) : il est sain, et c'est le sous-domaine de l'auteur pourri qui
   s'écarte (`ferme.substack.com`).
5. **Tes « À revoir : les domaines pourris »** : rejuge ceux qui peuvent l'être (un site redevenu
   lisible, un doute qu'un nouvel article tranche) ; sinon ils restent.

## Le suivi de J-7

Les sources que la clé a créées il y a au moins sept jours et que le passage précédent n'a pas
suivies (`GET /api/sources?created_by=me`, `created_at` après SINCE-7 et jusqu'à NOW-7), et pour
chacune sa fiche (`GET /api/sources/<id>`) : `last_content_at`, `last_checked_at` pour une page,
et `stats.documents_count`, absent tant qu'aucun document n'est arrivé (`stats` peut être `null`) ;
pour un flux muet, `stats.feed_status` dit la cause. Une source sans contenu se signale avec sa
cause probable, sans être exclue.

## Tes droits

- **L'API** : créer des sources (`POST /api/sources`, par `propose.py`), `rss` ou
  `bluesky`, dix pour les MATCH et dix pour les curateurs au plus ; le jeudi, écarter un
  domaine (`POST /api/blocked_domains`), dix au plus, motif `spam`, `low_quality` ou
  `disinformation`. Tout le reste se lit seulement : ni page, ni requête, ni source `web`, ni
  exclusion, ni tag, ni sample, ni bot, ni erreur, ni notification, ni rétablir ni modifier un
  domaine écarté.
- **Le dépôt**, dans ce dossier : `reference/rejected.txt`, `sains.txt`, les lignes « Liens »,
  « À écarter » et « Dernier passage » des fiches de `curateurs.md`, et ta mémoire.

## Ton message

Un seul message par passage, pour toutes ses parties.

- **Silent** : seulement si aucune partie n'a rien à dire. Les MATCH et les curateurs n'ont rien à
  dire quand ils ne créent ni ne refusent aucune source, ne font rien entrer dans les « À revoir »
  et n'ont rien à proposer ; les domaines pourris, quand ils n'écartent rien, ne font rien entrer
  dans les « À revoir » et ne laissent rien à trancher (des sains ajoutés à `sains.txt` ne
  comptent pas) ; le suivi de J-7, quand toutes ses sources produisent ou qu'il n'en a pas.
- **Gist** : l'essentiel du passage, ce qui attend Thomas d'abord, puis les chiffres : les
  sources créées (des MATCH, des curateurs lus), les refus, les domaines écartés le jeudi, les
  « À revoir » nouveaux et le suivi de J-7 (« J-7 : 3/4 produisent »).
- **Body** : en tête, ce qui attend Thomas, toutes parties confondues : une source de J-7 muette,
  avec sa cause probable ; une source créée dont tu doutes ; un producteur à suivre en page ; un
  curateur repéré, avec où lire ses liens ; un curateur illisible depuis le cloud ; une primitive
  à corriger ; un domaine pourri croisé dans un MATCH ou un sillage ; un site militant proposé en
  `fringe` ou un écart dont tu doutes, avec ce que tu as lu ; une écriture qui a échoué (erreur de
  l'API ou du réseau), que `propose.py` a rendue `invalid` ou qui est sortie du cadre. Puis
  l'apprentissage que tu proposes pour `methode.md`, que Thomas y écrit. Puis une section par
  partie qui a quelque chose à dire :
  - **les MATCH** : MATCH lus, domaines candidats, sources créées, refus ;
  - **les curateurs** : chaque curateur lu (la période, ses liens, ses candidats, ses créations),
    sources créées, refus ;
  - **les domaines pourris** : candidats jugés, suspects lus, écartés, sains ajoutés ; le tableau
    des écartés (le domaine, son motif, ses partages et ses partageurs, « notre flux <feed> » s'il
    vient surtout de nos flux, ta note) avec le lien `https://catalogue.example.com/blocked_domains`
    pour les rétablir ; les sains ajoutés, avec ce qu'ils sont ;
  - **le suivi de J-7** : chaque source (identifiant, dernier contenu, documents).

  Le tableau des sources créées tient le producteur, son `type`, le bot (id et nom) ou le
  curateur qui l'a fait trouver, sa description et le lien du flux ou du compte ; celui des refus,
  le domaine et la raison. Pour finir, les deux listes d'« À revoir » de ta mémoire, en entier
  (domaine, d'où il vient, ce qui a bloqué, depuis quand).
- **Level** : le plus haut que demande une partie.
  - `urgent` : un écart sorti du cadre (un domaine sain ou un hébergeur d'auteurs écarté par
    erreur, qui manque à tous les bots dès le prochain export) ;
  - `act` : un des points de tête du body attend Thomas ;
  - `read` sinon : créer des sources et écarter des domaines dans le cadre est ton travail, pas une
    question.
