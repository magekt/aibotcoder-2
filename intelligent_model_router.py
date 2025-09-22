#!/usr/bin/env python3
"""
Intelligent Model Router - Ultimate AI Coder
Advanced task-to-model routing with performance optimization
Inspired by routing patterns from v0, Cursor, Devin, and other top tools
"""

import asyncio
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import logging
import json

class TaskComplexity(Enum):
    SIMPLE = "simple"
    MEDIUM = "medium"
    COMPLEX = "complex"
    CRITICAL = "critical"

class ModelType(Enum):
    CODING = "coding"
    ANALYSIS = "analysis"
    REASONING = "reasoning"
    GENERAL = "general"

@dataclass
class TaskClassification:
    """Result of task classification"""
    task_type: str
    complexity: TaskComplexity
    estimated_tokens: int
    priority: int
    requires_context: bool
    model_preference: ModelType

@dataclass
class ModelPerformance:
    """Model performance metrics"""
    model_name: str
    avg_response_time: float
    success_rate: float
    quality_score: float
    token_efficiency: float
    last_used: float
    total_requests: int
    error_count: int

@dataclass
class ModelSelection:
    """Model selection result"""
    selected_model: str
    confidence: float
    fallback_models: List[str]
    reasoning: str
    estimated_cost: float

class TaskComplexityAnalyzer:
    """Analyzes task complexity like advanced AI tools"""

    def __init__(self):
        self.complexity_indicators = {
            TaskComplexity.SIMPLE: {
                'keywords': ['simple', 'basic', 'quick', 'small', 'fix typo', 'add comment'],
                'max_tokens': 1000,
                'patterns': ['single file', 'one function', 'simple change']
            },
            TaskComplexity.MEDIUM: {
                'keywords': ['implement', 'create', 'modify', 'refactor', 'update'],
                'max_tokens': 4000,
                'patterns': ['multiple files', 'new feature', 'integration']
            },
            TaskComplexity.COMPLEX: {
                'keywords': ['architecture', 'design', 'complex', 'system', 'framework'],
                'max_tokens': 8000,
                'patterns': ['entire module', 'system design', 'complex logic']
            },
            TaskComplexity.CRITICAL: {
                'keywords': ['critical', 'security', 'performance', 'production', 'emergency'],
                'max_tokens': 12000,
                'patterns': ['critical bug', 'security issue', 'production problem']
            }
        }

    def analyze_complexity(self, task_description: str, context: Dict) -> TaskComplexity:
        """Analyze task complexity"""
        task_lower = task_description.lower()
        scores = {}

        for complexity, indicators in self.complexity_indicators.items():
            score = 0

            # Keyword matching
            keyword_matches = sum(1 for keyword in indicators['keywords'] if keyword in task_lower)
            score += keyword_matches * 2

            # Pattern matching
            pattern_matches = sum(1 for pattern in indicators['patterns'] if pattern in task_lower)
            score += pattern_matches * 3

            # Context-based scoring
            if context.get('total_files', 0) > 50:
                if complexity in [TaskComplexity.COMPLEX, TaskComplexity.CRITICAL]:
                    score += 2

            scores[complexity] = score

        # Return complexity with highest score
        if max(scores.values()) == 0:
            return TaskComplexity.MEDIUM  # Default

        return max(scores.keys(), key=scores.get)

    def estimate_tokens(self, task_description: str, complexity: TaskComplexity) -> int:
        """Estimate token requirement"""
        base_tokens = len(task_description.split()) * 2  # Rough estimate

        multipliers = {
            TaskComplexity.SIMPLE: 1.5,
            TaskComplexity.MEDIUM: 3.0,
            TaskComplexity.COMPLEX: 5.0,
            TaskComplexity.CRITICAL: 8.0
        }

        return int(base_tokens * multipliers[complexity])

class ModelPerformanceTracker:
    """Tracks model performance like production AI systems"""

    def __init__(self):
        self.performance_data: Dict[str, ModelPerformance] = {}
        self.logger = logging.getLogger(__name__)

    def record_request(self, model_name: str, response_time: float, success: bool, quality_score: float = 0.0):
        """Record model performance data"""
        if model_name not in self.performance_data:
            self.performance_data[model_name] = ModelPerformance(
                model_name=model_name,
                avg_response_time=0.0,
                success_rate=0.0,
                quality_score=0.0,
                token_efficiency=0.0,
                last_used=0.0,
                total_requests=0,
                error_count=0
            )

        perf = self.performance_data[model_name]
        perf.total_requests += 1

        # Update averages
        perf.avg_response_time = ((perf.avg_response_time * (perf.total_requests - 1)) + response_time) / perf.total_requests

        if success:
            perf.quality_score = ((perf.quality_score * (perf.total_requests - 1)) + quality_score) / perf.total_requests
        else:
            perf.error_count += 1

        perf.success_rate = (perf.total_requests - perf.error_count) / perf.total_requests
        perf.last_used = time.time()

    def get_best_model_for_task(self, task_type: str, complexity: TaskComplexity) -> Optional[str]:
        """Get best performing model for task type"""
        if not self.performance_data:
            return None

        # Score models based on performance
        scored_models = []
        for model_name, perf in self.performance_data.items():
            if perf.total_requests < 3:  # Need minimum data
                continue

            # Calculate composite score
            score = (
                perf.success_rate * 0.4 +
                perf.quality_score / 10.0 * 0.4 +
                (1.0 / (perf.avg_response_time + 1)) * 0.2
            )

            scored_models.append((model_name, score))

        if not scored_models:
            return None

        # Return best performing model
        scored_models.sort(key=lambda x: x[1], reverse=True)
        return scored_models[0][0]

    def get_performance_report(self) -> Dict:
        """Get comprehensive performance report"""
        report = {}
        for model_name, perf in self.performance_data.items():
            report[model_name] = {
                'avg_response_time': round(perf.avg_response_time, 2),
                'success_rate': round(perf.success_rate, 2),
                'quality_score': round(perf.quality_score, 2),
                'total_requests': perf.total_requests,
                'error_count': perf.error_count
            }
        return report

class LoadBalancer:
    """Load balances requests across models"""

    def __init__(self):
        self.active_requests: Dict[str, int] = {}
        self.max_concurrent = 3  # Max concurrent requests per model

    def can_handle_request(self, model_name: str) -> bool:
        """Check if model can handle additional request"""
        current_load = self.active_requests.get(model_name, 0)
        return current_load < self.max_concurrent

    def start_request(self, model_name: str):
        """Mark request as started"""
        self.active_requests[model_name] = self.active_requests.get(model_name, 0) + 1

    def finish_request(self, model_name: str):
        """Mark request as finished"""
        if model_name in self.active_requests:
            self.active_requests[model_name] -= 1
            if self.active_requests[model_name] <= 0:
                del self.active_requests[model_name]

    def get_least_loaded_model(self, available_models: List[str]) -> Optional[str]:
        """Get least loaded available model"""
        loadable_models = [model for model in available_models if self.can_handle_request(model)]

        if not loadable_models:
            return None

        # Return model with lowest current load
        return min(loadable_models, key=lambda m: self.active_requests.get(m, 0))

class IntelligentModelRouter:
    """Main intelligent model routing system"""

    def __init__(self, config):
        self.config = config
        self.complexity_analyzer = TaskComplexityAnalyzer()
        self.performance_tracker = ModelPerformanceTracker()
        self.load_balancer = LoadBalancer()
        self.logger = logging.getLogger(__name__)

        # Model definitions inspired by top tools
        self.model_definitions = {
            "deepseek-coder:1.3b": {
                "type": ModelType.CODING,
                "max_tokens": 4096,
                "specialties": ["python", "javascript", "typescript", "debugging"],
                "cost_per_token": 0.0001
            },
            "mistral:latest": {
                "type": ModelType.ANALYSIS,
                "max_tokens": 8192,
                "specialties": ["analysis", "documentation", "architecture"],
                "cost_per_token": 0.0002
            },
            "deepseek-r1:8b": {
                "type": ModelType.REASONING,
                "max_tokens": 8192,
                "specialties": ["complex_reasoning", "planning", "strategy"],
                "cost_per_token": 0.0003
            }
        }

    async def initialize(self) -> bool:
        """Initialize the model router"""
        try:
            # Load performance history if available
            await self._load_performance_history()
            self.logger.info("Intelligent Model Router initialized")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize model router: {e}")
            return False

    async def select_model(self, task_description: str, context: Dict) -> ModelSelection:
        """Select optimal model for task"""
        try:
            # Step 1: Classify task
            classification = await self._classify_task(task_description, context)

            # Step 2: Get candidate models
            candidates = self._get_candidate_models(classification)

            # Step 3: Apply performance-based filtering
            performance_filtered = self._apply_performance_filtering(candidates, classification)

            # Step 4: Apply load balancing
            final_selection = self._apply_load_balancing(performance_filtered)

            # Step 5: Create selection result
            return ModelSelection(
                selected_model=final_selection["model"],
                confidence=final_selection["confidence"],
                fallback_models=final_selection["fallbacks"],
                reasoning=final_selection["reasoning"],
                estimated_cost=final_selection["cost"]
            )

        except Exception as e:
            self.logger.error(f"Model selection failed: {e}")
            # Return default fallback
            return ModelSelection(
                selected_model="deepseek-coder:1.3b",
                confidence=0.5,
                fallback_models=["mistral:latest"],
                reasoning="Fallback due to selection error",
                estimated_cost=0.01
            )

    async def _classify_task(self, task_description: str, context: Dict) -> TaskClassification:
        """Classify the task comprehensively"""
        # Analyze complexity
        complexity = self.complexity_analyzer.analyze_complexity(task_description, context)

        # Estimate tokens
        estimated_tokens = self.complexity_analyzer.estimate_tokens(task_description, complexity)

        # Determine task type
        task_type = self._determine_task_type(task_description)

        # Determine model preference
        model_preference = self._determine_model_preference(task_type, complexity)

        return TaskClassification(
            task_type=task_type,
            complexity=complexity,
            estimated_tokens=estimated_tokens,
            priority=self._calculate_priority(complexity, task_type),
            requires_context=self._requires_context(task_description),
            model_preference=model_preference
        )

    def _determine_task_type(self, task_description: str) -> str:
        """Determine specific task type"""
        task_lower = task_description.lower()

        task_types = {
            'code_generation': ['create', 'generate', 'write', 'implement', 'build'],
            'bug_fixing': ['fix', 'debug', 'error', 'issue', 'problem'],
            'refactoring': ['refactor', 'improve', 'optimize', 'clean', 'restructure'],
            'analysis': ['analyze', 'review', 'assess', 'examine', 'evaluate'],
            'documentation': ['document', 'comment', 'explain', 'describe'],
            'testing': ['test', 'unit test', 'integration test', 'coverage']
        }

        for task_type, keywords in task_types.items():
            if any(keyword in task_lower for keyword in keywords):
                return task_type

        return 'general'

    def _determine_model_preference(self, task_type: str, complexity: TaskComplexity) -> ModelType:
        """Determine preferred model type"""
        coding_tasks = ['code_generation', 'bug_fixing', 'refactoring', 'testing']
        analysis_tasks = ['analysis', 'documentation']

        if task_type in coding_tasks:
            return ModelType.CODING
        elif task_type in analysis_tasks:
            return ModelType.ANALYSIS
        elif complexity == TaskComplexity.CRITICAL:
            return ModelType.REASONING
        else:
            return ModelType.GENERAL

    def _calculate_priority(self, complexity: TaskComplexity, task_type: str) -> int:
        """Calculate task priority"""
        base_priority = {
            TaskComplexity.SIMPLE: 3,
            TaskComplexity.MEDIUM: 5,
            TaskComplexity.COMPLEX: 7,
            TaskComplexity.CRITICAL: 10
        }

        priority = base_priority[complexity]

        # Adjust for task type
        if task_type == 'bug_fixing':
            priority += 2
        elif task_type == 'testing':
            priority += 1

        return min(priority, 10)

    def _requires_context(self, task_description: str) -> bool:
        """Determine if task requires project context"""
        context_indicators = [
            'project', 'file', 'class', 'function', 'existing',
            'current', 'modify', 'update', 'refactor', 'integrate'
        ]

        task_lower = task_description.lower()
        return any(indicator in task_lower for indicator in context_indicators)

    def _get_candidate_models(self, classification: TaskClassification) -> List[str]:
        """Get candidate models based on classification"""
        candidates = []

        # Filter by model type preference
        for model_name, model_info in self.model_definitions.items():
            if model_info["type"] == classification.model_preference:
                candidates.append(model_name)
            elif classification.model_preference == ModelType.GENERAL:
                candidates.append(model_name)

        # Filter by token requirements
        candidates = [
            model for model in candidates
            if self.model_definitions[model]["max_tokens"] >= classification.estimated_tokens
        ]

        # Ensure we have fallbacks
        if not candidates:
            candidates = list(self.model_definitions.keys())

        return candidates

    def _apply_performance_filtering(self, candidates: List[str], classification: TaskClassification) -> List[str]:
        """Apply performance-based filtering"""
        # Get best performing model if we have data
        best_model = self.performance_tracker.get_best_model_for_task(
            classification.task_type, classification.complexity
        )

        if best_model and best_model in candidates:
            # Prioritize best performing model
            candidates = [best_model] + [m for m in candidates if m != best_model]

        return candidates

    def _apply_load_balancing(self, candidates: List[str]) -> Dict:
        """Apply load balancing and create final selection"""
        # Get least loaded model
        selected_model = self.load_balancer.get_least_loaded_model(candidates)

        if not selected_model:
            selected_model = candidates[0] if candidates else "deepseek-coder:1.3b"

        # Calculate confidence based on performance data
        confidence = 0.8  # Default confidence
        if selected_model in self.performance_tracker.performance_data:
            perf = self.performance_tracker.performance_data[selected_model]
            confidence = min(0.95, perf.success_rate * 0.7 + 0.3)

        # Prepare fallbacks
        fallbacks = [m for m in candidates if m != selected_model][:2]

        # Estimate cost
        estimated_cost = self.model_definitions.get(selected_model, {}).get("cost_per_token", 0.0001) * 1000

        return {
            "model": selected_model,
            "confidence": confidence,
            "fallbacks": fallbacks,
            "reasoning": f"Selected based on task type and load balancing",
            "cost": estimated_cost
        }

    async def _load_performance_history(self):
        """Load performance history from storage"""
        try:
            # This would load from a persistent store
            # For now, we'll skip this implementation
            pass
        except Exception as e:
            self.logger.warning(f"Could not load performance history: {e}")

    def record_model_performance(self, model_name: str, response_time: float, success: bool, quality_score: float = 0.0):
        """Record model performance for future routing decisions"""
        self.performance_tracker.record_request(model_name, response_time, success, quality_score)

    def is_healthy(self) -> bool:
        """Check if router is healthy"""
        return True  # Add actual health checks

    def get_router_status(self) -> Dict:
        """Get router status and performance data"""
        return {
            "performance_data": self.performance_tracker.get_performance_report(),
            "active_requests": dict(self.load_balancer.active_requests),
            "available_models": list(self.model_definitions.keys())
        }
