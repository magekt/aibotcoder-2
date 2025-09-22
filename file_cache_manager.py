#!/usr/bin/env python3
"""Intelligent file caching system with content and analysis caching"""

import os
import hashlib
import json
import time
from pathlib import Path
from typing import Dict, Optional, Any
from datetime import datetime, timedelta

class FileCacheManager:
    """Manages intelligent file caching and analysis results"""
    
    def __init__(self, project_path: str, cache_ttl_hours: int = 24):
        self.project_path = Path(project_path)
        self.cache_dir = self.project_path / ".ai_cache"
        self.cache_dir.mkdir(exist_ok=True)
        
        self.file_cache_path = self.cache_dir / "file_cache.json"
        self.analysis_cache_path = self.cache_dir / "analysis_cache.json"
        self.pattern_cache_path = self.cache_dir / "pattern_cache.json"
        
        self.cache_ttl = timedelta(hours=cache_ttl_hours)
        self.file_cache = self.load_cache(self.file_cache_path)
        self.analysis_cache = self.load_cache(self.analysis_cache_path)
        self.pattern_cache = self.load_cache(self.pattern_cache_path)
    
    def load_cache(self, cache_path: Path) -> Dict:
        """Load cache from disk"""
        if cache_path.exists():
            try:
                with open(cache_path) as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def save_cache(self, cache_data: Dict, cache_path: Path):
        """Save cache to disk"""
        with open(cache_path, 'w') as f:
            json.dump(cache_data, f, indent=2)
    
    def get_file_content(self, file_path: Path) -> Optional[str]:
        """Get file content from cache if valid"""
        rel_path = str(file_path.relative_to(self.project_path))
        cache_entry = self.file_cache.get(rel_path)
        
        if cache_entry:
            # Check if cache is still valid
            cached_time = datetime.fromisoformat(cache_entry["timestamp"])
            file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
            
            if (datetime.now() - cached_time < self.cache_ttl and 
                file_mtime <= cached_time):
                return cache_entry["content"]
        
        return None
    
    def cache_file_content(self, file_path: Path, content: str):
        """Cache file content with hash and timestamp"""
        rel_path = str(file_path.relative_to(self.project_path))
        content_hash = hashlib.md5(content.encode()).hexdigest()
        
        self.file_cache[rel_path] = {
            "content": content,
            "hash": content_hash,
            "size": len(content),
            "timestamp": datetime.now().isoformat()
        }
        
        self.save_cache(self.file_cache, self.file_cache_path)
    
    def get_analysis_result(self, analysis_key: str, parameters: Dict) -> Optional[Dict]:
        """Get cached analysis result if valid"""
        param_hash = hashlib.md5(json.dumps(parameters, sort_keys=True).encode()).hexdigest()
        cache_key = f"{analysis_key}_{param_hash}"
        
        cached = self.analysis_cache.get(cache_key)
        if cached:
            cached_time = datetime.fromisoformat(cached["timestamp"])
            if datetime.now() - cached_time < self.cache_ttl:
                return cached["result"]
        
        return None
    
    def cache_analysis_result(self, analysis_key: str, parameters: Dict, result: Any):
        """Cache analysis result with parameters"""
        param_hash = hashlib.md5(json.dumps(parameters, sort_keys=True).encode()).hexdigest()
        cache_key = f"{analysis_key}_{param_hash}"
        
        self.analysis_cache[cache_key] = {
            "result": result,
            "parameters": parameters,
            "timestamp": datetime.now().isoformat()
        }
        
        self.save_cache(self.analysis_cache, self.analysis_cache_path)
    
    def get_pattern_matches(self, file_path: Path, patterns: Dict[str, List[str]]) -> Optional[Dict]:
        """Get cached pattern matching results"""
        rel_path = str(file_path.relative_to(self.project_path))
        patterns_hash = hashlib.md5(json.dumps(patterns, sort_keys=True).encode()).hexdigest()
        cache_key = f"{rel_path}_{patterns_hash}"
        
        cached = self.pattern_cache.get(cache_key)
        if cached:
            cached_time = datetime.fromisoformat(cached["timestamp"])
            file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
            
            if (datetime.now() - cached_time < self.cache_ttl and 
                file_mtime <= cached_time):
                return cached["matches"]
        
        return None
    
    def cache_pattern_matches(self, file_path: Path, patterns: Dict[str, List[str]], 
                            matches: Dict):
        """Cache pattern matching results"""
        rel_path = str(file_path.relative_to(self.project_path))
        patterns_hash = hashlib.md5(json.dumps(patterns, sort_keys=True).encode()).hexdigest()
        cache_key = f"{rel_path}_{patterns_hash}"
        
        self.pattern_cache[cache_key] = {
            "matches": matches,
            "patterns": patterns,
            "timestamp": datetime.now().isoformat()
        }
        
        self.save_cache(self.pattern_cache, self.pattern_cache_path)
    
    def cleanup_old_cache(self):
        """Remove expired cache entries"""
        now = datetime.now()
        
        # Clean file cache
        self.file_cache = {
            path: entry for path, entry in self.file_cache.items()
            if now - datetime.fromisoformat(entry["timestamp"]) < self.cache_ttl
        }
        
        # Clean analysis cache
        self.analysis_cache = {
            key: entry for key, entry in self.analysis_cache.items()
            if now - datetime.fromisoformat(entry["timestamp"]) < self.cache_ttl
        }
        
        # Clean pattern cache
        self.pattern_cache = {
            key: entry for key, entry in self.pattern_cache.items()
            if now - datetime.fromisoformat(entry["timestamp"]) < self.cache_ttl
        }
        
        # Save cleaned caches
        self.save_cache(self.file_cache, self.file_cache_path)
        self.save_cache(self.analysis_cache, self.analysis_cache_path)
        self.save_cache(self.pattern_cache, self.pattern_cache_path)
