# Video Publisher Studio

Le studio prépare une vidéo et une légende sur votre ordinateur. Vous pouvez l’utiliser sans compte Pinterest ou TikTok. La publication reste une étape séparée.

## Démarrage sous Windows

1. Installez Python 3.10 ou une version plus récente avec le lanceur `py`.
2. Extrayez tout le dossier ZIP dans un répertoire local où vous avez le droit d’écrire. Conservez les fichiers ensemble.
3. Double-cliquez sur **START_STUDIO.cmd**. Le premier démarrage peut télécharger les dépendances, dont FFmpeg si nécessaire. Laissez la fenêtre du terminal ouverte. Le studio s’affiche dans votre navigateur.
4. Si la page ne s’ouvre pas, copiez l’adresse locale affichée dans le terminal dans Chrome ou Edge. Gardez cette adresse privée.

## Premier essai avec Afterglow

Cliquez sur **Load sample**. La scène et la musique sont générées sur votre ordinateur. Écoutez la musique et lisez la légende. Cochez la case de confirmation des droits, puis cliquez sur **Export MP4 & caption**. Gardez l’onglet visible pendant les douze secondes d’animation et attendez la fin de l’encodage. Lisez la vidéo obtenue.

## Préparer votre propre contenu

| Commande | Utilisation |
| --- | --- |
| Choose a video or photo | Déposez une seule vidéo ou photo dans le cadre. Limite de 2 Gio. |
| Frame | Choisissez 9:16, carré, paysage ou format source. Les trois formats fixes conservent toute l’image et complètent les marges avec un fond adouci. |
| Sound | Gardez le son de la vidéo, remplacez-le avec un fichier de 200 Mio maximum ou supprimez-le. Une musique courte se répète. Pour une photo, choisissez une durée de 1 à 60 secondes. |
| Caption | Saisissez jusqu’à 2 000 caractères. Le nettoyage facultatif peut retirer des liens et des mentions utiles. Vérifiez les crédits après traitement. |
| Export MP4 & caption | Confirmez que vous avez les droits sur les images et le son. La vidéo et la légende sont enregistrées dans un nouveau dossier. |
| Session exports | Relisez une exportation et téléchargez une copie du MP4 ou de sa légende. Le texte reste séparé de la vidéo. |

## Retrouver le résultat

Le dossier `ready_to_post/studio/` se trouve à côté du lanceur. Chaque exportation crée son propre sous-dossier contenant `video.mp4`, `caption.txt` et `export.json`. Les fichiers restent disponibles même après la fermeture de la page. L’historique du navigateur se limite à la session en cours.

Vérifiez le début, le milieu et la fin du MP4 avec le son activé. Relisez la légende et contrôlez la présence d’informations privées dans l’image et dans l’audio. Si vous publiez manuellement, choisissez le bon compte et la bonne audience avant de confirmer dans l’application de destination.

## En cas de problème

- **Le studio ne démarre pas.** Vérifiez le résultat de `py -3 --version`, la connexion au premier démarrage et l’extraction complète du dossier.
- **Une vidéo ne s’affiche pas dans la zone source.** Certains codecs ne sont pas lisibles dans le navigateur. Essayez une copie MP4 H.264. Le fichier d’origine reste intact.
- **L’exportation s’arrête.** Vérifiez l’espace libre, le format des fichiers et la présence d’une piste audio dans le fichier de remplacement. Un seul export peut fonctionner à la fois.
- **Après le travail.** Fermez le studio avec Ctrl+C dans le terminal. Le déplacement du dossier peut nécessiter de recréer l’environnement Python local.

La version Studio autonome sert à préparer et relire vos fichiers. Le dépôt complet propose aussi une file de traitement Pinterest et une intégration TikTok facultative en ligne de commande.
