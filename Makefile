PYTHON ?= python
.PHONY: features
features:
	$(PYTHON) -m scripts.credit_features
