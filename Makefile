# Home base for 3D printing. `make help` lists targets.
PY := python3 -I
LAB := $(PY) tools/printlab.py

.PHONY: help pull push check snapshot log hooks slice

help:
	@echo "make pull       copy live PrusaSlicer presets into ender3v2/presets (shows diff)"
	@echo "make push       copy repo presets back into PrusaSlicer (quit PrusaSlicer first)"
	@echo "make check      lint presets + gcode, detect drift, require an audit entry"
	@echo "make snapshot   (optional, USB) dump printer EEPROM: M503, mesh, Z offset, E-steps. Skips if unplugged"
	@echo "make log T='title' [WHY=.. RESULT=.. LESSON=.. CHANGE=..]   append an audit entry"
	@echo "make slice MAT=silk|petg|tpu FOR=proof|final [FW=klipper] STL='a.stl b.stl'   G-code into sliced/, no PrusaSlicer window"
	@echo "make hooks      install the pre-commit hook that runs make check"

pull:
	$(LAB) pull --diff

push:
	$(LAB) push

check:
	$(LAB) check

snapshot:
	$(LAB) snapshot

log:
	@test -n "$(T)" || (echo "usage: make log T='what changed' [WHY=.. RESULT=.. LESSON=.. CHANGE=..]"; exit 1)
	$(LAB) log $(T) $(if $(WHY),--why "$(WHY)") $(if $(RESULT),--result "$(RESULT)") $(if $(LESSON),--lesson "$(LESSON)") $(if $(CHANGE),--change "$(CHANGE)")

hooks:
	git config core.hooksPath .githooks
	@echo "pre-commit hook installed (runs make check)"

slice:
	@test -n "$(MAT)" -a -n "$(FOR)" -a -n "$(STL)" || (echo "usage: make slice MAT=silk|petg|tpu FOR=proof|final STL='plate.stl ...'"; exit 1)
	$(PY) tools/slice.py --mat $(MAT) --for $(FOR) $(if $(FW),--fw $(FW)) $(STL)
