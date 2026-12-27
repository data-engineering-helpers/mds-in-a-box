#
# File: https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/examples/001-scd2-w-delta/Makefile
#

#SHELL := /bin/bash

# Python - Only the minor version has to be specified
PYTHON_VERSION := 3.12
# Scala - Only the minor version has to be specified
SCALA_VERSION := 2.13
# Apache Spark - https://spark.apache.org/downloads.html
SPARK_VERSION := 4.3.0
$(eval SPARK_MINOR_VERSION=$(shell echo $(SPARK_VERSION)|cut -d'.' -f1,2))
# Spark Connect (SC)
SC_DOM := org.apache.spark
SC_JAR := $(strip spark-connect_$(SCALA_VERSION):$(SPARK_VERSION))
SC_URL = sc://localhost:15002
# Delta Lake (DL) - https://github.com/delta-io/delta/releases
DL_VERSION := 4.5.0
DL_JAR := $(strip delta-spark_$(SPARK_MINOR_VERSION)_$(SCALA_VERSION):$(DL_VERSION))
DL_SC_SVR_JAR := $(strip delta-connect-server_$(SPARK_MINOR_VERSION)_$(SCALA_VERSION):$(DL_VERSION))
DL_SC_CLT_JAR := $(strip delta-connect-client_$(SPARK_MINOR_VERSION)_$(SCALA_VERSION):$(DL_VERSION))
DL_SQL_DOM := org.apache.spark.sql.delta.catalog
# ProtoBuf (PB)
## All versions: https://mvnrepository.com/artifact/com.google.protobuf/protobuf-java
## PB with Delta Connect: https://docs.delta.io/delta-spark-connect/
## Check the POM file of the delta-spark-common JAR, eg
## https://repo1.maven.org/maven2/io/delta/delta-connect-common_4.3_2.13/4.5.0/delta-connect-common_4.3_2.13-4.5.0.pom
## https://repo1.maven.org/maven2/com/google/protobuf/protobuf-java/
PB_DOM := com.google.protobuf
PB_VERSION := 3.25.5
PB_JAR := $(strip protobuf-java:$(PB_VERSION))
# Unity Catalog (UC)
## UC releases: https://github.com/unitycatalog/unitycatalog/releases
## Note: UC >=0.6 publishes Spark-minor-versioned artifacts: unitycatalog-spark_<sparkMinor>_<scala>
UC_VERSION := 0.8.0
UC_DOM := io.unitycatalog
UC_JAR := unitycatalog-spark_$(SPARK_MINOR_VERSION)_$(SCALA_VERSION):$(UC_VERSION)
ifeq ($(origin UC_DIR), undefined)
UC_DIR := $(shell if command -v brew >/dev/null 2>&1; then \
	prefix=$$(brew --prefix unitycatalog 2>/dev/null); \
	if [ -n "$$prefix" ] && [ -x "$$prefix/bin/uc" ]; then printf '%s' "$$prefix"; exit; fi; \
	fi; printf '%s' "$(HOME)/dev/infra/unitycatalog")
endif
UC_URL ?= http://localhost:8081
export UC_URL
# Dataset (dst) setup (stp) directory
DSTSTP_DIR := ../000-data-setup
# Customer (cst) dataset (dst)
CSTDST_DIR := dim_customer

UV ?= uv
SPARK_SBIN := $(shell $(UV) run python -c "import pyspark, os; print(os.path.join(os.path.dirname(pyspark.__file__), 'sbin'))" 2>/dev/null)

# Reporting
info: ## Information
	@echo "Python (minor) version: $(PYTHON_VERSION)"
	@echo "Scala (minor) version: $(SCALA_VERSION)"
	@echo "Spark version: $(SPARK_VERSION) => Minor version: $(SPARK_MINOR_VERSION) - See also: https://spark.apache.org/downloads.html"
	@echo "Spark Connect (SC) - Maven domain: $(SC_DOM); JAR: $(SC_JAR); SPARK_REMOTE: $(SC_URL)"
	@echo "Delta Lake - Version: $(DL_VERSION); common JAR: $(DL_JAR); server JAR: $(DL_SC_SVR_JAR); client JAR: $(DL_SC_CLT_JAR); Maven domain: $(DL_SQL_DOM) - See also https://github.com/delta-io/delta/releases/tag/v$(DL_VERSION)"
	@echo "Protocol Buffers (PB) - Version: $(PB_VERSION); JAR: $(PB_JAR); Maven domain: $(PB_DOM) - See also https://docs.delta.io/delta-spark-connect/ and https://mvnrepository.com/artifact/com.google.protobuf/protobuf-java"
	@echo "Unity Catalog (UC) - Version: $(UC_VERSION); $(UC_DOM); Maven JAR: $(UC_JAR); local directory: $(UC_DIR)"
	@echo "Unity Catalog URL: $(UC_URL)"
	@echo "Dataset (dst) setup (stp) directory: $(DSTSTP_DIR)"
	@echo "Customer (cst) dataset (dst): $(CSTDST_DIR)"

# Cleaners
clean-database: ## Clean database
	rm -rf derby.log metastore_db spark-warehouse $(CSTDST_DIR)

clean-logs: ## Clean log files
	rm -rf logs

clean-python: ## Clean Python-related objects
	find . -type f -name '*.py[co]' -delete
	find . -type d -name __pycache__ -delete
	rm -f requirements.txt

clean-package: ## Clean the project package.
	rm -rf dist/

clean-install: ## Clean the project installation.
	rm -rf .venv/

clean-datasets: ## Clean generated datasets
	@$(MAKE) -C $(DSTSTP_DIR) clean-datasets

cleaners: clean-database clean-logs clean-python clean-package clean-install clean-datasets ## Clean everything

clean-uc-table: ## Clean the table in Unity Catalog (UC)
	@$(eval TBL_NAME=$(shell "$(UC_DIR)/bin/uc" table list --server "$(UC_URL)" --catalog unityxt --schema bronze --output json | jq -r '.[]|select(.name|contains("dim_customer"))|.name'))
	@if [ "$(TBL_NAME)" = "dim_customer" ]; then \
		"$(UC_DIR)/bin/uc" table delete --server "$(UC_URL)" --full_name unityxt.bronze.dim_customer ; \
	else \
		echo "Table dim_customer has not been created on UC in unityxt.bronze yet"; \
		echo "No need to delete it" ; \
	fi

clean-uc-schema: ## Clean the schema in Unity Catalog (UC)
	@"$(UC_DIR)/bin/uc" schema delete --server "$(UC_URL)" --full_name unityxt.bronze --force true

clean-uc-catalog: ## Clean the catalog in Unity Catalog (UC)
	@"$(UC_DIR)/bin/uc" catalog delete --server "$(UC_URL)" --name unityxt --force true

clean-uc-all: clean-uc-catalog ## Clean all about the unityxt catalog

clean-sc-table: ## Clean the Spark Connect (SC) table if needed
	@rm -rf spark-warehouse/bronze.db/dim_customer

# Setup of versions in the source code

set-versions-in-topdir: ## Setup the versions in the top directory of the source code
	@sed -i.bak 's/^k_spark_version = .*/k_spark_version = "$(SPARK_MINOR_VERSION)"/' src/001_scd2_w_delta/*.py && rm src/001_scd2_w_delta/*.py.bak
	@sed -i.bak 's/^k_scala_version = .*/k_scala_version = "$(SCALA_VERSION)"/' src/001_scd2_w_delta/*.py && rm src/001_scd2_w_delta/*.py.bak
	@sed -i.bak 's/^k_dl_version = .*/k_dl_version = "$(DL_VERSION)"/' src/001_scd2_w_delta/*.py && rm src/001_scd2_w_delta/*.py.bak

set-versions-in-jobdir: ## Setup the versions in the job directory of the source code
	@sed -i.bak 's/^k_spark_version = .*/k_spark_version = "$(SPARK_MINOR_VERSION)"/' src/001_scd2_w_delta/jobs/*.py && rm src/001_scd2_w_delta/jobs/*.py.bak
	@sed -i.bak 's/^k_scala_version = .*/k_scala_version = "$(SCALA_VERSION)"/' src/001_scd2_w_delta/jobs/*.py && rm src/001_scd2_w_delta/jobs/*.py.bak
	@sed -i.bak 's/^k_dl_version = .*/k_dl_version = "$(DL_VERSION)"/' src/001_scd2_w_delta/jobs/*.py && rm src/001_scd2_w_delta/jobs/*.py.bak

set-versions-all: set-versions-in-topdir set-versions-in-jobdir

# Initializers

init-uv-python: ## Install Python $(PYTHON_VERSION) if necessary
	uv python install $(PYTHON_VERSION)

init-log-dir: ## Create the logs directory if need
	@mkdir -p logs

init-pyspark: ## Install PySpark and Delta Lake in the current Python environment (not the uv virtual one)
	python -mpip install --force-reinstall \
		pyspark==$(SPARK_VERSION) delta-spark==$(DL_VERSION) \
		pyspark-client==$(SPARK_VERSION)

init-database: ## Initialize the Delta tables - Python version
	@SPARK_LOCAL_IP=127.0.0.1 $(UV) run python src/001_scd2_w_delta/ddl.py
	@$(MAKE) check-database

init-database-sql: ## Initialize the Delta tables - SQL version
	@SPARK_LOCAL_IP=127.0.0.1 $(UV) run spark-sql \
		--packages io.delta:$(DL_JAR) \
	  	--conf "spark.sql.extensions=io.delta.sql.DeltaSparkSessionExtension" \
	  	--conf "spark.sql.catalog.spark_catalog=$(DL_SQL_DOM).DeltaCatalog" \
	  < sql/ddl.sql
	@$(MAKE) check-database

# pyspark --remote $(SC_URL) --packages "io.delta:$(DL_SC_CLT_JAR),$(PB_DOM):$(PB_JAR)"
init-database-sc: clean-sc-table init-log-dir ## Initialize the Delta tables on SC
	@echo "Creating the table on SC server. Check logs/init_database_sc.log"
	@$(UV) run python src/001_scd2_w_delta/sc-ddl.py \
		> logs/init_database_sc.log 2>&1
	@grep -v "^I00" logs/init_database_sc.log

# pyspark --remote $(SC_URL) --packages "io.delta:$(DL_SC_CLT_JAR),$(PB_DOM):$(PB_JAR)"
init-database-sc-w-uc: clean-sc-table init-log-dir ## Initialize the Delta tables on SC with UC
	@echo "Creating the table on SC server with UC. Check logs/init_database_sc_w_uc.log"
	@$(UV) run python src/001_scd2_w_delta/sc-w-uc-ddl.py \
		> logs/init_database_sc_w_uc.log 2>&1
	@grep -v "^I00" logs/init_database_sc_w_uc.log

init-uc-catalog: ## Initialize the unityxt catalog in Unity Catalog (UC)
	@"$(UC_DIR)/bin/uc" catalog create --server "$(UC_URL)" --name unityxt \
		--storage_root /tmp/unitycatalog/storage --comment "Extended catalog"

init-uc-schema: ## Initialize the unityxt.bronze catalog in Unity Catalog (UC)
	@"$(UC_DIR)/bin/uc" schema create --server "$(UC_URL)" --catalog unityxt --name bronze \
		--storage_root /tmp/unitycatalog/storage --comment "Bronze schema"

init-uc-table: ## Initialize the dim_customer table in Unity Catalog (UC)
	@"$(UC_DIR)/bin/uc" table create --server "$(UC_URL)" \
		--full_name unityxt.bronze.dim_customer \
		--columns "uuid string, address string, birthdate date, blood_group string, \
		company string, job string, mail string, name string, residence string, \
		sex string, ssn string, username string, website string, \
		current_location_lat double, current_location_lon double, \
		extraction_date date, start_date date, end_date date, is_current boolean" \
		--table_type MANAGED --format DELTA \
		--properties '{"key1": "value1", "key2": "value2"}'

init-uc-all: init-uc-catalog init-uc-schema init-uc-table ## Init everything in Unity Catalog (UC)

init-datasets: ## Generate sample datasets
	@$(MAKE) -C $(DSTSTP_DIR) init-datasets


## Spark Connect (SC)
start-sc-only: ## Start Spark Connect (SC) only
	@echo "Starting Spark Connect (SC) only"
	@unset SPARK_REMOTE; SPARK_LOCAL_IP=127.0.0.1 "$(SPARK_SBIN)/start-connect-server.sh" \
		--packages "io.delta:$(DL_SC_SVR_JAR),$(PB_DOM):$(PB_JAR)" \
		--conf "spark.driver.host=127.0.0.1" \
		--conf "spark.driver.bindAddress=127.0.0.1" \
		--conf "spark.sql.extensions=io.delta.sql.DeltaSparkSessionExtension" \
		--conf "spark.connect.extensions.relation.classes=org.apache.spark.sql.connect.delta.DeltaRelationPlugin" \
		--conf "spark.connect.extensions.command.classes=org.apache.spark.sql.connect.delta.DeltaCommandPlugin" \
		--conf "spark.sql.catalog.spark_catalog=$(DL_SQL_DOM).DeltaCatalog"
	@echo "In order to stop the Spark Connect (SC) server: make stop-sc"

start-sc-w-uc: ## Start Spark Connect (SC), itself connected to UC
	@$(MAKE) check-uc
	@echo "Starting Spark Connect (SC), itself connected to Unity Catalog (UC)"
	@unset SPARK_REMOTE; SPARK_LOCAL_IP=127.0.0.1 "$(SPARK_SBIN)/start-connect-server.sh" \
		--packages "io.delta:$(DL_SC_SVR_JAR),$(PB_DOM):$(PB_JAR),$(UC_DOM):$(UC_JAR)" \
		--conf "spark.driver.host=127.0.0.1" \
		--conf "spark.driver.bindAddress=127.0.0.1" \
		--conf "spark.sql.extensions=io.delta.sql.DeltaSparkSessionExtension" \
		--conf "spark.connect.extensions.relation.classes=org.apache.spark.sql.connect.delta.DeltaRelationPlugin" \
		--conf "spark.connect.extensions.command.classes=org.apache.spark.sql.connect.delta.DeltaCommandPlugin" \
		--conf "spark.sql.catalog.spark_catalog=$(UC_DOM).spark.UCSingleCatalog" \
		--conf "spark.sql.catalog.unityxt=$(UC_DOM).spark.UCSingleCatalog" \
		--conf "spark.sql.catalog.unityxt.uri=$(UC_URL)" \
		--conf "spark.sql.catalog.unityxt.token=" \
		--conf "spark.sql.defaultCatalog=unityxt"
	@echo "In order to stop the Spark Connect (SC) server: make stop-sc"

check-sc: ## Check whether Spark Connect (SC) runs
	@if pgrep -f "org.apache.spark.sql.connect.service.SparkConnectServer" >/dev/null 2>&1; then \
		echo "Spark Connect (SC) seems to be running"; \
	else \
		echo "Spark Connect (SC) does not seem to be running"; \
	fi

stop-sc: ## Stop Spark Connect (SC)
	@echo "Stopping Spark Connect (SC)"
	@"$(SPARK_SBIN)/stop-connect-server.sh"

## Checkers

check-dataset-init: ## Analyze the initial snapshot data set
	@$(MAKE) -C $(DSTSTP_DIR) check-dataset-init

check-dataset-full1: ## Analyze the first full snapshot data set
	@$(MAKE) -C $(DSTSTP_DIR) check-dataset-full1

check-dataset-incremental: ## Backward-compatible alias for the first full snapshot
	@$(MAKE) check-dataset-full1

check-database: ## Check the content of the Spark database, if existing
	@echo "Checking whether the the $(CSTDST_DIR)/ directory has been created..."
	@$(eval DB_CUST_DIR=$(shell find . -type d -name '$(CSTDST_DIR)' | head -1))
	@echo "Resulting DB_CUST_DIR: $(DB_CUST_DIR)"
	@if [ -d "$(DB_CUST_DIR)" ]; then \
		echo "Delta table generated in $(DB_CUST_DIR)/ . Content of that directory:"; \
		ls -lFh $(DB_CUST_DIR); \
	else \
		echo "The $(CSTDST_DIR)/ directory cannot be found. Be sure to execute 'make init-database'"; \
	fi

list-uc: ## List the content of Unity Catalog (UC)
	@echo "Checking for the bronze table list on Unity Catalog (UC)"
	@result=$$("$(UC_DIR)/bin/uc" table list --server "$(UC_URL)" --catalog unityxt --schema bronze --output json) || exit $$?; \
	printf '%s\n' "$$result" | jq -r '.[] | [.name, .table_type, .data_source_format] | @tsv'

check-uc: ## Check the content of Unity Catalog (UC)
	@echo "Checking for the dim_customer table in the table list on Unity Catalog (UC)"
	@$(eval TBL_NAME=$(shell "$(UC_DIR)/bin/uc" table list --server "$(UC_URL)" --catalog unityxt --schema bronze --output json | jq -r '.[]|select(.name|contains("dim_customer"))|.name'))
	@if [ "$(TBL_NAME)" = "dim_customer" ]; then \
		"$(UC_DIR)/bin/uc" table get --server "$(UC_URL)" --full_name unityxt.bronze.dim_customer ; \
	else \
		echo "Table dim_customer has not been created on UC in unityxt.bronze yet"; \
		echo "Hint: make init-uc-table"; \
	fi

check-uc-hard: ## Check the content of Unity Catalog (UC). Exit if not found
	@echo "Checking for the dim_customer table in the table list on Unity Catalog (UC)"
	@$(eval TBL_NAME=$(shell "$(UC_DIR)/bin/uc" table list --server "$(UC_URL)" --catalog unityxt --schema bronze --output json | jq -r '.[]|select(.name|contains("dim_customer"))|.name'))
	@if [ "$(TBL_NAME)" = "dim_customer" ]; then \
		"$(UC_DIR)/bin/uc" table get --server "$(UC_URL)" --full_name unityxt.bronze.dim_customer ; \
	else \
		echo "Table dim_customer has not been created on UC in unityxt.bronze yet"; \
		echo "Hint: make init-uc-table"; \
		exit 1; \
	fi

# pyspark --remote $(SC_URL) --packages "io.delta:$(DL_SC_CLT_JAR),$(PB_DOM):$(PB_JAR)"
check-database-sc: init-log-dir ## Check the table on Spark Connect (SC)
	@echo "Check the logs/check_database_sc.log log file for details"
	@$(UV) run python src/001_scd2_w_delta/sc-select-dim-customer-limit10.py \
		> logs/check_database_sc.log 2>&1
	@grep -v "^I00" logs/check_database_sc.log

check-database-uc: init-log-dir ## Check the table on Unity Catalog (UC)
	@echo "Check the logs/check_database_uc.log log file for details"
	@SPARK_LOCAL_IP=127.0.0.1 $(UV) run python src/001_scd2_w_delta/uc-select-dim-customer-limit10.py

# pyspark --remote $(SC_URL) --packages "io.delta:$(DL_SC_CLT_JAR),$(PB_DOM):$(PB_JAR)"
check-database-sc-w-uc: init-log-dir ## Check the table on Spark Connect (SC), itself connected to UC
	@echo "Check the logs/check_database_sc_w_uc.log log file for details"
	@$(UV) run python src/001_scd2_w_delta/sc-w-uc-select-dim-customer-limit10.py \
		> logs/check_database_sc_w_uc.log 2>&1
	@grep -v "^I00" logs/check_database_sc_w_uc.log

#
init: ## Setup Python virtual environment
	@uv lock
	@uv export --format requirements.txt > requirements.txt

update: ## Update the dependencies
	@uv sync
	@uv export --format requirements.txt > requirements.txt

build: ## Build the software artifact (wheel)
	@uv build

#
browse-database: ## Check the Delta tables - Python version
	@$(MAKE) check-database
	@SPARK_LOCAL_IP=127.0.0.1 $(UV) run python < src/001_scd2_w_delta/select-dim-customer-limit10.py

browse-database-sql: ## Browse the Delta tables - SQL version
	@$(MAKE) check-database
	@SPARK_LOCAL_IP=127.0.0.1 $(UV) run spark-sql \
		--packages io.delta:$(DL_JAR) \
	  	--conf "spark.sql.extensions=io.delta.sql.DeltaSparkSessionExtension" \
	  	--conf "spark.sql.catalog.spark_catalog=$(DL_SQL_DOM).DeltaCatalog" \
	  < sql/select-dim-customer-limit10.sql

browse-uc: ## Browse the content of Unity Catalog (UC)
	@"$(UC_DIR)/bin/uc" table read --server "$(UC_URL)" --full_name unityxt.bronze.dim_customer --max_results 3

#
test-ingest-datasets-simple: ## Test the ingestion of the customer-related datasets (initial and full snapshot) - Simple version
	@SPARK_LOCAL_IP=127.0.0.1 $(UV) run pytest src/001_scd2_w_delta/test_001_delta_simple.py -v

ingest-datasets-simple: ## Ingest the customer-related datasets (initial and full snapshot) - Simple version
	@$(MAKE) check-database
	@echo "Merging datasets into the table. Check logs/merge_customer_001_simple.log"
	@mkdir -p logs
	time env SPARK_LOCAL_IP=127.0.0.1 $(UV) run python src/001_scd2_w_delta/jobs/merge_customer_001_simple.py \
		> logs/merge_customer_001_simple.log 2>&1
	@$(MAKE) check-database

test-ingest-datasets-uc-only: ## Test the ingestion of the customer-related datasets (initial and full snapshot) - Version for UC only
	@SPARK_LOCAL_IP=127.0.0.1 $(UV) run pytest src/001_scd2_w_delta/test_002_delta_uc_only.py -v

ingest-datasets-uc-only: ## Ingest the customer-related datasets (initial and full snapshot) - Version for UC only
	@$(MAKE) check-uc-hard
	@echo "Merging datasets into the table. Check logs/merge_customer_002_uc_only.log"
	@mkdir -p logs
	time env SPARK_LOCAL_IP=127.0.0.1 $(UV) run python src/001_scd2_w_delta/jobs/merge_customer_002_uc_only.py \
		> logs/merge_customer_002_uc_only.log 2>&1
	@$(MAKE) check-uc
	@echo "Hint for next step: make browse-uc"

# pyspark --remote $(SC_URL) --packages "io.delta:$(DL_SC_CLT_JAR),$(PB_DOM):$(PB_JAR)"
test-ingest-datasets-sc-only: ## Test the ingestion of the customer-related datasets (initial and full snapshot) - Version for SC only
	@$(UV) run pytest src/001_scd2_w_delta/test_003_delta_sc_only.py -v

# pyspark --remote $(SC_URL) --packages "io.delta:$(DL_SC_CLT_JAR),$(PB_DOM):$(PB_JAR)"
ingest-datasets-sc-only: init-log-dir ## Ingest the customer-related datasets (initial and full snapshot) - Version for SC only
	@echo "Merging datasets into the table on SC. Check logs/merge_customer_003_sc_only.log"
	time $(UV) run python src/001_scd2_w_delta/jobs/merge_customer_003_sc_only.py \
		> logs/merge_customer_003_sc_only.log 2>&1

# pyspark --remote $(SC_URL) --packages "io.delta:$(DL_SC_CLT_JAR),$(PB_DOM):$(PB_JAR)"
test-ingest-datasets-sc-w-uc: ## Test the ingestion of the customer-related datasets (initial and full snapshot) - Version for SC with UC
	@$(UV) run pytest src/001_scd2_w_delta/test_004_delta_sc_w_uc.py -v

# pyspark --remote $(SC_URL) --packages "io.delta:$(DL_SC_CLT_JAR),$(PB_DOM):$(PB_JAR)"
ingest-datasets-sc-w-uc: ## Ingest the customer-related datasets (initial and full snapshot) - Version for SC with UC
	@$(MAKE) check-uc-hard
	@echo "Check logs/merge_customer_004_sc_w_uc.log"
	@mkdir -p logs
	time $(UV) run python src/001_scd2_w_delta/jobs/merge_customer_004_sc_w_uc.py \
		> logs/merge_customer_004_sc_w_uc.log 2>&1
	@$(MAKE) check-uc
	@echo "Hint for next step: make browse-uc"

test-ingest-jde-e1-scd2: ## Test the JDE E1 (F0901 & F0911) SCD2 pipelines
	@SPARK_LOCAL_IP=127.0.0.1 $(UV) run pytest src/001_scd2_w_delta/test_005_jde_e1_scd2.py -v

ingest-jde-e1-simple: ## Run JDE E1 (F0901 + F0911) SCD2 ingestion locally
	@SPARK_LOCAL_IP=127.0.0.1 $(UV) run python src/001_scd2_w_delta/jobs/merge_jde_e1_f0911_simple.py

sdp-dry-run-sc-w-uc-examples: ## Validate the basic SDP pipeline in sdp-005-sc-w-uc/ (Python + SQL MVs)
	@if [ ! -f sdp-005-sc-w-uc/spark-pipeline.yml ]; then cp sdp-005-sc-w-uc/spark-pipeline.yml.sample sdp-005-sc-w-uc/spark-pipeline.yml; fi
	@cd sdp-005-sc-w-uc && \
	SPARK_LOCAL_IP=127.0.0.1 $(UV) run spark-pipelines dry-run --remote $(SC_URL)

sdp-run-sc-w-uc-examples: init-log-dir ## Run the basic SDP pipeline in sdp-005-sc-w-uc/ (Python + SQL MVs)
	@echo "Running the SDP pipeline in sdp-005-sc-w-uc/"
	@echo "Check logs in logs/merge_customer_005_sdp_sc_w_uc.log"
	@if [ ! -f sdp-005-sc-w-uc/spark-pipeline.yml ]; then cp sdp-005-sc-w-uc/spark-pipeline.yml.sample sdp-005-sc-w-uc/spark-pipeline.yml; fi
	@cd sdp-005-sc-w-uc && \
	SPARK_LOCAL_IP=127.0.0.1 $(UV) run spark-pipelines run --remote $(SC_URL) \
		> ../logs/merge_customer_005_sdp_sc_w_uc.log 2>&1

sdp-dry-run-sc-w-uc-jde-e1: ## Validate the runnable OSS JDE E1 SCD2 SDP pipeline (sdp-006-jde-e1-scd2)
	@if [ ! -f sdp-006-jde-e1-scd2/spark-pipeline.yml ]; then cp sdp-006-jde-e1-scd2/spark-pipeline.yml.sample sdp-006-jde-e1-scd2/spark-pipeline.yml; fi
	@cd sdp-006-jde-e1-scd2 && \
	SPARK_LOCAL_IP=127.0.0.1 $(UV) run spark-pipelines dry-run --remote $(SC_URL)

sdp-run-sc-w-uc-jde-e1: init-log-dir ## Run the OSS JDE E1 SCD2 SDP pipeline (Python + SQL MVs) on SC + UC
	@echo "Running the JDE E1 SDP pipeline in sdp-006-jde-e1-scd2/"
	@echo "Check logs in logs/jde_e1_006_sdp_sc_w_uc.log"
	@if [ ! -f sdp-006-jde-e1-scd2/spark-pipeline.yml ]; then cp sdp-006-jde-e1-scd2/spark-pipeline.yml.sample sdp-006-jde-e1-scd2/spark-pipeline.yml; fi
	@cd sdp-006-jde-e1-scd2 && \
	SPARK_LOCAL_IP=127.0.0.1 $(UV) run spark-pipelines run --remote $(SC_URL) \
		> ../logs/jde_e1_006_sdp_sc_w_uc.log 2>&1

sdp-dry-run-jde-e1-auto-cdc: ## Validate the native Spark 4.3 AUTO CDC reference (Python + SQL, sdp-007-jde-e1-auto-cdc)
	@if [ ! -f sdp-007-jde-e1-auto-cdc/spark-pipeline.yml ]; then cp sdp-007-jde-e1-auto-cdc/spark-pipeline.yml.sample sdp-007-jde-e1-auto-cdc/spark-pipeline.yml; fi
	@cd sdp-007-jde-e1-auto-cdc && \
	SPARK_LOCAL_IP=127.0.0.1 $(UV) run spark-pipelines dry-run --remote $(SC_URL)
