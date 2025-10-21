from gradio import List

vehicle_type_names = [
    "car",
    "truck",
    "bus",
    "van",
    "motorcycle",
    "bicycle",
    "taxi",
    "other",
    "unknown"
]

detType = [
  "Normal",
  "Person",
  "Text",
  "Illegal_Parking",
  "Overspeeding",
  "Beating_Red_Light",
  "Stopped_On_Road",
  "Illegal_Uturn"
]


def get_final_variation_prompt(seed_prompt: str, n_variations: int) -> str:
    return(
        f"Given the seed prompt:\n\"{seed_prompt}\"\n\n"
        f"Generate {n_variations} diverse natural language rephrasings of this prompt.\n"
        f"Each rephrasing should retain the same sentence structure but substitute the word \"vehicles\" with other synonyms that might refer to a vehicle, \n"
        f"but cannot be confidently categorized into specific known types below: \n"
        f"{', '.join(vehicle_type_names[:-1])}\n" 
        f"and would likely fall under the 'unknown' category.\n" 
        f"All these variations of prompts will be feed into a surveillance system for query.\n"
        f"Return a JSON list where:\n"
        f"  - The key is \" vehicles\"\n"
        f"  - Values are lists of {n_variations} prompt variations, including the seed prompt.\n"
        f"  - Return each variation on a new line.\n"
        f"  - Do not include numbering or bullet points.\n"
    )

def get_basic_prompts(
        seed_prompt: str = "",
        detType: list[str] = detType
):
    return(
        f"Given the seed prompt:\n\"{seed_prompt}\"\n\n"
        f"For each base detection type in {detType}, replace the phrase \"normal events\" in the seed prompt with a natural language version of the detection type.\n"
        f"Guidelines for the replacement:\n"
        f"- Convert underscores (_) or camel case to space-separated lowercase words.\n"
        f"- Make the replacement plural if it improves sentence naturalness (e.g., 'person' → 'persons').\n"
        f"- Do not include the word 'event' in the replacement unless the original detection type was 'Normal'.\n"
        f"- Preserve the original sentence structure apart from the replacement.\n"
        f"Return a JSON dictionary where:\n"
        f"  - Keys are detection types (e.g., 'Person', 'Illegal_Parking')\n"
        f"  - Values are a list containing the substituted prompt\n"
        f"  - Each output should be on a new line\n"
        f"  - Do not include bullet points or numbering\n"

    ) 