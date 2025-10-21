import json
from typing import Dict, List

supported_veh_type = [
    "Car",
    "Truck",
    "Bus",
    "Van",
    "Motorcycle",
    "Bicycle",
    "Taxi",
    "Other",
    "Unknown"
]



def get_veh_type_variation_prompt(
        supported_veh_type: List[str] = supported_veh_type,  
        n_variations: int = 5
    ) -> List[str]:
    return (
        f"Generate {n_variations} natural language variations for each vehicle type in {supported_veh_type} including:\n"
        f"Synonyms and related vehicle types (e.g., lorry for truck, cab for taxi)\n"
        f"Common misspellings or typos\n"
        f"Informal terms or slang (e.g., 'big rig' for truck)\n"
        f"Descriptive phrases (e.g., 'small van', 'city bus', 'sports car')\n"
        f"Regional or brand-specific terms if relevant (e.g., 'ute' for truck in Australia)\n"
        f"Variations should be reasonably common and understandable\n"
        f"If the vehicle type is 'Unknown', the variations should not overlap with any of the below types:\n"
        f"{', '.join(supported_veh_type[:-1])}\n"
        f"Keep the output as a list of strings, one per variation.\n"
        f"Return each variation on a new line.\n"
        f"Do not include any numbering or bullet points.\n"
        f"Return the result as a JSON-style dictionary with each vehicle type as a key, and its list of variations as the value.\n"
        f"In the variations, include the original type itself.\n"
        f"Do not include any explanations or extra formatting.\n"

    )

def get_final_variation_prompt_without_change_sentence_structure(seed_prompt: str, vehType_variations: Dict[str, List[str]], n_variations: int) -> List[str]:
    return(
        f"Given the seed prompt:\n\"{seed_prompt}\"\n\n"
        f"For each base vehicle type, use its associated vehicle type variations in place of the original vehicle type in the seed prompt.\n"
        f"Do not change sentence structure.\n"
        f"Vehicle type variations:\n"
        f"{json.dumps(vehType_variations, indent=2)}\n\n"
        f"Return a JSON dictionary where:\n"
        f"  - Keys are base vehicle types (e.g., 'Car', 'Truck')\n"
        f"  - Values are lists of prompt variations for that vehicle type\n"
        f"  - Return each variation on a new line.\n"
        f"  - Do not include numbering or bullet points\n"
    )

def get_basic_query(
        supported_veh_type: List[str] = supported_veh_type,  
        seed_prompt: str = ""
    ) -> List[str]:
     return (
        f"Given the seed prompt:\n\"{seed_prompt}\"\n\n"
        f"For each base vehicle type in {supported_veh_type[:-2]}, use it in place of the original vehicle type in the seed prompt.\n"
        f"Do not change sentence structure.\n"
        f"Return a JSON dictionary where:\n"
        f"  - Keys are base vehicle types (e.g., 'Car', 'Truck')\n"
        f"  - Values are the list containing the subsituted prompt for that vehicle type\n"
        f"  - Return each variation on a new line.\n"
        f"  - Do not include numbering or bullet points\n"
    )