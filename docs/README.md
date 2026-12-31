# Documentation — Backend

## Parcours recommandé

1. [Guide technique](TECHNICAL.md) : stack, installation PowerShell/Bash,
   activation du venv, dépannage, `.env`, données, API, TOTP et vérifications.
2. [Déploiement VPS](DEPLOYMENT_VPS.md) : PostgreSQL, Gunicorn, Nginx, CSP,
   réseau, SMTP, CI/CD, sauvegardes et restauration.
3. [Exploitation production](EXPLOITATION.md) : état réel du serveur,
   incidents rencontrés et résolutions, opérations courantes, diagnostic
   rapide — à consulter en premier en cas de problème.

Le guide technique décrit l'application ; le guide VPS est la source unique
pour les exemples de configuration d'exploitation ; le runbook décrit le
serveur tel qu'il est déployé. Les résultats d'anciens
tests ne remplacent pas une vérification de l'environnement cible.

## Workspace frontend/backend

Le frontend est un dépôt distinct : voir son
[index documentaire](../../portfolio-web/docs/README.md) dans le workspace
complet. Ce lien inter-dépôts nécessite de cloner les deux projets côte à côte ;
sur GitHub, ouvrir le dépôt frontend séparément.

## Maintenance documentaire

- Conserver un README court à la racine et les guides dans `docs/`.
- Mettre à jour ce sommaire et les liens lors d'un déplacement.
- Ne pas recopier les valeurs réelles de `.env`, les identifiants de comptes
  ou des clés dans les guides ; utiliser des exemples non sensibles.
- Ne pas annoncer un test, une sauvegarde ou un déploiement réussi sans
  preuve datée provenant de l'environnement concerné.
