# Français

## Renommage et conformité — Patch Manager Extended

Le projet s'appelait Morphe Manager Extended. Il a été renommé **Patch Manager Extended**, dépôt et vitrine compris, pour des raisons légales et par respect pour le projet Morphe : Morphe demande une identité distincte pour les versions modifiées. C'est la même application, avec le même package `com.albatrozx.morpheextendedduo` et la même signature AlbatrozX, donc les mises à jour s'installent par-dessus sans perte de configuration. Le nom Morphe n'est utilisé que de façon descriptive pour indiquer la base d'origine.

### Rappel pour la prochaine version majeure

- **Changer le nom de paquet** : `com.albatrozx.morpheextendedduo` contient encore l'ancien nom et « duo ». Le remplacer par un package propre, par exemple `com.albatrozx.patchmanagerextended`, lors d'une version majeure annoncée, avec migration guidée de la configuration, car Android traitera le nouveau package comme une autre application : installation à côté, import de configuration, puis désinstallation de l'ancien seulement après vérification.
- **Nettoyage de code réel, pas seulement le nom** : retirer les identifiants hérités « duo » et « morpheextended » du code maison, des flux (`duo-release-*.json` gardés en alias de continuité), des commentaires et des chaînes, en gardant les alias de compatibilité le temps de la transition.
- **Conventionnel et légal** : notices GPL-3.0 et Apache-2.0 dans l'application et le dépôt, aucun composant fermé redistribué, aucun contournement de signature, identité visuelle distincte, aucun logo ni nom officiel revendiqué.

### Audit d'optimisation du code

Appliqué : bot stable uniquement avec publication en brouillon puis flux puis public, reprise idempotente, signature isolée en environnement protégé, flux patch avec alias duo de continuité, PotHelper retiré du parcours automatique mais laissé au cas où, parcours débutant en cinq étapes, pages anglaises `/en/`, sécurité GitHub activée.

Restant : renommage du package en version majeure, suppression progressive des alias duo, épinglage des Actions par SHA, attestation de provenance des APK, vérification des correctifs de sécurité microG dans la base Lite, test téléphone complet du parcours.

# English

## Rename and compliance — Patch Manager Extended

The project was called Morphe Manager Extended. It was renamed **Patch Manager Extended**, repository and showcase included, for legal reasons and out of respect for the Morphe project: Morphe requires a distinct identity for modified versions. It is the same application, with the same package `com.albatrozx.morpheextendedduo` and the same AlbatrozX signature, so updates install over the previous version without losing configuration. The Morphe name is only used descriptively to indicate the original base.

### Reminder for the next major version

- **Change the package name**: `com.albatrozx.morpheextendedduo` still contains the old name and "duo". Replace it with a clean package, for example `com.albatrozx.patchmanagerextended`, in an announced major version with guided configuration migration, because Android will treat the new package as a different application: install beside it, import configuration, then uninstall the old one only after verification.
- **Real code cleanup, not just the name**: remove inherited "duo" and "morpheextended" identifiers from home-made code, feeds (`duo-release-*.json` kept as continuity aliases), comments and strings, keeping compatibility aliases during the transition.
- **Conventional and legal**: GPL-3.0 and Apache-2.0 notices in the application and repository, no closed component redistributed, no signature bypass, distinct visual identity, no official logo or name claimed.

### Code optimization audit

Applied: stable-only bot with draft then feed then public publication, idempotent recovery, isolated signing in a protected environment, patch feed with duo continuity alias, PotHelper removed from the automatic flow but kept just in case, five-step beginner flow, English `/en/` pages, GitHub security enabled.

Remaining: package rename in a major version, gradual removal of duo aliases, pinning Actions by SHA, APK provenance attestation, verifying microG security fixes in the Lite base, full on-phone flow test.
