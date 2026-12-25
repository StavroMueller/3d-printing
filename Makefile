# Home base for 3D printing. `make help` lists targets.
PY := python3 -I
LAB := $(PY) tools/printlab.py

.PHONY: help pull push cfg-pull cfg-push check snapshot log hooks

help:
	@echo "make pull       copy live PrusaSlicer presets into ender3v2/presets (shows diff)"
	@echo "make push       copy repo presets back into PrusaSlicer (quit PrusaSlicer first)"
	@echo "make cfg-pull   copy the Pi's printer.cfg (with SAVE_CONFIG results) into ender3v2/klipper/"
	@echo "make cfg-push   upload ender3v2/klipper/printer.cfg to the Pi (RESTART=1 to reload Klipper)"
	@echo "make check      lint presets, gcode, printer.cfg; detect drift (slicer + Pi); require an audit entry"
	@echo "make snapshot   (optional) record live Klipper state: mesh, Z offset, PID, E-steps. Skips if Pi offline"
	@echo "make log T='title' [WHY=.. RESULT=.. LESSON=.. CHANGE=..]   append an audit entry"
	@echo "make hooks      install the pre-commit hook that runs make check"

pull:
	$(LAB) pull --diff

push:
	$(LAB) push

cfg-pull:
	$(LAB) cfg-pull

cfg-push:
	$(LAB) cfg-push $(if $(RESTART),--restart)

check:
	$(LAB) check

snapshot:
	$(LAB) snapshot

log:
	@test -n "$(T)" || (echo "usage: make log T='what changed' [WHY=.. RESULT=.. LESSON=.. CHANGE=..]"; exit 1)
	$(LAB) log "$(T)" $(if $(WHY),--why "$(WHY)") $(if $(RESULT),--result "$(RESULT)") $(if $(LESSON),--lesson "$(LESSON)") $(if $(CHANGE),--change "$(CHANGE)")

hooks:
	git config core.hooksPath .githooks
	@echo "pre-commit hook installed (runs make check)"
