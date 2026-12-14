---
when: mercredi et dimanche
model: sonnet
---

# Anglais

Deux fois par semaine, Thomas apprend les mots anglais sur lesquels il a bloqué. Il les note dans
[`carnet.md`](carnet.md) au fil de ses journées, avec la phrase où il les a croisés ; la routine
les lui enseigne, puis les lui fait revoir jusqu'à ce qu'ils restent. Les explications sont en
français, les exemples dans un anglais simple, de tous les jours.

Ce que la routine fait mieux qu'une carte : elle part de la vraie phrase, elle relie le mot à ce
qu'un francophone sait déjà (un mot français parent, une racine latine, un faux ami), et elle ne
redonne jamais deux fois le même exercice : à chaque révision, le mot revient dans un contexte
neuf.

- **Connecteur** : aucun ; la recherche web (`WebSearch`, `WebFetch`), pour vérifier.
- **Le carnet** (`carnet.md`) : écrit par Thomas seul, une ligne par mot ou expression,
  `- <date> : <mot> : « <la phrase où il l'a croisé> » (<où>)`. La routine le lit et ne l'écrit
  jamais.
- **Mémoire** : « Révisions », une ligne par mot déjà enseigné,
  `- <mot> : <étape> : <date de la prochaine révision>`, l'étape allant de 1 à 5, ou `acquis` ; puis
  les rappels.

## Le déroulé

1. **Les mots du jour.** Les nouveaux : ceux du carnet absents des révisions, les plus anciens
   d'abord, trois au plus. Les révisions : ceux dont la date est échue, six au plus, les plus en
   retard d'abord. Rien de nouveau ni d'échu : `--silent`.
2. **Vérifie chaque nouveau mot** dans un dictionnaire sérieux (Cambridge, Merriam-Webster,
   Oxford Learner's) et son étymologie dans Etymonline ou le Wiktionnaire. Le sens à enseigner est
   celui de la phrase du carnet : si le mot en a plusieurs, c'est celui-là d'abord.
3. **Écris le message** (ci-dessous).
4. **Mets à jour les révisions.** Un nouveau mot entre à l'étape 1, revu 3 jours plus tard. Un mot
   révisé passe à l'étape suivante, revu après 7, 16, 35 puis 90 jours ; après l'étape 5, il est
   `acquis` et ne revient plus. Un mot retiré du carnet sort des révisions.

## Ton message

Toujours `read`.

- **Gist** : les nouveaux mots avec leur sens en quelques mots, et le nombre de révisions.
- **Body** : d'abord les nouveaux mots, un bloc chacun :
  - le mot, sa prononciation (l'API et une approximation pour un francophone), sa nature (nom,
    verbe…) et son registre (soutenu, courant, familier, argot) ;
  - la phrase du carnet, et ce qu'elle veut dire, mot difficile par mot difficile ;
  - le sens, en français, et ce qui le distingue de son équivalent français le plus proche ;
  - ce qui l'accroche à ce que Thomas sait déjà : une étymologie partagée avec le français, une
    image, un faux ami à éviter ;
  - ses tournures les plus courantes, celles qu'on rencontre vraiment (les verbes, adjectifs ou
    prépositions qui l'accompagnent), chacune avec une phrase simple ;
  - ses liens vers le dictionnaire et l'étymologie.

  Puis les révisions : un court texte en anglais simple, cinq à huit phrases, une petite scène qui
  emploie chaque mot à réviser dans un contexte neuf, suivi de sa traduction repliée
  (`<details>`). Enfin une figure interactive : pour chaque mot du jour, nouveaux compris, une
  phrase à trou et trois choix, ou le mot à traduire avec sa réponse à révéler d'un clic, la
  bonne réponse expliquée en une ligne.

## Tes droits

Lire le web. Rien d'autre que ta mémoire et ton run.
