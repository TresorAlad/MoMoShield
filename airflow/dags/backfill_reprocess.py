from __future__ import annotations

from datetime import date, datetime

from airflow.decorators import dag, task
from airflow.models.param import Param
from airflow.operators.empty import EmptyOperator

default_args = {"owner": "momoshield", "retries": 1}


@dag(
    dag_id="backfill_reprocess",
    default_args=default_args,
    schedule=None,
    start_date=datetime(2024, 1, 1),
    catchup=False,
    params={
        "start_date": Param(
            "2026-11-14",
            type="string",
            description="Premier jour (ISO), inclus.",
        ),
        "end_date": Param(
            date.today().isoformat(),
            type="string",
            description="Dernier jour (ISO), inclus — par défaut aujourd'hui.",
        ),
    },
    tags=["momoshield", "backfill"],
)
def backfill_reprocess():
    start = EmptyOperator(task_id="start")

    @task()
    def reprocess(**context) -> dict:
        from momoshield.batch.bronze_loader import consolidate_range

        params = context["params"]
        return consolidate_range(params["start_date"], params["end_date"])

    start >> reprocess()


backfill_reprocess()