#!/usr/bin/env python3
"""
Advanced API-Based AI Coding Agent v2.0
======================================

Enterprise-grade AI coding agent with improved architecture, comprehensive error handling,
rate limiting, caching, and advanced analysis capabilities.
"""

import os
import sys
import json
import time
import argparse
import asyncio
import aiohttp
import aiofiles
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor
import logging
from functools import wraps
import hashlib
import pickle
from urllib.parse import urlparse
import traceback
import signal

# Advanced logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ai_agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    WHITE = '\033[97m'
    DIM = '\033[2m'

def print_colored(message: str, color: str = Colors.ENDC, dim: bool = False):
    """Enhanced colored printing with dimming option"""
    color_code = Colors.DIM + color if dim else color
    print(f"{color_code}{message}{Colors.ENDC}")

def timing_decorator(func):
    """Decorator to measure execution time"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        duration = time.time() - start
        print_colored(f"⏱️  {func.__name__} completed in {duration:.2f}s", Colors.DIM)
        return result
    return wrapper

@dataclass
class APIProvider:
    """Enhanced API provider configuration"""
    name: str
    url: str
    key_env: str
    models: Dict[str, str]
    format: str = "openai"
    headers_extra: Optional[Dict[str, str]] = None
    rate_limit_per_minute: int = 60
    max_tokens: int = 4000
    timeout: int = 60
    retry_attempts: int = 3
    supports_streaming: bool = True

@dataclass  
class AnalysisResult:
    """Structured analysis result"""
    role: str
    content: str
    provider: str
    model: str
    timestamp: datetime
    tokens_used: Optional[int] = None
    duration: Optional[float] = None
    confidence: Optional[float] = None

class RateLimiter:
    """Advanced rate limiter with sliding window"""
    
    def __init__(self, max_requests: int = 60, window_minutes: int = 1):
        self.max_requests = max_requests
        self.window_seconds = window_minutes * 60
        self.requests = []
        
    def can_proceed(self) -> bool:
        """Check if request can proceed"""
        now = time.time()
        # Remove old requests
        self.requests = [req_time for req_time in self.requests 
                        if now - req_time < self.window_seconds]
        
        if len(self.requests) >= self.max_requests:
            return False
            
        self.requests.append(now)
        return True
    
    def wait_time(self) -> float:
        """Calculate wait time until next request can proceed"""
        if not self.requests:
            return 0
        oldest_request = min(self.requests)
        return max(0, self.window_seconds - (time.time() - oldest_request))

class SmartCache:
    """Intelligent caching system for API responses"""
    
    def __init__(self, cache_dir: str = ".ai_cache", ttl_hours: int = 24):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.ttl_seconds = ttl_hours * 3600
        
    def _get_cache_key(self, prompt: str, model: str) -> str:
        """Generate cache key from prompt and model"""
        content = f"{prompt}:{model}"
        return hashlib.sha256(content.encode()).hexdigest()
    
    def get(self, prompt: str, model: str) -> Optional[str]:
        """Get cached response if valid"""
        cache_key = self._get_cache_key(prompt, model)
        cache_file = self.cache_dir / f"{cache_key}.pkl"
        
        try:
            if cache_file.exists():
                with open(cache_file, 'rb') as f:
                    data = pickle.load(f)
                    
                if time.time() - data['timestamp'] < self.ttl_seconds:
                    logger.info(f"Cache hit for {model}")
                    return data['content']
                else:
                    cache_file.unlink()  # Remove expired cache
                    
        except Exception as e:
            logger.warning(f"Cache read error: {e}")
            
        return None
    
    def set(self, prompt: str, model: str, content: str):
        """Cache response"""
        cache_key = self._get_cache_key(prompt, model)
        cache_file = self.cache_dir / f"{cache_key}.pkl"
        
        try:
            with open(cache_file, 'wb') as f:
                pickle.dump({
                    'content': content,
                    'timestamp': time.time()
                }, f)
                
        except Exception as e:
            logger.warning(f"Cache write error: {e}")

class EnhancedAPIConfig:
    """Advanced API configuration with modern providers"""
    
    def __init__(self):
        self.providers = {
            "openrouter": APIProvider(
                name="OpenRouter (Multi-Model Hub)",
                url="https://openrouter.ai/api/v1/chat/completions",
                key_env="OPENROUTER_API_KEY",
                models={
                    "architect": "deepseek/deepseek-r1:free",
                    "coder": "google/gemma-2-27b-it:free",
                    "reviewer": "anthropic/claude-3-haiku:beta",
                    "optimizer": "meta-llama/llama-3.1-70b-instruct:free"
                },
                headers_extra={"HTTP-Referer": "http://localhost:3000"},
                rate_limit_per_minute=100
            ),
            
            "deepseek": APIProvider(
                name="DeepSeek (Reasoning Specialist)",
                url="https://api.deepseek.com/v1/chat/completions", 
                key_env="DEEPSEEK_API_KEY",
                models={
                    "architect": "deepseek-reasoner",
                    "coder": "deepseek-coder",
                    "reviewer": "deepseek-reasoner",
                    "optimizer": "deepseek-coder"
                },
                rate_limit_per_minute=50
            ),
            
            "groq": APIProvider(
                name="Groq (Ultra Fast Inference)",
                url="https://api.groq.com/openai/v1/chat/completions",
                key_env="GROQ_API_KEY",
                models={
                    "architect": "llama-3.3-70b-versatile", 
                    "coder": "deepseek-r1-distill-llama-70b",
                    "reviewer": "llama-3.1-70b-versatile",
                    "optimizer": "llama-3.1-8b-instant"
                },
                rate_limit_per_minute=30
            ),
            
            "gemini": APIProvider(
                name="Google Gemini (High Throughput)",
                url="https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                key_env="GEMINI_API_KEY",
                models={
                    "architect": "gemini-2.0-flash-exp",
                    "coder": "gemini-1.5-pro-002",
                    "reviewer": "gemini-2.0-flash-exp", 
                    "optimizer": "gemini-1.5-flash-002"
                },
                format="gemini",
                rate_limit_per_minute=60
            ),
            
            "claude": APIProvider(
                name="Anthropic Claude (Reasoning Expert)",
                url="https://api.anthropic.com/v1/messages",
                key_env="ANTHROPIC_API_KEY",
                models={
                    "architect": "claude-3-5-sonnet-20241022",
                    "coder": "claude-3-5-sonnet-20241022", 
                    "reviewer": "claude-3-5-sonnet-20241022",
                    "optimizer": "claude-3-haiku-20240307"
                },
                format="anthropic",
                rate_limit_per_minute=50,
                max_tokens=8000
            )
        }
        
        # Initialize rate limiters
        self.rate_limiters = {
            provider: RateLimiter(config.rate_limit_per_minute)
            for provider, config in self.providers.items()
        }
        
        # Check available providers
        self.available_providers = self._discover_providers()
    
    def _discover_providers(self) -> List[str]:
        """Discover available API providers"""
        available = []
        
        for provider, config in self.providers.items():
            api_key = os.getenv(config.key_env)
            if api_key:
                available.append(provider)
                print_colored(f"✅ {config.name} - Available", Colors.OKGREEN)
            else:
                print_colored(f"⚠️  {config.name} - Missing {config.key_env}", Colors.WARNING, dim=True)
        
        if not available:
            print_colored("\n❌ No API keys found! Set at least one:", Colors.FAIL)
            for provider, config in self.providers.items():
                print_colored(f"   export {config.key_env}='your_key'", Colors.WARNING)
        
        return available

class ModelSelector:
    """Smart model selection based on task complexity and performance"""
    
    def __init__(self, config: EnhancedAPIConfig):
        self.config = config
        self.performance_metrics = {}
        
    def select_optimal_model(self, task_type: str, complexity: str) -> Tuple[str, str]:
        """Select best provider and model based on historical performance"""
        # Default to first available provider and its first model
        for provider in self.config.available_providers:
            api_provider = self.config.providers[provider]
            model = api_provider.models.get(task_type, list(api_provider.models.values())[0])
            return provider, model
        
        raise Exception("No suitable model found")

class LoadBalancer:
    """Load balancing across available API providers"""
    
    def __init__(self, config: EnhancedAPIConfig):
        self.config = config
        self.current_loads = {}
        
    async def get_next_provider(self) -> str:
        """Get next available provider using least-loaded algorithm"""
        # Initialize loads if empty
        if not self.current_loads:
            for provider in self.config.available_providers:
                self.current_loads[provider] = 0
        
        # Find provider with least load
        min_load_provider = min(
            self.current_loads,
            key=lambda p: self.current_loads[p]
        )
        
        # Increment load for selected provider
        self.current_loads[min_load_provider] += 1
        
        return min_load_provider

class BatchProcessor:
    """Process multiple files in optimized batches"""
    def __init__(self, max_batch_size: int = 5):
        self.max_batch_size = max_batch_size
        self.batch_queue = []
        
    async def add_to_batch(self, file_path: Path, content: str) -> None:
        self.batch_queue.append((file_path, content))
        if len(self.batch_queue) >= self.max_batch_size:
            await self.process_batch()
    
    async def process_batch(self) -> List[Dict]:
        if not self.batch_queue:
            return []
            
        # Process files in batch
        batch = self.batch_queue[:self.max_batch_size]
        self.batch_queue = self.batch_queue[self.max_batch_size:]
        
        # Implement batch processing logic
        results = []
        # ...implementation...
        
        return results

# Update AdvancedAIInterface to use batch processing
class AdvancedAIInterface:
    """Advanced AI interface with async support, caching, and intelligent routing"""
    
    def __init__(self, cache_enabled: bool = True):
        self.config = EnhancedAPIConfig()
        self.cache = SmartCache() if cache_enabled else None
        self.model_selector = ModelSelector(self.config)
        self.load_balancer = LoadBalancer(self.config)
        self.session: Optional[aiohttp.ClientSession] = None
        self.batch_processor = BatchProcessor()
        
        if not self.config.available_providers:
            sys.exit(1)
    
    async def __aenter__(self):
        """Async context manager entry"""
        connector = aiohttp.TCPConnector(limit=10, limit_per_host=5)
        timeout = aiohttp.ClientTimeout(total=120)
        self.session = aiohttp.ClientSession(connector=connector, timeout=timeout)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    def select_optimal_provider(self, role: str, complexity: str = "medium") -> str:
        """Intelligently select the best provider for the task"""
        # Provider preferences by role and complexity
        preferences = {
            "architect": {
                "high": ["claude", "deepseek", "openrouter"],
                "medium": ["deepseek", "groq", "openrouter"], 
                "low": ["groq", "gemini", "openrouter"]
            },
            "coder": {
                "high": ["deepseek", "claude", "openrouter"],
                "medium": ["groq", "deepseek", "gemini"],
                "low": ["groq", "gemini", "openrouter"]
            },
            "reviewer": {
                "high": ["claude", "deepseek", "openrouter"],
                "medium": ["claude", "groq", "gemini"],
                "low": ["groq", "gemini", "openrouter"]
            }
        }
        
        preferred_providers = preferences.get(role, {}).get(complexity, self.config.available_providers)
        
        # Find first available preferred provider
        for provider in preferred_providers:
            if (provider in self.config.available_providers and 
                self.config.rate_limiters[provider].can_proceed()):
                return provider
        
        # Fallback to any available provider
        for provider in self.config.available_providers:
            if self.config.rate_limiters[provider].can_proceed():
                return provider
        
        # If all rate limited, return provider with shortest wait
        min_wait_provider = min(
            self.config.available_providers,
            key=lambda p: self.config.rate_limiters[p].wait_time()
        )
        
        wait_time = self.config.rate_limiters[min_wait_provider].wait_time()
        if wait_time > 0:
            print_colored(f"⏳ Rate limited. Waiting {wait_time:.1f}s...", Colors.WARNING)
            time.sleep(wait_time)
        
        return min_wait_provider
    
    async def make_api_call_async(self, provider: str, role: str, prompt: str, 
                                show_thinking: bool = True) -> AnalysisResult:
        """Async API call with comprehensive error handling"""
        start_time = time.time()
        provider_config = self.config.providers[provider]
        api_key = os.getenv(provider_config.key_env)
        model = provider_config.models.get(role, provider_config.models["coder"])
        
        # Check cache first
        if self.cache:
            cached_response = self.cache.get(prompt, model)
            if cached_response:
                print_colored(f"💾 Using cached response for {model}", Colors.OKCYAN, dim=True)
                return AnalysisResult(
                    role=role,
                    content=cached_response,
                    provider=provider,
                    model=model,
                    timestamp=datetime.now(),
                    duration=0.1
                )
        
        if show_thinking:
            print_colored(f"🧠 {role.title()} AI ({provider_config.name}) analyzing...", Colors.OKCYAN)
        
        try:
            if provider_config.format == "gemini":
                response = await self._call_gemini_api(provider_config, api_key, model, prompt)
            elif provider_config.format == "anthropic":
                response = await self._call_anthropic_api(provider_config, api_key, model, prompt)
            else:
                response = await self._call_openai_format_api(provider_config, api_key, model, role, prompt)
            
            duration = time.time() - start_time
            
            # Cache successful response
            if self.cache and response:
                self.cache.set(prompt, model, response)
            
            if show_thinking:
                print_colored(f"✅ {role.title()} analysis complete ({duration:.2f}s)", Colors.OKGREEN)
            
            return AnalysisResult(
                role=role,
                content=response,
                provider=provider,
                model=model,
                timestamp=datetime.now(),
                duration=duration
            )
            
        except Exception as e:
            error_msg = f"API Error ({provider}): {str(e)}"
            logger.error(f"{error_msg}\n{traceback.format_exc()}")
            print_colored(error_msg, Colors.FAIL)
            
            return AnalysisResult(
                role=role,
                content=error_msg,
                provider=provider,
                model=model,
                timestamp=datetime.now(),
                duration=time.time() - start_time
            )
    
    async def _call_openai_format_api(self, provider_config: APIProvider, api_key: str, 
                                    model: str, role: str, prompt: str) -> str:
        """Enhanced OpenAI format API call"""
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        if provider_config.headers_extra:
            headers.update(provider_config.headers_extra)
        
        system_prompts = {
            "architect": "You are a senior software architect with 15+ years of experience. Provide detailed, strategic insights focusing on scalability, maintainability, and best practices.",
            "coder": "You are an expert software developer. Write clean, efficient, well-documented code following current best practices and design patterns.",
            "reviewer": "You are a thorough code reviewer. Identify bugs, security issues, performance problems, and suggest specific improvements.",
            "optimizer": "You are a performance optimization expert. Focus on efficiency, speed, and resource utilization improvements."
        }
        
        data = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompts.get(role, system_prompts["coder"])},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": provider_config.max_tokens,
            "top_p": 0.9
        }
        
        async with self.session.post(provider_config.url, headers=headers, json=data) as response:
            if response.status == 200:
                result = await response.json()
                return result["choices"][0]["message"]["content"]
            else:
                error_text = await response.text()
                raise Exception(f"HTTP {response.status}: {error_text}")
    
    async def _call_gemini_api(self, provider_config: APIProvider, api_key: str, 
                             model: str, prompt: str) -> str:
        """Enhanced Gemini API call"""
        url = provider_config.url.format(model=model) + f"?key={api_key}"
        
        data = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": provider_config.max_tokens,
                "topP": 0.9
            },
            "safetySettings": [
                {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"}
            ]
        }
        
        async with self.session.post(url, json=data) as response:
            if response.status == 200:
                result = await response.json()
                return result["candidates"][0]["content"]["parts"][0]["text"]
            else:
                error_text = await response.text()
                raise Exception(f"HTTP {response.status}: {error_text}")
    
    async def _call_anthropic_api(self, provider_config: APIProvider, api_key: str,
                                model: str, prompt: str) -> str:
        """Enhanced Anthropic Claude API call"""
        headers = {
            "x-api-key": api_key,
            "content-type": "application/json",
            "anthropic-version": "2023-06-01"
        }
        
        data = {
            "model": model,
            "max_tokens": provider_config.max_tokens,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.7
        }
        
        async with self.session.post(provider_config.url, headers=headers, json=data) as response:
            if response.status == 200:
                result = await response.json()
                return result["content"][0]["text"]
            else:
                error_text = await response.text()
                raise Exception(f"HTTP {response.status}: {error_text}")

class IntelligentProjectAnalyzer:
    """Advanced project analyzer with AI-powered insights"""
    
    def __init__(self, project_path: str):
        self.project_path = Path(project_path).resolve()
        self.ai_interface: Optional[AdvancedAIInterface] = None
        
        if not self.project_path.exists():
            raise ValueError(f"Project path does not exist: {self.project_path}")
        
        # Enhanced file type detection
        self.code_extensions = {
            '.py': 'Python', '.js': 'JavaScript', '.ts': 'TypeScript',
            '.jsx': 'React', '.tsx': 'React TypeScript', '.vue': 'Vue.js',
            '.html': 'HTML', '.css': 'CSS', '.scss': 'SASS', '.less': 'LESS',
            '.java': 'Java', '.cs': 'C#', '.cpp': 'C++', '.c': 'C',
            '.go': 'Go', '.rs': 'Rust', '.php': 'PHP', '.rb': 'Ruby',
            '.swift': 'Swift', '.kt': 'Kotlin', '.dart': 'Dart',
            '.sql': 'SQL', '.sh': 'Shell', '.yaml': 'YAML', '.json': 'JSON'
        }
        
        self.config_patterns = {
            'package.json': 'Node.js Project',
            'requirements.txt': 'Python Dependencies',
            'Pipfile': 'Python Pipenv',
            'poetry.lock': 'Python Poetry',
            'Cargo.toml': 'Rust Project',
            'go.mod': 'Go Module',
            'pom.xml': 'Maven Project',
            'build.gradle': 'Gradle Project',
            'Dockerfile': 'Docker Configuration',
            'docker-compose.yml': 'Docker Compose',
            '.github/workflows': 'GitHub Actions',
            'Makefile': 'Make Build System'
        }
    
    @timing_decorator
    def analyze_project_structure(self) -> Dict[str, Any]:
        """Advanced project structure analysis"""
        print_colored(f"📊 Analyzing project structure: {self.project_path.name}", Colors.HEADER)
        
        excluded_dirs = {
            '.git', '.svn', '.hg',  # VCS
            'node_modules', '__pycache__', '.pytest_cache',  # Dependencies/Cache
            '.next', '.nuxt', 'build', 'dist', 'target',  # Build outputs
            'venv', 'env', '.env', 'virtualenv',  # Virtual environments
            '.vscode', '.idea', '*.egg-info'  # IDE/Tool files
        }
        
        analysis = {
            'project_name': self.project_path.name,
            'scan_timestamp': datetime.now().isoformat(),
            'total_files': 0,
            'total_size_mb': 0,
            'file_types': {},
            'language_stats': {},
            'config_files': {},
            'directory_structure': {},
            'complexity_metrics': {},
            'detected_frameworks': [],
            'potential_issues': []
        }
        
        try:
            for item in self.project_path.rglob("*"):
                # Skip excluded directories
                if any(excluded in str(item) for excluded in excluded_dirs):
                    continue
                
                if item.is_file():
                    try:
                        file_size = item.stat().st_size
                        analysis['total_files'] += 1
                        analysis['total_size_mb'] += file_size / (1024 * 1024)
                        
                        # Analyze file extension
                        ext = item.suffix.lower()
                        analysis['file_types'][ext] = analysis['file_types'].get(ext, 0) + 1
                        
                        # Language detection
                        if ext in self.code_extensions:
                            lang = self.code_extensions[ext]
                            if lang not in analysis['language_stats']:
                                analysis['language_stats'][lang] = {'files': 0, 'size_mb': 0}
                            analysis['language_stats'][lang]['files'] += 1
                            analysis['language_stats'][lang]['size_mb'] += file_size / (1024 * 1024)
                        
                        # Configuration file detection
                        for pattern, description in self.config_patterns.items():
                            if pattern in str(item.relative_to(self.project_path)):
                                analysis['config_files'][pattern] = {
                                    'description': description,
                                    'path': str(item.relative_to(self.project_path))
                                }
                        
                        # Framework detection
                        if item.name == 'package.json':
                            analysis['detected_frameworks'].extend(self._detect_js_frameworks(item))
                        elif item.name == 'requirements.txt':
                            analysis['detected_frameworks'].extend(self._detect_python_frameworks(item))
                    
                    except (OSError, PermissionError) as e:
                        logger.warning(f"Could not analyze {item}: {e}")
            
            # Calculate complexity metrics
            analysis['complexity_metrics'] = self._calculate_complexity_metrics(analysis)
            
            # Detect potential issues
            analysis['potential_issues'] = self._detect_potential_issues(analysis)
            
            print_colored(f"✅ Analyzed {analysis['total_files']} files ({analysis['total_size_mb']:.2f} MB)", Colors.OKGREEN)
            
        except Exception as e:
            logger.error(f"Error during project analysis: {e}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _detect_js_frameworks(self, package_json_path: Path) -> List[str]:
        """Detect JavaScript frameworks from package.json"""
        frameworks = []
        try:
            with open(package_json_path, 'r') as f:
                package_data = json.load(f)
                
            dependencies = {**package_data.get('dependencies', {}), 
                          **package_data.get('devDependencies', {})}
            
            framework_indicators = {
                'react': 'React',
                'vue': 'Vue.js', 
                'angular': 'Angular',
                'svelte': 'Svelte',
                'next': 'Next.js',
                'nuxt': 'Nuxt.js',
                'express': 'Express.js',
                'fastify': 'Fastify',
                'gatsby': 'Gatsby'
            }
            
            for dep, framework in framework_indicators.items():
                if any(dep in key.lower() for key in dependencies.keys()):
                    frameworks.append(framework)
                    
        except Exception as e:
            logger.warning(f"Could not parse package.json: {e}")
        
        return frameworks
    
    def _detect_python_frameworks(self, requirements_path: Path) -> List[str]:
        """Detect Python frameworks from requirements.txt"""
        frameworks = []
        try:
            with open(requirements_path, 'r') as f:
                content = f.read().lower()
                
            framework_indicators = {
                'django': 'Django',
                'flask': 'Flask', 
                'fastapi': 'FastAPI',
                'tornado': 'Tornado',
                'pyramid': 'Pyramid',
                'bottle': 'Bottle',
                'streamlit': 'Streamlit',
                'dash': 'Plotly Dash'
            }
            
            for indicator, framework in framework_indicators.items():
                if indicator in content:
                    frameworks.append(framework)
                    
        except Exception as e:
            logger.warning(f"Could not parse requirements.txt: {e}")
        
        return frameworks
    
    def _calculate_complexity_metrics(self, analysis: Dict) -> Dict:
        """Calculate project complexity metrics"""
        metrics = {}
        
        total_files = analysis['total_files']
        total_size = analysis['total_size_mb']
        
        # File diversity (number of different file types)
        metrics['file_diversity'] = len(analysis['file_types'])
        
        # Language diversity
        metrics['language_count'] = len(analysis['language_stats'])
        
        # Average file size
        metrics['avg_file_size_kb'] = (total_size * 1024) / total_files if total_files > 0 else 0
        
        # Configuration complexity (number of config files)
        metrics['config_complexity'] = len(analysis['config_files'])
        
        # Project size category
        if total_files < 50:
            metrics['size_category'] = 'Small'
        elif total_files < 200:
            metrics['size_category'] = 'Medium'
        elif total_files < 1000:
            metrics['size_category'] = 'Large'
        else:
            metrics['size_category'] = 'Enterprise'
        
        return metrics
    
    def _detect_potential_issues(self, analysis: Dict) -> List[str]:
        """Detect potential project issues"""
        issues = []
        
        # Large files
        if analysis['complexity_metrics']['avg_file_size_kb'] > 100:
            issues.append("Large average file size detected - consider refactoring")
        
        # Missing documentation
        has_readme = any('readme' in str(path).lower() 
                        for path in analysis['config_files'].keys())
        if not has_readme:
            issues.append("No README file found")
        
        # Missing version control
        if '.git' not in str(analysis.get('directory_structure', {})):
            issues.append("No version control detected")
        
        # Too many languages
        if analysis['complexity_metrics']['language_count'] > 5:
            issues.append("High language diversity - consider consolidation")
        
        # No build configuration for large projects
        total_files = analysis['total_files']
        has_build_config = any(config in analysis['config_files'] 
                              for config in ['Makefile', 'Dockerfile', 'package.json'])
        
        if total_files > 100 and not has_build_config:
            issues.append("Large project without build configuration")
        
        return issues
    
    async def comprehensive_ai_analysis(self, complexity: str = "medium") -> Dict[str, Any]:
        """Comprehensive multi-AI analysis"""
        print_colored("🚀 Advanced Multi-AI Analysis Starting...", Colors.HEADER)
        
        structure = self.analyze_project_structure()
        if 'error' in structure:
            return structure
        
        # Get code samples for AI analysis
        code_samples = await self._get_intelligent_code_samples()
        
        results = {
            'timestamp': datetime.now().isoformat(),
            'project_structure': structure,
            'code_samples_count': len(code_samples),
            'ai_analyses': {},
            'summary': {},
            'recommendations': []
        }
        
        async with AdvancedAIInterface() as ai:
            self.ai_interface = ai
            
            # Concurrent AI analyses
            analysis_tasks = []
            
            # 1. Architecture Analysis
            arch_task = self._architecture_analysis(ai, structure, code_samples, complexity)
            analysis_tasks.append(('architecture', arch_task))
            
            # 2. Code Quality Review
            quality_task = self._code_quality_analysis(ai, code_samples, complexity)
            analysis_tasks.append(('code_quality', quality_task))
            
            # 3. Security Analysis
            security_task = self._security_analysis(ai, code_samples, complexity)
            analysis_tasks.append(('security', security_task))
            
            # 4. Performance Analysis
            performance_task = self._performance_analysis(ai, code_samples, complexity)
            analysis_tasks.append(('performance', performance_task))
            
            # 5. Best Practices Review
            practices_task = self._best_practices_analysis(ai, structure, code_samples, complexity)
            analysis_tasks.append(('best_practices', practices_task))
            
            # Execute all analyses concurrently
            print_colored("🔄 Running parallel AI analyses...", Colors.OKCYAN)
            
            for analysis_name, task in analysis_tasks:
                try:
                    result = await task
                    results['ai_analyses'][analysis_name] = asdict(result)
                    print_colored(f"✅ {analysis_name.replace('_', ' ').title()} complete", Colors.OKGREEN)
                except Exception as e:
                    logger.error(f"Analysis {analysis_name} failed: {e}")
                    results['ai_analyses'][analysis_name] = {
                        'error': str(e),
                        'timestamp': datetime.now().isoformat()
                    }
            
            # Generate comprehensive summary
            results['summary'] = await self._generate_summary(ai, results)
            
            # Generate prioritized recommendations
            results['recommendations'] = await self._generate_recommendations(ai, results)
        
        return results
    
    async def _get_intelligent_code_samples(self, max_files: int = 8) -> Dict[str, str]:
        """Intelligently select code samples for analysis"""
        print_colored("🔍 Selecting representative code samples...", Colors.OKCYAN)
        
        code_files = []
        
        # Collect all code files with metadata
        for ext in self.code_extensions.keys():
            files = list(self.project_path.glob(f"**/*{ext}"))
            for file_path in files:
                try:
                    if file_path.stat().st_size < 100_000:  # Skip very large files
                        code_files.append({
                            'path': file_path,
                            'ext': ext,
                            'size': file_path.stat().st_size,
                            'modified': file_path.stat().st_mtime
                        })
                except (OSError, PermissionError):
                    continue
        
        # Intelligent file selection strategy
        selected_files = []
        
        # 1. Priority files (main entry points)
        priority_patterns = ['main.', 'index.', 'app.', '__init__.', 'server.']
        priority_files = [f for f in code_files 
                         if any(pattern in f['path'].name.lower() 
                               for pattern in priority_patterns)]
        selected_files.extend(priority_files[:2])
        
        # 2. Recently modified files
        recent_files = sorted(code_files, key=lambda x: x['modified'], reverse=True)
        selected_files.extend([f for f in recent_files[:3] if f not in selected_files])
        
        # 3. Representative files from different directories
        dirs_covered = set()
        for file_info in code_files:
            parent_dir = file_info['path'].parent.name
            if parent_dir not in dirs_covered and len(selected_files) < max_files:
                selected_files.append(file_info)
                dirs_covered.add(parent_dir)
        
        # 4. Fill remaining slots with largest files (likely most important)
        largest_files = sorted(code_files, key=lambda x: x['size'], reverse=True)
        for file_info in largest_files:
            if file_info not in selected_files and len(selected_files) < max_files:
                selected_files.append(file_info)
        
        # Read selected files
        samples = {}
        for file_info in selected_files[:max_files]:
            try:
                with open(file_info['path'], 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    rel_path = str(file_info['path'].relative_to(self.project_path))
                    
                    # Truncate very long files
                    if len(content) > 5000:
                        content = content[:5000] + "\n... [truncated for analysis]"
                    
                    samples[rel_path] = content
                    
            except Exception as e:
                logger.warning(f"Could not read {file_info['path']}: {e}")
        
        print_colored(f"📄 Selected {len(samples)} representative files for AI analysis", Colors.OKGREEN)
        return samples
    
    async def _architecture_analysis(self, ai: AdvancedAIInterface, structure: Dict, 
                                   code_samples: Dict, complexity: str) -> AnalysisResult:
        """Comprehensive architecture analysis"""
        provider = ai.select_optimal_provider("architect", complexity)
        
        prompt = f"""
As a senior software architect, provide a comprehensive architectural analysis of this project:

PROJECT OVERVIEW:
- Name: {structure['project_name']}
- Size: {structure['total_files']} files, {structure['total_size_mb']:.2f} MB
- Languages: {', '.join(structure['language_stats'].keys())}
- Frameworks: {', '.join(structure.get('detected_frameworks', []))}
- Category: {structure['complexity_metrics']['size_category']}

CONFIGURATION FILES:
{json.dumps(structure['config_files'], indent=2)}

CODE SAMPLES:
{json.dumps(code_samples, indent=2)[:8000]}

Please provide detailed analysis on:

1. **Architectural Pattern Identification**
   - What architectural pattern(s) are being used?
   - How well is the pattern implemented?
   - Consistency across the codebase

2. **System Design Assessment**
   - Component organization and separation of concerns
   - Data flow and communication patterns
   - Scalability considerations

3. **Technology Stack Evaluation**
   - Appropriateness of chosen technologies
   - Potential compatibility issues
   - Modern vs legacy technology usage

4. **Structural Quality**
   - Code organization and modularity
   - Dependency management
   - Configuration management

5. **Architecture Recommendations**
   - Specific improvements needed
   - Migration paths for outdated patterns
   - Scalability enhancements

Rate each aspect from 1-10 and provide specific, actionable recommendations.
"""
        
        return await ai.make_api_call_async(provider, "architect", prompt)
    
    async def _code_quality_analysis(self, ai: AdvancedAIInterface, code_samples: Dict, 
                                   complexity: str) -> AnalysisResult:
        """Detailed code quality analysis"""
        provider = ai.select_optimal_provider("reviewer", complexity)
        
        prompt = f"""
As an expert code reviewer, perform a thorough code quality analysis:

CODE SAMPLES TO REVIEW:
{json.dumps(code_samples, indent=2)}

Please analyze and provide specific feedback on:

1. **Code Readability & Style**
   - Naming conventions consistency
   - Code formatting and structure
   - Comment quality and documentation
   - Overall readability score (1-10)

2. **Code Complexity & Maintainability**
   - Function/method complexity
   - Code duplication detection
   - Coupling and cohesion assessment
   - Maintainability score (1-10)

3. **Error Handling & Robustness**
   - Exception handling patterns
   - Input validation
   - Edge case coverage
   - Robustness score (1-10)

4. **Code Smells & Anti-patterns**
   - Specific code smells identified
   - Anti-patterns in use
   - Technical debt indicators

5. **Testing & Quality Assurance**
   - Test coverage estimation
   - Testing patterns used
   - Quality assurance practices

6. **Specific Issues Found**
   - Line-by-line critical issues
   - Security vulnerabilities
   - Performance bottlenecks
   - Bug potential areas

Provide severity levels (Critical/High/Medium/Low) for each issue and specific refactoring suggestions.
"""
        
        return await ai.make_api_call_async(provider, "reviewer", prompt)
    
    async def _security_analysis(self, ai: AdvancedAIInterface, code_samples: Dict, 
                               complexity: str) -> AnalysisResult:
        """Security vulnerability analysis"""
        provider = ai.select_optimal_provider("reviewer", complexity)
        
        prompt = f"""
As a cybersecurity expert specializing in application security, analyze this code for security vulnerabilities:

CODE TO ANALYZE:
{json.dumps(code_samples, indent=2)}

Perform comprehensive security analysis covering:

1. **Input Validation & Sanitization**
   - SQL injection vulnerabilities
   - XSS (Cross-Site Scripting) risks
   - Command injection possibilities
   - Path traversal vulnerabilities

2. **Authentication & Authorization**
   - Authentication mechanisms
   - Session management
   - Access control implementation
   - Privilege escalation risks

3. **Data Protection**
   - Sensitive data exposure
   - Encryption usage
   - Data storage security
   - PII handling compliance

4. **Configuration Security**
   - Hardcoded secrets/credentials
   - Insecure default configurations
   - Environment variable usage
   - Security headers implementation

5. **Dependencies & Third-party Libraries**
   - Known vulnerability risks
   - Outdated dependency usage
   - Supply chain security concerns

6. **Business Logic Security**
   - Logic flaws that could be exploited
   - Race condition vulnerabilities
   - State management security

For each vulnerability found, provide:
- OWASP category if applicable
- Severity level (Critical/High/Medium/Low/Info)
- Specific code location
- Exploitation scenario
- Remediation steps

Security Score: Rate overall security (1-10) and provide improvement roadmap.
"""
        
        return await ai.make_api_call_async(provider, "reviewer", prompt)
    
    async def _performance_analysis(self, ai: AdvancedAIInterface, code_samples: Dict, 
                                  complexity: str) -> AnalysisResult:
        """Performance optimization analysis"""
        provider = ai.select_optimal_provider("optimizer", complexity)
        
        prompt = f"""
As a performance optimization expert, analyze this code for performance issues and optimization opportunities:

CODE FOR PERFORMANCE ANALYSIS:
{json.dumps(code_samples, indent=2)}

Analyze the following performance aspects:

1. **Algorithmic Efficiency**
   - Time complexity analysis
   - Space complexity assessment
   - Algorithm optimization opportunities
   - Data structure efficiency

2. **Memory Management**
   - Memory leaks potential
   - Garbage collection impact
   - Memory usage patterns
   - Resource cleanup

3. **I/O and Database Performance**
   - Database query efficiency
   - N+1 query problems
   - File I/O optimization
   - Network request optimization

4. **Caching Strategies**
   - Current caching implementation
   - Caching opportunities
   - Cache invalidation strategies
   - Memory vs. distributed caching

5. **Concurrency & Parallelization**
   - Thread safety issues
   - Deadlock possibilities
   - Parallelization opportunities
   - Async/await usage

6. **Resource Utilization**
   - CPU usage optimization
   - Memory footprint reduction
   - Network bandwidth efficiency
   - Disk I/O optimization

7. **Framework-Specific Optimizations**
   - Framework best practices
   - Built-in optimization features
   - Performance monitoring integration

For each performance issue:
- Impact level (Critical/High/Medium/Low)
- Current bottleneck assessment
- Specific optimization recommendations
- Expected performance improvement
- Implementation complexity

Performance Score: Rate overall performance (1-10) with optimization roadmap.
"""
        
        return await ai.make_api_call_async(provider, "optimizer", prompt)
    
    async def _best_practices_analysis(self, ai: AdvancedAIInterface, structure: Dict, 
                                     code_samples: Dict, complexity: str) -> AnalysisResult:
        """Best practices and standards compliance analysis"""
        provider = ai.select_optimal_provider("reviewer", complexity)
        
        prompt = f"""
As a software engineering best practices expert, evaluate this project's adherence to industry standards:

PROJECT STRUCTURE:
{json.dumps(structure, indent=2)[:3000]}

CODE SAMPLES:
{json.dumps(code_samples, indent=2)[:5000]}

Evaluate compliance with best practices in:

1. **Project Structure & Organization**
   - Directory structure conventions
   - File naming conventions
   - Module organization
   - Configuration management

2. **Development Workflow**
   - Version control practices
   - Branching strategy indicators
   - CI/CD setup evidence
   - Documentation standards

3. **Code Standards & Conventions**
   - Language-specific style guides
   - Consistent formatting
   - Naming conventions
   - Documentation standards

4. **Testing Practices**
   - Test coverage adequacy
   - Testing strategy implementation
   - Test organization
   - Testing framework usage

5. **Dependencies & Package Management**
   - Dependency management practices
   - Version pinning strategies
   - Security update practices
   - License compliance

6. **Documentation & Communication**
   - README quality and completeness
   - Code documentation
   - API documentation
   - Change documentation

7. **Deployment & Operations**
   - Deployment configuration
   - Environment management
   - Monitoring and logging
   - Error handling and recovery

For each area, provide:
- Current state assessment (1-10)
- Specific violations found
- Industry best practice recommendations
- Implementation priorities
- Compliance improvement roadmap

Overall Best Practices Score: Rate adherence to industry standards (1-10).
"""
        
        return await ai.make_api_call_async(provider, "reviewer", prompt)
    
    async def _generate_summary(self, ai: AdvancedAIInterface, results: Dict) -> Dict:
        """Generate executive summary of all analyses"""
        provider = ai.select_optimal_provider("architect", "high")
        
        analyses_text = json.dumps(results['ai_analyses'], indent=2)[:10000]
        
        prompt = f"""
As a technical lead, create an executive summary of this comprehensive project analysis:

ANALYSIS RESULTS:
{analyses_text}

PROJECT OVERVIEW:
- Name: {results['project_structure']['project_name']}
- Size: {results['project_structure']['complexity_metrics']['size_category']}
- Languages: {', '.join(results['project_structure']['language_stats'].keys())}

Create a comprehensive executive summary including:

1. **Overall Assessment**
   - Project health score (1-10)
   - Key strengths identified
   - Critical weaknesses found
   - Overall development maturity level

2. **Priority Issues** (Top 5)
   - Most critical problems requiring immediate attention
   - Impact assessment for each issue
   - Risk levels if not addressed

3. **Quick Wins** (Top 3)
   - Easy improvements with high impact
   - Estimated effort required
   - Expected benefits

4. **Technical Debt Assessment**
   - Overall technical debt level
   - Areas with highest debt
   - Recommended debt reduction strategy

5. **Resource Requirements**
   - Estimated effort for major improvements
   - Skill sets needed for implementation
   - Timeline recommendations

6. **Strategic Recommendations**
   - Long-term improvement roadmap
   - Technology upgrade suggestions
   - Process improvements needed

Keep summary concise but comprehensive, suitable for technical and non-technical stakeholders.
"""
        
        result = await ai.make_api_call_async(provider, "architect", prompt, show_thinking=False)
        return {
            'content': result.content,
            'generated_at': result.timestamp.isoformat(),
            'provider': result.provider
        }
    
    async def _generate_recommendations(self, ai: AdvancedAIInterface, results: Dict) -> List[Dict]:
        """Generate prioritized, actionable recommendations"""
        provider = ai.select_optimal_provider("architect", "high")
        
        analyses_summary = json.dumps(results.get('summary', {}), indent=2)[:5000]
        
        prompt = f"""
Based on this project analysis summary, create a prioritized action plan:

ANALYSIS SUMMARY:
{analyses_summary}

Generate 10-15 specific, actionable recommendations in JSON format:
```json
[
  {
    "priority": "Critical|High|Medium|Low",
    "category": "Architecture|Security|Performance|Quality|Best Practices",
    "title": "Brief recommendation title",
    "description": "Detailed description of what needs to be done",
    "impact": "Expected positive impact",
    "effort": "Low|Medium|High",
    "timeline": "Immediate|Short-term|Medium-term|Long-term",
    "dependencies": ["Other recommendations this depends on"],
    "success_criteria": "How to measure success",
    "resources_needed": ["Skills or tools required"]
  }
]
Ensure recommendations are:

Specific and actionable
Properly prioritized by impact vs. effort
Include clear success criteria
Consider implementation dependencies
Suitable for different skill levels

Focus on practical improvements that can be implemented incrementally.
"""
result = await ai.make_api_call_async(provider, "architect", prompt, show_thinking=False)
    
    try:
        # Extract JSON from response
        content = result.content
        if '```json' in content:
            json_part = content.split('```json')[1].split('```')[0]
            recommendations = json.loads(json_part.strip())
        else:
            # Fallback: try to parse entire response as JSON
            recommendations = json.loads(content)
        
        return recommendations
    except json.JSONDecodeError:
        logger.warning("Could not parse recommendations as JSON, returning text format")
        return [{
            'priority': 'High',
            'category': 'General',
            'title': 'Review AI Recommendations',
            'description': result.content,
            'impact': 'Various improvements identified',
            'effort': 'Medium',
            'timeline': 'Medium-term'
        }]

@timing_decorator
async def save_results_enhanced(self, results: Dict, mode: str, 
                              format: str = "json") -> Optional[str]:
    """Save analysis results in multiple formats"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    project_name = results.get('project_structure', {}).get('project_name', 'unknown')
    
    if format == "json":
        filename = f".ai_analysis_{mode}_{timestamp}.json"
        filepath = self.project_path / filename
        
        try:
            async with aiofiles.open(filepath, 'w') as f:
                await f.write(json.dumps(results, indent=2, default=str))
            print_colored(f"💾 Results saved: {filename}", Colors.OKGREEN)
            return str(filepath)
        except Exception as e:
            print_colored(f"❌ Save error: {e}", Colors.FAIL)
            return None
    
    elif format == "markdown":
        filename = f"AI_Analysis_Report_{timestamp}.md"
        filepath = self.project_path / filename
        
        try:
            markdown_content = self._generate_markdown_report(results)
            async with aiofiles.open(filepath, 'w') as f:
                await f.write(markdown_content)
            print_colored(f"📄 Markdown report saved: {filename}", Colors.OKGREEN)
            return str(filepath)
        except Exception as e:
            print_colored(f"❌ Markdown save error: {e}", Colors.FAIL)
            return None

def _generate_markdown_report(self, results: Dict) -> str:
    """Generate comprehensive markdown report"""
    project_name = results.get('project_structure', {}).get('project_name', 'Unknown Project')
    timestamp = results.get('timestamp', datetime.now().isoformat())
    
    md = f"""# AI Code Analysis Report: {project_name}
Generated: {timestamp}
Analysis Type: Comprehensive Multi-AI Review
Executive Summary
{results.get('summary', {}).get('content', 'Summary not available')}
Project Overview
"""
    structure = results.get('project_structure', {})
    if structure:
        md += f"""

Project Size: {structure.get('complexity_metrics', {}).get('size_category', 'Unknown')}
Total Files: {structure.get('total_files', 0)}
Total Size: {structure.get('total_size_mb', 0):.2f} MB
Languages: {', '.join(structure.get('language_stats', {}).keys())}
Frameworks: {', '.join(structure.get('detected_frameworks', []))}

File Statistics
"""
        for lang, stats in structure.get('language_stats', {}).items():
            md += f"- **{lang}:** {stats.get('files', 0)} files ({stats.get('size_mb', 0):.2f} MB)\n"
    
    # Add AI analyses
    analyses = results.get('ai_analyses', {})
    for analysis_name, analysis_data in analyses.items():
        if 'error' not in analysis_data:
            md += f"\n## {analysis_name.replace('_', ' ').title()} Analysis\n\n"
            md += f"{analysis_data.get('content', 'Analysis content not available')}\n"
    
    # Add recommendations
    recommendations = results.get('recommendations', [])
    if recommendations:
        md += "\n## Prioritized Recommendations\n\n"
        
        for i, rec in enumerate(recommendations, 1):
            md += f"### {i}. {rec.get('title', 'Untitled')}\n"
            md += f"**Priority:** {rec.get('priority', 'Unknown')} | "
            md += f"**Category:** {rec.get('category', 'General')} | "
            md += f"**Effort:** {rec.get('effort', 'Unknown')}\n\n"
            md += f"{rec.get('description', 'No description available')}\n"
            md += f"**Expected Impact:** {rec.get('impact', 'Not specified')}\n\n"
    
    md += "\n---\n*Report generated by Advanced AI Coding Agent v2.0*"
    return md
class AdvancedCLI:
"""Enhanced command-line interface with better UX"""
def __init__(self):
    self.interrupted = False
    signal.signal(signal.SIGINT, self._signal_handler)

def _signal_handler(self, signum, frame):
    """Handle Ctrl+C gracefully"""
    self.interrupted = True
    print_colored("\n🛑 Analysis interrupted by user", Colors.WARNING)
    print_colored("Cleaning up...", Colors.DIM)
    sys.exit(0)

def create_parser(self) -> argparse.ArgumentParser:
    """Create enhanced argument parser"""
    parser = argparse.ArgumentParser(
        description="🚀 Advanced API-Based AI Coding Agent v2.0",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
%(prog)s --project ./my-app --mode quick
%(prog)s --project /path/to/project --mode comprehensive --provider deepseek
%(prog)s --project . --mode architecture --output markdown --no-cache
%(prog)s --project ./backend --complexity high --parallel-analysis
"""
)
    parser.add_argument("--project", "-p", required=True,
                      help="Project path to analyze")
    
    parser.add_argument("--mode", "-m",
                      choices=["quick", "comprehensive", "architecture", 
                             "security", "performance", "quality"],
                      default="quick",
                      help="Analysis mode (default: quick)")
    
    parser.add_argument("--provider",
                      choices=["openrouter", "deepseek", "groq", "gemini", "claude"],
                      help="Preferred API provider (auto-select if not specified)")
    
    parser.add_argument("--complexity",
                      choices=["low", "medium", "high"],
                      default="medium",
                      help="Analysis complexity level (default: medium)")
    
    parser.add_argument("--output", "-o",
                      choices=["json", "markdown", "both"],
                      default="json",
                      help="Output format (default: json)")
    
    parser.add_argument("--no-cache", action="store_true",
                      help="Disable response caching")
    
    parser.add_argument("--parallel-analysis", action="store_true",
                      help="Enable parallel AI analysis (faster)")
    
    parser.add_argument("--verbose", "-v", action="store_true",
                      help="Enable verbose logging")
    
    parser.add_argument("--config-file",
                      help="Custom configuration file path")
    
    return parser
async def main():
"""Enhanced async main function"""
cli = AdvancedCLI()
parser = cli.create_parser()
args = parser.parse_args()
# Configure logging
if args.verbose:
    logging.getLogger().setLevel(logging.DEBUG)
    print_colored("🔧 Verbose logging enabled", Colors.DIM)

try:
    # Header
    print_colored("=" * 80, Colors.HEADER)
    print_colored("🚀 Advanced API-Based AI Coding Agent v2.0", Colors.HEADER)
    print_colored("   Enterprise-grade code analysis with multiple AI providers", Colors.DIM)
    print_colored("=" * 80, Colors.HEADER)
    
    # Initialize analyzer
    print_colored(f"\n📂 Initializing project analyzer: {args.project}", Colors.OKCYAN)
    analyzer = IntelligentProjectAnalyzer(args.project)
    
    # Run analysis based on mode
    start_time = time.time()
    
    if args.mode == "quick":
        print_colored("\n⚡ Quick Analysis Mode", Colors.HEADER)
        results = analyzer.analyze_project_structure()
        
        # Add basic AI insight
        async with AdvancedAIInterface(cache_enabled=not args.no_cache) as ai:
            if args.provider and args.provider in ai.config.available_providers:
                print_colored(f"🎯 Using specified provider: {args.provider}", Colors.OKCYAN)
            
            quick_prompt = f"""
            Provide a quick assessment of this project structure:
            
            {json.dumps(results, indent=2)[:3000]}
            
            Give a brief overview of:
            1. Project type and main technology
            2. Overall health score (1-10)
            3. Top 3 immediate concerns
            4. Quick recommendation
            
            Keep it concise and actionable.
            """
            
            provider = args.provider if args.provider in ai.config.available_providers else ai.select_optimal_provider("architect", args.complexity)
            ai_result = await ai.make_api_call_async(provider, "architect", quick_prompt)
            results['quick_ai_assessment'] = asdict(ai_result)
    
    elif args.mode == "comprehensive":
        print_colored("\n🎯 Comprehensive Analysis Mode", Colors.HEADER)
        results = await analyzer.comprehensive_ai_analysis(args.complexity)
    
    elif args.mode in ["architecture", "security", "performance", "quality"]:
        print_colored(f"\n🔍 Focused {args.mode.title()} Analysis", Colors.HEADER)
        structure = analyzer.analyze_project_structure()
        code_samples = await analyzer._get_intelligent_code_samples()
        
        async with AdvancedAIInterface(cache_enabled=not args.no_cache) as ai:
            if args.provider and args.provider in ai.config.available_providers:
                ai.current_provider = args.provider
            
            if args.mode == "architecture":
                analysis_result = await analyzer._architecture_analysis(ai, structure, code_samples, args.complexity)
            elif args.mode == "security":
                analysis_result = await analyzer._security_analysis(ai, code_samples, args.complexity)
            elif args.mode == "performance":
                analysis_result = await analyzer._performance_analysis(ai, code_samples, args.complexity)
            elif args.mode == "quality":
                analysis_result = await analyzer._code_quality_analysis(ai, code_samples, args.complexity)
            
            results = {
                'timestamp': datetime.now().isoformat(),
                'analysis_mode': args.mode,
                'project_structure': structure,
                'focused_analysis': asdict(analysis_result)
            }
    
    # Calculate analysis duration
    duration = time.time() - start_time
    results['analysis_duration_seconds'] = duration
    
    # Save results
    saved_files = []
    if args.output in ["json", "both"]:
        json_file = await analyzer.save_results_enhanced(results, args.mode, "json")
        if json_file:
            saved_files.append(json_file)
    
    if args.output in ["markdown", "both"]:
        md_file = await analyzer.save_results_enhanced(results, args.mode, "markdown")
        if md_file:
            saved_files.append(md_file)
    
    # Success summary
    print_colored(f"\n🎉 Analysis completed successfully!", Colors.OKGREEN)
    print_colored(f"⏱️  Total duration: {duration:.2f} seconds", Colors.OKCYAN)
    print_colored(f"📁 Files saved: {len(saved_files)}", Colors.OKCYAN)
    
    for file_path in saved_files:
        print_colored(f"   📄 {Path(file_path).name}", Colors.DIM)
    
    # Quick insights for comprehensive analysis
    if args.mode == "comprehensive" and 'summary' in results:
        print_colored(f"\n💡 Quick Insights:", Colors.HEADER)
        summary_content = results['summary'].get('content', '')
        # Extract key points from summary (first 3 lines that look like insights)
        lines = summary_content.split('\n')
        insights = [line.strip() for line in lines if line.strip() and any(word in line.lower() for word in ['score', 'critical', 'recommendation', 'issue'])][:3]
        for insight in insights:
            if insight:
                print_colored(f"   • {insight}", Colors.OKBLUE)

except KeyboardInterrupt:
    print_colored("\n👋 Analysis stopped by user", Colors.WARNING)
    sys.exit(0)
except FileNotFoundError:
    print_colored(f"\n❌ Project path not found: {args.project}", Colors.FAIL)
    sys.exit(1)
except Exception as e:
    print_colored(f"\n❌ Unexpected error: {e}", Colors.FAIL)
    if args.verbose:
        print_colored(traceback.format_exc(), Colors.DIM)
    sys.exit(1)
if name == "main":
# Check Python version
if sys.version_info < (3, 8):
print_colored("❌ Python 3.8+ required", Colors.FAIL)
sys.exit(1)
# Install required packages if missing
required_packages = ["aiohttp", "aiofiles"]
missing_packages = []

for package in required_packages:
    try:
        __import__(package)
    except ImportError:
        missing_packages.append(package)

if missing_packages:
    print_colored(f"📦 Installing required packages: {', '.join(missing_packages)}", Colors.WARNING)
    os.system(f"pip install {' '.join(missing_packages)}")

# Run async main
asyncio.run(main())