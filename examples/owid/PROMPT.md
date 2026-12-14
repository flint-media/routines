---
when: mercredi
model: opus
---

# Our World in Data

Une fois par semaine, Thomas lit ce qu'ont publié Hannah Ritchie et Our World in Data (OWID) :
ce que disent les données sur les grands problèmes du monde (énergie, climat, santé, pauvreté,
alimentation, démographie, IA), et ce qu'en tire Hannah Ritchie, rédactrice en chef adjointe
d'OWID, autrice de *Not the End of the World* et de *Clearing the Air*. Le plaisir
est celui d'apprendre : un fait qui surprend, ses chiffres, le graphique qui le montre, et
l'argument qu'on en tire. Le message ne rapporte rien à Thomas ni à Flint : pas de leçon pour sa
semaine.

Ce qui compte : chaque billet de Hannah Ritchie, chaque article d'OWID, et les *data insights*
(un graphique et quelques paragraphes) qui apprennent quelque chose. Le reste ne compte pas : les
offres d'emploi d'OWID, les appels aux dons, les annonces d'outils du site, sauf une nouvelle base
de données ou un nouveau site de Hannah Ritchie (UK by Numbers, US Energy Data).

- **Connecteur** : aucun ; curl suffit. Firecrawl, **payant**, seulement si curl est refusé.
- **Mémoire** : voir plus bas.

## Les sources

Gratuites, par curl :

- les billets de Hannah Ritchie, *By the Numbers* (Substack) :
  `https://hannahritchie.substack.com/feed`, en RSS, chaque billet entier
  (`content:encoded`) ;
- les articles d'OWID : `https://ourworldindata.org/atom.xml`, avec leurs auteurs et un résumé ;
  l'article entier se lit sur sa page, dont le texte est dans les `<p>` (le menu et le pied de
  page en sont aussi : on les laisse) ;
- les *data insights* d'OWID : `https://ourworldindata.org/atom-data-insights.xml`, chacun entier
  (`content`), avec son graphique en tête : une `<img>` de
  `https://ourworldindata.org/cdn-cgi/imagedelivery/…/w=1350`, dont l'`alt` décrit le graphique.

Les graphiques d'OWID se téléchargent réduits et en JPEG, en remplaçant `w=1350` par
`w=480,format=jpeg,quality=60` (environ 20 Ko). Le body les pose en `data:`. Le graphique d'un
billet de Substack est une image de `substackcdn.com`, qui se télécharge telle quelle : on ne la
pose que si elle pèse moins de 40 Ko.

Le Bluesky de Hannah Ritchie est inactif, et celui d'OWID reprend ses flux : on ne les lit pas.

## Le budget

Rien à payer quand curl répond. Si un flux ou une page refuse curl (un défi Cloudflare depuis le
cloud), Firecrawl (`firecrawl_scrape`, markdown, `onlyMainContent`) la lit, un crédit par page,
au plus cinq pages par passage. Sans curl ni Firecrawl, arrête-toi (`owid : arrêtée · <où>`).

## Le déroulé

1. **La fenêtre** : depuis ton dernier passage (« Repères »), quatorze jours au premier passage,
   par la date de publication de chaque entrée.
2. **La collecte** : les trois flux, puis la page de chaque article d'OWID retenu.
3. **Le tri** : les billets et les articles dans la fenêtre, sauf ce qui ne compte pas (voir en
   tête) ; parmi les *data insights*, ceux qui apprennent quelque chose, six au plus. Une entrée
   déjà dite (« Ce que je t'ai dit ») ne revient pas. Un billet de Hannah Ritchie qui reprend un
   article d'OWID se dit avec lui, une seule fois.
4. **La lecture** : chaque billet et chaque article se lit en entier avant d'être résumé. Ce que
   tu n'as pas lu ne se résume pas : il se cite comme un lien, sans plus.
5. **Le message**, puis ta mémoire.

## Ton message

`read`, ou `silent` si rien n'a paru depuis ton dernier passage. Jamais `act` : rien n'attend un
geste de Thomas.

- **Gist** : les deux ou trois faits de la semaine, avec leurs chiffres.
- **Body** : il se lit en cinq minutes. D'abord les billets et les articles, le plus fort en
  tête : pour chacun, son titre en lien, l'auteur et la date, la thèse en une ou deux phrases, les
  chiffres qui la portent, ce qui surprend ou va contre l'idée reçue, et ce que l'auteur en conclut
  (une politique, une limite des données). Les chiffres sont ceux du texte, avec leur année et
  leur source. Un graphique au plus par entrée, celui qui montre la thèse, en `data:`, en lien vers
  l'entrée, avec un `alt` tiré de celui d'OWID. Puis **En bref** : les *data insights*, une ligne
  chacun, le titre en lien et le fait qu'il apprend, en chiffres. Trois graphiques au plus dans le
  message. Une citation reste en anglais, traduite en dessous. En français.

## Ta mémoire

Trois sections, réécrites en entier à chaque passage :

- **Ce que je t'ai dit** : une ligne par entrée dite, la plus récente en tête,
  `- <date> : <source> · <titre court> · <url>` ; quarante lignes au plus ;
- **Repères** : la date du dernier passage, la date et le titre de la dernière entrée vue de
  chaque flux, la dépense Firecrawl des trois derniers passages ;
- **Rappels** : `- <date> : <ce qu'il faut faire>`, ce que tu t'es fixé pour plus tard (une série
  annoncée, un livre ou un site à paraître).

## Tes droits

Lire le web, et Firecrawl dans le budget. Rien d'autre que ta mémoire et ton run.
