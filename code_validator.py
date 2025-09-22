#!/usr/bin/env python3
"""Code validation system with syntax checking and dependency validation"""

import os
import ast
import sys
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple, Optional
import logging
from datetime import datetime

class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'

def print_colored(message: str, color: str = Colors.ENDC):
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{color}[{timestamp}] {message}{Colors.ENDC}")

class CodeValidator:
    """Comprehensive code validation system"""
    
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.validators = {
            '.py': self.validate_python,
            '.js': self.validate_javascript,
            '.ts': self.validate_typescript,
            '.jsx': self.validate_javascript,
            '.tsx': self.validate_typescript
        }
        
    def validate_changes(self, changes: List[Dict]) -> List[Dict]:
        """Validate a set of code changes"""
        results = []
        
        for change in changes:
            file_path = self.project_path / change["file"]
            if not file_path.exists():
                continue
                
            validation = {
                "file": change["file"],
                "type": change["type"],
                "syntax_valid": False,
                "deps_valid": False,
                "tests_pass": False,
                "issues": []
            }
            
            # 1. Syntax validation
            syntax_result = self.validate_syntax(file_path)
            validation["syntax_valid"] = syntax_result[0]
            if not syntax_result[0]:
                validation["issues"].extend(syntax_result[1])
            
            # 2. Dependency validation
            deps_result = self.validate_dependencies(file_path)
            validation["deps_valid"] = deps_result[0]
            if not deps_result[0]:
                validation["issues"].extend(deps_result[1])
            
            # 3. Run relevant tests
            if validation["syntax_valid"] and validation["deps_valid"]:
                test_result = self.run_tests(file_path)
                validation["tests_pass"] = test_result[0]
                if not test_result[0]:
                    validation["issues"].extend(test_result[1])
            
            results.append(validation)
            
            # Print validation status
            status = "✅" if all([validation["syntax_valid"], 
                                validation["deps_valid"],
                                validation["tests_pass"]]) else "❌"
            print_colored(f"{status} Validated {change['file']}", 
                        Colors.OKGREEN if status == "✅" else Colors.FAIL)
        
        return results
    
    def validate_syntax(self, file_path: Path) -> Tuple[bool, List[str]]:
        """Validate file syntax using appropriate validator"""
        ext = file_path.suffix.lower()
        validator = self.validators.get(ext)
        
        if validator:
            return validator(file_path)
        
        return True, []  # Skip validation for unknown types
    
    def validate_python(self, file_path: Path) -> Tuple[bool, List[str]]:
        """Validate Python syntax and imports"""
        issues = []
        
        try:
            with open(file_path) as f:
                content = f.read()
            
            # Parse AST to check syntax
            try:
                ast.parse(content)
            except SyntaxError as e:
                issues.append(f"Syntax error: {str(e)}")
                return False, issues
            
            # Run static type checking if mypy available
            try:
                result = subprocess.run(
                    ["mypy", str(file_path)],
                    capture_output=True,
                    text=True
                )
                if result.returncode != 0:
                    issues.extend(result.stdout.splitlines())
            except FileNotFoundError:
                pass  # mypy not installed
            
            # Run flake8 if available
            try:
                result = subprocess.run(
                    ["flake8", str(file_path)],
                    capture_output=True,
                    text=True
                )
                if result.returncode != 0:
                    issues.extend(result.stdout.splitlines())
            except FileNotFoundError:
                pass
            
            return len(issues) == 0, issues
            
        except Exception as e:
            return False, [str(e)]
    
    def validate_javascript(self, file_path: Path) -> Tuple[bool, List[str]]:
        """Validate JavaScript/JSX syntax"""
        issues = []
        
        try:
            # Run eslint if available
            result = subprocess.run(
                ["npx", "eslint", str(file_path)],
                capture_output=True,
                text=True
            )
            if result.returncode != 0:
                issues.extend(result.stdout.splitlines())
            
            return len(issues) == 0, issues
            
        except FileNotFoundError:
            # Fallback to node syntax check
            try:
                result = subprocess.run(
                    ["node", "--check", str(file_path)],
                    capture_output=True,
                    text=True
                )
                if result.returncode != 0:
                    issues.append(result.stderr)
                return result.returncode == 0, issues
            except:
                return True, []  # Skip if node not available
    
    def validate_typescript(self, file_path: Path) -> Tuple[bool, List[str]]:
        """Validate TypeScript/TSX syntax"""
        issues = []
        
        try:
            # Run tsc to check types
            result = subprocess.run(
                ["npx", "tsc", "--noEmit", str(file_path)],
                capture_output=True,
                text=True
            )
            if result.returncode != 0:
                issues.extend(result.stdout.splitlines())
            
            return len(issues) == 0, issues
            
        except FileNotFoundError:
            return True, []  # Skip if tsc not available
    
    def validate_dependencies(self, file_path: Path) -> Tuple[bool, List[str]]:
        """Validate file dependencies and imports"""
        issues = []
        ext = file_path.suffix.lower()
        
        if ext == '.py':
            # Check Python imports
            try:
                with open(file_path) as f:
                    tree = ast.parse(f.read())
                
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for name in node.names:
                            try:
                                __import__(name.name.split('.')[0])
                            except ImportError as e:
                                issues.append(f"Import error: {str(e)}")
                    elif isinstance(node, ast.ImportFrom):
                        try:
                            __import__(node.module.split('.')[0])
                        except ImportError as e:
                            issues.append(f"Import error: {str(e)}")
                            
            except Exception as e:
                issues.append(str(e))
                
        elif ext in ['.js', '.jsx', '.ts', '.tsx']:
            # Check Node.js dependencies
            pkg_json = self.project_path / 'package.json'
            if pkg_json.exists():
                try:
                    with open(file_path) as f:
                        content = f.read()
                        
                    # Simple regex check for imports
                    import re
                    imports = re.findall(r'(?:import|require)\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', content)
                    imports.extend(re.findall(r'import.*?[\'"]([^\'"]+)[\'"]', content))
                    
                    with open(pkg_json) as f:
                        pkg_data = json.loads(f)
                        deps = {**pkg_data.get('dependencies', {}), 
                               **pkg_data.get('devDependencies', {})}
                        
                    for imp in imports:
                        if not imp.startswith('.') and imp not in deps:
                            issues.append(f"Missing dependency: {imp}")
                            
                except Exception as e:
                    issues.append(str(e))
        
        return len(issues) == 0, issues
    
    def run_tests(self, file_path: Path) -> Tuple[bool, List[str]]:
        """Run tests related to the modified file"""
        issues = []
        
        # Find related test file
        test_file = None
        if file_path.stem.startswith('test_'):
            test_file = file_path
        else:
            test_candidates = [
                file_path.parent / f"test_{file_path.name}",
                file_path.parent / "tests" / f"test_{file_path.name}",
                file_path.parent / "tests" / file_path.name.replace('.', '_test.')
            ]
            
            for candidate in test_candidates:
                if candidate.exists():
                    test_file = candidate
                    break
        
        if not test_file:
            return True, []  # No tests to run
        
        # Run tests based on file type
        if test_file.suffix == '.py':
            try:
                result = subprocess.run(
                    ["python", "-m", "pytest", str(test_file)],
                    capture_output=True,
                    text=True
                )
                if result.returncode != 0:
                    issues.extend(result.stdout.splitlines())
            except FileNotFoundError:
                pass  # pytest not installed
                
        elif test_file.suffix in ['.js', '.jsx']:
            try:
                result = subprocess.run(
                    ["npm", "test", str(test_file)],
                    capture_output=True,
                    text=True
                )
                if result.returncode != 0:
                    issues.extend(result.stdout.splitlines())
            except FileNotFoundError:
                pass
        
        return len(issues) == 0, issues

def main():
    """CLI for testing the validator"""
    if len(sys.argv) < 2:
        print("Usage: python code_validator.py <project_path>")
        sys.exit(1)
        
    validator = CodeValidator(sys.argv[1])
    
    # Test validation with sample changes
    sample_changes = [
        {
            "file": "main.py",
            "type": "modification"
        }
    ]
    
    results = validator.validate_changes(sample_changes)
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
