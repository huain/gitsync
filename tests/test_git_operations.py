import os
import tempfile
import subprocess
import pytest
from git_operations import GitOperations

@pytest.fixture
def temp_git_repo():
    """创建临时git仓库用于测试"""
    temp_dir = tempfile.mkdtemp()
    subprocess.run(['git', 'init'], cwd=temp_dir, capture_output=True, text=True)
    subprocess.run(['git', 'config', 'user.name', 'Test User'], cwd=temp_dir, capture_output=True)
    subprocess.run(['git', 'config', 'user.email', 'test@example.com'], cwd=temp_dir, capture_output=True)

    # 创建初始提交
    with open(os.path.join(temp_dir, 'README.md'), 'w') as f:
        f.write('# Test Repo\n')
    subprocess.run(['git', 'add', 'README.md'], cwd=temp_dir, capture_output=True)
    subprocess.run(['git', 'commit', '-m', 'initial commit'], cwd=temp_dir, capture_output=True)

    # 添加remote
    subprocess.run(['git', 'remote', 'add', 'origin', 'https://github.com/test/test.git'], cwd=temp_dir, capture_output=True)

    yield temp_dir

    # 清理
    import shutil
    shutil.rmtree(temp_dir)

def test_get_git_remotes(temp_git_repo):
    """测试获取git remote列表"""
    remotes = GitOperations.get_git_remotes(temp_git_repo)
    assert remotes == ['origin']

def test_get_current_branch(temp_git_repo):
    """测试获取当前分支"""
    branch = GitOperations.get_current_branch(temp_git_repo)
    assert branch in ['main', 'master']  # 不同git版本默认分支名可能不同

def test_get_commit_hash(temp_git_repo):
    """测试获取分支commit hash"""
    branch = GitOperations.get_current_branch(temp_git_repo)
    commit_hash = GitOperations.get_commit_hash(temp_git_repo, branch)
    assert len(commit_hash) == 40  # 完整hash长度是40位

def test_has_uncommitted_changes_false(temp_git_repo):
    """测试无未提交修改时返回False"""
    assert GitOperations.has_uncommitted_changes(temp_git_repo) is False

def test_has_uncommitted_changes_true(temp_git_repo):
    """测试有未提交修改时返回True"""
    with open(os.path.join(temp_git_repo, 'README.md'), 'a') as f:
        f.write('new line\n')
    assert GitOperations.has_uncommitted_changes(temp_git_repo) is True

def test_get_modified_files(temp_git_repo):
    """测试获取修改文件列表"""
    # 修改已有文件
    with open(os.path.join(temp_git_repo, 'README.md'), 'a') as f:
        f.write('modified line\n')
    # 新建文件
    with open(os.path.join(temp_git_repo, 'new_file.txt'), 'w') as f:
        f.write('new content\n')
    subprocess.run(['git', 'add', 'new_file.txt'], cwd=temp_git_repo, capture_output=True)

    modified_files = GitOperations.get_modified_files(temp_git_repo)
    assert 'README.md' in modified_files
    assert 'new_file.txt' in modified_files
    assert len(modified_files) == 2

def test_checkout_branch(temp_git_repo):
    """测试切换分支"""
    # 创建新分支
    subprocess.run(['git', 'checkout', '-b', 'test-branch'], cwd=temp_git_repo, capture_output=True)
    assert GitOperations.get_current_branch(temp_git_repo) == 'test-branch'

    # 切回主分支
    main_branch = 'main' if 'main' in subprocess.run(['git', 'branch'], cwd=temp_git_repo, capture_output=True, text=True).stdout else 'master'
    GitOperations.checkout_branch(temp_git_repo, main_branch)
    assert GitOperations.get_current_branch(temp_git_repo) == main_branch

def test_reset_hard(temp_git_repo):
    """测试reset --hard操作"""
    with open(os.path.join(temp_git_repo, 'README.md'), 'w') as f:
        f.write('modified content\n')
    assert GitOperations.has_uncommitted_changes(temp_git_repo) is True

    GitOperations.reset_hard(temp_git_repo)
    assert GitOperations.has_uncommitted_changes(temp_git_repo) is False
    with open(os.path.join(temp_git_repo, 'README.md'), 'r') as f:
        assert f.read() == '# Test Repo\n'
