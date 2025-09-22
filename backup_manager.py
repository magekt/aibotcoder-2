#!/usr/bin/env python3
"""Intelligent backup management with selective rollback"""

import shutil
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import hashlib

class BackupManager:
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.backup_dir = self.project_path.parent / f"{self.project_path.name}_backups"
        self.backup_dir.mkdir(exist_ok=True)
        self.changes_log = self.backup_dir / "changes.json"
        self.load_changes()
        
    def load_changes(self):
        """Load change history"""
        if self.changes_log.exists():
            with open(self.changes_log) as f:
                self.changes = json.load(f)
        else:
            self.changes = []
            
    def save_changes(self):
        """Save change history"""
        with open(self.changes_log, 'w') as f:
            json.dump(self.changes, f, indent=2)
            
    def create_initial_backup(self) -> str:
        """Create initial full backup"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.backup_dir / f"initial_{timestamp}"
        
        shutil.copytree(self.project_path, backup_path)
        
        self.changes.append({
            "type": "initial",
            "timestamp": timestamp,
            "path": str(backup_path)
        })
        self.save_changes()
        
        return str(backup_path)
        
    def create_checkpoint(self, score: float) -> Optional[str]:
        """Create checkpoint backup if significant improvement"""
        if not self.changes or score > float(self.changes[-1].get("score", 0)) + 0.5:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            checkpoint_path = self.backup_dir / f"checkpoint_{score:.1f}_{timestamp}"
            
            shutil.copytree(self.project_path, checkpoint_path)
            
            self.changes.append({
                "type": "checkpoint",
                "timestamp": timestamp,
                "score": score,
                "path": str(checkpoint_path)
            })
            self.save_changes()
            
            return str(checkpoint_path)
        return None
        
    def cleanup_old_backups(self):
        """Remove unnecessary backups"""
        # Keep initial and last 2 checkpoints
        keep_paths = set()
        checkpoints = [c for c in self.changes if c["type"] == "checkpoint"]
        
        if self.changes:
            keep_paths.add(self.changes[0]["path"])  # Initial backup
        
        if len(checkpoints) > 2:
            for checkpoint in checkpoints[-2:]:
                keep_paths.add(checkpoint["path"])
                
        # Remove others
        for entry in self.backup_dir.iterdir():
            if str(entry) not in keep_paths:
                shutil.rmtree(entry)
                
    def rollback_file(self, file_path: str, version: str) -> bool:
        """Rollback single file to specific version"""
        rel_path = Path(file_path).relative_to(self.project_path)
        backup_path = Path(version) / rel_path
        
        if backup_path.exists():
            shutil.copy2(backup_path, file_path)
            return True
        return False
