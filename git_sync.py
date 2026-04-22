#!/usr/bin/env python3
# git_sync.py
import argparse
import sys
from typing import List, Dict
from config import ConfigLoader
from git_operations import GitOperations
from ssh_client import SSHClient
from cli import CLI

def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='Git跨机器同步工具')
    parser.add_argument('--config', '-c', help='指定配置文件路径，默认使用~/.git_sync_config.json')
    parser.add_argument('--project', '-p', action='append', help='指定要同步的项目名称，可多次使用，跳过选择菜单')
    return parser.parse_args()

def get_selected_projects(config: Dict, project_names: List[str] = None) -> List[Dict]:
    """获取用户选中的项目"""
    all_projects = config['projects']

    if not all_projects:
        CLI.print_error("配置文件中没有项目，请先添加项目配置")
        sys.exit(1)

    if project_names:
        # 命令行指定了项目名称，直接匹配
        selected = []
        for name in project_names:
            project = next((p for p in all_projects if p['name'] == name), None)
            if not project:
                CLI.print_error(f"找不到项目: {name}")
                sys.exit(1)
            selected.append(project)
        return selected
    else:
        # 显示菜单让用户选择
        return CLI.show_project_selection(all_projects)

def process_project(project: Dict, ssh_client: SSHClient) -> Dict:
    """处理单个项目的同步流程"""
    project_name = project['name']
    local_path = project['local_path']
    remote_path = project['remote_path']
    base_branch = project['base_branch']

    CLI.print_info(f"\n开始处理项目: {project_name}")

    # 1. 本地git检查
    CLI.print_info("正在检查本地git仓库...")
    if not GitOperations.is_git_repo(local_path):
        CLI.print_error(f"本地路径不是有效的git仓库: {local_path}")
        return {"success": 0, "failed": 0, "total": 0}

    # 获取本地remote
    local_remotes = GitOperations.get_git_remotes(local_path)
    if not local_remotes:
        CLI.print_error("本地仓库没有配置remote")
        return {"success": 0, "failed": 0, "total": 0}
    local_remote = CLI.show_remote_selection(local_remotes, "本地机器A")

    # 获取本地基准分支commit
    local_commit = GitOperations.get_commit_hash(local_path, base_branch)
    CLI.print_info(f"本地基准分支 {base_branch} commit: {local_commit[:8]}")

    # 获取本地修改文件
    modified_files = GitOperations.get_modified_files(local_path)
    if not modified_files:
        CLI.print_info("本地没有未提交的修改，跳过同步")
        return {"success": 0, "failed": 0, "total": 0}
    CLI.print_info(f"检测到 {len(modified_files)} 个修改文件需要同步")

    # 2. 远程git检查
    CLI.print_info("正在检查远程git仓库...")
    # 构造远程执行回调
    def remote_executor(command: str, work_dir: str):
        return ssh_client.execute_command(command, work_dir)

    if not GitOperations.is_git_repo(remote_path, remote_executor):
        CLI.print_error(f"远程路径不是有效的git仓库: {remote_path}")
        return {"success": 0, "failed": 0, "total": 0}

    # 获取远程remote
    remote_remotes = GitOperations.get_git_remotes(remote_path, remote_executor)
    if not remote_remotes:
        CLI.print_error("远程仓库没有配置remote")
        return {"success": 0, "failed": 0, "total": 0}
    remote_remote = CLI.show_remote_selection(remote_remotes, "远程机器B")

    # 获取远程基准分支commit
    remote_commit = GitOperations.get_commit_hash(remote_path, base_branch, remote_executor)
    CLI.print_info(f"远程基准分支 {base_branch} commit: {remote_commit[:8]}")

    # 3. 基准分支同步检查
    if local_commit != remote_commit:
        CLI.print_info("本地和远程基准分支commit不一致")
        if CLI.confirm_base_branch_update():
            CLI.print_info("正在更新本地基准分支...")
            GitOperations.pull_branch(local_path, base_branch, local_remote)
            CLI.print_info("正在更新远程基准分支...")
            GitOperations.pull_branch(remote_path, base_branch, remote_remote, remote_executor)
            # 重新获取commit hash
            local_commit = GitOperations.get_commit_hash(local_path, base_branch)
            remote_commit = GitOperations.get_commit_hash(remote_path, base_branch, remote_executor)
            CLI.print_info(f"同步完成，两端commit均为: {local_commit[:8]}")
        else:
            CLI.print_info("用户取消了基准分支更新，继续同步")

    # 4. 远程分支处理
    remote_current_branch = GitOperations.get_current_branch(remote_path, remote_executor)
    if remote_current_branch != base_branch:
        CLI.print_info(f"远程当前在分支 {remote_current_branch}，需要切换到基准分支 {base_branch}")
        if GitOperations.has_uncommitted_changes(remote_path, remote_executor):
            CLI.print_info("远程有未提交的修改，正在自动暂存...")
            GitOperations.stash_changes(remote_path, remote_executor)
        CLI.print_info(f"正在切换到基准分支 {base_branch}...")
        GitOperations.checkout_branch(remote_path, base_branch, remote_executor)

    # 5. 远程基准分支清理
    if GitOperations.has_uncommitted_changes(remote_path, remote_executor):
        CLI.print_info("远程基准分支有未提交的修改，正在执行reset --hard清理...")
        GitOperations.reset_hard(remote_path, remote_executor)

    # 6. 同步文件
    CLI.print_info(f"开始同步 {len(modified_files)} 个文件...")
    success_count = 0
    failed_count = 0

    for i, file_path in enumerate(modified_files, 1):
        CLI.show_progress(i, len(modified_files), file_path)
        try:
            local_full_path = f"{local_path}/{file_path}"
            remote_full_path = f"{remote_path}/{file_path}"
            ssh_client.transfer_file(local_full_path, remote_full_path)
            success_count += 1
        except Exception as e:
            CLI.print_error(f"传输失败 {file_path}: {str(e)}")
            failed_count += 1

    CLI.print_success(f"项目 {project_name} 同步完成: 成功 {success_count} 个，失败 {failed_count} 个")
    return {
        "success": success_count,
        "failed": failed_count,
        "total": len(modified_files)
    }

def main():
    args = parse_args()

    try:
        # 加载配置
        CLI.print_info("正在加载配置文件...")
        config = ConfigLoader.load(args.config)
        CLI.print_success("配置加载成功")

        # 获取要同步的项目
        selected_projects = get_selected_projects(config, args.project)
        if not selected_projects:
            CLI.print_error("没有选中任何项目")
            sys.exit(0)

        CLI.print_info(f"选中 {len(selected_projects)} 个项目进行同步")

        # 建立SSH连接
        remote_config = config['remote_machine']
        CLI.print_info(f"正在连接远程机器 {remote_config['ip']}:{remote_config['port']}...")

        with SSHClient(
            ip=remote_config['ip'],
            port=remote_config['port'],
            username=remote_config['username'],
            password=remote_config.get('password'),
            private_key_path=remote_config.get('private_key_path')
        ) as ssh_client:
            CLI.print_success("SSH连接成功")

            # 处理每个项目
            results = {}
            for project in selected_projects:
                results[project['name']] = process_project(project, ssh_client)

            # 显示汇总
            CLI.show_sync_summary(results)

    except Exception as e:
        CLI.print_error(str(e))
        sys.exit(1)

if __name__ == "__main__":
    main()
