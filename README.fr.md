# dev-ready

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

[English](https://github.com/MoofonLi/dev-ready/blob/main/README.md) | **Français** | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-TW.md)

Dites à votre agent de code ce que vous voulez construire, et dev-ready vous livre une application FastAPI + React fonctionnelle, prête pour le développement assisté par IA.

## Démarrage rapide

1. Installez la compétence `dev-ready` dans votre agent de code :

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

2. Ouvrez Claude Code ou Antigravity et décrivez votre projet dans votre propre langue :

> « Utilise dev-ready pour créer un portail de facturation client destiné aux petits studios. »

3. Lancez les deux commandes de démarrage fournies par l'agent (`prestart.sh` et `docker compose watch`), puis ouvrez `http://localhost:8000`.

## Ce que la compétence fait pour vous

- Demande d'abord dans quelle langue échanger, s'y tient pour chaque message et vérifie `uv`, Docker et `git` avant toute modification.
- Mène un court entretien en langage simple, une question à la fois avec une réponse recommandée — ce que vous construisez, l'emplacement du dossier du projet, données sensibles, degré de contrôle souhaité, apparence, outils qualité, compétences de réponse et carte du code optionnelles, et cible de déploiement — puis affiche une commande `uvx dev-ready` épinglée pour validation.
- Génère le projet à partir d'un commit épinglé et vérifié par la CI, puis consigne vos choix dans `AGENTS.md` sous `## Project context`, sans jamais enregistrer de secrets.
- Propose de configurer le premier super-utilisateur, exécute la configuration du flux choisi, propose d'aligner la branche de déploiement FastAPI Cloud si pertinent et propose un premier commit Git.
- Transmet les deux commandes de démarrage, explique comment démarrer avec le flux choisi et renvoie vers son guide dans votre langue, rappelle d'ouvrir une nouvelle session d'agent dans le dossier généré et mentionne `/deploy` pour le passage en production.

## Ce que vous obtenez

- **Socle full-stack** : Chaque projet généré assemble FastAPI, React, PostgreSQL et Docker Compose sur un commit épinglé de [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template), avec React servi sur `:8000` et Mailpit pour les e-mails locaux.
- **Configuration agent** : `AGENTS.md`, `CLAUDE.md` (`@AGENTS.md`), les compétences canoniques dans `.agents/skills/` et un lien symbolique versionné `.claude/skills -> ../.agents/skills` pour que Claude Code et Antigravity lisent exactement les mêmes fichiers.
- **Flux d'ingénierie** : Un flux de développement structuré (`mattpocock`, `superpowers` ou `addyosmani`), des squelettes `docs/architecture.md` et `docs/requirements.md`, ainsi qu'un guide associant chaque situation aux compétences dans le `README.md` du projet.
- **Extensions `--with` optionnelles** : `security-audit`, `react-doctor`, `webapp-testing`, `caveman` (réponses brèves), `i-have-adhd` (réponses structurées et faciles à parcourir), `graphify` (une carte locale du code), `frontend-design` et les références design `design-*` lorsque vous les demandez.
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
