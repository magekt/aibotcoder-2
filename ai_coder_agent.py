#!/usr/bin/env python3
"""
Advanced AI Coding Agent with Configuration
==========================================

A sophisticated AI coding agent that uses multiple specialized models
with configurable parameters and detailed analysis capabilities.
"""

import os
import sys
import json
import time
import argparse
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import logging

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

def print_colored(message: str, color: str = Colors.ENDC):
    print(f"{color}{message}{Colors.ENDC}")

class AICoderConfig:
    """Configuration manager for AI Coder"""
    
    def __init__(self, config_path: str = "ai_coder_config.json"):
        self.config_path = Path(config_path)
        self.config = self.load_config()
    
    def load_config(self) -> Dict:
        """Load configuration from JSON file"""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print_colored(f"⚠️  Error loading config: {e}", Colors.WARNING)
        
        # Return default config if file doesn't exist
        return self.get_default_config()
    
    def get_default_config(self) -> Dict:
        """Get default configuration"""
        return {
            "models": {
                "architect": {
                    "name": "deepseek-r1:8b",
                    "temperature": 0.7,
                    "description": "For high-level architectural analysis"
                },
                "coder": {
                    "name": "deepseek-coder:1.3b", 
                    "temperature": 0.3,
                    "description": "For code-specific tasks and reviews"
                },
                "reviewer": {
                    "name": "deepseek-r1:8b",
                    "temperature": 0.5,
                    "description": "For code quality and security reviews"
                }
            },
            "analysis": {
                "max_files_per_analysis": 5,
                "max_file_size_kb": 50,
                "excluded_directories": [".git", "__pycache__", "node_modules"],
                "code_extensions": [".py", ".js", ".ts", ".cs", ".html", ".css"]
            },
            "output": {
                "show_thinking": True,
                "color_output": True,
                "save_json": True
            }
        }
    
    def get_model(self, role: str) -> Dict:
        """Get model configuration for a specific role"""
        return self.config["models"].get(role, self.config["models"]["coder"])
    
    def should_show_thinking(self) -> bool:
        """Check if thinking process should be shown"""
        return self.config["output"].get("show_thinking", True)

class OllamaInterface:
    """Interface for interacting with Ollama models"""
    
    def __init__(self, config: AICoderConfig):
        self.config = config
    
    def run_model(self, role: str, prompt: str, show_thinking: bool = None) -> str:
        """Run a model with specific role and prompt"""
        model_config = self.config.get_model(role)
        model_name = model_config["name"]
        
        if show_thinking is None:
            show_thinking = self.config.should_show_thinking()
        
        if show_thinking:
            print_colored(f"🧠 {role.title()} ({model_name}) is analyzing...", Colors.OKCYAN)
            print_colored("=" * 60, Colors.OKCYAN)
        
        try:
            # Run Ollama with streaming
            process = subprocess.Popen(
                ['ollama', 'run', model_name, prompt],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            response = ""
            if show_thinking:
                print_colored(f"💭 {role.title()} Thinking Process:", Colors.OKBLUE)
                print("-" * 40)
            
            # Stream the output
            while True:
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    break
                if output:
                    line = output.strip()
                    if show_thinking:
                        print(f"🤖 {line}")
                    response += line + "\n"
            
            process.wait()
            
            if show_thinking:
                print_colored("-" * 40, Colors.OKGREEN)
                print_colored(f"✅ {role.title()} finished analyzing!", Colors.OKGREEN)
            
            return response.strip()
            
        except Exception as e:
            error_msg = f"Error running {role} model: {e}"
            print_colored(error_msg, Colors.FAIL)
            return error_msg

class ProjectAnalyzer:
    """Advanced project analysis with multiple AI roles"""
    
    def __init__(self, project_path: str, config_path: str = "ai_coder_config.json"):
        self.project_path = Path(project_path).resolve()
        self.config = AICoderConfig(config_path)
        self.ollama = OllamaInterface(self.config)
        
        if not self.project_path.exists():
            raise ValueError(f"Project path does not exist: {self.project_path}")
    
    def get_project_structure(self) -> Dict:
        """Analyze project structure and files"""
        print_colored(f"📊 Analyzing structure: {self.project_path.name}", Colors.HEADER)
        
        analysis_config = self.config.config["analysis"]
        excluded_dirs = set(analysis_config["excluded_directories"])
        code_extensions = set(analysis_config["code_extensions"])
        config_extensions = set(analysis_config.get("config_extensions", [".json", ".yml", ".yaml"]))
        doc_extensions = set(analysis_config.get("doc_extensions", [".md", ".txt"]))
        
        files = []
        code_files = []
        config_files = []
        doc_files = []
        directories = []
        
        try:
            for item in self.project_path.rglob("*"):
                # Skip excluded directories
                if any(excluded in item.parts for excluded in excluded_dirs):
                    continue
                
                if item.is_file():
                    files.append(item)
                    ext = item.suffix.lower()
                    
                    if ext in code_extensions:
                        code_files.append(item)
                    elif ext in config_extensions:
                        config_files.append(item)
                    elif ext in doc_extensions:
                        doc_files.append(item)
                        
                elif item.is_dir():
                    directories.append(item)
        
        except Exception as e:
            print_colored(f"Error scanning directory: {e}", Colors.FAIL)
            return {"error": str(e)}
        
        # Count file types
        file_types = {}
        for file in code_files:
            ext = file.suffix.lower()
            file_types[ext] = file_types.get(ext, 0) + 1
        
        # Check for important files
        important_files = {}
        important_patterns = [
            "package.json", "requirements.txt", "Cargo.toml", "pom.xml",
            "README.md", ".gitignore", "Dockerfile", "docker-compose.yml",
            ".env", "config.json", "tsconfig.json", "webpack.config.js"
        ]
        
        for pattern in important_patterns:
            matches = list(self.project_path.glob(f"**/{pattern}"))
            important_files[pattern] = len(matches) > 0
        
        structure = {
            "project_name": self.project_path.name,
            "total_files": len(files),
            "code_files": len(code_files),
            "config_files": len(config_files), 
            "doc_files": len(doc_files),
            "directories": len(directories),
            "file_types": file_types,
            "important_files": important_files,
            "largest_files": self._get_largest_files(code_files[:10])
        }
        
        print_colored(f"✅ Found {len(files)} files ({len(code_files)} code files)", Colors.OKGREEN)
        return structure
    
    def _get_largest_files(self, files: List[Path]) -> List[Dict]:
        """Get information about largest files"""
        largest = []
        try:
            sorted_files = sorted(files, key=lambda f: f.stat().st_size, reverse=True)[:5]
            for file in sorted_files:
                stat = file.stat()
                largest.append({
                    "name": file.name,
                    "path": str(file.relative_to(self.project_path)),
                    "size_bytes": stat.st_size,
                    "size_kb": round(stat.st_size / 1024, 1)
                })
        except Exception:
            pass
        return largest
    
    def get_code_samples(self, max_files: int = None) -> Dict:
        """Get code samples for AI analysis"""
        if max_files is None:
            max_files = self.config.config["analysis"]["max_files_per_analysis"]
        
        max_file_size = self.config.config["analysis"]["max_file_size_kb"] * 1024
        code_extensions = set(self.config.config["analysis"]["code_extensions"])
        excluded_dirs = set(self.config.config["analysis"]["excluded_directories"])
        
        code_files = []
        for ext in code_extensions:
            files = list(self.project_path.glob(f"**/*{ext}"))
            # Filter out excluded directories
            filtered_files = [f for f in files if not any(excluded in f.parts for excluded in excluded_dirs)]
            code_files.extend(filtered_files)
        
        # Sort by size and take the most relevant files
        code_files.sort(key=lambda f: f.stat().st_size, reverse=True)
        selected_files = code_files[:max_files]
        
        samples = {}
        total_chars = 0
        max_total = self.config.config["analysis"].get("max_total_chars", 8000)
        
        for file in selected_files:
            try:
                if file.stat().st_size > max_file_size:
                    continue
                    
                with open(file, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    
                if total_chars + len(content) > max_total:
                    # Truncate content to fit limit
                    remaining = max_total - total_chars
                    content = content[:remaining] + "\n... [truncated]"
                
                samples[str(file.relative_to(self.project_path))] = content
                total_chars += len(content)
                
                if total_chars >= max_total:
                    break
                    
            except Exception as e:
                print_colored(f"Could not read {file.name}: {e}", Colors.WARNING)
        
        return samples
    
    def architectural_analysis(self, structure: Dict) -> str:
        """High-level architectural analysis using the architect model"""
        print_colored("\n🏗️  Architectural Analysis", Colors.HEADER)
        
        prompt = f"""
As a senior software architect, analyze this project structure:

Project: {structure['project_name']}
Files: {structure['total_files']} total, {structure['code_files']} code files
File Types: {', '.join(structure['file_types'].keys())}
Important Files: {[k for k, v in structure['important_files'].items() if v]}

Think step by step about:
1. What type of application/system is this?
2. What is the overall architecture pattern being used?
3. What technologies and frameworks are involved?
4. How is the project organized and structured?
5. What are the main components and their relationships?
6. What architectural strengths and weaknesses do you see?
7. What architectural improvements would you recommend?

Provide a comprehensive architectural assessment with specific recommendations.
"""
        
        return self.ollama.run_model("architect", prompt)
    
    def code_quality_review(self, code_samples: Dict) -> str:
        """Detailed code quality review using the reviewer model"""
        print_colored("\n🔍 Code Quality Review", Colors.HEADER)
        
        if not code_samples:
            return "No code samples available for review."
        
        code_content = ""
        for file_path, content in code_samples.items():
            code_content += f"\n--- {file_path} ---\n{content}\n"
        
        prompt = f"""
As a senior code reviewer, analyze this code for quality, security, and best practices:

{code_content}

Conduct a thorough review focusing on:

1. Code Quality Issues:
   - Readability and maintainability
   - Code organization and structure
   - Naming conventions
   - Code complexity and duplication

2. Security Concerns:
   - Potential vulnerabilities
   - Input validation issues
   - Authentication/authorization problems
   - Data exposure risks

3. Performance Issues:
   - Inefficient algorithms or data structures
   - Memory usage problems
   - Database query optimization
   - Resource management

4. Best Practices:
   - Language-specific conventions
   - Design patterns usage
   - Error handling
   - Testing considerations

For each issue found, provide:
- Severity level (Critical/High/Medium/Low)
- Specific location if possible
- Clear explanation of the problem
- Concrete solution or improvement suggestion

Prioritize the most important issues that should be addressed first.
"""
        
        return self.ollama.run_model("reviewer", prompt)
    
    def optimization_analysis(self, code_samples: Dict) -> str:
        """Performance and optimization analysis"""
        print_colored("\n⚡ Optimization Analysis", Colors.HEADER)
        
        if not code_samples:
            return "No code samples available for optimization analysis."
        
        code_content = ""
        for file_path, content in code_samples.items():
            code_content += f"\n--- {file_path} ---\n{content}\n"
        
        prompt = f"""
As a performance optimization expert, analyze this code for optimization opportunities:

{code_content}

Focus on identifying:

1. Performance Bottlenecks:
   - Slow algorithms (O(n²) vs O(n log n))
   - Inefficient data structures
   - Unnecessary loops or iterations
   - Database query inefficiencies

2. Memory Optimization:
   - Memory leaks or excessive usage
   - Inefficient data storage
   - Unnecessary object creation
   - Cache optimization opportunities

3. Code Efficiency:
   - Redundant calculations
   - Unnecessary function calls
   - String concatenation issues
   - File I/O optimization

4. Scalability Concerns:
   - Code that won't scale well
   - Resource bottlenecks
   - Concurrency issues
   - Load handling problems

For each optimization opportunity, provide:
- Current performance issue
- Expected performance impact
- Specific code improvement
- Implementation complexity (Easy/Medium/Hard)

Prioritize optimizations by impact vs effort ratio.
"""
        
        return self.ollama.run_model("optimizer", prompt)
    
    def testing_strategy(self, structure: Dict, code_samples: Dict) -> str:
        """Generate comprehensive testing strategy"""
        print_colored("\n🧪 Testing Strategy Analysis", Colors.HEADER)
        
        # Check for existing tests
        test_patterns = ["*test*", "*spec*", "test_*", "*_test.*"]
        existing_tests = []
        for pattern in test_patterns:
            existing_tests.extend(list(self.project_path.glob(f"**/{pattern}")))
        
        prompt = f"""
As a QA engineer and testing expert, create a comprehensive testing strategy for this project:

Project Structure:
{json.dumps(structure, indent=2)}

Existing Tests: {len(existing_tests)} files found

Sample Code (for understanding functionality):
{json.dumps(list(code_samples.keys()), indent=2)}

Develop a complete testing strategy including:

1. Test Coverage Analysis:
   - What percentage of code is currently tested?
   - Which critical functions lack tests?
   - What are the testing gaps?

2. Test Types Needed:
   - Unit tests (specific functions to test)
   - Integration tests (component interactions)
   - End-to-end tests (user workflows)
   - Performance tests (if applicable)
   - Security tests (if applicable)

3. Testing Framework Recommendations:
   - Best framework for this project type
   - Setup and configuration steps
   - CI/CD integration considerations

4. Priority Test Cases:
   - Most critical functionality to test first
   - Edge cases and error conditions
   - Business logic validation
   - Data validation and security

5. Testing Implementation Plan:
   - Step-by-step implementation order
   - Estimated effort for each test type
   - Tools and resources needed

Provide specific, actionable testing recommendations with concrete examples.
"""
        
        return self.ollama.run_model("tester", prompt)
    
    def comprehensive_analysis(self) -> Dict:
        """Run comprehensive analysis using all AI roles"""
        print_colored("🚀 Starting Comprehensive AI Analysis", Colors.HEADER)
        print_colored("=" * 50, Colors.HEADER)
        
        # Step 1: Project Structure
        structure = self.get_project_structure()
        if "error" in structure:
            return structure
        
        # Step 2: Code Samples
        code_samples = self.get_code_samples()
        
        # Step 3: AI Analysis with different roles
        results = {
            "timestamp": datetime.now().isoformat(),
            "project_structure": structure,
            "code_samples_analyzed": len(code_samples),
            "analyses": {}
        }
        
        # Architectural Analysis
        results["analyses"]["architecture"] = self.architectural_analysis(structure)
        
        # Code Quality Review
        results["analyses"]["code_quality"] = self.code_quality_review(code_samples)
        
        # Optimization Analysis
        results["analyses"]["optimization"] = self.optimization_analysis(code_samples)
        
        # Testing Strategy
        results["analyses"]["testing_strategy"] = self.testing_strategy(structure, code_samples)
        
        return results
    
    def quick_analysis(self) -> Dict:
        """Quick analysis using just the coder model"""
        print_colored("⚡ Quick AI Analysis", Colors.HEADER)
        
        structure = self.get_project_structure()
        if "error" in structure:
            return structure
        
        prompt = f"""
Quickly analyze this project and provide key insights:

Project: {structure['project_name']}
Files: {structure['total_files']} total, {structure['code_files']} code files  
Types: {', '.join(structure['file_types'].keys())}

Provide a quick assessment of:
1. Project type and main purpose
2. Technologies being used
3. Top 3 potential issues to investigate
4. Top 3 recommendations for improvement
5. Overall project health score (1-10)

Be concise but specific in your recommendations.
"""
        
        analysis = self.ollama.run_model("coder", prompt)
        
        return {
            "timestamp": datetime.now().isoformat(),
            "project_structure": structure,
            "quick_analysis": analysis
        }
    
    def save_results(self, results: Dict, mode: str) -> Optional[str]:
        """Save analysis results to JSON file"""
        if not self.config.config["output"].get("save_json", True):
            return None
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f".ai_analysis_{mode}_{timestamp}.json"
        results_file = self.project_path / filename
        
        try:
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2)
            print_colored(f"💾 Results saved to: {filename}", Colors.OKGREEN)
            return str(results_file)
        except Exception as e:
            print_colored(f"❌ Could not save results: {e}", Colors.FAIL)
            return None

def main():
    parser = argparse.ArgumentParser(description="Advanced AI Coding Agent")
    parser.add_argument("--project", "-p", required=True, help="Project path to analyze")
    parser.add_argument("--mode", "-m", 
                       choices=["quick", "full", "architecture", "quality", "optimization", "testing"], 
                       default="quick",
                       help="Analysis mode")
    parser.add_argument("--config", "-c", default="ai_coder_config.json", 
                       help="Configuration file path")
    parser.add_argument("--no-thinking", action="store_true", 
                       help="Hide AI thinking process")
    
    args = parser.parse_args()
    
    try:
        print_colored("🤖 Advanced AI Coding Agent", Colors.HEADER)
        print_colored("=" * 40, Colors.HEADER)
        
        # Initialize analyzer
        analyzer = ProjectAnalyzer(args.project, args.config)
        
        # Override thinking display if requested
        if args.no_thinking:
            analyzer.config.config["output"]["show_thinking"] = False
        
        # Run analysis based on mode
        if args.mode == "quick":
            results = analyzer.quick_analysis()
            analyzer.save_results(results, "quick")
            
        elif args.mode == "full":
            results = analyzer.comprehensive_analysis()
            analyzer.save_results(results, "comprehensive")
            
        elif args.mode == "architecture":
            structure = analyzer.get_project_structure()
            analysis = analyzer.architectural_analysis(structure)
            results = {"architecture_analysis": analysis, "structure": structure}
            analyzer.save_results(results, "architecture")
            
        elif args.mode == "quality":
            structure = analyzer.get_project_structure()
            code_samples = analyzer.get_code_samples()
            analysis = analyzer.code_quality_review(code_samples)
            results = {"quality_review": analysis, "structure": structure}
            analyzer.save_results(results, "quality")
            
        elif args.mode == "optimization":
            structure = analyzer.get_project_structure()
            code_samples = analyzer.get_code_samples()
            analysis = analyzer.optimization_analysis(code_samples)
            results = {"optimization_analysis": analysis, "structure": structure}
            analyzer.save_results(results, "optimization")
            
        elif args.mode == "testing":
            structure = analyzer.get_project_structure()
            code_samples = analyzer.get_code_samples()
            analysis = analyzer.testing_strategy(structure, code_samples)
            results = {"testing_strategy": analysis, "structure": structure}
            analyzer.save_results(results, "testing")
        
        print_colored("\n🎉 AI Analysis completed successfully!", Colors.OKGREEN)
        
    except KeyboardInterrupt:
        print_colored("\n👋 Stopped by user", Colors.WARNING)
    except Exception as e:
        print_colored(f"\n❌ Error: {e}", Colors.FAIL)
        sys.exit(1)

if __name__ == "__main__":
    main()
