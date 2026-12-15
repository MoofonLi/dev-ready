# Guide du flux Matt Pocock

[English](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.md) | **Français** | [简体中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-CN.md) | [繁體中文](https://github.com/MoofonLi/dev-ready/blob/main/docs/flows/mattpocock/README.zh-TW.md)

Basé sur les compétences d'ingénierie de Matt Pocock. C'est vous qui lancez chaque étape, et rien n'avance sans votre feu vert. Idéal quand votre idée est encore floue : l'IA pose des questions jusqu'à ce que tout soit clair, puis passe à la construction. C'est terminé quand le code est écrit, testé et vérifié. Pour démarrer, décrivez ce que vous voulez et tapez `/grill-with-docs`. Ordre habituel : `/grill-with-docs → /to-spec → /to-tickets → /implement → /improve-codebase-architecture`.

| Situation | Compétences suggérées | Pourquoi |
|---|---|---|
| Petit changement clair | `/tdd → /code-review` | Vous savez déjà quoi changer, donc pas de questions. L'IA écrit un test qui échoue, le fait passer, puis relit sa modification. Pour un simple rangement qui ne change aucun comportement, utilisez juste `/implement`. |
| Fonctionnalité qui tient en une conversation | `/grill-with-docs → /implement` | L'IA pose des questions jusqu'à ce que les cas délicats soient clairs, puis construit avec des tests et vérifie, le tout d'un coup. |
| Fonctionnalité qui demande plusieurs conversations | `/grill-with-docs → /to-spec → /to-tickets → /implement` | L'IA écrit le plan et le découpe en petites tâches. Chaque nouvelle conversation en prend une avec `/implement` : vous pouvez vous arrêter quand vous voulez. Si le code devient confus, lancez `/improve-codebase-architecture`. |
| Objectif énorme ou encore flou | `/wayfinder → /to-spec → /to-tickets → /implement` | L'IA cerne d'abord le problème avec vous. Elle passe par `/research` pour les questions sur des services externes, et par un `/prototype` jetable quand vous voulez voir à quoi ressemble ou comment marche quelque chose. Ensuite seulement, elle écrit le plan et les tâches. |
| Quelque chose est cassé ou lent | `/diagnosing-bugs → /tdd → /code-review` | L'IA trouve la vraie cause, preuves à l'appui, avant de toucher au code, ajoute un test pour que le bug ne revienne pas, puis vérifie la correction. |
| Première mise en ligne | `/deploy` | Vous le tapez vous-même. L'IA vérifie votre configuration GitHub, remplit les réglages de votre serveur, lance les vérifications, confirme que le site en ligne répond et marque la version avec la date. |
| Chaque mise en ligne suivante | `/deploy` | L'IA relance tests et vérifications, met en ligne, confirme que le site répond et marque la version `vYYYY.MM.DD`. En cas d'échec, elle vous dit comment revenir en arrière. |
| Je ne sais pas par où commencer | Demandez à votre agent | Dites ce que vous voulez faire et demandez par où commencer. Il lit ce tableau dans le `README.md` de votre projet. |

Quelle que soit la situation, avant d'annoncer qu'un changement visible est terminé, l'IA lance `/verify` : elle teste l'application en marche sur `http://localhost:8000`, enregistre des captures des écrans modifiés dans `.scratch/evidence/`, puis vous dit quels contrôles ont réussi, lesquels ont échoué, et lesquels elle a dû sauter et pourquoi. Vous pouvez aussi taper `/verify` vous-même à tout moment.
