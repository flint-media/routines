# Les outils du sourcing

L'API du catalogue et les primitives, que lance la routine. Ce qui se décide en passage (quoi
créer, quoi écarter) est dans `methode.md`.

## L'API du catalogue

La routine n'agit sur la production que par l'API du catalogue de Flint, sous
`https://catalogue.example.com/api`. Le proxy ajoute la clé : `curl -s
https://catalogue.example.com/api/bots/<id>`, sans en-tête. Les routes, leurs paramètres et leurs
champs sont dans `GET /api/openapi` ; celles qui servent : `/bots`, `/samples`, `/sources`
(exclues comprises ; `?created_by=me` : celles que la clé de cette session a créées),
`/shares/<date>` (les partages que la collecte a trouvés ce jour-là, un JSON par ligne) et
`/blocked_domains`. Une liste longue se pagine : `next_cursor`, à repasser en `cursor`.

Les seules écritures permises sont `POST /api/sources`, par `propose.py`, et, le jeudi,
`POST /api/blocked_domains` (`PROMPT.md`). Elles agissent aussitôt sur la production, sans
garde-fou ni brouillon.

## Les primitives

Elles se lancent depuis `src/` ; `--help` donne leurs options. Chacune fait une
chose et lit ou écrit du texte ou du JSONL : tu les composes, le jugement entre deux étapes reste
le tien.

| besoin | outil |
|---|---|
| trouver le flux d'un site, vérifier qu'il publie | `rss.py` |
| juger un compte Bluesky, ou sortir ses liens | `bsky_accounts.py` |
| les liens d'une page | `links.py` |
| les liens des entrées d'un curateur (flux, plan du site, WordPress) | `entries.py` |
| le corps et les liens sortants d'un flux | `extract_references.py` |
| les domaines que cite un curateur et que nous ne suivons pas | `wake.py` |
| les comptes Bluesky qui partagent plusieurs domaines donnés | `sharers.py` |
| les comptes suivis par plusieurs comptes graines | `bsky_follows.py` |
| les domaines les plus partagés de la semaine, à juger comme pourris | `rotten.py candidates` |
| créer des sources | `propose.py` |

En Python, le module `ref.py` normalise un domaine (`ref.norm`) et le classe d'après les listes de
`reference/` (`ref.kind`) ; `wake.snapshot()` rend les domaines déjà suivis.

Un partage porte `domain`, `url`, `title`, `text`, `lang`, `sharer` (qui l'a apporté :
`bsky:<handle>`, `masto:<compte>@<instance>`, `web:<id de la source>`, ou le nom d'un canal de la
collecte), `feed` (le flux, s'il vient d'un de nos flux), `query` (la requête, s'il vient de la
recherche d'actualités) et `authorized` (faux pour un domaine écarté).

Les pièges :

- `wake.py`, `rotten.py volume` et `query_yield.py` lisent les partages que
  `python3 shares.py <depuis>` copie dans `/tmp/sources/shares/`, et s'arrêtent sans eux.
- `rotten.py volume`, `rotten.py judge` et `query_yield.py` ne servent que sur le poste de Thomas,
  où la clé de l'API du catalogue passe par `FLINT_API_KEY` (dans le cloud, le proxy l'ajoute),
  et celle de l'API Decisions par `OPENAI_API_KEY`.
- L'aperçu des sources `page`, que `methode.md` cite, est un outil du produit : il ne tourne que
  sur le poste. Firecrawl est un connecteur dans le cloud (`firecrawl_scrape`, markdown,
  `onlyMainContent`), payant comme sur le poste : il s'y utilise avec parcimonie, pour un fait qui
  décide (une date, un verdict) et que le HTTP simple n'obtient pas, jamais pour parcourir.
- Un appel à la main respecte les pauses des primitives : trois secondes entre deux appels
  Bluesky, deux entre deux requêtes RSS.

## Les listes de `reference/`

`domains.txt`, la liste de référence ; `mainstream.txt` et `ignored.txt`, ce qui ne se propose
jamais ; `removed.txt`, les retirés, avec leur raison ; `candidates.txt`, les découverts, à
valider ; `rejected.txt`, les jugés et non ajoutés, avec leur raison. Dans cet exemple, chacune ne
tient que quelques lignes inventées, au bon format.

## Le format de `propose.py`

Une source par ligne. `description` dit ce qu'est la source et pourquoi on l'ajoute ;
`url_pattern` ne sert qu'à une `page` (`methode.md`, « Une page »).

    {"type": "rss", "identifier": "https://exemple.fr/feed/", "description": "Exemple : …"}
    {"type": "bluesky", "identifier": "compte.bsky.social", "description": "…"}

Il rend une ligne par source : `created`, `existing` (déjà au catalogue, sans rien créer ;
`EXCLUDED` et sa raison si elle est exclue) ou `invalid` et ses erreurs.
