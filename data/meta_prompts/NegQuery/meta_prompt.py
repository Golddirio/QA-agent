from typing import Dict, List
db_schema_enums_categorized = {
    "Detection.DetectionType": {
        "Normal": 0,
        "Person": 1,
        "Text": 3,
        "Illegal Parking": 4,
        "Overspeeding": 5,
        "Beating Red Light": 7,
        "Stopped On Road": 8,
        "Illegal Uturn": 10,
    },
    "Detection.VType": {
        "Car": 0,
        "Truck": 1,
        "Bus": 2,
        "Van": 3,
        "Motorcycle": 4,
        "Bicycle": 5,
        "Taxi": 6,
        "Other": 7,
        "Unknown": 8,
    },
    "Detection.VColor": {
        "White": 0,
        "Black": 1,
        "Gray": 2,
        "Silver": 3,
        "Blue": 4,
        "Red": 5,
        "Brown": 6,
        "Green": 7,
        "Yellow": 8,
        "Orange": 9,
        "Beige": 10,
        "Gold": 11,
        "Maroon": 12,
        "Purple": 13,
        "Pink": 14,
        "Unclassified": -1,
    },
    "LocationId": {
        "Admiralty Road": 1,
        "Wyoming Townsquare": 2,
        "Ayalon Highway": 3,
        "Jalan Bukit Merah": 4,
        "Friant Road": 5,
        "Ayer Rajah": 6,
        "Tuas Expressway": 7,
    },
}


def get_negative_query(n: int) -> Dict[str,List[str]]:
    return f"""
        You are testing a traffic surveillance system backed by MongoDB with the following schema:

        - Detection.DetectionType: {list(db_schema_enums_categorized["Detection.DetectionType"].keys())}
        - Detection.VType: {list(db_schema_enums_categorized["Detection.VType"].keys())}
        - Detection.VColor: {list(db_schema_enums_categorized["Detection.VColor"].keys())}
        - LocationId: {list(db_schema_enums_categorized["LocationId"].keys())}

        Please generate {n} **natural-language user queries** that will likely **not return any results** when used as search input.

        The negative results should arise because of one or more of the following reasons:
        - The vehicle **color** is not recognized (e.g., "holographic", "transparent", "invisible").
        - The **vehicle type** is not in the allowed list (e.g., "hovercraft", "spaceship", "unicorn cart").
        - The **date** is in the **future** (e.g., the year 2035 or 2050).
        - The query contains **contradictory logic** (e.g., vehicle is both parked and speeding at once).
        - The **location** is not in the allowed list.
        - The condition is **impossible** (e.g., vehicle leaves before it enters).

        Avoid using rare but valid values like "Beige" or "Gold" for colors, since those are mapped internally and may return matches.

        Output only {n} natural-sounding user queries.
        Return the result as a JSON-style dictionary with "negative query" as a key, and the variations as the value.
        """



