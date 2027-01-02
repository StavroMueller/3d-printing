# Home base for 3D printing. `make help` lists targets.
PY := python3 -I
LAB := $(PY) tools/printlab.py

.PHONY: help pull push cfg-pull cfg-push check snapshot log hooks slice upload first-layer temp-tower

help:
	@echo "make cfg-pull   copy the Pi's printer.cfg (with SAVE_CONFIG results) into ender3v2/klipper/"
	@echo "make cfg-push   upload ender3v2/klipper/printer.cfg to the Pi (RESTART=1 to reload Klipper)"
	@echo "make check      lint presets, gcode, printer.cfg; drift vs the Pi; require an audit entry (SLICER=1: also vs the PrusaSlicer app)"
	@echo "make snapshot   (optional) record live Klipper state: mesh, Z offset, PID, E-steps. Skips if Pi offline"
	@echo "make log T='title' [WHY=.. RESULT=.. LESSON=.. CHANGE=..]   append an audit entry"
	@echo "make slice MAT=silk|petg|petgcf|tpu|tpugreen FOR=proof|final STL='a.stl b.stl'   G-code into sliced/, no PrusaSlicer window"
	@echo "make upload G='sliced/a.gcode' [PRINT=1]   check and send G-code to the printer; PRINT=1 starts it"
	@echo "make first-layer MAT=silk|petg|petgcf|tpu|tpugreen [SIZE=70]   one-layer test square for setting Z offset live, into sliced/"
	@echo "make temp-tower MAT=silk TEMPS=230,225,220,215,210   two-pillar tower in temperature bands (stringing + wall bond)"
	@echo "make pull / make push   (optional) sync presets with the PrusaSlicer app, if it is ever used again"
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
	$(LAB) check $(if $(SLICER),--slicer)

snapshot:
	$(LAB) snapshot

log:
	@test -n "$(T)" || (echo "usage: make log T='what changed' [WHY=.. RESULT=.. LESSON=.. CHANGE=..]"; exit 1)
	$(LAB) log "$(T)" $(if $(WHY),--why "$(WHY)") $(if $(RESULT),--result "$(RESULT)") $(if $(LESSON),--lesson "$(LESSON)") $(if $(CHANGE),--change "$(CHANGE)")

hooks:
	git config core.hooksPath .githooks
	@echo "pre-commit hook installed (runs make check)"

slice:
	@test -n "$(MAT)" -a -n "$(FOR)" -a -n "$(STL)" || (echo "usage: make slice MAT=silk|petg|petgcf|tpu|tpugreen FOR=proof|final STL='plate.stl ...'"; exit 1)
	$(PY) tools/slice.py --mat $(MAT) --for $(FOR) $(STL)

upload:
	@test -n "$(G)" || (echo "usage: make upload G='sliced/plate.gcode' [PRINT=1]"; exit 1)
	$(LAB) upload $(G) $(if $(PRINT),--print)

first-layer:
	@test -n "$(MAT)" || (echo "usage: make first-layer MAT=silk|petg|petgcf|tpu|tpugreen [SIZE=70]"; exit 1)
	$(PY) tools/first_layer.py --mat $(MAT) $(if $(SIZE),--size $(SIZE))

temp-tower:
	@test -n "$(MAT)" -a -n "$(TEMPS)" || (echo "usage: make temp-tower MAT=silk|petg|petgcf|tpu|tpugreen TEMPS=230,225,220,215,210"; exit 1)
	$(PY) tools/temp_tower.py --mat $(MAT) --temps $(TEMPS)
