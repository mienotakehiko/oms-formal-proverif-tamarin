#!/usr/bin/env bash
# Item (b): is a directory that cannot be listed skipped during hashing, so that
# a file under it escapes the signed manifest while verification still succeeds?
# This reproduces the coverage gap fixed upstream in PR 652 (changelog entry for
# model-signing). The planted file is a neutral placeholder; the point is only
# that a file present in the model directory is never hashed yet verify passes.
#
# Usage: bash run_b.sh WORK_DIRECTORY
# Must run as a non-root user, because the root account bypasses the directory
# read-permission check and would not reproduce the gap.
set -u
work="${1:?give an empty work directory}"
mkdir -p "$work" && cd "$work" || exit 2

echo "== identity (must not be root)"
id

echo "== versions"
model_signing --version

echo "== build a model that carries a directory which cannot be listed"
rm -rf model
mkdir -p model/normal model/unlisted_dir
printf 'weights\n' > model/weights.bin
printf 'ordinary file\n' > model/normal/a.txt
printf 'this file is never hashed\n' > model/unlisted_dir/unhashed_file.txt
# mode 0111 grants search and execute but not read, so the directory cannot be listed.
chmod 0111 model/unlisted_dir
echo "permissions:"; ls -ld model/unlisted_dir

echo "== sign with a key"
python - <<'PY'
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
k = ec.generate_private_key(ec.SECP256R1())
open("signer.key","wb").write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
open("signer.pub","wb").write(k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
PY
model_signing sign key model --private_key signer.key --signature model.sig
echo "sign exit: $?"

echo "== files named in the signed manifest"
python - <<'PY'
import base64, json
# The signature file is a Sigstore bundle. Its DSSE payload is an in-toto
# statement: "subject" names the model directory, and "predicate"."resources"
# lists every file that was hashed.
d = json.load(open("model.sig"))
statement = json.loads(base64.b64decode(d["dsseEnvelope"]["payload"]))
print("model name (subject):", [s["name"] for s in statement["subject"]])
names = sorted(r["name"] for r in statement["predicate"]["resources"])
print("hashed files (resources):", names)
target = "unlisted_dir/unhashed_file.txt"
print(target, "is in the manifest" if target in names else "is NOT in the manifest")
PY

echo "== verify (the directory still cannot be listed)"
model_signing verify key model --signature model.sig --public_key signer.pub
echo "verify exit: $?"

echo "== control: make the directory readable and verify again"
# The default verifier rejects a file that the manifest does not list, once it
# can see that file. This control also lets you delete the work directory.
chmod 0755 model/unlisted_dir
model_signing verify key model --signature model.sig --public_key signer.pub
echo "verify exit: $?"
