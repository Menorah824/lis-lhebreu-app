# Envoie la fiche App Store (textes, catégories, captures) par l'API App Store Connect.
# Utilise la clé de l'intégration Codemagic (variables APP_STORE_CONNECT_*).
import base64, glob, hashlib, json, os, re, sys, time

import jwt
import requests

BUNDLE = "fr.menorah.lislhebreu"
LOCALE = "fr-FR"
META = "fastlane/metadata"
SHOTS = "fastlane/screenshots/" + LOCALE
API = "https://api.appstoreconnect.apple.com"


def resolve(v, depth=0):
    """Codemagic peut donner la valeur sous la forme @env:NOM ou @file:chemin."""
    v = (v or "").strip()
    if depth < 3 and v.startswith("@env:"):
        return resolve(os.environ.get(v[5:], ""), depth + 1)
    if depth < 3 and v.startswith("@file:"):
        return resolve(open(os.path.expanduser(v[6:]), encoding="utf-8").read(), depth + 1)
    return v


def clean_key(k):
    k = resolve(k)
    k = k.strip().strip('"').strip("'")
    if "\\n" in k:
        k = k.replace("\\n", "\n")
    if "BEGIN" not in k:
        try:
            d = base64.b64decode(k).decode()
            if "BEGIN" in d:
                k = d
        except Exception:
            pass
    m = re.match(r"(-----BEGIN [A-Z ]+-----)(.*?)(-----END [A-Z ]+-----)", k.strip(), re.S)
    if m:
        body = "".join(m.group(2).split())
        k = m.group(1) + "\n" + "\n".join(body[i:i + 64] for i in range(0, len(body), 64)) + "\n" + m.group(3) + "\n"
    return k


RAW = os.environ["APP_STORE_CONNECT_PRIVATE_KEY"].strip()
print("Clé fournie sous forme :", "@env" if RAW.startswith("@env:") else "@file" if RAW.startswith("@file:") else "texte", "| commence par BEGIN :", "BEGIN" in resolve(RAW)[:40])
KEY = clean_key(RAW)
KID = resolve(os.environ["APP_STORE_CONNECT_KEY_IDENTIFIER"])
ISS = resolve(os.environ["APP_STORE_CONNECT_ISSUER_ID"])


def token():
    now = int(time.time())
    return jwt.encode({"iss": ISS, "iat": now, "exp": now + 1100, "aud": "appstoreconnect-v1"},
                      KEY, algorithm="ES256", headers={"kid": KID, "typ": "JWT"})


def call(method, path, body=None, ok=(200, 201, 204)):
    r = requests.request(method, API + path, json=body,
                         headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    if r.status_code not in ok:
        print("ERREUR", method, path, r.status_code, r.text[:1500])
        r.raise_for_status()
    return r.json() if r.text else {}


def txt(name):
    p = os.path.join(META, LOCALE, name + ".txt")
    return open(p, encoding="utf-8").read().strip() if os.path.exists(p) else None


app = call("GET", f"/v1/apps?filter[bundleId]={BUNDLE}")["data"][0]
app_id = app["id"]
print("Appli :", app["attributes"]["name"], app_id)

# --- version en préparation ---
vers = call("GET", f"/v1/apps/{app_id}/appStoreVersions?filter[platform]=IOS&limit=10")["data"]
ver = next(v for v in vers if v["attributes"]["appStoreState"] in
           ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED"))
ver_id = ver["id"]
print("Version :", ver["attributes"]["versionString"], ver["attributes"]["appStoreState"])
cp = open(os.path.join(META, "copyright.txt"), encoding="utf-8").read().strip()
call("PATCH", f"/v1/appStoreVersions/{ver_id}",
     {"data": {"type": "appStoreVersions", "id": ver_id, "attributes": {"copyright": cp}}})

# --- textes de la version ---
locs = call("GET", f"/v1/appStoreVersions/{ver_id}/appStoreVersionLocalizations")["data"]
loc = next((l for l in locs if l["attributes"]["locale"] == LOCALE), None)
attrs = {"description": txt("description"), "keywords": txt("keywords"),
         "promotionalText": txt("promotional_text"), "supportUrl": txt("support_url")}
attrs = {k: v for k, v in attrs.items() if v}
if loc:
    call("PATCH", f"/v1/appStoreVersionLocalizations/{loc['id']}",
         {"data": {"type": "appStoreVersionLocalizations", "id": loc["id"], "attributes": attrs}})
    loc_id = loc["id"]
else:
    loc_id = call("POST", "/v1/appStoreVersionLocalizations",
                  {"data": {"type": "appStoreVersionLocalizations", "attributes": dict(attrs, locale=LOCALE),
                            "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": ver_id}}}}})["data"]["id"]
print("Textes de la version : OK")

# --- nom, sous-titre, confidentialité, catégories ---
infos = call("GET", f"/v1/apps/{app_id}/appInfos")["data"]
info = next((i for i in infos if i["attributes"].get("appStoreState") != "READY_FOR_SALE"), infos[0])
info_id = info["id"]
ilocs = call("GET", f"/v1/appInfos/{info_id}/appInfoLocalizations")["data"]
iloc = next(l for l in ilocs if l["attributes"]["locale"] == LOCALE)
call("PATCH", f"/v1/appInfoLocalizations/{iloc['id']}",
     {"data": {"type": "appInfoLocalizations", "id": iloc["id"],
               "attributes": {"name": txt("name"), "subtitle": txt("subtitle"),
                              "privacyPolicyUrl": txt("privacy_url")}}})
print("Nom, sous-titre et confidentialité : OK")
try:
    call("PATCH", f"/v1/appInfos/{info_id}",
         {"data": {"type": "appInfos", "id": info_id, "relationships": {
             "primaryCategory": {"data": {"type": "appCategories", "id": "EDUCATION"}},
             "secondaryCategory": {"data": {"type": "appCategories", "id": "GAMES"}},
             "secondarySubcategoryOne": {"data": {"type": "appCategories", "id": "GAMES_EDUCATIONAL"}}}}})
    print("Catégories : OK")
except Exception as e:
    print("Catégories : à faire à la main", e)

# --- captures d'écran ---
files = sorted(glob.glob(SHOTS + "/*.jpg") + glob.glob(SHOTS + "/*.png"))
sets = call("GET", f"/v1/appStoreVersionLocalizations/{loc_id}/appScreenshotSets")["data"]
DISPLAY = "APP_IPHONE_67"
sset = next((s for s in sets if s["attributes"]["screenshotDisplayType"] == DISPLAY), None)
if sset:
    old = call("GET", f"/v1/appScreenshotSets/{sset['id']}/appScreenshots")["data"]
    for o in old:
        call("DELETE", f"/v1/appScreenshots/{o['id']}")
    set_id = sset["id"]
else:
    set_id = call("POST", "/v1/appScreenshotSets",
                  {"data": {"type": "appScreenshotSets", "attributes": {"screenshotDisplayType": DISPLAY},
                            "relationships": {"appStoreVersionLocalization": {"data": {
                                "type": "appStoreVersionLocalizations", "id": loc_id}}}}})["data"]["id"]
for f in files:
    data = open(f, "rb").read()
    res = call("POST", "/v1/appScreenshots",
               {"data": {"type": "appScreenshots",
                         "attributes": {"fileName": os.path.basename(f), "fileSize": len(data)},
                         "relationships": {"appScreenshotSet": {"data": {"type": "appScreenshotSets", "id": set_id}}}}})["data"]
    for op in res["attributes"]["uploadOperations"]:
        hdr = {h["name"]: h["value"] for h in op.get("requestHeaders", [])}
        part = data[op["offset"]:op["offset"] + op["length"]]
        r = requests.request(op["method"], op["url"], data=part, headers=hdr)
        if r.status_code >= 300:
            print("Envoi refusé", r.status_code, r.text[:300]); sys.exit(1)
    call("PATCH", f"/v1/appScreenshots/{res['id']}",
         {"data": {"type": "appScreenshots", "id": res["id"],
                   "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(data).hexdigest()}}})
    print("Capture envoyée :", os.path.basename(f))
print("Fiche App Store : terminé")
