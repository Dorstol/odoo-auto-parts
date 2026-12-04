DB ?= autoparts
TEST_DB ?= autoparts_test
DEMO_TEST_DB ?= autoparts_demo_test
COMPOSE := docker compose
# Bypass the image entrypoint so `odoo db ...` subcommands get DB connection flags in the right position.
ODOO := $(COMPOSE) run --rm --no-deps --entrypoint sh odoo -c
DB_FLAGS := --db_host "$$HOST" --db_user "$$USER" --db_password "$$PASSWORD"
# `odoo i18n` reads the connection only from a config file.
WITH_DB_CONF := cp /etc/odoo/odoo.conf /tmp/odoo.conf && printf "db_host = $$HOST\ndb_user = $$USER\ndb_password = $$PASSWORD\n" >> /tmp/odoo.conf
I18N_MODULES := autoparts_base autoparts_sale
VIDEO := video/odoo-auto-parts-demo.mp4
# Part of the video for the README GIF: catalog by vehicle, part-number search, printed quote.
GIF_START ?= 31
GIF_LENGTH ?= 35

.PHONY: up down logs init demo test lint pot reset shell video screenshots gif

up:
	$(COMPOSE) up -d

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f odoo

init:
	$(COMPOSE) up -d --wait db
	$(ODOO) 'odoo db -c /etc/odoo/odoo.conf $(DB_FLAGS) init $(DB) --language en_US --force'
	# Accounting goes first: the chart of accounts is loaded only once the registry is ready,
	# which is after the post-init hooks of modules installed in the same run.
	$(ODOO) 'odoo -c /etc/odoo/odoo.conf $(DB_FLAGS) -d $(DB) --load-language=es_ES -i account --stop-after-init'
	$(ODOO) 'odoo -c /etc/odoo/odoo.conf $(DB_FLAGS) -d $(DB) -i autoparts_demo --stop-after-init'

demo: init up

test:
	$(COMPOSE) up -d --wait db
	$(ODOO) 'odoo db -c /etc/odoo/odoo.conf $(DB_FLAGS) init $(TEST_DB) --force'
	$(ODOO) 'odoo -c /etc/odoo/odoo.conf $(DB_FLAGS) -d $(TEST_DB) --db-filter=$(TEST_DB) -i autoparts_base,autoparts_sale --test-tags /autoparts_base,/autoparts_sale --stop-after-init --log-level=test'
	# The demo gets its own database: its products share OEM numbers with the fixtures above.
	$(ODOO) 'odoo db -c /etc/odoo/odoo.conf $(DB_FLAGS) init $(DEMO_TEST_DB) --force'
	$(ODOO) 'odoo -c /etc/odoo/odoo.conf $(DB_FLAGS) -d $(DEMO_TEST_DB) --load-language=es_ES -i account --stop-after-init'
	$(ODOO) 'odoo -c /etc/odoo/odoo.conf $(DB_FLAGS) -d $(DEMO_TEST_DB) --db-filter=$(DEMO_TEST_DB) -i autoparts_demo --test-tags /autoparts_demo --stop-after-init --log-level=test'

lint:
	uvx ruff check .
	uvx ruff format --check .
	scripts/check_clean.sh

# Regenerates i18n/<module>.pot from the test database: run `make test` first.
pot:
	$(ODOO) '$(WITH_DB_CONF) && odoo i18n export -c /tmp/odoo.conf -d $(TEST_DB) $(I18N_MODULES)'

# Drive the UI and change data: run on a fresh database (make init && make up), screenshots before video.
screenshots:
	uv run --no-project video/screenshots.py

video:
	uv run --no-project video/record_demo.py

gif:
	ffmpeg -y -loglevel error -ss $(GIF_START) -t $(GIF_LENGTH) -i $(VIDEO) \
		-vf "fps=12,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=5" \
		docs/images/demo.gif

reset: down
	$(COMPOSE) down -v

shell:
	$(COMPOSE) run --rm --entrypoint sh odoo -c 'odoo shell -c /etc/odoo/odoo.conf $(DB_FLAGS) -d $(DB)'
