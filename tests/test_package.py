import pilot_to_production_gates


def test_package_exposes_version() -> None:
    assert pilot_to_production_gates.__version__.startswith("0.")
