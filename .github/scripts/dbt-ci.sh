#!/usr/bin/env bash
set -euo pipefail

schema=${COFFEE_DBT_CI_SCHEMA:?Set COFFEE_DBT_CI_SCHEMA}
source_schema=${COFFEE_DBT_CI_SOURCE_SCHEMA:-DEV_AIRFLOW_TEST}

if [[ ! "$schema" =~ ^CI_(PR_[0-9]+|MANUAL|LOCAL)_RUN_[0-9]+_[0-9]+$ ]]; then
    echo "Invalid CI schema name: $schema" >&2
    exit 1
fi
if [[ ! "$source_schema" =~ ^[A-Z][A-Z0-9_]*$ ]]; then
    echo "Invalid CI source schema name: $source_schema" >&2
    exit 1
fi

dbt_options=(--project-dir coffee_shop --profiles-dir "${COFFEE_DBT_CI_PROFILES_DIR:-coffee_shop}" --target ci)
run_sql() {
    dbt run-operation "${dbt_options[@]}" --no-write-json --sql "$1"
}

cleanup() {
    local status=$?
    if ! run_sql "DROP SCHEMA COFFEE_SHOP.$schema CASCADE"; then
        echo "Failed to clean up COFFEE_SHOP.$schema" >&2
        if (( status == 0 )); then
            status=1
        fi
    fi
    exit "$status"
}

dbt deps "${dbt_options[@]}"
run_sql "CREATE TRANSIENT SCHEMA COFFEE_SHOP.$schema"
trap cleanup EXIT

for snapshot in CUSTOMERS_SNAPSHOT PRODUCTS_SNAPSHOT; do
    run_sql "CREATE TRANSIENT TABLE COFFEE_SHOP.$schema.$snapshot CLONE COFFEE_SHOP.$source_schema.$snapshot"
done

dbt build "${dbt_options[@]}"
