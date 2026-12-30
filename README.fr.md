# <picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/logo-dark.png"><img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/logo.png" height="48" alt="dev-ready"></picture>

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml) [![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/) [![Downloads](https://img.shields.io/pypi/dm/dev-ready)](https://pypistats.org/packages/dev-ready) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

[English](https://github.com/MoofonLi/dev-ready/blob/main/README.md) | **Français** | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-TW.md)

Dites à votre agent de code ce que vous voulez construire. dev-ready vous livre une application FastAPI + React qui tourne, déjà prête pour développer avec l'IA.

<p><img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/flow.png" width="760" alt="Fonctionnement de dev-ready : Prompt (flow + tools) vers App (FastAPI + React), puis Build (features + map) et Check (guard + /verify) en boucle pour chaque fonctionnalité, puis Ship (CI + /deploy)"></p>

dev-ready est une base solide, pas un outil de design. Il réunit le bon travail d'autres personnes, le [modèle full-stack de FastAPI](https://github.com/fastapi/full-stack-fastapi-template), des méthodes de travail avec l'IA déjà établies et les compétences officielles des frameworks, et ajoute ce dont un projet qui grandit a besoin : un garde-fou contre les commandes destructrices, des contrôles avant que l'IA dise « terminé » et une mise en ligne guidée.

**Ce que ça coûte :** créer avec dev-ready consomme plus d'IA : dans nos petits essais, environ deux à quatre fois plus au tarif catalogue. Une bonne part sert à planifier, tester et contrôler. En échange, vous obtenez la base : 6 et 7 des 8 éléments que nous cherchons dans un projet appelé à grandir (comme les migrations de base de données), contre 2 et 4 sans lui. N'attendez pas une première version plus belle ou qui marche mieux : deux nouveaux sites fonctionnaient aussi bien avec que sans lui, un troisième moins bien avec lui, et côté apparence, chacun a gagné à son tour. Les modifications d'un site déjà terminé se sont aussi passées à peu près aussi bien des deux côtés. Pour un petit site que vous ne ferez pas évoluer, vous n'en avez peut-être pas besoin. Ce sont des essais uniques jugés par des IA : [tous les essais et leurs limites](https://github.com/MoofonLi/dev-ready/blob/main/docs/benchmarks/README.md) (en anglais).

## Démarrage rapide

1. Installez la compétence `dev-ready`. Une seule méthode par outil : avec les deux, vous l'auriez en double.

**Claude Code** (ou l'onglet **Code** de Claude Desktop)

```bash
claude plugin marketplace add MoofonLi/dev-ready
claude plugin install dev-ready@dev-ready
```

Déjà dans Claude Code ? `/plugin marketplace add MoofonLi/dev-ready` et `/plugin install dev-ready@dev-ready` marchent aussi.

**Codex**

```bash
codex plugin marketplace add MoofonLi/dev-ready
```

Installez ensuite `dev-ready` depuis ce nouveau marketplace.

**Antigravity**

```bash
agy plugin install https://github.com/MoofonLi/dev-ready
```

**Tout autre agent** (dans un terminal ; il faut [Node.js](https://nodejs.org/) pour `npx`)

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

2. Ouvrez votre outil d'IA et dites ce que vous voulez, dans la langue de votre choix. Dans Claude Desktop, passez par l'onglet **Code** : les conversations normales et Cowork tournent dans un bac à sable qui n'a pas accès à votre ordinateur.

> « Utilise dev-ready pour créer un portail de facturation client pour petits studios. »

3. Répondez oui quand l'IA propose de lancer l'application : elle ouvre `http://localhost:8000` dans votre navigateur. Plus tard, demandez simplement à l'IA de la relancer.

## Ce que fait la compétence pour vous

- Vous parle dans la langue de votre choix et vérifie que votre ordinateur a `uv`, Docker, `git` et Python avant de toucher à quoi que ce soit. Avec votre accord, elle installe ce qui manque ou ouvre Docker pour vous.
- Pose huit questions courtes, une à la fois, chacune avec une réponse suggérée : ce que vous construisez (et s'il y a des connexions, des paiements ou des données personnelles), où va le dossier, à quel point vous voulez piloter (elle suggère un flux adapté à ce que vous construisez), quels outils de code IA vous avez, à quoi l'application doit ressembler, quels extras ajouter et où elle sera mise en ligne. Puis elle vous montre la commande et attend votre accord.
- Crée le projet à partir d'un modèle testé et figé, et note vos choix dans `AGENTS.md` pour que l'IA s'en souvienne la prochaine fois. Mots de passe et clés n'y vont jamais.
- Crée votre premier compte administrateur, finit de configurer votre flux et propose d'enregistrer une première version avec Git. Puis elle lance l'application et vous dit clairement que ce que vous voyez est encore le modèle de départ.
- Vous montre la carte de votre projet : les étapes de votre flux dans l'ordre, et chaque compétence classée selon ce que vous tapez, ce que l'IA utilise d'elle-même et ce qui est toujours actif (tapez `/guide` pour la revoir, avec l'avancement de votre travail). Elle donne le guide de votre flux dans votre langue et vous rappelle de taper `/deploy` quand vous serez prêt à mettre en ligne. Dans Claude Desktop sur Mac, elle peut ouvrir votre prochaine session dans le dossier du projet avec le premier message déjà écrit.

## Ce que vous obtenez

<p><img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/install.gif" width="360" alt="Installer le plugin et créer un projet"> <img src="https://raw.githubusercontent.com/MoofonLi/dev-ready/main/docs/media/guard.gif" width="360" alt="Le garde-fou demande votre accord avant que l'IA supprime la base de données"></p>

- **Une application qui marche** : FastAPI, React, PostgreSQL et Docker Compose, à partir d'un commit figé de [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template). Elle tourne sur `http://localhost:8000`, et Mailpit intercepte ses e-mails pendant vos tests.
- **Démarrer et s'orienter** : demandez à l'IA de lancer l'application (si un autre projet occupe déjà ses ports, l'IA vous dit lequel et demande avant de le mettre en pause ; ses données restent intactes), et tapez `/guide` pour voir ce que contient votre projet, où en est votre travail et la prochaine étape. Chaque fonctionnalité a aussi une courte page dans `docs/features/` : où elle s'ouvre et à quoi on voit qu'elle marche. Une nouvelle conversation part de là au lieu de fouiller le code, et `/verify` contrôle toutes les fonctionnalités qu'un changement peut toucher.
- **Compatible avec tous les outils de code IA** : Claude, Codex et Antigravity partagent les mêmes instructions (`AGENTS.md`) et les mêmes compétences (`.agents/skills/`, aussi liées en `.claude/skills`). Chaque projet inclut aussi les compétences officielles de FastAPI, SQLModel, shadcn/ui et TanStack Router (avec TanStack Query), pour que l'IA suive les recommandations actuelles de chaque framework au lieu de se fier à sa mémoire.
- **Des garde-fous** : `.agents/hooks/guard.py` bloque les erreurs fréquentes de l'IA : modifier à la main du code généré ; vider votre base avec `docker compose down -v` ou jeter du travail avec des commandes Git comme `git push --force` et `git reset --hard` (Claude et Antigravity vous demandent d'abord ; Codex refuse) ; les rustines qui cachent un problème au lieu de le régler, comme avaler toutes les erreurs, désactiver un test, `@ts-ignore` ou un nouveau `useEffect` dans une page ; et finir sans vérifier les fichiers modifiés, même si tout tourne dans Docker. Ajoutez vos propres règles dans `.agents/hooks/project-rules.json` dès que l'IA répète une erreur. C'est un filet de sécurité, pas un verrou : [voyez ce qu'il bloque et ce qu'il laisse passer](https://github.com/MoofonLi/dev-ready/blob/main/docs/benchmarks/guard/results.md).
- **Un ordre qui dure** : chaque nouvelle fonctionnalité a son propre dossier, pour que la cinquantième soit aussi facile à trouver et à modifier que la première. Le garde-fou bloque le nouveau code rangé au mauvais endroit, celui qui va chercher dans les fichiers internes d'une autre fonctionnalité ou qui allonge un fichier déjà long, ainsi que les commentaires qui ne font que répéter le code ou excuser une rustine. Les mêmes règles, avec le contrôle du style et des types, tournent aussi sur GitHub à chaque pull request et à chaque envoi vers la branche principale. GitHub affiche alors une croix rouge ; il n'empêche une fusion que si vous activez la protection de branche.
- **Des preuves avant « terminé »** : avant d'annoncer qu'un changement est fini, l'IA lance `/verify` : elle teste l'application en marche, parcourt les écrans modifiés dans un vrai navigateur et en enregistre des captures, lance les tests, cherche les mots de passe et clés oubliés dans le code, et vous dit exactement ce qui a réussi, ce qui a échoué et ce qu'elle a dû sauter. Pour une réparation, elle vous montre un test qui échouait avant et qui passe maintenant, ou dit que ce n'est pas prouvé. Le navigateur tourne dans Docker : rien d'autre à installer. Tapez `/verify` vous-même quand vous voulez.
- **Un deuxième regard** : une IA construit, une autre vérifie. Si vous avez deux outils de code IA, ouvrez l'autre quand un travail est fini et tapez `/second-review` : il vous dit avec des mots simples ce qui pourrait mal tourner dans votre application, sans rien modifier. Avec un seul outil, un assistant neuf vérifie les corrections faites après la revue de code.
- **Une façon de travailler avec l'IA** : l'un des quatre flux d'ingénierie (ci-dessous), des documents de départ sur ce que vous construisez (`docs/requirements.md`) et comment (`docs/architecture.md`), et un tableau dans le `README.md` du projet qui dit quelle compétence utiliser quand.
- **Des extras au choix** : contrôles de sécurité, vérification automatique des écrans, détection du code laissé à l'abandon, règles de structure du code, vérifications à chaque commit, réponses plus courtes ou plus faciles à survoler, carte du code, animations discrètes, et un look soigné ou inspiré d'un produit connu (compétences de design incluses). L'entretien propose ceux qui vous conviennent.
- **Mise en ligne en une commande** : tapez `/deploy`, et l'IA configure GitHub pour votre serveur, lance les vérifications (dont une recherche de clés divulguées dans l'historique), confirme que le site répond et date chaque version.

## Flux d'ingénierie

Un flux, c'est la façon dont vous et l'IA vous partagez le travail. Vous en choisissez un pendant l'entretien.

- **`mattpocock`** (par défaut) — Vous lancez chaque étape. L'IA pose des questions jusqu'à ce que l'idée soit claire, puis construit et vérifie, en une session ou en tâches parallèles. Pour garder la main, ou quand l'idée est encore floue ([guide du flux](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md)).
- **`superpowers`** — Vous validez un plan, puis l'IA le déroule seule et peut confier des morceaux à de nouvelles sessions d'assistance. Pour les gros chantiers en plusieurs parties ([guide du flux](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md)).
- **`addyosmani`** — L'IA écrit une courte spécification à valider, puis construit par petites étapes avec sécurité, rapidité et contrôles de lancement. Pour les applications dont de vrais utilisateurs dépendent ([guide du flux](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.fr.md)).
- **`pstack`** — La collection complète de Lauren Tan. Vous tapez une commande par tâche ; l'IA choisit la liste d'étapes qui convient, garde le changement simple et montre qu'il marche. Pour quand vous savez ce que vous voulez ; c'est dans Cursor qu'il en fait le plus ([guide du flux](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/pstack/README.fr.md)).

## Garder les compétences à jour

Chaque fichier du projet est à vous, modifiez-le librement. Quand une nouvelle version de dev-ready sort, mettez d'abord à jour la compétence `dev-ready`, car c'est elle qui fixe la version de dev-ready utilisée :

```bash
npx skills update dev-ready
```

Installé en plugin ? Mettez plutôt le plugin à jour dans votre outil d'IA, par exemple avec `/plugin marketplace update dev-ready` dans Claude Code.

Ensuite, dans votre projet, demandez à l'IA de mettre à jour les compétences du projet avec dev-ready. Celles que vous n'avez jamais touchées sont remplacées ; pour celles que vous avez modifiées, elle vous montre d'abord les différences. Elle ne touche jamais au code de votre application, à `.env`, à `## Project context` ni à vos règles dans `.agents/hooks/project-rules.json`.

## Prérequis

- [uv](https://docs.astral.sh/uv/) pour créer le projet (il installe Python 3.12+ si besoin), et un accès à `github.com`.
- Docker pour lancer l'application. Il fait aussi tourner le navigateur de l'IA et la recherche de secrets : rien d'autre à installer pour eux.
- Python 3 (`python3`) pour le script de démarrage, `/verify` et `/guide` du projet ; sur Mac, il vient avec les Command Line Tools d'Apple.
- `git` pour enregistrer des versions, mettre à jour les compétences et utiliser `/deploy` ; `/deploy` demande aussi l'outil `gh` de GitHub.
- macOS, Linux ou Windows (dans WSL).

## Avancé : utiliser la CLI directement

Vous savez exactement ce que vous voulez ? Sautez l'entretien :

```bash
uvx dev-ready init my-app
```

Options (`--dir`, `--flow`, `--with`) et codes de sortie : voir [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md).

## Contribuer et licence

Règles de développement et commandes : [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md). Signalez les problèmes sur [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues). MIT — voir [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) et [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md).
