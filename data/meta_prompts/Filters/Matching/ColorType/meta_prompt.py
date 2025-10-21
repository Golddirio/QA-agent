import json
from typing import Dict, List

supported_colors = [
    "white",
    "black",
    "gray",
    "silver",
    "blue",
    "red",
    "brown",
    "green",
    "yellow",
    "orange",
    "beige",
    "gold",
    "maroon",
    "purple",
    "pink",
    "unclassified"
]

target_color = supported_colors[15]


def get_color_variation_prompt(
        supported_colors: List[str] = supported_colors, 
        target_colors: List[str] = supported_colors, 
        n_variations: int = 5
    ) -> List[str]:
    return (
        f"Generate {n_variations} natural language variations for each color in {target_colors} including:\n"
        f"Synonyms and related shades (e.g., crimson, scarlet for red)\n"
        f"Common misspellings or typos\n"
        f"Informal terms or slang (e.g., 'fire truck red', 'sky blue')\n"
        f"Descriptive phrases (e.g., 'light red', 'deep crimson', 'kind of blue')\n"
        f"Regional or brand-specific terms if relevant\n"
        f"Variations of color should not be so uncommon\n"
        f"If the color is unclassified, the variations of colors should not be categorized under any of the below colors:\n"
        f"{', '.join(supported_colors[:-1])}\n"
        f"Keep the output as a list of strings, one per variation.\n"
        f"Return each variation on a new line.\n"
        f"Do not include any numbering or bullet points.\n"
        f"Return the result as a JSON-style dictionary with each color as a key, and its list of variations as the value.\n"
        f"In the variations, include itself.\n"
        f"Do not include any explanations or extra formatting.\n"
    )

def get_basic_prompts(
        seed_prompt: str = "",
        supported_colors: List[str] = supported_colors,
):
    return(
        f"Given the seed prompt:\n\"{seed_prompt}\"\n\n"
        f"For each base color in {supported_colors[:-1]}, use it in place of the color variable in the seed prompt.\n"
        f"Do not change sentence structure.\n"
        f"Return a JSON dictionary where:\n"
        f"  - Keys are base colors (e.g., 'red', 'blue')\n"
        f"  - Values are the list containing the prompt for that color\n"
        f"  - Return each variation on a new line.\n"
        f"  - Do not include numbering or bullet points\n"

    )

def get_final_variation_prompt(seed_prompt: str, colors_variations: Dict[str, List[str]], n_variations: int) -> List[str]:
    return(
        f"Given the seed prompt:\n\"{seed_prompt}\"\n\n"
        f"Generate {n_variations} diverse natural language rephrasings of this prompt for each color listed below.\n"
        f"For each base color, use its associated color variations in place of the original color in the seed prompt.\n"
        f"Color variations:\n"
        f"{json.dumps(colors_variations, indent=2)}\n\n"
        f"All these variations of prompts will be feed into a surveillance system for query.\n"
        f"Given this context, vary the sentence style to include:\n"
        f"Formal and informal language\n"
        f"Polite, demanding and casual tone\n"
        f"Spelling/grammar mistakes or typos\n"
        f"Short and long phrasings\n"
        f"Do not include any numbering or bullet points.\n"
        f"Return a JSON dictionary where:\n"
        f"  - Keys are base colors (e.g., 'red', 'blue')\n"
        f"  - Values are lists of {n_variations} prompt variations for that color\n"
        f"  - Return each variation on a new line.\n"
        f"  - Do not include numbering or bullet points\n"
    )

def get_final_variation_prompt_without_change_sentence_structure(seed_prompt: str, colors_variations: Dict[str, List[str]], n_variations: int) -> List[str]:
    return(
        f"Given the seed prompt:\n\"{seed_prompt}\"\n\n"
        f"For each base color, use its associated color variations in place of the original color in the seed prompt.\n"
        f"Do not change sentence structure.\n"
        f"Color variations:\n"
        f"{json.dumps(colors_variations, indent=2)}\n\n"
        f"Return a JSON dictionary where:\n"
        f"  - Keys are base colors (e.g., 'red', 'blue')\n"
        f"  - Values are lists of prompt variations for that color\n"
        f"  - Return each variation on a new line.\n"
        f"  - Do not include numbering or bullet points\n"
    )


