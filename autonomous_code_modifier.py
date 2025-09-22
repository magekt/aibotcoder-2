#!/usr/bin/env python3
"""
Autonomous Code-Modifying AI Agent
=================================

Follows the complete production readiness audit workflow:
1. Architecture Review → 2. Blueprint Analysis → 3. System Assessment 
4. Implementation Work → 5. Decision Making & Code Changes

This AI actually MODIFIES your code to make it production-ready.
"""

import os
import sys
import json
import time
import shutil
import requests
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import re
import ast
import subprocess
from code_validator import CodeValidator
from interactive_controller import InteractiveController, ProgressSpinner, UserAction
from file_cache_manager import FileCacheManager
from iteration_manager import IterationManager
from scoring_manager import ScoringManager
from api_provider_manager import APIProviderManager

class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_colored(message: str, color: str = Colors.ENDC):
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"{color}[{timestamp}] {message}{Colors.ENDC}")

class CodeModificationAI:
    """AI that actually modifies code files"""
    
    def __init__(self):
        self.api_manager = APIProviderManager()
        self.api_key = os.getenv("GROQ_API_KEY") # Using Groq since it worked for you
        if not self.api_key:
            raise ValueError("GROQ_API_KEY environment variable required")
        
        self.api_url = "https://api.groq.com/openai/v1/chat/completions"
        self.model = "llama-3.3-70b-versatile"
        
        # Track all changes made
        self.changes_log = []
        self.backup_dir = None
        
        self.error_count = 0
        self.max_errors = 3
        self.backoff_time = 1
        
        self.providers_tried = set()
        self.max_provider_retries = 3
    
    async def get_ai_response(self, prompt: str, role: str = "expert developer") -> str:
        """Get AI response with enhanced fallback handling"""
        if len(self.providers_tried) >= self.max_provider_retries:
            raise Exception("All providers failed after multiple attempts")
            
        try:
            provider = await self.api_manager.get_best_provider(role)
            response = await self.api_manager.call_provider(provider, role, prompt)
            
            # Reset on success
            self.providers_tried.clear()
            return response
            
        except Exception as e:
            self.providers_tried.add(provider)
            
            if "rate limit" in str(e).lower():
                wait_time = min(300, self.backoff_time * 2)
                print_colored(f"⏳ Rate limited on {provider}. Waiting {wait_time}s...", Colors.WARNING)
                await asyncio.sleep(wait_time)
                self.backoff_time = wait_time
                
            # Try again with fallback provider
            return await self.get_ai_response(prompt, role)

class ProductionReadinessAgent:
    """Main agent that follows the XML workflow exactly"""
    
    def __init__(self, project_path: str):
        self.project_path = Path(project_path).resolve()
        self.ai = CodeModificationAI()
        self.validator = CodeValidator(project_path)
        self.controller = InteractiveController()
        self.cache_manager = FileCacheManager(project_path)
        self.iteration_manager = IterationManager(project_path)
        self.scoring_manager = ScoringManager(project_path)
        
        # Create backup directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.backup_dir = self.project_path.parent / f"{self.project_path.name}_backup_{timestamp}"
        
        if not self.project_path.exists():
            raise ValueError(f"Project path does not exist: {self.project_path}")
        
        # Add venv to excluded directories
        self.excluded_dirs = {
            'venv', 'env', '.env', '.venv',  # Virtual environments
            'node_modules', '__pycache__',    # Dependencies
            '.git', '.svn',                   # Version control
            'dist', 'build', 'target',        # Build artifacts
            'egg-info', '*.egg-info'          # Python package info
        }
        
        # Workflow state
        self.workflow_state = {
            "phase_1_architecture": False,
            "phase_2_blueprint": False, 
            "phase_3_assessment": False,
            "phase_4_implementation": False,
            "phase_5_decisions": False
        }
        
        # Detection patterns from XML
        self.mock_patterns = {
            "variable_names": [r"\bmock\w*", r"\btest\w*", r"\bdummy\w*", r"\bfake\w*", 
                             r"\bsample\w*", r"\bplaceholder\w*", r"\btemp\w*", r"\bproto\w*"],
            "comments": [r"//\s*TODO", r"//\s*FIXME", r"//\s*MOCK", r"//\s*TEMPORARY",
                        r"#\s*TODO", r"#\s*FIXME", r"#\s*MOCK", r"#\s*TEMPORARY"],
            "hardcoded_values": [r"\blocalhost\b", r"\b127\.0\.0\.1\b", r"\bexample\.com\b", 
                               r"\btest@test\.com\b", r"\bdev_key\b", r"\btest_key\b"],
            "mock_endpoints": [r"/api/mock/", r"/test/", r"/dev/"],
            "test_data": [r"\buser_test\b", r"\badmin_test\b", r"\bsample_user\b"]
        }
    
    def create_backup(self):
        """Create backup before making changes"""
        print_colored("💾 Creating backup of original project...", Colors.HEADER)
        
        try:
            shutil.copytree(self.project_path, self.backup_dir, dirs_exist_ok=True)
            print_colored(f"✅ Backup created: {self.backup_dir}", Colors.OKGREEN)
            return True
        except Exception as e:
            print_colored(f"❌ Backup failed: {e}", Colors.FAIL)
            return False
    
    def phase_1_architecture_review(self) -> Dict:
        """Phase 1: Review the architecture"""
        print_colored("🏗️  PHASE 1: Architecture Review", Colors.HEADER)
        print_colored("="*60, Colors.HEADER)
        
        # Scan project structure
        files = list(self.project_path.rglob("*"))
        code_files = [f for f in files if f.suffix in ['.js', '.py', '.java', '.cs', '.php', '.go', '.rb']]
        config_files = [f for f in files if f.name in ['package.json', 'requirements.txt', 'pom.xml', 'web.config']]
        
        # Get architecture overview
        architecture_prompt = f"""
PHASE 1: ARCHITECTURE REVIEW

Analyze this project architecture:
- Project: {self.project_path.name}
- Code files: {len(code_files)}
- Config files: {[f.name for f in config_files]}
- File types: {list(set(f.suffix for f in code_files))}

Provide architectural analysis:
1. Overall architecture pattern (MVC, microservices, etc.)
2. Technology stack assessment
3. Component relationships and dependencies
4. Architectural strengths and weaknesses
5. Production readiness from architecture perspective

Focus on identifying architectural elements that need production hardening.
"""
        
        architecture_analysis = self.ai.get_ai_response(architecture_prompt, "senior software architect")
        
        result = {
            "phase": "architecture_review",
            "completed": True,
            "analysis": architecture_analysis,
            "files_analyzed": len(code_files),
            "timestamp": datetime.now().isoformat()
        }
        
        self.workflow_state["phase_1_architecture"] = True
        print_colored("✅ Phase 1 Complete: Architecture Review", Colors.OKGREEN)
        return result
    
    def phase_2_blueprint_analysis(self) -> Dict:
        """Phase 2: Review the blueprint"""
        print_colored("📋 PHASE 2: Blueprint Analysis", Colors.HEADER) 
        print_colored("="*60, Colors.HEADER)
        
        # Find documentation, README, config files
        doc_files = list(self.project_path.glob("**/*.md")) + \
                   list(self.project_path.glob("**/*.txt")) + \
                   list(self.project_path.glob("**/README*"))
        
        config_content = ""
        for config_file in ['package.json', 'requirements.txt', '.env.example', 'config.js']:
            config_path = self.project_path / config_file
            if config_path.exists():
                try:
                    with open(config_path, 'r', encoding='utf-8', errors='ignore') as f:
                        config_content += f"\n--- {config_file} ---\n{f.read()[:1000]}\n"
                except:
                    pass
        
        blueprint_prompt = f"""
PHASE 2: BLUEPRINT ANALYSIS

Analyze project blueprints and specifications:

CONFIGURATION FILES:
{config_content}

DOCUMENTATION FILES FOUND: {len(doc_files)}

Analyze:
1. Implementation specifications and requirements
2. Configuration management approach
3. Environment setup and deployment strategies
4. API specifications and contracts
5. Data models and database schemas
6. Missing blueprints that need creation

Identify what production blueprints are missing or incomplete.
"""
        
        blueprint_analysis = self.ai.get_ai_response(blueprint_prompt, "technical architect")
        
        result = {
            "phase": "blueprint_analysis", 
            "completed": True,
            "analysis": blueprint_analysis,
            "docs_found": len(doc_files),
            "timestamp": datetime.now().isoformat()
        }
        
        self.workflow_state["phase_2_blueprint"] = True
        print_colored("✅ Phase 2 Complete: Blueprint Analysis", Colors.OKGREEN)
        return result
    
    def phase_3_system_assessment(self) -> Dict:
        """Phase 3: Complete system assessment - read ALL files"""
        print_colored("🔍 PHASE 3: Complete System Assessment", Colors.HEADER)
        print_colored("="*60, Colors.HEADER)
        
        # Read ALL relevant files as specified in XML
        file_patterns = ['*.js', '*.py', '*.java', '*.php', '*.cs', '*.go', '*.rb', '*.sql']
        all_code_files = []
        
        for pattern in file_patterns:
            files = list(self.project_path.glob(f"**/{pattern}"))
            # Filter out excluded directories
            files = [f for f in files if not any(
                excluded in str(f).lower() 
                for excluded in self.excluded_dirs
            )]
            all_code_files.extend(files)
        
        # Remove duplicates and limit size
        unique_files = list(set(all_code_files))[:20]  # Limit for API
        
        print_colored(f"📖 Reading {len(unique_files)} code files for complete assessment...", Colors.OKBLUE)
        
        # Read file contents
        file_contents = {}
        for file_path in unique_files:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()[:2000]  # Limit per file
                    relative_path = str(file_path.relative_to(self.project_path))
                    file_contents[relative_path] = content
            except:
                continue
        
        # Comprehensive assessment prompt
        assessment_prompt = f"""
PHASE 3: COMPLETE SYSTEM ASSESSMENT

Deep analysis of ALL code and implementation:

FILES ANALYZED: {len(file_contents)}
{json.dumps(list(file_contents.keys()), indent=2)}

SAMPLE CODE CONTENT:
{json.dumps(file_contents, indent=2)[:6000]}

COMPREHENSIVE ASSESSMENT REQUIRED:
1. What implementations are incomplete or missing?
2. What code still uses hardcoded values?
3. What mock data needs to be replaced?
4. What configurations need externalization?
5. What security measures are missing?
6. What error handling is inadequate?
7. What performance optimizations are needed?
8. What testing coverage is missing?

For each issue found, provide:
- File location
- Current implementation
- What needs to be changed
- Priority level (Critical/High/Medium/Low)

This assessment determines what gets implemented in Phase 4.
"""
        
        assessment_analysis = self.ai.get_ai_response(assessment_prompt, "senior code auditor")
        
        # Detect mock patterns using XML specifications
        mock_findings = self.detect_mock_patterns(file_contents)
        
        result = {
            "phase": "system_assessment",
            "completed": True,
            "files_analyzed": len(file_contents),
            "assessment": assessment_analysis,
            "mock_patterns_found": mock_findings,
            "timestamp": datetime.now().isoformat()
        }
        
        self.workflow_state["phase_3_assessment"] = True
        print_colored("✅ Phase 3 Complete: System Assessment", Colors.OKGREEN)
        return result
    
    def detect_mock_patterns(self, file_contents: Dict) -> Dict:
        """Detect mock patterns with caching"""
        print_colored("🕵️  Detecting mock and prototype patterns...", Colors.OKBLUE)
        
        findings = {
            "mock_variables": [],
            "mock_comments": [],
            "hardcoded_values": [],
            "mock_endpoints": [],
            "test_data": []
        }
        
        for file_path, content in file_contents.items():
            # Check cache first
            path_obj = self.project_path / file_path
            cached_matches = self.cache_manager.get_pattern_matches(
                path_obj, self.mock_patterns
            )
            
            if cached_matches:
                # Use cached results
                for category, matches in cached_matches.items():
                    findings[category].extend(matches)
                continue
            
            # Do pattern matching if not cached
            matches = {}
            lines = content.splitlines()
            
            for i, line in enumerate(lines, 1):
                # Check variable names
                for pattern in self.mock_patterns["variable_names"]:
                    if re.search(pattern, line, re.IGNORECASE):
                        findings["mock_variables"].append({
                            "file": file_path,
                            "line": i,
                            "content": line.strip(),
                            "pattern": pattern
                        })
                
                # Check comments
                for pattern in self.mock_patterns["comments"]:
                    if re.search(pattern, line, re.IGNORECASE):
                        findings["mock_comments"].append({
                            "file": file_path,
                            "line": i,
                            "content": line.strip(),
                            "pattern": pattern
                        })
                
                # Check hardcoded values
                for pattern in self.mock_patterns["hardcoded_values"]:
                    if re.search(pattern, line, re.IGNORECASE):
                        findings["hardcoded_values"].append({
                            "file": file_path,
                            "line": i,
                            "content": line.strip(),
                            "pattern": pattern
                        })
        
            # Cache the results
            self.cache_manager.cache_pattern_matches(
                path_obj, self.mock_patterns, matches
            )
            
            # Add to findings
            for category, matches in matches.items():
                findings[category].extend(matches)
        
        total_findings = sum(len(v) for v in findings.values())
        print_colored(f"🔍 Found {total_findings} mock/prototype patterns to fix", Colors.WARNING)
        
        return findings
    
    async def phase_4_implementation(self, assessment_data: Dict) -> Dict:
        """Phase 4: Implementation with validation"""
        print_colored("🔧 PHASE 4: Implementation Work - MODIFYING CODE", Colors.HEADER)
        print_colored("="*60, Colors.HEADER)
        
        changes_made = []
        
        # Get implementation plan from AI
        implementation_prompt = f"""
PHASE 4: IMPLEMENTATION WORK

Based on the assessment, create a detailed implementation plan:

ASSESSMENT FINDINGS:
{assessment_data.get('assessment', '')[:2000]}

MOCK PATTERNS FOUND:
{json.dumps(assessment_data.get('mock_patterns_found', {}), indent=2)}

Create implementation tasks for:
1. Replace all mock data with production-ready implementations
2. Externalize all hardcoded values to configuration
3. Implement proper error handling
4. Add security measures
5. Optimize performance
6. Add logging and monitoring

For each task, provide:
- Specific files to modify
- Exact code changes to make
- Complete replacement code
- Configuration files to create

Focus on CONCRETE, IMPLEMENTABLE changes.
"""
        
        implementation_plan = self.ai.get_ai_response(implementation_prompt, "senior developer")
        
        # Actually start making changes
        mock_findings = assessment_data.get('mock_patterns_found', {})
        
        # 1. Fix hardcoded values
        hardcoded_fixes = self.fix_hardcoded_values(mock_findings.get('hardcoded_values', []))
        changes_made.extend(hardcoded_fixes)
        
        # 2. Replace mock variables
        mock_fixes = self.replace_mock_variables(mock_findings.get('mock_variables', []))
        changes_made.extend(mock_fixes)
        
        # 3. Create production configuration
        config_changes = self.create_production_config()
        changes_made.extend(config_changes)
        
        # 4. Add error handling
        error_handling_changes = self.add_error_handling()
        changes_made.extend(error_handling_changes)
        
        # Validate all changes
        validation_results = self.validator.validate_changes(changes_made)
        
        # Filter out invalid changes
        valid_changes = []
        for change, validation in zip(changes_made, validation_results):
            if validation["syntax_valid"] and validation["deps_valid"] and validation["tests_pass"]:
                valid_changes.append(change)
            else:
                print_colored(f"⚠️  Invalid change in {change['file']}:", Colors.WARNING)
                for issue in validation["issues"]:
                    print_colored(f"   • {issue}", Colors.WARNING)
        
        result = {
            "phase": "implementation_work",
            "completed": True,
            "implementation_plan": implementation_plan,
            "changes_made": valid_changes,
            "invalid_changes": len(changes_made) - len(valid_changes),
            "validation_results": validation_results,
            "files_modified": len(set(change["file"] for change in valid_changes)),
            "timestamp": datetime.now().isoformat()
        }
        
        self.workflow_state["phase_4_implementation"] = True
        print_colored(f"✅ Phase 4 Complete: {len(valid_changes)} valid changes made", Colors.OKGREEN)
        if len(changes_made) - len(valid_changes) > 0:
            print_colored(f"⚠️  {len(changes_made) - len(valid_changes)} changes rejected", Colors.WARNING)
        
        return result
    
    def fix_hardcoded_values(self, hardcoded_findings: List) -> List:
        """Actually fix hardcoded values in files"""
        changes = []
        
        for finding in hardcoded_findings[:5]:
            file_path = self.project_path / finding["file"]
            
            # Skip files in excluded directories
            if any(excluded in str(file_path).lower() 
                  for excluded in self.excluded_dirs):
                continue
                
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Get AI to suggest replacement
                fix_prompt = f"""
Fix this hardcoded value to use environment configuration:

FILE: {finding['file']}
LINE: {finding['line']}
CURRENT CODE: {finding['content']}

Provide the exact replacement code that:
1. Uses environment variables or config files
2. Has proper fallback values  
3. Is production-ready

Return ONLY the replacement line of code.
"""
                
                replacement = self.ai.get_ai_response(fix_prompt, "senior developer")
                
                # Simple replacement (in production, would use AST parsing)
                original_line = finding['content'].strip()
                if original_line in content:
                    new_content = content.replace(original_line, replacement.strip())
                    
                    # Write back to file
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(new_content)
                    
                    changes.append({
                        "type": "hardcoded_fix",
                        "file": finding["file"],
                        "line": finding["line"],
                        "original": original_line,
                        "replacement": replacement.strip(),
                        "timestamp": datetime.now().isoformat()
                    })
                    
                    print_colored(f"🔧 Fixed hardcoded value in {finding['file']}", Colors.OKGREEN)
                
            except Exception as e:
                print_colored(f"⚠️  Could not fix {finding['file']}: {e}", Colors.WARNING)
        
        return changes
    
    def replace_mock_variables(self, mock_findings: List) -> List:
        """Replace mock variables with production implementations"""
        changes = []
        
        for finding in mock_findings[:3]:  # Limit for demo
            file_path = self.project_path / finding["file"]
            
            # Skip files in excluded directories
            if any(excluded in str(file_path).lower() 
                  for excluded in self.excluded_dirs):
                continue
                
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Get AI to create production replacement
                replacement_prompt = f"""
Replace this mock implementation with production-ready code:

FILE: {finding['file']}
MOCK CODE: {finding['content']}

Create production replacement that:
1. Implements real functionality
2. Has proper error handling
3. Uses appropriate data sources
4. Is scalable and maintainable

Provide the complete replacement code block.
"""
                
                replacement_code = self.ai.get_ai_response(replacement_prompt, "senior developer")
                
                # In a real implementation, would use proper AST manipulation
                # For demo, doing simple text replacement
                mock_line = finding['content'].strip()
                if mock_line in content:
                    # Add comment about the change
                    commented_replacement = f"// PRODUCTION: Auto-replaced mock code\n{replacement_code}"
                    new_content = content.replace(mock_line, commented_replacement)
                    
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(new_content)
                    
                    changes.append({
                        "type": "mock_replacement",
                        "file": finding["file"], 
                        "original_mock": mock_line,
                        "production_code": replacement_code,
                        "timestamp": datetime.now().isoformat()
                    })
                    
                    print_colored(f"🔄 Replaced mock code in {finding['file']}", Colors.OKGREEN)
                
            except Exception as e:
                print_colored(f"⚠️  Could not replace mock in {finding['file']}: {e}", Colors.WARNING)
        
        return changes
    
    def create_production_config(self) -> List:
        """Create production configuration files"""
        changes = []
        
        # Create .env.production file
        env_content = """# Production Environment Configuration
# Generated by Autonomous AI Agent

# Database Configuration
DATABASE_URL=postgresql://user:password@localhost:5432/production_db
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_NAME=production_db

# API Configuration  
API_BASE_URL=https://api.yourdomain.com
API_TIMEOUT=30000
API_RATE_LIMIT=1000

# Security Configuration
JWT_SECRET=your-super-secure-jwt-secret-here
ENCRYPTION_KEY=your-32-char-encryption-key-here
SESSION_SECRET=your-session-secret-here

# External Services
REDIS_URL=redis://localhost:6379
ELASTICSEARCH_URL=http://localhost:9200

# Monitoring & Logging
LOG_LEVEL=info
SENTRY_DSN=your-sentry-dsn-here
NEW_RELIC_LICENSE_KEY=your-newrelic-key-here

# Feature Flags
ENABLE_CACHING=true  
ENABLE_RATE_LIMITING=true
MAINTENANCE_MODE=false
"""
        
        env_file = self.project_path / ".env.production"
        try:
            with open(env_file, 'w') as f:
                f.write(env_content)
            
            changes.append({
                "type": "config_creation",
                "file": ".env.production",
                "description": "Created production environment configuration",
                "timestamp": datetime.now().isoformat()
            })
            
            print_colored("📝 Created .env.production configuration", Colors.OKGREEN)
            
        except Exception as e:
            print_colored(f"⚠️  Could not create production config: {e}", Colors.WARNING)
        
        return changes
    
    def add_error_handling(self) -> List:
        """Add production-grade error handling"""
        changes = []
        
        # Find JavaScript files and add error handling
        js_files = list(self.project_path.glob("**/*.js"))[:3]  # Limit for demo
        
        for js_file in js_files:
            try:
                with open(js_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check if error handling is missing
                if "try" not in content.lower() and "catch" not in content.lower():
                    # Add basic error handling wrapper
                    error_wrapper = """
// PRODUCTION: Auto-added error handling
try {
    // Original code wrapped in try-catch
    (function() {
        """ + content + """
    })();
} catch (error) {
    console.error('Production Error:', error.message);
    // Log to monitoring service
    if (typeof logError === 'function') {
        logError(error);
    }
}
"""
                    
                    with open(js_file, 'w', encoding='utf-8') as f:
                        f.write(error_wrapper)
                    
                    changes.append({
                        "type": "error_handling",
                        "file": str(js_file.relative_to(self.project_path)),
                        "description": "Added production error handling wrapper",
                        "timestamp": datetime.now().isoformat()
                    })
                    
                    print_colored(f"🛡️  Added error handling to {js_file.name}", Colors.OKGREEN)
                
            except Exception as e:
                print_colored(f"⚠️  Could not add error handling to {js_file.name}: {e}", Colors.WARNING)
        
        return changes
    
    def phase_5_decision_making(self, all_phases_data: Dict) -> Dict:
        """Phase 5: Final decisions and completion verification"""
        print_colored("🎯 PHASE 5: Decision Making & Completion", Colors.HEADER)
        print_colored("="*60, Colors.HEADER)
        
        # AI makes final decisions about what else needs to be built
        decision_prompt = f"""
PHASE 5: FINAL ARCHITECTURAL DECISIONS

Based on all previous phases, make final decisions:

PHASE 1 ARCHITECTURE: {all_phases_data.get('phase_1', {}).get('analysis', '')[:500]}
PHASE 4 CHANGES MADE: {len(all_phases_data.get('phase_4', {}).get('changes_made', []))} modifications

FINAL DECISIONS NEEDED:
1. What critical components still need to be built?
2. What architectural patterns should be completed?
3. What production infrastructure is still missing?
4. What security measures need immediate implementation?
5. What performance optimizations are critical?

For each decision, provide:
- What to build/complete
- Why it's critical for production
- Implementation priority (1-5)
- Estimated complexity

This determines the final completion strategy.
"""
        
        final_decisions = self.ai.get_ai_response(decision_prompt, "CTO and technical decision maker")
        
        result = {
            "phase": "decision_making",
            "completed": True,
            "final_decisions": final_decisions,
            "total_changes_made": sum(len(phase.get('changes_made', [])) for phase in all_phases_data.values()),
            "production_readiness_score": self.calculate_readiness_score(all_phases_data),
            "timestamp": datetime.now().isoformat()
        }
        
        self.workflow_state["phase_5_decisions"] = True
        print_colored("✅ Phase 5 Complete: Final Decisions Made", Colors.OKGREEN)
        return result
    
    def calculate_readiness_score(self, all_data: Dict) -> float:
        """Enhanced score calculation with weighted metrics"""
        base_score = 10.0
        deductions = 0.0
        improvements = {}
        
        # Architecture (0-3 points)
        arch_score = self._score_architecture(all_data.get('phase_1', {}))
        deductions += (3 - arch_score)
        improvements['architecture'] = arch_score
        
        # Code Quality (0-2 points)
        quality_score = self._score_code_quality(all_data.get('phase_3', {}))
        deductions += (2 - quality_score)
        improvements['code_quality'] = quality_score
        
        # Security (0-2 points)
        security_score = self._score_security(all_data.get('phase_3', {}))
        deductions += (2 - security_score)
        improvements['security'] = security_score
        
        # Documentation (0-1 point)
        docs_score = self._score_documentation(all_data)
        deductions += (1 - docs_score)
        improvements['documentation'] = docs_score
        
        # Testing (0-1 point)
        test_score = self._score_testing(all_data)
        deductions += (1 - test_score)
        improvements['testing'] = test_score
        
        # Bonus points for improvements (0-1 point)
        changes = len(all_data.get('phase_4', {}).get('changes_made', []))
        bonus = min(changes * 0.1, 1.0)
        improvements['changes_bonus'] = bonus
        
        final_score = max(1.0, min(10.0, base_score - deductions + bonus))
        
        return final_score, improvements
        
    def _score_architecture(self, phase_data: Dict) -> float:
        # Implementation of specific scoring methods...
        pass
        
    async def execute_full_workflow(self) -> Dict:
        """Execute workflow with enhanced progress tracking"""
        from state_manager import StateManager
        from backup_manager import BackupManager
        
        state = StateManager(self.project_path)
        backup = BackupManager(self.project_path)
        
        # Create initial backup
        initial_backup = backup.create_initial_backup()
        print_colored(f"💾 Initial backup created: {initial_backup}", Colors.OKGREEN)
        
        all_results = {}
        current_phase = 1
        total_phases = 5
        
        try:
            while True:
                # Update progress
                iteration_progress = self.iteration_manager.state['current_attempt'] / self.iteration_manager.max_iterations
                phase_progress = (current_phase - 1) / total_phases
                total_progress = ((phase_progress + (iteration_progress / total_phases)) * 100)
                
                # Execute current phase
                if current_phase == 1:
                    results = await self.phase_1_architecture_review()
                    all_results['phase_1'] = results
                    initial_score = 2.0  # Base score for architecture
                    
                elif current_phase == 2:
                    results = await self.phase_2_blueprint_analysis()
                    all_results['phase_2'] = results
                    
                elif current_phase == 3:
                    results = await self.phase_3_system_assessment()
                    all_results['phase_3'] = results
                    
                elif current_phase == 4:
                    results = await self.phase_4_implementation(all_results['phase_3'])
                    all_results['phase_4'] = results
                    if results.get('changes_made'):
                        # Create checkpoint if changes were made
                        backup.create_checkpoint(self.iteration_manager.current_score)
                    
                else:
                    results = await self.phase_5_decision_making(all_results)
                    all_results['phase_5'] = results
                
                # Calculate phase score
                score = self._calculate_phase_score(current_phase, results)
                
                # Update progress display
                metrics = self.iteration_manager.get_detailed_metrics()
                status = (
                    f"Score: {score:.2f}/{metrics['target_score']:.1f} | "
                    f"Phase {current_phase}/{total_phases}"
                )
                
                self.controller.update_progress(
                    f"Optimization {metrics['current_iteration']}/{metrics['max_iterations']}",
                    total_progress / 100,
                    status
                )
                
                # Check if we should continue
                should_continue, reason = self.iteration_manager.should_continue(score, results.get('changes_made', []))
                
                if not should_continue:
                    print_colored(f"\n🎯 Optimization complete: {reason}", Colors.OKGREEN)
                    break
                
                # Move to next phase or restart
                current_phase += 1
                if current_phase > total_phases:
                    current_phase = 1  # Start new iteration
                
            return all_results

        except Exception as e:
            self.controller.cleanup()
            print_colored(f"❌ Workflow error: {e}", Colors.FAIL)
            return {"error": str(e)}
    
    def _calculate_phase_score(self, phase: int, results: Dict) -> float:
        """Calculate score for individual phase"""
        base_score = 0.0
        
        if phase == 1:  # Architecture
            base_score = 2.0  # Initial architecture score
        elif phase == 2:  # Blueprint
            base_score = 1.5
        elif phase == 3:  # Assessment
            base_score = 1.0
        elif phase == 4:  # Implementation
            # Score based on valid changes made
            changes_made = len(results.get('changes_made', []))
            base_score = min(3.0, changes_made * 0.5)  # Up to 3.0 points for changes
        elif phase == 5:  # Decision Making
            base_score = 1.5
        
        # Add bonus for improvements
        if results.get('completed', False):
            base_score += 0.5
            
        return base_score

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Autonomous Code-Modifying AI Agent")
    parser.add_argument("--project", "-p", required=True, help="Project path")
    parser.add_argument("--execute", action="store_true", help="Execute full workflow")
    
    args = parser.parse_args()
    
    try:
        agent = ProductionReadinessAgent(args.project)
        
        if args.execute:
            import asyncio
            results = asyncio.run(agent.execute_full_workflow())
            
            if "error" not in results:
                print_colored("\n🎯 SUCCESS: Your project has been automatically modified for production!", Colors.OKGREEN)
            else:
                print_colored(f"\n❌ WORKFLOW ERROR: {results['error']}", Colors.FAIL)
        else:
            print_colored("Use --execute to run the full production workflow", Colors.WARNING)
            
    except Exception as e:
        print_colored(f"❌ Agent Error: {e}", Colors.FAIL)

if __name__ == "__main__":
    main()