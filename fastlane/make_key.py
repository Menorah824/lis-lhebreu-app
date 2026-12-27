import json, os, base64
k = os.environ["APP_STORE_CONNECT_PRIVATE_KEY"].strip().strip('"').strip("'")
if "\\n" in k:
    k = k.replace("\\n", "\n")
if "BEGIN" not in k:
    try:
        d = base64.b64decode(k).decode()
        if "BEGIN" in d:
            k = d
        else:
            raise ValueError
    except Exception:
        body = "".join(k.split())
        k = "-----BEGIN PRIVATE KEY-----\n" + "\n".join(body[i:i+64] for i in range(0, len(body), 64)) + "\n-----END PRIVATE KEY-----"
# remettre les retours à la ligne si la clé est sur une seule ligne
if "\n" not in k.strip():
    import re
    m = re.match(r"(-----BEGIN [A-Z ]+-----)(.*)(-----END [A-Z ]+-----)", k.strip())
    if m:
        body = "".join(m.group(2).split())
        k = m.group(1) + "\n" + "\n".join(body[i:i+64] for i in range(0, len(body), 64)) + "\n" + m.group(3)
k = k.strip() + "\n"
print("lignes de la clé :", len(k.splitlines()), "| début :", k.splitlines()[0])
json.dump({"key_id": os.environ["APP_STORE_CONNECT_KEY_IDENTIFIER"],
           "issuer_id": os.environ["APP_STORE_CONNECT_ISSUER_ID"],
           "key": k, "in_house": False}, open("fastlane/asc_key.json", "w"))
print("clé prête")
