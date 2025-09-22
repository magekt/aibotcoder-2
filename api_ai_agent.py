#!/usr/bin/env python3
"""
Fast API-Based AI Coding Agent
=============================
Uses free API services instead of slow local models
"""

import os
import requests
import json
from datetime import datetime
from pathlib import Path

class FastAIAgent:
    def __init__(self):
        # Multiple free API options
        self.apis = {
            "deepseek": {
                "url": "https://api.deepseek.com/v1/chat/completions",
                "key": os.getenv("DEEPSEEK_API_KEY"),
                "model": "deepseek-chat"
            },
            "openrouter": {
                "url": "https://openrouter.ai/api/v1/chat/completions", 
                "key": os.getenv("OPENROUTER_API_KEY"),
                "model": "deepseek/deepseek-r1:free"  # Free model
            },
            "groq": {
                "url": "https://api.groq.com/openai/v1/chat/completions",
                "key": os.getenv("GROQ_API_KEY"),
                "model": "llama-3.3-70b-versatile"
            }
        }
    
    def analyze_with_api(self, provider: str, prompt: str) -> str:
        """Fast API analysis instead of slow local models"""
        api_config = self.apis[provider]
        
        headers = {
            "Authorization": f"Bearer {api_config['key']}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": api_config["model"],
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7
        }
        
        try:
            response = requests.post(
                api_config["url"], 
                headers=headers, 
                json=data, 
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                return f"API Error: {response.status_code}"
                
        except Exception as e:
            return f"Request Error: {str(e)}"
    
    def analyze_project_fast(self, project_path: str) -> dict:
        """Much faster project analysis using APIs"""
        project = Path(project_path)
        
        # Quick structure analysis
        files = list(project.glob("**/*"))
        code_files = [f for f in files if f.suffix in ['.py', '.js', '.ts', '.jsx', '.html', '.css']]
        
        analysis_prompt = f"""
Analyze this project quickly and provide key insights:

Project: {project.name}
Files: {len(files)} total, {len(code_files)} code files
File types: {[f.suffix for f in code_files[:20]]}

Provide:
1. Project type and main technologies
2. Top 3 issues to investigate  
3. Top 3 improvement recommendations
4. Completion score (1-10)

Be specific and actionable.
"""
        
        # Try multiple APIs for speed/reliability
        for provider in ["openrouter", "deepseek", "groq"]:
            if self.apis[provider]["key"]:
                print(f"🚀 Using {provider.upper()} API...")
                result = self.analyze_with_api(provider, analysis_prompt)
                if "Error" not in result:
                    return {
                        "provider": provider,
                        "analysis": result,
                        "timestamp": datetime.now().isoformat()
                    }
        
        return {"error": "No working API keys found"}

# Example usage
if __name__ == "__main__":
    agent = FastAIAgent()
    result = agent.analyze_project_fast(".")
    print(json.dumps(result, indent=2))
