# code_quality.py
import os
import ast
import subprocess
from typing import Dict, List, Any
from pathlib import Path
import json
import re
from collections import defaultdict
import radon.complexity as radon_cc
import radon.metrics as radon_metrics
from radon.raw import analyze
from pylint import epylint as lint
import bandit
from bandit.core import manager

class CodeQualityAnalyzer:
    def __init__(self):
        self.supported_languages = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            '.go': 'go',
            '.rs': 'rust',
            '.rb': 'ruby',
            '.php': 'php'
        }
        
    def analyze_repository(self, repo_path: str) -> Dict[str, Any]:
        """Comprehensive code quality analysis"""
        analysis = {
            "overall_score": 0,
            "metrics": {},
            "issues": [],
            "suggestions": [],
            "file_analysis": {},
            "patterns": {},
            "best_practices": {},
            "refactoring_opportunities": [],
            "test_coverage": {},
            "code_smells": [],
            "duplicate_code": [],
            "security_issues": []
        }
        
        # Analyze each file
        for root, dirs, files in os.walk(repo_path):
            # Skip hidden directories and common ignore patterns
            dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['node_modules', 'venv', '__pycache__']]
            
            for file in files:
                file_path = os.path.join(root, file)
                ext = os.path.splitext(file)[1]
                
                if ext in self.supported_languages:
                    file_analysis = self._analyze_file(file_path, ext)
                    if file_analysis:
                        rel_path = os.path.relpath(file_path, repo_path)
                        analysis["file_analysis"][rel_path] = file_analysis
        
        # Aggregate metrics
        analysis["metrics"] = self._aggregate_metrics(analysis["file_analysis"])
        
        # Detect patterns and anti-patterns
        analysis["patterns"] = self._detect_patterns(repo_path)
        
        # Check best practices
        analysis["best_practices"] = self._check_best_practices(repo_path)
        
        # Find refactoring opportunities
        analysis["refactoring_opportunities"] = self._find_refactoring_opportunities(analysis["file_analysis"])
        
        # Detect code smells
        analysis["code_smells"] = self._detect_code_smells(analysis["file_analysis"])
        
        # Find duplicate code
        analysis["duplicate_code"] = self._find_duplicates(repo_path)
        
        # Security analysis
        analysis["security_issues"] = self._security_scan(repo_path)
        
        # Calculate overall score
        analysis["overall_score"] = self._calculate_overall_score(analysis)
        
        # Generate suggestions
        analysis["suggestions"] = self._generate_suggestions(analysis)
        
        return analysis
    
    def _analyze_file(self, file_path: str, ext: str) -> Dict:
        """Analyze individual file"""
        analysis = {
            "language": self.supported_languages.get(ext),
            "metrics": {},
            "complexity": {},
            "issues": [],
            "quality_score": 0
        }
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            if ext == '.py':
                analysis = self._analyze_python_file(file_path, content)
            elif ext in ['.js', '.ts']:
                analysis = self._analyze_javascript_file(file_path, content)
            elif ext == '.java':
                analysis = self._analyze_java_file(file_path, content)
            else:
                # Basic analysis for other languages
                analysis["metrics"] = self._basic_metrics(content)
        except Exception as e:
            analysis["issues"].append(f"Error analyzing file: {str(e)}")
        
        return analysis
    
    def _analyze_python_file(self, file_path: str, content: str) -> Dict:
        """Detailed Python file analysis"""
        analysis = {
            "language": "python",
            "metrics": {},
            "complexity": {},
            "issues": [],
            "quality_score": 0,
            "maintainability_index": 0,
            "cyclomatic_complexity": [],
            "cognitive_complexity": 0
        }
        
        try:
            # Basic metrics using radon
            raw_metrics = analyze(content)
            analysis["metrics"] = {
                "loc": raw_metrics.loc,
                "lloc": raw_metrics.lloc,
                "sloc": raw_metrics.sloc,
                "comments": raw_metrics.comments,
                "multi": raw_metrics.multi,
                "blank": raw_metrics.blank,
                "single_comments": raw_metrics.single_comments
            }
            
            # Cyclomatic complexity
            cc_results = radon_cc.cc_visit(content)
            for result in cc_results:
                analysis["cyclomatic_complexity"].append({
                    "name": result.name,
                    "complexity": result.complexity,
                    "rank": radon_cc.cc_rank(result.complexity)
                })
            
            # Maintainability Index
            mi = radon_metrics.mi_visit(content, True)
            analysis["maintainability_index"] = mi
            
            # Deep nesting
            max_indent = 0
            lines = content.split('\n')
            for line in lines:
                if line.strip():
                    indent = len(line) - len(line.lstrip())
                    max_indent = max(max_indent, indent // 4)  # Assuming 4 spaces per indent
            if max_indent > 4:
                analysis["code_smells"].append({
                    'type': 'deep_nesting',
                    'depth': max_indent,
                    'severity': 'high' if max_indent > 6 else 'medium'
                })
            
            # AST-based analysis
            try:
                tree = ast.parse(content)
                analysis["ast_metrics"] = self._analyze_ast(tree)
            except SyntaxError as e:
                analysis["issues"].append(f"Syntax error: {str(e)}")
            
            # Pylint analysis
            pylint_issues = self._run_pylint(file_path)
            analysis["issues"].extend(pylint_issues)
            
            # Calculate quality score
            analysis["quality_score"] = self._calculate_python_quality_score(analysis)
            
        except Exception as e:
            analysis["issues"].append(f"Analysis error: {str(e)}")
        
        return analysis
    
    def _analyze_javascript_file(self, file_path: str, content: str) -> Dict:
        """JavaScript/TypeScript file analysis"""
        analysis = {
            "language": "javascript",
            "metrics": self._basic_metrics(content),
            "complexity": {},
            "issues": [],
            "quality_score": 0
        }
        
        # Pattern-based analysis for JS/TS
        patterns = {
            "functions": len(re.findall(r'function\s+\w+|const\s+\w+\s*=\s*\([^)]*\)\s*=>', content)),
            "classes": len(re.findall(r'class\s+\w+', content)),
            "async_functions": len(re.findall(r'async\s+function|async\s*\([^)]*\)\s*=>', content)),
            "promises": len(re.findall(r'new\s+Promise|\.then\(|\.catch\(', content)),
            "imports": len(re.findall(r'import\s+.*\s+from|require\(', content))
        }
        
        analysis["complexity"]["patterns"] = patterns
        
        # Check for common issues
        if 'console.log' in content:
            analysis["issues"].append("Console.log statements found - remove for production")
        
        if 'var ' in content:
            analysis["issues"].append("Using 'var' - consider 'let' or 'const'")
        
        if '==' in content and '===' not in content:
            analysis["issues"].append("Using loose equality (==) - prefer strict equality (===)")
        
        return analysis
    
    def _analyze_java_file(self, file_path: str, content: str) -> Dict:
        """Java file analysis"""
        analysis = {
            "language": "java",
            "metrics": self._basic_metrics(content),
            "complexity": {},
            "issues": [],
            "quality_score": 0
        }
        
        # Pattern-based analysis for Java
        patterns = {
            "classes": len(re.findall(r'class\s+\w+', content)),
            "interfaces": len(re.findall(r'interface\s+\w+', content)),
            "methods": len(re.findall(r'(public|private|protected)\s+\w+\s+\w+\s*\([^)]*\)', content)),
            "annotations": len(re.findall(r'@\w+', content)),
            "exceptions": len(re.findall(r'throw\s+new|throws\s+\w+', content))
        }
        
        analysis["complexity"]["patterns"] = patterns
        
        # Check for common issues
        if 'System.out.println' in content:
            analysis["issues"].append("System.out.println found - use proper logging")
        
        if 'catch (Exception e)' in content:
            analysis["issues"].append("Catching generic Exception - be more specific")
        
        return analysis
    
    def _basic_metrics(self, content: str) -> Dict:
        """Calculate basic metrics for any text file"""
        lines = content.split('\n')
        return {
            "total_lines": len(lines),
            "blank_lines": len([l for l in lines if not l.strip()]),
            "comment_lines": len([l for l in lines if l.strip().startswith(('#', '//', '/*', '*'))]),
            "code_lines": len([l for l in lines if l.strip() and not l.strip().startswith(('#', '//', '/*', '*'))]),
            "avg_line_length": sum(len(l) for l in lines) / len(lines) if lines else 0,
            "max_line_length": max(len(l) for l in lines) if lines else 0
        }
    
    def _analyze_ast(self, tree: ast.AST) -> Dict:
        """Analyze Python AST for advanced metrics"""
        metrics = {
            "classes": 0,
            "functions": 0,
            "methods": 0,
            "imports": 0,
            "variables": 0,
            "loops": 0,
            "conditionals": 0,
            "try_blocks": 0,
            "decorators": 0,
            "lambda_functions": 0,
            "list_comprehensions": 0,
            "dict_comprehensions": 0,
            "generator_expressions": 0
        }
        
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                metrics["classes"] += 1
            elif isinstance(node, ast.FunctionDef):
                metrics["functions"] += 1
            elif isinstance(node, ast.AsyncFunctionDef):
                metrics["functions"] += 1
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                metrics["imports"] += 1
            elif isinstance(node, ast.Name):
                metrics["variables"] += 1
            elif isinstance(node, (ast.For, ast.While)):
                metrics["loops"] += 1
            elif isinstance(node, ast.If):
                metrics["conditionals"] += 1
            elif isinstance(node, ast.Try):
                metrics["try_blocks"] += 1
            elif isinstance(node, ast.Lambda):
                metrics["lambda_functions"] += 1
            elif isinstance(node, ast.ListComp):
                metrics["list_comprehensions"] += 1
            elif isinstance(node, ast.DictComp):
                metrics["dict_comprehensions"] += 1
            elif isinstance(node, ast.GeneratorExp):
                metrics["generator_expressions"] += 1
        
        return metrics
    
    def _run_pylint(self, file_path: str) -> List[str]:
        """Run pylint on Python file"""
        issues = []
        try:
            (pylint_stdout, pylint_stderr) = lint.py_run(file_path, return_std=True)
            output = pylint_stdout.getvalue()
            
            # Parse pylint output
            for line in output.split('\n'):
                if ':' in line and any(level in line for level in ['C:', 'W:', 'E:', 'F:', 'R:']):
                    issues.append(line.strip())
        except:
            pass
        
        return issues[:10]  # Limit to top 10 issues
    
    def _aggregate_metrics(self, file_analyses: Dict) -> Dict:
        """Aggregate metrics from all files"""
        total_metrics = defaultdict(int)
        
        for file_path, analysis in file_analyses.items():
            if "metrics" in analysis:
                for metric, value in analysis["metrics"].items():
                    if isinstance(value, (int, float)):
                        total_metrics[metric] += value
        
        # Calculate averages
        num_files = len(file_analyses)
        if num_files > 0:
            avg_metrics = {
                f"avg_{metric}": value / num_files 
                for metric, value in total_metrics.items()
            }
            total_metrics.update(avg_metrics)
        
        return dict(total_metrics)
    
    def _detect_patterns(self, repo_path: str) -> Dict:
        """Detect design patterns and anti-patterns with improved accuracy"""
        patterns = {
            "design_patterns": [],
            "anti_patterns": [],
            "architecture_style": "Unknown",
            "detected_features": [],
            "frameworks": [],
            "libraries": []
        }
        
        # Improved pattern detection with file content analysis
        all_dirs = set()
        all_files = set()
        for root, dirs, files in os.walk(repo_path):
            for d in dirs:
                all_dirs.add(d.lower())
            for f in files:
                all_files.add(f.lower())
        
        # Check for common design patterns with better detection
        pattern_indicators = {
            "MVC": {"dirs": ["models", "views", "controllers"], "files": ["model", "view", "controller"]},
            "MVP": {"dirs": ["models", "views", "presenters"], "files": ["presenter"]},
            "MVVM": {"dirs": ["models", "views", "viewmodels"], "files": ["viewmodel", "binding"]},
            "Microservices": {"dirs": ["services", "api", "gateway"], "files": ["service", "api", "gateway"]},
            "Layered": {"dirs": ["presentation", "business", "data", "persistence"], "files": ["repository", "dao"]},
            "Event-Driven": {"dirs": ["events", "handlers", "listeners"], "files": ["event", "handler", "listener", "publisher"]},
            "Repository Pattern": {"dirs": ["repositories", "repository"], "files": ["repository"]},
            "Factory Pattern": {"dirs": [], "files": ["factory"]},
            "Singleton Pattern": {"dirs": [], "files": ["singleton"]},
            "Observer Pattern": {"dirs": [], "files": ["observer", "observable"]}
        }
        
        for pattern, indicators in pattern_indicators.items():
            dir_match = any(ind in all_dirs for ind in indicators.get("dirs", []))
            file_match = any(any(ind in f for f in all_files) for ind in indicators.get("files", []))
            if dir_match or file_match:
                patterns["design_patterns"].append(pattern)
        
        # Detect anti-patterns
        anti_pattern_checks = {
            "God Class": self._check_god_class,
            "Spaghetti Code": self._check_spaghetti_code,
            "Copy-Paste Programming": self._check_copy_paste,
            "Magic Numbers": self._check_magic_numbers
        }
        
        for anti_pattern, check_func in anti_pattern_checks.items():
            if check_func(repo_path):
                patterns["anti_patterns"].append(anti_pattern)
        
        return patterns
    
    def _check_god_class(self, repo_path: str) -> bool:
        """Check for God Class anti-pattern"""
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            lines = f.readlines()
                            if len(lines) > 500:  # File too large
                                return True
                    except:
                        pass
        return False
    
    def _check_spaghetti_code(self, repo_path: str) -> bool:
        """Check for Spaghetti Code anti-pattern"""
        # Simplified check - look for deeply nested code
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                if file.endswith(('.py', '.js', '.java')):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            # Check for deep nesting (more than 4 levels)
                            if content.count('    ' * 4) > 10:
                                return True
                    except:
                        pass
        return False
    
    def _check_copy_paste(self, repo_path: str) -> bool:
        """Check for Copy-Paste Programming"""
        # Simplified check - look for duplicate code blocks
        code_blocks = []
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                if file.endswith(('.py', '.js', '.java')):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            # Extract code blocks (simplified)
                            blocks = re.findall(r'def \w+\([^)]*\):[^}]+', content)
                            code_blocks.extend(blocks)
                    except:
                        pass
        
        # Check for duplicates
        return len(code_blocks) != len(set(code_blocks))
    
    def _check_magic_numbers(self, repo_path: str) -> bool:
        """Check for Magic Numbers anti-pattern"""
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                if file.endswith(('.py', '.js', '.java')):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            # Look for hardcoded numbers (not 0, 1, -1)
                            magic_numbers = re.findall(r'[^0-9\-]\d{2,}[^0-9]', content)
                            if len(magic_numbers) > 10:
                                return True
                    except:
                        pass
        return False
    
    def _check_best_practices(self, repo_path: str) -> Dict:
        """Check adherence to best practices with improved detection"""
        practices = {
            "has_tests": False,
            "has_documentation": False,
            "follows_naming_conventions": True,
            "has_error_handling": False,
            "uses_version_control_properly": True,
            "has_code_formatting": False,
            "uses_type_hints": False,
            "has_logging": False,
            "follows_solid_principles": False,
            "has_dependency_injection": False,
            "has_ci_cd": False,
            "has_docker": False,
            "has_environment_config": False,
            "uses_async": False,
            "has_api_documentation": False
        }
        
        # Enhanced detection for best practices
        for root, dirs, files in os.walk(repo_path):
            if 'test' in root.lower() or 'tests' in root.lower() or 'spec' in root.lower():
                practices["has_tests"] = True
            
            for file in files:
                file_lower = file.lower()
                
                # Test files
                if 'test' in file_lower or 'spec' in file_lower or file_lower.startswith('test_'):
                    practices["has_tests"] = True
                
                # Documentation
                if file_lower in ['readme.md', 'readme.txt', 'readme.rst', 'documentation.md', 'docs.md']:
                    practices["has_documentation"] = True
                
                # API documentation
                if file_lower in ['swagger.json', 'swagger.yaml', 'openapi.json', 'openapi.yaml']:
                    practices["has_api_documentation"] = True
                
                # Formatting config
                if file in ['.prettierrc', '.eslintrc', '.pylintrc', 'pyproject.toml', '.flake8', 'setup.cfg']:
                    practices["has_code_formatting"] = True
                
                # CI/CD
                if file in ['.travis.yml', '.gitlab-ci.yml', 'Jenkinsfile', 'azure-pipelines.yml']:
                    practices["has_ci_cd"] = True
                
                # Docker
                if file in ['Dockerfile', 'docker-compose.yml', 'docker-compose.yaml']:
                    practices["has_docker"] = True
                
                # Environment config
                if file in ['.env', '.env.example', 'config.json', 'config.yaml', 'settings.py']:
                    practices["has_environment_config"] = True
                
                # Check file contents for specific patterns
                if file.endswith('.py'):
                    try:
                        with open(os.path.join(root, file), 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            # Type hints
                            if '->' in content or ': ' in content and 'def ' in content:
                                practices["uses_type_hints"] = True
                            # Logging
                            if 'import logging' in content or 'from logging' in content:
                                practices["has_logging"] = True
                            # Error handling
                            if 'try:' in content and 'except' in content:
                                practices["has_error_handling"] = True
                            # Async
                            if 'async def' in content or 'await ' in content:
                                practices["uses_async"] = True
                            # Dependency injection
                            if 'inject' in content.lower() or 'dependency' in content.lower():
                                practices["has_dependency_injection"] = True
                    except:
                        pass
        
        # Check for GitHub workflows
        github_workflow_path = os.path.join(repo_path, '.github', 'workflows')
        if os.path.exists(github_workflow_path):
            practices["has_ci_cd"] = True
        
        return practices
    
    def _find_refactoring_opportunities(self, file_analyses: Dict) -> List[Dict]:
        """Identify refactoring opportunities"""
        opportunities = []
        
        for file_path, analysis in file_analyses.items():
            # Check for long functions
            if "cyclomatic_complexity" in analysis:
                for func in analysis["cyclomatic_complexity"]:
                    if func["complexity"] > 10:
                        opportunities.append({
                            "file": file_path,
                            "type": "Complex Function",
                            "target": func["name"],
                            "suggestion": f"Function '{func['name']}' has high complexity ({func['complexity']}). Consider breaking it down."
                        })
            
            # Check for low maintainability
            if "maintainability_index" in analysis and analysis["maintainability_index"] < 50:
                opportunities.append({
                    "file": file_path,
                    "type": "Low Maintainability",
                    "suggestion": f"File has low maintainability index ({analysis['maintainability_index']:.1f}). Consider refactoring."
                })
            
            # Check for long files
            if "metrics" in analysis and "loc" in analysis["metrics"]:
                if analysis["metrics"]["loc"] > 300:
                    opportunities.append({
                        "file": file_path,
                        "type": "Large File",
                        "suggestion": f"File has {analysis['metrics']['loc']} lines. Consider splitting into smaller modules."
                    })
        
        return opportunities
    
    def _detect_code_smells(self, file_analyses: Dict) -> List[Dict]:
        """Detect code smells"""
        smells = []
        
        for file_path, analysis in file_analyses.items():
            # Long method smell
            if "metrics" in analysis:
                metrics = analysis["metrics"]
                
                # Check for long lines
                if "max_line_length" in metrics and metrics["max_line_length"] > 120:
                    smells.append({
                        "file": file_path,
                        "type": "Long Lines",
                        "description": f"Lines exceed 120 characters (max: {metrics['max_line_length']})"
                    })
                
                # Check for low comment ratio
                if "comments" in metrics and "loc" in metrics:
                    if metrics["loc"] > 0:
                        comment_ratio = metrics["comments"] / metrics["loc"]
                        if comment_ratio < 0.1:
                            smells.append({
                                "file": file_path,
                                "type": "Insufficient Comments",
                                "description": f"Low comment ratio ({comment_ratio:.1%})"
                            })
            
            # Check for duplicate code indicators
            if "ast_metrics" in analysis:
                ast_metrics = analysis["ast_metrics"]
                if ast_metrics.get("lambda_functions", 0) > 5:
                    smells.append({
                        "file": file_path,
                        "type": "Excessive Lambda Functions",
                        "description": f"Too many lambda functions ({ast_metrics['lambda_functions']})"
                    })
        
        return smells
    
    def _find_duplicates(self, repo_path: str) -> List[Dict]:
        """Find duplicate code blocks"""
        duplicates = []
        code_hashes = defaultdict(list)
        
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                if any(file.endswith(ext) for ext in self.supported_languages.keys()):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            # Simple duplicate detection using hash of code blocks
                            blocks = re.split(r'\n\s*\n', content)
                            for i, block in enumerate(blocks):
                                if len(block) > 50:  # Only consider substantial blocks
                                    block_hash = hash(block.strip())
                                    code_hashes[block_hash].append({
                                        "file": os.path.relpath(file_path, repo_path),
                                        "line": i * 10  # Approximate line number
                                    })
                    except:
                        pass
        
        # Find actual duplicates
        for block_hash, locations in code_hashes.items():
            if len(locations) > 1:
                duplicates.append({
                    "locations": locations,
                    "count": len(locations)
                })
        
        return duplicates[:10]  # Limit to top 10 duplicates
    
    def _security_scan(self, repo_path: str) -> List[Dict]:
        """Perform security scanning"""
        security_issues = []
        
        # Use bandit for Python security scanning
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                if file.endswith('.py'):
                    file_path = os.path.join(root, file)
                    try:
                        # Run bandit
                        b_mgr = manager.BanditManager(None, 'file')
                        b_mgr.discover_files([file_path])
                        b_mgr.run_tests()
                        
                        for issue in b_mgr.get_issue_list():
                            security_issues.append({
                                "file": os.path.relpath(file_path, repo_path),
                                "severity": issue.severity,
                                "confidence": issue.confidence,
                                "issue": issue.text,
                                "line": issue.lineno
                            })
                    except:
                        pass
        
        # Check for common security issues in all languages
        security_patterns = {
            "Hardcoded Password": r'password\s*=\s*["\'][^"\']+["\']',
            "Hardcoded API Key": r'api_key\s*=\s*["\'][^"\']+["\']',
            "SQL Injection Risk": r'SELECT.*\+|INSERT.*\+|UPDATE.*\+|DELETE.*\+',
            "Eval Usage": r'eval\(',
            "Exec Usage": r'exec\(',
            "Insecure Random": r'random\.',
            "HTTP without SSL": r'http://(?!localhost|127\.0\.0\.1)',
            "Weak Cryptography": r'md5|sha1'
        }
        
        for root, dirs, files in os.walk(repo_path):
            for file in files:
                if any(file.endswith(ext) for ext in self.supported_languages.keys()):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            for issue_type, pattern in security_patterns.items():
                                if re.search(pattern, content, re.IGNORECASE):
                                    security_issues.append({
                                        "file": os.path.relpath(file_path, repo_path),
                                        "type": issue_type,
                                        "severity": "medium"
                                    })
                    except:
                        pass
        
        return security_issues[:20]  # Limit to top 20 issues
    
    def _calculate_overall_score(self, analysis: Dict) -> float:
        """Calculate comprehensive code quality score"""
        score = 100.0
        
        # Weight factors for different issue types
        weights = {
            'critical_issues': 10,
            'high_issues': 5,
            'medium_issues': 2,
            'low_issues': 0.5,
            'security_issues': 8,
            'code_smells': 3,
            'refactoring': 2
        }
        
        # Deduct for issues by severity
        for issue in analysis.get("issues", []):
            if isinstance(issue, dict):
                severity = issue.get('severity', 'low')
                if severity == 'critical':
                    score -= weights['critical_issues']
                elif severity == 'high':
                    score -= weights['high_issues']
                elif severity == 'medium':
                    score -= weights['medium_issues']
                else:
                    score -= weights['low_issues']
            else:
                score -= weights['medium_issues']
        
        # Deduct for code smells
        score -= len(analysis.get("code_smells", [])) * weights['code_smells']
        
        # Deduct for security issues
        score -= len(analysis.get("security_issues", [])) * weights['security_issues']
        
        # Deduct for refactoring opportunities
        score -= len(analysis.get("refactoring_opportunities", [])) * weights['refactoring']
        
        # Add points for best practices
        best_practices = analysis.get("best_practices", {})
        for practice, value in best_practices.items():
            if value:
                score += 2
        
        # Factor in maintainability
        if "maintainability_index" in analysis:
            mi = analysis["maintainability_index"]
            if mi >= 80:
                score += 5
            elif mi < 50:
                score -= 10
        
        # Ensure score is between 0 and 100
        return max(0, min(100, score))
    
    def _calculate_python_quality_score(self, analysis: Dict) -> float:
        """Calculate Python-specific quality score"""
        score = 100.0
        
        # Factor in maintainability index
        if "maintainability_index" in analysis:
            mi = analysis["maintainability_index"]
            if mi < 20:
                score -= 30
            elif mi < 50:
                score -= 15
            elif mi < 70:
                score -= 5
        
        # Factor in cyclomatic complexity
        if "cyclomatic_complexity" in analysis:
            for func in analysis["cyclomatic_complexity"]:
                if func["complexity"] > 20:
                    score -= 10
                elif func["complexity"] > 10:
                    score -= 5
        
        # Factor in issues
        score -= len(analysis.get("issues", [])) * 2
        
        return max(0, min(100, score))
    
    def _generate_suggestions(self, analysis: Dict) -> List[str]:
        """Generate prioritized actionable suggestions"""
        suggestions = []
        
        # Critical issues first
        critical_issues = [i for i in analysis.get("issues", []) if isinstance(i, dict) and i.get('severity') == 'critical']
        if critical_issues:
            suggestions.append(f"🚨 **CRITICAL**: Fix {len(critical_issues)} critical issues immediately")
        
        # Security vulnerabilities
        security_count = len(analysis.get("security_issues", []))
        if security_count > 0:
            suggestions.append(f"🔒 **Security**: Address {security_count} security vulnerabilities")
        
        # Overall score-based suggestions
        score = analysis.get("overall_score", 100)
        if score < 50:
            suggestions.append("📊 **Quality**: Code quality needs immediate attention (Score: {:.0f}/100)".format(score))
        elif score < 70:
            suggestions.append("⚠️ **Quality**: Several issues need addressing (Score: {:.0f}/100)".format(score))
        
        # Code smells
        smell_count = len(analysis.get("code_smells", []))
        if smell_count > 5:
            suggestions.append(f"🧹 **Code Smells**: Refactor {smell_count} code smells")
        
        # Maintainability
        if "maintainability_index" in analysis and analysis["maintainability_index"] < 50:
            suggestions.append(f"📈 **Maintainability**: Low maintainability index ({analysis['maintainability_index']:.0f}). Plan refactoring")
        
        # Anti-patterns
        if analysis.get("patterns", {}).get("anti_patterns"):
            suggestions.append(f"🚫 **Anti-patterns**: Remove {', '.join(analysis['patterns']['anti_patterns'])}")
        
        # Best practices
        practices = analysis.get("best_practices", {})
        missing_practices = []
        if not practices.get("has_tests"):
            missing_practices.append("unit tests")
            missing_practices.append("documentation")
        if not practices.get("follows_naming_conventions"):
            missing_practices.append("naming conventions")
        if not practices.get("has_type_hints"):
            missing_practices.append("type hints")
        
        if missing_practices:
            suggestions.append(f"✅ **Best Practices**: Add {', '.join(missing_practices)}")
        
        # Duplicate code
        dup_count = len(analysis.get("duplicate_code", []))
        if dup_count > 0:
            suggestions.append(f"♻️ **DRY Principle**: Refactor {dup_count} instances of duplicate code")
        
        # Refactoring opportunities
        refactor_count = len(analysis.get("refactoring_opportunities", []))
        if refactor_count > 0:
            suggestions.append(f"🔧 **Refactoring**: {refactor_count} improvement opportunities identified")
        
        # Performance issues
        perf_issues = analysis.get("performance_issues", [])
        if perf_issues:
            suggestions.append(f"⚡ **Performance**: Optimize {len(perf_issues)} performance bottlenecks")
        
        # Add positive feedback for good practices
        if score >= 80:
            suggestions.insert(0, "✨ **Good Job**: Code quality is excellent! Keep it up!")
        elif score >= 70:
            suggestions.insert(0, "👍 **Good**: Code quality is good with room for improvement")
        
        return suggestions[:10]  # Return top 10 suggestions
