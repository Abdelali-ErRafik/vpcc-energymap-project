> # ⚠️ DOCUMENT PÉRIMÉ — conservé comme trace historique, ne pas suivre
>
> Rédigé le 13/10/2026, **avant** la décision du 24/10 d'abandonner la comparaison
> 2-plateformes. Tout ce document planifie la compilation de TMC2 et la mesure RAPL
> **sous Windows** (pilote noyau signé, PawnIO, HardwareMonitor, repli WSL2…) — une piste
> entièrement abandonnée. Ne contient donc plus le plan réel du projet.
>
> **Document à jour** : [`PLAN_EQUIPE_ENERGYMAPPING.md`](PLAN_EQUIPE_ENERGYMAPPING.md), section 8
> pour le raisonnement de l'abandon. Voir aussi [`A_REGLER_AVEC_MOHAMED.md`](A_REGLER_AVEC_MOHAMED.md)
> et [`SUIVI_26_10_2026.md`](SUIVI_26_10_2026.md).
>
> Conservé ici pour la traçabilité : il documente un travail de vérification réel (RAPL sur
> Tiger Lake-UP3, pièges de LibreHardwareMonitorLib, etc.) qui a *mené* à la décision
> d'abandon — la difficulté constatée ici est une des raisons du choix du 24/10.

---

Everything load-bearing is verified. Writing the plan now.

# PLAN D'EXÉCUTION DÉFINITIF — S1 « V-PCC EnergyMap »

**Équipe G9** — Mohamed Moussaaif, Abdelaali ER-Rafik · Master S3, Traitement de Données Multimédia Avancé
**Machine de référence** — Lenovo, Intel Core i5-1145G7 (Tiger Lake-UP3, 4C/8T, 15 W), Iris Xe (pilote 32.0.101.7085), 15,7 Go RAM, Windows 11 Pro build 26300, **C: 76,1 Go libres (seul volume — il n'y a PAS de disque D:)**

> **Statut des faits.** Tout ce qui est marqué **[V]** a été vérifié en direct sur la machine ou dans le dépôt TMC2 (clone `C:\tmp\tmc2probe`, commit `d47e6ce879206b8a7881ecabce9e1ad2e8254a38`, `release-v25.0`). **[E]** = estimation. **[À VÉRIFIER]** = inconnu assumé, à résoudre par l'expérience.

---

## 1. Verdict de faisabilité

**Oui, le projet est faisable — mais pas le projet tel qu'il est écrit dans les rapports de recherche.** Il faut le réorienter maintenant.

### Le risque unique le plus grand

**L'instrument de mesure de la variable dépendante n'existe pas encore sur cette machine, et son acquisition n'est pas garantie.** C'est le seul risque bloquant ; la construction de TMC2, elle, est seulement coûteuse.

Preuves mesurées en direct :

| Fait vérifié | Conséquence |
|---|---|
**[V]** Clé `HKLM\SOFTWARE\...\Uninstall\PawnIO` = **absente** | LibreHardwareMonitor **0.9.6 lit les MSR via PawnIO**, un pilote tiers non inclus dans le ZIP. Sans lui, `ReadMsr` échoue silencieusement, `EnergyUnitsMultiplier` reste à 0, et les capteurs de puissance sont simplement sautés. **La « pile primaire » recommandée par le rapport instrumentation ne fonctionne pas telle quelle.** |
**[V]** `SeLoadDriverPrivilege` absent du shell courant ; `powercfg /srumutil` échoue en status 5 (accès refusé) | Pas d'admin dans la session courante. **Tout chemin RAPL meurt sans élévation.** |
**[V]** `BatteryStatus.DischargeRate = 0`, `PowerOnline = True` | Le compteur batterie **ne lit rien sur secteur**. Mesurer par batterie impose de débrancher, ce qui change PL1/PL2/EPP — on ne mesure plus le même point de fonctionnement. |
**[V]** `BatteryStatus.RemainingCapacity` quantifié par pas de 10 mWh = **36 J par bit** ; rafraîchissement ACPI ≈ 4–5 s | Un étage de 4 s à 12 W = 48 J = **un seul quantum**. La batterie est inutilisable pour l'énergie par étage, à **trois ordres de grandeur** près. |
**[V]** Intel Power Gadget : arrêté par Intel (oct. 2023), et sa plage documentée s'arrête à la 10ᵉ génération | **Ne couvre pas ce CPU.** Inciteable. À retirer de la méthodologie. |
**[V]** Pas de MSVC → Intel PCM exige de compiler `msr.sys` + `bcdedit /set testsigning on` + redémarrage | Deuxième projet C++ par-dessus TMC2, et altération permanente du boot du portable personnel. Écarté. |

### La décision que cela force

**Inverser la hiérarchie des variables. Le TEMPS par étage devient la mesure primaire ; l'ÉNERGIE devient une mesure secondaire à granularité grossière (par exécution entière, jamais par étage).**

Ce n'est pas un repli honteux, c'est exactement la clause de repli du sujet (« si la granularité de mesure est insuffisante pour isoler des étages courts, regrouper les étages à une résolution mesurable et documenter la granularité »), appliquée un cran plus haut : à la granularité de l'*instrument énergétique* et non des étages. Et le sujet autorise explicitement ce résultat (« aucun gain algorithmique n'est obligatoire »).

Trois raisons pour lesquelles cette réorientation renforce le papier plutôt que de l'affaiblir :

1. **Le temps par étage est gratuit, fiable et déjà instrumenté.** `perf_counter` a une résolution de 100 ns **[V]**, et TMC2 imprime déjà sept marqueurs d'étage sur stdout **[V, `PCCPatchSegmenter.cpp:81,88,110,121,127,135,141`]** plus le triplet `Processing time (wall / user.self / user.children)` + `Peak memory` **[V, `PccAppEncoder.cpp:1145-1148`]**. On a un profil par étage dès la première exécution, sans recompiler.
2. **Sur une puce 15 W bridée thermiquement, E ≈ P̄·T avec P̄ quasi constante.** C'est le résultat le plus probable, et c'est *une réduction utile* : si on l'établit avec son intervalle de confiance, on livre une table de coût portable utilisable avec un simple chronomètre — ce qui est précisément l'extension demandée par le sujet. Le résultat intéressant devient tout étage qui *viole* la proportionnalité (borné mémoire, CPU au ralenti) — information invisible dans un profil de temps pur.
3. **Le périmètre énergétique devient déclarable proprement** au lieu d'être un demi-chiffre indéfendable.

### Décision ferme sur la mesure d'énergie : porte de validation en Jour 1

On tente RAPL **une seule fois, en une demi-journée, avant tout autre travail**, et on acte le résultat par écrit :

- **Si** élévation + installation de PawnIO + MSR `0x606` non nul + `0x611` qui avance sous charge → énergie **PKG** par groupe d'étages. Projet en version complète.
- **Sinon** → énergie hors périmètre par étage ; on publie temps par étage + une seule figure d'énergie par exécution (ou aucune), et on l'écrit dans *Menaces à la validité*. **Projet toujours livrable.**

### TMC2 peut-il être construit ? Oui — et c'est désormais établi, pas supposé

Les quatre préconditions sont **vérifiées en direct** :

| Précondition | Statut |
|---|---|
`dependencies/` existe-t-il dans le dépôt ? | **[V] OUI — 1565 fichiers** sous `dependencies/`. Le rapport *pipeline-stages* concluait l'inverse ; il avait créé lui-même cette absence avec un `sparse-checkout` (`/cfg/ /doc/ /source/` **[V]**) puis en avait inféré un fait de build. **C'est faux. Il faut cloner sans sparse-checkout.** |
HM est-il auto-cloné ? | **[V] OUI.** `dependencies/cmake/hm.cmake:10` : `EXECUTE_PROCESS( COMMAND git clone --depth 1 --branch ${HM_VERSION} https://vcgit.hhi.fraunhofer.de/jvet/HM.git ${HM_DIR} ...)`, puis ligne 23 `git apply ${HM_PATCH} --whitespace=nowarn`. Le grep du rapport a échoué parce que le mécanisme est `EXECUTE_PROCESS`, pas `ExternalProject`/`FetchContent`. **Ne pas cloner HM à la main.** |
Le réseau atteint-il Fraunhofer ? | **[V] OUI.** `git ls-remote https://vcgit.hhi.fraunhofer.de/jvet/HM.git` répond (refs listées). |
`patch.exe` présent ? | **[V] OUI**, `C:\Program Files\Git\usr\bin\patch.exe`. |

Deux corrections de noms de fichiers : les patchs réels sont **`HM-16.20+SCM-8.8.patch`** et **`HM-16.20+SCM-8.8_with_RDO.patch`** **[V]**. Le nom `pcc_me-ext_and_namespace_for_HM-16.20+SCM-8.8.patch` cité par un rapport **n'existe pas** dans `release-v25.0`.

### Si TMC2 refuse de compiler — le repli

Timebox **ferme : 1,5 jour**. Au-delà, on ne débogue plus MSVC.

- **Repli 1 (préféré) — réparer WSL2.** WSL est cassé, pas absent : **[V]** `wsl --status` → `Class not registered / Wsl/CallMsi/Install/REGDB_E_CLASSNOTREG`, exit 255. Réparation : DISM élevé pour `Microsoft-Windows-Subsystem-Linux` + `VirtualMachinePlatform`, redémarrage, puis MSI WSL officiel. **Attention : si l'énergie passe en WSL2, elle est définitivement perdue** — pas de `/sys/class/powercap/intel-rapl` dans le noyau Microsoft, pas de `/dev/cpu/*/msr`, et une mesure depuis Windows inclut `vmmem`. WSL2 = chemin **temps uniquement**, à acter comme tel.
- **Repli 2 — changer de sujet technique à périmètre scientifique identique.** Profiler un pipeline multimédia **déjà installable sans compilateur** (p. ex. chaîne Python/`numpy` de voxelisation + segmentation + packing qu'on écrit soi-même, ou FFmpeg prébuild pour la partie encodage vidéo), et conserver *intégralement* la méthodologie : décomposition par étage, IC 95 %, ordre randomisé, modèle de coût, classement des goulots. La contribution méthodologique survit au changement d'objet. **À proposer à l'encadrant dès que le timebox est dépassé, pas en semaine 6.**

### Ce qu'il faut retirer du projet immédiatement

- ❌ **Le « hook » du contradictoire publié (87 % vs 0,7 %, et l'arithmétique 0,70 × 0,159 ≈ 11 % / 84 %).** Les deux sont des erreurs de dénominateur : les pourcentages cités sont des parts *internes à la génération de patchs*, et le « 15,9 % » de PCS 2024 désigne le **self-time de l'encodeur entier**, pas la génération de patchs. Chaîner deux pourcentages de seconde main issus de versions, machines et séquences différentes n'est pas une réconciliation. **On remplace par une hypothèse directionnelle non chiffrée : « nous attendons une domination du sous-encodage vidéo ; nous mesurons le partage nous-mêmes. »** Cela ne coûte rien, puisque la mesure *est* la contribution.
- ❌ **uvgVPCCenc comme baseline forte.** **[V]** Linux/g++ uniquement, aucun support Windows/MSVC, et aucun timing par étage. Avec WSL cassé et achat matériel exclu, cette baseline n'a pas d'implémentation. → *Travaux futurs*, étiqueté comme tel.
- ❌ **La régression prédictive inter-séquences comme livrable promis.** Avec 4 séquences, on a n = 4 points de contenu contre ≥ 4 paramètres : degrés de liberté résiduels négatifs, modèle non identifiable. Les frames d'une même séquence ne sont pas des répliques indépendantes (pseudo-réplication, qu'un relecteur verra immédiatement). → On livre un modèle **intra-séquence** (où n est réellement grand) + une **table de coût** + un **classement de goulots**, et on déclare l'inidentifiabilité inter-séquences dans *Menaces à la validité*.
- ❌ **`D:\pcc`.** **[V]** Ce volume n'existe pas. Tout va sur `C:\pcc`.

---

## 2. Chaîne d'outils retenue

Ordre d'installation **strict** — chaque étape est une porte : si elle échoue, on s'arrête et on décide, on n'enchaîne pas.

| # | Composant | Version exacte | Commande | Temps **[E]** | Disque **[E]** |
|---|---|---|---|---|---|
| 0 | **Shell élevé** | — | `Start-Process powershell -Verb RunAs` | 1 min | 0 |
| 1 | **PawnIO** | dernière | installeur depuis `https://pawnio.eu/` (`PawnIO_setup.exe -install -silent`) | 10 min | < 50 Mo |
| 2 | **VS 2022 Build Tools** | 17.14.x | voir ci-dessous | 40–90 min | **6–8 Go** |
| 3 | **CMake** | **3.31.8** — PAS 4.x | `winget install --id Kitware.CMake --exact --version 3.31.8` | 5 min | ~100 Mo |
| 4 | **Python pkgs** | statsmodels, HardwareMonitor | `pip install statsmodels HardwareMonitor` | 3 min | ~150 Mo |
| 5 | **TMC2 + HM** | `release-v25.0` | clone + cmake + build | **2–5 h** | **5–8 Go** |
| 6 | **Données** | 8iVFBv2 + UVG-VPC | curl (§5) | 1,5–3 h réseau | ~7 Go archives + ~10 Go extrait |

**Total : ~1,5 jour de travail humain, 8–12 h d'horloge, ~30 Go de disque.** Sur 76,1 Go libres **[V]**, c'est confortable mais il faut supprimer chaque archive après extraction.

### Le piège CMake 4.x — vérifié, et il est réel

**[V]** `dependencies/tbb/CMakeLists.txt` déclare `cmake_minimum_required (VERSION 2.8.12 FATAL_ERROR)`. CMake 4.0 a **supprimé** la compatibilité sous 3.5 : ces appels sont désormais une erreur fatale. Le CMake courant de winget est 4.4.4. **[V]** La version 3.31.8 est bien disponible via `winget show --id Kitware.CMake --versions`.

→ **Installer 3.31.8. Vérifier `cmake --version` avant tout `cmake ..`.** Les Build Tools embarquent leur propre CMake : s'assurer que c'est bien le bon qui gagne dans le PATH. Échappatoire si on se retrouve coincé en 4.x : `-DCMAKE_POLICY_VERSION_MINIMUM=3.5`. **Ne jamais utiliser `-DENABLE_TBB=FALSE`** : TBB est *vendoré* dans l'arbre **[V, `dependencies/tbb/`]**, le désactiver ne retire aucune dépendance externe et détruit le facteur `nbThread` — c'est-à-dire tout le parallélisme qu'on veut étudier. (Note : TMC2 ne contient **aucun OpenMP** ; le parallélisme est **Intel TBB** **[V]**.)

### Commandes, dans l'ordre

```powershell
# --- Shell ÉLEVÉ. winget n'est pas dans le PATH -> chemin complet. [V]
$wg = "C:\Users\abdel\AppData\Local\Microsoft\WindowsApps\winget.exe"

# 1) PawnIO d'abord : c'est la porte de validation energie. Telecharger depuis pawnio.eu
#    puis verifier IMMEDIATEMENT (voir section 3, gate G1) avant d'installer 8 Go de compilateur.

# 2) MSVC. --includeRecommended est OBLIGATOIRE (sinon toolset/SDK manquants)
& $wg install --id Microsoft.VisualStudio.2022.BuildTools --exact `
  --accept-package-agreements --accept-source-agreements `
  --override "--passive --wait --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"

# 3) CMake 3.31.8 explicitement
& $wg install --id Kitware.CMake --exact --version 3.31.8 `
  --accept-package-agreements --accept-source-agreements

# 4) Python
python -m pip install statsmodels HardwareMonitor
```

### Construction de TMC2

```powershell
# NOUVEAU shell (PATH rafraichi)
cmake --version        # DOIT afficher 3.31.x. Sinon, STOP.

# Clone COMPLET - pas de sparse-checkout : CMakeLists.txt fait
# ADD_SUBDIRECTORY(dependencies) sans condition. [V]
cd C:\pcc
git clone --branch release-v25.0 https://github.com/MPEGGroup/mpeg-pcc-tmc2.git
cd mpeg-pcc-tmc2
git rev-parse HEAD   # attendu : d47e6ce879206b8a7881ecabce9e1ad2e8254a38  [V]

mkdir build; cd build
# HMLIB seul : on ne construit pas JM/VTM/SHM dont on n'a aucun usage.
cmake .. -G "Visual Studio 17 2022" -A x64 `
  -DUSE_HMLIB_VIDEO_CODEC=TRUE `
  -DUSE_HMAPP_VIDEO_CODEC=FALSE `
  -DUSE_JMAPP_VIDEO_CODEC=FALSE `
  -DENABLE_TBB=TRUE
# --parallel 4, pas 8 : 4 coeurs physiques a 15 W ; les hyperthreads
# ajoutent de la chaleur, pas du debit.
cmake --build . --config Release --parallel 4
```

Le `cmake ..` **a besoin du réseau** (il clone HM à la configuration). Le binaire attendu est `build\bin\Release\PccAppEncoder.exe` **[E — disposition multi-config MSVC, à confirmer après build]**.

**Décision architecturale : on construit UNE SEULE FOIS, avec HMLIB par défaut.** Le rapport *pipeline-stages* propose de mesurer HMLIB *et* HMAPP pour obtenir gratuitement le partage `user.self` / `user.children` ; c'est juste sur le fond — **[V]** `getDefaultCodecId()` renvoie HMLIB en premier, donc par défaut HEVC est en-process et `user.children == 0`, le partage gratuit disparaît. Mais HMAPP exige **une seconde chaîne de build complète** (l'app HM autonome). Avec un timebox de 1,5 jour, c'est une **extension optionnelle de semaine 6**, pas une partie du noyau. On obtient le partage HEVC/non-HEVC autrement : par les sondes de temps autour de `PCCVideoEncoder::compress` (§4), qui fonctionnent précisément *parce que* HEVC est en-process.

**Correction de nom à retenir** **[V, `doc/README.options.md`]** : le paramètre est **`minPointCountPerCCPatch`**. Les variantes `minPointCountPerCC` et `minPointCountPerCCPatchSegmentation` sont **toutes deux fausses** — la seconde a été inventée par un rapport en « corrigeant » le brief. Validation mécanique obligatoire après build : `PccAppEncoder.exe --help > options_reelles.txt`, puis diff contre notre table de facteurs. TMC2 rejette les options inconnues avec un échec opaque au démarrage.

Corrections confirmées à conserver **[V]** : `attributeQP` (et non `textureQP`) ; `levelOfDetailX` / `levelOfDetailY` (pas de scalaire `levelOfDetail`) ; `videoEncoder{Occupancy,Geometry,Attribute}CodecId` (pas de `codecId` unique) ; `videoEncoderPath` obsolète.

---

## 3. Stratégie de mesure énergétique

### Portes de validation — à franchir en Jour 1, dans cet ordre

| Porte | Test | Si ÉCHEC |
|---|---|---|
**G0** | Élévation réussie (`whoami /priv` montre `SeLoadDriverPrivilege`) | → Plan C direct. Tout RAPL meurt. |
**G1** | PawnIO installé **et** `PawnIo.IsInstalled == true` | → Plan B (pilote hubblo signé v0.0.5) |
**G2** | MSR `0x606` renvoie une valeur non nulle ; ESU = bits 12:8 | → Plan B |
**G3** | MSR `0x611` (PKG) **avance de façon monotone et plausible** sous charge soutenue | → Plan C |
**G4** | MSR `0x639` (PP0, cœurs) idem | → PKG seul, PP0 hors périmètre |
**G5** | MSR `0x641` (PP1, iGPU) avance sous une charge **iGPU dédiée** (pas V-PCC) | → iGPU **hors périmètre**, déclaré |

**Pré-engagement écrit, avant de voir les résultats :** si G5 échoue, l'attribution iGPU est hors périmètre et on l'écrit. PKG + PP0 suffisent pour S1. **On ne présentera jamais PP0 + PP1 comme sommant à PKG** : sur Tiger Lake l'iGPU partage le budget de puissance du package, ce ne sont pas des domaines additifs indépendants. **[À VÉRIFIER]** La validité de PP1/DRAM/PSys sur ce Lenovo précis est inconnue et aucune citation ne peut la régler — c'est le firmware OEM qui décide. DRAM est classiquement serveur-only ; PSys est souvent désactivé par l'OEM. **Budgéter l'hypothèse que seuls PKG et PP0 soient exploitables.**

### Instrumentation PRIMAIRE — `HardwareMonitor` + lecture MSR directe

```
pip install HardwareMonitor        # NOTE : le paquet PyPI s'appelle "HardwareMonitor",
                                   # PAS "PyHardwareMonitor". Il tire pythonnet.
```

**Justification pour ce CPU précis.** Tiger Lake-UP3 expose RAPL par MSR : `0x606` (unités), `0x611` (PKG), `0x639` (PP0), `0x641` (PP1). Résolution d'énergie = 1/2^ESU J, soit **61,04 µJ** pour l'ESU = 14 habituel sur client ; mise à jour du compteur **~1 ms**. Sous Windows il n'existe **aucune** interface standard : pas de `powercap` sysfs, et **[V]** `typeperf -q` ne montre aucun compteur d'énergie CPU. Il faut donc un pilote noyau signé. `HardwareMonitor` (wrapper de LibreHardwareMonitorLib) est le seul chemin qui n'exige ni compilateur, ni test-signing, ni redémarrage — à condition que PawnIO soit là.

Deux pièges au niveau du code source, décisifs :

1. **LHM convertit l'énergie en watts et jette les joules** : `sensor.Value = EnergyUnitsMultiplier * unchecked(energyConsumed - lastEnergyConsumed[i]) / deltaTime`. L'API publique donne des **W, pas des J**. → On appelle **`ReadMsr` directement** (la méthode est `public` et prend un index arbitraire) et on fait sa propre comptabilité en joules.
2. **Le capteur « CPU Graphics » (PP1) est délibérément sauté sous Windows** (`if (i == 2 && !OperatingSystem.IsUnix) continue;` — raison affichée dans le commentaire du code : dé-duplication d'UI avec le GPU). → PP1 ne s'obtient que par lecture directe de `0x641`, et seulement si G5 passe.

**Arithmétique de débordement — non négociable.** Les compteurs sont **32 bits sans interruption de débordement** ; le wraparound est un fonctionnement normal. Toujours :

```python
delta = (new - old) & 0xFFFFFFFF     # non signé 32 bits. JAMAIS une soustraction signée int64.
joules = delta * esu_multiplier
```

À 15 W PKG, t_overflow = 2³² × 61,04e-6 / 15 ≈ **17 500 s (~4,9 h)** ; sous rafale PL2 ~28 W, ~2,6 h. Nos exécutions durent des minutes, donc un débordement est improbable *dans une exécution* mais **pas impossible sur un lot entier**.

### Instrumentation de REPLI

- **Plan B — pilote RAPL Windows hubblo v0.0.5** (`ScaphandreDrv.sys` + `.cat` + `.inf` + `DriverLoader.exe`, **signé** depuis la v0.0.4 : « Providing properly signed driver files »). Donc pas de test mode. Le README du dépôt affirme encore l'inverse — **il est périmé, ce sont les notes de release qui tranchent**. Projet amont en panne (Scaphandre v1.0.3 ne publie **aucun asset**), donc acceptable en repli, pas en fondation. Contre-vérification possible : `WinPowerMonitor` (GPL-3.0, 1 Hz) — trop grossier pour un étage, bon pour recouper PKG.
- **Plan C — temps seul.** Temps par étage haute résolution + **aucun** chiffre d'énergie par étage. Une seule figure d'énergie par exécution entière si la batterie le permet (voir ci-dessous), sinon zéro. **Le projet reste livrable** : le classement des goulots, les IC, le modèle de coût et la table portable sont tous des livrables temporels.

### Pourquoi la batterie n'est PAS un repli pour l'énergie par étage

Mesuré ici, pas supposé : **[V]** `RemainingCapacity` quantifié à 10 mWh = **36 J/bit** ; rafraîchissement **4–5 s** ; `DischargeRate = 0` sur secteur. Un étage de 4 s à 12 W = 48 J = **1,3 quantum** → erreur de quantification de 75–100 % sur une observation. Atteindre 10 % de précision exige un étage de ~30 s ; 1 %, ~5 minutes. De plus la batterie est à **1697 cycles et 37 550/46 000 mWh (~82 % de la capacité de conception)** **[V]** : la jauge est une estimation firmware qui dérive, pas une énergie calibrée.

→ **La batterie est utilisée pour exactement un travail : une contre-vérification d'ordre de grandeur sur le périmètre (PKG vs machine entière), sur des charges en régime établi de ≥ 10 min.** On n'annonce **aucun ±% non mesuré** : on calibre empiriquement (5 exécutions d'une charge constante ≥ 10 min, comparer J-batterie vs J-RAPL-PKG sur la même fenêtre, publier l'écart observé comme bande d'accord). Intégration **rectangulaire / sample-and-hold**, pas trapézoïdale : le signal est maintenu en palier, le trapèze fabriquerait des rampes inexistantes.

### Périmètre énergétique — déclaration exacte (exigée par la checklist du sujet)

> **Périmètre primaire : domaine RAPL PKG (package CPU) uniquement.** Comprend les cœurs et l'uncore du package. **Exclut : écran, SSD, Wi-Fi, alimentation, ventilateur, DRAM.** PP0 (cœurs) est reporté séparément lorsqu'il est validé. PP1 (iGPU) est **hors périmètre sauf validation G5** ; sur Tiger Lake l'iGPU partage le budget du package, donc PP0 + PP1 ≠ PKG. DRAM et PSys sont **hors périmètre** (serveur-only / désactivés OEM — **[À VÉRIFIER]** par sonde). Le domaine est lu sur `MSR_RAPL_POWER_UNIT 0x606` dont la valeur ESU est consignée à chaque session.
>
> **PKG ≠ machine entière.** Sur un portable 15 W, l'écran, le SSD et le Wi-Fi représentent une part importante de la puissance système. C'est pourquoi une contre-vérification batterie (machine entière, régime établi, ≥ 10 min) est effectuée pour borner le rapport PKG/système.
>
> **Énergie active vs idle vs système.** Pour chaque session : une **ligne de base idle** de ≥ 60 s est mesurée (même protocole, machine au repos, après refroidissement). On publie **E_total** (intégrale brute) **et E_active = E_total − P̄_idle × T**. Les deux, jamais l'un seul.

### Unité de comparaison (exigée par la checklist du sujet)

| Niveau | Unité primaire | Unités secondaires |
|---|---|---|
Par groupe d'étages | **joules par GOF de 16 frames** (J/GOF) | part en % du total ; **J par million de points** ; puissance moyenne P̄ = E/T en W |
Par exécution | **joules par séquence encodée** | J par frame ; J par million de points ; J par Mo de bitstream |
Modèle de coût | **joules par million de points** et **joules par mégapixel d'atlas** | secondes équivalentes (via P̄) |

**Normalisation obligatoire par le nombre de points réel**, mesuré sur les en-têtes PLY (`element vertex N`), **jamais cité**. Toute comparaison inter-séquences se fait à unité normalisée, et la valeur brute est publiée à côté.

### Hygiène — appliquer puis **relire**, et consigner la relecture

```powershell
# Desactiver le turbo (reduit massivement la variance inter-executions)
powercfg -attributes sub_processor perfboostmode -ATTRIB_HIDE
powercfg -setacvalueindex scheme_current sub_processor PERFBOOSTMODE 0
powercfg -setdcvalueindex scheme_current sub_processor PERFBOOSTMODE 0
powercfg -setactive scheme_current

# RELIRE - c'est la valeur relue, pas la valeur voulue, qui va dans le journal Annexe C
powercfg /query scheme_current sub_processor > annexeC_powercfg_relu.txt
```

**Ne pas supposer que le turbo est éteint : le vérifier.** **[V]** La machine est en Modern Standby (S0 low-power idle, pas de S3), donc Windows peut arbitrer par-dessus un plan épinglé. Vérification : journaliser la fréquence atteinte sous charge soutenue via `Get-Counter '\Processor Information(_Total)\% Processor Performance'` et confirmer qu'elle ne dépasse pas la base 2,6 GHz. **[V]** `powercfg /srumutil` échoue déjà en status 5 ici, ce qui laisse craindre que les écritures `powercfg` soient aussi refusées — d'où l'obligation de relire.

Checklist hygiène, toutes consignées :
- **Secteur**, plan de puissance figé, **GUID consigné** (actuel : Balanced `381b4222-f694-41f0-9685-ff5bb260df2e` **[V]** — à changer et documenter).
- **Exclusion Defender** sur `C:\pcc` : l'analyse temps réel de milliers de gros `.ply` apparaîtra dans les chiffres d'énergie.
- **OneDrive : déplacer l'arbre de travail hors de OneDrive.** **[V]** Le répertoire projet est sous `OneDrive\Desktop` ; la synchronisation touchera les fichiers de sortie en pleine exécution. Tout va sous `C:\pcc`.
- Windows Update suspendu, navigateurs fermés, `powercfg /requests` vérifié.
- **Refroidissement fixe de 120 s entre exécutions** + **pré-chauffe** : un encodage de rodage avant chaque exécution mesurée, pour que toutes partent du même état thermique. L'exécution de rodage est **jetée**.
- Journaliser **par exécution** : température package, fréquence atteinte, état AC/DC, % batterie, `run_index`, horodatage.

**Le bridage thermique est la plus grande menace à la validité, plus grande que toute question de précision d'instrument.** Sur ce châssis 15 W, attendre PL2 (~28–35 W) pendant ~28 s puis décroissance vers PL1 (~15 W) **[E]**. L'ordre d'exécution change donc le résultat.

---

## 4. Découpage du pipeline en modules mesurables

### Ordre d'exécution vérifié

**[V, `PCCEncoder::encode`, `PCCEncoder.cpp:71`]**, avec les commentaires des auteurs de TMC2 :

`generateSegments` → `initializeContext` → `placeSegments` → (`placeTiles`) → `generateOccupancyMap` → `generateOccupancyMapVideo` + `videoEncoder.compress` → `generateBlockToPatchFromOccupancyMapVideo` → `generateGeometryVideo` → `compress` (D0/D1) → `generatePointCloud` → `generateAttributeVideo` → padding → `compress` (attribut) → `createPatchFrameDataStructure`.

**Fait structurel décisif : le pipeline n'est PAS une boucle frame par frame. Il est organisé par étage sur tout un Group-Of-Frames** (`groupOfFramesSize_ = 32` par défaut **[V]**). La segmentation tourne pour les 32 frames, *puis* l'occupancy pour les 32, etc.

→ **Conséquence favorable** : une sonde par étage donne naturellement **une mesure par étage par GOF**, chacune couvrant 16–32 frames. Chaque intervalle est donc déjà long — des secondes à des minutes — ce qui met tous les groupes bien au-dessus du plancher de 1 ms de RAPL.
→ **Conséquence défavorable** : **n = 1 par étage par exécution.** Les IC reposent **entièrement** sur les répétitions inter-exécutions. C'est pourquoi §5 fixe les répétitions avant tout.

Les dépendances de données interdisent de réordonner ou de sauter des étages : l'occupancy est encodée **avant** la génération des images de géométrie (car celle-ci consomme l'occupancy *reconstruite*), et la géométrie est entièrement encodée et le nuage reconstruit **avant** la génération des attributs.

### Liste finale des 7 groupes mesurés

| # | Groupe | Couvre | Point de sonde **[V]** | Variable de coût dominante |
|---|---|---|---|---|
**G1** | **Génération de patchs** | voxelisation, KD-tree, normales, segmentation initiale, raffinement, composantes connexes | `generateSegments` (variante GOF) | N × kNN × itérations |
**G2** | **Packing & placement** | tiling, `packFlexible`/`packTetris`, cohérence spatiale, GPA | `placeSegments` (+ `placeTiles`) | **nombre de patchs** |
**G3** | **Génération occupancy** | construction pleine résolution, EOM, sous-échantillonnage, block-to-patch | `generateOccupancyMap` + `generateOccupancyMapVideo` | aire d'atlas |
**G4** | **Image géométrie + padding** | `generateIntraImage`, `dilate3DPadding`, scaling, raw points | `generateGeometryVideo` | aire d'atlas × mapCount |
**G5** | **Image attribut + padding** | transfert d'attribut, `dilate`/push-pull/harmonique, group dilation | `generateAttributeVideo` + bloc padding | aire d'atlas × mapCount, mode de remplissage |
**G6** | **Sous-encodage vidéo** | HEVC pour occupancy + géométrie + attribut | **tous** les appels `PCCVideoEncoder::compress`, étiquetés par `PCCVideoType` | aire d'atlas × frames, QP |
**G7** | **Reconstruction, lissage & bitstream** | `generatePointCloud`, recherche PLR, lissage, atlas/SEI/écriture | boucle de reconstruction + `createPatchFrameDataStructure` | N, nombre de patchs |

### Où vont exactement les sondes

Tous les chemins relatifs à `source/lib/PccLibEncoder/source/` **[V]** :

- `PCCEncoder.cpp:71` — `PCCEncoder::encode` (encodage complet)
- `PCCEncoder.cpp` — `generateSegments`, `placeSegments`, `generateOccupancyMap`, `generateOccupancyMapVideo`, `generateGeometryVideo`, `generateAttributeVideo`, `createPatchFrameDataStructure`
- `PCCVideoEncoder.cpp` — `PCCVideoEncoder::compress` : **une seule sonde ici capture occupancy + géométrie + attribut**, à discriminer par `PCCVideoType`
- Sous-étages du segmenteur, pour le **temps uniquement** : `PCCPatchSegmenter.cpp:53` `compute` ; `:152` `convertPointsToVoxels` ; `:183` `applyVoxelsDataToPoints` ; `:217`/`:226` `initialSegmentation` ; `:542` `segmentPatches` ; `:1322` `refineSegmentation` ; `:1386` `refineSegmentationGridBased`
- `PCCNormalsGenerator.cpp` — `PCCNormalsGenerator3::compute`
- `../../PccLibCommon/source/PCCCodec.cpp` — `generatePointCloud` (**[À VÉRIFIER]** numéros de ligne non ouverts)

Note de nommage **[V]** : la classe est **`PCCPatchSegmenter3`** dans `PCCPatchSegmenter.cpp`.

### Technique de sonde : réutiliser le chronomètre de TMC2

Ne rien importer. **[V]** `PCCEncoder.cpp:45` inclut déjà `PCCChrono.h` :

```cpp
pcc::chrono::Stopwatch<std::chrono::steady_clock> sw;   // horloge murale, monotone
pcc::chrono::StopwatchUserTime                   swu;   // user self + children
```

Émettre **une ligne CSV par (GOF, étage)** : nom d'étage, wall ns, user-self ns, user-children ns, + variables de contenu (N, atlas W/H, nombre de patchs, frameCount, mapCount) + paramètres (`geometryQP`, `attributeQP`, `nbThread`, `occupancyPrecision`, `attributeBGFill`, `globalPatchAllocation`, `pointLocalReconstruction`, `gridBasedRefineSegmentation`) + hash du commit git. Ce CSV unique est tout le jeu de données et satisfait l'exigence d'artefacts de l'Annexe C.

**[V]** Le comptage du temps enfant sous Windows est correct et fiable : `PCCSystem.cpp` implémente `pcc::system()` sur `_WIN32` via `CreateProcessW` → `WaitForSingleObject` → `GetProcessTimes`, en accumulant dans `g_cumulative_time_children`.

### Semaine 1 : profil complet sans recompiler

**[V]** Les sept marqueurs stdout du segmenteur (`PCCPatchSegmenter.cpp:81,88,110,121,127,135,141` — « Converting points to voxels… », « Computing normals… », « Computing initial segmentation… », « Refining segmentation (grid-based)… » / « Refining segmentation… », « Applying voxels' data… », « Patch segmentation… ») plus `printf("generateOccupancyMap frame %zu: entireFrameSize:%zux%zu\n", …)` et le bloc `****TileInfo***Summary***` (qui imprime `patchCount`, `regPoints`, `rawPatch`, `rawPoints`, `eomPatch`, `eomPoints` par tuile).

→ **Un wrapper Python qui horodate stdout ligne par ligne donne un profil par étage complet, sans la moindre recompilation.** C'est le travail du Jour 2–3, et il fournit aussi l'**histogramme réel des durées d'étage** sur lequel on fixera ensuite le regroupement énergétique. Les logs `PCCLogger` (`LOG_ATLAS`, `LOG_TILES`, `LOG_PATCH` **[V]**) livrent gratuitement les **nombres de patchs et la géométrie des tuiles par frame** — nos régresseurs du modèle de coût.

### Pourquoi cette granularité est défendable

Quatre arguments, dont le dernier est la clause de repli du sujet appliquée explicitement :

1. **Chaque frontière de groupe est une vraie frontière dans `encode()`**, pas une découpe arbitraire — tous les points de sonde sont des appels de fonction vérifiés dans le source.
2. **Chaque groupe est pilotée par une variable de coût *distincte*** (N×kNN×itér. / nombre de patchs / aire d'atlas / aire×mapCount / QP). C'est ce qui rend le modèle de coût **identifiable** plutôt que colinéaire.
3. **Les fusions sont justifiées par la mesurabilité, et déclarées.** G3 fusionne construction + sous-échantillonnage parce que le sous-échantillonnage est une boucle serrée à 4 niveaux sur l'atlas, **[E]** très probablement de l'ordre de la milliseconde — sous toute résolution de compteur d'énergie. G7 fusionne reconstruction et métadonnées parce que l'écriture atlas/SEI/bitstream est **[E]** négligeable seule (proportionnelle au nombre de patchs) ; l'attacher à la reconstruction garde l'intervalle mesurable tout en laissant ~0 de temps non attribué.
4. **Clause de repli du sujet, pré-engagée par écrit avant les mesures** : seuil de granularité fixé à **10 ms** (10× la mise à jour RAPL de 1 ms). Tout étage mesuré sous 10 ms est **marqué non fiable** et fusionné avec son voisin contigu, le regroupement étant documenté. Au-dessus de 10 ms, la lecture aux frontières attribue l'énergie sans interpolation ni hypothèse de répartition. **G1 reste monolithique pour l'énergie mais ses six sous-chronomètres sont conservés pour le TEMPS** — c'est l'expression exacte du repli demandé : granularité fine là où les chronomètres le permettent, regroupement grossier là où le compteur d'énergie commande.

**[À VÉRIFIER]** L'affirmation « les étages V-PCC durent des centaines de ms à des secondes » est une **hypothèse**, pas une mesure. Le profil temporel de la semaine 1 la tranche. Si la majorité des étages hors-encodage tombent sous 10 ms, la méthode « primaire » devient le repli — et il faudra le dire.

**Test de clôture — avec la correction qui compte.** Σ(G1…G7) doit retrouver le temps de `PccAppEncoder`, et le **résidu non attribué** est publié comme un chiffre à part. Mais : **le test doit comparer wall contre sondes wall, et user contre sondes user, séparément.** Avec `nbThread > 1`, les étages TBB parallèles font que **Σ(user) > wall est ATTENDU**, pas une sonde mal placée. Confondre les deux produirait un faux diagnostic de bug.

### Deux corrections de défauts, à intégrer dans la matrice

- **[V] `gridBasedRefineSegmentation_ = true`** (`PCCEncoderParameters.cpp:63`), alors que `gridBasedSegmentation_ = false` (ligne 46). Un rapport affirme les deux à `false` et en conclut qu'on obtient « le raffinement kNN exhaustif lent » — **c'est l'inverse : le défaut donne le chemin rapide grid-based.** L'équipe aurait cherché à expliquer un point chaud que la configuration par défaut évite largement, et aurait pu attribuer le timing plat à un bug de mesure. Les défauts liés sont dérivés (ligne 64-66) : `maxNNCountRefineSegmentation_ = 1024`, `iterationCountRefineSegmentation_ = 10`, `voxelDimensionRefineSegmentation_ = 4`. → On en fait un **facteur explicite** (true vs false) ; le marqueur stdout désambiguïse gratuitement à l'exécution (« (grid-based) » présent ou absent).
- **[V] Confusion de configuration inter-séquences, confirmée** : `cfg/common/ctc-common.cfg:19` donne `iterationCountRefineSegmentation: 10`, mais `cfg/sequence/longdress_vox10.cfg:11` **l'écrase à 50**, et `basketball_player_vox11.cfg` / `dancer_vox11.cfg` à **20**. Les configs se cascadent : le `--config` le plus tardif gagne. → **Comparer longdress à loot avec les configs CTC compare des configurations autant que des contenus — un facteur 5× sur l'étage dont on fait l'hypothèse qu'il domine.** Décision ferme : **on épingle `iterationCountRefineSegmentation: 10` identiquement sur toutes les séquences** pour le plan principal, afin que le contenu soit le seul facteur variable ; et on garde le contraste **10 vs 50 sur longdress** comme **ablation contrôlée à un seul facteur** (c'est une expérience quasi gratuite offerte par les configs officielles). On dump la configuration effective entièrement résolue de chaque exécution dans les artefacts, pas seulement la liste des fichiers de config.

---

## 5. Plan expérimental chiffré

### Règle de calibration — avant tout engagement

**Aucun budget d'exécution n'est accepté avant que le pilote ait chronométré un encodage réel.** Les estimations des rapports sont contradictoires et non sourcées (un rapport code `90 s/exécution` en littéral dans son simulateur, sans aucun timing V-PCC). Les chiffres publiés qu'on peut citer : **~101 s/frame** en moyenne pour TMC2 ; **177,87 s** pour longdress sur un i7-8700K desktop à 3,7 GHz avec 64 Go. Sur un 4 cœurs 15 W bridé, c'est **plusieurs fois plus lent [E]**.

Multiplication du balayage « déjà spécifié » proposé par un rapport (5 séquences × 5 débits × 3 conditions × 4 niveaux de threads × 5 répétitions × 32 frames) : **1 500 exécutions = 49 à 141 jours en continu**. Infaisable d'un facteur ~50. Même en retirant les threads : 12 à 35 jours. Et la communauté de référence elle-même ne peut pas se payer les répétitions (le papier uvgVPCCenc indique que ses résultats TMC2 sont « based on a single run due to its long encoding times »).

**→ On budgète à l'envers : on fixe les heures disponibles, puis on en dérive le plan.**

**Budget de calcul : 60 h d'encodage au total**, en lots nocturnes sur ~3 semaines.

### Plan principal — fixé

| Élément | Valeur | Justification |
|---|---|---|
**frameCount** | **16** (une demi-GOF), à partir du `startFrameNumber` CTC | Compromis assumé et déclaré. 32 frames est la pratique CTC mais double le budget ; 16 reste un intervalle long devant tout plancher d'instrument. **On le justifie explicitement au lieu de revendiquer une conformité CTC qu'on ne peut pas payer.** |
**Séquences** | **4** : loot, longdress, soldier (8iVFBv2) + Gymnast_vox10 (UVG-VPC) | Noyau minimal du sujet. Portée du nombre de points **523 k → 1 060 k (2,03×)**. loot ↔ longdress : nombres de points quasi égaux (−2 %) mais complexité de patchs très différente ⇒ **isole le terme de patchs du terme de taille**. |
**Débit** | **r3 seul** (`geometryQP 24`, `attributeQP 32`, `occupancyPrecision 4` **[V]**) | Point de fonctionnement CTC médian. r1/r5 passent en ablation. |
**Condition** | **2** : `ctc-all-intra` vs `ctc-random-access` | Le contraste le plus fort : all-intra supprime le coût inter-frame et isole les étages par frame. |
**nbThread** | **2** : 1 et 4 | **[V]** Le défaut est `nbThread_ = 1` (`PCCEncoderParameters.cpp:137`) — la configuration « sortie de boîte » est donc effectivement mono-thread pour les étages TBB. 1 = baseline naïve, 4 = cœurs physiques. **8 (SMT) passe en expérience annexe** : sur 4 cœurs physiques en code compute-bound, le SMT aide rarement, et chaque niveau de thread coûte un tiers du lot. |
**Répétitions** | **5** sur toute la grille, **puis 10** sur les 4 cellules portant les affirmations principales | n=3 donne un IC de ±24 % — inutilisable pour classer des goulots. n=5 le réduit de moitié. |
**Randomisation** | **Un seul mélange sur le lot entier, graine consignée** | Voir ci-dessous — c'est non négociable. |

**Décompte : 4 séquences × 1 débit × 2 conditions × 2 threads = 16 cellules × 5 répétitions = 80 exécutions.** Plus 4 cellules × 5 répétitions supplémentaires = **100 exécutions mesurées**, plus 100 exécutions de pré-chauffe jetées.

**Horloge estimée [E]** : à 16 frames et **[E]** 60–200 s/frame sur cette machine, une exécution = 16–53 min. À quoi s'ajoutent 120 s de refroidissement et la pré-chauffe. **100 exécutions ≈ 40–95 h.** C'est au-dessus du budget de 60 h dans le pire cas → **c'est précisément pourquoi la calibration du pilote est une porte, pas une formalité.** Si l'exécution réelle dépasse ~35 min, on descend à **8 frames** et on le déclare ; si elle est sous ~15 min, on remonte à 32 frames ou on rajoute `nbThread = 8`.

### Pilote — obligatoire, Jour 4–5

**1 séquence (loot) × 2 conditions × 2 threads × 3 répétitions = 12 exécutions.** Objectifs : (i) mesurer la durée réelle par exécution pour figer le budget ; (ii) mesurer σ de chaque étage pour confirmer le nombre de répétitions ; (iii) **obtenir l'histogramme des durées d'étage** et donc fixer la carte de regroupement à 10 ms ; (iv) vérifier que le plus court étage est résoluble du tout (déclencheur de repli).

### Randomisation — la raison chiffrée, et c'est un résultat de méthode

Simulation d'un ralentissement thermique de 25 % au fil d'une session, avec **aucun effet réel** entre deux configurations A et B :

| n par config | ordre groupé (tout A, puis tout B) | ordre entrelacé / randomisé |
|---|---|---|
5 | **faux positifs = 50,2 %** | 1,3 % |
10 | **84,2 %** | 1,6 % |
15 | **95,4 %** | 1,2 % |

Enchaîner tout A puis tout B sur ce portable 15 W donne **84 % de chances de « découvrir » une différence significative qui n'existe pas**, à n = 10. **Le taux d'erreur AUGMENTE avec les données** — signature d'un biais, pas d'un bruit. La randomisation rétablit le nominal.

**Ce tableau va dans le papier.** Il transforme « nous avons randomisé parce que l'Annexe C le demande » en « nous avons randomisé parce que l'alternative a un taux de faux positifs mesuré de 84 % sur ce matériel ». C'est l'une des deux contributions méthodologiques du travail.

```python
import itertools, json, numpy as np, pandas as pd

SEED = 20261006
rng  = np.random.default_rng(SEED)
SEQS = ["loot", "longdress", "soldier", "Gymnast_vox10"]
grid = list(itertools.product(SEQS, ["all-intra", "random-access"], [1, 4], range(5)))
order = rng.permutation(len(grid))
plan = pd.DataFrame([grid[i] for i in order],
                    columns=["sequence", "condition", "threads", "rep"])
plan["run_index"] = range(len(plan))
plan.to_csv("run_plan.csv", index=False)
json.dump({"seed": SEED, "n_runs": len(plan)}, open("run_plan_meta.json", "w"))
```

**Un seul mélange sur tout le lot — pas un mélange à l'intérieur de chaque configuration.** Journaliser `run_index` et l'horodatage de chaque exécution.

### La confusion d'ordre INTRA-exécution — le point que les rapports manquent

La randomisation corrige le biais **inter**-exécutions. Elle ne corrige **pas** le fait que l'ordre des modules V-PCC est **imposé par le codec** : G1 tourne toujours sur une puce froide, G6 toujours sur une puce chaude. Les *parts* d'énergie par module sont donc confondues avec la position thermique.

**Traitement explicite, et c'est une expérience, pas une excuse :**
1. **Pré-chauffe systématique** avant chaque exécution mesurée → toutes les exécutions partent du même état thermique (supprime la dérive inter-exécutions, pas l'ordre intra).
2. **Journaliser température et fréquence à la même cadence que la puissance, et les PUBLIER comme résultats**, pas seulement comme artefacts.
3. **Tester la confusion directement** : comparer les parts par module entre `all-intra` (qui supprime les étages inter-frames) et `random-access`. Si les parts se déplacent au-delà des IC, la position thermique compte et on le quantifie.
4. **Déclarer dans *Menaces à la validité*** : « les parts d'énergie par module sont mesurées à la position que chaque module occupe dans l'ordre imposé par le codec ; sur une puce bridée à 15 W, cette position est elle-même un facteur que nous ne pouvons pas randomiser. »

### Données — chemins et commandes corrigés

**[V] `$dst = "C:\pcc"` — il n'y a pas de disque D:.** Chaque `curl` d'un rapport écrivait vers un chemin inexistant.

Trois corrections d'URL/fait **[V]** :
- `https://ultravideo.fi/UVG-VPC/licence.pdf` → **404**. Le bon fichier est **`license.pdf`**. Sans `-f`, curl écrit le corps du 404 sur le disque : on se retrouve avec un fichier nommé comme une licence qui est une page d'erreur, **dans le lot d'artefacts de conformité**. → **`-f --fail-with-body` sur CHAQUE curl.**
- La prétendue chaîne de certificats incomplète de `plenodb.jpeg.org` : **fausse**, HTTPS répond 200 sans `-k`. On utilise HTTPS et on supprime ce paragraphe.
- `cfg/sequence/` contient **16 fichiers, pas 7** — 8 séquences × variantes `-lossless`. On écrit « 8 séquences CTC, 16 fichiers de configuration dont les variantes lossless ».

```powershell
$dst = "C:\pcc\data"      # PAS D: - inexistant. PAS OneDrive.
New-Item -ItemType Directory -Force $dst | Out-Null
$free = (Get-PSDrive C).Free/1GB
if ($free -lt 40) { throw "Moins de 40 Go libres ($([math]::Round($free,1)) Go) - STOP" }

# 8iVFBv2 - HTTPS, et -f pour que les erreurs HTTP ne soient pas ecrites sur disque
"longdress","loot","soldier" | ForEach-Object {
  curl.exe -L -f --retry 3 -o "$dst\$_.zip" "https://plenodb.jpeg.org/pc/8ilabs/$_.zip"
}
curl.exe -L -f -o "$dst\8i_license.pdf" "https://plenodb.jpeg.org/pc/8ilabs/license.pdf"

# UVG-VPC - "license.pdf", pas "licence.pdf"
curl.exe -L -f --retry 3 -o "$dst\Gymnast_vox10.tar.gz" "https://ultravideo.fi/UVG-VPC/Gymnast_vox10.tar.gz"
curl.exe -L -f -o "$dst\uvgvpc_license.pdf" "https://ultravideo.fi/UVG-VPC/license.pdf"

# Verifier les tailles AVANT extraction (Content-Length confirmes independamment)
# longdress 1 635 191 404 | loot 1 201 242 833 | soldier 1 748 391 289 | Gymnast_vox10 1 219 673 114
Get-ChildItem $dst\*.zip,$dst\*.tar.gz | Select-Object Name,Length

Get-FileHash $dst\*.zip,$dst\*.tar.gz -Algorithm SHA256 | Export-Csv $dst\checksums.csv
```

**Plan disque, explicite :** archives ≈ 5,8 Go → supprimer **chaque archive immédiatement après extraction** ; ne garder **que la fenêtre de 16 frames** par séquence et supprimer les ~284 autres frames. Budget en régime : ~3 Go de PLY + ~1 Go de bitstreams/logs + ~8 Go d'arbre de build = **~12 Go**, sur 76,1 Go libres **[V]**.

**[V] `keepIntermediateFiles` : à activer UNE SEULE FOIS** (sur une exécution non chronométrée) pour inspecter les atlas et confirmer la variable d'aire d'atlas, puis **désactivé**. Les dumps RGB/YUV/bin non compressés sur un SSD de portable, répétés sur 100 exécutions, représentent des dizaines de Go et pollueraient directement les mesures d'énergie.

**On ne décime PAS les PLY soi-même.** Écrire son propre décimateur injecte une transformation non caractérisée dans la variable qu'on doit le plus pouvoir croire. Si le facteur de résolution est voulu, il vient des versions **vox9/vox10 officielles de BlueSpin** (0,36 + 1,48 Go) — même sujet, même mouvement, même pipeline de voxelisation, deux profondeurs de bits. **vox11 (5,52 Go) et vox12 (14,5 Go) sont retirés du plan** : avec 15,7 Go de RAM, l'encodage V-PCC à vox11 risque le swap, ce qui contaminerait les mesures d'énergie par des E/S de pagefile.

---

## 6. Modèle de coût et statistiques

### Formes de modèle — on en ajuste trois et la comparaison *est* la contribution

**M0 — baseline naïve** (exigée par l'Annexe C) : `E_étage = moyenne(E_étage)`, indépendant du contenu. Tout modèle incapable de battre M0 n'est pas un modèle. On publie son MAPE.

**M1 — linéaire** : `E = β₀ + β₁·N_points + β₂·N_patchs + β₃·threads⁻¹ + ε`

**M2 — loi de puissance log-log (baseline forte, et la seule physiquement motivée)** :
`log E = α + γ₁·log N_points + γ₂·log(aire_atlas) + γ₃·log N_patchs + ε`
Les γ sont des **exposants d'échelle** interprétables : γ₁ ≈ 1 ⇒ linéaire en points (borné balayage/flux) ; γ₁ ≈ 2 ⇒ borné voisinage/paires ; γ₁ ≈ 1,33 ⇒ effets surface-volume. Les étages V-PCC sont dominés par des boucles par point et par patch, donc des lois de puissance par construction. Le log stabilise aussi les résidus asymétriques (bruit multiplicatif → additif), ce qui corrige l'hétéroscédasticité qui casserait les erreurs-types de M1.

**M3 — non linéaire** : `HistGradientBoostingRegressor`.
**Attendu et pré-enregistré : M3 perd sur la généralisation inter-séquences.** Avec 4 séquences, un ensemble d'arbres ne peut pas apprendre une loi de contenu à partir de 4 valeurs de `N_points`. **On l'ajuste, on publie qu'il perd en LOSO, et on présente cela comme un résultat négatif légitime** sur la taille d'échantillon — pas sur la non-linéarité en soi. **Usage correct de M3 : la dimension des PARAMÈTRES** (condition × threads), où il y a de vraies cellules et de vraies interactions. Là, il peut légitimement gagner.

### Multicolinéarité — le problème est définitionnel, pas statistique

**Résultat critique, vérifié sur les chiffres réels des séquences :**

```
logD = logN - 2·logR            (résidu : 8,3e-16)
VIF(logN, logR, logD) = [inf, inf, inf]
```

La densité n'est pas seulement *corrélée* à N et à la résolution : si on la définit comme `N_points / résolution²` (le proxy naturel de densité surfacique), c'est une **combinaison linéaire exacte** des deux autres en espace log. La matrice de conception est **singulière**. OLS échouera ou renverra silencieusement un membre arbitraire d'une famille de solutions, avec des erreurs-types absurdes.

**Aucun élagage par VIF ni aucune régularisation ridge ne corrige l'interprétation. Il faut choisir 2 des 3 et le dire.**

→ **On garde `log N_points` et `log aire_atlas`. On ÉCARTE la densité comme régresseur** ; elle n'apparaît que comme statistique descriptive de contenu.

Même après, la colinéarité reste sérieuse : **VIF(logN, logR) = 13,3**, au-dessus du seuil conventionnel de 10, parce que 4 séquences sur 5 partagent la résolution 1024 (corr = 0,962). On **centre et standardise** tous les prédicteurs, et on **déclare qu'on ne peut pas séparer N de la résolution** — le coefficient de l'un ou l'autre n'est pas individuellement identifié. C'est une menace à la validité interne, pas un détail.

**Note honnête sur le remède proposé par un rapport** (« sous-échantillonner / re-voxeliser pour décorréler N de la résolution — l'amélioration méthodologique de plus grande valeur »). Le raisonnement statistique est correct, mais le coût est chiffré à zéro alors qu'il multiplie le jeu de données **et** le nombre d'exécutions, et `open3d` n'est pas installé. De plus, le sous-échantillonnage change la densité — justement une propriété de contenu que le modèle cherche à expliquer, donc la décorrélation est partiellement confondue avec l'objet de la mesure. **→ Extension facultative de semaine 6, sur 4 frames par variante seulement, et déclarée comme points de contenu synthétiques qui réduisent le problème d'identification sans augmenter réellement n = 4.**

### Intervalles de confiance — l'intervalle t, pas le bootstrap percentile

Couverture mesurée d'IC 95 % :

| scénario | n | **t** | bootstrap percentile | BCa |
|---|---|---|---|---|
asymétrie faible | 5 | **0,941** | 0,811 | 0,798 |
modérée | 5 | **0,927** | 0,781 | 0,777 |
modérée | 10 | **0,922** | 0,870 | 0,860 |
**queue thermique lourde** | 10 | **0,852** | 0,814 | 0,811 |

Le bootstrap percentile **sous-couvre sévèrement** (0,78 réel contre 0,95 nominal à n = 5), parce qu'il ne peut pas voir la masse de distribution au-delà de l'échantillon observé ; ses intervalles sont plus étroits mais **faux**. BCa ne sauve rien à ce n.

**Nuance honnête à ne pas masquer :** sous le scénario à queue thermique lourde — le plus réaliste pour ce matériel — **l'intervalle t sous-couvre AUSSI** (0,852 à n = 10). Il est donc **le moins mauvais, pas conservateur**. La conclusion honnête est que **ce sont les valeurs aberrantes thermiques, et non la formule d'intervalle, qui sont le problème contraignant**. Cela renforce l'argument pour les refroidissements et pour la publication de toutes les valeurs brutes.

→ **Primaire : `moyenne ± t₀,₉₇₅,ₙ₋₁ · s/√n`.** Bootstrap réservé aux statistiques sans erreur-type analytique (IC sur un *ratio* de parts d'étages, sur R²), en déclarant qu'il est anti-conservateur. **Médiane et les 5 valeurs brutes imprimées** — avec n = 5, imprimer les cinq nombres est la présentation la plus honnête possible, et l'Annexe C exige les brutes de toute façon.

**IC sur un ratio de parts :** un IC sur un ratio n'est **pas** moyenne ± 1,96·SE — le dénominateur est lui-même aléatoire et corrélé au numérateur. On utilise un **bootstrap sur le ratio** et on le nomme. Et puisque 7 parts somment à 1, elles sont **compositionnelles et non indépendantes** : on publie **une seule déclaration d'incertitude conjointe** sur la composition, pas 7 IC indépendants qui seraient mutuellement incohérents.

**Comparaisons appariées.** Les étages sont mesurés dans la même exécution, donc les comparaisons inter-étages sont **appariées** : `scipy.stats.ttest_rel` ou Wilcoxon signé sur les différences de P̄ par exécution. Mesuré : pour détecter un effet réel de 3 % sous dérive, le test apparié sur log-ratio a une puissance de 0,115 à n = 10 contre 0,030 non apparié — les deux sont faibles (un effet de 3 % est quasi indétectable à ce n, ce qui mérite d'être dit), mais l'appariement donne ~4× la puissance.

### Détection de dérive — diagnostic obligatoire

1. **Tracer la métrique contre `run_index`** avec LOWESS — **figure exigée** dans la section reproductibilité.
2. **Spearman** des résidus contre `run_index` (`scipy.stats.spearmanr`) : publier ρ et p.
3. **Mann-Kendall** sur les résidus, ou régression du résidu sur `run_index` + test t de la pente.

Si une dérive est détectée : inclure `run_index` (ou une covariable mesurée de température/fréquence) comme régresseur de nuisance, et publier les effets **ajustés**. Si Spearman reste significatif même après les refroidissements, publier l'amplitude et le déclarer comme limite de la mesure sur portable grand public.

### Validation — grouper par SÉQUENCE, jamais par exécution

- **LOSO-CV sur les 4 séquences d'entraînement** = sélection de modèle (M1 vs M2 vs M3, choix des prédicteurs). 4 plis.
- **Séquence tenue à l'écart (ElegantDance_vox10)** = une seule estimation confirmatoire. **On y touche UNE FOIS, à la fin, après gel de tous les choix.**

`sklearn.model_selection.LeaveOneGroupOut` avec `groups = sequence_id`. **Un k-fold aléatoire sur les 700 lignes est la manière la plus probable pour ce projet de produire une réponse fausse** : les répétitions d'une même séquence à la fois en train et en test font fuiter l'identité du contenu et produisent une erreur frauduleusement basse.

**Sur le choix des fenêtres d'ElegantDance :** un rapport propose les frames 0–31 et 100–131 comme « deux points de fonctionnement réellement différents » en invoquant un balancement de ±34 % du nombre de points — mais les indices de frame du min et du max ne figurent nulle part. **Les fenêtres sont affirmées, pas dérivées.** → **On parse `element vertex N` dans tous les en-têtes PLY d'ElegantDance (gratuit, aucun encodage) et on laisse les données choisir les deux fenêtres de 16 frames qui minimisent et maximisent réellement le nombre moyen de points.**

**MVUB/ricardo9 est retiré du plan.** La « sonde hors distribution » change plusieurs choses à la fois (512³ vs 1024³, capture frontale 4 caméras vs 42, autre époque et autre pipeline de voxelisation) : quand le modèle échoue, on n'apprend rien sur le *pourquoi*. Invoquer la clause de résultats négatifs du sujet ne blanchit pas une comparaison non contrôlée — cette clause protège les résultats nuls **bien caractérisés**. Si on veut une extension, c'est BlueSpin vox9-vs-vox10, qui ne fait varier qu'une chose.

### L'estimation de CV est elle-même instable — la publier comme intervalle

LOSO-MAPE simulé à n = 5 avec une vraie loi de puissance et un bruit réaliste : **moyenne 11,6 %, écart-type 6,6 %, plage 95 % [3,0 % ; 28,3 %]**.

L'estimation ponctuelle de l'erreur de validation a une **dispersion de ±10 points**. **On ne publie JAMAIS « MAPE = 11,6 % » comme un nombre.** On publie les **4 erreurs par pli individuellement** plus la plage. Avec 4 plis, un tableau de 4 lignes est plus honnête et plus informatif que n'importe quelle statistique résumée.

### Métrique d'erreur — définie par formule, pas par nom

Deux pièges à corriger :
1. `np.abs(np.expm1(pred - yd)).mean()` est l'erreur relative de la prédiction en **espace log**, pas le MAPE du manuel. De plus, rétro-transformer un ajustement log par `exp()` donne la **médiane** conditionnelle, pas la moyenne : les prédictions en joules sont **biaisées vers le bas**. → **On définit la métrique par sa formule dans le papier, on déclare qu'elle est calculée en espace log, et on applique une correction de smearing (ou on ajuste sur l'échelle d'origine) avant de publier des joules.**
2. **Le seuil « MAPE < 25 % » est écarté** : il tombe à l'intérieur de la plage de bruit [3 % ; 28,3 %], donc il peut être franchi ou raté par pur hasard. Pré-enregistrer un seuil que notre propre simulation montre non discriminant est pire que n'en pré-enregistrer aucun.

**On publie MAPE en primaire** (l'énergie couvre des ordres de grandeur entre étages, et l'erreur relative est ce à quoi sert un modèle de coût), **plus RMSE en joules à côté** (l'Annexe B interdit un chiffre relatif sans la valeur absolue et sa variabilité), **plus le MAPE par étage** (un modèle peut être excellent sur l'étage dominant et nul sur un étage court ; l'agrégat le cache). **R² n'est pas un titre** : avec 4 points de contenu, il est quasi dénué de sens et trivialement gonflé.

### Barre de succès — fixée AVANT de voir la séquence de test

1. **M2 bat M0 sur CHAQUE pli LOSO** (la cohérence de direction compte plus que l'amplitude à n = 4).
2. Les exposants γ ont le **signe physiquement attendu** et une amplitude plausible (γ₁ ∈ [0,5 ; 2]).
3. **Le CLASSEMENT des goulots est stable** sur tous les plis et toutes les répétitions.

**C'est le critère n° 3 qui est le vrai critère de succès, pas la précision prédictive.** Un modèle qui se trompe de 30 % en amplitude mais classe correctement les étages à chaque fois a atteint l'objectif déclaré du projet. On le dit explicitement.

### Relation énergie / temps — à établir, pas à supposer

**Attendu : E ≈ P̄·T avec P̄ quasi constante.** Sur une puce 15 W en pipeline CPU-bound, le package se cale près de sa limite de puissance soutenue dès qu'il est occupé.

**Étape 1 — régresser E sur T par étage et tester l'ordonnée.** `E = a + b·T` : `b` = puissance moyenne (W) ; `a ≠ 0` ⇒ surcoût énergétique fixe par invocation (création de processus/threads, E/S, chauffe de cache) **non** proportionnel au temps. Détectabilité mesurée (n = 30, bruit 5 %) : un offset de **20 J est détecté de façon fiable** (p < 0,05 dans 100 % des cas), **5 J ne l'est pas** (37 %), et 0 J donne un taux d'erreur de type I correct (0,9 %). On publie l'ordonnée avec son IC dans tous les cas, et on dit ce qu'on pouvait et ne pouvait pas résoudre.

**Étape 2 — comparer P̄ = E/T entre étages** (test apparié). Puissance mesurée : **9 W vs 14 W détecté avec certitude dès n = 5** ; 11 vs 12 W nécessite n ≈ 10 ; **0,5 W est hors de portée — on le déclare comme limite de résolution, pas comme « pas de différence ».**

> ⚠️ **Avertissement qui conditionne tout le §5 statistique.** Ces tables de puissance supposent un bruit relatif de ~5 % sur E et T. **Si l'énergie passe par la batterie, le plancher d'instrument est de 36 J/bit** **[V]** — environ un ordre de grandeur pire. **Les détections ci-dessus NE survivent PAS à l'instrument faible.** → Si on tombe en Plan C, il faut **refaire l'analyse de puissance avec un terme de quantification (uniforme ±18 J)** avant de promettre une seule de ces détections, et publier le plancher de 36 J et les 82 % de santé batterie dans *Menaces à la validité*.

**Étape 3 — publier R² de E sur T.** Si R² > 0,98 et que les P̄ par étage se recouvrent dans leurs IC, la puissance constante est établie.

**Formulation du résultat — comme une RÉDUCTION, pas un échec :**

> Sur cette plateforme, l'énergie par étage est prédite par le temps par étage à X % près, parce que le package fonctionne à une puissance moyenne quasi constante imposée thermiquement. Le modèle de coût énergétique se **réduit** donc à un modèle temporel, avec une unique constante de plateforme mesurée P̄ = … W (IC 95 % …).

Pourquoi c'est une vraie contribution : (1) **c'est utilisable** — on profile avec un chronomètre, sans pilote MSR, sans admin, sans wattmètre, et on obtient une estimation d'énergie : c'est exactement la *table de coût portable* qu'est l'extension du sujet ; (2) **c'est falsifiable avec une portée mesurée** — on prédit où ça casse (une puce desktop 45 W avec de la marge, ou un étage déporté sur GPU), ce qui est la « prochaine étape » demandée par l'Annexe A §12 ; (3) **le résultat intéressant est tout étage qui VIOLE la relation** — un étage à P̄ nettement plus basse est borné par la bande mémoire et *laisse le CPU au ralenti*, information invisible dans un profil temporel pur et précisément celle dont un optimiseur a besoin ; (4) **cela transforme la distinction énergie/temps en constat empirique au lieu d'une hypothèse** — la plupart des papiers du domaine supposent l'un ou l'autre.

Discipline de formulation (Annexe B, « Interprétation ») : séparer **observation** (E et T sont proportionnels, R² = …), **inférence** (le package est limité en puissance pendant ces étages) et **spéculation** (cela se généralise probablement à d'autres puces mobiles basse consommation). **La troisième phrase n'emprunte pas la confiance de la première.**

### Baselines — redéfinies pour être réellement exécutables

L'Annexe C exige une baseline forte **et** une baseline naïve. uvgVPCCenc ne peut pas remplir ce rôle **[V : Linux/g++ uniquement, pas de timing par étage]**. **On redéfinit la paire entièrement à l'intérieur de TMC2** :
- **Baseline naïve** : `nbThread = 1`, tous les réglages par défaut (**[V]** c'est littéralement la configuration sortie de boîte, puisque `nbThread_ = 1` est le défaut).
- **Baseline forte** : la meilleure configuration TMC2 atteignable — `nbThread = 4`, `gridBasedRefineSegmentation = true`, `iterationCountRefineSegmentation` épinglé.

Cela satisfait l'intention de l'Annexe C sur du matériel qu'on possède. uvgVPCCenc reste dans le papier **uniquement en travaux futurs, étiqueté comme tel**.

### Résultats négatifs — pré-engagés par écrit

L'Annexe B pénalise la suppression des expériences défavorables ; les pré-enregistrer nous protège.

1. **Un étage trop court pour être résolu** → publier la résolution d'instrument mesurée, la durée de l'étage, et invoquer la clause de repli (regrouper + documenter). Quantifier le plancher.
2. **Aucune différence significative entre configurations** (probable pour 4 vs 8 threads) → énoncé d'équivalence avec l'IC : « la différence est dans ±X % ; nous excluons des effets supérieurs à X % mais ne pouvons pas exclure des effets plus petits. » **Ne jamais écrire « pas de différence » pour « non significatif ».**
3. **M3 ne généralise pas** à la séquence tenue à l'écart → attendu, publié comme information sur la taille d'échantillon.
4. **L'énergie n'ajoute rien au temps** → reformulé en réduction avec la constante de plateforme.
5. **Les coefficients N et résolution ne sont pas séparément identifiables** → publier le VIF et l'exclusion de la densité comme constat définitionnel.
6. **Dérive thermique détectée et non entièrement supprimable** → publier l'amplitude et l'ajustement.
7. **Le SMT (8 threads) est plus lent ou moins efficace que 4** → fréquent et contre-intuitif ; publier l'énergie par exécution, pas seulement le temps.

### Figures exigées

**Charger la compétence `dataviz` avant d'écrire le moindre code de tracé.**

1. **Décomposition empilée de l'énergie par module** — une barre par séquence, 7 segments, en joules ; annoter les parts en % ; barres d'erreur sur le total.
2. **Temps par module** — même disposition en secondes, placée à côté de la fig. 1 pour que la structure énergie-vs-temps soit visuellement comparable.
3. **Importance des facteurs** — barres horizontales groupées : coefficients standardisés (±IC 95 % HC3), η² partiel, importance par permutation.
4. **Erreur de prédiction sur la séquence tenue à l'écart** — prédit vs réel, log-log, référence y = x, marqueurs par étage, MAPE par étage annoté.
5. **Énergie vs temps par étage** avec droites ajustées — la preuve du §5 ; la pente est la puissance moyenne.

Plus deux diagnostics : **métrique vs `run_index`** (dérive) et **plancher de résolution mesuré** par étage.

### Importance des facteurs — trois vues, et leur accord est l'argument

1. **Coefficients standardisés** de M2 avec IC 95 % par **erreurs-types robustes à l'hétéroscédasticité (HC3)**. En log-log, ce *sont* les exposants d'échelle.
2. **Décomposition ANOVA de la variance** (η² partiel, sommes de carrés de type II) sur la partie factorielle (condition, threads, interactions). Le plan est équilibré et orthogonal, donc la décomposition est non ambiguë. `statsmodels.stats.anova.anova_lm(..., typ=2)`.
3. **Importance par permutation** sur la séquence tenue à l'écart (`n_repeats=30`) pour M3.

**On ne publie PAS `feature_importances_` des arbres** (Gini/impureté) : biaisé vers les variables continues à forte cardinalité, et connu pour être non fiable. L'importance par permutation sur données tenues à l'écart est le remplacement défendable, et on le dit. **Mise en garde à énoncer** : sous VIF = 13,3, l'importance par permutation *répartit* arbitrairement le crédit entre prédicteurs colinéaires et peut les montrer tous deux comme non importants.

**Pas de modèle mixte.** Avec 4 séquences, la composante de variance est inestimable. **Séquence en effet fixe / bloc** (`+ C(sequence)`), et on dit pourquoi. La séquence n'est pas un facteur manipulable : c'est un **bloc**.

---

## 7. Livrables

### Livrables techniques

| Livrable | Contenu | Correspondance |
|---|---|---|
**L1 — Harnais de mesure** | `harness/` : lecteur RAPL (MSR direct, delta 32 bits non signé), wrapper d'horodatage stdout, exécuteur de plan randomisé, collecteur Annexe C | « pipeline instrumenté » |
**L2 — Patch d'instrumentation TMC2** | diff minimal ajoutant `Stopwatch`/`StopwatchUserTime` aux 7 frontières de groupe + émission CSV ; appliqué sur `release-v25.0` | « pipeline instrumenté » |
**L3 — Jeu de données brut** | `data/runs_raw.csv` — une ligne par (exécution × étage), **toutes** les valeurs brutes conservées | Annexe C « valeurs brutes » |
**L4 — Table de coût portable** | `results/cost_table.csv` — J et s par million de points et par mégapixel d'atlas, par groupe d'étages, avec IC | extension du sujet |
**L5 — Modèles ajustés** | `models/` — M0/M1/M2/M3 sérialisés + résultats LOSO par pli | « modèle prédictif » |
**L6 — Bloc Annexe C** | `artifacts/reference_machine.json` — émis automatiquement à chaque exécution | Annexe C |
**L7 — Scripts de figures** | `figures/make_*.py` — toutes les figures régénérées depuis L3 par un seul script | reproductibilité |

### Bloc Annexe C — émis automatiquement dans chaque journal

Modèle CPU + microcode, `MaxClockSpeed`, RAM taille/canaux/vitesse, iGPU + version de pilote (**[V]** Intel Iris Xe, 32.0.101.7085, 2026-03-03), build Windows (**[V]** 26300), **GUID du plan de puissance + PERFBOOSTMODE + PROCTHROTTLEMIN/MAX tels que RELUS** (pas tels que voulus), AC/batterie + % de charge, **périmètre de mesure textuel** (« PKG = package CPU seul ; exclut écran, DRAM, SSD, Wi-Fi »), **valeur ESU lue sur `0x606`**, versions d'outils (**y compris la version de la DLL LHM embarquée**, qui détermine quel backend MSR est en jeu), dataset + hachages SHA-256, graine de randomisation, **commit git du harnais**, température ambiante, **ligne de base idle de la session**, et **configuration TMC2 effective entièrement résolue** (pas la liste des fichiers de config).

### Figures et tableaux attendus

Figures 1–5 + 2 diagnostics (§6). Tableaux : (T1) conditions minimales et leur satisfaction ; (T2) **table de randomisation des faux positifs** — contribution de méthode ; (T3) durées d'étage mesurées vs plancher de 10 ms, avec la carte de regroupement ; (T4) LOSO par pli, 4 lignes ; (T5) exposants d'échelle avec IC HC3 ; (T6) classement des goulots avec stabilité inter-plis ; (T7) baseline naïve vs forte.

### Papier — 12 sections de l'Annexe A

| § | Section | Contenu propre à S1 |
|---|---|---|
1 | **Titre** | « V-PCC EnergyMap : profilage par étage et modèle de coût du pipeline V-PCC sur une plateforme mobile 15 W » |
2 | **Résumé** | question, machine, 7 groupes, périmètre PKG, classement obtenu, réduction énergie→temps, aucun gain algorithmique revendiqué |
3 | **Introduction** | pourquoi le coût par étage de V-PCC importe ; pourquoi une plateforme basse consommation ; hypothèse testable (non-uniformité + petit nombre de facteurs) |
4 | **Travaux connexes** | Liu et al. (tableau II, i7-8700K) ; patch packing amélioré ; PCS 2024 — **chaque pourcentage cité avec son DÉNOMINATEUR explicite et son nombre de frames en colonnes obligatoires** ; obtenir les PDF via l'abonnement IEEE/MDPI de l'université avant citation |
5 | **Méthode** | les 7 groupes, points de sonde, seuil 10 ms, périmètre énergétique, unité de comparaison |
6 | **Protocole expérimental** | machine de référence, hygiène + relecture, pré-chauffe + refroidissement, randomisation avec graine, 100 exécutions, n = 5/10 |
7 | **Résultats** | décomposition par étage avec IC, classement, E vs T, P̄ par étage |
8 | **Ablations** | 10 vs 50 itérations de raffinement sur longdress ; `gridBasedRefineSegmentation` true/false ; threads 1/4(/8) ; all-intra vs random-access ; (ext.) BlueSpin vox9 vs vox10 |
9 | **Analyse d'erreurs** | où M2 échoue, par étage et par séquence ; résidu non attribué du test de clôture ; étages sous le plancher |
10 | **Menaces à la validité** | bridage thermique (inter- ET intra-exécution) ; PKG ≠ machine ; n = 4 pour le contenu ; VIF 13,3 ; densité exclue par définition ; plancher batterie 36 J + santé 82 % ; PP1/DRAM non validés ; cascade de configs ; 16 frames au lieu de 32 |
11 | **Reproductibilité** | dépôt, commits, graines, hachages, bloc Annexe C, figure de dérive |
12 | **Conclusion** | classement + table portable ; prédiction falsifiable sur où la réduction casse (desktop 45 W, étage GPU) |

**Texte de menace à la validité, à utiliser quasi tel quel :**

> Notre modèle de contenu est estimé à partir de quatre séquences. La taille d'échantillon effective pour les effets dépendants du contenu est donc n = 4, et non les 100 exécutions réalisées : les répétitions réduisent le bruit de mesure mais n'ajoutent aucune information sur la variation de contenu. Par conséquent (i) les intervalles de confiance sur les coefficients de contenu sont larges et l'estimation d'erreur LOSO a elle-même une plage 95 % simulée d'environ ±10 points de pourcentage à cette taille d'échantillon ; (ii) `log N_points` et `log résolution` sont colinéaires (VIF 13,3 ; corr 0,96) parce que quatre séquences sur cinq partagent une grille 1024³, de sorte que leurs coefficients ne sont pas individuellement identifiés ; (iii) la densité est, sous la définition standard, une combinaison log-linéaire exacte des deux autres et a donc été exclue comme régresseur plutôt que conservée. Nous publions le classement des goulots, stable sur tous les plis, comme résultat principal, et le modèle de coût numérique comme indicatif. Nous ne prétendons pas que les exposants se transfèrent à d'autres codecs, à d'autres implémentations, ou à du matériel non Tiger Lake.

### Structure du dépôt

```
C:\pcc\vpcc-energymap\          # hors OneDrive, hors D: (inexistant)
├── README.md                   # machine de reference + comment reproduire
├── ANNEXE_C.md                 # declaration du perimetre energetique + unite
├── harness/
│   ├── rapl.py                 # lecture MSR, delta 32 bits NON SIGNE
│   ├── gates.py                 # G0..G5 - echoue fort et tot
│   ├── stdout_probe.py         # horodatage des marqueurs d'etage (sem. 1, sans recompil)
│   ├── runner.py               # execute run_plan.csv, prechauffe + refroidissement 120 s
│   └── annexe_c.py             # emet reference_machine.json
├── tmc2/
│   ├── BUILD_COMMIT.txt        # d47e6ce879206b8a7881ecabce9e1ad2e8254a38
│   ├── instrumentation.patch   # L2
│   └── options_reelles.txt     # sortie de --help, diffee contre notre table
├── cfg/                        # configs epinglees (iterationCount=10 partout)
├── data/
│   ├── run_plan.csv  run_plan_meta.json   # graine 20261006
│   ├── runs_raw.csv            # UNE ligne par (execution x etage) - jamais ecrasee
│   └── checksums.csv
├── analysis/
│   ├── ci.py  drift.py  models.py  loso.py  randomization_table.py
├── figures/                    # make_fig1..5 + 2 diagnostics
├── results/                    # cost_table.csv, bottleneck_ranking.csv
└── paper/                      # 12 sections de l'Annexe A
```

---

## 8. Planning

**Principe de répartition : Mohamed = chaîne de construction et exécution ; Abdelaali = instrumentation, statistiques et rédaction.** Les deux portes de validation du Jour 1 sont faites **ensemble** — c'est le moment où le périmètre du projet est décidé.

| Sem. | Mohamed Moussaaif | Abdelaali ER-Rafik | Porte / livrable |
|---|---|---|---|
**S1** | Clone complet TMC2 (**sans** sparse) ; Build Tools + CMake **3.31.8** ; `cmake ..` (clone HM) ; build `--parallel 4` ; `--help > options_reelles.txt` et diff contre la table de facteurs | **Jour 1 à deux : portes G0–G5.** Élévation, PawnIO, MSR 0x606/0x611/0x639/0x641. **Acter le résultat par écrit.** Puis hygiène + relecture `powercfg` ; `annexe_c.py` | **PORTE A (fin S1) : `PccAppEncoder.exe` produit un bitstream sur loot, frameCount=1. Sinon → repli WSL2 ou changement d'objet.** Timebox build : 1,5 jour. |
**S2** | Téléchargement + extraction des 4 séquences ; suppression des archives ; ne garder que les fenêtres de 16 frames ; parser `element vertex N` de tous les PLY (y compris ElegantDance, pour **choisir** les fenêtres) | `stdout_probe.py` → **profil temporel complet sans recompiler** ; histogramme des durées d'étage ; **fixer la carte de regroupement à 10 ms et la pré-enregistrer** | **PORTE B : histogramme des durées d'étage publié. La granularité est désormais une mesure, pas une hypothèse.** |
**S3** | **Pilote : 12 exécutions** (loot × 2 conditions × 2 threads × 3 rép.) ; mesurer la durée réelle ; **recalculer le budget à partir de ce chiffre unique** | Appliquer `instrumentation.patch` (7 sondes) ; valider le **test de clôture** (wall vs wall, user vs user) ; `runner.py` + `run_plan.csv` graine 20261006 | **PORTE C : budget recalculé. Ajuster frameCount (8/16/32) et décider pour `nbThread = 8`.** |
**S4** | **Lot principal nocturne : 80 exécutions** (+ 80 pré-chauffes), ordre randomisé, refroidissement 120 s ; surveiller température/fréquence | `ci.py` (intervalles t + bootstrap de ratios) ; `drift.py` (Spearman, Mann-Kendall) ; **`randomization_table.py`** (la contribution de méthode) | **Données principales acquises. Figure de dérive produite.** |
**S5** | **20 exécutions supplémentaires** sur les 4 cellules portant les affirmations principales (n → 10) ; ablations : longdress 10 vs 50, `gridBasedRefineSegmentation` true/false | M0/M1/M2/M3 ; **LOSO groupé par séquence** ; VIF ; η² ANOVA ; HC3 ; **ne pas toucher à ElegantDance** | **Classement des goulots + stabilité inter-plis. Barre de succès écrite et gelée.** |
**S6** | Séquence tenue à l'écart : ElegantDance, **2 fenêtres choisies par les données**, exécutée UNE FOIS ; extensions si le temps le permet (BlueSpin vox9/vox10 ; HMAPP) | Figures 1–5 + 2 diagnostics (**charger `dataviz` d'abord**) ; `cost_table.csv` ; rédaction §§5–7, 10–11 | **Estimation confirmatoire unique.** |
**S7** | Audit de reproductibilité : rejouer `make_*.py` depuis `runs_raw.csv` sur une machine propre ; vérifier les hachages ; geler le dépôt | Rédaction §§1–4, 8–9, 12 ; **vérifier CHAQUE référence** (voir ci-dessous) ; relecture croisée | **Papier 12 sections + dépôt livrés.** |

**Vérification des références — tâche explicite de S7.** Au moins une citation circulant dans les rapports de recherche est **impossible** : `arxiv.org/html/2604.26815` porte un identifiant d'année 2604, donc fabriqué ou mal transcrit. **Il ne doit pas atteindre la bibliographie.** Les chiffres « 70 % du self-running time » (MDPI, HTTP 403) et « 15,9 % / 48,2 % » (IEEE, 418/403) sont **de seconde main et non vérifiés** — à obtenir via l'abonnement de l'université, et à citer verbatim avec « self-time » intact et attribué, avant tout usage.

---

## 9. Risques et plans de repli

| # | Risque | Prob. | Impact | Repli concret |
|---|---|---|---|---|
**R1** | **Pas de droits admin** (**[V]** `SeLoadDriverPrivilege` absent ; `powercfg /srumutil` refusé en status 5) | moyenne | **bloquant pour l'énergie** | **Plan C immédiat** : temps par étage en primaire, aucun chiffre d'énergie par étage. Déclaré dans *Menaces*. Projet livrable. **Tester G0 en Jour 1, pas en semaine 3.** |
**R2** | **PawnIO non installable** (**[V]** absent aujourd'hui) | moyenne | bloquant pour RAPL | **Plan B** : pilote hubblo signé v0.0.5 (`DriverLoader.exe install` / `start`). Si Secure Boot bloque (**[À VÉRIFIER]** : `Confirm-SecureBootUEFI` a échoué faute de privilèges) → Plan C. |
**R3** | **TMC2 ne compile pas sous MSVC** (base C++14 développée sur Linux/gcc ; erreurs MSVC fréquentes et ouvertes) | moyenne | bloquant | **Timebox 1,5 jour, écrit maintenant.** Puis : (a) réparer WSL2 par DISM + redémarrage + MSI officiel — **mais WSL2 = temps uniquement, l'énergie est définitivement perdue** ; (b) changer d'objet technique en conservant toute la méthodologie, et en informer l'encadrant **immédiatement**. |
**R4** | **Budget horloge dépassé** (le balayage « déjà spécifié » = 49–141 jours) | haute si non calibré | bloquant | **PORTE C** : aucun engagement avant la mesure du pilote. Leviers, dans l'ordre : frameCount 16→8 ; retirer `nbThread = 8` ; retirer `random-access` ; 4→3 séquences **en dernier recours** (c'est le noyau minimal du sujet). |
**R5** | **Bridage thermique** (15 W, PL2 ~28 W pendant ~28 s puis PL1) — **plus grande menace, plus que la précision d'instrument** | **certaine** | majeur | Pré-chauffe + refroidissement 120 s + ordre randomisé (graine) + rejet de la première exécution + température/fréquence journalisées et **publiées comme résultats** + tracé métrique vs `run_index`. **Confusion intra-exécution testée** via all-intra vs random-access et **déclarée comme non randomisable**. |
**R6** | **Étages sous 10 ms** → la méthode primaire devient le repli | moyenne | majeur | **PORTE B** : la carte de regroupement est fixée sur l'histogramme **mesuré**, pré-enregistrée. Amplification par boucle en secours, avec son biais déclaré (cache chaud ⇒ **borne inférieure** du coût à froid). |
**R7** | **Modèle inter-séquences non identifiable** (n = 4 contre ≥ 4 paramètres ; VIF 13,3 ; densité exactement colinéaire) | **certaine** | majeur sur la forme du livrable | **Déjà absorbé dans le plan** : on livre décomposition par module + modèle **intra**-séquence + table de coût + classement. Densité exclue. Inidentifiabilité N/résolution déclarée. Sous-échantillonnage décorrélant = extension S6 **chiffrée**, pas promise. |
**R8** | **Pseudo-réplication** : k-fold aléatoire au lieu de LOSO par séquence | moyenne si inattention | **silencieusement fatal** | `LeaveOneGroupOut(groups=sequence_id)`, codé en dur, **et une assertion dans `loso.py`** qui refuse de tourner si un groupe apparaît dans train et test. **Le moyen le plus probable de produire une réponse fausse.** |
**R9** | **Options de config inventées** (le rapport a « corrigé » le brief avec `minPointCountPerCCPatchSegmentation`, inexistant **[V]** ; le vrai nom est `minPointCountPerCCPatch`) | **confirmée** | majeur | **Validation mécanique** : `--help > options_reelles.txt`, diff contre la table. TMC2 rejette les options inconnues avec un échec opaque au démarrage. Aussi : patchs HM réellement nommés `HM-16.20+SCM-8.8*.patch`. |
**R10** | **Confusion de configuration inter-séquences** (**[V]** longdress écrase `iterationCountRefineSegmentation` à 50, Owlii à 20, commun = 10 : **facteur 5× sur l'étage supposé dominant**) | **confirmée** | majeur | **Épingler 10 partout** pour le plan principal ; garder 10-vs-50 comme **ablation contrôlée**. Dumper la config **effective résolue** de chaque exécution. |
**R11** | **Défaut `gridBasedRefineSegmentation` mal documenté** (**[V]** = `true`, pas `false` ; un rapport annonce l'inverse) | **confirmée** | moyen | Corrigé ; en faire un **facteur**. Le marqueur stdout « (grid-based) » désambiguïse gratuitement à l'exécution. |
**R12** | **Disque et chemins** (**[V]** pas de D: ; 76,1 Go sur C: ; projet sous OneDrive) | **confirmée** | moyen | `C:\pcc` ; garde `if ($free -lt 40) { throw }` ; suppression des archives après extraction ; **arbre de travail hors OneDrive** ; vox11/vox12 retirés (risque de swap à 15,7 Go de RAM, qui contaminerait l'énergie par des E/S de pagefile) ; `keepIntermediateFiles` activé **une seule fois**. |
**R13** | **Artefacts de licence invalides** (**[V]** `licence.pdf` → 404 ; sans `-f`, curl écrit la page d'erreur sous un nom de licence) | **confirmée** | moyen | `license.pdf` + **`-f --fail-with-body` sur chaque curl** + vérification des tailles contre les Content-Length avant extraction. |
**R14** | **Sur-affirmation des IC** (IC sur ratio ≠ moyenne ± 1,96·SE ; 7 parts compositionnelles ; n = 1 par étage par exécution ; **l'intervalle t sous-couvre aussi à 0,852 sous queue thermique lourde**) | moyenne | majeur | Bootstrap nommé pour les ratios ; **une** incertitude conjointe sur la composition ; n ≥ 5 pré-spécifié ; intervalle t justifié comme **le moins mauvais, pas conservateur**. Toutes les valeurs brutes publiées. |
**R15** | **Citation fabriquée** (`arxiv.org/html/2604.26815` — identifiant d'année impossible) | **confirmée** | majeur (crédibilité) | Supprimée. **Toutes** les références re-vérifiées en S7. Les chiffres paywallés obtenus via l'abonnement universitaire avant citation, verbatim et attribués. |
**R16** | **Le « hook » du contradictoire publié est une erreur de dénominateur** | **confirmée** | majeur | Retiré. Remplacé par une hypothèse directionnelle non chiffrée. **Dénominateur et nombre de frames deviennent des colonnes obligatoires** de notre propre tableau de résultats. |

---

## 10. Prochaine action immédiate

Les trois premières commandes littérales, dans un **PowerShell élevé** (`Start-Process powershell -Verb RunAs`). Elles franchissent la porte G0 et préparent G1–G4 — **avant d'installer 8 Go de compilateur**, parce que c'est l'énergie, et non le build, qui décide du périmètre du projet.

```powershell
# 1) PORTE G0 - l'elevation donne-t-elle le privilege de charger un pilote ?
#    Si "SeLoadDriverPrivilege" n'apparait pas : Plan C, on l'acte par ecrit MAINTENANT.
whoami /priv | Select-String 'SeLoadDriverPrivilege'

# 2) PORTE G1 - PawnIO est-il la ? (verifie absent aujourd'hui)
#    LibreHardwareMonitor 0.9.6 lit les MSR VIA PawnIO ; sans lui, zero energie, en silence.
#    Si False : telecharger l'installeur depuis https://pawnio.eu/ , l'executer en eleve,
#    puis relancer cette ligne jusqu'a obtenir True.
Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\PawnIO'

# 3) Preparer l'arbre de travail hors OneDrive, sur le SEUL volume existant (C:),
#    et echouer fort si le disque est insuffisant.
$free=(Get-PSDrive C).Free/1GB; if($free -lt 40){throw "Disque insuffisant : $([math]::Round($free,1)) Go"}; New-Item -ItemType Directory -Force 'C:\pcc\vpcc-energymap','C:\pcc\data' | Out-Null; "OK - $([math]::Round($free,1)) Go libres"
```

**Immédiatement après, et dans cet ordre :** installer PawnIO si la ligne 2 renvoie `False` → écrire un lecteur MSR de 20 lignes et franchir G2–G4 (`0x606` non nul ; `0x611` qui avance sous `while(1){}` sur 4 threads) → **consigner le verdict énergie dans `ANNEXE_C.md`** → puis seulement lancer l'installation de Build Tools + CMake 3.31.8.

> **Le seul engagement à prendre aujourd'hui :** écrire dans `ANNEXE_C.md`, avant toute mesure, laquelle des trois issues (RAPL PKG / pilote hubblo / temps seul) est en vigueur, et le timebox de 1,5 jour sur le build. Ces deux phrases, écrites maintenant alors qu'il est encore gratuit de changer d'avis, sont ce qui séparera un projet livrable d'une découverte en semaine 6.