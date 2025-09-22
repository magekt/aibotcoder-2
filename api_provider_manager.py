#!/usr/bin/env python3
"""Advanced API provider management with circuit breaker and health checks"""

import os
import time
import json
import aiohttp
import asyncio
from typing import Dict, Optional, List
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
import subprocess
from pathlib import Path

@dataclass
class ProviderHealth:
    """Track provider health status"""
    name: str
    is_alive: bool = True
    error_count: int = 0
    last_error: Optional[str] = None
    last_success: Optional[datetime] = None
    avg_response_time: float = 0.0
    total_requests: int = 0
    failed_requests: int = 0
    circuit_open: bool = False
    circuit_open_until: Optional[datetime] = None

class TokenBucket:
    """Rate limiter with burst allowance"""
    def __init__(self, rate_limit: int, burst_limit: int):
        self.rate_limit = rate_limit
        self.burst_limit = burst_limit
        self.tokens = burst_limit
        self.last_update = time.time()
        self.lock = asyncio.Lock()

    async def acquire(self) -> bool:
        async with self.lock:
            now = time.time()
            time_passed = now - self.last_update
            self.tokens = min(
                self.burst_limit,
                self.tokens + time_passed * (self.rate_limit / 60.0)
            )
            self.last_update = now

            if self.tokens >= 1:
                self.tokens -= 1
                return True
            return False

class CircuitBreaker:
    """Circuit breaker for API providers"""
    def __init__(self, error_threshold: int = 5, reset_timeout: int = 300):
        self.error_threshold = error_threshold
        self.reset_timeout = reset_timeout
        self.error_count = 0
        self.last_error_time = None
        self.state = "closed"

    def record_success(self):
        if self.state == "half-open":
            self.state = "closed"
        self.error_count = 0
        self.last_error_time = None

    def record_failure(self):
        self.error_count += 1
        self.last_error_time = datetime.now()
        
        if self.error_count >= self.error_threshold:
            self.state = "open"

    def can_proceed(self) -> bool:
        if self.state == "closed":
            return True
        
        if self.state == "open":
            if self.last_error_time and \
               (datetime.now() - self.last_error_time).seconds >= self.reset_timeout:
                self.state = "half-open"
                return True
            return False
        
        return True

class APIProviderManager:
    """Enhanced API provider management"""
    
    def __init__(self):
        # Setup enhanced logging
        self.logger = logging.getLogger('APIProviderManager')
        self.logger.setLevel(logging.DEBUG)
        
        # Log initial Ollama check
        print_colored("🔍 Checking Ollama availability...", Colors.OKCYAN)
        self.has_ollama = self._check_ollama()
        if self.has_ollama:
            print_colored("✅ Ollama is available", Colors.OKGREEN)
        else:
            print_colored("⚠️  Ollama not found - will use online providers", Colors.WARNING)

        # Check Ollama availability first
        self.local_models = {
            "deepseek-coder:1.3b": True,
            "mistral:latest": True
        }
        if self.has_ollama:
            self._check_local_models()
        
        # Initialize providers with Ollama as fallback
        self.providers = {
            "openrouter": {
                "url": "https://openrouter.ai/api/v1/chat/completions",
                "key_env": "OPENROUTER_API_KEY",
                "models": {
                    "architect": "deepseek/deepseek-r1:free",
                    "coder": "google/gemma-2-27b-it:free",
                    "reviewer": "anthropic/claude-3-haiku:beta"
                },
                "is_local": False
            },
            "deepseek": {
                "url": "https://api.deepseek.com/v1/chat/completions",
                "key_env": "DEEPSEEK_API_KEY",
                "models": {
                    "coder": "deepseek-coder",
                },
                "is_local": False
            },
            "groq": {
                "url": "https://api.groq.com/openai/v1/chat/completions",
                "key_env": "GROQ_API_KEY",
                "models": {
                    "coder": "llama-3.3-70b-versatile",
                },
                "is_local": False
            }
        }
        
        # Add Ollama provider if available
        if self.has_ollama:
            self.providers["ollama"] = {
                "url": "http://localhost:11434/api/generate",
                "models": {
                    "architect": "mistral:latest",
                    "coder": "deepseek-coder:1.3b",
                    "reviewer": "mistral:latest"
                },
                "is_local": True
            }
        
        # Initialize available providers
        self.available_providers = self._discover_providers()
        self.current_provider_index = 0
        self.failed_providers = set()

        # Rate limit tracking
        self.rate_limited = {}
        self.errors = {}

        # Initialize session
        self.session = None

        # Provider rotation logic
        self.consecutive_empty_results = 0
        self.max_empty_results = 3
        
        # Track provider attempts and failures
        self.provider_attempts = set()
        self.max_attempts = 3
        self.fallback_to_local = True
        self.using_local = False
        
    def _check_ollama(self) -> bool:
        """Check if Ollama is available with enhanced logging"""
        try:
            print_colored("🔄 Running 'ollama list'...", Colors.DIM)
            result = subprocess.run(['ollama', 'list'], 
                                 capture_output=True, 
                                 timeout=5)
            
            if result.returncode == 0:
                self.logger.debug(f"Ollama list output: {result.stdout.decode()}")
                return True
            else:
                self.logger.warning(f"Ollama list failed: {result.stderr.decode()}")
                return False
                
        except FileNotFoundError:
            print_colored("❌ Ollama not installed", Colors.WARNING)
            return False
        except Exception as e:
            print_colored(f"❌ Ollama check error: {str(e)}", Colors.WARNING)
            return False

    def _check_local_models(self):
        """Check which local models are available"""
        try:
            result = subprocess.run(['ollama', 'list'], 
                                 capture_output=True, 
                                 text=True)
            output = result.stdout.lower()
            
            for model in self.local_models:
                self.local_models[model] = model.lower() in output
                
            if not any(self.local_models.values()):
                print("⚠️  No required local models found. Installing...")
                self._install_local_models()
                
        except Exception as e:
            print(f"⚠️  Error checking local models: {e}")

    def _install_local_models(self):
        """Install required local models"""
        for model in self.local_models:
            if not self.local_models[model]:
                try:
                    print(f"📥 Installing {model}...")
                    subprocess.run(['ollama', 'pull', model], check=True)
                    self.local_models[model] = True
                except Exception as e:
                    print(f"❌ Failed to install {model}: {e}")

    async def _call_ollama(self, provider: dict, prompt: str) -> Dict:
        """Enhanced Ollama call with detailed logging"""
        try:
            # Log model selection
            model = provider["models"].get("coder", "mistral:latest")
            print_colored(f"🤖 Using Ollama model: {model}", Colors.OKCYAN)
            
            if not self.local_models.get(model, False):
                print_colored(f"⚠️  Model {model} not available, falling back to mistral", Colors.WARNING)
                model = "mistral:latest"
            
            data = {
                "model": model,
                "prompt": prompt,
                "stream": False
            }
            
            print_colored(f"📤 Sending request to Ollama...", Colors.DIM)
            self.logger.debug(f"Ollama request data: {json.dumps(data)}")
            
            async with self.session.post(
                "http://localhost:11434/api/generate", 
                json=data,
                timeout=60
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    print_colored("✅ Ollama response received", Colors.OKGREEN)
                    self.logger.debug(f"Ollama response: {json.dumps(result)[:500]}...")
                    return {
                        "choices": [{
                            "message": {
                                "content": result["response"]
                            }
                        }]
                    }
                else:
                    error_text = await response.text()
                    print_colored(f"❌ Ollama HTTP error {response.status}", Colors.FAIL)
                    self.logger.error(f"Ollama error response: {error_text}")
                    raise Exception(f"Ollama error: {error_text}")
                    
        except aiohttp.ClientError as e:
            print_colored(f"❌ Ollama connection error: {str(e)}", Colors.FAIL)
            self.logger.error(f"Ollama connection error: {str(e)}")
            raise
        except Exception as e:
            print_colored(f"❌ Ollama error: {str(e)}", Colors.FAIL)
            self.logger.error(f"Ollama general error: {str(e)}")
            raise

    async def get_working_provider(self) -> dict:
        """Get working provider with automatic local fallback"""
        # First try online providers
        for _ in range(len(self.available_providers)):
            provider = self.available_providers[self.current_provider_index]
            
            # Skip failed or rate limited providers
            if provider["name"] in self.failed_providers:
                self.current_provider_index = (self.current_provider_index + 1) % len(self.available_providers)
                continue
                
            # Try using provider
            return provider
            
        # If all online providers failed, try Ollama
        if self.has_ollama and "ollama" in self.providers:
            print("⚠️  All online providers failed, using local Ollama")
            return self.providers["ollama"]
            
        raise Exception("No available providers")
    
    async def call_provider(self, prompt: str, role: str = "coder") -> Dict:
        """Enhanced provider call with detailed logging"""
        last_error = None
        
        # Log provider attempts
        print_colored(f"\n🔄 Trying providers in sequence...", Colors.OKCYAN)
        self.logger.debug(f"Available providers: {list(self.available_providers.keys())}")
        self.logger.debug(f"Provider attempts so far: {self.provider_attempts}")
        
        # Try online providers first
        for _ in range(len(self.available_providers)):
            try:
                provider = await self.get_working_provider()
                print_colored(f"🎯 Trying provider: {provider.get('name', 'unknown')}", Colors.OKCYAN)
                
                # Check if we should try Ollama
                if len(self.provider_attempts) >= len(self.available_providers):
                    if self.fallback_to_local and self.has_ollama and not self.using_local:
                        print_colored("🔄 All online providers exhausted, switching to Ollama", Colors.WARNING)
                        self.using_local = True
                        return await self._call_ollama({
                            "models": {
                                "coder": "deepseek-coder:1.3b",
                                "default": "mistral:latest"
                            }
                        }, prompt)
                    else:
                        raise Exception("All providers failed")

                # Make the call
                if provider.get("is_local"):
                    print_colored("🤖 Using local Ollama", Colors.OKCYAN)
                    result = await self._call_ollama(provider, prompt)
                else:
                    result = await self._call_api(provider, prompt, role)
                    self.provider_attempts.add(provider["name"])

                return result
                
            except Exception as e:
                last_error = str(e)
                print_colored(f"❌ Provider error: {last_error}", Colors.FAIL)
                self.logger.error(f"Provider {provider.get('name', 'unknown')} failed: {last_error}")
                
                if "429" in str(e) or "rate limit" in str(e).lower():
                    self.rate_limited[provider["name"]] = time.time() + 60
                    print_colored(f"⚠️  {provider['name']} rate limited", Colors.WARNING)
                    
                if not self.using_local:
                    print_colored("🔄 Switching to next provider...", Colors.WARNING)
                
                self.current_provider_index = (self.current_provider_index + 1) % len(self.available_providers)

        # Final Ollama fallback
        if self.fallback_to_local and self.has_ollama and not self.using_local:
            print_colored("🔄 All online providers failed, falling back to Ollama", Colors.WARNING)
            self.using_local = True
            return await self._call_ollama({
                "models": {
                    "coder": "deepseek-coder:1.3b", 
                    "default": "mistral:latest"
                }
            }, prompt)
        
        raise Exception(f"All providers failed: {last_error}")

    async def _call_api(self, provider: dict, prompt: str, role: str) -> Dict:
        """Make API call to remote provider"""
        headers = {
            "Authorization": f"Bearer {provider['key']}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": provider["model"],
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3
        }
        
        async with self.session.post(provider["url"], headers=headers, json=data, timeout=30) as response:
            if response.status == 200:
                result = await response.json()
                return result
            else:
                error_text = await response.text()
                raise Exception(f"HTTP {response.status}: {error_text}")

    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()

