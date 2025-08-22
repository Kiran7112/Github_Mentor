# github_loader.py
import os
from github import Github
import git
import tempfile
import shutil
import stat

def force_remove_readonly(func, path, _):
    """Helper to fix Windows delete errors."""
    os.chmod(path, stat.S_IWRITE)
    func(path)

def clone_github_repo(repo_url, branch="main", token=None):
    """
    Clone a GitHub repo to a temporary directory.
    Uses token if provided (for private repos or higher rate limits).
    """
    temp_dir = tempfile.mkdtemp()
    try:
        # If token is provided, use it in the URL for authentication
        if token and "github.com" in repo_url:
            if repo_url.startswith("https://"):
                repo_url = repo_url.replace("https://", f"https://oauth2:{token}@")
        
        git.Repo.clone_from(repo_url, temp_dir, branch=branch)
        return temp_dir
    except Exception as e:
        print(f"Error cloning repo: {e}")
        # Cleanup on failure
        try:
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir, onerror=force_remove_readonly)
        except:
            pass
        return None

def get_repo_structure(repo_url, token=None):
    """
    Use GitHub API to list files (faster than cloning).
    """
    try:
        g = Github(token) if token else Github()
        if "github.com" in repo_url:
            repo_path = repo_url.strip("/").split("github.com/")[-1]
            user, repo = repo_path.split("/", 1)  # Handle org/repo/subdir
            repo_obj = g.get_repo(f"{user}/{repo}")
        else:
            repo_obj = g.get_repo(repo_url)

        contents = repo_obj.get_contents("")
        files = []
        while contents:
            file_content = contents.pop(0)
            if file_content.type == "dir":
                contents.extend(repo_obj.get_contents(file_content.path))
            else:
                files.append(file_content.path)
        return files
    except Exception as e:
        print(f"GitHub API error: {e}")
        return []