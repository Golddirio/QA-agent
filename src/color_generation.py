from datetime import datetime
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI  
from typing import Dict, List
from data.meta_prompts.Filters.Matching.ColorType.meta_prompt import get_color_variation_prompt
from typing import List


load_dotenv()
base_url="https://openrouter.internal.cynapse.ai/api/v1"

# OUTPUT_DIR = "data/generated_prompts"
OUTPUT_DIR = Path("../data/generated_prompts")

class ColorPromptGenerator:
    def __init__(self, model: str = "openai/gpt-4.1"):
        self.client = OpenAI(
            api_key="asasa",
            base_url=base_url
       )
        self.model = model

    def generate_color_variations(
        self,  
        n_variations: int = 6,
        temperature: float = 0.7,
    ) -> Dict[str, List[str]]:
        generator = ColorPromptGenerator()
        color_prompt = get_color_variation_prompt(n_variations=n_variations)
        response = self.client.chat.completions.create(
            model=self.model,
            store=True,
            messages=[{
                "role": "system",
                "content": color_prompt
            }],
            temperature=temperature
        )
        return json.loads(response.choices[0].message.content)
    
    def save_color_prompts(
        self,
        prompts: Dict[str, List[str]],
        output_dir: str
    ) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(output_dir, f"color_prompts_{timestamp}.json")


        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(prompts, f, ensure_ascii=False, indent=2)

        return output_path
    
    def json_to_dict(
        self, 
        json_file_path: str
    ) -> Dict[str, List[str]]:
        file_path = Path(json_file_path)
        dict: Dict[str, List[str]] = json.loads(file_path.read_text())
        return dict
