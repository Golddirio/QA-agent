import os
import json
from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime
from openai import OpenAI  
from typing import Dict, List

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
from data.meta_prompts.Filters.Matching.DetType.meta_prompt import get_final_variation_prompt, get_basic_prompts


load_dotenv()
base_url="https://openrouter.internal.cynapse.ai/api/v1"

# Configuration
INPUT_DIR = Path("../data/meta_prompts/Filters/Matching/DetType/Inputs")
OUTPUT_DIR = Path("../data/generated_prompts/DetType")

class PromptGenerator:
    def __init__(self, model: str = "openai/gpt-4.1"):
        self.client = OpenAI(
            api_key="sdsd", base_url=base_url 
       )
        self.model = model

    def generate_variations(
        self, 
        seed_prompt: str, 
        n_variations: int,
        temperature: float = 0.7,
        use_bef_color_prompts: bool=False
    ) -> Dict[str, List[str]]:
        # prompt = get_final_variation_prompt(seed_prompt, n_variations=n_variations)
        prompt = get_basic_prompts(seed_prompt=seed_prompt)
        response = self.client.chat.completions.create(
            model=self.model,
            store=True,
            messages=[{
                "role": "system",
                "content": prompt
            }],
            temperature=temperature
        )
        return json.loads(response.choices[0].message.content)

    @staticmethod
    def save_prompts(
        prompts: Dict[str, List[str]], 
        seed_prompt: str,
        output_dir: str = OUTPUT_DIR
    ) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(output_dir, f"prompts_{timestamp}.json")

        # flattened_variations = []
        # for prompt in prompts:
        #     variations = [v.strip() for v in prompt.split('\n') if v.strip()]
        #     flattened_variations.extend(variations)
        
        # data = {
        #     "seed_prompt": seed_prompt,
        #     "generated_at": timestamp,
        #     "variations": flattened_variations,
        #     #"total_num_prompts": sum(len(variations) for variations in prompts.values())
        # }
        
        with open(output_path, 'w') as f:
            json.dump(prompts, f, indent=2)
        
        return output_path
    
    def read_txt_to_string(self, filename: str, input_dir: str = INPUT_DIR) -> str:
        file_path = os.path.join(input_dir, filename)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Input file not found: {file_path}")
        if not filename.lower().endswith('.txt'):
            raise ValueError("File must be a .txt file")
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            with open(file_path, 'r', encoding='latin-1') as file:
                return file.read()
        
    def process(
        self,
        input_filename: str = "DetTypes.txt",
        n_variations: int = 6,
        temperature: float = 0.7
    ) -> str:  
        try:
            seed_prompt = self.read_txt_to_string(input_filename)            
            results = self.generate_variations(  
                seed_prompt=seed_prompt,
                n_variations=n_variations,
                temperature=temperature,
                use_bef_color_prompts=False
            )
            saved_path = self.save_prompts(
                prompts=results,
                seed_prompt=seed_prompt,
                output_dir=OUTPUT_DIR  
            )
            return saved_path          
        except FileNotFoundError as e:
            print(f"Error: Input file not found - {str(e)}")
            raise
        except Exception as e:
            print(f"Error during processing: {str(e)}")
            raise
        
    
if __name__ == "__main__":
    generator = PromptGenerator()
    generator.process()

    
   


