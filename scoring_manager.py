#!/usr/bin/env python3
"""Advanced scoring system with weighted metrics and progress tracking"""

import json
from pathlib import Path
from typing import Dict, List, Tuple
from datetime import datetime
import hashlib
import ast
from dataclasses import dataclass, asdict

@dataclass
class ChangeMetrics:
    """Metrics for a single code change"""
    type: str
    file: str
    impact_score: float
    complexity_score: float
    risk_score: float
    timestamp: str
    hash: str

class ScoringManager:
    """Manages scoring and improvements tracking"""
    
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.scores_file = self.project_path / ".ai_scores.json"
        self.load_scores()
        
        # Change type weights (normalized to 1.0 total)
        self.change_weights = {
            "security_fix": 0.25,      # Security fixes highest priority
            "performance_fix": 0.20,    # Performance improvements
            "error_handling": 0.15,     # Error handling and resilience
            "code_quality": 0.15,       # Code quality improvements
            "documentation": 0.10,      # Documentation improvements
            "test_coverage": 0.10,      # Test coverage
            "config_change": 0.05       # Configuration changes
        }
        
        # Initialize or load history
        self.score_history = self.load_history()
        
    def load_scores(self):
        """Load existing scores"""
        if self.scores_file.exists():
            with open(self.scores_file) as f:
                self.scores = json.load(f)
        else:
            self.scores = {
                'iterations': [],
                'best_score': 0.0,
                'starting_score': None
            }
    
    def save_scores(self):
        """Save current scores"""
        with open(self.scores_file, 'w') as f:
            json.dump(self.scores, f, indent=2)
            
    def load_history(self) -> Dict:
        """Load scoring history from file"""
        if self.history_file.exists():
            try:
                with open(self.history_file) as f:
                    return json.load(f)
            except:
                return self._init_history()
        return self._init_history()
    
    def _init_history(self) -> Dict:
        """Initialize new scoring history"""
        return {
            'iterations': [],
            'cumulative_score': 0.0,
            'best_score': 0.0,
            'changes': [],
            'start_time': datetime.now().isoformat()
        }
    
    def save_history(self):
        """Save scoring history to file"""
        with open(self.history_file, 'w') as f:
            json.dump(self.score_history, f, indent=2)
    
    def calculate_change_score(self, change: Dict) -> ChangeMetrics:
        """Calculate comprehensive score for a single change"""
        change_type = change.get('type', 'code_quality')
        weight = self.change_weights.get(change_type, 0.1)
        
        # Calculate impact score (0-1)
        impact_score = self._calculate_impact(change)
        
        # Calculate complexity score (0-1)
        complexity_score = self._calculate_complexity(change)
        
        # Calculate risk score (0-1)
        risk_score = self._calculate_risk(change)
        
        # Create change hash for deduplication
        change_hash = self._hash_change(change)
        
        return ChangeMetrics(
            type=change_type,
            file=change['file'],
            impact_score=impact_score * weight,
            complexity_score=complexity_score,
            risk_score=risk_score,
            timestamp=datetime.now().isoformat(),
            hash=change_hash
        )
    
    def _calculate_impact(self, change: Dict) -> float:
        """Calculate change impact score"""
        impact = 0.5  # Base impact
        
        # Increase impact for critical paths
        if any(critical in change['file'].lower() 
               for critical in ['security', 'auth', 'core', 'main']):
            impact += 0.2
            
        # Increase for wide-reaching changes
        if change.get('files_affected', 1) > 1:
            impact += 0.1 * min(change['files_affected'], 5)
            
        # Adjust for test coverage
        if change.get('adds_tests', False):
            impact += 0.1
            
        return min(impact, 1.0)
    
    def _calculate_complexity(self, change: Dict) -> float:
        """Calculate code complexity impact"""
        if 'original' not in change or 'replacement' not in change:
            return 0.5
            
        try:
            # Parse code and analyze complexity
            orig_complexity = self._analyze_code_complexity(change['original'])
            new_complexity = self._analyze_code_complexity(change['replacement'])
            
            # Lower complexity is better
            if new_complexity < orig_complexity:
                return 0.8
            elif new_complexity > orig_complexity:
                return 0.3
            return 0.5
            
        except:
            return 0.5
    
    def _analyze_code_complexity(self, code: str) -> float:
        """Analyze code complexity using AST"""
        try:
            tree = ast.parse(code)
            
            # Count various complexity indicators
            node_count = 0
            depth = 0
            max_depth = 0
            
            for node in ast.walk(tree):
                node_count += 1
                
                # Track nesting depth
                if isinstance(node, (ast.For, ast.While, ast.If, ast.Try)):
                    depth += 1
                    max_depth = max(max_depth, depth)
                
            # Normalize complexity score (0-1)
            complexity = (node_count / 100.0 + max_depth / 5.0) / 2
            return min(complexity, 1.0)
            
        except:
            return 0.5
    
    def _calculate_risk(self, change: Dict) -> float:
        """Calculate change risk score"""
        risk = 0.3  # Base risk
        
        # Higher risk for certain patterns
        risky_patterns = [
            'password', 'credential', 'token', 'secret',  # Security
            'delete', 'drop', 'remove',                   # Destructive
            'async', 'thread', 'lock',                    # Concurrency
            'global', 'static'                            # State
        ]
        
        if any(pattern in str(change).lower() for pattern in risky_patterns):
            risk += 0.2
            
        # Higher risk for large changes
        if len(str(change.get('replacement', ''))) > 500:
            risk += 0.2
            
        # Higher risk without tests
        if not change.get('adds_tests', False):
            risk += 0.1
            
        return min(risk, 1.0)
    
    def _hash_change(self, change: Dict) -> str:
        """Create hash of change for deduplication"""
        relevant_data = {
            'file': change.get('file', ''),
            'type': change.get('type', ''),
            'replacement': change.get('replacement', '')
        }
        return hashlib.md5(
            json.dumps(relevant_data, sort_keys=True).encode()
        ).hexdigest()
    
    def calculate_iteration_score(self, changes: List[Dict]) -> Tuple[float, Dict]:
        """Calculate score based on changes made"""
        base_score = 3.0  # Start with base score
        
        if not self.scores['starting_score']:
            self.scores['starting_score'] = base_score
            
        # Calculate improvements
        improvements = {
            'error_handling': len([c for c in changes if c['type'] == 'error_handling']) * 0.5,
            'security': len([c for c in changes if c['type'] == 'security']) * 0.7,
            'config': len([c for c in changes if c['type'] == 'config_creation']) * 0.3,
            'hardcoded': len([c for c in changes if c['type'] == 'hardcoded_fix']) * 0.4,
            'mock': len([c for c in changes if c['type'] == 'mock_replacement']) * 0.5
        }
        
        # Calculate total score
        score = base_score + sum(improvements.values())
        score = min(10.0, max(0.0, score))  # Keep between 0-10
        
        # Track iteration
        self.scores['iterations'].append({
            'timestamp': datetime.now().isoformat(),
            'score': score,
            'changes_count': len(changes),
            'improvements': improvements
        })
        
        # Update best score
        if score > self.scores['best_score']:
            self.scores['best_score'] = score
            
        self.save_scores()
        return score, improvements
    
    def get_progress_metrics(self) -> Dict:
        """Get comprehensive progress metrics"""
        if not self.score_history['iterations']:
            return {
                'best_score': 0.0,
                'current_score': 0.0,
                'cumulative_score': 0.0,
                'total_changes': 0,
                'unique_changes': 0,
                'iterations': 0
            }
        
        recent_iterations = self.score_history['iterations'][-3:]
        score_velocity = 0.0
        
        if len(recent_iterations) >= 2:
            score_changes = [b['score'] - a['score'] 
                           for a, b in zip(recent_iterations[:-1], recent_iterations[1:])]
            score_velocity = sum(score_changes) / len(score_changes)
        
        return {
            'best_score': self.score_history['best_score'],
            'current_score': self.score_history['iterations'][-1]['score'],
            'cumulative_score': self.score_history['cumulative_score'],
            'total_changes': sum(it['metrics']['changes'] 
                               for it in self.score_history['iterations']),
            'unique_changes': sum(it['metrics']['unique_changes'] 
                                for it in self.score_history['iterations']),
            'iterations': len(self.score_history['iterations']),
            'score_velocity': score_velocity,
            'recent_metrics': [it['metrics'] for it in recent_iterations]
        }
            'cumulative_score': self.score_history['cumulative_score'],
            'total_changes': sum(it['metrics']['changes'] 
                               for it in self.score_history['iterations']),
            'unique_changes': sum(it['metrics']['unique_changes'] 
                                for it in self.score_history['iterations']),
            'iterations': len(self.score_history['iterations']),
            'score_velocity': score_velocity,
            'recent_metrics': [it['metrics'] for it in recent_iterations]
        }
