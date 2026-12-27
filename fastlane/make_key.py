import json, os
json.dump({"key_id": os.environ["APP_STORE_CONNECT_KEY_IDENTIFIER"],
           "issuer_id": os.environ["APP_STORE_CONNECT_ISSUER_ID"],
           "key": os.environ["APP_STORE_CONNECT_PRIVATE_KEY"],
           "in_house": False}, open("fastlane/asc_key.json", "w"))
print("clé prête")
