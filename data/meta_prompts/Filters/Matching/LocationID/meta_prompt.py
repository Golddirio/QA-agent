
location_names = [
  "Admiralty_Road",
  "Wyoming_Townsquare",
  "Ayalon_Highway",
  "Jalan_Bukit_Merah",
  "Friant_Road",
  "Ayer_Rajah",
  "Tuas_Expressway"
]


def get_basic_prompts(
        seed_prompt: str = "",
        location_names: list[str] = location_names
):
    return(
        f"Given the seed prompt:\n\"{seed_prompt}\"\n\n"
        f"For each base location name in {location_names}, replace the road name in the seed prompt with a natural language version of other names in the list.\n"
        f"Guidelines for the replacement:\n"
        f"- Convert underscores (_) or camel case to space-separated lowercase words.\n"
        f"- Preserve the original sentence structure apart from the replacement.\n"
        f"Return a JSON dictionary where:\n"
        f"  - Keys are location names\n"
        f"  - Values are a list containing the substituted prompt\n"
        f"  - Each output should be on a new line\n"
        f"  - Do not include bullet points or numbering\n"

    ) 