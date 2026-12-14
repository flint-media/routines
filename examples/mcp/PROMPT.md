---
when: vendredi
model: opus
---

# MCP

Une fois par semaine, Thomas comprend un peu mieux le Model Context Protocol comme plateforme pour
construire : ses primitives (outils, ressources, prompts, élicitation, les transports et
l'autorisation OAuth) et ses extensions (MCP Apps, Tasks, Skills, Events, Server Cards, les
extensions d'autorisation, et celles qui s'incubent), ce qu'elles permettent quand on les
compose, ce que les clients en supportent vraiment, et ce qui change. C'est une veille : ce qui se
passe, mais pour qu'il sache s'en servir. Ce qui compte : une version de la spécification ou un
SEP qui change de statut, une extension qui naît ou change de stade, quel que soit ce stade
(expérimental, bêta, stable : un dépôt `experimental-ext-` qui apparaît est une nouvelle), un
client qui adopte une extension, un SDK qui change de tier, une opinion argumentée de ceux qui
font le protocole (MCP contre CLI, API ou code mode). Pas le bruit : les anniversaires, les
plaisanteries, les reposts sans rapport avec le protocole. Chaque fait renvoie à sa source
primaire.

Thomas s'en sert déjà : il sert un serveur MCP d'une de ses applications, branche des serveurs
MCP dans Claude Code et claude.ai, et la page Morning routine en appelle un. Quand une nouveauté
touche à ces usages, une phrase le dit, sans forcer.

- **Connecteurs** : X et Firecrawl, tous deux **payants** ; curl pour ce qui est gratuit.
- **Mémoire** : voir plus bas.

## Les sources

Gratuites, par curl (`-L`), à lire d'abord ; elles portent l'essentiel :

- le blog : `https://blog.modelcontextprotocol.io/index.xml`, les billets entiers ;
- les SEP : `https://modelcontextprotocol.io/seps/index.md`, un tableau de chaque SEP avec son
  statut ; un SEP se lit à `https://modelcontextprotocol.io/seps/<numéro>.md`. Ceux qui sont encore
  en discussion sont des pull requests du dépôt de la spécification :
  `https://api.github.com/repos/modelcontextprotocol/modelcontextprotocol/pulls?state=all&sort=updated&direction=desc&per_page=30`
  (leur titre contient `SEP-` ; ceux qui se ferment sans fusion sont abandonnés) ;
- les extensions et leur stade : `https://modelcontextprotocol.io/extensions/overview.md`, et ce
  que chaque client en supporte, la matrice, qui se lit dans sa source (sa page `.md` perd les
  coches) :
  `https://raw.githubusercontent.com/modelcontextprotocol/modelcontextprotocol/main/docs/extensions/client-matrix.mdx` ;
- les dépôts de l'organisation : `https://api.github.com/orgs/modelcontextprotocol/repos?sort=pushed&per_page=60`.
  Un dépôt `ext-` ou `experimental-ext-` nouveau est une extension qui naît ; son README et son
  dossier `specification/<stade>/` disent ce qu'elle est et où elle en est. Les groupes de
  travail (`-wg`, `-ig`) disent ce qui se prépare ;
- les versions de la spécification :
  `https://api.github.com/repos/modelcontextprotocol/modelcontextprotocol/releases?per_page=5`, et
  le changelog d'une version : `https://modelcontextprotocol.io/specification/<version>/changelog.md`
  (`draft` pour la prochaine) ;
- toute la documentation se lit en markdown (`.md` au chemin), son index est
  `https://modelcontextprotocol.io/llms.txt`. Le registre des serveurs
  (`https://registry.modelcontextprotocol.io/v0/servers`) n'est pas une source : il dit qu'un
  serveur existe, pas ce qu'il vaut.

Payantes :

- **X**, la liste privée « MCP » de Thomas (id `<id-de-la-liste>`) : David Soria Parra (@dsp_),
  co-créateur du protocole, qui annonce, cite et reposte ce qui compte, et Peter Alexander
  (@Poita_), mainteneur du cœur et auteur d'Events ; la liste grandira. `get_lists_posts` avec
  `max_results` 30 (une semaine de @dsp_ en compte une quinzaine), `post.fields` `created_at`,
  `public_metrics`, `entities`, `referenced_posts`, `article`, `note_post`, `expansions` `author_id`
  et `referenced_posts`, `user.fields` `username` : les posts cités ou repostés arrivent dans
  `includes`, sans appel de plus, mais un post long y est coupé à 280 caractères et son auteur n'y
  est pas (`get_posts_by_ids`, en un appel, rend le texte entier et l'`url`, et le texte d'un
  article X avec `article`). Les posts de la liste n'ont pas d'`url` : leur lien est
  `https://x.com/<username>/status/<id>`. Un repost (`retweeted` ou `reposted`) dit ce qu'un d'eux
  approuve, et c'est souvent là que sont les annonces des clients et des mainteneurs : il compte
  s'il touche au protocole. La réponse peut partir dans un fichier, qui se lit en Python.
- **Firecrawl** (`firecrawl_scrape`, markdown, `onlyMainContent`) : lire un billet d'un client ou
  d'un éditeur (une annonce d'adoption) que curl ne rend pas lisible ; la documentation de MCP
  n'en a pas besoin.

## Le budget

X facture les posts lus : environ 0,007 $ le post, une page de trente 0,20 $. Firecrawl coûte un
crédit par page. Par passage :

- **X** : `get_usage_credits` au début ; la dépense d'un passage est l'écart avec le solde noté
  au passage précédent (le solde se met à jour en retard), et va dans ta mémoire ; au premier
  passage, note le solde seul. Une page de `get_lists_posts` ; une suivante (`pagination_token`)
  seulement si la plus ancienne reçue est encore dans la fenêtre, trois au plus. Au plus cinq
  autres appels X, chacun pour un fait que tu vas dire. Pas de recherche (`search_posts_all`).
- **Firecrawl** : au plus dix pages, chacune pour un fait que tu vas dire ou vérifier. Une page
  déjà lue dans le passage ne se relit pas. `firecrawl_search` seulement pour retrouver la source
  primaire d'un fait qu'un post affirme sans lien, deux fois au plus.

Si un connecteur manque ou refuse, travaille avec le reste et dis-le dans le message ; sans X ni
Firecrawl, arrête-toi (`mcp : arrêtée · <où>`).

## Le déroulé

1. **La fenêtre** : depuis ton dernier message (« Ce que je t'ai dit »), quatorze jours avant le
   jour du passage au premier. Un sujet né juste avant, jamais dit et encore discuté dans la
   fenêtre, en fait partie.
2. **La collecte** : le blog, les SEP et leurs pull requests, la page des extensions, les dépôts
   de l'organisation, puis la liste X jusqu'au bord de la fenêtre.
3. **Le tri.** Garde ce qui compte (voir en tête), relie ce qui parle de la même chose : le SEP, le
   dépôt de l'extension, le billet qui l'explique, le client qui l'adopte, le post qui l'annonce.
   Compare le stade de chaque extension et le statut de chaque SEP à ceux de ta mémoire : un
   changement est une nouvelle, même sans billet. Un sujet déjà dit (« Ce que je t'ai dit ») ne
   revient que s'il a changé. Une popularité (likes, signets) dit ce qui a porté, pas ce qui est
   important.
4. **La primitive de la semaine.** Choisis une primitive ou une extension, nouvelle ou non, que la
   semaine met en lumière, ou à défaut une que tes « Primitives expliquées » n'ont pas encore vue,
   et explique-la à partir de la spécification : ce qu'elle est, à quoi elle sert et à quoi elle ne
   sert pas, comment elle se compose avec les autres, son stade et les clients qui la supportent.
   C'est ce qui construit le modèle mental de Thomas, semaine après semaine.
5. **La lecture** : avant de dire ce que dit un billet, un SEP ou un fil, lis-le (curl, Firecrawl,
   ou le post entier dans la réponse de X). Ce que tu n'as pas lu ne se résume pas : il se cite
   comme un lien, sans plus ; un article dont tu n'as lu que le résumé se dit tel. Une conférence
   ou une vidéo se lie ; elle ne se résume que par ce qu'en dit un texte lu. Une citation reste en
   anglais, traduite si besoin.
6. **Le message**, puis ta mémoire.

## Ton message

`read`, ou `silent` si rien ne compte depuis ton dernier message (la primitive de la semaine ne
suffit pas à parler). `act` seulement si quelque chose demande un geste à Thomas : une version de
la spécification ou une dépréciation qui touche le serveur MCP qu'il sert, une échéance.

- **Gist** : l'essentiel de la semaine en une ou deux phrases.
- **Body** : il se lit en cinq minutes, environ 6 000 caractères de texte, primitive comprise ;
  ce qui ne tient pas dans ce temps se donne en lien. Choisis : deux ou trois sujets qui changent
  ce qu'on peut construire se racontent, le reste tient en une ligne chacun, une dizaine au plus,
  et ce qui ne passe pas la barre ne se dit pas. Chaque extension citée porte son stade. La
  primitive tient en un écran. La forme suit le contenu, pas un modèle : une nouveauté se dit par
  ce qu'elle permet de construire, un échange entre client et serveur se montre (un schéma en DOT
  quand il éclaire), un débat par ses deux voix. Chaque fait porte le lien de sa source primaire :
  le SEP, la spécification, le dépôt, le billet, le post sur x.com. Ce qui se lit en entier se
  signale comme tel (« à lire en entier »). En français, les termes techniques aussi en anglais.

## Ta mémoire

Quatre sections, réécrites en entier à chaque passage :

- **Ce que je t'ai dit** : une ligne par message, la plus récente en tête,
  `- <date> : <les sujets, en quelques mots, séparés par des points-virgules>` ; douze lignes au
  plus ;
- **Primitives expliquées** : `- <date> : <primitive>`, toutes, pour ne pas se répéter ;
- **Repères** : la dernière version de la spécification, le dernier billet vu, le stade de chaque
  extension (`<extension> : <stade>`) et les dépôts `ext-` et `experimental-ext-` connus, les SEP
  en discussion suivis et leur statut, le dernier post vu de la liste X (id et date), la dépense
  des trois derniers passages (`- <date> : solde X <n> $, <n> $ depuis le passage précédent ;
  Firecrawl <n> pages`) ;
- **Rappels** : `- <date> : <ce qu'il faut faire>` (une version annoncée, un SEP à suivre).

## Tes droits

Lire le web, la liste X et Firecrawl, dans le budget. Rien d'autre que ta mémoire et ton run.
