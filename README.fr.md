# dev-ready

[![CI](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml/badge.svg)](https://github.com/MoofonLi/dev-ready/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dev-ready)](https://pypi.org/project/dev-ready/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE)

[English](https://github.com/MoofonLi/dev-ready/blob/main/README.md) | **Français** | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/README.zh-TW.md)

Dites à votre agent de code ce que vous voulez construire, et dev-ready vous livre une application FastAPI + React fonctionnelle, prête pour le développement assisté par IA.

## Démarrage rapide

1. Installez la skill `dev-ready`. Choisissez une seule méthode par agent : installer les deux vous donne la skill en double.

**Claude Code** (y compris l'onglet **Code** de Claude Desktop)

```bash
claude plugin marketplace add MoofonLi/dev-ready
claude plugin install dev-ready@dev-ready
```

Dans une session Claude Code, `/plugin marketplace add MoofonLi/dev-ready` et `/plugin install dev-ready@dev-ready` font la même chose.

**Codex**

```bash
codex plugin marketplace add MoofonLi/dev-ready
```

Installez ensuite `dev-ready` depuis la marketplace ajoutée.

**Antigravity**

```bash
agy plugin install https://github.com/MoofonLi/dev-ready
```

**IBM Bob** : ajoutez le dépôt `MoofonLi/dev-ready` comme source de plugins, puis installez `dev-ready`.

**Tout autre agent** (depuis un terminal ; nécessite [Node.js](https://nodejs.org/), qui fournit `npx`)

```bash
npx skills add MoofonLi/dev-ready --skill dev-ready
```

2. Ouvrez votre outil d'IA et décrivez votre projet dans votre propre langue. Dans Claude Desktop, utilisez l'onglet **Code** : les conversations ordinaires et Cowork s'exécutent dans un bac à sable qui n'a pas accès à votre ordinateur.

> « Utilise dev-ready pour créer un portail de facturation client destiné aux petits studios. »

3. Lancez les deux commandes que l'IA vous donne pour démarrer l'application (`prestart.sh` et `docker compose watch`), puis ouvrez `http://localhost:8000` dans votre navigateur.

## Ce que la compétence fait pour vous

- Vous demande dans quelle langue discuter, puis s'y tient. Avant de modifier quoi que ce soit, elle vérifie que les outils nécessaires (`uv`, Docker et `git`) sont présents sur votre ordinateur.
- Pose sept courtes questions, une à la fois, chacune avec une réponse suggérée : ce que vous construisez (et si cela gère des connexions, des paiements ou des données personnelles), où placer le dossier du projet, à quel point vous voulez guider l'IA, l'apparence de l'application, les assistants supplémentaires à ajouter et l'endroit où l'application sera mise en ligne. Elle vous montre ensuite l'unique commande qu'elle va lancer et attend votre accord.
- Crée le projet à partir d'une version testée et figée du modèle, et note vos choix dans `AGENTS.md` pour que chaque session d'IA suivante les connaisse. Elle n'y enregistre jamais de mot de passe ni de clé.
- Vous aide à créer le premier compte administrateur, termine la configuration de votre façon de travailler et propose d'enregistrer une première version avec Git.
- Termine par les deux commandes qui démarrent votre application, explique comment commencer à travailler avec l'IA, donne le lien vers le guide de votre façon de travailler dans votre langue et vous indique de taper `/deploy` quand vous serez prêt à mettre en ligne.

## Ce que vous obtenez

- **Une application qui fonctionne** : chaque projet généré utilise FastAPI, React, PostgreSQL et Docker Compose, à partir d'un commit figé de [fastapi/full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) : un backend Python, un site React et une base de données, le tout démarré avec Docker. Il s'ouvre sur `http://localhost:8000`, et Mailpit récupère les e-mails de l'application pendant vos tests.
- **Prête pour tous les outils de code IA** : Claude, Codex, Antigravity et IBM Bob lisent les mêmes instructions (`AGENTS.md`) et les mêmes compétences (`.agents/skills/`, aussi liées en `.claude/skills` et `.bob/skills`).
- **Des garde-fous pour l'IA** : un petit script, `.agents/hooks/guard.py`, empêche trois erreurs courantes de l'IA : modifier à la main du code qui doit être généré, effacer votre base de données avec `docker compose down -v` sans votre accord (Claude et Antigravity vous demandent ; Codex et IBM Bob refusent), et terminer un tour sans vérifier les fichiers qu'elle vient de modifier.
- **Une façon de travailler avec l'IA** : l'un des trois flux d'ingénierie (ci-dessous), des documents de départ pour ce que vous construisez (`docs/requirements.md`) et la façon dont c'est construit (`docs/architecture.md`), et un tableau dans le `README.md` du projet qui indique quelle compétence utiliser selon la situation.
- **Des assistants optionnels** : vérifications de sécurité, vérification automatique des écrans, tests dans un vrai navigateur, modes de réponse brefs ou faciles à parcourir, carte du code, et une apparence soignée ou inspirée d'un produit connu. L'entretien propose ceux qui conviennent à votre application, et choisir l'apparence d'un produit apporte avec elle le savoir-faire de design.
- **La mise en ligne en une commande** : tapez `/deploy`, et l'IA configure vos réglages GitHub pour le serveur choisi, vérifie tout avant la mise en ligne, confirme que le site en ligne répond et marque chaque version avec la date.

## Flux d'ingénierie

Un flux d'ingénierie, c'est la façon dont vous et l'IA vous répartissez le travail. Vous en choisissez un pendant l'entretien, et chacun a un court guide.

- **`mattpocock`** (par défaut) — Vous lancez chaque étape vous-même. L'IA vous pose des questions jusqu'à ce que l'idée soit claire, puis la construit et la vérifie. Idéal si vous voulez garder la main ou si l'idée est encore floue ([Guide du flux](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.fr.md)).
- **`superpowers`** — Vous validez un plan ensemble, puis l'IA le réalise seule en confiant des morceaux à de nouvelles sessions d'assistance. Idéal pour un travail plus gros, en plusieurs parties ([Guide du flux](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/superpowers/README.fr.md)).
- **`addyosmani`** — L'IA écrit une courte spécification que vous validez, puis construit par petites étapes avec des vérifications de sécurité, de rapidité et de lancement intégrées. Idéal pour une application sur laquelle de vrais utilisateurs vont compter ([Guide du flux](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/addyosmani/README.fr.md)).

## Garder les compétences à jour

Chaque fichier de votre projet vous appartient dès le premier jour. Quand une nouvelle version de dev-ready sort, mettez d'abord à jour la compétence `dev-ready` elle-même, car c'est elle qui décide quelle version de dev-ready est lancée :

```bash
npx skills update dev-ready
```

Si vous l'avez installée comme plugin, mettez plutôt le plugin à jour dans votre outil d'IA, par exemple avec `/plugin marketplace update dev-ready` dans Claude Code.

Ensuite, dans votre projet, demandez à l'IA de mettre à jour les compétences du projet avec dev-ready. Elle rafraîchit les compétences que vous n'avez jamais modifiées, vous montre les différences avant de toucher une compétence que vous avez modifiée, et ne touche jamais au code de votre application, à `.env` ni à `## Project context`.

## Prérequis

- [uv](https://docs.astral.sh/uv/) pour créer le projet. Il installe Python 3.12+ pour vous si besoin. Il faut aussi une connexion internet vers `github.com` pendant la création du projet.
- Docker pour lancer l'application.
- `git` pour enregistrer des versions, mettre à jour les compétences et utiliser `/deploy` ; `/deploy` a aussi besoin de l'outil `gh` de GitHub.
- Fonctionne sur macOS, Linux et Windows (dans WSL).

## Avancé : utiliser le CLI directement

Si vous savez déjà exactement ce que vous voulez, vous pouvez sauter l'entretien et lancer dev-ready vous-même :

```bash
uvx dev-ready init my-app
```

Consultez [docs/cli-spec.md](https://github.com/MoofonLi/dev-ready/blob/main/docs/cli-spec.md) pour toutes les options (`--dir`, `--flow`, `--with`) et la signification de chaque code de sortie.

## Contribuer et licence

Consultez [AGENTS.md](https://github.com/MoofonLi/dev-ready/blob/main/AGENTS.md) pour les règles et commandes de développement du dépôt, et signalez les problèmes sur [github.com/MoofonLi/dev-ready/issues](https://github.com/MoofonLi/dev-ready/issues).

MIT — voir [LICENSE](https://github.com/MoofonLi/dev-ready/blob/main/LICENSE) et [THIRD_PARTY_NOTICES.md](https://github.com/MoofonLi/dev-ready/blob/main/THIRD_PARTY_NOTICES.md).
