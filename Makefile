FAMILY ?= ..

.PHONY: install uninstall test test-family test-callers publish-site
install:
	@./install.sh

uninstall:
	@./install.sh uninstall

# Offline suite with simulated providers. The handoff test uses the Shogun clone next to this one.
test:
	@python3 -m unittest discover -s tests -v

# The same suite with the Shogun clone from FAMILY.
test-family:
	@NITEN_TEST_SHOGUN="$(abspath $(FAMILY))/shogun/.claude/skills/shogun/shogun.py" \
	python3 -m unittest discover -s tests -v

# Test both callers with this checkout as Niten: Kagami's family suite, then Kurama's suite.
test-callers:
	@set -eu; family=$$(mktemp -d); trap 'rm -rf "$$family"' EXIT; \
	for name in shinobi shogun kagami kurama; do ln -s "$(abspath $(FAMILY))/$$name" "$$family/$$name"; done; \
	ln -s "$(CURDIR)" "$$family/niten"; \
	test "$$(cd "$$family/niten" && pwd -P)" = "$$(pwd -P)"; \
	(cd "$$family/kagami" && KAGAMI_TEST_SHOGUN="$$family/shogun/.claude/skills/shogun/shogun.py" \
	  KAGAMI_TEST_NITEN="$$family/niten/skills/niten/scripts/niten.py" python3 -m unittest discover -s tests -v); \
	(cd "$$family/kurama" && TEST_FAMILY="$$family" python3 -m unittest discover -s tests -v)

# Publish just the committed static files; concurrent updates fail a normal fast-forward push.
publish-site:
	@set -eu; \
	git fetch --quiet origin refs/heads/gh-pages; \
	parent=$$(git rev-parse FETCH_HEAD); \
	tree=$$(git rev-parse HEAD:site); \
	if test "$$tree" = "$$(git rev-parse "$$parent^{tree}")"; then echo "Site is already published."; exit 0; fi; \
	commit=$$(git commit-tree "$$tree" -p "$$parent" -m "Publish field guide from $$(git rev-parse --short HEAD)"); \
	git push origin "$$commit:refs/heads/gh-pages"
