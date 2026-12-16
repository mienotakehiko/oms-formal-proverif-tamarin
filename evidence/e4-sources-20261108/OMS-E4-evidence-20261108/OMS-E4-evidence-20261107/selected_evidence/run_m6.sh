#!/usr/bin/env bash
# M6: reproduce the symbolic findings with the reference OMS CLI (model_signing).
# Offline: uses key / certificate modes only (no Sigstore network access needed).
# Usage:  bash m6/run_m6.sh [workdir]      -> prints a verdict table, writes m6/m6_results.csv
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
W="${1:-$(mktemp -d)}"
if [ -d "$W" ] && [ -n "$(ls -A "$W")" ]; then
  echo "Workspace must be new or empty: $W" >&2; exit 2
fi
mkdir -p "$W"; cd "$W"
OUT="$HERE/m6_results.csv"
command -v model_signing >/dev/null || { echo "pip install model-signing==1.1.1"; exit 2; }
echo "id,experiment,expected,observed" > "$OUT"
rec() { # id, name, expected, command...
  local id="$1" name="$2" exp="$3"; shift 3
  local rc=0
  if "$@" >log_$id.txt 2>&1; then obs=accept; else rc=$?; obs=reject; fi
  if grep -Eq 'ModuleNotFoundError|ImportError|No such command|No such option|Traceback' "log_$id.txt"; then
    echo "Infrastructure or invocation failure in $id (exit $rc); inspect log_$id.txt" >&2
    exit 2
  fi
  printf '%-4s %-62s expected=%-7s observed=%s\n' "$id" "$name" "$exp" "$obs"
  echo "$id,\"$name\",$exp,$obs" >> "$OUT"
  if [ "$obs" != "$exp" ]; then
    echo "Unexpected result in $id; inspect log_$id.txt" >&2; exit 1
  fi
  if [ "$obs" = reject ] && ! grep -q 'Verification failed' "log_$id.txt"; then
    echo "Non-verification failure in $id; inspect log_$id.txt" >&2; exit 2
  fi
}
V() { model_signing verify key "$1" --signature "$2" --public_key pub.pem "${@:3}"; }

# --- setup: publisher key and a 3-file model v1 -----------------------------
openssl ecparam -name prime256v1 -genkey -noout -out key.pem
openssl ec -in key.pem -pubout -out pub.pem 2>/dev/null
rm -rf model && mkdir model
echo '{"version":1}' > model/config.json
head -c 4096 /dev/urandom > model/model.safetensors
echo '{"tok":1}' > model/tokenizer.json
model_signing sign key model --private_key key.pem --signature v1.sig >/dev/null
cp -r model model_v1

# --- E1 (P1): unsigned-file injection ---------------------------------------
rec E1a "baseline: untouched v1 model" accept V model v1.sig
echo '# Harmless unlisted-file marker; never executed.' > model/custom_loader.py
rec E1b "injected unlisted file, default verifier" reject V model v1.sig
rec E1c "injected unlisted file, --ignore_unsigned_files" accept V model v1.sig --ignore_unsigned_files
rm model/custom_loader.py
echo tampered >> model/tokenizer.json
rec E1d "modified listed file, --ignore_unsigned_files" reject V model v1.sig --ignore_unsigned_files
rm -rf model && cp -r model_v1 model

# --- E2 (P1): signed ignore_paths -------------------------------------------
mkdir -p mp && cp -r model_v1/* mp/ && mkdir mp/extras
model_signing sign key mp --private_key key.pem --signature ip.sig --ignore-paths mp/extras >/dev/null
echo '# Harmless excluded-file marker; never executed.' > mp/extras/custom_code.py
rec E2a "file placed under signed ignore_paths, default verifier" accept V mp ip.sig

# --- E3 (P3): rollback / replay of a superseded signed model ----------------
echo '{"version":2,"fix":"security"}' > model/config.json
model_signing sign key model --private_key key.pem --signature v2.sig >/dev/null
rec E3a "current v2 model + v2 signature" accept V model v2.sig
rm -rf model && cp -r model_v1 model
rec E3b "rollback: superseded v1 model + v1 signature after v2" accept V model v1.sig
rec E3c "mix: v1 files + v2 signature" reject V model v2.sig

# --- E4 (P2): identity binding in certificate mode --------------------------
cat > ext.cnf <<'X'
[v3_ca]
basicConstraints=critical,CA:TRUE
keyUsage=critical,keyCertSign,cRLSign
subjectKeyIdentifier=hash
[leaf]
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=codeSigning
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid
[leaf_alice]
subjectAltName=URI:spiffe://org.example/alice
[leaf_mallory]
subjectAltName=URI:spiffe://org.example/mallory
X
openssl ecparam -name prime256v1 -genkey -noout -out ca.key
openssl req -x509 -new -key ca.key -subj "/CN=OrgRootCA" -days 30 -out ca.crt \
  -extensions v3_ca -config <(cat /etc/ssl/openssl.cnf ext.cnf) 2>/dev/null
for n in alice mallory; do
  openssl ecparam -name prime256v1 -genkey -noout -out $n.key
  openssl req -new -key $n.key -subj "/CN=$n@example.org" -out $n.csr
  openssl x509 -req -in $n.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 10 \
    -out $n.crt -extfile <(sed -n '/^\[leaf\]/,/^\[leaf_/p' ext.cnf | sed '$d'; sed -n "/^\[leaf_$n\]/,/^\[/p" ext.cnf | grep -v '^\[') \
    -extensions leaf 2>/dev/null
done
rm -rf mm && cp -r model_v1 mm && echo '{"tok":"altered"}' > mm/tokenizer.json
model_signing sign certificate mm --private_key mallory.key --signing_certificate mallory.crt \
  --certificate_chain ca.crt --signature mal.sig >/dev/null
rec E4a "model re-signed by mallory (same CA), alice expected" accept \
  model_signing verify certificate mm --signature mal.sig --certificate_chain ca.crt
rec E4b "wrong key: v1 signature checked with another public key" reject \
  bash -c 'openssl ecparam -name prime256v1 -genkey -noout -out k2.pem && openssl ec -in k2.pem -pubout -out p2.pem 2>/dev/null && model_signing verify key model_v1 --signature v1.sig --public_key p2.pem'

# --- E4c/E4d (P2 fix): identity pinning via --san-uri ------------------------
# Not in model_signing 1.1.1; added upstream in sigstore/model-transparency PR #649
# (merged 2026-07-26, commit 1cb0e75f).  Set MS_MAIN to a model_signing binary
# built from that commit to run these two experiments; otherwise they are skipped.
if [ -n "${MS_MAIN:-}" ]; then
  rec E4c "pinned --san-uri alice: mallory re-signed model" reject \
    "$MS_MAIN" verify certificate mm --signature mal.sig --certificate-chain ca.crt \
      --san-uri spiffe://org.example/alice
  model_signing sign certificate model_v1 --private_key alice.key --signing_certificate alice.crt \
    --certificate_chain ca.crt --signature alice.sig >/dev/null
  rec E4d "pinned --san-uri alice: genuine alice-signed model" accept \
    "$MS_MAIN" verify certificate model_v1 --signature alice.sig --certificate-chain ca.crt \
      --san-uri spiffe://org.example/alice
else
  echo "E4c/E4d skipped (set MS_MAIN=/path/to/model_signing built from commit 1cb0e75f)"
fi

# --- E5 (P4): key/certificate bundles carry no transparency-log entry -------
python3 - v1.sig mal.sig <<'PY' | tee -a "$OUT"
import json,sys
for f in sys.argv[1:]:
    n=len(json.load(open(f))["verificationMaterial"].get("tlogEntries",[]))
    print(f"E5,\"tlogEntries in {f}\",0,{n}")
    if n != 0:
        raise SystemExit(f"Unexpected log-entry count in {f}: {n}")
PY
echo "workdir: $W   results: $OUT"
