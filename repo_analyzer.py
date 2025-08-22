# repo_analyzer.py
import os
from datetime import datetime, timezone
from github import Github
from datetime import datetime, timedelta
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from collections import defaultdict
import git
from typing import Dict, List, Any
import json
import requests
from bs4 import BeautifulSoup
import re

class RepositoryAnalyzer:
    def __init__(self, github_token: str = None):
        self.github = Github(github_token) if github_token else Github()
        
    def analyze_repository(self, repo_url: str) -> Dict[str, Any]:
        """Comprehensive repository analysis"""
        repo_path = self._extract_repo_path(repo_url)
        repo = self.github.get_repo(repo_path)
        
        analysis = {
            "basic_info": self._get_basic_info(repo),
            "commit_analysis": self._analyze_commits(repo),
            "contributor_stats": self._analyze_contributors(repo),
            "language_distribution": self._get_language_stats(repo),
            "issue_pr_stats": self._analyze_issues_prs(repo),
            "code_frequency": self._get_code_frequency(repo),
            "activity_timeline": self._get_activity_timeline(repo),
            "file_structure": self._analyze_file_structure(repo),
            "dependencies": self._analyze_dependencies(repo),
            "security_alerts": self._check_security(repo),
            "code_complexity": self._estimate_complexity(repo),
            "release_history": self._get_releases(repo),
            "branch_analysis": self._analyze_branches(repo),
            "workflow_status": self._check_workflows(repo),
            "documentation_score": self._score_documentation(repo)
        }
        
        return analysis
    
    def _extract_repo_path(self, repo_url: str) -> str:
        """Extract owner/repo from URL"""
        if "github.com" in repo_url:
            parts = repo_url.strip("/").split("github.com/")[-1].split("/")
            return f"{parts[0]}/{parts[1]}"
        return repo_url
    
    def _get_basic_info(self, repo) -> Dict:
        """Get basic repository information"""
        return {
            "name": repo.name,
            "full_name": repo.full_name,
            "description": repo.description,
            "stars": repo.stargazers_count,
            "forks": repo.forks_count,
            "watchers": repo.watchers_count,
            "open_issues": repo.open_issues_count,
            "created_at": repo.created_at.isoformat(),
            "updated_at": repo.updated_at.isoformat(),
            "size": repo.size,
            "default_branch": repo.default_branch,
            "topics": repo.get_topics(),
            "license": repo.license.name if repo.license else None,
            "is_fork": repo.fork,
            "has_wiki": repo.has_wiki,
            "has_pages": repo.has_pages,
            "archived": repo.archived,
            "visibility": "private" if repo.private else "public"
        }
    
    def _analyze_commits(self, repo) -> Dict:
        """Analyze commit patterns and statistics"""
        # Properly handle PaginatedList for commits
        commits = []
        try:
            for i, commit in enumerate(repo.get_commits()):
                if i >= 500:
                    break
                commits.append(commit)
        except Exception as e:
            print(f"Error fetching commits: {e}")
            commits = []
        
        commit_data = {
            "total_commits": len(commits),
            "recent_commits": len(commits),
            "commit_frequency": {},
            "top_committers": {},
            "commit_messages_analysis": {},
            "time_distribution": defaultdict(int),
            "average_commits_per_day": 0,
            "commit_trends": [],
            "commit_heatmap": {}
        }
        
        # Analyze commit patterns with enhanced metrics
        commit_messages = []
        for commit in commits:
            try:
                author = commit.author.login if commit.author else "unknown"
                commit_data["top_committers"][author] = commit_data["top_committers"].get(author, 0) + 1
                
                # Collect commit messages for analysis
                if commit.commit.message:
                    commit_messages.append(commit.commit.message)
                
                # Time analysis
                if commit.commit.author and commit.commit.author.date:
                    hour = commit.commit.author.date.hour
                    day = commit.commit.author.date.strftime("%A")
                    commit_data["time_distribution"][f"{day}_{hour:02d}"] = \
                        commit_data["time_distribution"].get(f"{day}_{hour:02d}", 0) + 1
                    
                    # Build heatmap data
                    date_key = commit.commit.author.date.strftime("%Y-%m-%d")
                    commit_data["commit_heatmap"][date_key] = commit_data["commit_heatmap"].get(date_key, 0) + 1
            except Exception as e:
                print(f"Error processing commit: {e}")
                continue
        
        # Analyze commit messages
        if commit_messages:
            commit_data["commit_messages_analysis"] = self._analyze_commit_messages(commit_messages)
        
        # Calculate average commits per day and trends
        if commits:
            try:
                first_date = commits[0].commit.author.date if commits[0].commit.author else None
                last_date = commits[-1].commit.author.date if commits[-1].commit.author else None
                
                if first_date and last_date:
                    date_range = (first_date - last_date).days
                    if date_range > 0:
                        commit_data["average_commits_per_day"] = len(commits) / date_range
                    
                    # Calculate commit trends (weekly)
                    weekly_commits = defaultdict(int)
                    for commit in commits:
                        if commit.commit.author and commit.commit.author.date:
                            week = commit.commit.author.date.isocalendar()[1]
                            year = commit.commit.author.date.year
                            weekly_commits[f"{year}-W{week:02d}"] += 1
                    
                    commit_data["commit_trends"] = dict(sorted(weekly_commits.items())[-12:])  # Last 12 weeks
            except Exception as e:
                print(f"Error calculating commit metrics: {e}")
        
        # Sort top committers
        commit_data["top_committers"] = dict(
            sorted(commit_data["top_committers"].items(), key=lambda x: x[1], reverse=True)[:10]
        )
        
        return commit_data
    
    def _analyze_contributors(self, repo) -> Dict:
        """Analyze contributor statistics"""
        try:
            contributors = list(repo.get_contributors())
        except Exception as e:
            print(f"Error fetching contributors: {e}")
            contributors = []
        
        contributor_stats = {
            "total_contributors": len(contributors),
            "top_contributors": [],
            "contribution_distribution": {},
            "new_contributors_30d": 0,
            "contributor_growth": [],
            "contributor_diversity": 0,
            "bus_factor": 0
        }
        
        # Analyze top contributors with better error handling
        try:
            stats = repo.get_stats_contributors()
            total_contributions = sum(c.contributions for c in contributors)
            
            for contributor in contributors[:20]:  # Top 20 contributors
                try:
                    contribution_percentage = (contributor.contributions / total_contributions * 100) if total_contributions > 0 else 0
                    
                    contributor_info = {
                        "username": contributor.login,
                        "contributions": contributor.contributions,
                        "avatar": contributor.avatar_url,
                        "profile": contributor.html_url,
                        "contribution_percentage": round(contribution_percentage, 2)
                    }
                    
                    # Try to get detailed stats
                    for stat in stats:
                        if stat.author.login == contributor.login:
                            contributor_info.update({
                                "additions": sum(week.a for week in stat.weeks),
                                "deletions": sum(week.d for week in stat.weeks),
                                "commits": sum(week.c for week in stat.weeks)
                            })
                            break
                    
                    contributor_stats["top_contributors"].append(contributor_info)
                except Exception as e:
                    print(f"Error processing contributor {contributor.login}: {e}")
                    continue
            
            # Calculate bus factor (number of contributors with >10% contributions)
            significant_contributors = [c for c in contributors if c.contributions / total_contributions > 0.1]
            contributor_stats["bus_factor"] = len(significant_contributors)
            
            # Calculate diversity score
            if total_contributions > 0:
                contributions = [c.contributions for c in contributors]
                avg_contribution = sum(contributions) / len(contributions)
                contributor_stats["contributor_diversity"] = round(1 - (max(contributions) - avg_contribution) / total_contributions, 2)
        except Exception as e:
            print(f"Error analyzing contributors: {e}")
        
        return contributor_stats
    
    def _get_language_stats(self, repo) -> Dict:
        """Get programming language distribution"""
        languages = repo.get_languages()
        total = sum(languages.values())
        
        return {
            "languages": languages,
            "primary_language": repo.language,
            "language_percentages": {
                lang: (count/total)*100 for lang, count in languages.items()
            } if total > 0 else {}
        }
    
    def _analyze_issues_prs(self, repo) -> Dict:
        """Analyze issues and pull requests"""
        # Properly handle PaginatedList objects
        issues = []
        for i, issue in enumerate(repo.get_issues(state="all")):
            if i >= 100:
                break
            issues.append(issue)
        
        prs = []
        for i, pr in enumerate(repo.get_pulls(state="all")):
            if i >= 100:
                break
            prs.append(pr)
        
        issue_stats = {
            "open_issues": len([i for i in issues if i.state == "open" and not i.pull_request]),
            "closed_issues": len([i for i in issues if i.state == "closed" and not i.pull_request]),
            "open_prs": len([pr for pr in prs if pr.state == "open"]),
            "closed_prs": len([pr for pr in prs if pr.state == "closed"]),
            "merged_prs": len([pr for pr in prs if pr.merged]),
            "avg_issue_close_time": self._calculate_avg_close_time(issues),
            "avg_pr_merge_time": self._calculate_avg_merge_time(prs),
            "issue_labels": self._analyze_labels(issues),
            "pr_review_stats": self._analyze_pr_reviews(prs[:20] if len(prs) >= 20 else prs)
        }
        
        return issue_stats
    
    def _calculate_avg_close_time(self, issues) -> float:
        """Calculate average issue close time in days"""
        close_times = []
        for issue in issues:
            if issue.closed_at and issue.created_at and not issue.pull_request:
                delta = issue.closed_at - issue.created_at
                close_times.append(delta.days)
        
        return sum(close_times) / len(close_times) if close_times else 0
    
    def _calculate_avg_merge_time(self, prs) -> float:
        """Calculate average PR merge time in days"""
        merge_times = []
        for pr in prs:
            if pr.merged and pr.merged_at and pr.created_at:
                delta = pr.merged_at - pr.created_at
                merge_times.append(delta.days)
        
        return sum(merge_times) / len(merge_times) if merge_times else 0
    
    def _analyze_labels(self, issues) -> Dict:
        """Analyze issue labels"""
        label_counts = defaultdict(int)
        for issue in issues:
            for label in issue.labels:
                label_counts[label.name] += 1
        
        return dict(sorted(label_counts.items(), key=lambda x: x[1], reverse=True)[:10])
    
    def _analyze_pr_reviews(self, prs) -> Dict:
        """Analyze PR review statistics"""
        review_stats = {
            "avg_reviewers": 0,
            "avg_comments": 0,
            "approval_rate": 0
        }
        
        total_reviewers = 0
        total_comments = 0
        approved_prs = 0
        
        for pr in prs:
            if pr.merged:
                reviews = list(pr.get_reviews())
                total_reviewers += len(set(r.user.login for r in reviews if r.user))
                total_comments += pr.comments
                if any(r.state == "APPROVED" for r in reviews):
                    approved_prs += 1
        
        if prs:
            review_stats["avg_reviewers"] = total_reviewers / len(prs)
            review_stats["avg_comments"] = total_comments / len(prs)
            review_stats["approval_rate"] = (approved_prs / len(prs)) * 100
        
        return review_stats
    
    def _get_code_frequency(self, repo) -> List:
        """Get code frequency data"""
        try:
            code_freq = repo.get_stats_code_frequency()
            if code_freq:
                return [
                    {
                        "week": datetime.fromtimestamp(week.week).isoformat(),
                        "additions": week.additions,
                        "deletions": abs(week.deletions)
                    }
                    for week in code_freq[-52:]  # Last year
                ]
        except:
            pass
        return []
    
    def _get_activity_timeline(self, repo) -> Dict:
        """Get repository activity timeline"""
        try:
            commit_activity = repo.get_stats_commit_activity()
            if commit_activity:
                return {
                    "weekly_commits": [
                        {
                            "week": datetime.fromtimestamp(week.week).isoformat(),
                            "total": week.total,
                            "days": week.days
                        }
                        for week in commit_activity
                    ]
                }
        except:
            pass
        return {"weekly_commits": []}
    
    def _analyze_file_structure(self, repo) -> Dict:
        """Analyze repository file structure"""
        contents = repo.get_contents("")
        file_stats = {
            "total_files": 0,
            "total_dirs": 0,
            "file_types": defaultdict(int),
            "largest_files": [],
            "readme_exists": False,
            "license_exists": False,
            "ci_config_exists": False
        }
        
        def traverse_contents(contents, path=""):
            for content in contents:
                if content.type == "dir":
                    file_stats["total_dirs"] += 1
                    try:
                        traverse_contents(repo.get_contents(content.path), content.path)
                    except:
                        pass
                else:
                    file_stats["total_files"] += 1
                    ext = os.path.splitext(content.name)[1]
                    if ext:
                        file_stats["file_types"][ext] += 1
                    
                    # Check for important files
                    if content.name.lower() in ["readme.md", "readme.txt", "readme"]:
                        file_stats["readme_exists"] = True
                    if content.name.lower() in ["license", "license.txt", "license.md"]:
                        file_stats["license_exists"] = True
                    if content.path in [".github/workflows", ".gitlab-ci.yml", ".travis.yml", "Jenkinsfile"]:
                        file_stats["ci_config_exists"] = True
                    
                    # Track large files
                    if content.size > 1000000:  # Files > 1MB
                        file_stats["largest_files"].append({
                            "name": content.name,
                            "path": content.path,
                            "size_mb": content.size / 1000000
                        })
        
        try:
            traverse_contents(contents)
        except:
            pass
        
        # Sort file types by count
        file_stats["file_types"] = dict(
            sorted(file_stats["file_types"].items(), key=lambda x: x[1], reverse=True)[:10]
        )
        
        # Sort largest files
        file_stats["largest_files"] = sorted(
            file_stats["largest_files"], key=lambda x: x["size_mb"], reverse=True
        )[:10]
        
        return file_stats
    
    def _analyze_dependencies(self, repo) -> Dict:
        """Analyze project dependencies"""
        dependencies = {
            "package_managers": [],
            "dependencies_found": {},
            "vulnerability_check": False
        }
        
        # Check for dependency files
        dependency_files = {
            "package.json": "npm",
            "requirements.txt": "pip",
            "Pipfile": "pipenv",
            "Gemfile": "bundler",
            "pom.xml": "maven",
            "build.gradle": "gradle",
            "Cargo.toml": "cargo",
            "go.mod": "go modules",
            "composer.json": "composer"
        }
        
        for filename, manager in dependency_files.items():
            try:
                content = repo.get_contents(filename)
                dependencies["package_managers"].append(manager)
                
                # Parse dependencies if possible
                if filename == "requirements.txt":
                    deps = content.decoded_content.decode().split("\n")
                    dependencies["dependencies_found"]["python"] = [
                        d.strip() for d in deps if d.strip() and not d.startswith("#")
                    ]
                elif filename == "package.json":
                    import json
                    pkg = json.loads(content.decoded_content.decode())
                    dependencies["dependencies_found"]["npm"] = list(pkg.get("dependencies", {}).keys())
            except:
                pass
        
        return dependencies
    
    def _check_security(self, repo) -> Dict:
        """Check for security issues and vulnerabilities"""
        security = {
            "has_security_policy": False,
            "vulnerability_alerts_enabled": repo.get_vulnerability_alert() if hasattr(repo, 'get_vulnerability_alert') else None,
            "secret_scanning_enabled": False,
            "dependabot_enabled": False,
            "security_advisories": []
        }
        
        # Check for security policy
        try:
            repo.get_contents("SECURITY.md")
            security["has_security_policy"] = True
        except:
            try:
                repo.get_contents(".github/SECURITY.md")
                security["has_security_policy"] = True
            except:
                pass
        
        # Check for Dependabot
        try:
            repo.get_contents(".github/dependabot.yml")
            security["dependabot_enabled"] = True
        except:
            pass
        
        return security
    
    def _estimate_complexity(self, repo) -> Dict:
        """Estimate code complexity metrics"""
        complexity = {
            "estimated_loc": 0,
            "complexity_score": "Unknown",
            "maintainability_index": "Unknown",
            "technical_debt_ratio": "Unknown"
        }
        
        # Estimate lines of code based on repository size
        # Rough estimation: 1KB ≈ 25 lines of code
        complexity["estimated_loc"] = repo.size * 25
        
        # Simple complexity scoring based on various factors
        score = 0
        
        # Factor in number of contributors
        contributors = repo.get_contributors().totalCount
        if contributors > 50:
            score += 3
        elif contributors > 10:
            score += 2
        else:
            score += 1
        
        # Factor in age of repository
        age_days = (datetime.now(timezone.utc) - repo.created_at).days
        if age_days > 1095:  # > 3 years
            score += 3
        elif age_days > 365:  # > 1 year
            score += 2
        else:
            score += 1
        
        # Factor in number of files
        if complexity["estimated_loc"] > 100000:
            score += 3
        elif complexity["estimated_loc"] > 10000:
            score += 2
        else:
            score += 1
        
        # Determine complexity level
        if score >= 7:
            complexity["complexity_score"] = "High"
        elif score >= 4:
            complexity["complexity_score"] = "Medium"
        else:
            complexity["complexity_score"] = "Low"
        
        return complexity
    
    def _get_releases(self, repo) -> List:
        """Get release history"""
        releases = []
        # Properly handle PaginatedList for releases
        for i, release in enumerate(repo.get_releases()):
            if i >= 10:
                break
            releases.append({
                "tag_name": release.tag_name,
                "name": release.title,
                "published_at": release.published_at.isoformat() if release.published_at else None,
                "author": release.author.login if release.author else None,
                "prerelease": release.prerelease,
                "downloads": sum(asset.download_count for asset in release.get_assets())
            })
        
        return releases
    
    def _analyze_branches(self, repo) -> Dict:
        """Analyze repository branches"""
        branches = list(repo.get_branches())
        
        branch_info = {
            "total_branches": len(branches),
            "default_branch": repo.default_branch,
            "protected_branches": [],
            "stale_branches": [],
            "active_branches": []
        }
        
        for branch in branches:
            # Check if branch is protected
            if branch.protected:
                branch_info["protected_branches"].append(branch.name)
            
            # Check branch activity
            try:
                last_commit = repo.get_branch(branch.name).commit
                last_commit_date = last_commit.commit.author.date
                
                days_since_commit = (datetime.now() - last_commit_date).days
                
                if days_since_commit > 90:
                    branch_info["stale_branches"].append({
                        "name": branch.name,
                        "days_inactive": days_since_commit
                    })
                elif days_since_commit < 30:
                    branch_info["active_branches"].append({
                        "name": branch.name,
                        "last_commit": last_commit_date.isoformat()
                    })
            except:
                pass
        
        return branch_info
    
    def _check_workflows(self, repo) -> Dict:
        """Check GitHub Actions workflows"""
        workflows = {
            "has_ci_cd": False,
            "workflow_runs": [],
            "workflow_files": []
        }
        
        try:
            # Check for workflow files
            workflow_contents = repo.get_contents(".github/workflows")
            workflows["has_ci_cd"] = True
            
            for content in workflow_contents:
                if content.name.endswith(('.yml', '.yaml')):
                    workflows["workflow_files"].append(content.name)
            
            # Get recent workflow runs
            if hasattr(repo, 'get_workflow_runs'):
                runs = repo.get_workflow_runs()
                for run in list(runs)[:10]:
                    workflows["workflow_runs"].append({
                        "name": run.name,
                        "status": run.status,
                        "conclusion": run.conclusion,
                        "created_at": run.created_at.isoformat()
                    })
        except:
            pass
        
        return workflows
    
    def _score_documentation(self, repo) -> Dict:
        """Score repository documentation quality"""
        doc_score = {
            "score": 0,
            "max_score": 100,
            "factors": {},
            "recommendations": []
        }
        
        # Check for README
        try:
            readme = repo.get_readme()
            readme_content = readme.decoded_content.decode()
            readme_length = len(readme_content)
            
            if readme_length > 500:
                doc_score["score"] += 20
                doc_score["factors"]["readme_quality"] = "Good"
            elif readme_length > 100:
                doc_score["score"] += 10
                doc_score["factors"]["readme_quality"] = "Basic"
            else:
                doc_score["factors"]["readme_quality"] = "Poor"
                doc_score["recommendations"].append("Expand README with more details")
            
            # Check for specific sections in README
            sections = ["installation", "usage", "contributing", "license", "examples"]
            for section in sections:
                if section.lower() in readme_content.lower():
                    doc_score["score"] += 5
                    doc_score["factors"][f"has_{section}"] = True
        except:
            doc_score["recommendations"].append("Add a README file")
        
        # Check for other documentation
        doc_files = ["CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "CHANGELOG.md", "LICENSE"]
        for doc_file in doc_files:
            try:
                repo.get_contents(doc_file)
                doc_score["score"] += 10
                doc_score["factors"][doc_file.lower()] = True
            except:
                doc_score["recommendations"].append(f"Consider adding {doc_file}")
        
        # Check for wiki
        if repo.has_wiki:
            doc_score["score"] += 10
            doc_score["factors"]["has_wiki"] = True
        
        # Check for examples or docs folder
        try:
            repo.get_contents("docs")
            doc_score["score"] += 10
            doc_score["factors"]["has_docs_folder"] = True
        except:
            try:
                repo.get_contents("examples")
                doc_score["score"] += 10
                doc_score["factors"]["has_examples"] = True
            except:
                doc_score["recommendations"].append("Add examples or documentation folder")
        
        # Calculate percentage and return documentation score
        total = doc_score.get("score", 0)
        doc_score["percentage"] = min(100, total)
        return doc_score

    def _analyze_commit_messages(self, messages: List[str]) -> Dict:
        """Analyze commit messages quality and patterns"""
        # Ensure regex module is available even if hot-reload missed top-level import
        import re  # noqa: F401
        analysis = {
            "total_messages": len(messages),
            "avg_length": 0,
            "conventional_commits": 0,
            "types": defaultdict(int),
            "quality_score": 0
        }
        
        if messages:
            # Calculate average length
            analysis["avg_length"] = sum(len(m) for m in messages) / len(messages)
            
            # Check for conventional commits
            conventional_patterns = {
                "feat": r"^feat(\(.*\))?:",
                "fix": r"^fix(\(.*\))?:",
                "docs": r"^docs(\(.*\))?:",
                "style": r"^style(\(.*\))?:",
                "refactor": r"^refactor(\(.*\))?:",
                "test": r"^test(\(.*\))?:",
                "chore": r"^chore(\(.*\))?:",
                "perf": r"^perf(\(.*\))?:",
                "ci": r"^ci(\(.*\))?:"
            }
            
            for message in messages:
                for commit_type, pattern in conventional_patterns.items():
                    if re.match(pattern, message.lower()):
                        analysis["conventional_commits"] += 1
                        analysis["types"][commit_type] += 1
                        break
            
            # Calculate quality score
            conventional_ratio = analysis["conventional_commits"] / len(messages) if len(messages) > 0 else 0
            avg_length_score = min(analysis["avg_length"] / 50, 1)  # 50 chars is good
            analysis["quality_score"] = round((conventional_ratio * 0.7 + avg_length_score * 0.3) * 100, 1)
        
        return analysis
    
    def generate_insights(self, analysis: Dict) -> List[str]:
        """Generate actionable insights from analysis with enhanced recommendations"""
        insights = []
        
        # Enhanced activity insights
        commit_analysis = analysis.get("commit_analysis", {})
        avg_commits = commit_analysis.get("average_commits_per_day", 0)
        
        if avg_commits < 0.5:
            insights.append("📉 **Low commit frequency** - Consider increasing development activity or establishing regular commit schedules")
        elif avg_commits > 10:
            insights.append("🚀 **Very high commit frequency** - Ensure code quality isn't compromised. Consider implementing code review processes")
        else:
            insights.append(f"✅ **Healthy commit frequency** - {avg_commits:.1f} commits per day shows consistent development")
        
        # Commit message quality insights
        msg_analysis = commit_analysis.get("commit_messages_analysis", {})
        if msg_analysis.get("quality_score", 0) < 50:
            insights.append("📝 **Poor commit message quality** - Adopt conventional commit standards for better clarity")
        
        # Time distribution insights
        time_dist = commit_analysis.get("time_distribution", {})
        if time_dist:
            weekend_commits = sum(v for k, v in time_dist.items() if "Saturday" in k or "Sunday" in k)
            total_commits = sum(time_dist.values())
            if weekend_commits / total_commits > 0.3:
                insights.append("⚖️ **Work-life balance concern** - High weekend activity detected. Consider better sprint planning")
        
        # Enhanced contributor insights
        contributor_stats = analysis.get("contributor_stats", {})
        total_contributors = contributor_stats.get("total_contributors", 0)
        bus_factor = contributor_stats.get("bus_factor", 0)
        
        if total_contributors < 3:
            insights.append("👥 **Few contributors** - Consider open-sourcing or inviting collaborators to reduce risk")
        
        if bus_factor <= 1:
            insights.append("⚠️ **Critical bus factor** - Project heavily depends on a single contributor. Distribute knowledge")
        elif bus_factor <= 3:
            insights.append("📊 **Low bus factor** - Consider knowledge sharing sessions to reduce dependency on key contributors")
        
        diversity_score = contributor_stats.get("contributor_diversity", 0)
        if diversity_score < 0.5:
            insights.append("🎯 **Uneven contribution distribution** - Encourage more balanced participation from team members")
        
        # Enhanced Issue/PR insights
        issue_pr_stats = analysis.get("issue_pr_stats", {})
        avg_issue_close = issue_pr_stats.get("avg_issue_close_time", 0)
        avg_pr_merge = issue_pr_stats.get("avg_pr_merge_time", 0)
        
        if avg_issue_close > 30:
            insights.append(f"⏱️ **Slow issue resolution** - Average {avg_issue_close:.0f} days to close. Set up triage process and SLAs")
        elif avg_issue_close > 14:
            insights.append(f"📅 **Moderate issue resolution time** - {avg_issue_close:.0f} days average. Consider weekly issue reviews")
        
        if avg_pr_merge > 7:
            insights.append(f"🔄 **Slow PR reviews** - {avg_pr_merge:.0f} days to merge. Implement automated checks and assign reviewers")
        elif avg_pr_merge > 3:
            insights.append(f"⏳ **PR review could be faster** - {avg_pr_merge:.0f} days average. Consider daily review sessions")
        
        # PR review quality
        pr_review_stats = issue_pr_stats.get("pr_review_stats", {})
        if pr_review_stats.get("avg_reviewers", 0) < 1:
            insights.append("👁️ **Insufficient code review** - Ensure all PRs have at least one reviewer")
        
        if pr_review_stats.get("approval_rate", 0) < 80:
            insights.append("✔️ **Low PR approval rate** - Review PR guidelines and provide clearer contribution standards")
        
        # Enhanced documentation insights
        doc_score = analysis.get("documentation_score", {})
        doc_percentage = doc_score.get("percentage", 0)
        
        if doc_percentage < 30:
            insights.append("📚 **Critical: Poor documentation** - Urgently add README, contributing guides, and API docs")
        elif doc_percentage < 50:
            insights.append("📖 **Documentation needs improvement** - Add usage examples, architecture diagrams, and setup guides")
        elif doc_percentage < 70:
            insights.append("📝 **Basic documentation present** - Consider adding advanced guides and troubleshooting sections")
        else:
            insights.append(f"✨ **Good documentation** - {doc_percentage:.0f}% score. Keep maintaining and updating docs")
        
        # Specific documentation recommendations
        for recommendation in doc_score.get("recommendations", [])[:3]:
            insights.append(f"💡 {recommendation}")
        
        # Enhanced security insights
        security = analysis.get("security_alerts", {})
        
        if not security.get("has_security_policy"):
            insights.append("🔒 **Missing security policy** - Add SECURITY.md with vulnerability disclosure process")
        
        if not security.get("dependabot_enabled"):
            insights.append("🤖 **Dependabot not configured** - Enable automatic dependency updates to patch vulnerabilities")
        
        # Dependency insights
        dependencies = analysis.get("dependencies", {})
        if dependencies.get("package_managers"):
            insights.append(f"📦 **Package managers detected**: {', '.join(dependencies['package_managers'])}. Ensure all are properly configured")
        
        # Enhanced branch insights
        branch_analysis = analysis.get("branch_analysis", {})
        stale_branches = branch_analysis.get("stale_branches", [])
        
        if len(stale_branches) > 10:
            insights.append(f"🌿 **Critical: {len(stale_branches)} stale branches** - Implement branch cleanup policy and automation")
        elif len(stale_branches) > 5:
            insights.append(f"🔀 **{len(stale_branches)} stale branches detected** - Review and delete merged/abandoned branches")
        
        protected_branches = branch_analysis.get("protected_branches", [])
        if not protected_branches:
            insights.append("⚠️ **No protected branches** - Protect main/master branch with review requirements")
        
        # Enhanced code quality insights
        complexity = analysis.get("code_complexity", {})
        complexity_score = complexity.get("complexity_score", "Unknown")
        
        if complexity_score == "High":
            loc = complexity.get("estimated_loc", 0)
            insights.append(f"🔧 **High code complexity** - {loc:,} estimated LOC. Plan refactoring sprints and modularization")
        elif complexity_score == "Medium":
            insights.append("⚙️ **Moderate complexity** - Monitor growth and establish coding standards")
        
        # Enhanced file structure insights
        file_structure = analysis.get("file_structure", {})
        
        if not file_structure.get("readme_exists"):
            insights.append("📄 **Critical: Missing README** - Add comprehensive project documentation immediately")
        
        if not file_structure.get("license_exists"):
            insights.append("⚖️ **No LICENSE file** - Add appropriate license (MIT, Apache, GPL, etc.) to clarify usage rights")
        
        if not file_structure.get("ci_config_exists"):
            insights.append("🔨 **No CI/CD pipeline** - Set up GitHub Actions, Jenkins, or GitLab CI for automated testing")
        
        # File type distribution insights
        file_types = file_structure.get("file_types", {})
        if file_types:
            dominant_type = max(file_types.items(), key=lambda x: x[1])[0]
            insights.append(f"💻 **Primary technology**: {dominant_type} files dominate the codebase")
        
        # Large files warning
        largest_files = file_structure.get("largest_files", [])
        if largest_files:
            insights.append(f"📊 **Large files detected** - {len(largest_files)} files over 1MB. Consider using Git LFS")
        
        # Release insights
        releases = analysis.get("release_history", [])
        if not releases:
            insights.append("🏷️ **No releases found** - Start using semantic versioning and create regular releases")
        elif len(releases) == 1:
            insights.append("📦 **Only one release** - Establish regular release cycle (weekly/monthly)")
        
        # Workflow insights
        workflows = analysis.get("workflow_status", {})
        if workflows.get("has_ci_cd"):
            workflow_runs = workflows.get("workflow_runs", [])
            failed_runs = [r for r in workflow_runs if r.get("conclusion") == "failure"]
            if failed_runs:
                insights.append(f"❌ **CI/CD failures** - {len(failed_runs)} recent workflow failures need attention")
        
        return insights
    
    def compare_repositories(self, repo_urls: List[str]) -> pd.DataFrame:
        """Compare multiple repositories"""
        comparison_data = []
        
        for url in repo_urls:
            try:
                analysis = self.analyze_repository(url)
                comparison_data.append({
                    "Repository": analysis["basic_info"]["full_name"],
                    "Stars": analysis["basic_info"]["stars"],
                    "Forks": analysis["basic_info"]["forks"],
                    "Contributors": analysis["contributor_stats"]["total_contributors"],
                    "Total Commits": analysis["commit_analysis"]["total_commits"],
                    "Open Issues": analysis["issue_pr_stats"]["open_issues"],
                    "Primary Language": analysis["language_distribution"]["primary_language"],
                    "Documentation Score": analysis["documentation_score"]["percentage"],
                    "Complexity": analysis["code_complexity"]["complexity_score"],
                    "Last Updated": analysis["basic_info"]["updated_at"]
                })
            except Exception as e:
                print(f"Error analyzing {url}: {e}")
        
        return pd.DataFrame(comparison_data)
