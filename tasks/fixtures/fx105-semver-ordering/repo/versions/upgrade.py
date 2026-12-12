from versions.semver import Version


def latest(versions: list[str]) -> str:
    return max(versions, key=Version)


def needs_upgrade(installed: str, available: list[str]) -> bool:
    return bool(available) and Version(latest(available)) > Version(installed)
