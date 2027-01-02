#!/usr/bin/env python3
"""Premier jet Morphe Extended Duo dans Morphe Manager classique.

Ajoute un onglet MicroG RE en navigation basse (Sources / Applications /
MicroG RE / Paramètres), page graphique Morphe (statut, installation
embarquée, versions stables uniquement) ouvrant la vraie interface Paramètres
MicroG (org.microg.gms.ui.MainSettingsActivity).

Usage: python3 patch-microg.py [checkout-morphe-manager] [overlay-dir]
Idempotent. L'asset MicroG embarqué doit être placé par le workflow dans
app/src/main/assets/microg/microg-re-extended.apk avant compilation.
"""
import pathlib
import shutil
import sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
overlay = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "overlay")

def patch(rel, pairs):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        if new in s:
            continue
        if old not in s:
            sys.exit(f"ancre introuvable dans {rel}: {old[:80]!r}")
        s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8")
    print("patché", rel)

# Package Duo conventionnel, distinct du Morphe Manager classique : installation a cote, pas mise a jour.
# Version unique : version.txt a cote de ce script (source de verite).
_vf = pathlib.Path(__file__).resolve().parent / "version.txt"
_vlines = _vf.read_text(encoding="utf-8").splitlines() if _vf.exists() else ["2.2.0", "20200"]
DUO_VERSION, DUO_CODE = _vlines[0].strip(), _vlines[1].strip()
import re as _re
_bg = root / "app/build.gradle.kts"
_bs = _bg.read_text(encoding="utf-8")
_bs = _bs.replace('applicationId = "app.morphe.manager"', 'applicationId = "com.albatrozx.morpheextendedduo"')
_bs = _re.sub(r'versionName = [^\n]+', f'versionName = "{DUO_VERSION}"', _bs, count=1)
_bs = _re.sub(r'        // VersionCode derived.*?versionCode = timestampVersionCode \+ versionCodeOffset\n', f'        versionCode = {DUO_CODE}\n', _bs, flags=_re.S)
if 'applicationId = "com.albatrozx.morpheextendedduo"' not in _bs or f'versionName = "{DUO_VERSION}"' not in _bs or f"versionCode = {DUO_CODE}" not in _bs:
    sys.exit("identité ou version Extended non appliquée dans build.gradle.kts (format amont changé ?), rien ne doit être compilé")
_bg.write_text(_bs, encoding="utf-8")
print(f"package Patch Manager Extended com.albatrozx.morpheextendedduo, version {DUO_VERSION} ({DUO_CODE})")
_st = root / "app/src/main/res/values/strings.xml"
_ss = _st.read_text(encoding="utf-8")
_ss = _re.sub(r'(<string name="app_name"[^>]*>)[^<]*(</string>)', r'\g<1>Patch Manager Extended\g<2>', _ss, count=1)
if ">Patch Manager Extended</string>" not in _ss:
    sys.exit("nom d'application Extended non appliqué dans strings.xml (format amont changé ?)")
_st.write_text(_ss, encoding="utf-8")


# Firebase/google-services : ajouter un client pour le nouveau package Duo, sinon processReleaseGoogleServices echoue.
import copy as _copy, json as _json
_gs = root / "app/google-services.json"
if _gs.exists():
    _data = _json.loads(_gs.read_text(encoding="utf-8"))
    _clients = _data.get("client", [])
    _have = {c.get("client_info", {}).get("android_client_info", {}).get("package_name") for c in _clients}
    for _src_pkg, _dst_pkg in [("app.morphe.manager", "com.albatrozx.morpheextendedduo"),
                               ("app.morphe.manager.debug", "com.albatrozx.morpheextendedduo.debug")]:
        if _dst_pkg not in _have:
            for _c in list(_clients):
                if _c.get("client_info", {}).get("android_client_info", {}).get("package_name") == _src_pkg:
                    _n = _copy.deepcopy(_c)
                    _n["client_info"]["android_client_info"]["package_name"] = _dst_pkg
                    _clients.append(_n)
                    break
    _gs.write_text(_json.dumps(_data, indent=2), encoding="utf-8")
    print("google-services.json : client Duo ajoute")

patch("app/src/main/java/app/morphe/manager/ui/screen/shared/MainNavigation.kt", [
    ("    APPS(R.string.apps, MaterialSymbols.Rounded.Apps),\n    SETTINGS",
     "    APPS(R.string.apps, MaterialSymbols.Rounded.Apps),\n    MICROG(R.string.microg_re, MaterialSymbols.Rounded.Cloud),\n    SETTINGS"),
])

patch("app/src/main/res/values/strings.xml", [
    ('<string name="apps">Apps</string>',
     '<string name="apps">Apps</string>\n    <string name="microg_re">MicroG RE</string>'),
])

patch("app/src/main/java/app/morphe/manager/ui/screen/HomeScreen.kt", [
    ("import app.morphe.manager.ui.screen.settings.SettingsPage",
     "import app.morphe.manager.ui.screen.microg.MicroGPage\nimport app.morphe.manager.ui.screen.settings.SettingsPage"),
    ("    val settingsScroll = rememberScrollState()\n",
     "    val settingsScroll = rememberScrollState()\n    val microgScroll = rememberScrollState()\n"),
    ("                MainPage.SETTINGS -> settingsScroll\n",
     "                MainPage.MICROG -> microgScroll\n                MainPage.SETTINGS -> settingsScroll\n"),
    ("                MainPage.SETTINGS -> false\n",
     "                MainPage.MICROG -> false\n                MainPage.SETTINGS -> false\n"),
    ("            MainPage.SETTINGS -> SettingsPage(",
     "            MainPage.MICROG -> MicroGPage(\n"
     "                scrollState = microgScroll,\n"
     "                bottomBarHeight = bottomBarHeight,\n"
     "                onHeaderHeightChange = { pageHeaderHeights[MainPage.MICROG] = it }\n"
     "            )\n\n"
     "            MainPage.SETTINGS -> SettingsPage("),
])

# Asset MicroG compresse dans l'APK (gain taille) : extraction via assets.open.
print("asset MicroG compresse")

# Self-update Duo : ne jamais télécharger le Morphe Manager officiel
# (package app.morphe.manager, incompatible avec com.albatrozx.morpheextendedduo).
# Canal propre Duo sur GitHub AlbatrozX/Patch-Manager-Extended :
# Stable uniquement : les deux constantes pointent le JSON stable Duo.
# Le repli Morphe API (officiel) est retiré ; repli = releases GitHub Duo.
patch("app/src/main/java/app/morphe/manager/util/Constants.kt", [
    ('const val MANAGER_REPO_URL = "$MORPHE_GITHUB_URL/morphe-manager"',
     'const val MANAGER_REPO_URL = "https://$GITHUB_HOST/AlbatrozX/Patch-Manager-Extended"'),
    ('const val MANAGER_RELEASE_JSON_URL = "$MANAGER_RAW_URL/main/app-release.json"',
     'const val MANAGER_RELEASE_JSON_URL = "https://$GITHUB_RAW_HOST/AlbatrozX/Patch-Manager-Extended/refs/heads/main/patch-release-stable.json"'),
    ('const val MANAGER_PRERELEASE_JSON_URL = "$MANAGER_RAW_URL/dev/app-release.json"',
     'const val MANAGER_PRERELEASE_JSON_URL = "https://$GITHUB_RAW_HOST/AlbatrozX/Patch-Manager-Extended/refs/heads/main/patch-release-stable.json"'),
])

_rel = root / "app/src/main/java/app/morphe/manager/network/api/ReleaseAPI.kt"
_rs = _rel.read_text(encoding="utf-8")
_old_fallback = """            getManagerFromJson(branch).fallbackTo {
                Log.w(LOG_TAG, "Manager JSON unavailable, falling back to Morphe API")
                getManagerFromApi(branch)
            }.fallbackTo {
                Log.w(LOG_TAG, "Manager JSON unavailable through Morphe API, falling back to GitHub API")
                getManagerFromGitHub()
            }"""
_new_fallback = """            getManagerFromJson(branch).fallbackTo {
                Log.w(LOG_TAG, "Duo JSON unavailable, falling back to Duo GitHub releases")
                getManagerFromGitHub()
            }"""
if _new_fallback not in _rs:
    if _old_fallback not in _rs:
        sys.exit("ancre fallback updater introuvable dans ReleaseAPI.kt")
    _rs = _rs.replace(_old_fallback, _new_fallback, 1)
    _rel.write_text(_rs, encoding="utf-8")
print("self-update Duo : canal GitHub AlbatrozX/Patch-Manager-Extended, repli officiel retiré")

# Annonce mise a jour accueil Extended, comme l'origine : verification au
# lancement toujours (meme si autoUpdates OFF), bandeau en haut avec la
# version Patch Manager Extended trouvee, clic = details/changelog.
patch("app/src/main/java/app/morphe/manager/ui/viewmodel/HomeViewModel.kt", [
    ("            if (prefs.autoUpdates.get().checksOnLaunch) checkForManagerUpdates()\n",
     "            // Extended : annonce de mise à jour sur l’accueil, vérification au lancement toujours.\n            checkForManagerUpdates()\n"),
])
# Morphe v2.14.0 : l\'état de mise à jour du manager est un objet dédié
# (ManagerUpdateAlertState) et sa carte vit dans HomeAlertCards.kt.
patch("app/src/main/java/app/morphe/manager/ui/screen/home/HomeNotifications.kt", [
    ("    val waitingForNetwork: Boolean\n)\n\n/** Transient",
     "    val waitingForNetwork: Boolean,\n    val version: String? = null\n)\n\n/** Transient"),
])
patch("app/src/main/java/app/morphe/manager/ui/screen/home/HomeAlertCards.kt", [
    ("        title = stringResource(\n            when {\n                update.failed -> R.string.home_update_error\n                download != null -> R.string.downloading_manager_update\n                installing -> R.string.installing_manager_update\n                else -> R.string.home_update_available\n            }\n        ),\n",
     "        title = if (!update.failed && download == null && !installing) \"Mise à jour Patch Manager Extended disponible\" else stringResource(\n            when {\n                update.failed -> R.string.home_update_error\n                download != null -> R.string.downloading_manager_update\n                installing -> R.string.installing_manager_update\n                else -> R.string.home_update_available\n            }\n        ),\n"),
    ("            update.stage == UpdateViewModel.State.CAN_INSTALL -> stringResource(R.string.home_update_available_subtitle)\n",
     "            update.stage == UpdateViewModel.State.CAN_INSTALL -> update.version?.let { \"Version $it prête à installer\" } ?: stringResource(R.string.home_update_available_subtitle)\n"),
])
patch("app/src/main/java/app/morphe/manager/ui/screen/HomeScreen.kt", [
    ("            waitingForNetwork = managerDownloadWaiting\n        ),\n",
     "            waitingForNetwork = managerDownloadWaiting,\n            version = homeViewModel.updatedManagerVersion?.takeIf(String::isNotEmpty)\n        ),\n"),
])
print("annonce de mise à jour sur l’accueil Extended (version affichée, vérification au lancement)")

# Notifications FCM manager officielles -> topics Duo (aucun push officiel trompeur),
# topics patchs Morphe conservés.
_notif = root / "app/src/main/java/app/morphe/manager/notification/UpdateNotificationDelivery.kt"
if _notif.exists():
    _ns = _notif.read_text(encoding="utf-8")
    _ns = _ns.replace('"morphe_updates_dev"', '"morphe_extended_duo_updates_dev"')
    _ns = _ns.replace('"morphe_updates"', '"morphe_extended_duo_updates"')
    _notif.write_text(_ns, encoding="utf-8")
    print("topics FCM manager -> Duo")

dest = root / "app/src/main/java/app/morphe/manager/ui/screen/microg/MicroGPage.kt"
dest.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(overlay / "MicroGPage.kt", dest)
print("copié", dest)
print("MicroG RE intégré : onglet navigation basse + page Morphe + paramètres MicroG")

# Fenêtre internet séparée de téléchargement manuel (WebView à côté de
# l’application, pas le navigateur, pas une page intégrée dans le dialogue).
_dl_dest = root / "app/src/main/java/app/morphe/manager/ui/screen/home/ExtendedDownloadActivity.kt"
shutil.copyfile(overlay / "ExtendedDownloadActivity.kt", _dl_dest)
print("copié", _dl_dest)
_mf_dl = root / "app/src/main/AndroidManifest.xml"
_ms_dl = _mf_dl.read_text(encoding="utf-8")
if "ExtendedDownloadActivity" not in _ms_dl:
    _ms_dl = _ms_dl.replace(
        "</application>",
        '        <activity android:name="app.morphe.manager.ui.screen.home.ExtendedDownloadActivity"'
        ' android:exported="false" android:label="Téléchargement" />\n    </application>', 1)
    _mf_dl.write_text(_ms_dl, encoding="utf-8")
if "ExtendedDownloadActivity" not in _mf_dl.read_text(encoding="utf-8"):
    sys.exit("ExtendedDownloadActivity non déclarée dans le manifeste (format amont changé ?)")
print("fenêtre de téléchargement manuel déclarée dans le manifeste")

# Flag Shizuku : permission API_V23 declaree, Duo apparait dans Shizuku pour autorisation.
_mf = root / "app/src/main/AndroidManifest.xml"
_ms = _mf.read_text(encoding="utf-8")
if "moe.shizuku.manager.permission.API_V23" not in _ms:
    _ms = _ms.replace("</manifest>",
        '    <uses-permission android:name="moe.shizuku.manager.permission.API_V23" />\n</manifest>', 1)
    _mf.write_text(_ms, encoding="utf-8")
if "moe.shizuku.manager.permission.API_V23" not in _mf.read_text(encoding="utf-8"):
    sys.exit("permission Shizuku API_V23 non déclarée dans le manifeste (format amont changé ?)")
print("flag Shizuku API_V23 déclaré")


# Interface native de mise a jour Morphe masquee : applications stables, sélection patchs preview conservée, interface Duo calibree sur le depot GitHub Duo et ses
# recompilations automatiques), pas dans les parametres natifs qui pointent
# les depots officiels. Les preferences internes continuent de fonctionner.
_upd = root / "app/src/main/java/app/morphe/manager/ui/screen/settings/advanced/UpdatesItems.kt"
_us = _upd.read_text(encoding="utf-8")
if "Extended Duo : toggle preversions natif masque" not in _us:
    import re as _re2
    _us2 = _re2.sub(
        r"    (?:DialogHost\(visible = showPrereleaseWarning\.value\) \{|if \(showPrereleaseWarning\.value\) \{).*?\n    \}\n\n    // Use manager prereleases toggle\n    SettingsSwitchItem\(.*?\n    \)\n",
        "    // Extended Duo : toggle preversions manager masque, applications stables, patchs preview dans Sources.\n",
        _us, flags=_re2.S)
    if _us2 == _us:
        sys.exit("ancre toggle preversions UpdatesItems introuvable")
    _upd.write_text(_us2, encoding="utf-8")
print("toggle preversions manager masque (applications stables, patchs preview conservés)")

# Sélection des patchs preview conservée : le toggle de la source officielle reste visible dans Sources.
print("sélection patchs preview conservée")

# Navigation basse adaptative (DPI, diagonale, taille d'écriture, langue) :
# 4 onglets + bouton trailing "Select APK" serrent les libellés longs
# (Applications / Paramètres). Slots proportionnels aux libellés mesurés,
# texte auto-réduit juste assez pour tenir sur une ligne sans troncature,
# marges réduites. Les intitulés restent toujours affichés.
_pill = root / "app/src/main/java/app/morphe/manager/ui/screen/shared/FloatingPillBar.kt"
_ps = _pill.read_text(encoding="utf-8")
if "Extended : navigation basse adaptative" not in _ps:
    for old, new in [
        ("import androidx.compose.foundation.clickable",
         "import androidx.compose.foundation.clickable\nimport androidx.compose.foundation.text.TextAutoSize"),
        ("import androidx.compose.ui.semantics.semantics",
         "import androidx.compose.ui.semantics.semantics\nimport androidx.compose.ui.text.style.TextAlign\nimport androidx.compose.ui.text.style.TextOverflow"),
        ("import androidx.compose.ui.unit.dp",
         "import androidx.compose.ui.unit.dp\nimport androidx.compose.ui.unit.sp"),
        ("showLabel = weights != null,",
         "showLabel = true, // Extended : navigation basse adaptative, intitulés toujours affichés"),
        # Slots proportionnels même quand tout ne tient pas à taille pleine :
        # les libellés longs reçoivent plus de largeur, les courts moins.
        ("            total <= width -> needed.map { (it + (width - total) / labels.size).value }\n            else -> null",
         "            total <= width -> needed.map { (it + (width - total) / labels.size).value }\n            else -> needed.map { it.value }"),
        ("private val PillInset = 6.dp", "private val PillInset = 4.dp"),
        ("private val PillLabelPadding = 4.dp", "private val PillLabelPadding = 2.dp"),
    ]:
        if old not in _ps:
            sys.exit(f"ancre FloatingPillBar introuvable: {old[:70]!r}")
        _ps = _ps.replace(old, new, 1)
    old_text = """                Text(
                    text = item.label,
                    style = MaterialTheme.typography.labelSmall,
                    color = contentColor,
                    maxLines = 1,
                    modifier = Modifier
                        .padding(horizontal = PillLabelPadding)
                        .clearAndSetSemantics {}
                )"""
    new_text = """                Text(
                    text = item.label,
                    style = MaterialTheme.typography.labelSmall,
                    color = contentColor,
                    maxLines = 1,
                    softWrap = false,
                    overflow = TextOverflow.Ellipsis,
                    textAlign = TextAlign.Center,
                    autoSize = TextAutoSize.StepBased(
                        minFontSize = 8.sp,
                        maxFontSize = MaterialTheme.typography.labelSmall.fontSize
                    ),
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = PillLabelPadding)
                        .clearAndSetSemantics {}
                )"""
    if old_text not in _ps:
        sys.exit("ancre texte libellé FloatingPillBar introuvable")
    _ps = _ps.replace(old_text, new_text, 1)
    _pill.write_text(_ps, encoding="utf-8")
print("navigation basse adaptative : slots proportionnels + texte auto-réduit")

# Bouton trailing "Select APK" resserré pour laisser la place aux 4 onglets.
_apkbtn_candidates = sorted(root.glob("app/src/main/java/**/FloatingApkButton.kt"))
if not _apkbtn_candidates:
    sys.exit("FloatingApkButton.kt introuvable")
_apkbtn = _apkbtn_candidates[0]
_as = _apkbtn.read_text(encoding="utf-8")
if "Extended : bouton Select APK adaptatif" not in _as:
    for old, new in [
        ("import androidx.compose.foundation.clickable",
         "import androidx.compose.foundation.clickable\nimport androidx.compose.foundation.text.TextAutoSize"),
        ("import androidx.compose.ui.unit.dp",
         "import androidx.compose.ui.unit.dp\nimport androidx.compose.ui.unit.sp"),
        ("private val FloatingApkButtonMaxWidth = 128.dp",
         "private val FloatingApkButtonMaxWidth = 96.dp // Extended : bouton Select APK adaptatif"),
        ("modifier = Modifier.padding(horizontal = 10.dp)",
         "modifier = Modifier.padding(horizontal = 6.dp)"),
        ("""                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,""",
         """                            maxLines = 1,
                            softWrap = false,
                            overflow = TextOverflow.Ellipsis,
                            autoSize = TextAutoSize.StepBased(
                                minFontSize = 8.sp,
                                maxFontSize = MaterialTheme.typography.labelSmall.fontSize
                            ),"""),
    ]:
        if old not in _as:
            sys.exit(f"ancre FloatingApkButton introuvable: {old[:70]!r}")
        _as = _as.replace(old, new, 1)
    _apkbtn.write_text(_as, encoding="utf-8")
print("bouton Select APK adaptatif")

# Marges horizontales de la barre réduites sur téléphone (4 onglets + trailing).
# Morphe v2.14.0 : FloatingPillBar n\'a plus de paramètre horizontalPadding,
# la marge vient de contentPadding, réduite ici à 8 dp.
_pillbar = root / "app/src/main/java/app/morphe/manager/ui/screen/shared/FloatingPillBar.kt"
_pbs = _pillbar.read_text(encoding="utf-8")
if "Extended : marges barre basse réduites" not in _pbs:
    _anchor = ".padding(horizontal = rememberWindowSize().contentPadding)"
    if _anchor not in _pbs:
        sys.exit("ancre marges FloatingPillBar introuvable")
    _pbs = _pbs.replace(_anchor,
        ".padding(horizontal = 8.dp) // Extended : marges barre basse réduites", 1)
    _pillbar.write_text(_pbs, encoding="utf-8")
print("marges barre basse réduites")

# Indication MicroG sur les cartes YouTube / YouTube Music :
# officiel = rien, Lite reconnu = avertissement possible, absent/inconnu = installer d'abord.
_cards = root / "app/src/main/java/app/morphe/manager/ui/screen/home/HomeAppCards.kt"
_cs = _cards.read_text(encoding="utf-8")
if "duoMicroGVariant" not in _cs:
    _cs = _cs.replace("import androidx.compose.ui.platform.LocalDensity",
        "import android.content.Context\nimport android.content.pm.PackageManager\nimport androidx.compose.ui.platform.LocalContext\nimport androidx.compose.ui.platform.LocalDensity", 1)
    helper = '''
/** Extended : variante MicroG installée (officiel Morphe, Lite AlbatrozX, autre, absente). */
private fun duoMicroGVariant(context: Context): String = runCatching {
    val flags = PackageManager.GET_SIGNING_CERTIFICATES
    val info = context.packageManager.getPackageInfo("app.morphe.android.gms", flags)
    val certs = (info.signingInfo?.apkContentsSigners?.toList() ?: emptyList()) +
        (info.signingInfo?.signingCertificateHistory?.toList() ?: emptyList())
    val hashes = certs.map { sig ->
        java.security.MessageDigest.getInstance("SHA-256").digest(sig.toByteArray())
            .joinToString("") { "%02x".format(it) }
    }
    when {
        hashes.any { it.equals("0b6c9515afb195fac59601696ba0a7907a0b217ccf720b43148427ccf64343e7", true) } -> "official"
        hashes.any { it.equals("9421d43c86a4497bdd3b3d9fe89dcee35f39b18195b31ea5ad16621e31c7af5e", true) } -> "lite"
        else -> "unknown"
    }
}.getOrDefault("absent")

'''
    anchor = "/**\n * One home screen card for [item]"
    if anchor not in _cs:
        sys.exit("ancre HomeAppCard introuvable")
    _cs = _cs.replace(anchor, helper + anchor, 1)
    if "subtitle = status.line()," not in _cs:
        sys.exit("ancre subtitle HomeAppCard introuvable")
    _cs = _cs.replace("subtitle = status.line(),",
        '''subtitle = if (item.packageName == "com.google.android.youtube" ||
                item.packageName == "com.google.android.apps.youtube.music") {
                when (duoMicroGVariant(LocalContext.current)) {
                    "official" -> status.line()
                    "lite" -> AppCardLine("MicroG RE Lite reconnu (si YouTube avertit : « Ignorer », ne pas désinstaller)", emphasized = true)
                    else -> AppCardLine("Installer MicroG d'abord (onglet MicroG RE)", emphasized = true)
                }
            } else status.line(),''', 1)
    _cards.write_text(_cs, encoding="utf-8")
print("indication MicroG cartes YouTube/YouTube Music")

# --- Extended 2.8.1 : parcours un clic, telechargement arriere-plan, reuse local ---
# 1. Menu "Besoin d'aide pour trouver l'APK ?" supprime : la version recommandee
#    est deja preselectionnee (selectedVersion = recommended), le bouton principal
#    la telecharge en un clic. Sauvegarde/installee/expert restent disponibles.
# 2. Telechargement arriere-plan : URL directe du bouton de telechargement
#    recuperee dans la page (APKMirror download/?key= -> download.php, etc.),
#    DownloadManager dans Telechargements, reprise automatique par
#    DownloadedApkLookup. Aucune page de validation a cliquer ; si aucun lien
#    direct n'est recuperable, message clair en une phrase + choix manuel.
# 3. Avant tout telechargement, une APK du meme package et de la meme version
#    recommandee deja dans Telechargements est reutilisee directement.
# 4. Ecran de succes YouTube/YouTube Music : rappel reconnexion MicroG dans
#    tous les cas, meme sans import de configuration.
# 5. "Optimiser pour mon architecture" coche par defaut (stripUnusedNativeLibs,
#    levier amont reel), boost installation/RAM coche par defaut (heap JVM
#    patcher 40 % RAM plafonne 4096 Mo au lieu d'un tiers plafonne 3072 Mo,
#    cache HTTP 150 Mo au lieu de 100 Mo), caches un peu augmentes, tampon
#    d'ecriture installateur 256 Ko. Aucun levier de parallelisme patcher
#    expose en amont : les threads compilateur JVM sont deja regles (cores-1,
#    plafond 3, mesures amont), on n'y touche pas.

_patching_flow = "app/src/main/java/app/morphe/manager/ui/screen/home/PatchingFlowDialogs.kt"
if not (root / _patching_flow).exists():
    # Morphe v2.14.0 : l\'écran de choix de l\'APK vit dans ApkSourceScreen.kt.
    _patching_flow = "app/src/main/java/app/morphe/manager/ui/screen/home/ApkSourceScreen.kt"
_patching_flow_src = (root / _patching_flow).read_text(encoding="utf-8")
_title_pair = ("        title = stringResource(R.string.home_apk_availability_title),",
     '        title = if (isExpertMode) "Choisir la version à patcher" else "Version recommandée sélectionnée",')
if "primaryText = stringResource(R.string.home_apk_availability_find)" in _patching_flow_src:
    patch(_patching_flow, [
        _title_pair,
        ("                    primaryText = stringResource(R.string.home_apk_availability_find),",
         '                    primaryText = "Télécharger la version recommandée" +\n'
         '                        ((selectedDownloadVersion?.target?.version ?: recommendedVersion?.version)\n'
         '                            ?.let { " $it" } ?: ""),'),
        ("                    secondaryText = stringResource(R.string.home_apk_availability_have),",
         '                    secondaryText = "J\'ai déjà l\'APK",'),
    ])
elif "ApkSourceScreen" in _patching_flow and "text = stringResource(R.string.home_apk_availability_find)" in _patching_flow_src:
    # Morphe v2.14.0 : ButtonAction, version demandée portée par la requête.
    patch(_patching_flow, [
        _title_pair,
        ("                text = stringResource(R.string.home_apk_availability_find),",
         '                text = "Télécharger la version recommandée" +\n'
         '                    (request.requestedVersion?.let { " $it" } ?: ""),'),
        ("                text = stringResource(R.string.home_apk_availability_have),",
         '                text = "J\'ai déjà l\'APK",'),
    ])
elif "text = stringResource(R.string.home_apk_availability_find)" in _patching_flow_src:
    # Morphe v2.13.0 : AppDialogButtonRow remplacé par DialogAction.
    patch(_patching_flow, [
        _title_pair,
        ("                text = stringResource(R.string.home_apk_availability_find),",
         '                text = "Télécharger la version recommandée" +\n'
         '                    ((selectedDownloadVersion?.target?.version ?: recommendedVersion?.version)\n'
         '                        ?.let { " $it" } ?: ""),'),
        ("                text = stringResource(R.string.home_apk_availability_have),",
         '                text = "J\'ai déjà l\'APK",'),
    ])
elif "Télécharger la version recommandée" not in _patching_flow_src:
    sys.exit("ancre PatchingFlowDialogs introuvable : ni primaryText ni DialogAction")
print("menu « Besoin d’aide » supprimé, version recommandée en un clic (Extended 2.8.1)")

# Extended 2.8.2 : menu "Choisir la version a patcher" supprime toujours,
# meme en mode expert. On va directement a l'etape telecharger la version
# recommandee. Copie sauvegardee a la version recommandee reutilisee dans
# tous les modes. Le choix expert des patchs reste ailleurs, intact.
patch("app/src/main/java/app/morphe/manager/ui/viewmodel/PatchFlow.kt", [
    ("        val shouldAutoUseSaved = !expertMode &&\n",
     "        val shouldAutoUseSaved =\n"),
    # Morphe v2.14.0 : écran source dédié, téléchargement direct sans menu version.
    ("""        if (shouldAutoUseSaved) {
            useSavedApk()
        } else {
            advanceTo(Screen.ApkSource())
        }""",
     """        if (shouldAutoUseSaved) {
            useSavedApk()
        } else {
            // Extended : pas de menu de choix de version, directement
            // l'étape télécharger la version recommandée.
            openDownload()
        }"""),
])
patch("app/src/main/java/app/morphe/manager/ui/viewmodel/BatchPatcherViewModel.kt", [
    # Morphe v2.14.0 : le choix d'APK en file passe par showApkChoice.
    ("        advanceTo(Screen.ApkSource(queue))\n",
     "        // Extended : pas de menu de choix de version en file non plus,\n"
     "        // directement l'étape télécharger la version recommandée.\n"
     "        openDownload()\n"),
])
print("menu « Choisir la version » supprimé toujours, téléchargement de la version recommandée direct (Extended 2.8.2)")

patch("app/src/main/java/app/morphe/manager/domain/apk/DownloadedApkFinder.kt", [
    ("private const val MAX_CANDIDATES = 5",
     "private const val MAX_CANDIDATES = 30"),
    ("""data class DownloadedApk(
    val file: File,
    val packageName: String
)""",
     """data class DownloadedApk(
    val file: File,
    val packageName: String,
    val versionName: String? = null
)"""),
    ("    private val readCache = LruCache<String, Read>(16)",
     "    private val readCache = LruCache<String, Read>(64)"),
    ("    suspend fun find(packageName: String, since: Long): DownloadedApk? = withContext(Dispatchers.IO) {",
     "    suspend fun find(packageName: String, since: Long, versionName: String? = null): DownloadedApk? = withContext(Dispatchers.IO) {"),
    ("            .firstNotNullOfOrNull { file -> read(file)?.takeIf { it.packageName == packageName } }",
     "            .firstNotNullOfOrNull { file -> read(file)?.takeIf { it.packageName == packageName && (versionName == null || it.versionName == versionName) } }"),
    ("            DownloadedApk(file, ApkManifest.of(file).packageName)",
     "            ApkManifest.of(file).let { DownloadedApk(file, it.packageName, it.versionName) }"),
])

patch("app/src/main/java/app/morphe/manager/ui/model/DownloadedApkLookup.kt", [
    ("    private data class Download(val packageName: String, val since: Long)",
     "    private data class Download(val packageName: String, val since: Long, val versionName: String? = null)"),
    ("""    fun expect(packageName: String) {
        download = Download(packageName, System.currentTimeMillis())
    }""",
     """    fun expect(packageName: String, versionName: String? = null) {
        // Extended : version connue = une APK deja dans Telechargements a cette
        // version exacte est reprise directement, sans retélécharger. Sans
        // version, seules les nouvelles copies comptent, comme avant.
        download = Download(
            packageName,
            if (versionName != null) 0L else System.currentTimeMillis(),
            versionName
        )
    }"""),
    ("            val apk = finder.find(current.packageName, current.since)",
     "            val apk = finder.find(current.packageName, current.since, current.versionName)"),
])

patch("app/src/main/java/app/morphe/manager/ui/viewmodel/PatchFlow.kt", [
    ("            current.packageName?.let(downloadedApk::expect)",
     "            current.packageName?.let { downloadedApk.expect(it, current.requestedVersion) }"),
])
patch("app/src/main/java/app/morphe/manager/ui/viewmodel/BatchPatcherViewModel.kt", [
    ("            downloadedApk.expect(choice.item.packageName)",
     "            downloadedApk.expect(choice.item.packageName, choice.requestedVersion)"),
])
print("reutilisation APK Telechargements meme package + meme version (Extended 2.8.1)")

# Ecran de succes : rappel reconnexion MicroG, YouTube / YouTube Music, toujours.
patch("app/src/main/java/app/morphe/manager/ui/screen/patcher/PatcherStates.kt", [
    ("""        notices = {
            val foreignMark = foreignFormFactor?.mark()""",
     """        notices = {
            // Extended : dans tous les cas apres patchage/installation, meme sans
            // import de configuration, la reconnexion MicroG est a refaire.
            ResultNotice(
                text = "Pense à te reconnecter à ton compte YouTube classique dans MicroG à l'ouverture de YouTube : c'est nécessaire dans tous les cas après le patchage et l'installation. Si YouTube affiche « Le MicroG installé n’est pas recommandé par Morphe », c’est normal avec MicroG RE Lite : appuie sur « Ignorer » et ne désinstalle pas MicroG."
                    .takeIf {
                        summary.packageName == "com.google.android.youtube" ||
                            summary.packageName == "com.google.android.apps.youtube.music"
                    },
                tone = SemanticTone.Primary,
                icon = MaterialSymbols.Rounded.Person
            )
            val foreignMark = foreignFormFactor?.mark()"""),
])
print("rappel reconnexion MicroG ecran de succes (Extended 2.8.1)")

# Extended 2.8.5 : mode expert désactivé par défaut, migration douce.
# Le défaut amont est déjà false, mais un ancien état hérité peut avoir laissé
# use_expert_mode=true sans choix explicite dans cette version. On ajoute un
# marqueur de choix explicite : tant qu'il est absent, on repasse en mode
# simple recommandé ; dès que l'utilisateur touche l'interrupteur expert dans
# les paramètres, son choix est marqué et n'est plus jamais écrasé.
patch("app/src/main/java/app/morphe/manager/domain/manager/PreferencesManager.kt", [
    ('    val useExpertMode = booleanPreference("use_expert_mode", false)',
     '    val useExpertMode = booleanPreference("use_expert_mode", false)\n\n'
     '    /** Extended 2.8.5 : vrai seulement après un choix explicite du mode expert dans les paramètres. */\n'
     '    val expertModeUserChosen = booleanPreference("expert_mode_user_chosen", false)'),
    ("""            // Auto-enable prereleases for dev versions""",
     """            // Extended 2.8.5 : mode simple par défaut. Sans choix explicite
            // marqué, un ancien état hérité en mode expert repasse en mode
            // simple recommandé ; un choix explicite ultérieur est conservé.
            if (!expertModeUserChosen.get()) {
                if (useExpertMode.get()) useExpertMode.update(false)
                expertModeUserChosen.update(true)
            }

            // Auto-enable prereleases for dev versions"""),
])
patch("app/src/main/java/app/morphe/manager/ui/viewmodel/SettingsViewModel.kt", [
    ("""    fun setExpertMode(enabled: Boolean) = viewModelScope.launch {
        prefs.useExpertMode.update(enabled)""",
     """    fun setExpertMode(enabled: Boolean) = viewModelScope.launch {
        // Extended 2.8.5 : choix explicite, il ne sera plus écrasé par la migration.
        prefs.expertModeUserChosen.update(true)
        prefs.useExpertMode.update(enabled)"""),
])
print("mode expert désactivé par défaut, migration douce sans écraser un choix explicite (Extended 2.8.5)")

# Architecture par defaut + boost installation/RAM par defaut.
patch("app/src/main/java/app/morphe/manager/domain/manager/PreferencesManager.kt", [
    ('    val stripUnusedNativeLibs = booleanPreference("strip_unused_native_libs", false)',
     '    // Extended 2.8.1 : "Optimiser pour mon architecture" coche par defaut.\n'
     '    val stripUnusedNativeLibs = booleanPreference("strip_unused_native_libs", true)\n\n'
     '    /** Extended 2.8.1 : boost installation/RAM, coche par defaut (heap patcher + cache HTTP). */\n'
     '    val extendedBoostInstallRam = booleanPreference("extended_boost_install_ram", true)'),
])
patch("app/src/main/res/values-fr-rFR/strings.xml", [
    ("Optimiser pour l\\'architecture de l\\'appareil",
     "Optimiser pour mon architecture"),
])
patch("app/src/main/res/values/strings.xml", [
    ("Optimize for device architecture",
     "Optimize for my architecture"),
])
patch("app/src/main/java/app/morphe/manager/ui/viewmodel/SettingsViewModel.kt", [
    ("""    fun setStripUnusedNativeLibs(enabled: Boolean) = viewModelScope.launch {
        prefs.stripUnusedNativeLibs.update(enabled)
    }""",
     """    fun setStripUnusedNativeLibs(enabled: Boolean) = viewModelScope.launch {
        prefs.stripUnusedNativeLibs.update(enabled)
    }

    /** Extended 2.8.1 : boost installation/RAM (heap patcher, cache HTTP au prochain demarrage). */
    fun setExtendedBoostInstallRam(enabled: Boolean) = viewModelScope.launch {
        prefs.extendedBoostInstallRam.update(enabled)
    }"""),
])
patch("app/src/main/java/app/morphe/manager/ui/screen/settings/advanced/PatcherSettings.kt", [
    ("    val stripUnusedNativeLibs by prefs.stripUnusedNativeLibs.getAsState()",
     "    val stripUnusedNativeLibs by prefs.stripUnusedNativeLibs.getAsState()\n"
     "    val extendedBoostInstallRam by prefs.extendedBoostInstallRam.getAsState()"),
    ("""                // Entry point other apps use to start a re-patch queue""",
     """                // Extended 2.8.1 : boost reel, heap JVM patcher 40 % RAM (plafond
                // 4096 Mo) au lieu d'un tiers (plafond 3072 Mo), cache HTTP 150 Mo
                // au lieu de 100 Mo au prochain demarrage de l'application.
                SettingsSwitchItem(
                    checked = extendedBoostInstallRam,
                    onToggle = { settingsViewModel.setExtendedBoostInstallRam(!extendedBoostInstallRam) },
                    icon = MaterialSymbols.Rounded.Memory,
                    title = "Boost installation / RAM",
                    subtitle = "Heap du patcher augmenté (40 % de la RAM, plafond 4096 Mo) et cache HTTP 150 Mo au prochain démarrage. Coché par défaut."
                )
                // Entry point other apps use to start a re-patch queue"""),
])
patch("app/src/main/java/app/morphe/manager/patcher/runtime/PatcherProcesses.kt", [
    ("""    private val jvmHeapLimitMb by lazy {
        val memoryInfo = ActivityManager.MemoryInfo()
        app.getSystemService(ActivityManager::class.java).getMemoryInfo(memoryInfo)
        val ramMb = bytesToMebibytes(memoryInfo.totalMem).toInt()
        if (Process.is64Bit()) {
            val minimum = minOf(HEAP_LIMIT_MINIMUM_MB, ramMb * HEAP_LIMIT_MAXIMUM_RAM_PERCENT / 100)
            (ramMb / 3).coerceIn(minimum, HEAP_LIMIT_MAXIMUM_MB)
        } else {
            (ramMb / 2).coerceIn(HEAP_LIMIT_32_BIT_MINIMUM_MB, HEAP_LIMIT_32_BIT_MAXIMUM_MB)
        }
    }""",
     """    // Extended 2.8.1 : relu a chaque lancement pour que le boost prenne effet
    // sans redemarrage. Boost coche par defaut : 40 % de la RAM, plafond
    // 4096 Mo, au lieu d'un tiers de la RAM, plafond 3072 Mo. Le repli sur le
    // heap minimum reste en place si la reservation echoue.
    private val jvmHeapLimitMb: Int
        get() {
            val memoryInfo = ActivityManager.MemoryInfo()
            app.getSystemService(ActivityManager::class.java).getMemoryInfo(memoryInfo)
            val ramMb = bytesToMebibytes(memoryInfo.totalMem).toInt()
            return if (Process.is64Bit()) {
                val minimum = minOf(HEAP_LIMIT_MINIMUM_MB, ramMb * HEAP_LIMIT_MAXIMUM_RAM_PERCENT / 100)
                if (prefs.extendedBoostInstallRam.getBlocking()) {
                    (ramMb * 2 / 5).coerceIn(minimum, 4096)
                } else {
                    (ramMb / 3).coerceIn(minimum, HEAP_LIMIT_MAXIMUM_MB)
                }
            } else {
                (ramMb / 2).coerceIn(HEAP_LIMIT_32_BIT_MINIMUM_MB, HEAP_LIMIT_32_BIT_MAXIMUM_MB)
            }
        }"""),
])
# Morphe v2.13.0 : PatcherProcesses ne reçoit plus PreferencesManager, mais des
# lambdas injectées par ManagerModule. Brancher le boost sur le même modèle.
_pp_rel = "app/src/main/java/app/morphe/manager/patcher/runtime/PatcherProcesses.kt"
_pp_src = (root / _pp_rel).read_text(encoding="utf-8")
if "prefs.extendedBoostInstallRam.getBlocking()" in _pp_src and "private val prefs" not in _pp_src:
    patch(_pp_rel, [
        ("    private val enabledPatchFiles: suspend () -> List<String>\n) {",
         "    private val enabledPatchFiles: suspend () -> List<String>,\n"
         "    private val boostEnabled: () -> Boolean\n) {"),
        ("if (prefs.extendedBoostInstallRam.getBlocking()) {",
         "if (boostEnabled()) {"),
    ])
    patch("app/src/main/java/app/morphe/manager/di/ManagerModule.kt", [
        ("            enabledPatchFiles = { get<PatchBundleRepository>().awaitPatchFiles(enabledOnly = true).values.toList() }\n",
         "            enabledPatchFiles = { get<PatchBundleRepository>().awaitPatchFiles(enabledOnly = true).values.toList() },\n"
         "            boostEnabled = get<PreferencesManager>().extendedBoostInstallRam::getBlocking\n"),
    ])
patch("app/src/main/java/app/morphe/manager/di/HttpModule.kt", [
    ("import app.morphe.manager.data.platform.Filesystem",
     "import app.morphe.manager.data.platform.Filesystem\nimport app.morphe.manager.domain.manager.PreferencesManager"),
    ("    fun provideOkHttpClient(fs: Filesystem) = OkHttpClient.Builder()",
     "    fun provideOkHttpClient(fs: Filesystem, prefs: PreferencesManager) = OkHttpClient.Builder()"),
    ("        .cache(Cache(fs.httpCacheDir.also { it.mkdirs() }, 1024 * 1024 * 100))",
     "        // Extended 2.8.1 : cache HTTP un peu augmente avec le boost (defaut coche)\n"
     "        .cache(Cache(fs.httpCacheDir.also { it.mkdirs() }, 1024L * 1024 * if (prefs.extendedBoostInstallRam.getBlocking()) 150 else 100))"),
])
# Caches un peu augmentes + tampon installateur.
patch("app/src/main/java/app/morphe/manager/ui/screen/shared/FilePickerScreen.kt", [
    ("private val apkPackageInfoCache = LruCache<String, PackageInfo>(100)",
     "private val apkPackageInfoCache = LruCache<String, PackageInfo>(150)"),
    ("private val imageThumbnailCache = LruCache<String, ImageBitmap>(30)",
     "private val imageThumbnailCache = LruCache<String, ImageBitmap>(45)"),
    ("private val splitIconCache = LruCache<String, ImageBitmap>(50)",
     "private val splitIconCache = LruCache<String, ImageBitmap>(75)"),
    ("private val folderItemCountCache = LruCache<String, Int>(200)",
     "private val folderItemCountCache = LruCache<String, Int>(300)"),
])
patch("app/src/main/java/app/morphe/manager/domain/installer/DexMetadataFiles.kt", [
    ("        apk.inputStream().use { it.copyTo(out) }",
     "        // Extended 2.8.1 : tampon d'ecriture installateur 256 Ko au lieu de 8 Ko\n"
     "        apk.inputStream().use { it.copyTo(out, 256 * 1024) }"),
])
print("architecture par defaut + boost RAM/cache (Extended 2.8.1)")


EXTENDED_DOWNLOAD_DIALOG = r'''
/**
 * Extended 2.8.6 : téléchargement manuel dans une fenêtre séparée, en un seul écran.
 * Un seul encadré bleu réunit l’information et le petit tutoriel, et un seul
 * appui sur « Télécharger l’APK » ouvre directement la fenêtre WebView.
 *
 * La version recommandée est déjà sélectionnée, sans menu de choix. Si une
 * APK du même package et de la même version est déjà dans Téléchargements,
 * elle est réutilisée directement. Sinon, une fenêtre internet séparée, à
 * côté de l’application et en mode WebView (pas le navigateur du téléphone,
 * pas une page intégrée dans ce dialogue), ouvre la page de téléchargement
 * normale : l’utilisateur descend lui-même jusqu’au bouton « Télécharger »
 * et appuie dessus manuellement. Le fichier part alors dans Téléchargements
 * et il est repris automatiquement pour continuer le patch.
 */
@Composable
internal fun DialogHostScope.DownloadInstructionsDialog(
    appName: String,
    packageName: String?,
    downloadUrl: String?,
    requestedVersion: String?,
    usingMountInstall: Boolean,
    stockAppInstalled: Boolean,
    downloadColor: Color,
    apkFileType: ApkFileType?,
    onDismiss: () -> Unit,
    onOpenApkDownloadHelper: (() -> Unit)? = null,
    onTrustApkDownloadHelpers: (() -> Unit)? = null,
    onContinue: (handOff: (String) -> Boolean) -> Unit
) {
    val context = LocalContext.current
    val finder: DownloadedApkFinder = koinInject()
    var checking by remember { mutableStateOf(true) }
    var status by remember {
        mutableStateOf(
            "Version recommandée sélectionnée automatiquement" +
                (requestedVersion?.let { " : $it" } ?: "") + "."
        )
    }
    // Extended 2.8.5 : la fenêtre WebView séparée renvoie son résultat.
    // Téléchargement lancé = on continue le parcours ; fenêtre fermée ou
    // retour = on reste proprement sur cette étape de téléchargement, sans
    // fermer tout le parcours ni l’application.
    val downloadWindowLauncher = androidx.activity.compose.rememberLauncherForActivityResult(
        androidx.activity.result.contract.ActivityResultContracts.StartActivityForResult()
    ) { result ->
        if (result.resultCode == android.app.Activity.RESULT_OK) {
            onContinue { true }
        } else {
            status = "Fenêtre de téléchargement fermée : tu es revenu à l’étape " +
                "de téléchargement, rien n’est fermé. Appuie sur « Télécharger " +
                "l’APK » pour rouvrir la page quand tu veux."
        }
    }

    LaunchedEffect(downloadUrl) {
        // Réutilisation locale d’abord : aucun retéléchargement si la bonne
        // version est déjà sur le téléphone.
        val existing = packageName?.let { finder.find(it, 0L, requestedVersion) }
        if (existing != null) {
            status = "L’APK est déjà sur le téléphone (${existing.file.name}) : " +
                "elle est réutilisée directement, sans retéléchargement."
            delay(700)
            onContinue { true }
            return@LaunchedEffect
        }
        checking = false
        status = if (downloadUrl == null) {
            "Aucune page de téléchargement n’est connue pour cette application : " +
                "choisis le fichier toi-même."
        } else {
            "La version recommandée se télécharge sur la page du site. " +
                "Petit tutoriel : appuie sur « Télécharger l’APK », la page " +
                "s’ouvre dans une fenêtre internet à côté de l’application, " +
                "descends jusqu’au bouton « Télécharger » de la page, clique " +
                "là, attends la fin du téléchargement, puis reviens ici : le " +
                "fichier sera repris automatiquement pour continuer le patch."
        }
    }

    AppDialog(
        onDismissRequest = onDismiss,
        accentColor = rememberAppColor(packageName),
        title = "Télécharger la version recommandée",
        description = AnnotatedString(
            appName + (requestedVersion?.let { " · version recommandée $it" } ?: "")
        ),
        footer = {
            AppDialogActions(
                actions = listOfNotNull(
                    if (!checking && downloadUrl != null) {
                        DialogAction(
                            text = "Télécharger l’APK",
                            onClick = {
                                val intent = android.content.Intent(
                                    context, ExtendedDownloadActivity::class.java
                                ).apply {
                                    putExtra(
                                        ExtendedDownloadActivity.EXTRA_URL, downloadUrl
                                    )
                                    putExtra(
                                        ExtendedDownloadActivity.EXTRA_APP_NAME, appName
                                    )
                                    putExtra(
                                        ExtendedDownloadActivity.EXTRA_VERSION,
                                        requestedVersion.orEmpty()
                                    )
                                    putExtra(
                                        ExtendedDownloadActivity.EXTRA_EXTENSION,
                                        when {
                                            apkFileType?.isApkM == true -> "apkm"
                                            apkFileType?.isApkS == true -> "apks"
                                            else -> "apk"
                                        }
                                    )
                                }
                                downloadWindowLauncher.launch(intent)
                            },
                            icon = MaterialSymbols.Rounded.Download
                        )
                    } else null,
                    if (!checking) {
                        DialogAction(
                            text = "Choisir le fichier moi-même",
                            onClick = { onContinue { true } },
                            icon = MaterialSymbols.Rounded.Folder_open
                        )
                    } else null,
                    DialogAction(
                        text = stringResource(android.R.string.cancel),
                        onClick = onDismiss
                    )
                )
            )
        }
    ) {
        Column(verticalArrangement = Arrangement.spacedBy(Defaults.SpaceMedium)) {
            Notice(
                text = status,
                tone = SemanticTone.Primary,
                icon = MaterialSymbols.Rounded.Download
            )
            if (checking) {
                LinearProgressIndicator(modifier = Modifier.fillMaxWidth())
            }
            Text(
                text = "Android peut afficher un avertissement « source inconnue » " +
                    "à l’installation : c’est normal hors Play Store, et aucune " +
                    "confirmation n’est contournée.",
                style = MaterialTheme.typography.bodyMedium,
                color = dialogTextColor()
            )
            if (usingMountInstall && !stockAppInstalled) {
                Notice(
                    text = stringResource(R.string.root_install_apk_required),
                    tone = SemanticTone.Warning,
                    icon = MaterialSymbols.Rounded.Warning
                )
            }
        }
    }
}

'''

# Téléchargement manuel : fenêtre WebView séparée, à côté de l’application.
# Morphe v2.14.0 : le dialogue DownloadInstructions devient l’écran
# ApkDownloadScreen ; on y branche la fenêtre Extended et la réutilisation
# locale, en gardant le parcours amont (étapes, aides, copie du lien).
patch("app/src/main/java/app/morphe/manager/ui/screen/home/ApkDownloadScreen.kt", [
    ("import androidx.compose.ui.platform.LocalUriHandler",
     "import androidx.compose.ui.platform.LocalContext\nimport androidx.compose.ui.platform.LocalUriHandler"),
    ("import app.morphe.manager.domain.manager.ApkDownloadSource",
     "import app.morphe.manager.domain.apk.DownloadedApkFinder\nimport app.morphe.manager.domain.manager.ApkDownloadSource"),
    ("    val openLink = { setup.leaveForDownload { url -> runCatching { uriHandler.openUri(url) }.isSuccess } }\n",
     "    // Extended : réutilisation locale d’abord, puis fenêtre WebView séparée.\n"
     "    val context = LocalContext.current\n"
     "    val finder: DownloadedApkFinder = koinInject()\n"
     "    var localChecked by rememberSaveable { mutableStateOf(false) }\n"
     "    LaunchedEffect(request.downloadUrl) {\n"
     "        if (!localChecked && request.downloadUrl != null) {\n"
     "            localChecked = true\n"
     "            val existing = request.packageName?.let { finder.find(it, 0L, requestedVersion) }\n"
     "            if (existing != null) setup.leaveForDownload { true }\n"
     "        }\n"
     "    }\n"
     "    val downloadWindowLauncher = androidx.activity.compose.rememberLauncherForActivityResult(\n"
     "        androidx.activity.result.contract.ActivityResultContracts.StartActivityForResult()\n"
     "    ) { result ->\n"
     "        if (result.resultCode == android.app.Activity.RESULT_OK) {\n"
     "            setup.leaveForDownload { true }\n"
     "        }\n"
     "    }\n"
     "    val openLink = {\n"
     "        val url = request.downloadUrl\n"
     "        if (url != null) {\n"
     "            downloadWindowLauncher.launch(\n"
     "                android.content.Intent(context, ExtendedDownloadActivity::class.java).apply {\n"
     "                    putExtra(ExtendedDownloadActivity.EXTRA_URL, url)\n"
     "                    putExtra(ExtendedDownloadActivity.EXTRA_APP_NAME, request.appName)\n"
     "                    putExtra(ExtendedDownloadActivity.EXTRA_VERSION, requestedVersion.orEmpty())\n"
     "                }\n"
     "            )\n"
     "        }\n"
     "    }\n"),
    ("        title = stringResource(R.string.home_download_instructions_title),\n",
     "        title = \"Télécharger la version recommandée\",\n"),
    ("                        text = stringResource(\n                            R.string.home_download_instructions_continue_to,\n                            source.destinationLabel()\n                        ),\n",
     "                        text = \"Télécharger l’APK\",\n"),
])
print("téléchargement manuel en fenêtre séparée + réutilisation locale (Extended 2.8.4)")
