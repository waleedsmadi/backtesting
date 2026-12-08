
INDICATORS = {}


def register_indicator(indicator_class):

    name = indicator_class.name

    if not name:

        raise ValueError(
            "Indicator must have a name."
        )

    if name in INDICATORS:

        raise ValueError(
            f"Indicator already registered: {name}"
        )

    INDICATORS[name] = indicator_class

    return indicator_class


def get_indicator(name):

    if name not in INDICATORS:

        raise ValueError(
            f"Unknown indicator: {name}"
        )

    return INDICATORS[name]


def list_indicators():

    return list(INDICATORS.keys())
