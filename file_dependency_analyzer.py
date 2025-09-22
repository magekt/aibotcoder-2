#!/usr/bin/env python3
"""
File Dependency Analyzer for AI Bot Coder Project
Analyzes file usage patterns and dependencies to identify essential vs redundant files
"""

import ast
import os
import json
import re
from pathlib import Path
from typing import Dict, List, Set, Optional
from dataclasses import dataclass, asdict

@dataclass
class FileMetadata:
    """Metadata for analyzed files"""
    path: str
    size: int
    type: str
    imports: List[str]
    exports: List[str] 
    references: List[str]
    is_essential: bool = False
    essentiality_score: float = 0.0

class DependencyGraph:
    """Analyzes and tracks file dependencies"""

    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.files = {}
        self.dependency_map = {}

    def analyze_imports(self, file_path: Path) -> List[str]:
        """Parse Python file imports"""
        imports = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                tree = ast.parse(f.read())

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.append(node.module)

        except Exception as e:
            print(f"Error parsing {file_path}: {e}")

        return imports

    def track_function_calls(self, codebase: Dict[str, str]) -> Dict[str, List[str]]:
        """Track function calls across codebase"""
        call_graph = {}

        for file_path, content in codebase.items():
            calls = []
            try:
                tree = ast.parse(content)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Call):
                        if isinstance(node.func, ast.Name):
                            calls.append(node.func.id)
                        elif isinstance(node.func, ast.Attribute):
                            calls.append(node.func.attr)

                call_graph[file_path] = calls
            except Exception:
                call_graph[file_path] = []

        return call_graph

    def identify_unused_files(self, dependency_graph: Dict) -> List[str]:
        """Identify files with no incoming references"""
        referenced_files = set()
        all_files = set(dependency_graph.keys())

        for file_path, deps in dependency_graph.items():
            referenced_files.update(deps)

        return list(all_files - referenced_files)

class FileUsageTracker:
    """Track file usage patterns"""

    def __init__(self):
        self.usage_patterns = {}

    def analyze_file_usage(self, project_path: str) -> Dict:
        """Analyze how files are used in the project"""
        usage_data = {}
        project_path = Path(project_path)

        for file_path in project_path.rglob("*.py"):
            if file_path.is_file():
                usage_data[str(file_path)] = {
                    "size": file_path.stat().st_size,
                    "modified": file_path.stat().st_mtime,
                    "imports": self._count_imports(file_path),
                    "functions": self._count_functions(file_path),
                    "classes": self._count_classes(file_path)
                }

        return usage_data

    def _count_imports(self, file_path: Path) -> int:
        """Count import statements in file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                tree = ast.parse(f.read())
            return sum(1 for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom)))
        except:
            return 0

    def _count_functions(self, file_path: Path) -> int:
        """Count function definitions in file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                tree = ast.parse(f.read())
            return sum(1 for node in ast.walk(tree) if isinstance(node, ast.FunctionDef))
        except:
            return 0

    def _count_classes(self, file_path: Path) -> int:
        """Count class definitions in file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                tree = ast.parse(f.read())
            return sum(1 for node in ast.walk(tree) if isinstance(node, ast.ClassDef))
        except:
            return 0

class OrphanFileDetector:
    """Detect orphaned files with no dependencies"""

    def __init__(self):
        self.orphaned_files = []

    def find_orphans(self, dependency_map: Dict, entry_points: List[str]) -> List[str]:
        """Find files not reachable from entry points"""
        reachable = set()
        to_visit = set(entry_points)

        while to_visit:
            current = to_visit.pop()
            if current not in reachable:
                reachable.add(current)
                if current in dependency_map:
                    to_visit.update(dependency_map[current])

        all_files = set(dependency_map.keys())
        orphaned = all_files - reachable

        return list(orphaned)

def analyze_file_dependencies(project_path: str) -> Dict:
    """Main function to analyze file dependencies"""
    analyzer = DependencyGraph(project_path)
    tracker = FileUsageTracker()
    orphan_detector = OrphanFileDetector()

    # Analyze usage patterns
    usage_data = tracker.analyze_file_usage(project_path)

    # Build dependency map
    dependency_map = {}
    for file_path in Path(project_path).rglob("*.py"):
        if file_path.is_file():
            imports = analyzer.analyze_imports(file_path)
            dependency_map[str(file_path)] = imports

    # Find orphaned files
    entry_points = [
        str(Path(project_path) / "ai-code-bot"),
        str(Path(project_path) / "simple_ai_coder.py"),
        str(Path(project_path) / "ai_coder_agent.py")
    ]
    orphaned = orphan_detector.find_orphans(dependency_map, entry_points)

    return {
        "usage_data": usage_data,
        "dependency_map": dependency_map,
        "orphaned_files": orphaned,
        "analysis_summary": {
            "total_files": len(usage_data),
            "orphaned_count": len(orphaned),
            "dependency_chains": len(dependency_map)
        }
    }

if __name__ == "__main__":
    import sys
    project_path = sys.argv[1] if len(sys.argv) > 1 else "."
    result = analyze_file_dependencies(project_path)
    print(json.dumps(result, indent=2))
