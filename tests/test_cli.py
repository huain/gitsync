import pytest
from unittest.mock import patch, Mock
from cli import CLI

def test_show_project_selection():
    """测试项目选择菜单"""
    projects = [
        {"name": "项目1", "local_path": "/path1"},
        {"name": "项目2", "local_path": "/path2"},
        {"name": "项目3", "local_path": "/path3"}
    ]

    with patch('inquirer.prompt') as mock_prompt:
        mock_prompt.return_value = {'projects': ['项目1', '项目3']}
        selected = CLI.show_project_selection(projects)

        assert len(selected) == 2
        assert selected[0]['name'] == '项目1'
        assert selected[1]['name'] == '项目3'

def test_show_remote_selection():
    """测试remote选择菜单"""
    remotes = ['origin', 'upstream', 'fork']

    with patch('inquirer.prompt') as mock_prompt:
        mock_prompt.return_value = {'remote': 'upstream'}
        selected = CLI.show_remote_selection(remotes, '本地机器A')

        assert selected == 'upstream'
        mock_prompt.assert_called_once()

def test_confirm_base_branch_update():
    """测试基准分支更新确认"""
    with patch('inquirer.prompt') as mock_prompt:
        # 用户确认更新
        mock_prompt.return_value = {'confirm': True}
        assert CLI.confirm_base_branch_update() is True

        # 用户取消更新
        mock_prompt.return_value = {'confirm': False}
        assert CLI.confirm_base_branch_update() is False

def test_confirm_action():
    """测试通用确认对话框"""
    with patch('inquirer.prompt') as mock_prompt:
        mock_prompt.return_value = {'confirm': True}
        assert CLI.confirm_action("是否继续？") is True

def test_show_progress(capsys):
    """测试进度显示"""
    CLI.show_progress(3, 10, "test_file.py")
    captured = capsys.readouterr()
    assert "[3/10]" in captured.out
    assert "test_file.py" in captured.out

def test_show_sync_summary(capsys):
    """测试同步汇总显示"""
    results = {
        "项目1": {"success": 5, "failed": 0, "total": 5},
        "项目2": {"success": 2, "failed": 1, "total": 3}
    }

    CLI.show_sync_summary(results)
    captured = capsys.readouterr()

    assert "项目1" in captured.out
    assert "成功: 5/5" in captured.out
    assert "项目2" in captured.out
    assert "成功: 2/3" in captured.out
    assert "失败: 1" in captured.out
