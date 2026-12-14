# Les curateurs

Les curateurs dont la routine lit le sillage, une fiche chacun. Thomas en déclare un en
ajoutant son titre et sa ligne « Où » ; il le retire en supprimant sa fiche. La routine remplit
le reste au premier passage, puis tient ses lignes « Liens », « À écarter » et « Dernier
passage ».

Les fiches de l'auteur nomment de vraies personnes : celles-ci sont inventées, pour la forme.

## Le carnet de liens d'une développeuse

- **Où** : carnet.example.net. Son flux est suivi, mais renvoie surtout à ses billets ; son
  sillage est son carnet de liens, publié dans une base ouverte en JSON.
- **Liens** : `curl -s 'https://carnet.example.net/liens.json?since=<dernier passage>'`, puis
  chaque page en JSONL dans `/tmp/sources/liens.jsonl` :
  `python3 -c 'import json, sys; [print(json.dumps({"url": r["url"], "text": r["title"], "page": "carnet"})) for r in json.load(sys.stdin)["rows"]]'`,
  puis `python3 wake.py --links /tmp/sources/liens.jsonl --min 1`.
- **À écarter** : rien de propre à elle. Le champ `via` nomme le curateur en amont qui lui a
  montré le lien : un curateur à proposer, pas un candidat.
- **Dernier passage** : 2026-12-14.

## Une veille sur le travail et l'IA

- **Où** : veille.example.org, des billets d'analyse, environ un par semaine ; le flux est suivi,
  ses liens non.
- **Liens** : `python3 entries.py https://veille.example.org/ --since <dernier passage> > /tmp/sources/liens.jsonl`
  (l'API WordPress est ouverte), puis `python3 wake.py --links /tmp/sources/liens.jsonl --min 1`.
- **À écarter** : le haut du sillage, fait de pages produit, d'annonces d'éditeurs et de la presse
  tech déjà suivie ; les producteurs sont dans la longue traîne.
- **Dernier passage** : 2026-12-11.

## Un compte Bluesky de chercheuse

- **Où** : chercheuse.example.com, son compte Bluesky au nom de domaine.
