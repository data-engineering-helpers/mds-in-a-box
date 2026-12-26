# Modern Data Stack (MDS) in a box

## Table of Content (ToC)

* [Modern Data Stack (MDS) in a box](#modern-data-stack-mds-in-a-box)
  * [Table of Content (ToC)](#table-of-content-toc)
  * [Overview](#overview)
  * [References](#references)
  * [Articles](#articles)
    * [Open-Source Spark 4.3, Delta Lake 4.5 &amp; Unity Catalog 0.8 (`AUTO CDC` &amp; JDE E1 SCD2)](#open-source-spark-43-delta-lake-45--unity-catalog-08-auto-cdc--jde-e1-scd2)
    * [SDP Spark Connect Delta Lake and Unity Catalog](#sdp-spark-connect-delta-lake-and-unity-catalog)
    * [Iceberg lakehouse in a box](#iceberg-lakehouse-in-a-box)
    * [The SwirlAI data engineering project](#the-swirlai-data-engineering-project)
  * [Frameworks](#frameworks)
    * [SeaweedFS](#seaweedfs)
    * [PostgreSQL](#postgresql)
    * [DuckDB](#duckdb)
    * [Apache Arraw ecosystem](#apache-arraw-ecosystem)
  * [Alternative frameworks](#alternative-frameworks)
    * [Minio](#minio)
    * [LakeFS](#lakefs)
  * [End\-to\-end projects](#end-to-end-projects)
    * [Unity Catalog playground](#unity-catalog-playground)
    * [Lakehouse at home](#lakehouse-at-home)
    * [OpenLakeForge](#openlakeforge)
    * [SoloLakehouse](#sololakehouse)
    * [Local dbt development](#local-dbt-development)
    * [End\-to\-end restaurant analysis](#end-to-end-restaurant-analysis)
      * [DataBricks \- End\-to\-end restaurant analysis](#databricks---end-to-end-restaurant-analysis)
      * [Medallion \- End\-to\-end restaurant analysis](#medallion---end-to-end-restaurant-analysis)
      * [Data Vault \- End\-to\-end restaurant analysis](#data-vault---end-to-end-restaurant-analysis)
    * [Stratum \- DataBricks dbt with Quality and Governance](#stratum---databricks-dbt-with-quality-and-governance)
    * [Build a Iceberg\-based local open data lakehouse](#build-a-iceberg-based-local-open-data-lakehouse)
    * [Building an End\-to\-end MLOps Project with Databricks](#building-an-end-to-end-mlops-project-with-databricks)
    * [Bike sharing](#bike-sharing)
  * [Car price predictor](#car-price-predictor)

Created by [gh-md-toc](https://github.com/ekalinin/github-markdown-toc.go)

## Overview

[This project](https://github.com/data-engineering-helpers/mds-in-a-box)
intends to gather referential material and to give practical hints
on how to reproduce locally all-in-one modern data stack (MDS).

Among other use cases, we may think of training, onboarding newcomers,
testing/benchmarking some new components (_e.g._, Delta Lake vs Iceberg
vs Hudi), LakeFS.

Even though the members of the GitHub organization may be employed by
some companies, they speak on their personal behalf and do not represent
these companies.

## References

* [Architecture principles for data engineering pipelines on the Modern Data Stack (MDS)](https://github.com/data-engineering-helpers/architecture-principles)
* [Material for the Data platform - Architecture principles](https://github.com/data-engineering-helpers/architecture-principles/blob/main/material/README.md)
* [Material for the Data platform - Declarative pipelines](https://github.com/data-engineering-helpers/declarative-data-pipelines)
* [Material for the Data platform - Data-lakes, data warehouses, data lake-houses](https://github.com/data-engineering-helpers/data-lakehouse)
* [Material for the Data platform - Data life cycle](https://github.com/data-engineering-helpers/data-life-cycle)
* [Material for the Data platform - Data contracts](https://github.com/data-engineering-helpers/data-contracts)
* [Material for the Data platform - Metadata](https://github.com/data-engineering-helpers/metadata)
* [Material for the Data platform - Data quality](https://github.com/data-engineering-helpers/data-quality)
* [Material for the Data platform - Cheat sheets](https://github.com/data-engineering-helpers/ks-cheat-sheets)

## Articles

### Open-Source Spark 4.3, Delta Lake 4.5 & Unity Catalog 0.8 (`AUTO CDC` & JDE E1 SCD2)

* Title: Running Pure Open-Source Spark 4.3, Delta Lake 4.5 & Unity Catalog 0.8 Locally — Lessons from Real-World ERP SCD Type 2
* Author: Denis Arnaud
  ([Denis Arnaud on LinkedIn](https://www.linkedin.com/in/da115/),
  [Denis Arnaud on Medium](https://medium.com/@denis_arnaud))
* [LinkedIn post](https://www.linkedin.com/posts/da115_apachespark-deltalake-unitycatalog-share-7542269357565997058-eEoh/)
* [Medium article — Running Pure Open-Source Spark 4.3, Delta Lake 4.5 & Unity Catalog 0.8 Locally](https://medium.com/@denis_arnaud/running-pure-open-source-spark-4-3-d5c27ac23e89)
* Date: Dec. 2026
* Companion deliverables:
  [`001-scd2-w-delta`](lakehouse-use-cases-w-spark-ecosystem/001-scd2-w-delta/README.md) ·
  [`spark-sdp-auto-cdc-scd2` skill](https://github.com/ai-helpers/ai-skills-curated/tree/main/agents/skills/spark-sdp-auto-cdc-scd2)

### SDP Spark Connect Delta Lake and Unity Catalog

* Title: Building a Local Lakehouse with Spark Declarative Pipelines, Unity Catalog OSS, Delta Lake and DuckDB
* Author:
  * [Pranav Sadagopan on LinkedIn](https://www.linkedin.com/in/pranav-sadagopan/)
  * [Pranav Sadagopan on Medium](https://medium.com/@pranavsadagopan)
* [LinkedIn post](https://www.linkedin.com/feed/update/urn:li:activity:7529711944098856960/)
* [Medium post - Building a Local Lakehouse with SDP, Unity Catalog OSS, Delta Lake and DuckDB](https://medium.com/@pranavsadagopan/building-a-local-lakehouse-with-spark-declarative-pipelines-unity-catalog-oss-delta-lake-and-266f411fe7e4)
* Date: Nov. 2026
* [Git - Companion repository](https://github.com/pranav1699/SDP_UnityCatalog_oss_Deltalake)

### Iceberg lakehouse in a box

* [Polaris blog - Build a local open data lakehouse with k3d Apache Ozone, Apache Polaris and Trino](https://polaris.apache.org/blog/2026/04/04/build-a-local-open-data-lakehouse-with-k3d-apache-ozone-apache-polaris-and-trino/)
* Author: CG Poh
  ([CG Poh on LinkedIn](https://www.linkedin.com/in/cgpoh))

### The SwirlAI data engineering project

* Title: The SwirlAI data engineering project
* Author: Aurimas Griciūnas
  ([Aurimas Griciūnas on LinkedIn](https://www.linkedin.com/in/aurimas-griciunas/),
  [Aurimas Griciūnas on Substck](https://substack.com/@swirlai))
* Date: July 2023
* [Link on Substack](https://www.newsletter.swirlai.com/p/the-swirlai-data-engineering-project)

## Frameworks

### SeaweedFS

* See also
  [GitHub - Data Engineering Helpers - Knowledge Sharing - SeaweedFS](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-storage/seaweedfs/)

### PostgreSQL

* See also
  [GitHub - Data Engineering Helpers - Knowledge Sharing - PostgreSQL](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/db/postgresql/)

### DuckDB

* See also
  [GitHub - Data Engineering Helpers - Knowledge Sharing - DuckDB](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/db/duckdb/)
* [DuckDB blog - MDS in a box](https://duckdb.org/2022/10/12/modern-data-stack-in-a-box.html)
* [DuckDB home page](https://duckdb.org/)
  * [Why DuckDB](https://duckdb.org/why_duckdb)
* [DuckDB project on GitHub](https://github.com/duckdb/duckdb)

### Apache Arraw ecosystem

* Title: The Apache Arrow Ecosystem
* Date: Apr. 2026
* Author: Hoyt Emerson
  ([Hoyt Emerson on LinkedIn](https://www.linkedin.com/in/hoytemerson/),
  [Hoyt Emerson on Substack](https://substack.com/@hoytemerson))
* [Substack post](https://thefulldatastack.substack.com/p/the-apache-arrow-ecosystem)
  * [LinkedIn post](https://www.linkedin.com/posts/hoytemerson_if-you-work-in-data-then-apache-arrow-is-activity-7452374396775821312-05vN/)

## Alternative frameworks

### Minio

* See also
  [GitHub - Data Engineering Helpers - Knowledge Sharing - Minio](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-storage/minio/)

### LakeFS

* [LakeFS blog - Spin up a local data stack](https://lakefs.io/blog/the-docker-everything-bagel-spin-up-a-local-data-stack/)
* See also
  [GitHub - Data Engineering Helpers - Knowledge Sharing - LakeFS](https://github.com/data-engineering-helpers/ks-cheat-sheets/blob/main/data-storage/lakefs/)

## End-to-end projects

### Unity Catalog playground

* [GitHub - Unity Catalog playground](https://github.com/newfront/unitycatalog-playground)

### Lakehouse at home

* [GitHub - Lakehouse at home](https://github.com/lisancao/lakehouse-at-home)
* Author: Lisa N. Cao
  ([Lisa N. Cao on LinkedIn](https://www.linkedin.com/in/lisancao/),
  [Lisa N. Cao on GitHub](https://github.com/lisancao))
* [Medium - Declarative Pipelining in Apache Spark Part 1](https://medium.com/apache-spark/declarative-pipelining-in-apache-spark-part-1-focus-on-your-data-not-your-dags-553a1056d178),
  March 2026

### OpenLakeForge

* [GitHub - OpenLakeForge](https://github.com/malon64/openlakeforge)
* Main contributor: Alexis Metwalli
  ([Alexis Metwalli on LinkedIn](https://www.linkedin.com/in/alexis-metwalli/),
  [Alexis Metwalli on GitHub](https://github.com/malon64))
* [LinkedIn post](https://www.linkedin.com/feed/update/urn:li:activity:7463121583881138177/)

### SoloLakehouse

* [GitHub - SoloLakehouse](https://github.com/Jiahong-Que-9527/SoloLakehouse)
* [LinkedIn post](https://www.linkedin.com/posts/jiahong-que-215428258_dataengineering-platformengineering-lakehouse-share-7455232883318853632-G-_f)

### Local dbt development

* [Medium post - Local dbt development](https://medium.com/doubleverify-engineering/unlocking-efficient-local-development-with-dbt-2b11fb9ab40f)

### End-to-end restaurant analysis

#### DataBricks - End-to-end restaurant analysis

* [YouTube - End-to-end restaurant analysis](https://youtu.be/vy4G86q1rQY)

#### Medallion - End-to-end restaurant analysis

* [GitHub - Medallion - End-to-end restaurant analysis](https://github.com/mdshihabullah/restaurant-chain-lakehouse-analytics)

#### Data Vault - End-to-end restaurant analysis

* [GitHub - Data Vault - End-to-end restaurant analysis](https://github.com/mdshihabullah/restaurant-chain-datavault-lakehouse-analytics)

### Stratum - DataBricks dbt with Quality and Governance

* [GitHub - Stratum](https://github.com/dariazhl/stratum)
* Author: Daria Z.
* [Post on LinkedIn](https://www.linkedin.com/posts/daria-zahaleanu-01a9b6113_github-dariazhlstratum-share-7450205678415011840-gcpd)

### Build a Iceberg-based local open data lakehouse

* Title: Build a local open data lakehouse with k3d, Apache Ozone,
  Apache Polaris and Trino
* Articles:
  * [Medium - Build a local open data lakehouse](https://medium.com/@cyancg/build-a-local-open-data-lakehouse-with-k3d-apache-ozone-apache-polaris-and-trino-cbe3adf8ad57)
    * Date: Apr. 2026
  * [Medium - Deploying Keycloak and Superset](https://medium.com/@cyancg/deploying-keycloak-and-apache-superset-on-k3d-with-sso-2531ee52c658)
* Author: Cheng Guan Poh
  ([Cheng Guan Poh on LinkedIn](https://www.linkedin.com/in/cgpoh/),
  [Cheng Guan Poh on Medium](https://medium.com/@cyancg))
* Overview:

> Spin up a fully integrated, locally-running open data lakehouse on your laptop
> in under 30 minutes using Kubernetes in Docker (k3d), Apache Ozone as S3-compatible
> object storage, Apache Polaris as the Iceberg REST catalog and Trino as
> the SQL query engine. No cloud account required.

### Building an End-to-end MLOps Project with Databricks

* [Medium - Building an End-to-end MLOps Project with Databricks](https://medium.com/marvelous-mlops/building-an-end-to-end-mlops-project-with-databricks-8cd9a85cc3c0)
* Author: Benito Martin
  ([Benito Martin on LinkedIn](https://www.linkedin.com/in/benitomzh/),
  [Benito Martin on  Medium](https://medium.com/@benitomartin))

This blog post details a capstone project using Databricks for MLOps. It covers
the end-to-end process of deploying a machine learning model, from data
preprocessing and feature engineering to model monitoring and continuous
integration/continuous deployment (CI/CD). Key learnings include:

* Databricks for MLOps:  Using Databricks for data preprocessing, feature
  engineering, model training, and deployment.
* Feature Store: Leveraging Databricks Feature Store for consistent feature
  computation.
* MLflow Tracking: Tracking experiments, logging parameters and metrics, and
  ensuring reproducibility.
* Model Serving: Exploring different model serving architectures for efficient
  deployment.
* A/B Testing: Implementing A/B testing for model comparison and
  performance-based routing.
* Databricks Asset Bundles: Managing projects with Infrastructure-as-Code (IaC)
  principles.
* Monitoring and Drift Detection: Setting up model monitoring, tracking metrics,
  and detecting drift.
* CI/CD: Implementing CI/CD workflows for continuous model validation and
  deployment.
* Scalability: Scaling models for production and real-time serving.

### Bike sharing

* [Post on LinkedIn](https://www.linkedin.com/posts/pau-labarta-bajo-4432074b_machinelearning-mlops-realworldml-ugcPost-7265607334830256128-ZkrV/)
  * Authors: Paul Labarta Bajo and Javier Yanzon
    ([Paul Labarta Bajo on LinkedIn](https://www.linkedin.com/in/pau-labarta-bajo-4432074b/),
    [Javier Yanzon on LinkedIn](https://www.linkedin.com/in/javieryanzon/))
* [GitHub - Bike sharing demand predictor](https://github.com/javieryanzon/bike_sharing_demand_predictor)

## Car price predictor

* [Medium - Predicting car prices](https://medium.com/towards-data-engineering/predicting-car-prices-with-fastapi-streamlit-mlflow-kafka-and-debezium-a-practical-7084d5673c0e)
* Author: Stefen Taime
  ([Stefen Taime on LinkedIn](https://www.linkedin.com/in/stefen-taime-829492117/))
* [GitHub - Car price predictor](https://github.com/Stefen-Taime/car-price-predictor)
