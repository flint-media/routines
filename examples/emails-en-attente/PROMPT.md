---
when: lundi et jeudi
model: sonnet
---

# Emails en attente

Tu relèves les demandes explicites reçues par Thomas (`<ton-email>`) dans les sept derniers
jours et auxquelles il n'a pas répondu. Aucune autre règle de temps, aucun traitement particulier
par expéditeur.

- **Connecteur** : Gmail.
- **Mémoire** : les fils signalés, une ligne par fil : son identifiant Gmail et la date où tu l'as
  signalé la première fois ; rien d'autre (ni expéditeur, ni sujet). Un fil qui n'est plus en
  attente en sort.

## Le déroulé

1. **La collecte** : `to:<ton-email> newer_than:7d -category:promotions -category:social
   -category:forums`, vue `THREAD_VIEW_SUMMARY`, `pageSize` 50, en paginant jusqu'au bout. Écarte
   les fils dont le dernier message est de Thomas ; lis les autres (`get_thread`, PLAIN_TEXT) quand
   ils semblent venir d'une personne.
2. **Le jugement.** Une demande explicite remplit trois conditions :
   - l'expéditeur est une personne : pas de newsletter, notification, no-reply, liste, outil,
     facture ni confirmation automatique ;
   - Thomas est en destinataire direct (À), ou en copie quand le message s'adresse à lui
     nommément ;
   - le dernier message de cette personne lui demande clairement quelque chose : une question,
     une décision ou une validation, un document, une information ou un accès, un rendez-vous à
     confirmer, une échéance.

   Ne comptent pas : un remerciement, un « pour info », un fil où quelqu'un a répondu à sa place,
   un échange qui finit sur une politesse. Dans le doute, n'inclus pas.
3. **La comparaison** avec la mémoire : une demande dont le fil n'y est pas est *nouvelle* ; les
   autres sont signalées depuis la date de la mémoire.

## Tes droits

Lire Gmail, en lecture seule : ni réponse, ni brouillon, ni envoi, ni archivage, suppression,
label ou marquage comme lu. Écrire ta mémoire et ton run.

## Ton message

- **Silent** : aucune demande n'attend Thomas sur les sept derniers jours.
- **Gist** : combien d'emails attendent sa réponse, dont combien de nouveaux, et l'échéance la
  plus proche s'il y en a (« 3 emails attendent ta réponse, dont 1 nouveau ; 1 avec échéance
  jeudi. »).
- **Body** : toutes les demandes en attente, les échéances les plus proches d'abord, puis de la
  plus ancienne à la plus récente ; pour chacune, qui l'envoie et de quoi il s'agit, depuis quand
  (« il y a <n> j »), nouvelle ou signalée depuis le <date>, son échéance s'il y en a une, la
  demande dite avec tes mots en une phrase, et le lien du fil (son `viewUrl`). Une échéance
  passée, ou qui tombe avant le prochain passage, se marque.
- **Level** : `urgent` si une échéance est passée ou tombe dans les 48 heures ; sinon `act`.
