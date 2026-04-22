from InquirerPy import inquirer
from typing import List, Dict

class CLI:
    """命令行交互工具类"""

    @staticmethod
    def show_project_selection(projects: List[Dict]) -> List[Dict]:
        """
        显示项目选择菜单，支持多选
        :param projects: 项目列表，每个项目包含name字段
        :return: 用户选中的项目列表
        """
        if not projects:
            return []

        choices = [{"name": p['name'], "value": p} for p in projects]

        selected = inquirer.checkbox(
            message="请选择要同步的项目（可多选，空格选中，回车确认）:",
            choices=choices,
            validate=lambda result: len(result) > 0 or "请至少选择一个项目"
        ).execute()

        return selected

    @staticmethod
    def show_remote_selection(remotes: List[str], machine_name: str) -> str:
        """
        显示remote选择菜单
        :param remotes: remote别名列表
        :param machine_name: 机器名称，用于提示
        :return: 用户选择的remote别名
        """
        if len(remotes) == 1:
            return remotes[0]

        selected = inquirer.select(
            message=f"[{machine_name}] 检测到多个remote，请选择要使用的:",
            choices=remotes
        ).execute()

        return selected

    @staticmethod
    def confirm_base_branch_update() -> bool:
        """
        询问用户是否要同步更新两端基准分支
        :return: True确认，False取消
        """
        return inquirer.confirm(
            message="本地和远程基准分支不同步，是否要将两端同时更新到最新版本？",
            default=True
        ).execute()

    @staticmethod
    def confirm_action(message: str, default: bool = True) -> bool:
        """
        通用确认对话框
        :param message: 提示消息
        :param default: 默认选项
        :return: True确认，False取消
        """
        return inquirer.confirm(
            message=message,
            default=default
        ).execute()

    @staticmethod
    def show_progress(current: int, total: int, filename: str) -> None:
        """
        显示文件传输进度
        :param current: 当前第几个文件
        :param total: 总文件数
        :param filename: 当前传输的文件名
        """
        print(f"[{current}/{total}] 正在传输: {filename}")

    @staticmethod
    def show_sync_summary(results: Dict[str, Dict]) -> None:
        """
        显示同步结果汇总
        :param results: 同步结果字典，key为项目名，value为包含success、failed、total的字典
        """
        print("\n" + "="*50)
        print("同步完成汇总:")
        print("="*50)

        total_success = 0
        total_failed = 0

        for project_name, result in results.items():
            success = result['success']
            failed = result['failed']
            total = result['total']
            total_success += success
            total_failed += failed

            status = "✅ 成功" if failed == 0 else "⚠️  部分失败"
            print(f"\n{status} {project_name}:")
            print(f"  总文件数: {total}")
            print(f"  成功: {success}")
            if failed > 0:
                print(f"  失败: {failed}")

        print("\n" + "="*50)
        print(f"总计: 成功 {total_success} 个文件，失败 {total_failed} 个文件")
        print("="*50)

    @staticmethod
    def print_error(message: str) -> None:
        """打印错误消息"""
        print(f"❌ 错误: {message}")

    @staticmethod
    def print_info(message: str) -> None:
        """打印信息消息"""
        print(f"ℹ️  信息: {message}")

    @staticmethod
    def print_success(message: str) -> None:
        """打印成功消息"""
        print(f"✅ 成功: {message}")
