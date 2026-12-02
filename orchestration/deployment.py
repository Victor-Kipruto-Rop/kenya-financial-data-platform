"""Create a Prefect deployment with a daily schedule when Prefect is available."""

from src.common.config import FAKER_SEED


def main() -> None:
    try:
        from prefect.deployments.runner import RunnerDeployment
    except ImportError as exc:
        raise RuntimeError("Install the orchestration extra: pip install -e '.[orchestration]'") from exc

    from orchestration.flows.pipeline import financial_full_initial_load

    deployment = RunnerDeployment.from_flow(
        flow=financial_full_initial_load,
        name="financial-daily-initial-load",
        parameters={"count": 1000, "seed": FAKER_SEED},
        cron="0 2 * * *",
        timezone="Africa/Nairobi",
    )
    print(deployment)


if __name__ == "__main__":
    main()
