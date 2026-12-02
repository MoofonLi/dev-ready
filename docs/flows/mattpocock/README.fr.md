# Guide du flux Matt Pocock

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md) | **Français** | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md)

Assemblé à partir des compétences d'ingénierie de Matt Pocock, ce flux est invoqué par l'utilisateur : vous déclenchez chaque étape vous-même au lieu de laisser le modèle enchaîner automatiquement. Sa chaîne principale est `/grill-with-docs → /to-spec → /to-tickets → /implement → /improve-codebase-architecture`, épaulée par des outils ciblés comme `/tdd`, `/code-review`, `/diagnosing-bugs`, `/wayfinder` et `/research`.

| Situation | Compétences suggérées | Pourquoi |
|---|---|---|
| Changement minime / comportement unique (exigences parfaitement claires) | `/tdd → /code-review` | Évitez l'interrogatoire et la rédaction de spécification lorsque le comportement est déjà tranché ; écrivez d'abord le test en échec, faites-le passer et relisez le diff (ou lancez `/implement` directement pour un nettoyage sans nouveau comportement). |
| Fonctionnalité réalisable en une seule session | `/grill-with-docs → /implement` | Éprouvez les cas limites, le vocabulaire métier et les compromis d'architecture pendant la discussion, puis développez en TDD et lancez la revue sur deux axes sans passer par des tickets. |
| Fonctionnalité répartie sur plusieurs sessions | `/grill-with-docs → /to-spec → /to-tickets → /implement` | Consignez une spécification durable et des tickets traçants afin que chaque session exécute `/implement` sur un ticket prêt et puisse s'arrêter proprement à chaque jalon (poursuivez avec `/improve-codebase-architecture` si les frontières de modules doivent être approfondies). |
| Objectif vaste ou très ambigu | `/wayfinder → /to-spec → /to-tickets → /implement` | Cartographiez l'espace du problème, confiez à `/research` les questions sur la documentation et les API externes et tranchez les bifurcations d'architecture avant de figer une spécification et des tickets dans la chaîne principale. |
| Bug ou régression de performance | `/diagnosing-bugs → /tdd → /code-review` | Isolez la cause racine avec des preuves concrètes avant de modifier le code, verrouillez le correctif derrière un test de non-régression et relisez le changement. |
| Premier déploiement | `/deploy` | Configuration lancée par l'utilisateur : vérifie `gh` et le dépôt distant GitHub, configure les Secrets et Variables de production pour votre route de déploiement, exécute les contrôles préalables, interroge le point de santé en ligne et étiquette la version par date. |
| Chaque déploiement suivant | `/deploy` | Relance les tests, le lint, la CI et le contrôle des migrations, déploie la version, vérifie le point de santé en production et crée l'étiquette `vYYYY.MM.DD` (ou indique comment revenir en arrière en cas d'échec). |
| Hésitation sur le chemin à suivre | Demandez à votre agent | Décrivez ce que vous souhaitez faire et demandez à votre agent par quelle compétence commencer ; il lit ce tableau dans le `README.md` de votre projet. |
