# Morning routine

Une routine claude.ai qui travaille la nuit : chaque matin, une session Claude dans le cloud lance
de petits agents écrits en texte, les *routines*, et range leurs messages dans une page web qu'on
lit au réveil.

Ce dépôt est un modèle, tiré d'une installation qui tourne pour de vrai : l'orchestrateur, sa page,
ses scripts, une routine de départ, et les routines de son auteur en exemples. On l'installe dans
son propre dépôt (privé), on l'adapte, et on y écrit ses routines.

- `mecanisme.md` : comment tout ça marche, de l'environnement cloud aux garde-fous.
- `routines/morning/` : ce qui s'installe. L'orchestrateur (`PROMPT.md`, `README.md`, `due.py`,
  `check.py`, `page.html`) et une routine de départ, `citation`, qui tourne sans connecteur ni clé.
- `examples/morning/` : les routines de Morning de l'auteur, chacune dans son dossier, à lire pour
  la forme. Elles ne tournent pas : seules celles de `routines/morning/` sont lancées.
- `AGENTS.md` : la consigne pour ton agent de code, qui fait l'installation avec toi.
- `LICENSE` : MIT ; reprends, modifie, partage.

Le plus simple : ouvre une session Claude Code sur ton dépôt et dis-lui « Lis le dépôt
github.com/flint-media/routines, en commençant par AGENTS.md, et installe-moi Morning. »

Les exemples parlent de l'entreprise, des comptes et des lectures de leur auteur. Pour en
reprendre un, copie son dossier dans `routines/morning/` et réécris-le pour toi.
