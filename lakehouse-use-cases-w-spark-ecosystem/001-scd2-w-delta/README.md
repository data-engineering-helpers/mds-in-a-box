# Knowledge Sharing (KS) - Spark - SCD2 with Delta

## Table of Content (ToC)

* [Knowledge Sharing (KS) \- Spark \- SCD2 with Delta](#knowledge-sharing-ks---spark---scd2-with-delta)
  * [Table of Content (ToC)](#table-of-content-toc)
  * [Overview](#overview)
    * [Delta Lake tables](#delta-lake-tables)
  * [References](#references)
    * [Data Engineering helpers](#data-engineering-helpers)
    * [SCD2 type ingestion](#scd2-type-ingestion)
    * [Delta Lake](#delta-lake)
  * [Getting started](#getting-started)
    * [Pure Delta Lake tables](#pure-delta-lake-tables)
    * [Integration with Unity Catalog (UC) only](#integration-with-unity-catalog-uc-only)
      * [Homebrew service on macOS](#homebrew-service-on-macos)
      * [Initialize the catalog](#initialize-the-catalog)
    * [Integration with Spark Connect (SC) only](#integration-with-spark-connect-sc-only)
    * [Integration with Spark Connect (SC) and Unity Catalog (UC)](#integration-with-spark-connect-sc-and-unity-catalog-uc)
    * [Use of Spark Declarative Pipelines (SDP) with SC and UC](#use-of-spark-declarative-pipelines-sdp-with-sc-and-uc)

Created by [gh-md-toc](https://github.com/ekalinin/github-markdown-toc.go)

## Overview

This
[documentation](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/examples/001-scd2-w-delta/README.md)
aims at showcasing how to perform a "merge into" operation, from some Parquet
source data set into a Delta-enabled data set.

It is part of
[Spark-related tutorials/examples](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/examples/README.md),
themselves part of the
[Spark-related cheat sheets](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/README.md).

This tutorial requires sample datasets, which may be setup thanks to the
[directory dedicated to managing sample datasets](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/examples/000-data-setup/).

The
[_Spark and related components_ sub-section of the Spark cheat sheet](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/README.md#spark-and-related-components)
details the various components in the Spark ecosystem. This Spark-related
tutorial features those components through a few variations:

* Pure Delta Lake tables
  * PySpark script:
  [`merge_customer_001_simple.py` script](src/001_scd2_w_delta/jobs/merge_customer_001_simple.py)
* Integration with Unity Catalog (UC) only
  * PySpark script:
  [`merge_customer_002_uc_only.py` script](src/001_scd2_w_delta/jobs/merge_customer_002_uc_only.py)
* Integration with Spark Connect (SC) only
  * PySpark script:
  [`merge_customer_003_sc_only.py` script](src/001_scd2_w_delta/jobs/merge_customer_003_sc_only.py)
* Integration with Spark Connect, itself using Unity Catalog (UC)
  * PySpark script:
  [`merge_customer_004_sc_w_uc.py` script](src/001_scd2_w_delta/jobs/merge_customer_004_sc_w_uc.py)
* **JDE EnterpriseOne (`F0901` + `F0911`) SCD2 & Spark 4.3+ `AUTO CDC` (`track_history_except_column_list`):**
  * Lightweight checked-in comma-delimited CSV samples (GitHub-renderable):
  [`samples/jde_e1/`](samples/jde_e1/README.md) (`e1-f0901-<bck-sys>-full-YYYY-MM-DD-NNNNNN.csv` and `e1-f0911-<bck-sys>-{init,inc}-YYYY-MM-DD-NNNNNN.csv` under `bck-sys=<id>/extract-year=YYYY/extract-month=MM/extract-day=DD/`, reserving **delta** strictly for Delta Lake)
  * Batch/Delta Lake merge script & tests (covering both `samples/jde_e1/` and generated heavier CSVs from `000-data-setup`):
  [`merge_jde_e1_f0911_simple.py`](src/001_scd2_w_delta/jobs/merge_jde_e1_f0911_simple.py),
  [`merge_jde_e1_f0911_uc_only.py`](src/001_scd2_w_delta/jobs/merge_jde_e1_f0911_uc_only.py), and
  [`test_005_jde_e1_scd2.py`](src/001_scd2_w_delta/test_005_jde_e1_scd2.py)
  * Runnable open-source SDP JDE E1 SCD2 pipeline (`sdp-006-jde-e1-scd2`, `@dp.table` streaming bronze + Python & SQL coalesced SCD2 Materialized Views workaround for Delta 4.5 + UC):
  [`f0911_raw_stream.py`](sdp-006-jde-e1-scd2/transformations/f0911_raw_stream.py),
  [`f0911_scd2_python.py`](sdp-006-jde-e1-scd2/transformations/f0911_scd2_python.py), and
  [`f0911_scd2_sql.sql`](sdp-006-jde-e1-scd2/transformations/f0911_scd2_sql.sql) (`make sdp-run-jde-e1`)
  * Declarative Spark 4.3 `AUTO CDC` Type 2 reference (`sdp-007-jde-e1-auto-cdc`, Python & SQL specs validated via `make sdp-dry-run-jde-e1-auto-cdc`):
  [`jde_e1_f0911_auto_cdc.py`](sdp-007-jde-e1-auto-cdc/transformations/jde_e1_f0911_auto_cdc.py) and
  [`jde_e1_f0911_auto_cdc.sql`](sdp-007-jde-e1-auto-cdc/transformations/jde_e1_f0911_auto_cdc.sql)

> **Stack Versions (verified):** Apache Spark `4.3.0`, Delta Lake `4.5.0`
> (`io.delta:delta-spark_4.3_2.13:4.5.0`, Spark Connect uses
> `delta-connect-{server,client}_4.3_2.13:4.5.0` + `com.google.protobuf:protobuf-java:3.25.5`),
> and Unity Catalog `0.8.0` (`io.unitycatalog:unitycatalog-spark_4.3_2.13:0.8.0`,
> override `UC_DIR` if your `v0.8.0` server clone lives outside `~/dev/infra/unitycatalog`,
> and see [`postgresql-local-server`](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/postgresql-local-server) /
> [`postgresql-db-user-setup`](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/postgresql-db-user-setup)
> for optional PostgreSQL `ucdb`/`ucdba` catalog backing). Note that native
> Spark 4.3 `AUTO CDC` requires a DSv2 `SupportsRowLevelOperations` target
> connector (see the [Spark 4.3 SDP Programming Guide](https://spark.apache.org/docs/latest/declarative-pipelines-programming-guide.html#scd-type-2-keeping-history));
> locally on Delta 4.5.0, `spark-pipelines dry-run` validates the full graph against
> Spark Connect + Unity Catalog `0.8.0`, while `spark-pipelines run` requires
> `spark.sql.sources.default=delta` for UC managed tables and a DSv2
> `SupportsRowLevelOperations` target for `AUTO CDC` execution
> (`DeltaTable.merge()` works across all 4 modes: simple, UC-only, SC-only, SC+UC).

Each variation is detailed in the [_Getting started_ section](#getting-started)
below.

### Delta Lake tables

* See
  [Delta Lake - Table batch reads and writes](https://docs.delta.io/delta-batch/)
  for the various ways to create Delta Lake tables

* Delta Lake tables have to be created either by specifying a location (on the
  file-system or on a cloud storage), or by specifying a schema and table names:
  * SQL:

```sql
-- Create or replace table with location/path
CREATE OR REPLACE TABLE delta.`/tmp/delta/people10m` (
...
)

-- Create or replace table with schema and table names (without location)
CREATE OR REPLACE TABLE default.people10m (
)
```

* Python:

```python
# Create or replace table with location/path using DataFrame's schema and
# write/overwrite data to it
df.write.format("delta").mode("overwrite").save("/tmp/delta/people10m")

# Create table in the metastore using DataFrame's schema and write data to it
df.write.format("delta").saveAsTable("default.people10m")
```

* Use the `make init-database` target in order to create the (`dim_customer`)
  Delta Lake table if needed

* Use the `make check-database` target to check the content of the directory
  storing the Parquet data files of the Delta Lake table

* The main point is that discussion is to NOT use BOTH the location/path and
  the schema and table names
  * In the tutorial, the latter (using schema and
  table names) is featured
  * Typically, Spark/Delta stores the (Parquet/Delta) data files in the
  `spark-warehouse/<schema>.db/<table_name>/` directory, that is, for the
  `dim_customer` table in the `bronze` schema:
  `spark-warehouse/bronze.db/dim_customer/`

## References

### Data Engineering helpers

* [Data Engineering Helpers - Knowledge Sharing - Java](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/programming/java-world/)
* [Data Engineering Helpers - Knowledge Sharing - Python](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/programming/python/)
* [Data Engineering Helpers - Knowledge Sharing - Spark](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/)
* [Data Engineering Helpers - Knowledge Sharing - Delta Lake](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/delta/)
* [Data Engineering Helpers - Knowledge Sharing - Spark Connect (SC)](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/spark-connect/)
* [Data Engineering Helpers - Knowledge Sharing - Spark Declarative Pipelines (SDP)](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/declarative-pipelines/)
* [Data Engineering Helpers - Knowledge Sharing - Unity Catalog (UC)](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-catalogs/unity-catalog/)

### SCD2 type ingestion

* [Medium - Slowly Changing Dimensions Aren’t Slow — They’re About Respecting Time in Data](https://medium.com/@think-data/slowly-changing-dimensions-arent-slow-they-re-about-respecting-time-in-data-e3c64d088fd5)
  * Date: Feb. 2026
  * Author: [Think Data](https://medium.com/@think-data)

* [LinkedIn post - SCD Type 2 Implementation Simplified with Spark and Delta Lake](https://www.linkedin.com/posts/mathew-midhun_lets-simplify-scd2-implementation-ugcPost-7352104443984666624-rjPs/),
  * Date: July 2025
  * Author: [Mathew Midhun](https://www.linkedin.com/in/mathew-midhun/)

* [LinkedIn post - A cheat sheet for building fail-safe/idempotent DataBricks jobs](https://www.linkedin.com/posts/jrlasak_databricks-dataengineering-etl-activity-7358425287455363072-x2yw/),
  * Date: Aug. 2025
  * Author: [Jakub Lasak](https://www.linkedin.com/in/jrlasak/)

* [Medium post - Slowly Changing Dimension (SCD) Type 2 with Delta merge in Databricks](https://medium.com/@smanocha/slowly-changing-dimension-scd-type-2-with-delta-merge-in-databricks-2736fba1a10f)
  * Date: Sep. 2025
  * Author: [Sandeep Manocha](https://medium.com/@smanocha)

* [Medium post - Delta Lake: The Game-Changer for Slowly Changing Dimensions](https://medium.com/@smdbilal.vt5815/delta-lake-the-game-changer-for-slowly-changing-dimensions-a-step-by-step-guide-to-scd-type-2-ab326b986671)
  * Date: Aug. 2024
  * Author: [Mohamed Bilal S](https://medium.com/@smdbilal.vt5815)

* [Munging data - Type 2 Slowly Changing Dimension Upserts with Delta Lake](https://www.mungingdata.com/delta-lake/type-2-scd-upserts/)

### Datanomy

* [GitHub - Datanomy](https://github.com/raulcd/datanomy)

### Delta Lake

* [Delta Lake documentation](https://docs.delta.io/)
  * [Delta Lake - Quick start guide](https://docs.delta.io/latest/quick-start.html)
  * [Delta Lake - Table batch reads and writes](https://docs.delta.io/delta-batch/)
  * [Delta Lake - Catalog-managed tables](https://docs.delta.io/delta-catalog-managed-tables/)

## Getting started

* Clean any previous work (including local Spark warehouse/database,
  Python virtual environment):

```bash
make cleaners
```

* Initialize the uv virtual environment (_e.g._, uv installs the Python dependencies
  in that dedicated virtual environment):

```bash
make init update
```

* Generate the initial and full snapshot data-sets (it creates and stores Parquet
  files for the initial and the full snapshot data-sets):

```bash
make init-datasets
```

* Analyze the generate data-sets with Datanomy:

```bash
make check-dataset-init
make check-dataset-full1
```

* The remaining of the tasks depends on the variations, featured each in its
  own sub-section below

### Pure Delta Lake tables

* PySpark script:
  [`merge_customer_001_simple.py` script](src/001_scd2_w_delta/jobs/merge_customer_001_simple.py)

* Create the Delta tables in the local Spark warehouse/database:

```bash
make init-database
```

* Check the content of the database (Delta table) storage location on
  the file-system:

```bash
make check-database
```

* If not already done so, generate the initial and full snapshot data-sets
  (it creates and stores Parquet files for the initial and the full snapshot
  data-sets):

```bash
make init-datasets
```

* Test that the ingestion of the initial and full snapshot data-sets, filling the
  Delta table, works as expected (PyTest executes the ingestion job and then
  checks are performed on the number of updated rows):

```bash
make test-ingest-datasets-simple
```

* (optional) If anything goes wrong, it may be useful to execute the ingestion job
  directly, without the PyTest context:

```bash
make ingest-datasets-simple
```

* Check the content of the database (Delta table) storage location on
  the file-system:

```bash
make check-database
```

* Browse the content of the database (Delta table):

```bash
make browse-database
```

### Integration with Unity Catalog (UC) only

* See
  [Data Engineering Helpers - Knowledge Sharing - Unity Catalog (UC)](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-catalogs/unity-catalog/)
  for the details on how to start the UC server and interact with UC client CLI

* PySpark script:
  [`merge_customer_002_uc_only.py` script](src/001_scd2_w_delta/jobs/merge_customer_002_uc_only.py)

* If not already done so, in a dedicated Shell tab, start the UC server (knowing
  that `~/dev/infra/unitycatalog` is the directory where the
  [Unity Catalog Git repository](https://github.com/unitycatalog/unitycatalog)
  has been cloned and UC has been built and packaged with
  `sbt +clean +compile +package +publishLocal +publishM2`):

```bash
pushd ~/dev/infra/unitycatalog
bin/start-uc-server --port 8081 # Control-C to stop the server
popd
```

Unity Catalog normally uses port 8080, which may already be occupied by an
optional service such as SeaweedFS. These examples use port 8081 to avoid that
conflict. If 8081 is also in use, choose another free port (for example, start
the server with `--port 8082`), and set the matching URL in the shell where you
run the Make targets or Python scripts:

```bash
export UC_URL=http://localhost:8082
```

Also update the Unity Catalog URIs in `confs/base/spark.yml` when using the
Datanomy Spark configuration, and in each SDP `spark-pipeline.yml` used below;
those files do not use `UC_URL`. Existing Git-ignored pipeline files are not
replaced when the samples change, so update their URI even when using port 8081.

#### Homebrew service on macOS

Instead of the source-checkout server, install UC with
`brew install unitycatalog` and use one of the service files in `confs/local/`.
They target Apple Silicon Homebrew (`/opt/homebrew`); on another installation,
copy the chosen plist and adjust its executable and working-directory paths.
Both files use port 8081 and the same service label, so stop any existing UC
server before starting either profile. Run the commands from this example
directory.

The Make targets use the Homebrew UC CLI when installed, otherwise they use
`~/dev/infra/unitycatalog/bin/uc`. Set `UC_DIR` to select a different installation.
`make list-uc` also requires `jq` and prints each table's name, type, and format.

The H2 profile uses Homebrew's existing configuration and database:

```bash
brew services start unitycatalog --file="$PWD/confs/local/unitycatalog.plist"
```

For PostgreSQL, first prepare `ucdb` and role/schema `ucdba` using the
[`postgresql-db-user-setup` skill](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/postgresql-db-user-setup).
Create a separate working directory and copy the server and logging configuration
without copying the H2 database:

```bash
PG_ROOT=/opt/homebrew/etc/unitycatalog-pg
umask 077
mkdir -p "$PG_ROOT/etc/conf" "$PG_ROOT/etc/logs"
cp -n /opt/homebrew/etc/unitycatalog/etc/conf/server.properties "$PG_ROOT/etc/conf/"
cp -n /opt/homebrew/etc/unitycatalog/etc/conf/server.log4j2.properties "$PG_ROOT/etc/conf/"
```

Create `etc/conf/hibernate.properties` under `PG_ROOT`, with access restricted
to your user (`chmod 600`):

```properties
hibernate.connection.driver_class=org.postgresql.Driver
hibernate.connection.url=jdbc:postgresql://localhost:5432/ucdb?currentSchema=ucdba
hibernate.connection.user=ucdba
```

If PostgreSQL requires a password, add `hibernate.connection.password` to that
private file; do not put credentials in the plist or repository. `~/.pgpass`
is used by `psql`, not by UC's JDBC connection. An existing local `trust` rule
does not validate the password and should not be used for untrusted access.

For UC releases supporting schema checks, check readiness before initialization:

```bash
(cd "$PG_ROOT" && /opt/homebrew/opt/unitycatalog/bin/start-uc-server --check-schema)
```

For a new, empty PostgreSQL schema, initialize UC's schema once using the
installed release; for an existing database, follow that release's upgrade and
backup instructions instead:

```bash
(cd "$PG_ROOT" && /opt/homebrew/opt/unitycatalog/bin/start-uc-server --upgrade-schema)
brew services start unitycatalog --file="$PWD/confs/local/unitycatalog-pg.plist"
```

Before switching profiles, stop the active UC server with
`brew services stop unitycatalog` (or stop a separately launched server).
Switching backends does not migrate H2 catalog data to PostgreSQL. Verify the
selected server with:

```bash
brew services info unitycatalog
/opt/homebrew/opt/unitycatalog/bin/uc catalog list --server http://localhost:8081
```

`brew services start` can report success when launchd has loaded the job but the
server immediately fails. If the service is loaded but not running, check:

```bash
launchctl print "gui/$(id -u)/sh.brew.unitycatalog" |
  grep -E 'state =|last exit code|working directory =|path ='
```

Exit 78 with `spawn failed` can indicate the plist's working directory does not
exist. Complete the PostgreSQL directory and Hibernate configuration steps
above, then restart with the same `--file` argument. Check the loaded job's
working directory: Homebrew's service information may show the formula default
rather than the custom plist's directory. Other failures require inspecting the
server logs, database connectivity, and schema readiness.

See the [`unity-catalog-setup` skill](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/unity-catalog-setup)
for source-clone setup, alternative ports, and database configuration.

#### Initialize the catalog

* If not already done so, initialize the Unity Catalog with:
  * A `unityxt` (`xt` standing for extended, as that version of the catalog uses
  default storage location in order to support catalog-controlled tables,
  _i.e._, managed tables) catalog with a default storage location (for managed
  tables and managed volumes)
  * A `bronze` schema for the `unityxt` (extended) catalog
  * A `unityxt.bronze.dim_customer` table, as a managed table

```bash
make init-uc-all
```

* If not already done so, generate the initial and full snapshot data-sets
  (it creates and stores Parquet files for the initial and the full snapshot
  data-sets):

```bash
make init-datasets
```

* Test that the ingestion of the initial and full snapshot data-sets, filling the
  Delta table, works as expected (PyTest executes the ingestion job and then
  checks are performed on the number of updated rows):

```bash
make test-ingest-datasets-uc-only
```

* (optional) If anything goes wrong, it may be useful to execute the ingestion job
  directly, without the PyTest context:

```bash
make ingest-datasets-uc-only
```

* Check the content of the `dim_customer` table in Unity Catalog (UC) with PySpark:

```bash
make check-database-uc
```

* Browse the content of the `dim_customer` table directly with the UC CLI:

```bash
make browse-uc
```

* When the session is done, delete everything in Unity Catalog (that is,
  the table, the schema and the catalog):

```bash
make clean-uc-all
```

### Integration with Spark Connect (SC) only

* [Data Engineering Helpers - Knowledge Sharing - Spark Connect (SC)](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/spark-connect/)

* PySpark script:
  [`merge_customer_003_sc_only.py` script](src/001_scd2_w_delta/jobs/merge_customer_003_sc_only.py)

* Note that, as the Spark Connect (SC) server runs on the same machine (typically,
  the laptop)
  * The database, which is a Hive/Spark local database, is the same as for
  the use case without any Spark Connect (SC) setup, that is, in the
  `spark-warehouse/bronze.db/dim_customer/` directory
  * It would be cleaner to start the Spark Connect (SC) server elsewhere
  (_e.g._, in a temporary directory like `/tmp/sparkconnect/workspace`). But,
  then, the `make init-datasets` target would need to be adapted, as the
  Spark Connect (SC) server will search for those datasets where it has been
  started

* Potentially stop the Spark Connect (SC) server (to then start from a cleaner
  state):

```bash
make stop-sc
```

* Clean potential previous database on the Spark Connect (SC) server, whcih is
  on the same node/computer for that use case/example:

```bash
make clean-database
```

* If not already done so, generate the initial and full snapshot data-sets
  (it creates and stores Parquet files for the initial and the full snapshot
  data-sets):

```bash
make init-datasets
```

* If not already done so, start the Spark Connect (SC) server:

```bash
make start-sc-only
```

* Check that the Spark Connect (SC) server is running:

```bash
make check-sc
```

* Create the Delta tables on Spark Connect (SC) server:

```bash
make init-database-sc
```

* Check the content of the database (Delta table) on the Spark Connect (SC):

```bash
make check-database-sc
```

* If not already done so, generate the initial and full snapshot data-sets
  (it creates and stores Parquet files for the initial and the full snapshot
  data-sets):

```bash
make init-datasets
```

* Ingest the initial and full snapshot data-sets, filling the Delta table:

```bash
make ingest-datasets-sc-only
```

* Check the content of the database (Delta table) on the Spark Connect (SC):

```bash
make check-database-sc
```

* Potentially stop the Spark Connect (SC) server:

```bash
make stop-sc
```

* Clean the database on the Spark Connect (SC) server:

```bash
make clean-database
```

### Integration with Spark Connect (SC) and Unity Catalog (UC)

* PySpark script:
  [`merge_customer_004_sc_w_uc.py` script](src/001_scd2_w_delta/jobs/merge_customer_004_sc_w_uc.py)

* The Spark Connect (SC) server itself connects to the Unity Catalog (UC)
  server
  * It means, among other things, that the tables are created on,
  and managed by, Unity Catalog
  * The initialization of the table may therefore be done with UC only (_e.g._,
  with `make init-uc-table`) or with SC and UC (_e.g._, with
  `make init-database-sc-w-uc`)
  * The same way, when checking the content of the table, it can be done
  with UC only (_e.g._, with `make browse-uc` or `make check-database-uc`)
  or with SC and UC (_e.g._, with `make check-database-sc-w-uc`)

* Note that the main/only difference between the two use cases involving SC,
  that is, on one hand SC only, and on the other hand SC with UC, is the fully
  qualified name of the table:
  * In the SC only case, the fully qualified name of the table is
  `bronze.dim_customer`. That is, the name of the catalog is not specified
  * In the SC with UC case, the fully qualified name of the table is
  `unityxt.bronze.dim_customer`. That is, the name of the catalog is specified

* In other words, using the SC only scripts, in order to check or to initialize
  the table, will not work (as the catalog name will be missing)

* If not already done so, in a dedicated Shell tab, start the UC server (knowing
  that `~/dev/infra/unitycatalog` is the directory where the
  [Unity Catalog Git repository](https://github.com/unitycatalog/unitycatalog)
  has been cloned and UC has been built and packaged with
  `sbt +clean +compile +package +publishLocal +publishM2`):

```bash
pushd ~/dev/infra/unitycatalog
bin/start-uc-server --port 8081 # Control-C to stop the server
popd
```

* If there are leftovers from a previous session, delete everything in
  Unity Catalog (that is, the table, the schema and the catalog):

```bash
make clean-uc-all
```

* If not already done so, initialize the Unity Catalog with:
  * A `unityxt` (`xt` standing for extended, as that version of the catalog uses
  default storage location in order to support catalog-controlled tables,
  _i.e._, managed tables) catalog with a default storage location (for managed
  tables and managed volumes)
  * A `bronze` schema for the `unityxt` (extended) catalog
  * A `unityxt.bronze.dim_customer` table, as a managed table

```bash
make init-uc-all
```

* Browse the content of the `dim_customer` table (which is empty, normally):

```bash
make browse-uc
```

* Potentially stop the Spark Connect (SC) server (to then start from a cleaner
  state):

```bash
make stop-sc
```

* If not already done so, start the Spark Connect (SC) server, itself connected
  to Unity Catalog (UC):

```bash
make start-sc-w-uc
```

* Check that the Spark Connect (SC) server is running:

```bash
make check-sc
```

* If not already done so, generate the initial and full snapshot data-sets
  (it creates and stores Parquet files for the initial and the full snapshot
  data-sets):

```bash
make init-datasets
```

* Ingest the initial and full snapshot data-sets, filling the Delta table:

```bash
make ingest-datasets-sc-w-uc
```

* Check the content of the database (Delta table) on the Spark Connect (SC):

```bash
make check-database-sc-w-uc
```

* As a matter of fact, as the table is managed by Unity Catalog (UC), it can be
  browsed directly on UC as well
  * Check the content of the `dim_customer` table in Unity Catalog (UC) with
  PySpark:

```bash
make check-database-uc
```

* Browse the content of the `dim_customer` table:

```bash
make browse-uc
```

* When the session is done, stop the Spark Connect (SC) server:

```bash
make stop-sc
```

* When the session is done, delete everything in Unity Catalog (that is,
  the table, the schema and the catalog):

```bash
make clean-uc-all
```

### Use of Spark Declarative Pipelines (SDP) with SC and UC

* [Data Engineering Helpers - Knowledge Sharing - Spark Declarative Pipelines (SDP)](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/declarative-pipelines/)

* Just for reference, SDP was installed with the following command, as part of
  the Spark ecosystem:

```bash
python -mpip install "pyspark[connect,sql,pipelines,pandas_on_spark]" delta-spark
```

* Still just for reference, the directory with the SDP pipeline for the basic
  examples, namely
  [`sdp-005-sc-w-uc`](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/examples/001-scd2-w-delta/sdp-005-sc-w-uc/),
  has been created with the following command:
  `uv run spark-pipelines init --name sdp-005-sc-w-uc`

* If needed, copy the SDP sample specification files into the Git-ignored
  files (without the `.sample` suffix), and adjust the `storage` value and
  Unity Catalog URI to reflect your setup. The Make targets create missing
  files from the samples but do not update existing files.
  * Basic examples:
  [`sdp-005-sc-w-uc/spark-pipeline.yml.sample` specification file](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/examples/001-scd2-w-delta/sdp-005-sc-w-uc/)
  * JDE E1 for SC and UC:
  [`sdp-006-jde-e1-scd2/spark-pipeline.yml.sample` specification file](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/examples/001-scd2-w-delta/sdp-006-jde-e1-scd2/)
  * JDE E1 for Spark 4.3:
  [`sdp-007-jde-e1-auto-cdc/spark-pipeline.yml.sample` specification file](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-processing/spark/examples/001-scd2-w-delta/sdp-007-jde-e1-auto-cdc/)

* If not already done so, in a dedicated Shell tab, start the UC server (knowing
  that `~/dev/infra/unitycatalog` is the directory where the
  [Unity Catalog Git repository](https://github.com/unitycatalog/unitycatalog)
  has been cloned and UC has been built and packaged with
  `sbt +clean +compile +package +publishLocal +publishM2`):

```bash
pushd ~/dev/infra/unitycatalog
bin/start-uc-server --port 8081 # Control-C to stop the server
popd
```

* If not already done so, initialize the Unity Catalog with:
  * A `unityxt` (`xt` standing for extended, as that version of the catalog uses
  default storage location in order to support catalog-controlled tables,
  _i.e._, managed tables) catalog with a default storage location (for managed
  tables and managed volumes)
  * A `bronze` schema for the `unityxt` (extended) catalog
  * A `unityxt.bronze.dim_customer` table, as a managed table

```bash
make init-uc-all
```

* Potentially stop the Spark Connect (SC) server (to then start from a cleaner
  state):

```bash
make stop-sc
```

* If not already done so, start the Spark Connect (SC) server, itself connected
  to Unity Catalog (UC):

```bash
make start-sc-w-uc
```

* Check that the Spark Connect (SC) server is running:

```bash
make check-sc
```

* Dry-run the SDP pipeline for the basic examples (`sdp-005-sc-w-uc/` directory):

```bash
make sdp-dry-run-sc-w-uc-examples
```

* Launch the SDP pipeline for the basic examples (`sdp-005-sc-w-uc/` directory):

```bash
make sdp-run-sc-w-uc-examples
```

* Dry-run the SDP pipeline for the JDE E1 datasets (`sdp-006-jde-e1-scd2/` directory):

```bash
make sdp-dry-run-sc-w-uc-jde-e1
```

* Launch the SDP pipeline for the basic examples (`sdp-006-jde-e1-scd2/` directory):

```bash
make sdp-run-sc-w-uc-jde-e1
```

* Dry-run the SDP pipeline for the JDE E1 datasets with only Spark 4.3 (`sdp-007-jde-e1-auto-cdc/` directory):

```bash
make sdp-dry-run-jde-e1-auto-cdc
```
