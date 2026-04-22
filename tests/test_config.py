import os
import json
import tempfile
import pytest
from config import ConfigLoader

def test_load_default_config_path():
    """测试加载默认路径的配置文件"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump({
            "remote_machine": {"ip": "1.1.1.1", "port": 22, "username": "test"},
            "projects": [{"name": "test", "local_path": "/tmp", "remote_path": "/tmp", "base_branch": "main"}]
        }, f)
    original_home = os.environ.get('HOME')
    os.environ['HOME'] = os.path.dirname(f.name)
    os.rename(f.name, os.path.join(os.path.dirname(f.name), '.git_sync_config.json'))

    try:
        config = ConfigLoader.load()
        assert config['remote_machine']['ip'] == '1.1.1.1'
        assert len(config['projects']) == 1
    finally:
        os.environ['HOME'] = original_home
        os.remove(os.path.join(os.path.dirname(f.name), '.git_sync_config.json'))

def test_load_custom_config_path():
    """测试加载指定路径的配置文件"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump({
            "remote_machine": {"ip": "2.2.2.2", "port": 2222, "username": "custom"},
            "projects": []
        }, f)

    try:
        config = ConfigLoader.load(f.name)
        assert config['remote_machine']['ip'] == '2.2.2.2'
        assert config['remote_machine']['port'] == 2222
    finally:
        os.remove(f.name)

def test_config_validation_success():
    """测试合法配置验证通过"""
    valid_config = {
        "remote_machine": {
            "ip": "192.168.1.100",
            "port": 22,
            "username": "root"
        },
        "projects": [
            {
                "name": "test",
                "local_path": "/tmp",
                "remote_path": "/tmp",
                "base_branch": "main"
            }
        ]
    }
    assert ConfigLoader.validate(valid_config) is True

def test_config_validation_missing_required_field():
    """测试缺少必填字段验证失败"""
    invalid_config = {
        "remote_machine": {
            "ip": "192.168.1.100",
            "port": 22
            # 缺少username
        },
        "projects": []
    }
    with pytest.raises(ValueError):
        ConfigLoader.validate(invalid_config)

def test_config_validation_invalid_port():
    """测试端口号无效验证失败"""
    invalid_config = {
        "remote_machine": {
            "ip": "192.168.1.100",
            "port": 65536,  # 超出范围
            "username": "root"
        },
        "projects": []
    }
    with pytest.raises(ValueError):
        ConfigLoader.validate(invalid_config)
