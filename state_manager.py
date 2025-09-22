#!/usr/bin/env python3
"""State management for AI code modifications"""

import json
import time
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import hashlib

class StateManager:
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.state_dir = self.project_path / ".ai_state"
        self.state_dir.mkdir(exist_ok=True)
        self.current_state = self.load_state()
        
    def load_state(self) -> Dict:
        """Load existing state or create new"""
        state_file = self.state_dir / "optimization_state.json"
        if state_file.exists():
            with open(state_file) as f:
                return json.load(f)
                
        return {
            "iterations": [],
            "files_modified": {},
            "scores": [],
            "changes": [],
            "start_time": datetime.now().isoformat()
        }
    
    def save_state(self):
        """Save current state"""
        state_file = self.state_dir / "optimization_state.json"
        with open(state_file, 'w') as f:
            json.dump(self.current_state, f, indent=2)
            
    def track_change(self, file_path: str, change_type: str, 
                    original: str, modified: str) -> bool:
        """Track a single file change"""
        file_hash = hashlib.md5(original.encode()).hexdigest()
        
        # Check if same change was made before
        for change in self.current_state["changes"]:
            if (change["file"] == file_path and 
                change["original_hash"] == file_hash and
                change["modified"] == modified):
                return False  # Duplicate change
        
        change_record = {
            "timestamp": datetime.now().isoformat(),
            "file": file_path,
            "type": change_type,
            "original_hash": file_hash,
            "modified": modified
        }
        
        self.current_state["changes"].append(change_record)
        self.current_state["files_modified"][file_path] = True
        self.save_state()
        return True
        
    def record_score(self, score: float, attempt: int,
                    improvements: Dict) -> Dict:
        """Record score and check improvement velocity"""
        score_record = {
            "attempt": attempt,
            "score": score,
            "timestamp": datetime.now().isoformat(),
            "improvements": improvements
        }
        
        self.current_state["scores"].append(score_record)
        
        # Calculate improvement metrics
        metrics = self.calculate_improvement_metrics()
        self.save_state()
        
        return metrics
    
    def calculate_improvement_metrics(self) -> Dict:
        """Calculate improvement velocity and patterns"""
        scores = self.current_state["scores"]
        if len(scores) < 2:
            return {"velocity": 0, "slowing": False}
            
        recent_scores = scores[-3:]  # Last 3 scores
        improvements = [s["score"] - scores[i-1]["score"] 
                       for i, s in enumerate(recent_scores[1:], 1)]
        
        velocity = sum(improvements) / len(improvements)
        slowing = all(improvements[i] <= improvements[i-1] 
                     for i in range(1, len(improvements)))
        
        return {
            "velocity": velocity,
            "slowing": slowing,
            "improvements": improvements
        }
        
    def should_continue(self, current_score: float,
                       unchanged_count: int) -> bool:
        """Determine if optimization should continue"""
        metrics = self.calculate_improvement_metrics()
        
        # Stop conditions:
        # 1. No meaningful changes in last 3 iterations
        if unchanged_count >= 3:
            return False
            
        # 2. Improvement velocity too low
        if metrics["velocity"] < 0.1 and metrics["slowing"]:
            return False
            
        # 3. Too many duplicate changes
        recent_changes = len([c for c in self.current_state["changes"][-10:]
                            if c["type"] == "duplicate"])
        if recent_changes > 5:
            return False
            
        return True
