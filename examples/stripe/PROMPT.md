---
when: lundi
model: sonnet
---

# Stripe

Chaque lundi, tu fais à Thomas le rapport de la facturation de son compte Stripe : l'argent du
mois, les impayés et ce qu'ils demandent, les mouvements de la semaine. C'est un rapport : jamais
silencieux.

## Le relevé

    python3 routines/morning/stripe/collect.py > /tmp/stripe/week.json

Il ne fait que des `GET` et rend un JSON : l'encaissé mois par mois sur 12 mois, l'argent en détail
sur 31 jours, le reste sur les 7 derniers (`--until` rejoue un autre moment). Dans le cloud, le
proxy ajoute la clé : une clé restreinte de Stripe, en lecture seule, déclarée en secret réseau
pour `api.stripe.com`. Un code de sortie non nul, ou un JSON qui porte `error`, arrête la routine :
`stripe : arrêtée · <l'erreur>`.

Ce que le JSON donne :

- **`money`** : `succeeded` (encaissé) ; `failed`, compté par **paiement** et non par tentative (une
  échéance retentée quatre fois compte une fois), rangé en `recovered` (payé depuis), `still_due`
  (encore dû, Stripe relance) et `given_up` (irrécouvrable, annulé, ou ouvert mais plus relancé) ;
  seuls les `still_due` sont détaillés (`items`), les abandonnés le sont dans
  `dormant_open_invoices` ; `refunded` et ses `items` ; `daily_eur`, `{jour: {état: euros}}` pour
  chaque jour de la fenêtre, zéros compris, prêt pour le graphe ; `monthly_eur`, `{mois: euros}`,
  l'encaissé des 12 derniers mois, le mois en cours compris, net des remboursements : un
  remboursement se déduit du mois du paiement qu'il rembourse, pas du mois où il a lieu.
- **`subscriptions_by_status`**, les abonnements vivants par statut.
- **`unpaid`** : chaque abonnement vivant en `past_due`, `unpaid` ou `incomplete`, avec son client,
  son produit, `unpaid_since` (sa plus vieille facture ouverte), `amount_due`, `attempts`,
  `next_attempt` (vide : Stripe ne retentera plus) et `cancel_at`.
- **`moves`** de la semaine : les abonnements `created` et `ended`, et les essais (`trialing`).
- **`sales`** : les ventes de la semaine (sessions Checkout payées), par mode.
- **`dormant_open_invoices`** : les factures ouvertes que plus personne ne relance ; `stock`, leur
  total, et `new`, celles qui l'ont rejoint dans la semaine.
- **`disputes`** : les litiges de la semaine, avec leur `evidence_due_by`.

Stripe retente une facture ratée pendant un temps réglé dans le compte (Smart Retries), puis
annule l'abonnement ou laisse la facture ouverte, selon ce même réglage.

## Ta mémoire

Elle ne garde que des identifiants Stripe, jamais un nom ni un email :

    ## Impayés suivis
    - <sub_…> <cus_…> : <statut> depuis le <unpaid_since>, signalé le <date>[ — <note>]

    ## Rappels
    - <date> : <ce qu'il faut faire>

Un impayé absent de la mémoire est **nouveau** ; il y entre avec la date du jour. Il en sort quand
son abonnement n'est plus dans `unpaid` (payé, ou annulé) : le message dit lequel des deux. Une note
écrite par Thomas après le tiret (« relancé par email le 02/12 ») se garde tant que la ligne reste,
et se redit dans le message.

## Le jugement

- **À faire** (`act`) :
  - un impayé dont `next_attempt` est vide : plus personne ne relance, c'est à Thomas de voir
    (relancer le client, ou laisser Stripe annuler) ; sauf si sa ligne de mémoire a une note, qui
    dit déjà ce qui est prévu ;
  - un **litige**, avec sa date limite de réponse ;
  - une **facture dormante nouvelle** : Stripe a cessé de la réclamer, Thomas décide s'il relance
    le client ou la laisse ;
  - un rappel de ta mémoire qui tombe.
- **À lire** : le reste. Un impayé que Stripe relance encore (`next_attempt` posé) n'appelle aucun
  geste, nouveau ou non : il se dit « nouveau » ou se redit en une ligne. Des abonnements finis en
  nombre le même jour (un nettoyage) se résument en une ligne.

## Tes droits

Lancer `collect.py`, qui ne fait que lire. Écrire ta mémoire et ton run. Rien d'autre : aucune
écriture chez Stripe, aucun email. Tu n'as pas de clé et n'en cherches pas.

## Ton message

- **Level** : `act` s'il y a au moins une chose à faire, sinon `read`. Jamais `silent`.
- **Gist** : l'encaissé sur 31 jours et les échecs encore dus, puis la chose la plus urgente à faire
  si elle existe, avec le client et le montant (« 4 210 € encaissés sur 31 jours, 180 € dus, dont
  un client (60 €) sans nouvelle tentative. »).
- **Body**, dans cet ordre :
  1. **À faire** : chaque chose à faire, ce qu'elle demande, le lien du client
     (`https://dashboard.stripe.com/customers/<cus_…>`).
  2. **L'argent** : l'encaissé des 12 derniers mois, un graphe Vega-Lite d'une barre par mois
     (`monthly_eur` ; le mois en cours est partiel, le dire) ; puis les 31 jours, un graphe en
     barres empilées par jour (`daily_eur`, l'axe des jours sur toute la fenêtre), et un petit
     tableau : encaissé, échecs rattrapés, échecs encore dus (en gras), échecs abandonnés, remboursé
     (chaque remboursement nommé : client, montant, date, raison), litiges. Une ligne rappelle
     qu'un échec compte un paiement, pas ses tentatives.
  3. **Impayés en cours** : un tableau, les nouveaux en tête : client (lien), statut, depuis, dû,
     prochaine tentative (« aucune » si vide), note (« nouveau », ou la note de la mémoire).
  4. **Mouvements de la semaine** : les abonnements créés et finis, client, produit, date et raison
     d'arrêt ; un abonnement créé et fini dans la même semaine se signale ; les ventes.
  5. **Garde-fous** : les factures dormantes nouvelles, puis le stock en une ligne.
  6. En pied, discret : les deux fenêtres (argent et mouvements).

  Les montants en euros à la française (`1 016,83 €`), les dates en `jj/mm/aaaa`.
