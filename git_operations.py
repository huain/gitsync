import os
import subprocess
from typing import List, Callable, Optional

class GitOperations:
    """Git操作封装类，支持本地和远程git操作"""

    @staticmethod
    def _run_command(command: List[str], work_dir: str,
                    remote_executor: Optional[Callable[[str, str], tuple]] = None) -> str:
        """
        执行git命令，远程命令通过remote_executor执行
        :param command: git命令列表，如['git', 'status']
        :param work_dir: 工作目录
        :param remote_executor: 远程执行回调，签名：def executor(command: str, work_dir: str) -> (stdout, stderr, return_code)
        :return: 命令输出
        :raises: RuntimeError 命令执行失败
        """
        if remote_executor:
            # 远程执行
            cmd_str = ' '.join(command)
            stdout, stderr, return_code = remote_executor(cmd_str, work_dir)
        else:
            # 本地执行
            result = subprocess.run(command, cwd=work_dir, capture_output=True, text=True)
            stdout = result.stdout
            stderr = result.stderr
            return_code = result.returncode

        if return_code != 0:
            raise RuntimeError(f"Git命令执行失败: {' '.join(command)}\n错误: {stderr}")

        return stdout.strip()

    @staticmethod
    def get_git_remotes(repo_path: str, remote_executor: Optional[Callable] = None) -> List[str]:
        """获取仓库的所有remote别名"""
        output = GitOperations._run_command(['git', 'remote'], repo_path, remote_executor)
        return [r.strip() for r in output.split('\n') if r.strip()]

    @staticmethod
    def get_current_branch(repo_path: str, remote_executor: Optional[Callable] = None) -> str:
        """获取当前所在分支名"""
        return GitOperations._run_command(['git', 'rev-parse', '--abbrev-ref', 'HEAD'], repo_path, remote_executor)

    @staticmethod
    def get_commit_hash(repo_path: str, branch: str, remote_executor: Optional[Callable] = None) -> str:
        """获取指定分支的最新commit hash"""
        return GitOperations._run_command(['git', 'rev-parse', branch], repo_path, remote_executor)

    @staticmethod
    def has_uncommitted_changes(repo_path: str, remote_executor: Optional[Callable] = None) -> bool:
        """检查是否有未提交的修改"""
        output = GitOperations._run_command(['git', 'status', '--porcelain'], repo_path, remote_executor)
        return len(output.strip()) > 0

    @staticmethod
    def get_modified_files(repo_path: str) -> List[str]:
        """获取本地所有未提交的修改文件列表（包括已暂存和未暂存）"""
        # 获取已暂存的文件
        staged = GitOperations._run_command(['git', 'diff', '--cached', '--name-only'], repo_path).split('\n')
        # 获取未暂存的文件
        unstaged = GitOperations._run_command(['git', 'diff', '--name-only'], repo_path).split('\n')
        # 获取未跟踪的文件
        untracked = GitOperations._run_command(['git', 'ls-files', '--others', '--exclude-standard'], repo_path).split('\n')

        # 合并去重，过滤空字符串
        all_files = set(staged + unstaged + untracked)
        return [f.strip() for f in all_files if f.strip()]

    @staticmethod
    def pull_branch(repo_path: str, branch: str, remote: str, remote_executor: Optional[Callable] = None) -> bool:
        """pull更新指定分支到最新"""
        GitOperations._run_command(['git', 'pull', remote, branch], repo_path, remote_executor)
        return True

    @staticmethod
    def stash_changes(repo_path: str, remote_executor: Optional[Callable] = None) -> bool:
        """暂存当前分支的修改"""
        GitOperations._run_command(['git', 'stash', 'push', '-m', 'git_sync_auto_stash'], repo_path, remote_executor)
        return True

    @staticmethod
    def checkout_branch(repo_path: str, branch: str, remote_executor: Optional[Callable] = None) -> bool:
        """切换到指定分支"""
        GitOperations._run_command(['git', 'checkout', branch], repo_path, remote_executor)
        return True

    @staticmethod
    def reset_hard(repo_path: str, remote_executor: Optional[Callable] = None) -> bool:
        """执行git reset --hard HEAD清理未提交修改"""
        GitOperations._run_command(['git', 'reset', '--hard', 'HEAD'], repo_path, remote_executor)
        return True

    @staticmethod
    def is_git_repo(repo_path: str, remote_executor: Optional[Callable] = None) -> bool:
        """检查路径是否是有效的git仓库"""
        try:
            GitOperations._run_command(['git', 'rev-parse', '--is-inside-work-tree'], repo_path, remote_executor)
            return True
        except RuntimeError:
            return False
