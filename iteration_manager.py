import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import hashlib

class IterationManager:
    """Manages iteration convergence and improvement tracking"""
    
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.state_dir = self.project_path / ".ai_state"
        self.state_dir.mkdir(exist_ok=True)
        self.history_file = self.state_dir / "iteration_history.json"
        
        # Load or initialize history
        self.history = self.load_history()
        
        # Convergence settings
        self.max_iterations = 20
        self.min_improvement_velocity = 0.1
        self.max_unchanged_iterations = 3
        self.change_detection_threshold = 0.05
        
        # Exponential backoff settings
        self.base_wait_time = 5  # seconds
        self.max_wait_time = 300  # 5 minutes
        self.backoff_factor = 2
        
        # Initialize counters
        self.current_iteration = len(self.history['iterations'])
        self.unchanged_count = 0
        self.last_wait_time = self.base_wait_time
        
        # Initialize state and metrics
        self.state = {
            'phase': 1,
            'total_phases': 5,
            'phase_complete': False,
            'current_attempt': 0,
            'changes_made': 0,
            'last_change_hash': None
        }
        
        # Initialize scores with better defaults
        self.target_score = 9.0  # Production target
        self.starting_score = 2.0  # Minimum starting score
        self.current_score = 2.0
        self.best_score = 2.0
        self.last_improvement = 0.0
        self.total_improvements = 0.0
        
        # Load previous state if exists
        self._load_state()
    
    def _load_state(self):
        """Load previous state if exists"""
        state_file = self.state_dir / "iteration_state.json"
        if state_file.exists():
            try:
                with open(state_file) as f:
                    saved_state = json.load(f)
                    self.starting_score = saved_state.get('starting_score', 0.0)
                    self.current_score = saved_state.get('current_score', 0.0)
                    self.best_score = saved_state.get('best_score', 0.0)
            except:
                pass
    
    def load_history(self) -> Dict:
        """Load iteration history from file"""
        if self.history_file.exists():
            with open(self.history_file) as f:
                return json.load(f)
        return {
            'iterations': [],
            'cumulative_score': 0,
            'best_score': 0,
            'changes_made': [],
            'start_time': datetime.now().isoformat()
        }
    
    def save_history(self):
        """Save iteration history to file"""
        with open(self.history_file, 'w') as f:
            json.dump(self.history, f, indent=2)
    
    def get_detailed_metrics(self) -> Dict:
        """Get detailed iteration metrics"""
        return {
            'current_iteration': self.current_iteration,
            'max_iterations': self.max_iterations,
            'target_score': self.target_score,
            'best_score': self.best_score,
            'starting_score': self.starting_score,
            'last_improvement': self.last_improvement,
            'total_improvements': self.total_improvements,
            'unchanged_streak': self.unchanged_count,
            'progress_pct': (self.current_iteration / self.max_iterations) * 100,
            'score_pct': (self.best_score / self.target_score) * 100
        }
    
    def should_continue(self, current_score: float, changes: List[Dict]) -> Tuple[bool, str]:
        """Enhanced continuation check with better improvement detection"""
        self.state['current_attempt'] += 1
        
        # Calculate improvement (allow small improvements)
        improvement = max(0.0, current_score - self.current_score)
        self.last_improvement = improvement
        self.current_score = current_score
        
        if current_score > self.best_score:
            self.total_improvements += improvement
            self.best_score = current_score
            self.unchanged_count = 0
            return True, f"Score improved by {improvement:.2f} points"
            
        self.unchanged_count += 1
        
        # More lenient thresholds
        if self.unchanged_count >= self.max_unchanged_iterations:
            if self.best_score >= self.target_score * 0.8:  # 80% of target is good enough
                return False, f"Achieved good score of {self.best_score:.1f}"
            return False, f"No improvements after {self.unchanged_count} attempts"
            
        if self.state['current_attempt'] >= self.max_iterations:
            return False, "Maximum iterations reached"
        
        # Continue if still making progress
        return True, "Continuing optimization"

    def calculate_improvement_velocity(self) -> float:
        """Calculate score improvement velocity"""
        if len(self.history['iterations']) < 2:
            return float('inf')  # Always continue on first iteration
        
        recent_scores = [i['score'] for i in self.history['iterations'][-3:]]
        improvements = [b - a for a, b in zip(recent_scores[:-1], recent_scores[1:])]
        
        if not improvements:
            return 0
        
        # Calculate weighted average of recent improvements
        weights = [0.7, 0.3]  # More weight to recent improvements
        velocity = sum(i * w for i, w in zip(improvements, weights)) / sum(weights)
        
        return velocity
    
    def _hash_change(self, change: Dict) -> str:
        """Create hash of change to detect duplicates"""
        relevant_data = {
            'file': change.get('file', ''),
            'type': change.get('type', ''),
            'content': change.get('content', '')
        }
        return hashlib.md5(json.dumps(relevant_data, sort_keys=True).encode()).hexdigest()
    
    def _get_backoff_time(self) -> float:
        """Calculate exponential backoff time"""
        if self.unchanged_count == 0:
            self.last_wait_time = self.base_wait_time
            return 0
        
        # Exponential backoff
        self.last_wait_time = min(
            self.last_wait_time * self.backoff_factor,
            self.max_wait_time
        )
        
        return self.last_wait_time
    
    def get_progress_metrics(self) -> Dict:
        """Get current progress metrics"""
        if not self.history['iterations']:
            return {
                'iteration': 0,
                'best_score': 0,
                'velocity': 0,
                'unchanged_streak': 0,
                'progress_pct': 0
            }
        
        return {
            'iteration': self.current_iteration,
            'best_score': self.history['best_score'],
            'velocity': self.calculate_improvement_velocity(),
            'unchanged_streak': self.unchanged_count,
            'progress_pct': (self.current_iteration / self.max_iterations) * 100
        }
            return {
                'iteration': 0,
                'best_score': 0,
                'velocity': 0,
                'unchanged_streak': 0,
                'progress_pct': 0
            }
        
        return {
            'iteration': self.current_iteration,
            'best_score': self.history['best_score'],
            'velocity': self.calculate_improvement_velocity(),
            'unchanged_streak': self.unchanged_count,
            'progress_pct': (self.current_iteration / self.max_iterations) * 100
        }
