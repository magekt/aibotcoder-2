#!/usr/bin/env python3
"""
Ollama Service Manager for AI Bot Coder
Manages Ollama service connectivity and model availability
"""

import subprocess
import requests
import json
import time
import asyncio
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
import psutil

@dataclass
class ModelStatus:
    name: str
    installed: bool
    size_mb: float
    last_used: Optional[float] = None
    performance_score: float = 0.0
    error_count: int = 0

@dataclass
class ServiceHealth:
    is_running: bool
    port: int = 11434
    response_time_ms: float = 0.0
    last_check: float = 0.0
    error_message: Optional[str] = None

class OllamaServiceController:
    """Controls Ollama service lifecycle"""

    def __init__(self, port: int = 11434):
        self.port = port
        self.base_url = f"http://localhost:{port}"
        self.service_health = ServiceHealth(is_running=False, port=port)

    def check_ollama_status(self) -> ServiceHealth:
        """Check if Ollama service is running"""
        start_time = time.time()

        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            response_time = (time.time() - start_time) * 1000

            if response.status_code == 200:
                self.service_health = ServiceHealth(
                    is_running=True,
                    port=self.port,
                    response_time_ms=response_time,
                    last_check=time.time()
                )
            else:
                self.service_health = ServiceHealth(
                    is_running=False,
                    port=self.port,
                    error_message=f"HTTP {response.status_code}"
                )

        except requests.exceptions.RequestException as e:
            self.service_health = ServiceHealth(
                is_running=False,
                port=self.port,
                error_message=str(e),
                last_check=time.time()
            )

        return self.service_health

    def start_ollama_service(self) -> bool:
        """Start Ollama service if not running"""
        if self.check_ollama_status().is_running:
            print("Ollama service already running")
            return True

        try:
            # Check if Ollama is installed
            subprocess.run(["which", "ollama"], check=True, capture_output=True)

            print("Starting Ollama service...")
            # Start Ollama in background
            process = subprocess.Popen(
                ["ollama", "serve"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True
            )

            # Wait for service to start
            max_attempts = 30
            for attempt in range(max_attempts):
                time.sleep(1)
                if self.check_ollama_status().is_running:
                    print("Ollama service started successfully")
                    return True

            print("Timeout waiting for Ollama service to start")
            return False

        except subprocess.CalledProcessError:
            print("Ollama not found. Please install Ollama first.")
            return False
        except Exception as e:
            print(f"Error starting Ollama service: {e}")
            return False

    def stop_ollama_service(self) -> bool:
        """Stop Ollama service"""
        try:
            # Find Ollama processes
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    if proc.info['name'] == 'ollama':
                        proc.terminate()
                        proc.wait(timeout=10)
                        print(f"Terminated Ollama process {proc.info['pid']}")
                        return True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            print("No Ollama processes found")
            return True

        except Exception as e:
            print(f"Error stopping Ollama service: {e}")
            return False

class ModelHealthMonitor:
    """Monitors model health and performance"""

    def __init__(self, service_controller: OllamaServiceController):
        self.controller = service_controller
        self.models = {}
        self.required_models = [
            "deepseek-coder:1.3b",
            "mistral:latest", 
            "deepseek-r1:8b"
        ]

    def verify_model_availability(self, model_name: str) -> ModelStatus:
        """Check if a model is available and get its status"""
        try:
            if not self.controller.check_ollama_status().is_running:
                return ModelStatus(model_name, installed=False, size_mb=0.0)

            response = requests.get(f"{self.controller.base_url}/api/tags")
            if response.status_code != 200:
                return ModelStatus(model_name, installed=False, size_mb=0.0)

            models_data = response.json()
            installed_models = models_data.get("models", [])

            for model in installed_models:
                if model["name"] == model_name:
                    size_mb = model.get("size", 0) / (1024 * 1024)  # Convert to MB
                    return ModelStatus(
                        name=model_name,
                        installed=True,
                        size_mb=size_mb,
                        last_used=time.time()
                    )

            return ModelStatus(model_name, installed=False, size_mb=0.0)

        except Exception as e:
            print(f"Error checking model {model_name}: {e}")
            return ModelStatus(
                model_name, 
                installed=False, 
                size_mb=0.0, 
                error_count=1
            )

    def install_model(self, model_name: str, progress_callback=None) -> bool:
        """Install a model with progress tracking"""
        try:
            print(f"Installing model {model_name}...")

            # Start the pull process
            process = subprocess.Popen(
                ["ollama", "pull", model_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            # Monitor progress
            while True:
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    break
                if output and progress_callback:
                    progress_callback(output.strip())
                elif output:
                    print(f"Download progress: {output.strip()}")

            # Wait for completion
            return_code = process.wait()

            if return_code == 0:
                print(f"Successfully installed {model_name}")
                # Verify installation
                status = self.verify_model_availability(model_name)
                return status.installed
            else:
                error_output = process.stderr.read()
                print(f"Failed to install {model_name}: {error_output}")
                return False

        except Exception as e:
            print(f"Error installing model {model_name}: {e}")
            return False

    def monitor_model_performance(self, model_name: str) -> Dict:
        """Monitor model performance metrics"""
        start_time = time.time()

        try:
            # Test model with simple prompt
            test_prompt = "Hello, test message"
            response = requests.post(
                f"{self.controller.base_url}/api/generate",
                json={
                    "model": model_name,
                    "prompt": test_prompt,
                    "stream": False
                },
                timeout=30
            )

            response_time = time.time() - start_time

            if response.status_code == 200:
                result = response.json()
                return {
                    "model": model_name,
                    "response_time": response_time,
                    "success": True,
                    "tokens_per_second": len(result.get("response", "").split()) / response_time,
                    "memory_usage": self._get_model_memory_usage(model_name)
                }
            else:
                return {
                    "model": model_name,
                    "response_time": response_time,
                    "success": False,
                    "error": f"HTTP {response.status_code}"
                }

        except Exception as e:
            return {
                "model": model_name,
                "response_time": time.time() - start_time,
                "success": False,
                "error": str(e)
            }

    def _get_model_memory_usage(self, model_name: str) -> float:
        """Estimate model memory usage"""
        # This is a simplified estimation
        model_sizes = {
            "deepseek-coder:1.3b": 1024,  # ~1GB
            "mistral:latest": 4096,       # ~4GB  
            "deepseek-r1:8b": 5120        # ~5GB
        }
        return model_sizes.get(model_name, 2048)

class ServiceRecoveryManager:
    """Manages service recovery and restart logic"""

    def __init__(self, service_controller: OllamaServiceController):
        self.controller = service_controller
        self.recovery_attempts = 0
        self.max_recovery_attempts = 3
        self.recovery_delay = 5  # seconds

    def attempt_recovery(self) -> bool:
        """Attempt to recover failed service"""
        if self.recovery_attempts >= self.max_recovery_attempts:
            print("Max recovery attempts reached")
            return False

        self.recovery_attempts += 1
        print(f"Recovery attempt {self.recovery_attempts}/{self.max_recovery_attempts}")

        # Stop any existing processes
        self.controller.stop_ollama_service()

        # Wait before restart
        time.sleep(self.recovery_delay)

        # Start service
        if self.controller.start_ollama_service():
            self.recovery_attempts = 0  # Reset on success
            return True

        return False

    def health_check_loop(self, interval: int = 60):
        """Continuous health checking with recovery"""
        while True:
            health = self.controller.check_ollama_status()

            if not health.is_running:
                print("Ollama service is down, attempting recovery...")
                if not self.attempt_recovery():
                    print("Service recovery failed")
                    break
            else:
                self.recovery_attempts = 0  # Reset on healthy status

            time.sleep(interval)

# Comprehensive Ollama Manager
class OllamaManager:
    """Main manager class that coordinates all Ollama operations"""

    def __init__(self, port: int = 11434):
        self.controller = OllamaServiceController(port)
        self.monitor = ModelHealthMonitor(self.controller)
        self.recovery = ServiceRecoveryManager(self.controller)

    def initialize_ollama(self, auto_install: bool = True) -> bool:
        """Initialize Ollama service and required models"""
        print("Initializing Ollama service...")

        # Start service if needed
        if not self.controller.start_ollama_service():
            print("Failed to start Ollama service")
            return False

        if auto_install:
            # Check and install required models
            for model in self.monitor.required_models:
                status = self.monitor.verify_model_availability(model)
                if not status.installed:
                    print(f"Installing required model: {model}")
                    if not self.monitor.install_model(model):
                        print(f"Failed to install {model}")
                        return False
                else:
                    print(f"Model {model} already installed")

        print("Ollama initialization complete")
        return True

    def get_service_status(self) -> Dict:
        """Get comprehensive service status"""
        service_health = self.controller.check_ollama_status()
        model_statuses = {}

        if service_health.is_running:
            for model in self.monitor.required_models:
                model_statuses[model] = self.monitor.verify_model_availability(model)

        return {
            "service": service_health,
            "models": model_statuses,
            "recovery_attempts": self.recovery.recovery_attempts
        }

def main():
    """Example usage"""
    manager = OllamaManager()

    # Initialize Ollama
    if manager.initialize_ollama():
        # Get status
        status = manager.get_service_status()
        print(json.dumps(status, indent=2, default=str))

        # Test model performance
        for model in manager.monitor.required_models:
            perf = manager.monitor.monitor_model_performance(model)
            print(f"Performance for {model}: {perf}")

if __name__ == "__main__":
    main()
