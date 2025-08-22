# app_complete.py - Complete Enhanced GitHub Codebase AI Mentor
import streamlit as st
from github_loader import clone_github_repo, get_repo_structure
from vectorstore import VectorStore
from chain import get_qa_chain, get_suggestions_chain, get_available_providers, get_provider_info
from repo_analyzer import RepositoryAnalyzer
from code_quality import CodeQualityAnalyzer
from scheduler import EnhancedRepoScheduler, JobConfig
import os
import shutil
import stat
from dotenv import load_dotenv
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from datetime import datetime, timedelta
import json
import uuid
import time
import chromadb
import re


# Load environment variables
load_dotenv()

# Page config
st.set_page_config(
    page_title="🚀 AI Dev Mentor Pro",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .stTabs [data-baseweb="tab-list"] button [data-testid="stMarkdownContainer"] p {
        font-size: 16px;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

st.title("🚀 AI Dev Mentor Pro - Advanced Code Analysis Platform")
st.markdown("**Comprehensive repository analysis, code quality checks, and intelligent insights**")

# Initialize session state
if "qa_chain" not in st.session_state:
    st.session_state.qa_chain = None
if "repo_analyzer" not in st.session_state:
    github_token = os.getenv("GITHUB_TOKEN")
    if github_token:
        st.session_state.repo_analyzer = RepositoryAnalyzer(github_token)
    else:
        st.session_state.repo_analyzer = None
if "quality_analyzer" not in st.session_state:
    st.session_state.quality_analyzer = CodeQualityAnalyzer()
if "scheduler" not in st.session_state:
    st.session_state.scheduler = EnhancedRepoScheduler()
if "suggestions_cache" not in st.session_state:
    st.session_state.suggestions_cache = {}
if "available_providers" not in st.session_state:
    st.session_state.available_providers = get_available_providers()
if "provider_info" not in st.session_state:
    st.session_state.provider_info = get_provider_info()
if "analysis_cache" not in st.session_state:
    st.session_state.analysis_cache = {}
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "db_path" not in st.session_state:
    st.session_state.db_path = None

# Helper functions
def force_remove_readonly(func, path, exc_info):
    """Error handler for Windows permission errors with retry logic"""
    max_retries = 5
    retry_delay = 0.5  # seconds
    
    for attempt in range(max_retries):
        try:
            # Try to change permissions first
            os.chmod(path, stat.S_IWRITE)
            func(path)
            return  # Success!
        except (PermissionError, OSError) as e:
            if attempt < max_retries - 1:
                time.sleep(retry_delay)
                retry_delay *= 2  # Exponential backoff
            else:
                # Last attempt failed, raise the original exception
                raise exc_info[1] from e

def cleanup_chromadb():
    """Cleanup ChromaDB resources"""
    if st.session_state.db_path and os.path.exists(st.session_state.db_path):
        try:
            # Clear ChromaDB system cache first
            try:
                chromadb.Client().clear_system_cache()
            except:
                pass
            
            # Add a small delay
            time.sleep(0.5)
            
            # Remove the directory
            shutil.rmtree(st.session_state.db_path, onerror=force_remove_readonly)
        except Exception as e:
            print(f"Warning: Could not clean up ChromaDB: {e}")

# Register cleanup function
import atexit
atexit.register(cleanup_chromadb)

def create_metrics_dashboard(analysis):
    """Create metrics dashboard from analysis"""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("⭐ Stars", analysis["basic_info"]["stars"])
        st.metric("🍴 Forks", analysis["basic_info"]["forks"])
    
    with col2:
        st.metric("👥 Contributors", analysis["contributor_stats"]["total_contributors"])
        st.metric("💬 Open Issues", analysis["issue_pr_stats"]["open_issues"])
    
    with col3:
        st.metric("📝 Total Commits", analysis["commit_analysis"]["total_commits"])
        st.metric("🔀 Open PRs", analysis["issue_pr_stats"]["open_prs"])
    
    with col4:
        st.metric("📚 Documentation", f"{analysis['documentation_score']['percentage']:.0f}%")
        st.metric("🔒 Security", "✅" if analysis["security_alerts"]["has_security_policy"] else "⚠️")

# Sidebar Configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # Enhanced Model Selection with all providers
    st.subheader("🤖 AI Model Selection")
    
    available_providers = st.session_state.available_providers
    if not available_providers:
        st.error("❌ No LLM providers configured. Please add API keys.")
        available_providers = ["groq"]  # Fallback
    
    model_type = st.selectbox(
        "Choose LLM Provider",
        available_providers,
        help="Select the AI model provider for analysis"
    )
    
    # Show provider info
    if model_type in st.session_state.provider_info:
        provider_details = st.session_state.provider_info[model_type]
        with st.expander(f"ℹ️ {provider_details['name']} Details"):
            st.write(f"**Models**: {', '.join(provider_details['models'])}")
            st.write(f"**Max Tokens**: {provider_details['max_tokens']}")
            st.write(f"**Strengths**: {', '.join(provider_details['strengths'])}")
    
    # Repository Input
    st.subheader("📦 Repository")
    github_url = st.text_input("GitHub URL", placeholder="https://github.com/user/repo")
    branch = st.text_input("Branch", value="main")
    
    # Enhanced API Keys Configuration
    st.subheader("🔑 API Keys Configuration")
    with st.expander("Configure All Provider Keys"):
        github_token = st.text_input("GitHub Token", type="password", value=os.getenv("GITHUB_TOKEN", ""))
        groq_key = st.text_input("Groq API Key", type="password", value=os.getenv("GROQ_API_KEY", ""))
        openai_key = st.text_input("OpenAI API Key", type="password", value=os.getenv("OPENAI_API_KEY", ""))
        anthropic_key = st.text_input("Anthropic API Key", type="password", value=os.getenv("ANTHROPIC_API_KEY", ""))
        cohere_key = st.text_input("Cohere API Key", type="password", value=os.getenv("COHERE_API_KEY", ""))
        
        if st.button("💾 Save All Keys"):
            os.environ["GITHUB_TOKEN"] = github_token
            os.environ["GROQ_API_KEY"] = groq_key
            if openai_key:
                os.environ["OPENAI_API_KEY"] = openai_key
            if anthropic_key:
                os.environ["ANTHROPIC_API_KEY"] = anthropic_key
            if cohere_key:
                os.environ["COHERE_API_KEY"] = cohere_key
            
            # Refresh available providers
            st.session_state.available_providers = get_available_providers()
            st.success("✅ All keys saved! Available providers updated.")
            st.rerun()
    
    # Load Repository
    if st.button("🚀 Load & Analyze", type="primary"):
        if not github_url:
            st.error("❌ Please provide GitHub URL.")
        elif not st.session_state.available_providers:
            st.error("❌ Please configure at least one LLM provider API key.")
        else:
            with st.spinner("🔄 Processing repository..."):
                # Clean up any previous ChromaDB instance
                cleanup_chromadb()
                
                # Clone repository
                temp_dir = clone_github_repo(github_url, branch, github_token)
                if not temp_dir:
                    st.error("❌ Failed to clone repository.")
                else:
                    st.success("✅ Repository cloned!")
                    
                    # Index code
                    with st.spinner("📚 Indexing codebase..."):
                        # Create vector store
                        st.session_state.vectorstore = VectorStore()
                        
                        # Load documents from the cloned repository
                        from langchain_community.document_loaders import DirectoryLoader, TextLoader
                        loader = DirectoryLoader(
                            temp_dir,
                            glob="**/*",
                            loader_cls=TextLoader,
                            loader_kwargs={'autodetect_encoding': True},
                            silent_errors=True
                        )
                        documents = loader.load()
                        
                        if documents:
                            st.session_state.vectorstore.add_documents(documents)
                            st.success(f"✅ Indexed {len(documents)} files!")
                            
                            # Initialize QA chain
                            st.session_state.qa_chain = get_qa_chain(st.session_state.vectorstore.get_retriever(), model_type)
                            st.session_state.temp_dir = temp_dir
                        else:
                            st.error("❌ No documents found to index.")
                    
                    # Perform analysis
                    with st.spinner("🔍 Analyzing repository..."):
                        if github_token:
                            analysis = st.session_state.repo_analyzer.analyze_repository(github_url)
                            st.session_state.analysis_cache[github_url] = analysis
                            
                            # Analysis now includes insights directly
                            st.session_state.analysis_cache[f"{github_url}_insights"] = analysis.get('insights', [])
                    
                    st.success("🎉 Repository loaded and analyzed!")
                    st.balloons()

# Enhanced Main Content - Tabs with new features
tabs = st.tabs([
    "💬 Chat Assistant",
    "📊 Repository Analytics", 
    "🔍 Code Quality",
    "⏰ Enhanced Cron Jobs",
    "💡 AI Suggestions",
    "📈 Insights",
    "📋 Commit Tracking"
])

# Tab 1: Chat Assistant
with tabs[0]:
    st.header("💬 AI-Powered Code Assistant")
    
    if st.session_state.qa_chain:
        st.success("✅ Ready! Ask any question about the codebase.")
        
        # Example questions
        st.markdown("### 💡 Example Questions:")
        example_questions = [
            "What is the main architecture of this project?",
            "Find and explain the most complex functions",
            "What security vulnerabilities exist?",
            "Suggest performance improvements"
        ]
        
        for q in example_questions:
            if st.button(f"📝 {q}", key=f"ex_{q[:20]}"):
                st.session_state.current_question = q
        
        # Question input
        query = st.text_area(
            "💭 Ask your question:",
            height=100,
            placeholder="Type your question here..."
        )
        
        if st.button("🚀 Submit Question", type="primary"):
            if query:
                with st.spinner("🧠 Analyzing..."):
                    try:
                        response = st.session_state.qa_chain.invoke({"query": query})
                        result_text = response.get("result", str(response))
                        
                        # Add to history
                        st.session_state.chat_history.append({
                            "question": query,
                            "answer": result_text,
                            "timestamp": datetime.now().isoformat()
                        })
                        
                        # Display response
                        st.markdown("### 🎯 Answer")
                        st.markdown(result_text)
                        
                        # Show sources
                        if "source_documents" in response and response["source_documents"]:
                            with st.expander("📄 Sources"):
                                for doc in response["source_documents"][:3]:
                                    st.code(doc.page_content[:300], language="python")
                    
                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
        
        # Chat history
        if st.session_state.chat_history:
            st.markdown("### 📜 Recent History")
            for chat in reversed(st.session_state.chat_history[-3:]):
                with st.expander(f"Q: {chat['question'][:50]}..."):
                    st.markdown(f"**Q:** {chat['question']}")
                    st.markdown(f"**A:** {chat['answer']}")
    else:
        st.info("👈 Load a repository first!")

# Tab 2: Repository Analytics
with tabs[1]:
    st.header("📊 Repository Analytics")
    
    if github_url and github_url in st.session_state.analysis_cache:
        analysis = st.session_state.analysis_cache[github_url]
        
        # Metrics
        st.subheader("📈 Key Metrics")
        create_metrics_dashboard(analysis)
        
        # Visualizations
        col1, col2 = st.columns(2)
        
        with col1:
            # Language Distribution
            st.subheader("💻 Languages")
            if analysis["language_distribution"]["languages"]:
                fig = px.pie(
                    values=list(analysis["language_distribution"]["languages"].values()),
                    names=list(analysis["language_distribution"]["languages"].keys()),
                    title="Language Distribution"
                )
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Contributors
            st.subheader("👥 Top Contributors")
            if analysis["contributor_stats"]["top_contributors"]:
                contributors_df = pd.DataFrame(analysis["contributor_stats"]["top_contributors"][:5])
                st.dataframe(contributors_df[["username", "contributions"]])
        
        # Issue/PR Stats
        st.subheader("📋 Issues & PRs")
        issue_data = {
            "Type": ["Open Issues", "Closed Issues", "Open PRs", "Merged PRs"],
            "Count": [
                analysis["issue_pr_stats"]["open_issues"],
                analysis["issue_pr_stats"]["closed_issues"],
                analysis["issue_pr_stats"]["open_prs"],
                analysis["issue_pr_stats"]["merged_prs"]
            ]
        }
        fig = px.bar(issue_data, x="Type", y="Count", color="Type")
        st.plotly_chart(fig, use_container_width=True)
        
        # Export
        if st.button("💾 Export Analysis"):
            json_str = json.dumps(analysis, indent=2, default=str)
            st.download_button(
                label="📥 Download JSON",
                data=json_str,
                file_name=f"analysis_{datetime.now().strftime('%Y%m%d')}.json",
                mime="application/json"
            )
    else:
        st.info("👈 Load a repository first!")

# Tab 3: Code Quality
with tabs[2]:
    st.header("🔍 Code Quality Analysis")
    
    # Allow manual path input for local repositories
    local_path = st.text_input("Local Repository Path (optional)", placeholder="C:\\path\\to\\repo")
    
    if github_url or local_path:
        if st.button("🔬 Run Quality Analysis"):
            with st.spinner("🔍 Analyzing code quality..."):
                try:
                    # Use local path if provided, otherwise use current directory
                    repo_path = local_path if local_path else "."
                    quality = st.session_state.quality_analyzer.analyze_repository(repo_path)
                    st.session_state.analysis_cache["quality"] = quality
                    
                    # Display results
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("🎯 Overall Score", f"{quality.get('overall_score', 0):.1f}/100")
                    
                    with col2:
                        st.metric("📊 Grade", quality.get('quality_grade', 'N/A'))
                    
                    with col3:
                        st.metric("📁 Files Analyzed", quality.get('analyzed_files', 0))
                    
                    with col4:
                        st.metric("🔒 Security Issues", len(quality.get("security_vulnerabilities", [])))
                    
                    # Suggestions
                    if quality.get("suggestions"):
                        st.subheader("💡 Suggestions")
                        for suggestion in quality.get("suggestions", [])[:10]:
                            st.info(suggestion)
                    
                    # Critical Issues
                    if quality.get("critical_issues"):
                        st.subheader("🚨 Critical Issues")
                        for issue in quality.get("critical_issues", [])[:5]:
                            st.error(issue.get('message', str(issue)))
                    
                    # Performance Issues
                    if quality.get("performance_issues"):
                        st.subheader("⚡ Performance Issues")
                        for issue in quality["performance_issues"][:5]:
                            st.warning(issue)
                    
                    # Technical Debt
                    if quality.get("technical_debt_ratio"):
                        st.subheader("📊 Technical Metrics")
                        col1, col2 = st.columns(2)
                        with col1:
                            st.metric("Technical Debt Ratio", f"{quality.get('technical_debt_ratio', 0):.1f}%")
                        with col2:
                            st.metric("Maintainability Index", f"{quality.get('maintainability_index', 0):.1f}")
                    
                    # Detailed metrics
                    with st.expander("📈 View Detailed Metrics"):
                        st.json(quality)
                        
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
    else:
        st.info("👈 Load a repository first!")

# Tab 4: Scheduled Jobs
with tabs[3]:
    st.header("⏰ Scheduled Analysis Jobs")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📅 Create New Job")
        
        job_type = st.selectbox(
            "Job Type",
            ["Repository Analysis", "Code Quality Check"]
        )
        
        job_repo = st.text_input("Repository URL", value=github_url or "")
        schedule = st.selectbox(
            "Schedule",
            ["hourly", "daily", "weekly", "monthly"]
        )
        
        if st.button("➕ Create Job"):
            if job_repo:
                if job_type == "Repository Analysis":
                    job_id = st.session_state.scheduler.schedule_repo_analysis(
                        repo_url=job_repo,
                        github_token=github_token,
                        schedule=schedule
                    )
                else:
                    # For code quality, we'd need a different approach since it requires local access
                    st.warning("Code quality checks require local repository access")
                    job_id = None
                st.success(f"✅ Job created: {job_id}")
    
    with col2:
        st.subheader("📋 Active Jobs")
        
        jobs = st.session_state.scheduler.get_job_status()
        
        if jobs:
            for job_id, job_info in jobs.items():
                with st.expander(f"Job: {job_id[:8]}..."):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.write(f"**Type**: {job_info.get('type', 'N/A')}")
                        st.write(f"**Schedule**: {job_info.get('schedule', 'N/A')}")
                    with col2:
                        st.write(f"**Status**: {job_info.get('status', 'N/A')}")
                        st.write(f"**Last Run**: {job_info.get('last_run', 'Never')}")
                    with col3:
                        if st.button(f"▶️ Run Now", key=f"run_{job_id}"):
                            st.session_state.scheduler.run_job_now(job_id)
                            st.success("Job triggered!")
                        if st.button(f"🗑️ Delete", key=f"del_{job_id}"):
                            st.session_state.scheduler.remove_job(job_id)
                            st.success("Job deleted!")
                            st.rerun()
        else:
            st.info("No active jobs")

# Tab 5: Insights
with tabs[4]:
    st.header("📈 AI-Generated Insights")
    
    if github_url and f"{github_url}_insights" in st.session_state.analysis_cache:
        insights = st.session_state.analysis_cache[f"{github_url}_insights"]
        
        st.subheader("🎯 Key Insights")
        
        for insight in insights:
            if isinstance(insight, dict):
                category = insight.get('category', 'General')
                insight_text = insight.get('insight', '')
                st.info(f"**{category}**: {insight_text}")
                if 'recommendation' in insight:
                    st.success(f"💡 {insight['recommendation']}")
            else:
                # Handle string insights
                if "Low" in str(insight) or "Missing" in str(insight):
                    st.warning(insight)
                else:
                    st.success(insight)
        
        # Recommendations
        st.subheader("🚀 Recommendations")
        
        analysis = st.session_state.analysis_cache[github_url]
        
        recommendations = []
        
        if not analysis["security_alerts"]["has_security_policy"]:
            recommendations.append("🔒 Add a SECURITY.md file")
        
        if analysis["documentation_score"]["percentage"] < 50:
            recommendations.append("📚 Improve documentation coverage")
        
        if not analysis["workflow_status"]["has_ci_cd"]:
            recommendations.append("🔧 Set up CI/CD pipeline")
        
        if len(analysis["branch_analysis"]["stale_branches"]) > 3:
            recommendations.append("🌿 Clean up stale branches")
        
        for rec in recommendations:
            st.info(rec)
        
        # Export
        if st.button("💾 Export Insights"):
            report = {
                "repository": github_url,
                "timestamp": datetime.now().isoformat(),
                "insights": insights,
                "recommendations": recommendations
            }
            
            json_str = json.dumps(report, indent=2)
            st.download_button(
                label="📥 Download Report",
                data=json_str,
                file_name=f"insights_{datetime.now().strftime('%Y%m%d')}.json",
                mime="application/json"
            )
    else:
        st.info("👈 Load and analyze a repository first!")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center; color: #666;'>
        <p>🚀 AI Dev Mentor Pro | Powered by Advanced AI Models</p>
        <p>Features: Repository Analysis • Code Quality • Scheduled Jobs • AI Insights</p>
    </div>
    """,
    unsafe_allow_html=True
)