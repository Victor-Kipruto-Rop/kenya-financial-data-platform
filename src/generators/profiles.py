from dataclasses import dataclass


@dataclass(frozen=True)
class GenerationProfile:
    name: str
    anomaly_rate: float


PROFILES = {
    "clean": GenerationProfile("clean", 0.0),
    "realistic": GenerationProfile("realistic", 0.03),
    "anomaly": GenerationProfile("anomaly", 0.15),
}


def get_profile(name: str) -> GenerationProfile:
    try:
        return PROFILES[name]
    except KeyError as exc:
        raise ValueError(f"Unknown generation profile: {name}") from exc
