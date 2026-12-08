# Demande de chapitre aux auteurs — brouillon

> Référence visée : Li, Gao & Gao (2024), *MPEG Video-Based Point Cloud Compression
> (V-PCC) Standard*, chapitre 9 de *Point Cloud Compression — Technologies and
> Standardization*, Springer, p. 199–218. DOI `10.1007/978-981-97-1957-0_9`.
>
> Aucune version libre n'existe (vérifié : OpenAlex, Unpaywall, arXiv — voir
> [D2 n° 10](D2_VERIFICATION_REFERENCES.md)). Demander le PDF aux auteurs est une
> pratique courante et légitime en recherche.

---

## Destinataire

**Wei Gao** — adresse e-mail du correspondant : à relever sur la première page de l'article cité
ci-dessous (elle n'est pas recopiée ici, ce dépôt étant public).

Assistant professor, School of Electronic and Computer Engineering,
Peking University, Shenzhen Graduate School.

**Vérifié** sur la première page de Wang & Gao, *UniPCGC*, AAAI 2025
([arXiv:2503.18541](https://arxiv.org/abs/2503.18541)), où il est explicitement désigné
*« Corresponding Author »* — c'est donc lui qui gère la correspondance.

> Écrire **à lui seul**, en anglais. Ne pas mettre Wen Gao en copie : c'est un académicien
> très sollicité, et le passer par-dessus Wei Gao serait maladroit.

---

## Le message

**Objet :**

```
Request for book chapter — Master's student profiling V-PCC encoder stages
```

**Corps :**

```
Dear Professor Gao,

I am a Master's student at [UNIVERSITÉ], working on a research project that
measures the time and energy cost of each stage of the V-PCC encoding
pipeline, using the MPEG reference software TMC2.

We have instrumented TMC2 and collected per-stage measurements on Linux,
using RAPL for energy. Our preliminary results on the longdress sequence
attribute about 70% of the total encoding time to video encoding and about
25% to patch generation.

While reviewing the literature, I found that per-stage timing results are
rarely published, which is what motivated our project. I would very much
like to read your chapter "MPEG Video-Based Point Cloud Compression (V-PCC)
Standard" (Chapter 9 of Point Cloud Compression: Technologies and
Standardization, Springer, 2024), but our institution does not have access
to it.

Would you be willing to share a copy for academic use? I would of course
cite it properly in our report.

Thank you very much for your time, and for the work you have contributed to
this field.

Best regards,
Abdelaali ER-Rafik
Master's student, [FILIÈRE]
[UNIVERSITÉ]
[ADRESSE E-MAIL UNIVERSITAIRE]
```

---

## À remplacer avant d'envoyer

- `[UNIVERSITÉ]`, `[FILIÈRE]` — les vôtres
- `[ADRESSE E-MAIL UNIVERSITAIRE]` — **utiliser l'adresse universitaire, pas une adresse
  personnelle.** Une adresse en `.ac.ma` ou équivalent prouve que vous êtes bien étudiant
  et passe beaucoup mieux les filtres anti-spam.

---

## Pourquoi ce message est construit ainsi

| Choix | Raison |
|---|---|
| **Court** (moins de 200 mots) | un chercheur sollicité lit les trois premières lignes |
| **Un résultat chiffré** (70 % / 25 %) | prouve en une phrase que le travail est réel, pas une demande automatique |
| **La raison précise** de vouloir CE chapitre | montre que vous avez lu la littérature avant de demander |
| **« our institution does not have access »** | explique la demande sans se plaindre |
| **Promesse de citer** | c'est ce qui compte pour un auteur |
| **Remerciement sur sa contribution** | sincère et bref, jamais flatteur |

Ce qu'il ne faut **pas** faire : écrire en français, envoyer à plusieurs auteurs à la fois,
demander plusieurs articles d'un coup, ou laisser entendre que le délai est urgent.

---

## Avant d'envoyer — vérifier l'accès institutionnel

Beaucoup d'universités ont un abonnement Springer. Testez d'abord :

1. depuis le réseau du campus (ou le VPN de l'université), ouvrir
   <https://link.springer.com/chapter/10.1007/978-981-97-1957-0_9>
2. ou chercher le titre dans le catalogue de la bibliothèque

Si le PDF s'ouvre, le mail devient inutile.

---

## Et si la réponse tarde

- Compter **une à deux semaines**. Les chercheurs reçoivent beaucoup de courrier.
- Une relance unique après deux semaines est acceptable. Au-delà, ne pas insister.
- **Ne pas bloquer le rapport là-dessus** : ce chapitre est descriptif et n'apporte
  probablement aucun temps d'encodage par étape. Le rapport doit pouvoir être écrit sans lui.

---

## Rappel de méthode

Si le chapitre arrive, n'y chercher qu'**une seule chose** : un tableau de temps
d'encodage **par étape**. À défaut, il ne change rien au rapport — et son absence
confirme l'argument central du projet : si ces coûts étaient déjà publiés, le sujet S1
n'aurait pas d'objet.

Tant que le texte n'est pas lu, il reste en statut
**« métadonnées validées, texte NON LU »** dans D2, comme les n° 5 et 9 : aucune
affirmation technique ne doit lui être attribuée.
