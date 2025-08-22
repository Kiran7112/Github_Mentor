"""
Test script for app_complete.py to verify all enhanced features
"""

import sys
import os
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

def test_imports():
    """Test that all required modules can be imported"""
    print("Testing imports...")
    try:
        from github_loader import GitHubLoader
        print("✓ GitHubLoader imported")
        
        from vectorstore import VectorStore
        print("✓ VectorStore imported")
        
        from chain import QAChain
        print("✓ QAChain imported")
        
        from repo_analyzer import RepositoryAnalyzer
        print("✓ RepositoryAnalyzer imported")
        
        from code_quality import CodeQualityAnalyzer
        print("✓ CodeQualityAnalyzer imported")
        
        from scheduler import RepoScheduler
        print("✓ RepoScheduler imported")
        
        return True
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False

def test_github_loader():
    """Test GitHubLoader functionality"""
    print("\nTesting GitHubLoader...")
    try:
        from github_loader import GitHubLoader
        
        # Test with a small public repo (no token required)
        loader = GitHubLoader(
            repo_url="https://github.com/octocat/Hello-World",
            branch="master"
        )
        
        documents = loader.load()
        if documents:
            print(f"✓ Loaded {len(documents)} documents from test repo")
            return True
        else:
            print("✗ No documents loaded")
            return False
    except Exception as e:
        print(f"✗ GitHubLoader error: {e}")
        return False

def test_vectorstore():
    """Test VectorStore functionality"""
    print("\nTesting VectorStore...")
    try:
        from vectorstore import VectorStore
        from langchain.schema import Document
        
        # Create test documents
        docs = [
            Document(page_content="Test content 1", metadata={"source": "test1.py"}),
            Document(page_content="Test content 2", metadata={"source": "test2.py"})
        ]
        
        # Initialize vector store
        vs = VectorStore()
        vs.add_documents(docs)
        
        # Test retriever
        retriever = vs.get_retriever()
        if retriever:
            print("✓ VectorStore initialized and retriever created")
            return True
        else:
            print("✗ Failed to create retriever")
            return False
    except Exception as e:
        print(f"✗ VectorStore error: {e}")
        return False

def test_qa_chain():
    """Test QAChain functionality"""
    print("\nTesting QAChain...")
    try:
        from chain import QAChain
        from vectorstore import VectorStore
        from langchain.schema import Document
        
        # Create simple vector store
        docs = [
            Document(page_content="Python is a programming language", metadata={"source": "test.py"})
        ]
        vs = VectorStore()
        vs.add_documents(docs)
        
        # Initialize QA chain
        qa = QAChain(vs.get_retriever())
        
        # Test invoke method
        response = qa.invoke({"query": "What is Python?"})
        if response:
            print("✓ QAChain invoke method works")
            return True
        else:
            print("✗ No response from QAChain")
            return False
    except Exception as e:
        print(f"✗ QAChain error: {e}")
        return False

def test_code_quality():
    """Test CodeQualityAnalyzer functionality"""
    print("\nTesting CodeQualityAnalyzer...")
    try:
        from code_quality import CodeQualityAnalyzer
        
        analyzer = CodeQualityAnalyzer()
        
        # Analyze current directory
        results = analyzer.analyze_repository(".")
        
        if results and 'overall_score' in results:
            print(f"✓ Code quality analysis completed")
            print(f"  - Overall score: {results['overall_score']:.1f}/100")
            print(f"  - Quality grade: {results.get('quality_grade', 'N/A')}")
            print(f"  - Files analyzed: {results.get('analyzed_files', 0)}")
            return True
        else:
            print("✗ Analysis incomplete")
            return False
    except Exception as e:
        print(f"✗ CodeQualityAnalyzer error: {e}")
        return False

def test_scheduler():
    """Test RepoScheduler functionality"""
    print("\nTesting RepoScheduler...")
    try:
        from scheduler import RepoScheduler
        import uuid
        
        scheduler = RepoScheduler()
        
        # Test job scheduling
        job_id = str(uuid.uuid4())
        scheduler.jobs[job_id] = {
            'type': 'test',
            'schedule': 'daily',
            'status': 'scheduled',
            'last_run': None
        }
        
        # Test job status retrieval
        status = scheduler.get_job_status()
        
        if job_id in status:
            print("✓ Scheduler job management works")
            
            # Test job removal
            scheduler.remove_job(job_id)
            status_after = scheduler.get_job_status()
            
            if job_id not in status_after:
                print("✓ Job removal works")
                return True
            else:
                print("✗ Job removal failed")
                return False
        else:
            print("✗ Job not found in status")
            return False
    except Exception as e:
        print(f"✗ RepoScheduler error: {e}")
        return False

def test_repo_analyzer():
    """Test RepositoryAnalyzer functionality"""
    print("\nTesting RepositoryAnalyzer...")
    
    github_token = os.getenv("GITHUB_TOKEN")
    if not github_token:
        print("⚠ Skipping RepositoryAnalyzer test (no GITHUB_TOKEN)")
        return None
    
    try:
        from repo_analyzer import RepositoryAnalyzer
        
        analyzer = RepositoryAnalyzer(github_token)
        
        # Test with a small public repo
        results = analyzer.analyze_repository("https://github.com/octocat/Hello-World")
        
        if results and 'metrics' in results:
            print("✓ Repository analysis completed")
            print(f"  - Stars: {results['metrics'].get('stars', 0)}")
            print(f"  - Contributors: {results['metrics'].get('contributors', 0)}")
            return True
        else:
            print("✗ Analysis incomplete")
            return False
    except Exception as e:
        print(f"✗ RepositoryAnalyzer error: {e}")
        return False

def main():
    """Run all tests"""
    print("=" * 50)
    print("Testing app_complete.py components")
    print("=" * 50)
    
    results = {
        "Imports": test_imports(),
        "GitHubLoader": test_github_loader(),
        "VectorStore": test_vectorstore(),
        "QAChain": test_qa_chain(),
        "CodeQualityAnalyzer": test_code_quality(),
        "RepoScheduler": test_scheduler(),
        "RepositoryAnalyzer": test_repo_analyzer()
    }
    
    print("\n" + "=" * 50)
    print("Test Results Summary:")
    print("=" * 50)
    
    for component, result in results.items():
        if result is None:
            status = "⚠ SKIPPED"
        elif result:
            status = "✅ PASSED"
        else:
            status = "❌ FAILED"
        print(f"{component}: {status}")
    
    # Overall result
    failed = [k for k, v in results.items() if v is False]
    if failed:
        print(f"\n❌ {len(failed)} component(s) failed: {', '.join(failed)}")
        return 1
    else:
        print("\n✅ All tested components passed!")
        return 0

if __name__ == "__main__":
    sys.exit(main())
