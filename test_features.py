#!/usr/bin/env python3
"""
Test script to verify all enhanced features are working correctly
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_imports():
    """Test that all modules can be imported"""
    print("Testing imports...")
    try:
        from repo_analyzer import RepositoryAnalyzer
        print("✓ repo_analyzer imported successfully")
        
        from code_quality import CodeQualityAnalyzer
        print("✓ code_quality imported successfully")
        
        from scheduler import RepoScheduler
        print("✓ scheduler imported successfully")
        
        from github_loader import GitHubLoader
        print("✓ github_loader imported successfully")
        
        from vectorstore import VectorStore
        print("✓ vectorstore imported successfully")
        
        from chain import QAChain
        print("✓ chain imported successfully")
        
        return True
    except Exception as e:
        print(f"✗ Import error: {e}")
        return False

def test_code_quality():
    """Test code quality analyzer"""
    print("\nTesting Code Quality Analyzer...")
    try:
        from code_quality import CodeQualityAnalyzer
        analyzer = CodeQualityAnalyzer()
        
        # Test on current directory
        result = analyzer.analyze_repository(".")
        
        if result:
            print(f"✓ Code quality analysis completed")
            print(f"  - Quality Score: {result.get('overall_score', 0):.1f}/100")
            print(f"  - Grade: {result.get('quality_grade', 'N/A')}")
            print(f"  - Files Analyzed: {result.get('analyzed_files', 0)}")
            print(f"  - Suggestions: {len(result.get('suggestions', []))}")
            return True
        else:
            print("✗ Code quality analysis returned empty result")
            return False
    except Exception as e:
        print(f"✗ Code quality test error: {e}")
        return False

def test_scheduler():
    """Test scheduler functionality"""
    print("\nTesting Scheduler...")
    try:
        from scheduler import RepoScheduler
        scheduler = RepoScheduler()
        
        # Test scheduling a job
        job_id = scheduler.schedule_repo_analysis(
            repo_url="https://github.com/test/repo",
            github_token="test_token",
            schedule="daily"
        )
        
        if job_id:
            print(f"✓ Job scheduled successfully: {job_id[:8]}...")
            
            # Test getting job status
            jobs = scheduler.get_job_status()
            if job_id in jobs:
                print(f"✓ Job status retrieved successfully")
                
                # Test removing job
                scheduler.remove_job(job_id)
                print(f"✓ Job removed successfully")
                return True
            else:
                print("✗ Job not found in status")
                return False
        else:
            print("✗ Failed to schedule job")
            return False
    except Exception as e:
        print(f"✗ Scheduler test error: {e}")
        return False

def test_repo_analyzer():
    """Test repository analyzer (requires GitHub token)"""
    print("\nTesting Repository Analyzer...")
    
    github_token = os.getenv("GITHUB_TOKEN")
    if not github_token:
        print("⚠ Skipping repo analyzer test (no GitHub token)")
        return True
    
    try:
        from repo_analyzer import RepositoryAnalyzer
        analyzer = RepositoryAnalyzer(github_token)
        
        # Test with a small public repo
        result = analyzer.analyze_repository("https://github.com/octocat/Hello-World")
        
        if result:
            print(f"✓ Repository analysis completed")
            print(f"  - Commits: {result.get('commit_analysis', {}).get('total_commits', 0)}")
            print(f"  - Contributors: {result.get('contributor_stats', {}).get('total_contributors', 0)}")
            print(f"  - Insights: {len(result.get('insights', []))}")
            return True
        else:
            print("✗ Repository analysis returned empty result")
            return False
    except Exception as e:
        print(f"✗ Repository analyzer test error: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 50)
    print("Testing Enhanced GitHub Repository Analyzer")
    print("=" * 50)
    
    results = []
    
    # Run tests
    results.append(("Imports", test_imports()))
    results.append(("Code Quality", test_code_quality()))
    results.append(("Scheduler", test_scheduler()))
    results.append(("Repository Analyzer", test_repo_analyzer()))
    
    # Summary
    print("\n" + "=" * 50)
    print("Test Summary")
    print("=" * 50)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASSED" if result else "✗ FAILED"
        print(f"{name}: {status}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! The enhanced features are working correctly.")
    else:
        print(f"\n⚠ {total - passed} test(s) failed. Please review the errors above.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
