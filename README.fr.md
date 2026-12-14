# dev-ready

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

[English](https://github.com/MoofonLi/dev-ready/blob/main/README.md) | **Français** | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-TW.md)

Dites à votre agent de code ce que vous voulez construire, et dev-ready vous livre une application FastAPI + React fonctionnelle, prête pour le développement assisté par IA.

## Démarrage rapide

1. Installez la compétence `dev-ready` dans votre agent de code, de la manière qui convient à votre environnement. Depuis un terminal :

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

   Ou installez-la comme plugin directement depuis GitHub (`MoofonLi/dev-ready`) — pratique dans Claude Desktop et les autres sessions d'application ou d'IDE. Dans Claude Desktop, ouvrez **Customize → Plugins**, choisissez **Add → Add marketplace → Add from a repository**, saisissez `MoofonLi/dev-ready`, puis installez `dev-ready` depuis la liste des plugins. Utilisez-le ensuite dans l'onglet **Code** de Claude Desktop, qui s'exécute sur votre ordinateur : les conversations ordinaires et Cowork s'exécutent dans un bac à sable qui n'a pas accès à votre terminal, donc dev-ready ne peut pas y créer votre projet. Dans Claude Code, Codex et Antigravity, exécutez les lignes correspondantes ci-dessous ; dans IBM Bob, ajoutez le dépôt `MoofonLi/dev-ready` comme source de plugins, puis installez `dev-ready`.

```text
# Claude Code (inside a session)
/plugin marketplace add MoofonLi/dev-ready
/plugin install dev-ready@dev-ready

# Claude Code (from a terminal, where /plugin is unavailable, such as the VS Code extension)
claude plugin marketplace add MoofonLi/dev-ready
claude plugin install dev-ready@dev-ready

# Codex (then install dev-ready from the marketplace it adds)
codex plugin marketplace add MoofonLi/dev-ready

# Antigravity
agy plugin install https://github.com/MoofonLi/dev-ready
```

2. Ouvrez Claude Code, Claude Desktop (onglet Code), Codex, Antigravity ou IBM Bob et décrivez votre projet dans votre propre langue :

> « Utilise dev-ready pour créer un portail de facturation client destiné aux petits studios. »

3. Lancez les deux commandes de démarrage fournies par l'agent (`prestart.sh` et `docker compose watch`), puis ouvrez `http://localhost:8000`.

## Ce que la compétence fait pour vous

- Demande d'abord dans quelle langue échanger, s'y tient pour chaque message et vérifie `uv`, Docker et `git` avant toute modification.
- Mène un court entretien de sept questions en langage simple, une à la fois avec une réponse recommandée — ce que vous construisez et s'il gère des connexions, des paiements ou des données personnelles, l'emplacement du dossier du projet, degré de contrôle souhaité, apparence, un ensemble d'aides optionnelles adapté à votre application qu'un seul « oui » confirme, et cible de déploiement — puis affiche une commande `uvx dev-ready` épinglée pour validation.
- Génère le projet à partir d'un commit épinglé et vérifié par la CI, puis consigne vos choix dans `AGENTS.md` sous `## Project context`, sans jamais enregistrer de secrets.
- Propose de configurer le premier super-utilisateur, exécute la configuration du flux choisi, propose d'aligner la branche de déploiement FastAPI Cloud si pertinent et propose un premier commit Git.
- Transmet les deux commandes de démarrage, explique comment démarrer avec le flux choisi et renvoie vers son guide dans votre langue, rappelle d'ouvrir une nouvelle session d'agent dans le dossier généré et mentionne `/deploy` pour le passage en production.

## Ce que vous obtenez

- **Socle full-stack** : Chaque projet généré assemble FastAPI, React, PostgreSQL et Docker Compose sur un commit épinglé de [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template), avec React servi sur `:8000` et Mailpit pour les e-mails locaux.
- **Configuration agent** : `AGENTS.md`, `CLAUDE.md` (`@AGENTS.md`), les compétences canoniques dans `.agents/skills/` et des liens symboliques versionnés `.claude/skills` et `.bob/skills` qui y pointent, pour que Claude, Codex, Antigravity et IBM Bob lisent exactement les mêmes fichiers.
- **Agent Guard Hooks** : Un seul script en bibliothèque standard, `.agents/hooks/guard.py`, branché sur les quatre agents, bloque les modifications manuelles du client d'API frontend généré, empêche `docker compose down -v` d'effacer votre base de données sans votre accord explicite (Claude et Antigravity demandent, Codex et IBM Bob bloquent) et lance des vérifications lint rapides sur les fichiers modifiés pendant le tour avant que l'agent ne le termine.
- **Flux d'ingénierie** : Un flux de développement structuré (`mattpocock`, `superpowers` ou `addyosmani`), des squelettes `docs/architecture.md` et `docs/requirements.md`, ainsi qu'un guide associant chaque situation aux compétences dans le `README.md` du projet.
- **Extensions `--with` optionnelles** : `security-audit`, `react-doctor`, `webapp-testing`, `caveman` (réponses brèves), `i-have-adhd` (réponses structurées et faciles à parcourir), `graphify` (une carte locale du code), `frontend-design` et les références design `design-*` lorsque vous les demandez. Chaque référence `design-*` ajoute automatiquement `frontend-design`, pour que le style d'une marque s'accompagne du savoir-faire nécessaire pour l'appliquer.
- **Compétence `deploy` intégrée** : Une compétence `/deploy` invoquée uniquement par l'utilisateur qui configure les Secrets et Variables GitHub, exécute les vérifications préalables, contrôle la santé en production et étiquette chaque déploiement par date.

## Flux d'ingénierie

- **`mattpocock`** (par défaut) — Des compétences étape par étape que vous lancez vous-même dans une même session, de la mise à l'épreuve d'une idée et la rédaction d'une spécification jusqu'à l'implémentation TDD et la revue de code ([Guide du flux](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md)).
- **`superpowers`** — Un flux piloté par l'agent où le modèle enchaîne réflexion, planification, exécution parallèle par sous-agents et vérification finale ([Guide du flux](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md)).
- **`addyosmani`** — Un flux piloté par l'agent couvrant spécification initiale, implémentation incrémentale, durcissement sécurité et performance, et préparation au lancement ([Guide du flux](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.fr.md)).

## Garder les compétences à jour

Chaque fichier généré vous appartient dès le premier jour. Lorsqu'une nouvelle version de dev-ready sort, mettez d'abord à jour la compétence `dev-ready` elle-même, car elle fixe la version de dev-ready qu'elle exécute :

```bash
npx skills update dev-ready
```

Si vous l'avez installée comme plugin, mettez plutôt à jour le plugin `dev-ready` via le gestionnaire de plugins de votre agent — par exemple `/plugin marketplace update dev-ready` dans Claude Code.

Demandez ensuite à votre agent de code d'exécuter le mode mise à jour de la compétence `dev-ready` dans votre projet : il actualise les compétences non modifiées dans `.agents/skills/`, présente un diff avant de toucher celles que vous avez éditées et ne modifie jamais votre code applicatif, `.env` ni `## Project context`.

## Prérequis

Python 3.12+ ([uv](https://docs.astral.sh/uv/) recommandé) et un accès réseau vers `github.com` pendant la génération. Docker est requis pour lancer la pile, et `git` est nécessaire pour les commits, les mises à jour de compétences et `/deploy` (`gh` est également requis pour `/deploy`). Pris en charge sur macOS, Linux et Windows via WSL.

## Avancé : utiliser le CLI directement

Si vous connaissez déjà les options souhaitées, exécutez directement le CLI non interactif :

```bash
uvx dev-ready init my-app
```

Consultez [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md) pour `--dir`, `--flow`, `--with` et les codes de sortie.

## Contribuer et licence

Consultez [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md) pour les règles et commandes de développement du dépôt, et signalez les problèmes sur [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues).

MIT — voir [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) et [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md).
