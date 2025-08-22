# 🚀 AI Dev Mentor Pro - Advanced GitHub Codebase Analysis Platform

A comprehensive AI-powered platform for analyzing GitHub repositories, providing code quality insights, scheduling automated analysis jobs, and offering intelligent development recommendations using state-of-the-art language models.

## ✨ Features

### 1. **Advanced AI Models**
- **Groq Integration**: Mixtral-8x7b-32768 for high-performance analysis
- **OpenAI Support**: GPT-4 Turbo for premium insights
- **Flexible Model Selection**: Choose between different AI providers
- **Enhanced Prompts**: Detailed, actionable coding mentor responses

### 2. **Repository Analytics**
- **Comprehensive Metrics**: Stars, forks, contributors, commits, issues, PRs
- **Language Distribution**: Visual breakdown of programming languages
- **Commit Analysis**: Activity patterns, frequency, and contributor insights
- **Branch Analysis**: Active and stale branch detection
- **Workflow Status**: CI/CD pipeline detection and status
- **Security Alerts**: Security policy and vulnerability detection
- **Documentation Score**: Automated documentation quality assessment

### 3. **Code Quality Analysis**
- **Multi-Language Support**: Python, JavaScript, TypeScript, Java, C++, Go, Rust
- **Complexity Metrics**: Cyclomatic complexity, maintainability index
- **Security Scanning**: Bandit integration for Python security issues
- **Code Smells Detection**: Anti-patterns, duplicate code, long methods
- **Best Practices Check**: Testing, documentation, error handling
- **Refactoring Suggestions**: Actionable improvement recommendations
- **Quality Score**: Overall codebase health score (0-100)

### 4. **Scheduled Jobs**
- **Automated Analysis**: Schedule periodic repository analysis
- **Cron Support**: Flexible scheduling (hourly, daily, weekly, monthly, custom)
- **Job Management**: Pause, resume, delete scheduled jobs
- **Result Caching**: Store and retrieve analysis results
- **Multi-Repo Comparison**: Schedule comparative analysis

### 5. **AI-Powered Chat Assistant**
- **Context-Aware Q&A**: Ask questions about the codebase
- **Code Explanation**: Understand complex functions and architecture
- **Improvement Suggestions**: Get AI-driven enhancement recommendations
- **Security Analysis**: Identify potential vulnerabilities
- **Performance Tips**: Optimization suggestions
- **Documentation Generation**: Auto-generate comprehensive docs

### 6. **Multi-Repository Comparison**
- **Side-by-Side Analysis**: Compare multiple repositories
- **Metric Comparison**: Stars, contributors, commits, documentation
- **Visual Comparisons**: Interactive charts and graphs
- **Export Results**: Download comparison data as CSV/JSON

## 📋 Prerequisites

- Python 3.8+
- Git
- GitHub account (for API access)
- API Keys:
  - Groq API Key (required)
  - GitHub Personal Access Token (recommended)
  - OpenAI API Key (optional)

## 🛠️ Installation

1. **Clone the repository:**
```bash
git clone <your-repo-url>
cd "New folder"
```

2. **Create virtual environment:**
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables:**
Create a `.env` file:
```env
GROQ_API_KEY=your_groq_api_key
GITHUB_TOKEN=your_github_token
OPENAI_API_KEY=your_openai_key  # Optional
```

## 🚀 Usage

### Running the Application

**Standard Version:**
```bash
streamlit run app.py
```

**Enhanced Version with All Features:**
```bash
streamlit run app_complete.py
```

The application will open in your browser at `http://localhost:8501`

### Quick Start Guide

1. **Configure API Keys:**
   - Open the sidebar
   - Expand "Configure Keys"
   - Enter your API keys
   - Click "Save Keys"

2. **Load a Repository:**
   - Enter GitHub repository URL (e.g., `https://github.com/facebook/react`)
   - Select branch (default: main)
   - Click "Load & Analyze"

3. **Explore Features:**
   - **Chat Assistant**: Ask questions about the code
   - **Repository Analytics**: View comprehensive metrics and visualizations
   - **Code Quality**: Run quality analysis and get suggestions
   - **Scheduled Jobs**: Set up automated analysis
   - **Insights**: View AI-generated recommendations

## 📁 Project Structure

```
New folder/
├── app.py                  # Original Streamlit application
├── app_complete.py         # Enhanced version with all features
├── chain.py               # LLM chain configuration (Groq/OpenAI)
├── github_loader.py       # GitHub repository cloning and API
├── vectorstore.py         # Code indexing with ChromaDB
├── repo_analyzer.py       # Repository analytics module
├── code_quality.py        # Code quality analysis module
├── scheduler.py           # Job scheduling with APScheduler
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (create this)
├── README.md             # This file
└── chroma_db/            # Vector database storage (auto-created)
```

## 🔧 Configuration

### Supported Models

**Groq Models:**
- mixtral-8x7b-32768 (default, recommended)
- llama-3.1-70b-versatile
- llama-3.1-8b-instant

**OpenAI Models:**
- gpt-4-turbo-preview
- gpt-4
- gpt-3.5-turbo

### Scheduling Options

- **Hourly**: Every hour
- **Daily**: Once per day at midnight
- **Weekly**: Once per week on Sunday
- **Monthly**: First day of each month
- **Custom**: Cron expression (e.g., "0 */6 * * *" for every 6 hours)

## 🎯 Use Cases

1. **Code Review Automation**: Schedule daily quality checks
2. **Project Health Monitoring**: Track metrics over time
3. **Security Auditing**: Regular vulnerability scanning
4. **Documentation Generation**: Auto-generate and update docs
5. **Team Insights**: Contributor and commit pattern analysis
6. **Technology Decisions**: Compare similar repositories
7. **Learning Tool**: Understand codebases through AI chat

## 🔒 Security Considerations

- API keys are stored in environment variables
- GitHub tokens use minimal required permissions
- No code is permanently stored (temporary cloning only)
- ChromaDB is local (no external data transmission)
- Optional authentication for scheduled jobs

## 🐛 Troubleshooting

### Common Issues

1. **"Failed to clone repository"**
   - Check repository URL and branch name
   - For private repos, ensure GitHub token has access
   - Verify internet connection

2. **"Model not available"**
   - Verify API keys are correct
   - Check API rate limits
   - Ensure model name is supported

3. **"Import error"**
   - Run `pip install -r requirements.txt`
   - Check Python version (3.8+ required)
   - Verify virtual environment is activated

4. **"Permission denied" on Windows**
   - Run as administrator
   - Check antivirus settings
   - Use the force_remove_readonly helper

## 📊 Performance Tips

- Use Groq models for faster responses
- Enable caching for repeated analyses
- Schedule heavy operations during off-hours
- Limit repository size for initial testing
- Use specific file filters when possible

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- Groq for high-performance AI models
- OpenAI for GPT models
- Streamlit for the web framework
- LangChain for LLM orchestration
- ChromaDB for vector storage
- GitHub API for repository data

## 📞 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing documentation
- Review example queries in the app

---

**Built with ❤️ using cutting-edge AI technology**
