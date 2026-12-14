PYTHON ?= python3
JOBS ?= 4
export JOBS

.PHONY: all restore plan audio render mux preview check review
all: mux
restore:
	$(PYTHON) src/restore.py
plan:
	$(PYTHON) src/plan.py
	$(PYTHON) src/captions.py
audio: plan
	$(PYTHON) src/score.py
	$(PYTHON) src/soundtrack.py
render: plan
	$(PYTHON) src/render.py
mux: audio render
	sh src/mux.sh
preview: plan
	$(PYTHON) src/render.py frames 65 water 6710 8510 rise hearth
check:
	$(PYTHON) src/verify.py
review:
	sh src/review.sh
