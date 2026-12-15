export OPENBLAS_NUM_THREADS := 1
export OMP_NUM_THREADS := 1
export PYTHONDONTWRITEBYTECODE := 1
RUN = python3 testbench/st/runner.py
.PHONY: test-all test-data test-s test-t test-compare test-regression benchmark report progress full st-build
.NOTPARALLEL:
test-all: test-data test-compare report

st-build:
	cargo build --release --locked

test-data:
	$(RUN) data $(ARGS)

test-s: st-build
	$(RUN) S $(ARGS)

test-t: st-build
	$(RUN) T $(ARGS)

test-compare: st-build
	$(RUN) compare $(ARGS)

test-regression: st-build
	python3 testbench/st/regression.py

benchmark: st-build
	$(RUN) benchmark $(ARGS)

report:
	$(RUN) report $(REPORT_ARGS)

progress:
	$(RUN) progress $(REPORT_ARGS)

full:
	$(RUN) compare --suite full --dry-run
