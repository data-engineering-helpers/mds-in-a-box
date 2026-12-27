#
# File: https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/examples/000-data-setup/Makefile
#

PYTHON_VERSION := 3.12
SCALA_VERSION := 2.13
SPARK_VERSION := 4.3.0
DELTA_VERSION := 4.5.0
DATA_DIR := ../data
DATA_CUST_DIR := $(DATA_DIR)/dim_customer
DATA_JDE_DIR := $(DATA_DIR)/jde_e1

UV ?= uv

# Cleaners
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
	rm -rf $(DATA_CUST_DIR)/init $(DATA_CUST_DIR)/inc1 \
		$(DATA_CUST_DIR)/full1 $(DATA_CUST_DIR)/full2 \
		$(DATA_CUST_DIR)/delta1 $(DATA_CUST_DIR)/delta2 \
		$(DATA_JDE_DIR)

cleaners: clean-logs clean-python clean-package clean-install clean-datasets ## Clean everything

# Initializers
init-uv-python: ## Install Python $(PYTHON_VERSION) if necessary
	uv python install $(PYTHON_VERSION)

init-pyspark: ## Install PySpark and Delta Lake in the current Python environment (not the uv virtual one)
	python -mpip install --force-reinstall \
		pyspark==$(SPARK_VERSION) delta-spark==$(DELTA_VERSION)

init-datasets: ## Generate sample datasets (dim_customer and JDE E1)
	@SPARK_LOCAL_IP=$${SPARK_LOCAL_IP:-127.0.0.1} uv run python src/000_data_setup/generate_customer_datasets.py
	@uv run python src/000_data_setup/generate_jde_e1_datasets.py --data-root $(DATA_JDE_DIR)
	@echo "Customer and JDE E1 data sources generated in $(DATA_DIR)/"
	@command -v tree > /dev/null && tree $(DATA_CUST_DIR)/ $(DATA_JDE_DIR)/ || echo "The tree command does not seem to be installed. Please install it to analyze the content of the local file-system"

init-jde-datasets: ## Generate only the synthetic JDE E1 (F0901 & F0911) sample datasets
	@uv run python src/000_data_setup/generate_jde_e1_datasets.py --data-root $(DATA_JDE_DIR)

check-jde-datasets: ## Analyze generated JDE E1 CSV datasets
	@find $(DATA_JDE_DIR) -name "*.csv" | sort
	@find $(DATA_JDE_DIR)/e1_f0901/full1 -name "e1-f0901-*-full-*.csv" | sort | xargs head -n 5

check-dataset-init: ## Analyze the initial snapshot data set
	uv run datanomy $(DATA_CUST_DIR)/init/extraction_date=*/part*.parquet

check-dataset-full1: ## Analyze the first full snapshot data set
	uv run datanomy $(DATA_CUST_DIR)/full1/extraction_date=*/part*.parquet

check-dataset-full2: ## Analyze the second full snapshot data set
	uv run datanomy $(DATA_CUST_DIR)/full2/extraction_date=*/part*.parquet

check-dataset-delta1: ## Analyze the first delta data set
	uv run datanomy $(DATA_CUST_DIR)/delta1/extraction_date=*/part*.parquet

check-dataset-delta2: ## Analyze the second delta data set
	uv run datanomy $(DATA_CUST_DIR)/delta2/extraction_date=*/part*.parquet

check-dataset-incremental: ## Backward-compatible alias for the first full snapshot
	@$(MAKE) check-dataset-full1

#
init: ## Setup Python virtual environment
	@uv lock
	@uv export --format requirements.txt > requirements.txt

update: ## Update the dependencies
	@uv sync
	@uv export --format requirements.txt > requirements.txt

build: ## Build the software artifact (wheel)
	@uv build
