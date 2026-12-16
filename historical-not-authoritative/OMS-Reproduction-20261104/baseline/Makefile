# Reproduce all verdicts and timings reported in the chapter.
PROVERIF ?= proverif
TAMARIN  ?= tamarin-prover
export LANG := C.UTF-8
export LC_ALL := C.UTF-8
REPS ?= 10
KMIN ?= 2
KMAX ?= 10

.PHONY: all verify check proverif tamarin bench scaling traces m6 clean
all: verify

verify: check

proverif:
	PROVERIF=$(PROVERIF) TAMARIN=$(TAMARIN) python3 scripts/bench.py --reps 1 --tool proverif

tamarin:
	PROVERIF=$(PROVERIF) TAMARIN=$(TAMARIN) python3 scripts/bench.py --reps 1 --tool tamarin

bench:
	PROVERIF=$(PROVERIF) TAMARIN=$(TAMARIN) python3 scripts/bench.py --reps $(REPS)

scaling:
	PROVERIF=$(PROVERIF) TAMARIN=$(TAMARIN) python3 scripts/bench.py --reps $(REPS) --scaling $(KMIN) $(KMAX)

check:    # regression check against results/expected.csv (used by CI)
	PROVERIF=$(PROVERIF) TAMARIN=$(TAMARIN) python3 scripts/check_expected.py

m6:       # concrete reproduction with the reference CLI (pip install model-signing==1.1.1)
	bash m6/run_m6.sh m6/work

traces:   # ProVerif attack graphs (requires graphviz); Tamarin: `make interactive`
	@for f in models/proverif/*.pv; do b=$$(basename $$f .pv); mkdir -p traces/$$b; \
	  $(PROVERIF) -graph traces/$$b $$f >/dev/null; done

interactive:
	$(TAMARIN) interactive models/tamarin

clean:
	rm -rf results/generated traces m6/work
