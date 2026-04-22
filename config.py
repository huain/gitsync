import os
import json
from typing import Dict, Optional

class ConfigLoader:
    """配置文件加载和验证类"""

    DEFAULT_CONFIG_PATH = os.path.expanduser('~/.git_sync_config.json')

    @classmethod
    def load(cls, config_path: Optional[str] = None) -> Dict:
        """
        加载配置文件
        :param config_path: 可选，自定义配置文件路径，默认使用~/.git_sync_config.json
        :return: 配置字典
        """
        path = config_path or cls.DEFAULT_CONFIG_PATH

        if not os.path.exists(path):
            raise FileNotFoundError(f"配置文件不存在: {path}")

        try:
            with open(path, 'r', encoding='utf-8') as f:
                config = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"配置文件格式错误: {str(e)}")

        cls.validate(config)
        return config

    @classmethod
    def validate(cls, config: Dict) -> bool:
        """
        验证配置文件格式是否合法
        :param config: 配置字典
        :return: 验证通过返回True，失败抛出ValueError
        """
        # 验证remote_machine字段
        if 'remote_machine' not in config:
            raise ValueError("配置缺少required字段: remote_machine")

        remote_machine = config['remote_machine']
        required_remote_fields = ['ip', 'port', 'username']
        for field in required_remote_fields:
            if field not in remote_machine:
                raise ValueError(f"remote_machine缺少required字段: {field}")

        # 验证端口号范围
        port = remote_machine['port']
        if not isinstance(port, int) or port < 1 or port > 65535:
            raise ValueError(f"端口号无效: {port}，必须是1-65535之间的整数")

        # 验证projects字段
        if 'projects' not in config or not isinstance(config['projects'], list):
            raise ValueError("配置缺少required字段: projects（必须是数组）")

        required_project_fields = ['name', 'local_path', 'remote_path', 'base_branch']
        for i, project in enumerate(config['projects']):
            for field in required_project_fields:
                if field not in project:
                    raise ValueError(f"第{i+1}个项目缺少required字段: {field}")

        return True
