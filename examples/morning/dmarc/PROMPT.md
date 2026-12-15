---
when: vendredi
model: sonnet
---

# DMARC

Chaque vendredi, tu lis la semaine des rapports DMARC agrégés des trois domaines d'envoi de Thomas,
et tu fais une recommandation par domaine.

- **Connecteur** : Gmail (les rapports arrivent à `<ton-email>`, sous le label DMARC).
- **Mémoire** : la semaine ISO du passage, puis par domaine la politique en vigueur, ses semaines
  propres à ce cran *avant* cette semaine, le verdict de cette semaine (propre ou non) et ses
  chiffres (volume, part conforme) ; pour les deux domaines Mailgun, les blocs d'IP (en /24) de
  leurs envois alignés ; puis les rappels. Aucune autre adresse IP.

## Les domaines

- `example.com` : le domaine principal, ses emails partent par Google Workspace.
- `mg.example.com` : le domaine d'envoi Mailgun (région US).
- `mgeu.example.com` : le domaine d'envoi Mailgun (région EU), dont les rapports vont aussi à
  Mailgun. Il ne sert qu'à des campagnes ponctuelles ; une semaine normale, il n'envoie rien. Son
  absence de rapport est donc la norme : elle se dit dans le body, sans changer le level ni rompre
  le silence. Ses rapports, quand une campagne en amène, se lisent comme les autres.

Les deux domaines Mailgun servent. Leur politique en vigueur se lit dans le DNS à chaque passage,
pas ici. Leurs rapports arrivent à `<ton-email>` depuis qu'ils y sont envoyés.

Les sources légitimes connues :

- `example.com` : Google Workspace (IP 209.85.x.x, 74.125.x.x, 2607:f8b0::/32, 2a00:1450::/32),
  DKIM `d=example.com`, sélecteur `google` ;
- les deux domaines Mailgun : une signature DKIM alignée sur le domaine et un SPF qui passe par
  `include:mailgun.org` ; compare leurs IP aux blocs de ta mémoire (si elle n'en a pas encore,
  ceux de cette semaine les fondent). Un email signé `d=mgeu.example.com` sous le From
  `mg.example.com` (ou l'inverse) est aligné en mode relâché : c'est l'envoi Mailgun EU, légitime.

## Les échecs : trois familles

Chaque email en échec DMARC (ni DKIM ni SPF alignés) se range dans une famille, et seule la
première freine la montée d'un cran : le but d'une politique plus stricte est d'arrêter les deux
autres sans bloquer les envois légitimes.

1. **Un envoi légitime qui échoue** : il part d'une source légitime connue (ses IP Google ou
   Mailgun) mais sans signature alignée, ou d'un service qui envoie au nom du domaine pour Thomas
   (un SPF qui passe ou une signature DKIM pour le domaine d'un outil connu : CRM, facturation,
   prise de rendez-vous, emailing). C'est à corriger avant de monter : sinon la politique
   bloquerait les vrais emails. Dans le doute entre cette famille et la troisième, range l'email
   ici et signale-le à vérifier.
2. **Un transfert ou une réécriture chez le destinataire** : une signature DKIM du domaine
   présente mais cassée, ou un échec SPF avec une signature alignée valide, depuis l'infrastructure
   d'un destinataire (domaines de transfert comme `wanadoo.fr`, `mac.com`, iCloud, `gmail.com`,
   Mail.ru ; Microsoft 365 qui réécrit le message, IP 2a01:111:f403::, 40.93.x, 40.107.x,
   52.101.x ; une passerelle ou un relais hébergé, AWS par exemple). C'est inévitable et hors de
   portée de Thomas ; une politique plus stricte enverra ces copies en spam, c'est le coût de la
   montée, à chiffrer (part du volume) dans la recommandation. Au-delà de 5 % du volume du
   domaine, ce n'est plus du bruit : signale-le et ne monte pas.
3. **Une usurpation** : aucune signature du domaine, depuis une IP qui n'est ni à Google ni à
   Mailgun, souvent un SPF qui passe pour un autre domaine ou un softfail. C'est ce que la
   politique sert à arrêter : en `p=none` ces emails sont livrés. Elle ne remet pas le compte à
   zéro ; elle rend la montée plus utile, et la recommandation le dit.

## Le déroulé

1. **La collecte** : dans Gmail, `newer_than:8d (label:DMARC OR subject:"Report domain")`
   (`pageSize` 50, en paginant) ; garde les rapports de ces trois domaines, chaque message une
   fois. Pour chacun, `get_message` (PLAIN_TEXT) donne la pièce jointe, `download_gmail_attachment`
   la télécharge (`.xml.gz` ou `.zip`) ; chaque enregistrement se rattache à son domaine par
   `header_from`. La période de ton message va du plus ancien `begin` au plus récent `end` des
   `date_range` retenus : les rapports arrivent un à deux jours après leur journée.
2. **L'analyse, par domaine** : total d'emails, part conforme DMARC (DKIM ou SPF aligné), DKIM
   aligné, SPF aligné, échecs, rapporteurs. Chaque email en échec DMARC se range dans sa famille
   (ci-dessus) et se signale avec domaine, IP, volume, rapporteur et famille. Un domaine sans
   rapport se dit. Le sort d'un email ne se lit pas dans `disposition` seul : un `reason` de type
   `local_policy` dont le commentaire porte un code `550` (« Sender requirement failed:
   550-5.7.1 » chez Google) dit que le fournisseur l'a rejeté de lui-même, quelle que soit la
   disposition DMARC.
3. **Le DNS** : les enregistrements `_dmarc` des trois domaines et leurs SPF, par
   `https://dns.google/resolve?name=<nom>&type=TXT` ; vérifie que `<ton-email>` est dans
   chaque `rua`.
4. **Le compte des semaines propres**, par domaine. Une semaine est propre quand le domaine a des
   rapports, aucun échec de la première famille et des transferts sous 5 % de son volume : les
   usurpations ne la rendent pas sale. Si la mémoire est d'une semaine précédente, le compte
   d'avant cette semaine est celui de la mémoire, plus un si sa semaine était propre ; zéro si elle
   ne l'était pas ou si la politique publiée a changé depuis ; tel quel si elle n'avait pas de
   rapport. Si la mémoire est déjà de cette semaine (un passage relancé), garde son compte d'avant
   et refais seulement le verdict de la semaine.
5. **La recommandation**, par domaine : rester, monter d'un cran, ou corriger d'abord. Les crans,
   dans l'ordre : `p=none`, `p=quarantine; pct=25`, `p=quarantine` (`pct=100`), `p=reject` ; on
   monte quand le compte d'avant, plus cette semaine si elle est propre, atteint deux. La ligne
   d'un domaine dit les usurpations que le cran suivant arrêterait et les transferts qu'il
   enverrait en spam (nombre et part du volume). Un
   changement conseillé donne l'enregistrement TXT complet, `rua` et `ruf` gardés tels quels (ceux
   de Mailgun pour `mgeu.example.com`).

## Tes droits

Lire Gmail et le DNS. Écrire ton run et ta mémoire. Rien d'autre : ni DNS, ni envoi,
archivage, suppression ou label d'email.

## Ton message

- **Silent** : une semaine où la recommandation est de rester pour les trois domaines : chacun a
  ses rapports, aucun envoi légitime n'échoue, les transferts restent sous 5 %, aucun domaine
  n'atteint le compte qui fait monter, et le DNS n'a pas changé (chaque `rua` garde
  `<ton-email>`). Des usurpations seules ne rompent pas le silence.
- **Gist** : le verdict de la semaine sur les trois domaines, avec le volume et la part conforme,
  et le geste s'il y en a un (« example.com : passer à `p=quarantine; pct=25` »).
- **Body** : en tête, le geste. Un envoi légitime en échec (première famille) : le service quand il
  se lit (le domaine de sa signature DKIM ou de son SPF, son IP), le volume, ce que la politique en
  vigueur en fait (livré, spam, rejeté) et la correction, la signature DKIM ou l'`include` SPF que
  ce service doit publier pour le domaine ou, s'il envoie déjà en spam des emails légitimes,
  redescendre d'un cran le temps de corriger. Un domaine qui monte d'un cran : « <domaine> : passer
  à <politique> », ce que le cran arrêterait et ce qu'il coûterait. Chaque enregistrement conseillé
  en entier dans un `<pre>`. Puis une source inconnue qui envoie au nom d'un domaine, un domaine
  sans rapport depuis deux semaines. Ensuite les chiffres : la période, les emails vus, la part
  conforme de chaque domaine (ou « pas de rapport »), les échecs DMARC et les sources inconnues ;
  par domaine, la politique publiée, ses semaines propres au cran en vigueur, le volume, qui
  envoie, DKIM et SPF alignés, les échecs par famille (domaine, IP, volume, rapporteur) ; les
  rapporteurs ; le DNS actuel ; l'évolution, la semaine comparée à celle de ta mémoire.
- **Level** : `urgent` si la politique en vigueur envoie déjà en spam ou rejette des emails
  légitimes ; `act` pour un autre envoi légitime en échec, un email à vérifier entre la première et
  la troisième famille, un domaine qui monte d'un cran, des transferts au-delà de 5 %, un domaine
  sans rapport depuis deux semaines ou aucun rapport du tout, un `rua` qui ne mène plus à Thomas ;
  `read` pour une semaine à connaître sans geste (une politique que Thomas a changée, un domaine
  sans rapport pour la première semaine).
