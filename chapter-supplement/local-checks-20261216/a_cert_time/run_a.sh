#!/usr/bin/env bash
# Item (a): does model_signing accept a signature whose leaf certificate has expired?
# Usage: bash run_a.sh WORK_DIRECTORY
# Run inside a Python environment that holds model-signing (for example 1.1.1).
set -u
here="$(cd "$(dirname "$0")" && pwd)"
work="${1:?give an empty work directory}"
mkdir -p "$work" && cd "$work" || exit 2

echo "== versions"
model_signing --version
python -c "import cryptography, OpenSSL; print('cryptography', cryptography.__version__); print('pyOpenSSL', OpenSSL.__version__)"
date -u +"test date (UTC): %Y-%m-%dT%H:%M:%SZ"

echo "== source lines that set the time of the chain check"
python - <<'PY'
import inspect
import model_signing._signing.sign_certificate as m
print(inspect.getsourcefile(m))
for number, line in enumerate(inspect.getsource(m).splitlines(), 1):
    if "set_time" in line or "not_valid_before" in line:
        print(number, line.strip())
PY

echo "== certificates"
python "$here/make_certs.py" certs

mkdir -p model
printf 'weights\n' > model/weights.bin
printf '{"name": "demo"}\n' > model/config.json

for label in expired current future before_ca other_ca; do
  echo "== case: $label"
  issuer=certs/ca.pem
  if [ "$label" = other_ca ]; then issuer=certs/other_ca.pem; fi
  model_signing sign certificate model \
    --private_key "certs/leaf_$label.key" \
    --signing_certificate "certs/leaf_$label.pem" \
    --certificate_chain "$issuer" \
    --signature "sig_$label.json" > "sign_$label.log" 2>&1
  echo "sign exit: $?"
  tail -n 1 "sign_$label.log"
  model_signing verify certificate model \
    --signature "sig_$label.json" \
    --certificate_chain certs/ca.pem > "verify_$label.log" 2>&1
  echo "verify exit: $?"
  tail -n 1 "verify_$label.log"
done
