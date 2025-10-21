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
from data.meta_prompts.NegQuery.meta_prompt import get_negative_query


load_dotenv()
base_url="https://openrouter.internal.cynapse.ai/api/v1"

OUTPUT_DIR = "data/generated_prompts/NegQuery"

class PromptGenerator:
    def __init__(self, model: str = "openai/gpt-4.1"):
        self.client = OpenAI(
            api_key="sdsd", base_url=base_url 
       )
        self.model = model

    def generate_variations(
        self, 
        n_variations: int,
        temperature: float = 0.7,
    ) -> Dict[str, List[str]]:
        prompt = get_negative_query(n=n_variations)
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
        prompts: Dict[str,List[str]], 
        output_dir: str = OUTPUT_DIR
    ) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(output_dir, f"prompts_{timestamp}.json")
        with open(output_path, 'w') as f:
            json.dump(prompts, f, indent=2)
        
        return output_path
        
    def process(
        self,
        n_variations: int = 6,
        temperature: float = 0.7
    ) -> str:  
        try:       
            results = self.generate_variations(  
                n_variations=n_variations,
                temperature=temperature
            )
            saved_path = self.save_prompts(
                prompts=results,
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

    
   


