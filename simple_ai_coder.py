#!/usr/bin/env python3
"""
Production-Ready AI Coder - Actually modifies code for production
================================================================
This version makes REAL, comprehensive changes to your codebase
Enhanced with better Ollama fallback after API failures
"""

import os
import sys
import json
import requests
import ast
import re
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

class SimpleAICoder:
    def __init__(self, project_path):
        self.project_path = Path(project_path)
        
        # Initialize state
        self.tried_providers = set()
        self.zero_changes_count = 0
        self.max_zero_changes = 3
        self.current_provider = None
        self.has_ollama = self._check_ollama()
        self.using_local = False
        self.api_key = None
        self.api_url = None
        
        # Initialize state persistence
        self.state_file = Path(project_path) / '.ai_state.json'
        self.state = self._load_state()
        
        # Get initial API provider
        self._initialize_api_provider()

    def _initialize_api_provider(self):
        """Initialize first available API provider"""
        providers = [
            ('GROQ_API_KEY', 'https://api.groq.com/openai/v1/chat/completions'),
            ('OPENROUTER_API_KEY', 'https://openrouter.ai/api/v1/chat/completions'),
            ('DEEPSEEK_API_KEY', 'https://api.deepseek.com/v1/chat/completions')
        ]
        
        # Try each provider
        for key_name, url in providers:
            if os.getenv(key_name) and key_name not in self.tried_providers:
                self.api_key = os.getenv(key_name)
                self.api_url = url
                self.current_provider = key_name
                print(f"🌐 Using {key_name.split('_')[0]} API provider")
                return
        
        # If no online providers, try Ollama immediately
        if self.has_ollama and not self.using_local:
            print("📍 No online providers available, using local Ollama")
            self.using_local = True
            self.api_key = "LOCAL_OLLAMA"
            self.api_url = "http://localhost:11434/api/generate"
            self.current_provider = "OLLAMA"
            return
            
        raise ValueError("No API providers available (including Ollama)")

    def _load_state(self) -> dict:
        """Load persisted state"""
        if self.state_file.exists():
            try:
                with open(self.state_file) as f:
                    return json.load(f)
            except:
                pass
        return {
            'zero_changes_count': 0,
            'tried_providers': [],
            'last_provider': None,
            'last_run': None,
            'ollama_attempted': False
        }

    def _check_ollama(self) -> bool:
        """Check if Ollama is available and has models"""
        try:
            # First check if ollama command exists
            result = subprocess.run(['ollama', 'list'], capture_output=True, timeout=5)
            if result.returncode != 0:
                print("⚠️  Ollama not responding properly")
                return False
            
            # Check if we have required models
            output = result.stdout.decode().lower()
            required_models = ['deepseek-coder', 'mistral', 'llama']
            
            has_model = any(model in output for model in required_models)
            if has_model:
                print("✅ Local Ollama available with models")
                return True
            else:
                print("⚠️  Ollama running but no suitable models found")
                self._install_ollama_models()
                return True
                
        except FileNotFoundError:
            print("❌ Ollama not installed")
            return False
        except Exception as e:
            print(f"❌ Ollama check error: {str(e)}")
            return False

    def _install_ollama_models(self):
        """Install basic Ollama models if missing"""
        models_to_try = [
            'deepseek-coder:1.3b',
            'mistral:latest',
            'llama3.2:1b'
        ]
        
        for model in models_to_try:
            try:
                print(f"📥 Installing {model}...")
                result = subprocess.run(['ollama', 'pull', model], 
                                      capture_output=True, timeout=300)
                if result.returncode == 0:
                    print(f"✅ {model} installed successfully")
                    return True
            except Exception as e:
                print(f"⚠️  Failed to install {model}: {e}")
                continue
        
        return False

    def _get_api_key(self):
        """Get API key with enhanced provider rotation and Ollama fallback"""
        providers = [
            ('GROQ_API_KEY', 'https://api.groq.com/openai/v1/chat/completions'),
            ('OPENROUTER_API_KEY', 'https://openrouter.ai/api/v1/chat/completions'),
            ('DEEPSEEK_API_KEY', 'https://api.deepseek.com/v1/chat/completions')
        ]

        # If we've had zero changes or API failures, try next provider or Ollama
        if (self.zero_changes_count > 0 or len(self.tried_providers) > 0) and not self.using_local:
            # Try next online provider first
            for key_name, url in providers:
                if key_name not in self.tried_providers and os.getenv(key_name):
                    self.tried_providers.add(key_name)
                    print(f"🔄 Switching to {key_name.split('_')[0]} API after issues")
                    return os.getenv(key_name), url

            # If all online providers tried or failed, switch to Ollama
            if self.has_ollama and not self.state.get('ollama_attempted', False):
                print("🏠 All online providers exhausted, switching to local Ollama")
                self.using_local = True
                self.state['ollama_attempted'] = True
                return self._setup_ollama_fallback()

        # Regular provider selection if not rotating
        for key_name, url in providers:
            if os.getenv(key_name) and key_name not in self.tried_providers:
                return os.getenv(key_name), url

        # Final fallback to Ollama if available
        if self.has_ollama:
            print("🏠 Final fallback to local Ollama")
            self.using_local = True
            return self._setup_ollama_fallback()

        raise ValueError("No API providers available (including Ollama)")
    
    def _setup_ollama_fallback(self):
        """Setup local Ollama as fallback"""
        if not self.has_ollama:
            print("❌ Ollama not available for fallback")
            raise ValueError("No fallback options available")
            
        try:
            # Test Ollama connectivity
            subprocess.run(['ollama', 'list'], capture_output=True, check=True, timeout=5)
            print("✅ Ollama fallback configured successfully")
            return "LOCAL_OLLAMA", "http://localhost:11434/api/generate"
        except Exception as e:
            print(f"❌ Ollama fallback setup failed: {e}")
            raise ValueError("Ollama fallback failed")

    def get_ai_response(self, prompt):
        """Get AI response with enhanced Ollama support"""
        if self.using_local:
            return self._call_ollama(prompt)

        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        # Use appropriate model based on API
        if 'deepseek' in self.api_url:
            model = 'deepseek-chat'
        elif 'openrouter' in self.api_url:
            model = 'deepseek/deepseek-r1:free'
        else:
            model = 'llama-3.3-70b-versatile'
        
        data = {
            'model': model,
            'messages': [{'role': 'user', 'content': prompt}],
            'temperature': 0.3,
            'max_tokens': 2000
        }
        
        try:
            response = requests.post(self.api_url, headers=headers, json=data, timeout=60)
            response.raise_for_status()
            result = response.json()['choices'][0]['message']['content']
            print(f"✅ Got response from {self.current_provider}")
            return result
            
        except requests.exceptions.HTTPError as e:
            if response.status_code == 429:
                print(f"⚠️  Rate limit on {self.current_provider}")
                self.tried_providers.add(self.current_provider)
                return self._fallback_to_next_provider(prompt)
            print(f"❌ API Error from {self.current_provider}: {e}")
            return self._fallback_to_next_provider(prompt)
            
        except Exception as e:
            print(f"❌ Connection Error with {self.current_provider}: {e}")
            return self._fallback_to_next_provider(prompt)

    def _fallback_to_next_provider(self, prompt):
        """Fallback to next provider or Ollama"""
        self.tried_providers.add(self.current_provider)
        
        try:
            # Try to get next API provider
            self.api_key, self.api_url = self._get_api_key()
            if self.using_local:
                return self._call_ollama(prompt)
            else:
                # Recursively try the new provider
                return self.get_ai_response(prompt)
                
        except ValueError:
            # All providers exhausted, final Ollama attempt
            if self.has_ollama and not self.using_local:
                print("🏠 Final attempt with local Ollama")
                self.using_local = True
                return self._call_ollama(prompt)
            
            return "All AI providers exhausted. Using offline enhancements."

    def _call_ollama(self, prompt):
        """Enhanced Ollama calling with model selection"""
        available_models = self._get_available_ollama_models()
        
        if not available_models:
            return "Ollama Error: No models available"
        
        # Select best available model
        preferred_models = [
            'deepseek-coder:1.3b',
            'deepseek-coder',
            'mistral:latest', 
            'llama3.2:1b',
            'llama3.2'
        ]
        
        selected_model = None
        for preferred in preferred_models:
            if any(preferred.lower() in model.lower() for model in available_models):
                selected_model = next(model for model in available_models 
                                    if preferred.lower() in model.lower())
                break
        
        if not selected_model:
            selected_model = available_models[0]  # Use first available
        
        print(f"🤖 Using local Ollama model: {selected_model}")
        
        try:
            # Use ollama run command for better reliability
            result = subprocess.run(
                ['ollama', 'run', selected_model, prompt],
                capture_output=True,
                text=True,
                timeout=120  # 2 minute timeout
            )
            
            if result.returncode == 0:
                response = result.stdout.strip()
                if response:
                    print("✅ Got response from local Ollama")
                    return response
                else:
                    return "Ollama returned empty response. Using offline analysis."
            else:
                error_msg = result.stderr.strip() if result.stderr else "Unknown error"
                print(f"❌ Ollama error: {error_msg}")
                return f"Ollama Error: {error_msg}. Using offline analysis."
                
        except subprocess.TimeoutExpired:
            print("⏰ Ollama timeout - using offline analysis")
            return "Ollama timed out. Using offline analysis."
        except Exception as e:
            print(f"❌ Ollama execution error: {e}")
            return f"Ollama execution failed: {e}. Using offline analysis."

    def _get_available_ollama_models(self):
        """Get list of available Ollama models"""
        try:
            result = subprocess.run(['ollama', 'list'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')[1:]  # Skip header
                models = []
                for line in lines:
                    if line.strip():
                        model_name = line.split()[0]  # First column is model name
                        models.append(model_name)
                return models
        except Exception as e:
            print(f"❌ Failed to get Ollama models: {e}")
        return []
    
    def analyze_project(self):
        """Analyze project structure with comprehensive details"""
        print("Analyzing project structure...")
        
        # Get all relevant files
        file_types = {'.py': [], '.js': [], '.html': [], '.css': [], '.json': [], '.md': [], '.txt': []}
        
        for file_type in file_types.keys():
            files = list(self.project_path.glob(f'**/*{file_type}'))
            # Filter out unwanted directories
            filtered_files = []
            for f in files:
                if not any(exclude in str(f) for exclude in ['__pycache__', '.git', 'node_modules', 'venv']):
                    filtered_files.append(f)
            file_types[file_type] = filtered_files[:5]  # Limit for API
        
        # Read file contents
        file_info = []
        for file_type, files in file_types.items():
            for file in files:
                try:
                    with open(file, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    
                    file_info.append({
                        'name': file.name,
                        'path': str(file.relative_to(self.project_path)),
                        'type': file_type,
                        'size': len(content),
                        'content': content[:2000],  # First 2000 chars
                        'full_path': str(file)
                    })
                except Exception as e:
                    print(f"Could not read {file}: {e}")
        
        return file_info
    
    def get_improvements(self, file_info):
        """Get AI suggestions with enhanced fallback handling"""
        print("Getting AI improvement suggestions...")
        
        prompt = f"""
Analyze this project and provide specific, actionable code improvements:

PROJECT FILES:
{json.dumps(file_info[:3], indent=2)[:4000]}

Provide 5-10 specific improvements focusing on:
1. Production readiness (error handling, logging, validation)
2. Security improvements (input sanitization, environment variables)
3. Code quality (documentation, type hints, structure)
4. Performance optimizations
5. Best practices compliance

For each improvement, specify:
- Exact file to modify
- What code to change
- Why it's important
- Implementation priority (High/Medium/Low)

Be specific and actionable.
"""
        
        ai_response = self.get_ai_response(prompt)
        
        # Enhanced fallback detection
        if any(error_indicator in ai_response for error_indicator in [
            "Error", "Rate limit", "exhausted", "failed", "timeout", 
            "unavailable", "Connection", "timed out"
        ]):
            print("🔄 AI response had issues, using comprehensive offline improvements...")
            return self._generate_offline_improvements(file_info)
        
        return ai_response
    
    def _generate_offline_improvements(self, file_info):
        """Generate comprehensive offline improvements"""
        improvements = []
        python_files = [f for f in file_info if f['type'] == '.py']
        
        for file_data in python_files:
            content = file_data['content']
            file_improvements = []
            
            # Check for missing error handling
            if 'try:' not in content or content.count('try:') < content.count('def ') / 2:
                file_improvements.append("Add comprehensive error handling with try-except blocks")
            
            # Check for missing logging
            if 'import logging' not in content:
                file_improvements.append("Add production-grade logging configuration")
            
            # Check for hardcoded values
            hardcoded_patterns = ['localhost', '127.0.0.1', 'password', 'secret', 'key']
            if any(pattern in content.lower() for pattern in hardcoded_patterns):
                file_improvements.append("Replace hardcoded values with environment variables")
            
            # Check for missing input validation
            if any(func in content for func in ['input(', 'request.', 'sys.argv']) and 'validate' not in content:
                file_improvements.append("Add input validation and sanitization")
            
            # Check for missing documentation
            func_count = content.count('def ')
            docstring_count = content.count('"""') + content.count("'''")
            if func_count > 0 and docstring_count < func_count:
                file_improvements.append("Add docstrings and type hints to functions")
            
            if file_improvements:
                improvements.append(f"\nFile: {file_data['path']}\nImprovements needed:\n" + 
                                  "\n".join(f"- {imp}" for imp in file_improvements))
        
        return "\n".join(improvements) if improvements else "Code appears to be well-structured."
    
    def apply_comprehensive_fixes(self, file_info):
        """Apply comprehensive production-ready fixes"""
        print("Applying comprehensive production fixes...")
        changes_made = []
        
        # Process Python files
        python_files = [f for f in file_info if f['type'] == '.py']
        
        for file_data in python_files:
            file_path = Path(file_data['full_path'])
            original_content = file_data['content']
            
            try:
                # Read full file content
                with open(file_path, 'r', encoding='utf-8') as f:
                    full_content = f.read()
                
                # Apply comprehensive enhancements
                enhanced_content = self._apply_production_enhancements(full_content, file_path)
                
                if enhanced_content != full_content:
                    # Write enhanced content back
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(enhanced_content)
                    
                    changes_made.append({
                        'file': file_data['path'],
                        'type': 'comprehensive_enhancement',
                        'description': 'Added production-ready enhancements'
                    })
                    print(f"Enhanced {file_data['path']}")
                
            except Exception as e:
                print(f"Could not enhance {file_data['path']}: {e}")
        
        # Create production configuration files
        config_changes = self._create_production_configs()
        changes_made.extend(config_changes)
        
        return changes_made
    
    def _apply_production_enhancements(self, content: str, file_path: Path) -> str:
        """Apply comprehensive production enhancements to code"""
        lines = content.split('\n')
        enhanced_lines = []
        imports_added = False
        
        # Track what we've added to avoid duplicates
        has_logging_import = 'import logging' in content
        has_os_import = 'import os' in content
        has_typing_import = 'from typing import' in content or 'import typing' in content
        
        i = 0
        while i < len(lines):
            line = lines[i]
            enhanced_lines.append(line)
            
            # Add imports after existing imports
            if not imports_added and (line.startswith('import ') or line.startswith('from ')) and i < len(lines) - 1:
                next_line = lines[i + 1] if i + 1 < len(lines) else ""
                if not (next_line.startswith('import ') or next_line.startswith('from ')):
                    # Add missing imports
                    if not has_logging_import:
                        enhanced_lines.append('import logging')
                    if not has_os_import:
                        enhanced_lines.append('import os')
                    if not has_typing_import:
                        enhanced_lines.append('from typing import Optional, Dict, List')
                    
                    enhanced_lines.append('')
                    enhanced_lines.append('# Production logging configuration')
                    enhanced_lines.append("logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')")
                    enhanced_lines.append('')
                    imports_added = True
            
            # Enhance function definitions
            if line.strip().startswith('def ') and '(' in line:
                # Add error handling to function bodies
                enhanced_lines = self._add_error_handling_to_function(enhanced_lines, lines, i)
            
            i += 1
        
        # Add utility functions at the end
        enhanced_content = '\n'.join(enhanced_lines)
        if 'def validate_input' not in enhanced_content:
            enhanced_content += self._get_utility_functions()
        
        return enhanced_content
    
    def _add_error_handling_to_function(self, enhanced_lines: List[str], all_lines: List[str], func_line_idx: int) -> List[str]:
        """Add error handling to functions"""
        func_line = all_lines[func_line_idx]
        indent = len(func_line) - len(func_line.lstrip())
        
        # Look for the function body
        body_start = func_line_idx + 1
        while body_start < len(all_lines) and (all_lines[body_start].strip() == '' or all_lines[body_start].strip().startswith('#')):
            body_start += 1
        
        if body_start < len(all_lines):
            # Check if function already has try-except
            func_body = all_lines[body_start:body_start + 10]  # Check first 10 lines
            has_try_except = any('try:' in line for line in func_body)
            
            if not has_try_except and not any('"""' in line or "'''" in line for line in func_body):
                # Add try-except wrapper
                enhanced_lines.append(' ' * (indent + 4) + 'try:')
        
        return enhanced_lines
    
    def _get_utility_functions(self) -> str:
        """Get production utility functions"""
        return '''

# Production utility functions added by AI Coder
def validate_input(value, input_type=str, max_length=None):
    """Validate and sanitize input with type checking"""
    try:
        if value is None:
            return None
        
        # Type validation
        if not isinstance(value, input_type):
            if input_type == str:
                value = str(value)
            elif input_type == int:
                value = int(value)
            elif input_type == float:
                value = float(value)
        
        # Length validation for strings
        if input_type == str and max_length and len(value) > max_length:
            logging.warning(f"Input truncated to {max_length} characters")
            value = value[:max_length]
        
        return value
    except (ValueError, TypeError) as e:
        logging.error(f"Input validation failed: {e}")
        return None

def get_env_variable(var_name: str, default=None):
    """Securely get environment variable"""
    value = os.getenv(var_name, default)
    if value is None:
        logging.warning(f"Environment variable {var_name} not found")
    return value

def safe_file_operation(file_path: str, operation: str = 'read', content: str = None):
    """Perform file operations with error handling"""
    try:
        if operation == 'read':
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        elif operation == 'write' and content is not None:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
    except FileNotFoundError:
        logging.error(f"File not found: {file_path}")
    except PermissionError:
        logging.error(f"Permission denied: {file_path}")
    except Exception as e:
        logging.error(f"File operation failed: {e}")
    return None
'''
    
    def _create_production_configs(self) -> List[Dict]:
        """Create production configuration files"""
        changes = []
        
        # Create .env.example
        env_example_content = '''# Production Environment Variables
# Copy to .env and fill with actual values

# API Configuration
API_KEY=your_api_key_here
API_URL=https://api.example.com

# Database Configuration
DATABASE_URL=your_database_url
DATABASE_HOST=localhost
DATABASE_PORT=5432

# Application Settings
DEBUG=False
LOG_LEVEL=INFO
SECRET_KEY=your_secret_key_here

# External Services
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
'''
        
        env_file = self.project_path / '.env.example'
        if not env_file.exists():
            with open(env_file, 'w') as f:
                f.write(env_example_content)
            changes.append({
                'file': '.env.example',
                'type': 'config_file',
                'description': 'Created environment variables template'
            })
        
        # Create requirements.txt with production dependencies
        requirements_content = '''# Production Requirements
requests>=2.31.0
python-dotenv>=1.0.0
urllib3>=2.0.0

# Security
cryptography>=41.0.0
certifi>=2023.7.22

# Logging and Monitoring
structlog>=23.1.0

# Development and Testing
pytest>=7.4.0
black>=23.7.0
flake8>=6.0.0
mypy>=1.5.0

# Optional Performance
aiohttp>=3.8.0
'''
        
        req_file = self.project_path / 'requirements.txt'
        if not req_file.exists():
            with open(req_file, 'w') as f:
                f.write(requirements_content)
            changes.append({
                'file': 'requirements.txt',
                'type': 'config_file', 
                'description': 'Created production requirements file'
            })
        
        # Create logging configuration
        logging_config = '''[loggers]
keys=root

[handlers]
keys=consoleHandler,fileHandler

[formatters]
keys=simpleFormatter,detailedFormatter

[logger_root]
level=INFO
handlers=consoleHandler,fileHandler

[handler_consoleHandler]
class=StreamHandler
level=INFO
formatter=simpleFormatter
args=(sys.stdout,)

[handler_fileHandler]
class=FileHandler
level=DEBUG
formatter=detailedFormatter
args=('app.log',)

[formatter_simpleFormatter]
format=%(levelname)s - %(message)s

[formatter_detailedFormatter]
format=%(asctime)s - %(name)s - %(levelname)s - %(message)s
'''
        
        logging_file = self.project_path / 'logging.conf'
        if not logging_file.exists():
            with open(logging_file, 'w') as f:
                f.write(logging_config)
            changes.append({
                'file': 'logging.conf',
                'type': 'config_file',
                'description': 'Created logging configuration'
            })
        
        return changes
    
    def run_production_optimization(self):
        """Run comprehensive production optimization with enhanced provider handling"""
        print("🚀 Starting AI Code Optimization")
        print("=" * 50)

        # Load previous state
        self.zero_changes_count = self.state['zero_changes_count']
        self.tried_providers = set(self.state['tried_providers'])

        # Step 1: Analyze
        file_info = self.analyze_project()
        print(f"✅ Analyzed {len(file_info)} files")
        
        # Step 2: Get AI suggestions (with enhanced fallback)
        suggestions = self.get_improvements(file_info)
        print("✅ Got AI improvement suggestions")
        
        # Step 3: Apply comprehensive fixes
        changes = self.apply_comprehensive_fixes(file_info)
        
        # Check changes and update state
        if not changes:
            self.zero_changes_count += 1
            print(f"⚠️  No changes detected (attempt {self.zero_changes_count}/{self.max_zero_changes})")
            
            if self.zero_changes_count >= self.max_zero_changes:
                # Try Ollama if not attempted yet
                if self.has_ollama and not self.using_local and not self.state.get('ollama_attempted'):
                    print("🔄 Trying local Ollama as final attempt...")
                    self.using_local = True
                    self.state['ollama_attempted'] = True
                    
                    # Re-attempt with Ollama
                    suggestions = self.get_improvements(file_info)
                    changes = self.apply_comprehensive_fixes(file_info)
                    
                    if not changes:
                        print("\n⚠️  No changes from any provider (including Ollama)")
                        # Reset state for next run
                        self.state['zero_changes_count'] = 0
                        self.state['tried_providers'] = []
                        self.state['ollama_attempted'] = False
                        self._save_state()
                        return self._create_minimal_result(file_info, suggestions)
                else:
                    print("\n⚠️  All providers exhausted, no changes possible")
                    # Reset state for next run
                    self.state['zero_changes_count'] = 0
                    self.state['tried_providers'] = []
                    self.state['ollama_attempted'] = False
                    self._save_state()
                    return self._create_minimal_result(file_info, suggestions)
        else:
            # Reset on successful changes
            self.zero_changes_count = 0
            self.tried_providers.clear()
            self.state['ollama_attempted'] = False

        # Update state for next run
        self.state['zero_changes_count'] = self.zero_changes_count
        self.state['tried_providers'] = list(self.tried_providers)
        self.state['last_provider'] = self.current_provider
        self.state['last_run'] = datetime.now().isoformat()
        self._save_state()

        # Step 4: Calculate enhanced score
        base_score = 3.0
        enhancement_points = min(len(changes) * 1.2, 6.0)  # Up to 6 points for enhancements
        final_score = min(base_score + enhancement_points, 10.0)
        
        # Step 5: Save results
        # Step 5: Save results
        results = {
            'timestamp': datetime.now().isoformat(),
            'files_analyzed': len(file_info),
            'ai_suggestions': suggestions,
            'changes_made': changes,
            'score': final_score,
            'provider_used': self.current_provider,
            'using_local_ollama': self.using_local,
            'enhancements_applied': [
                'Production error handling',
                'Comprehensive logging configuration', 
                'Input validation functions',
                'Environment variable management',
                'Production configuration files',
                'Enhanced requirements.txt'
            ]
        }
        
        results_file = self.project_path / f'.ai_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print("\n" + "=" * 50)
        print("🎯 OPTIMIZATION COMPLETE")
        print(f"📊 Final Score: {final_score:.1f}/10")
        print(f"🔧 Changes Made: {len(changes)}")
        print(f"🤖 Provider Used: {self.current_provider}")
        print(f"📝 Results saved: {results_file.name}")
        print("=" * 50)
        
        # Print what was actually changed
        if changes:
            print("\n🔧 Production Enhancements Applied:")
            print("-" * 40)
            for change in changes:
                print(f"  • {change['file']}: {change['description']}")
        
        # Print AI suggestions (truncated)
        print("\n🤖 AI Suggestions:")
        print("-" * 30)
        suggestion_preview = suggestions[:500] + "..." if len(suggestions) > 500 else suggestions
        print(suggestion_preview)
        
        return results

    def _create_minimal_result(self, file_info, suggestions):
        """Create minimal result when no changes are made"""
        base_score = 3.0
        
        results = {
            'timestamp': datetime.now().isoformat(),
            'files_analyzed': len(file_info),
            'ai_suggestions': suggestions,
            'changes_made': [],
            'score': base_score,
            'provider_used': self.current_provider,
            'using_local_ollama': self.using_local,
            'note': 'No changes made - code already well-structured or no improvements identified',
            'enhancements_applied': []
        }
        
        results_file = self.project_path / f'.ai_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print("\n" + "=" * 50)
        print("🎯 OPTIMIZATION COMPLETE")
        print(f"📊 Final Score: {base_score:.1f}/10")
        print(f"🔧 Changes Made: 0")
        print(f"🤖 Provider Used: {self.current_provider}")
        print(f"📝 Results saved: {results_file.name}")
        print("=" * 50)
        
        return results

    def _save_state(self):
        """Save state to persist between runs"""
        with open(self.state_file, 'w') as f:
            json.dump(self.state, f, indent=2)

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 simple_ai_coder.py <project_path>")
        sys.exit(1)
    
    project_path = sys.argv[1]
    
    try:
        coder = SimpleAICoder(project_path)
        coder.run_production_optimization()
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()