labels = [
    "Chicago",
    "Seattle Aquarium",
    "Point Defiance Zoo & Aquarium",
    "Oregon Zoo",
    "Oregon Coast Aquarium",
    "Monterey Bay Aquarium",
    "Aquarium of the Pacific",
    "SeaWorld San Diego",
    "Detroit Zoo",
    "Cincinnati Zoo",
    "New York Aquarium",
    "Georgia Aquarium",
    "Minnesota Zoo",
    "Pittsburgh Zoo & Aquarium",
]

def load_flight_time():
    # including drive
    flight_time = [
        0,
        5,
        5.5,
        5,
        7.5,
        7,
        5.5,
        5,
        3.5,
        2,
        3,
        2.5,
        2.5,
        2.5
    ]

    # TODO: not including drive
    flight_cost = [
        0,
        160,
        160,
        150,
        160,
        160,
        210,
        160,
        130,
        130,
        130,
        150,
        130,
        160
    ]

    assert len(flight_time) == len(flight_cost)
    return flight_time, flight_cost