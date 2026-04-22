import pytest
from unittest.mock import Mock, patch
from ssh_client import SSHClient
import paramiko

def test_ssh_client_authentication_failed_error():
    """测试认证失败时提供详细错误信息"""
    # 模拟paramiko认证失败
    mock_ssh = Mock()
    mock_ssh.connect.side_effect = paramiko.AuthenticationException("Authentication failed")

    with patch('paramiko.SSHClient', return_value=mock_ssh):
        client = SSHClient(
            ip="192.168.1.100",
            port=22,
            username="root",
            password="wrong_password"
        )

        with pytest.raises(RuntimeError) as exc_info:
            client.connect()

        error_msg = str(exc_info.value)
        # 错误信息应该包含详细的排查提示
        assert "认证失败" in error_msg
        assert "请检查用户名、密码或密钥是否正确" in error_msg

def test_ssh_client_private_key_not_found():
    """测试私钥文件不存在时的友好提示"""
    client = SSHClient(
        ip="192.168.1.100",
        port=22,
        username="root",
        private_key_path="/nonexistent/path/id_rsa"
    )

    # 私钥路径不存在时应该给出明确提示
    with pytest.raises(ValueError) as exc_info:
        client.connect()

    error_msg = str(exc_info.value)
    assert "私钥文件不存在" in error_msg
    assert "/nonexistent/path/id_rsa" in error_msg

def test_ssh_client_no_auth_method_provided():
    """测试没有提供任何认证方式时的提示"""
    # 既没有密码也没有密钥
    client = SSHClient(
        ip="192.168.1.100",
        port=22,
        username="root"
    )

    with pytest.raises(ValueError) as exc_info:
        client.connect()

    error_msg = str(exc_info.value)
    assert "必须提供密码或私钥路径" in error_msg

def test_ssh_client_connection_timeout():
    """测试连接超时的友好提示"""
    mock_ssh = Mock()
    mock_ssh.connect.side_effect = TimeoutError("Connection timed out")

    with patch('paramiko.SSHClient', return_value=mock_ssh):
        client = SSHClient(
            ip="192.168.1.100",
            port=22,
            username="root",
            password="password"
        )

        with pytest.raises(RuntimeError) as exc_info:
            client.connect()

        error_msg = str(exc_info.value)
        assert "连接超时" in error_msg
        assert "请检查IP地址、端口是否正确" in error_msg

def test_ssh_client_connection_refused():
    """测试连接被拒绝的友好提示"""
    mock_ssh = Mock()
    mock_ssh.connect.side_effect = ConnectionRefusedError("Connection refused")

    with patch('paramiko.SSHClient', return_value=mock_ssh):
        client = SSHClient(
            ip="192.168.1.100",
            port=22,
            username="root",
            password="password"
        )

        with pytest.raises(RuntimeError) as exc_info:
            client.connect()

        error_msg = str(exc_info.value)
        assert "连接被拒绝" in error_msg
        assert "请检查SSH服务是否开启、端口是否正确" in error_msg

def test_ssh_client_general_connection_error():
    """测试一般连接错误的处理"""
    mock_ssh = Mock()
    mock_ssh.connect.side_effect = Exception("Some unknown error")

    with patch('paramiko.SSHClient', return_value=mock_ssh):
        client = SSHClient(
            ip="192.168.1.100",
            port=22,
            username="root",
            password="password"
        )

        with pytest.raises(RuntimeError) as exc_info:
            client.connect()

        error_msg = str(exc_info.value)
        assert "SSH连接失败" in error_msg
        assert "原始错误" in error_msg  # 应该显示原始错误信息
