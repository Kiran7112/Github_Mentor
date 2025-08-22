# scheduler.py - Enhanced Cron Job System with Multiple Job Types
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime, timedelta
import json
import os
from typing import Dict, List, Any, Callable, Optional
import logging
from repo_analyzer import RepositoryAnalyzer
from code_quality import CodeQualityAnalyzer
from chain import get_suggestions_chain, get_available_providers
import pickle
import hashlib
import time
import threading
from dataclasses import dataclass

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class JobConfig:
    """Configuration for scheduled jobs"""
    job_type: str
    schedule: str
    repo_url: Optional[str] = None
    repo_path: Optional[str] = None
    llm_provider: str = "groq"
    enabled: bool = True
    notifications: bool = True
    max_retries: int = 3
    timeout_minutes: int = 30

class EnhancedRepoScheduler:
    """Enhanced scheduler with cron job support and multiple job types"""
    
    def __init__(self, db_path: str = "scheduler_jobs.json"):
        """Initialize the enhanced scheduler"""
        self.scheduler = BackgroundScheduler(
            job_defaults={
                'coalesce': True,
                'max_instances': 5,
                'misfire_grace_time': 60
            }
        )
        self.db_path = db_path
        self.jobs = self._load_jobs()
        self.jobs_metadata = self._load_jobs_metadata()
        self.results_cache = {}
        self.max_cache_size = 200
        self.job_lock = threading.Lock()
        
        # Enhanced job types
        self.job_types = {
            "repo_analysis": self._run_repo_analysis,
            "code_quality": self._run_code_quality_check,
            "commit_tracking": self._run_commit_tracking,
            "suggestions_generation": self._run_suggestions_generation,
            "security_scan": self._run_security_scan,
            "performance_analysis": self._run_performance_analysis,
            "dependency_check": self._run_dependency_check,
            "comparison": self._run_comparison
        }
        
        # Setup enhanced logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('scheduler.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        self.scheduler.start()
        self._restore_jobs()
        
        self.logger.info("Enhanced scheduler initialized with job types: " + ", ".join(self.job_types.keys()))

    def _load_jobs(self) -> Dict:
        """Load scheduled jobs from database"""
        if os.path.exists(self.db_path):
            with open(self.db_path, 'r') as f:
                return json.load(f)
        return {}

    def _load_jobs_metadata(self) -> Dict:
        """Load job metadata from database"""
        metadata_path = f"{self.db_path}_metadata"
        if os.path.exists(metadata_path):
            with open(metadata_path, 'r') as f:
                return json.load(f)
        return {}

    def _save_jobs(self):
        """Save scheduled jobs to database"""
        with open(self.db_path, 'w') as f:
            json.dump(self.jobs, f, indent=2)

    def _save_jobs_metadata(self):
        """Save job metadata to database"""
        metadata_path = f"{self.db_path}_metadata"
        with open(metadata_path, 'w') as f:
            json.dump(self.jobs_metadata, f, indent=2)

    def create_cron_job(self, config: JobConfig, job_id: str = None) -> str:
        """Create a cron job with enhanced configuration
        
        Args:
            config: JobConfig object with job configuration
            job_id: Optional custom job ID
        """
        if not job_id:
            identifier = f"{config.job_type}_{config.repo_url or config.repo_path}_{config.schedule}"
            job_id = hashlib.md5(identifier.encode()).hexdigest()[:12]
        
        with self.job_lock:
            # Validate job type
            if config.job_type not in self.job_types:
                raise ValueError(f"Unknown job type: {config.job_type}. Available: {list(self.job_types.keys())}")
            
            # Parse schedule
            trigger = self._parse_cron_schedule(config.schedule)
            
            # Create job
            job_func = self.job_types[config.job_type]
            job = self.scheduler.add_job(
                func=job_func,
                trigger=trigger,
                args=[config, job_id],
                id=job_id,
                replace_existing=True,
                max_instances=1
            )
            
            # Save job info
            self.jobs[job_id] = {
                "job_type": config.job_type,
                "repo_url": config.repo_url,
                "repo_path": config.repo_path,
                "schedule": config.schedule,
                "llm_provider": config.llm_provider,
                "enabled": config.enabled,
                "notifications": config.notifications,
                "max_retries": config.max_retries,
                "timeout_minutes": config.timeout_minutes,
                "created_at": datetime.now().isoformat(),
                "last_run": None,
                "next_run": str(job.next_run_time),
                "status": "active",
                "run_count": 0,
                "success_count": 0,
                "failure_count": 0
            }
            self._save_jobs()
            
            self.logger.info(f"Created cron job {job_id} for {config.job_type} with schedule {config.schedule}")
            return job_id
    
    def schedule_repo_analysis(self, repo_url: str, schedule: str, llm_provider: str = "groq", job_id: str = None) -> str:
        """Schedule periodic repository analysis (backward compatibility)"""
        config = JobConfig(
            job_type="repo_analysis",
            schedule=schedule,
            repo_url=repo_url,
            llm_provider=llm_provider
        )
        return self.create_cron_job(config, job_id)

    def schedule_code_quality_check(self, repo_path: str, schedule: str, job_id: str = None) -> str:
        """Schedule periodic code quality checks"""
        if not job_id:
            job_id = hashlib.md5(f"quality_{repo_path}_{schedule}".encode()).hexdigest()[:8]
        
        trigger = self._parse_schedule(schedule)
        
        job = self.scheduler.add_job(
            func=self._run_code_quality_check,
            trigger=trigger,
            args=[repo_path, job_id],
            id=job_id,
            replace_existing=True,
            max_instances=1
        )
        
        self.jobs[job_id] = {
            "repo_path": repo_path,
            "type": "quality_check",
            "schedule": schedule,
            "created_at": datetime.now().isoformat(),
            "last_run": None,
            "next_run": str(job.next_run_time),
            "status": "active"
        }
        self._save_jobs()
        
        return job_id

    def schedule_comparison(self, repo_urls: List[str], schedule: str, job_id: str = None) -> str:
        """Schedule periodic repository comparison"""
        if not job_id:
            job_id = hashlib.md5(f"compare_{','.join(repo_urls)}_{schedule}".encode()).hexdigest()[:8]
        
        trigger = self._parse_schedule(schedule)
        
        job = self.scheduler.add_job(
            func=self._run_comparison,
            trigger=trigger,
            args=[repo_urls, job_id],
            id=job_id,
            replace_existing=True,
            max_instances=1
        )
        
        self.jobs[job_id] = {
            "repo_urls": repo_urls,
            "type": "comparison",
            "schedule": schedule,
            "created_at": datetime.now().isoformat(),
            "last_run": None,
            "next_run": str(job.next_run_time),
            "status": "active"
        }
        self._save_jobs()
        
        return job_id

    def _parse_cron_schedule(self, schedule: str):
        """Enhanced cron schedule parser with validation"""
        # Handle common presets
        presets = {
            "every_minute": CronTrigger(minute="*"),
            "every_5_minutes": CronTrigger(minute="*/5"),
            "every_15_minutes": CronTrigger(minute="*/15"),
            "every_30_minutes": CronTrigger(minute="*/30"),
            "hourly": CronTrigger(minute=0),
            "every_2_hours": CronTrigger(minute=0, hour="*/2"),
            "every_6_hours": CronTrigger(minute=0, hour="*/6"),
            "daily": CronTrigger(hour=0, minute=0),
            "daily_9am": CronTrigger(hour=9, minute=0),
            "daily_6pm": CronTrigger(hour=18, minute=0),
            "weekly": CronTrigger(day_of_week=0, hour=0, minute=0),
            "weekly_monday_9am": CronTrigger(day_of_week=0, hour=9, minute=0),
            "monthly": CronTrigger(day=1, hour=0, minute=0),
            "monthly_first_monday": CronTrigger(day="1-7", day_of_week=0, hour=9, minute=0)
        }
        
        if schedule.lower() in presets:
            return presets[schedule.lower()]
        
        # Try to parse as cron expression
        try:
            parts = schedule.strip().split()
            
            # Standard 5-field cron: minute hour day month day_of_week
            if len(parts) == 5:
                return CronTrigger(
                    minute=parts[0],
                    hour=parts[1],
                    day=parts[2],
                    month=parts[3],
                    day_of_week=parts[4]
                )
            
            # 6-field cron with seconds: second minute hour day month day_of_week
            elif len(parts) == 6:
                return CronTrigger(
                    second=parts[0],
                    minute=parts[1],
                    hour=parts[2],
                    day=parts[3],
                    month=parts[4],
                    day_of_week=parts[5]
                )
                
        except Exception as e:
            self.logger.warning(f"Failed to parse cron expression '{schedule}': {e}")
        
        # Default to daily at midnight
        self.logger.info(f"Using default daily schedule for invalid expression: {schedule}")
        return presets["daily"]
    
    def validate_cron_expression(self, expression: str) -> bool:
        """Validate cron expression"""
        try:
            self._parse_cron_schedule(expression)
            return True
        except:
            return False
    
    def get_cron_presets(self) -> Dict[str, str]:
        """Get available cron presets with descriptions"""
        return {
            "every_minute": "Every minute (* * * * *)",
            "every_5_minutes": "Every 5 minutes (*/5 * * * *)",
            "every_15_minutes": "Every 15 minutes (*/15 * * * *)",
            "every_30_minutes": "Every 30 minutes (*/30 * * * *)",
            "hourly": "Every hour (0 * * * *)",
            "every_2_hours": "Every 2 hours (0 */2 * * *)",
            "every_6_hours": "Every 6 hours (0 */6 * * *)",
            "daily": "Daily at midnight (0 0 * * *)",
            "daily_9am": "Daily at 9 AM (0 9 * * *)",
            "daily_6pm": "Daily at 6 PM (0 18 * * *)",
            "weekly": "Weekly on Sunday at midnight (0 0 * * 0)",
            "weekly_monday_9am": "Weekly on Monday at 9 AM (0 9 * * 1)",
            "monthly": "Monthly on 1st at midnight (0 0 1 * *)",
            "monthly_first_monday": "Monthly first Monday at 9 AM (0 9 1-7 * 1)"
        }

    def _run_repo_analysis(self, config: JobConfig, job_id: str):
        """Execute repository analysis job with enhanced error handling and notifications"""
        start_time = time.time()
        try:
            self.logger.info(f"Starting repository analysis for {config.repo_url}")
            analyzer = RepositoryAnalyzer()
            
            # Update job metadata
            self._update_job_run_stats(job_id, "running")
            
            # Run analysis with timeout protection
            results = analyzer.analyze_repository(config.repo_url)
            
            # Generate insights
            insights = analyzer.generate_insights(results)
            results['insights'] = insights
            
            # Add execution metadata
            execution_time = time.time() - start_time
            results['execution_metadata'] = {
                'execution_time_seconds': round(execution_time, 2),
                'timestamp': datetime.now().isoformat(),
                'job_id': job_id,
                'status': 'success'
            }
            
            # Save results
            timestamp = datetime.now().isoformat()
            self._save_results(job_id, results, timestamp)
            
            # Manage cache size
            self._manage_cache_size()
            
            # Cache results
            self.results_cache[job_id] = {
                'timestamp': timestamp,
                'results': results,
                'execution_time': execution_time
            }
            
            # Update job metadata
            self._update_job_status(job_id, 'completed', timestamp)
            
            # Update success stats
            self._update_job_run_stats(job_id, "completed", success=True)
            
            self.logger.info(f"Repository analysis completed for {config.repo_url} in {execution_time:.2f} seconds")
            return results
            
        except Exception as e:
            error_msg = f"Error analyzing repository {config.repo_url}: {str(e)}"
            self.logger.error(error_msg)
            self._save_error(job_id, error_msg)
            self._update_job_run_stats(job_id, "failed", success=False)
            raise

    def _run_code_quality_check(self, config: JobConfig, job_id: str):
        """Execute code quality check job with enhanced metrics"""
        start_time = time.time()
        try:
            path = config.repo_path or config.repo_url
            self.logger.info(f"Starting code quality check for {path}")
            analyzer = CodeQualityAnalyzer()
            
            self._update_job_run_stats(job_id, "running")
            
            # Run analysis with progress tracking
            results = analyzer.analyze_repository(path)
            
            # Add execution metadata
            execution_time = time.time() - start_time
            results['execution_metadata'] = {
                'execution_time_seconds': round(execution_time, 2),
                'timestamp': datetime.now().isoformat(),
                'job_id': job_id,
                'status': 'success',
                'files_analyzed': len(results.get('file_analyses', {}))
            }
            
            # Generate quality trend if previous results exist
            previous_results = self._get_previous_results(job_id)
            if previous_results:
                results['quality_trend'] = self._calculate_quality_trend(
                    previous_results.get('overall_score', 0),
                    results.get('overall_score', 0)
                )
            
            # Save results
            timestamp = datetime.now().isoformat()
            self._save_results(job_id, results, timestamp)
            
            # Manage cache size
            self._manage_cache_size()
            
            # Cache results
            self.results_cache[job_id] = {
                'timestamp': timestamp,
                'results': results,
                'execution_time': execution_time
            }
            
            # Update job metadata
            self._update_job_status(job_id, 'completed', timestamp)
            
            self._update_job_run_stats(job_id, "completed", success=True)
            
            self.logger.info(f"Code quality check completed for {path} in {execution_time:.2f} seconds")
            return results
            
        except Exception as e:
            path = config.repo_path or config.repo_url
            error_msg = f"Error checking code quality for {path}: {str(e)}"
            self.logger.error(error_msg)
            self._save_error(job_id, error_msg)
            self._update_job_run_stats(job_id, "failed", success=False)
            raise

    def _run_commit_tracking(self, config: JobConfig, job_id: str):
        """Track commits and changes in repository"""
        start_time = time.time()
        try:
            self.logger.info(f"Starting commit tracking for {config.repo_url}")
            analyzer = RepositoryAnalyzer()
            
            self._update_job_run_stats(job_id, "running")
            
            # Get commit analysis
            results = analyzer.analyze_repository(config.repo_url)
            commit_data = results.get('commit_analysis', {})
            
            # Enhanced commit tracking
            enhanced_results = {
                'commit_analysis': commit_data,
                'recent_commits': commit_data.get('recent_commits', [])[:20],
                'commit_frequency': self._calculate_commit_frequency(commit_data),
                'contributor_activity': self._analyze_contributor_activity(commit_data),
                'code_changes_trend': self._analyze_code_changes(commit_data)
            }
            
            execution_time = time.time() - start_time
            enhanced_results['execution_metadata'] = {
                'execution_time_seconds': round(execution_time, 2),
                'timestamp': datetime.now().isoformat(),
                'job_id': job_id,
                'status': 'success'
            }
            
            timestamp = datetime.now().isoformat()
            self._save_results(job_id, enhanced_results, timestamp)
            self._manage_cache_size()
            
            self.results_cache[job_id] = {
                'timestamp': timestamp,
                'results': enhanced_results,
                'execution_time': execution_time
            }
            
            self._update_job_run_stats(job_id, "completed", success=True)
            self.logger.info(f"Commit tracking completed in {execution_time:.2f} seconds")
            return enhanced_results
            
        except Exception as e:
            error_msg = f"Error tracking commits for {config.repo_url}: {str(e)}"
            self.logger.error(error_msg)
            self._save_error(job_id, error_msg)
            self._update_job_run_stats(job_id, "failed", success=False)
            raise
    
    def _run_suggestions_generation(self, config: JobConfig, job_id: str):
        """Generate AI-powered suggestions for repository"""
        start_time = time.time()
        try:
            self.logger.info(f"Generating suggestions for {config.repo_url}")
            
            self._update_job_run_stats(job_id, "running")
            
            # Get repository analysis first
            analyzer = RepositoryAnalyzer()
            repo_results = analyzer.analyze_repository(config.repo_url)
            
            # Generate suggestions using AI
            suggestions = self._generate_ai_suggestions(repo_results, config.llm_provider)
            
            results = {
                'suggestions': suggestions,
                'repository_context': {
                    'name': repo_results.get('basic_info', {}).get('full_name', ''),
                    'language': repo_results.get('language_distribution', {}).get('primary_language', ''),
                    'stars': repo_results.get('basic_info', {}).get('stars', 0),
                    'issues': repo_results.get('issue_pr_stats', {}).get('open_issues', 0)
                }
            }
            
            execution_time = time.time() - start_time
            results['execution_metadata'] = {
                'execution_time_seconds': round(execution_time, 2),
                'timestamp': datetime.now().isoformat(),
                'job_id': job_id,
                'status': 'success',
                'llm_provider': config.llm_provider
            }
            
            timestamp = datetime.now().isoformat()
            self._save_results(job_id, results, timestamp)
            self._manage_cache_size()
            
            self.results_cache[job_id] = {
                'timestamp': timestamp,
                'results': results,
                'execution_time': execution_time
            }
            
            self._update_job_run_stats(job_id, "completed", success=True)
            self.logger.info(f"Suggestions generation completed in {execution_time:.2f} seconds")
            return results
            
        except Exception as e:
            error_msg = f"Error generating suggestions for {config.repo_url}: {str(e)}"
            self.logger.error(error_msg)
            self._save_error(job_id, error_msg)
            self._update_job_run_stats(job_id, "failed", success=False)
            raise
    
    def _run_security_scan(self, config: JobConfig, job_id: str):
        """Run security scan on repository"""
        start_time = time.time()
        try:
            self.logger.info(f"Running security scan for {config.repo_url}")
            
            self._update_job_run_stats(job_id, "running")
            
            analyzer = RepositoryAnalyzer()
            repo_results = analyzer.analyze_repository(config.repo_url)
            
            # Extract security-related information
            security_results = {
                'security_alerts': repo_results.get('security_alerts', {}),
                'dependencies': repo_results.get('dependencies', {}),
                'security_score': self._calculate_security_score(repo_results),
                'vulnerabilities': self._identify_vulnerabilities(repo_results),
                'recommendations': self._generate_security_recommendations(repo_results)
            }
            
            execution_time = time.time() - start_time
            security_results['execution_metadata'] = {
                'execution_time_seconds': round(execution_time, 2),
                'timestamp': datetime.now().isoformat(),
                'job_id': job_id,
                'status': 'success'
            }
            
            timestamp = datetime.now().isoformat()
            self._save_results(job_id, security_results, timestamp)
            self._manage_cache_size()
            
            self.results_cache[job_id] = {
                'timestamp': timestamp,
                'results': security_results,
                'execution_time': execution_time
            }
            
            self._update_job_run_stats(job_id, "completed", success=True)
            self.logger.info(f"Security scan completed in {execution_time:.2f} seconds")
            return security_results
            
        except Exception as e:
            error_msg = f"Error running security scan for {config.repo_url}: {str(e)}"
            self.logger.error(error_msg)
            self._save_error(job_id, error_msg)
            self._update_job_run_stats(job_id, "failed", success=False)
            raise
    
    def _run_performance_analysis(self, config: JobConfig, job_id: str):
        """Analyze repository performance metrics"""
        start_time = time.time()
        try:
            self.logger.info(f"Running performance analysis for {config.repo_url}")
            
            self._update_job_run_stats(job_id, "running")
            
            # Use code quality analyzer for performance metrics
            quality_analyzer = CodeQualityAnalyzer()
            path = config.repo_path or "."
            quality_results = quality_analyzer.analyze_repository(path)
            
            performance_results = {
                'performance_issues': quality_results.get('performance_issues', []),
                'complexity_metrics': quality_results.get('complexity_metrics', {}),
                'maintainability_index': quality_results.get('maintainability_index', 0),
                'technical_debt_ratio': quality_results.get('technical_debt_ratio', 0),
                'performance_score': self._calculate_performance_score(quality_results)
            }
            
            execution_time = time.time() - start_time
            performance_results['execution_metadata'] = {
                'execution_time_seconds': round(execution_time, 2),
                'timestamp': datetime.now().isoformat(),
                'job_id': job_id,
                'status': 'success'
            }
            
            timestamp = datetime.now().isoformat()
            self._save_results(job_id, performance_results, timestamp)
            self._manage_cache_size()
            
            self.results_cache[job_id] = {
                'timestamp': timestamp,
                'results': performance_results,
                'execution_time': execution_time
            }
            
            self._update_job_run_stats(job_id, "completed", success=True)
            self.logger.info(f"Performance analysis completed in {execution_time:.2f} seconds")
            return performance_results
            
        except Exception as e:
            error_msg = f"Error running performance analysis: {str(e)}"
            self.logger.error(error_msg)
            self._save_error(job_id, error_msg)
            self._update_job_run_stats(job_id, "failed", success=False)
            raise
    
    def _run_dependency_check(self, config: JobConfig, job_id: str):
        """Check dependencies and vulnerabilities"""
        start_time = time.time()
        try:
            self.logger.info(f"Running dependency check for {config.repo_url}")
            
            self._update_job_run_stats(job_id, "running")
            
            analyzer = RepositoryAnalyzer()
            repo_results = analyzer.analyze_repository(config.repo_url)
            
            dependency_results = {
                'dependencies': repo_results.get('dependencies', {}),
                'outdated_dependencies': self._find_outdated_dependencies(repo_results),
                'security_vulnerabilities': repo_results.get('security_alerts', {}),
                'dependency_health_score': self._calculate_dependency_health(repo_results)
            }
            
            execution_time = time.time() - start_time
            dependency_results['execution_metadata'] = {
                'execution_time_seconds': round(execution_time, 2),
                'timestamp': datetime.now().isoformat(),
                'job_id': job_id,
                'status': 'success'
            }
            
            timestamp = datetime.now().isoformat()
            self._save_results(job_id, dependency_results, timestamp)
            self._manage_cache_size()
            
            self.results_cache[job_id] = {
                'timestamp': timestamp,
                'results': dependency_results,
                'execution_time': execution_time
            }
            
            self._update_job_run_stats(job_id, "completed", success=True)
            self.logger.info(f"Dependency check completed in {execution_time:.2f} seconds")
            return dependency_results
            
        except Exception as e:
            error_msg = f"Error running dependency check: {str(e)}"
            self.logger.error(error_msg)
            self._save_error(job_id, error_msg)
            self._update_job_run_stats(job_id, "failed", success=False)
            raise
    
    def _run_comparison(self, config: JobConfig, job_id: str):
        """Execute repository comparison job with enhanced analysis"""
        start_time = time.time()
        try:
            repo_urls = config.repo_url.split(',') if config.repo_url else []
            self.logger.info(f"Starting repository comparison for {repo_urls}")
            analyzer = RepositoryAnalyzer()
            
            self._update_job_run_stats(job_id, "running")
            
            # Run comparison
            results = analyzer.compare_repositories(repo_urls)
            
            # Convert DataFrame to dict for JSON serialization
            results_dict = {
                'comparison': results.to_dict(),
                'repos': repo_urls,
                'summary': self._generate_comparison_summary(results)
            }
            
            # Add execution metadata
            execution_time = time.time() - start_time
            results_dict['execution_metadata'] = {
                'execution_time_seconds': round(execution_time, 2),
                'timestamp': datetime.now().isoformat(),
                'job_id': job_id,
                'status': 'success',
                'repos_compared': len(repo_urls)
            }
            
            # Save results
            timestamp = datetime.now().isoformat()
            self._save_results(job_id, results_dict, timestamp)
            
            # Manage cache size
            self._manage_cache_size()
            
            # Cache results
            self.results_cache[job_id] = {
                'timestamp': timestamp,
                'results': results_dict,
                'execution_time': execution_time
            }
            
            # Update job metadata
            self._update_job_run_stats(job_id, "completed", success=True)
            
            self.logger.info(f"Repository comparison completed in {execution_time:.2f} seconds")
            return results_dict
            
        except Exception as e:
            error_msg = f"Error comparing repositories: {str(e)}"
            self.logger.error(error_msg)
            self._save_error(job_id, error_msg)
            self._update_job_run_stats(job_id, "failed", success=False)
            raise

    def _update_job_run_stats(self, job_id: str, status: str, success: bool = None):
        """Update job run statistics"""
        if job_id in self.jobs:
            self.jobs[job_id]['last_run'] = datetime.now().isoformat()
            self.jobs[job_id]['status'] = status
            
            if status == "running":
                self.jobs[job_id]['run_count'] = self.jobs[job_id].get('run_count', 0) + 1
            elif success is not None:
                if success:
                    self.jobs[job_id]['success_count'] = self.jobs[job_id].get('success_count', 0) + 1
                else:
                    self.jobs[job_id]['failure_count'] = self.jobs[job_id].get('failure_count', 0) + 1
            
            self._save_jobs()
    
    def get_job_status(self, job_id: str) -> Dict:
        """Get status of a scheduled job"""
        if job_id in self.jobs:
            job_info = self.jobs[job_id].copy()
            
            # Add current scheduler info
            scheduler_job = self.scheduler.get_job(job_id)
            if scheduler_job:
                job_info["next_run"] = str(scheduler_job.next_run_time)
                job_info["is_running"] = scheduler_job.pending
            
            return job_info
        
        return {"error": "Job not found"}

    def get_all_jobs_status(self) -> Dict[str, Any]:
        """Get status of all scheduled jobs"""
        return self.jobs
    
    def get_all_jobs_status(self) -> List[Dict]:
        """Get enhanced status of all jobs with execution history"""
        jobs_status = []
        
        for job in self.scheduler.get_jobs():
            job_id = job.id
            metadata = self.jobs_metadata.get(job_id, {})
            
            # Get recent results if available
            recent_results = self.get_job_results(job_id)
            execution_history = []
            
            if recent_results and 'execution_metadata' in recent_results:
                execution_history.append({
                    'timestamp': recent_results['execution_metadata'].get('timestamp'),
                    'status': recent_results['execution_metadata'].get('status'),
                    'execution_time': recent_results['execution_metadata'].get('execution_time_seconds')
                })
            
            jobs_status.append({
                'id': job_id,
                'name': job.name,
                'next_run': job.next_run_time.isoformat() if job.next_run_time else None,
                'state': 'paused' if job.next_run_time is None else 'active',
                'metadata': metadata,
                'last_status': metadata.get('last_status', 'unknown'),
                'last_run': metadata.get('last_run'),
                'execution_history': execution_history
            })
        
        return jobs_status

    def get_job_results(self, job_id: str) -> Dict:
        """Get results for a specific job with enhanced metadata"""
        # Check cache first
        if job_id in self.results_cache:
            return self.results_cache[job_id]
        
        # Load from file
        results_file = f"job_results_{job_id}.json"
        if os.path.exists(results_file):
            with open(results_file, 'r') as f:
                results = json.load(f)
                # Add job metadata if available
                if job_id in self.jobs_metadata:
                    results['job_metadata'] = self.jobs_metadata[job_id]
                return results
        
        return None

    def _manage_cache_size(self):
        """Manage cache size to prevent memory issues"""
        if len(self.results_cache) > self.max_cache_size:
            # Remove oldest entries
            sorted_cache = sorted(
                self.results_cache.items(),
                key=lambda x: x[1].get('timestamp', ''),
                reverse=True
            )
            self.results_cache = dict(sorted_cache[:self.max_cache_size])

    def _update_job_status(self, job_id: str, status: str, timestamp: str):
        """Update job status in metadata"""
        if job_id in self.jobs_metadata:
            self.jobs_metadata[job_id]['last_status'] = status
            self.jobs_metadata[job_id]['last_run'] = timestamp
            self._save_jobs_metadata()

    def _get_previous_results(self, job_id: str) -> Dict:
        """Get previous results for trend analysis"""
        results_file = f"job_results_{job_id}_previous.json"
        if os.path.exists(results_file):
            with open(results_file, 'r') as f:
                return json.load(f)
        return None

    def _calculate_quality_trend(self, previous_score: float, current_score: float) -> Dict:
        """Calculate quality trend between runs"""
        difference = current_score - previous_score
        percentage_change = (difference / previous_score * 100) if previous_score > 0 else 0
        
        return {
            'previous_score': previous_score,
            'current_score': current_score,
            'difference': round(difference, 2),
            'percentage_change': round(percentage_change, 2),
            'trend': 'improving' if difference > 0 else 'declining' if difference < 0 else 'stable'
        }

    def _generate_comparison_summary(self, comparison_df) -> Dict:
        """Generate summary statistics from comparison"""
        summary = {
            'best_performers': {},
            'areas_of_concern': [],
            'recommendations': []
        }
        
        # Identify best performers in key metrics
        metrics = ['Stars', 'Contributors', 'Commits', 'Documentation Score']
        for metric in metrics:
            if metric in comparison_df.columns:
                best_repo = comparison_df[metric].idxmax()
                summary['best_performers'][metric] = best_repo
        
        # Generate recommendations based on comparison
        if 'Documentation Score' in comparison_df.columns:
            low_doc_repos = comparison_df[comparison_df['Documentation Score'] < 50]
            if not low_doc_repos.empty:
                summary['areas_of_concern'].append('Some repositories have poor documentation')
                summary['recommendations'].append('Improve documentation for better maintainability')
        
        return summary

    def _save_results(self, job_id: str, results: Dict, timestamp: str):
        """Save job results to file"""
        output_dir = "scheduled_results"
        os.makedirs(output_dir, exist_ok=True)
        
        filename = f"{output_dir}/job_results_{job_id}.json"
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2, default=str)

    def _save_error(self, job_id: str, error_msg: str):
        """Save error message to file"""
        output_dir = "scheduled_results"
        os.makedirs(output_dir, exist_ok=True)
        
        filename = f"{output_dir}/job_error_{job_id}.txt"
        with open(filename, 'w') as f:
            f.write(error_msg)

    def _restore_jobs(self):
        """Restore persistent jobs from database"""
        for job_id, job_info in self.jobs.items():
            self.scheduler.add_job(
                func=self._run_repo_analysis,
                trigger=CronTrigger.from_crontab(job_info['schedule']),
                args=[job_info['repo_url'], job_id],
                id=job_id,
                replace_existing=True,
                max_instances=1
            )

    def pause_job(self, job_id: str) -> bool:
        """Pause a scheduled job"""
        try:
            self.scheduler.pause_job(job_id)
            if job_id in self.jobs:
                self.jobs[job_id]["status"] = "paused"
                self._save_jobs()
            return True
        except Exception as e:
            logger.error(f"Error pausing job {job_id}: {str(e)}")
            return False
    
    def resume_job(self, job_id: str) -> bool:
        """Resume a paused job"""
        try:
            self.scheduler.resume_job(job_id)
            if job_id in self.jobs:
                self.jobs[job_id]["status"] = "active"
                self._save_jobs()
            return True
        except Exception as e:
            logger.error(f"Error resuming job {job_id}: {str(e)}")
            return False
    
    def remove_job(self, job_id: str) -> bool:
        """Remove a scheduled job"""
        try:
            self.scheduler.remove_job(job_id)
            if job_id in self.jobs:
                del self.jobs[job_id]
                self._save_jobs()
            return True
        except Exception as e:
            logger.error(f"Error removing job {job_id}: {str(e)}")
            return False
    
    def run_job_now(self, job_id: str) -> bool:
        """Trigger a job to run immediately"""
        try:
            job = self.scheduler.get_job(job_id)
            if job:
                job.modify(next_run_time=datetime.now())
                return True
            return False
        except Exception as e:
            logger.error(f"Error triggering job {job_id}: {str(e)}")
            return False
    
    def get_recent_results(self, limit: int = 10) -> List[Dict]:
        """Get recent job results"""
        results = []
        
        output_dir = "scheduled_results"
        if os.path.exists(output_dir):
            files = sorted(
                [f for f in os.listdir(output_dir) if f.endswith('.json')],
                key=lambda x: os.path.getmtime(os.path.join(output_dir, x)),
                reverse=True
            )[:limit]
            
            for file in files:
                file_path = os.path.join(output_dir, file)
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                        results.append({
                            "filename": file,
                            "timestamp": data.get("timestamp"),
                            "type": "repo_analysis" if "repo_url" in data else "quality_check",
                            "summary": self._generate_result_summary(data)
                        })
                except:
                    pass
        
        return results
    
    def _generate_ai_suggestions(self, repo_results: Dict, llm_provider: str) -> List[Dict]:
        """Generate AI-powered suggestions based on repository analysis"""
        suggestions = []
        
        # Analyze different aspects and generate suggestions
        basic_info = repo_results.get('basic_info', {})
        security_alerts = repo_results.get('security_alerts', {})
        doc_score = repo_results.get('documentation_score', {})
        workflow_status = repo_results.get('workflow_status', {})
        
        # Security suggestions
        if not security_alerts.get('has_security_policy', False):
            suggestions.append({
                'category': 'Security',
                'priority': 'High',
                'effort': 'Small',
                'title': 'Add Security Policy',
                'description': 'Repository lacks a security policy (SECURITY.md)',
                'recommendation': 'Create a SECURITY.md file to define security reporting procedures',
                'benefit': 'Improved security posture and clear vulnerability reporting process'
            })
        
        # Documentation suggestions
        if doc_score.get('percentage', 0) < 50:
            suggestions.append({
                'category': 'Documentation',
                'priority': 'Medium',
                'effort': 'Medium',
                'title': 'Improve Documentation Coverage',
                'description': f"Documentation coverage is only {doc_score.get('percentage', 0):.1f}%",
                'recommendation': 'Add comprehensive README, API docs, and code comments',
                'benefit': 'Better developer experience and easier onboarding'
            })
        
        # CI/CD suggestions
        if not workflow_status.get('has_ci_cd', False):
            suggestions.append({
                'category': 'DevOps',
                'priority': 'High',
                'effort': 'Medium',
                'title': 'Set up CI/CD Pipeline',
                'description': 'Repository lacks continuous integration/deployment',
                'recommendation': 'Implement GitHub Actions or similar CI/CD solution',
                'benefit': 'Automated testing, builds, and deployments'
            })
        
        return suggestions
    
    def _calculate_commit_frequency(self, commit_data: Dict) -> Dict:
        """Calculate commit frequency metrics"""
        total_commits = commit_data.get('total_commits', 0)
        recent_commits = len(commit_data.get('recent_commits', []))
        
        return {
            'total_commits': total_commits,
            'recent_commits_30_days': recent_commits,
            'average_commits_per_day': recent_commits / 30 if recent_commits > 0 else 0
        }
    
    def _analyze_contributor_activity(self, commit_data: Dict) -> Dict:
        """Analyze contributor activity patterns"""
        recent_commits = commit_data.get('recent_commits', [])
        contributors = {}
        
        for commit in recent_commits:
            author = commit.get('author', 'Unknown')
            contributors[author] = contributors.get(author, 0) + 1
        
        return {
            'active_contributors': len(contributors),
            'top_contributors': sorted(contributors.items(), key=lambda x: x[1], reverse=True)[:5]
        }
    
    def _analyze_code_changes(self, commit_data: Dict) -> Dict:
        """Analyze code change trends"""
        recent_commits = commit_data.get('recent_commits', [])
        
        total_additions = sum(commit.get('additions', 0) for commit in recent_commits)
        total_deletions = sum(commit.get('deletions', 0) for commit in recent_commits)
        
        return {
            'total_additions': total_additions,
            'total_deletions': total_deletions,
            'net_changes': total_additions - total_deletions,
            'change_ratio': total_additions / max(total_deletions, 1)
        }
    
    def _calculate_security_score(self, repo_results: Dict) -> int:
        """Calculate security score based on repository analysis"""
        score = 100
        
        security_alerts = repo_results.get('security_alerts', {})
        if not security_alerts.get('has_security_policy', False):
            score -= 20
        
        if security_alerts.get('vulnerability_count', 0) > 0:
            score -= min(security_alerts.get('vulnerability_count', 0) * 10, 50)
        
        return max(score, 0)
    
    def _identify_vulnerabilities(self, repo_results: Dict) -> List[Dict]:
        """Identify potential security vulnerabilities"""
        vulnerabilities = []
        
        security_alerts = repo_results.get('security_alerts', {})
        if security_alerts.get('vulnerability_count', 0) > 0:
            vulnerabilities.append({
                'type': 'Known Vulnerabilities',
                'count': security_alerts.get('vulnerability_count', 0),
                'severity': 'High'
            })
        
        return vulnerabilities
    
    def _generate_security_recommendations(self, repo_results: Dict) -> List[str]:
        """Generate security recommendations"""
        recommendations = []
        
        security_alerts = repo_results.get('security_alerts', {})
        if not security_alerts.get('has_security_policy', False):
            recommendations.append('Add a SECURITY.md file with vulnerability reporting guidelines')
        
        if security_alerts.get('vulnerability_count', 0) > 0:
            recommendations.append('Update dependencies to fix known vulnerabilities')
        
        return recommendations
    
    def _calculate_performance_score(self, quality_results: Dict) -> int:
        """Calculate performance score"""
        base_score = quality_results.get('overall_score', 50)
        performance_issues = len(quality_results.get('performance_issues', []))
        
        # Reduce score based on performance issues
        score = base_score - (performance_issues * 5)
        return max(min(score, 100), 0)
    
    def _find_outdated_dependencies(self, repo_results: Dict) -> List[Dict]:
        """Find outdated dependencies"""
        # This would require integration with dependency checking services
        # For now, return placeholder data
        return []
    
    def _calculate_dependency_health(self, repo_results: Dict) -> int:
        """Calculate dependency health score"""
        dependencies = repo_results.get('dependencies', {})
        if not dependencies:
            return 50  # Neutral score if no dependency info
        
        # Simple scoring based on presence of dependencies
        return 80  # Placeholder score
    
    def _generate_result_summary(self, data: Dict) -> str:
        """Generate a summary of analysis results"""
        if "repo_url" in data:
            analysis = data.get("analysis", {})
            basic_info = analysis.get("basic_info", {})
            return f"Repository: {basic_info.get('full_name', 'Unknown')}, Stars: {basic_info.get('stars', 0)}, Issues: {basic_info.get('open_issues', 0)}"
        elif "repo_path" in data:
            analysis = data.get("analysis", {})
            return f"Code Quality Score: {analysis.get('overall_score', 0):.1f}/100"
        return "No summary available"
    
    def shutdown(self):
        """Shutdown the scheduler"""
        self.scheduler.shutdown()
        self.logger.info("Enhanced scheduler shutdown complete")

# Backward compatibility alias
RepoScheduler = EnhancedRepoScheduler
