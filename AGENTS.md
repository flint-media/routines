# Pour l'agent de code qui installe Morning

Tu aides une personne à installer Morning dans **son propre dépôt GitHub, privé**, qui existe déjà.
Elle n'est pas forcément technique : explique ce que tu fais en mots simples, une étape à la fois,
et demande-lui ce que toi seul ne peux pas faire (l'environnement et la tâche planifiée, dans
claude.ai).

## Lis d'abord

1. `mecanisme.md`, en entier. Sa dernière partie, « Mettre en place », donne les étapes dans
   l'ordre : suis-la.
2. `routines/morning/README.md` et `routines/morning/PROMPT.md` : l'orchestrateur que tu installes.

## Ce que ce fichier ajoute

- **Les exemples ne s'installent pas tels quels.** Ceux de `examples/morning/` sont les routines de
  leur auteur (le lecteur y s'appelle Thomas) : ils montrent comment une routine s'écrit et grandit.
  Pars de la forme de celui qui ressemble à ce que la personne veut, et écris la sienne avec elle :
  `anglais`, `mots`, `atomic-habits` sont simples ; `emails-en-attente` lit Gmail ; une veille,
  comme `mcp`, lit des flux et des API publiques ; `stripe` lit une API privée par un secret réseau,
  avec son propre script ; `sources`, la plus outillée, a sa méthode, ses outils, son code et ses
  tests, et ses listes. Les chemins d'un exemple (`routines/morning/<nom>/…`) sont ceux qu'il aura
  une fois copié.
- **Le `.gitignore`** : reporte dans celui de la personne les lignes qui lui manquent (les caches
  Python, les fichiers de secrets).
- **`python3` en local** : s'il manque sur la machine, regarde si `uv` est là (c'est le cas en
  principe) et lance les mêmes commandes par `uv run python` ; les scripts n'ont aucune
  dépendance. Dans le cloud, `python3` est toujours là : les consignes le gardent.

## Ce que tu ne fais jamais

- mettre une clé, un jeton ou un mot de passe dans un fichier : une clé va dans les **secrets
  réseau** de l'environnement cloud (voir `mecanisme.md`), que l'agent ne voit jamais ;
- rendre public le dépôt de la personne : ses routines y écriront leurs mémoires ;
- régler toi-même l'environnement ou la tâche planifiée : la personne les crée dans claude.ai,
  avec toi qui lui dis quoi mettre.

## La page, c'est toi

Tu publies la page avec ton outil d'artifact, comme le dit l'étape 2 de « Mettre en place » :
`page.html`, publié tel quel, et sa base, déclarée avec ses trois collections (`routines`, `runs`,
`kept`), chacune lue et écrite au seul niveau `admin`. Le nom de l'outil et sa façon de faire
changent selon la session, et ni la surface ni la version de Claude Code ne disent lesquels tu as ;
cherche-le par `ToolSearch` et suis sa propre description. Aujourd'hui, c'est l'outil intégré
`Artifact`, qui publie et déclare d'un coup, ou le serveur MCP `claude-artifacts`, où l'on publie
d'abord la page, puis on déclare sa base.

Vérifie ensuite que la base répond : une lecture de `routines` doit revenir vide. Note les deux noms
de la page : son adresse, à la place de `<adresse-de-ta-page>`, et son slug, un identifiant que
donne l'outil et qui ne se tire pas de l'adresse, à la place de `<slug-de-ta-page>` ; selon leur
outil, les routines auront besoin de l'un ou de l'autre. Donne enfin l'adresse à la personne, pour
qu'elle la mette en favori. Si ta session n'a aucun outil d'artifact, dis-le-lui et arrête-toi à
cette étape.
