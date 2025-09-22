#!/usr/bin/env python3
"""
Intelligent Task Router for Local LLM Integration
Routes tasks to appropriate models based on task classification
"""

import re
import json
import asyncio
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import subprocess
import requests

class TaskType(Enum):
    CODING = "coding"
    DOCUMENTATION = "documentation"
    ANALYSIS = "analysis"
    TESTING = "testing"
    OPTIMIZATION = "optimization"
    ERROR_FIXING = "error_fixing"

class ModelType(Enum):
    DEEPSEEK_CODER = "deepseek-coder:1.3b"
    MISTRAL = "mistral:latest"
    DEEPSEEK_R1 = "deepseek-r1:8b"

@dataclass
class TaskClassificationResult:
    task_type: TaskType
    confidence: float
    keywords_matched: List[str]
    recommended_model: ModelType

class TaskClassifier:
    """Classifies tasks based on content analysis"""

    def __init__(self):
        self.classification_rules = {
            TaskType.CODING: [
                "write code", "implement", "function", "class", "method",
                "algorithm", "bug fix", "refactor", "code review",
                "syntax error", "import", "def ", "class "
            ],
            TaskType.DOCUMENTATION: [
                "document", "readme", "comments", "docstring", "explain",
                "describe", "overview", "summary", "guide", "tutorial"
            ],
            TaskType.ANALYSIS: [
                "analyze", "review", "assess", "evaluate", "examine",
                "architecture", "structure", "pattern", "design"
            ],
            TaskType.TESTING: [
                "test", "unit test", "integration test", "pytest",
                "assert", "mock", "coverage", "quality assurance"
            ],
            TaskType.OPTIMIZATION: [
                "optimize", "performance", "speed up", "efficiency",
                "memory", "faster", "improve", "bottleneck"
            ],
            TaskType.ERROR_FIXING: [
                "error", "exception", "debug", "fix", "traceback",
                "crash", "failure", "issue", "problem"
            ]
        }

        self.model_mapping = {
            TaskType.CODING: ModelType.DEEPSEEK_CODER,
            TaskType.DOCUMENTATION: ModelType.MISTRAL,
            TaskType.ANALYSIS: ModelType.MISTRAL,
            TaskType.TESTING: ModelType.DEEPSEEK_CODER,
            TaskType.OPTIMIZATION: ModelType.DEEPSEEK_CODER,
            TaskType.ERROR_FIXING: ModelType.DEEPSEEK_CODER
        }

    def classify_task_type(self, user_input: str) -> TaskClassificationResult:
        """Determine task type from user input"""
        input_lower = user_input.lower()
        scores = {}
        matched_keywords = {}

        for task_type, keywords in self.classification_rules.items():
            score = 0
            matches = []
            for keyword in keywords:
                if keyword in input_lower:
                    score += 1
                    matches.append(keyword)
            scores[task_type] = score / len(keywords)  # Normalize
            matched_keywords[task_type] = matches

        # Find best match
        best_task = max(scores.keys(), key=lambda k: scores[k])
        confidence = scores[best_task]

        # Default to CODING if confidence is too low
        if confidence < 0.1:
            best_task = TaskType.CODING
            confidence = 0.5

        return TaskClassificationResult(
            task_type=best_task,
            confidence=confidence,
            keywords_matched=matched_keywords[best_task],
            recommended_model=self.model_mapping[best_task]
        )

class ModelSelector:
    """Selects optimal model based on task and availability"""

    def __init__(self):
        self.model_capabilities = {
            ModelType.DEEPSEEK_CODER: {
                "max_tokens": 4096,
                "specializations": ["coding", "debugging", "optimization"],
                "response_time": "fast"
            },
            ModelType.MISTRAL: {
                "max_tokens": 8192,
                "specializations": ["analysis", "documentation", "reasoning"],
                "response_time": "medium"
            },
            ModelType.DEEPSEEK_R1: {
                "max_tokens": 8192,
                "specializations": ["reasoning", "complex_analysis"],
                "response_time": "slow"
            }
        }

    def select_optimal_model(self, task_type: TaskType, context_length: int = 0) -> ModelType:
        """Select best model for task considering context length"""
        recommended = {
            TaskType.CODING: ModelType.DEEPSEEK_CODER,
            TaskType.DOCUMENTATION: ModelType.MISTRAL,
            TaskType.ANALYSIS: ModelType.MISTRAL,
            TaskType.TESTING: ModelType.DEEPSEEK_CODER,
            TaskType.OPTIMIZATION: ModelType.DEEPSEEK_CODER,
            TaskType.ERROR_FIXING: ModelType.DEEPSEEK_CODER
        }

        selected = recommended.get(task_type, ModelType.DEEPSEEK_CODER)

        # Check if context fits in model's token limit
        model_info = self.model_capabilities[selected]
        if context_length > model_info["max_tokens"] * 0.8:  # 80% buffer
            # Switch to model with larger context window
            selected = ModelType.MISTRAL if selected == ModelType.DEEPSEEK_CODER else selected

        return selected

class LoadBalancer:
    """Manages load balancing across available models"""

    def __init__(self):
        self.model_loads = {model: 0 for model in ModelType}
        self.model_health = {model: True for model in ModelType}

    def get_least_loaded_model(self, preferred_models: List[ModelType]) -> Optional[ModelType]:
        """Get the least loaded model from preferred list"""
        available = [m for m in preferred_models if self.model_health[m]]
        if not available:
            return None

        return min(available, key=lambda m: self.model_loads[m])

    def update_model_load(self, model: ModelType, load_delta: int):
        """Update model load tracking"""
        self.model_loads[model] += load_delta
        if self.model_loads[model] < 0:
            self.model_loads[model] = 0

class FallbackManager:
    """Manages fallback strategies when models fail"""

    def __init__(self):
        self.fallback_chain = [
            ModelType.DEEPSEEK_CODER,
            ModelType.MISTRAL,
            ModelType.DEEPSEEK_R1
        ]
        self.api_fallback = {
            "openrouter": "https://openrouter.ai/api/v1/chat/completions",
            "groq": "https://api.groq.com/openai/v1/chat/completions",
            "deepseek": "https://api.deepseek.com/v1/chat/completions"
        }

    async def execute_with_fallback(self, task: str, primary_model: ModelType) -> Dict:
        """Execute task with fallback mechanism"""
        # Try primary model first
        try:
            result = await self._execute_ollama_request(task, primary_model)
            if result:
                return {"success": True, "result": result, "model_used": primary_model.value}
        except Exception as e:
            print(f"Primary model {primary_model.value} failed: {e}")

        # Try other Ollama models
        for fallback_model in self.fallback_chain:
            if fallback_model != primary_model:
                try:
                    result = await self._execute_ollama_request(task, fallback_model)
                    if result:
                        return {"success": True, "result": result, "model_used": fallback_model.value}
                except Exception:
                    continue

        # Fall back to API services
        for service, url in self.api_fallback.items():
            try:
                result = await self._execute_api_request(task, service, url)
                if result:
                    return {"success": True, "result": result, "model_used": f"{service}_api"}
            except Exception:
                continue

        return {"success": False, "error": "All models and APIs failed"}

    async def _execute_ollama_request(self, task: str, model: ModelType) -> Optional[str]:
        """Execute request to Ollama model"""
        try:
            response = requests.post(
                "http://localhost:11434/api/generate",
                json={"model": model.value, "prompt": task, "stream": False},
                timeout=30
            )
            if response.status_code == 200:
                return response.json().get("response")
        except Exception as e:
            raise Exception(f"Ollama request failed: {e}")
        return None

    async def _execute_api_request(self, task: str, service: str, url: str) -> Optional[str]:
        """Execute request to external API"""
        # Implementation would include API key handling and request formatting
        pass

    def handle_model_failure(self, model_name: str, error: str):
        """Handle model failure and update health status"""
        print(f"Model {model_name} failed with error: {error}")
        # Could implement circuit breaker pattern here

# Main Task Router Class
class IntelligentTaskRouter:
    """Main class that orchestrates task routing"""

    def __init__(self):
        self.classifier = TaskClassifier()
        self.selector = ModelSelector()
        self.load_balancer = LoadBalancer()
        self.fallback_manager = FallbackManager()

    async def route_task(self, user_input: str, context: str = "") -> Dict:
        """Route task to appropriate model"""
        # Classify the task
        classification = self.classifier.classify_task_type(user_input)

        # Select optimal model
        context_length = len(context.split())
        optimal_model = self.selector.select_optimal_model(
            classification.task_type, context_length
        )

        # Consider load balancing
        final_model = self.load_balancer.get_least_loaded_model([optimal_model])
        if not final_model:
            final_model = optimal_model

        # Update load
        self.load_balancer.update_model_load(final_model, 1)

        try:
            # Execute with fallback
            full_prompt = f"{context}\n\n{user_input}" if context else user_input
            result = await self.fallback_manager.execute_with_fallback(
                full_prompt, final_model
            )

            return {
                "task_classification": {
                    "type": classification.task_type.value,
                    "confidence": classification.confidence,
                    "keywords": classification.keywords_matched
                },
                "model_selection": {
                    "recommended": optimal_model.value,
                    "selected": final_model.value,
                    "reason": "load_balanced"
                },
                "execution_result": result
            }

        finally:
            # Reduce load after completion
            self.load_balancer.update_model_load(final_model, -1)

async def main():
    """Example usage"""
    router = IntelligentTaskRouter()

    test_tasks = [
        "Fix this Python syntax error in my code",
        "Write documentation for this function",
        "Analyze the architecture of this project",
        "Create unit tests for this class",
        "Optimize this algorithm for better performance"
    ]

    for task in test_tasks:
        print(f"\nTask: {task}")
        result = await router.route_task(task)
        print(f"Classification: {result['task_classification']['type']}")
        print(f"Model: {result['model_selection']['selected']}")
        print(f"Success: {result['execution_result']['success']}")

if __name__ == "__main__":
    asyncio.run(main())
