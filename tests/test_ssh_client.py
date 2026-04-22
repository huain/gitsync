import pytest
from unittest.mock import Mock, patch
from ssh_client import SSHClient

def test_ssh_client_init():
    """测试SSH客户端初始化"""
    client = SSHClient(
        ip='192.168.1.100',
        port=22,
        username='root',
        password='test123'
    )
    assert client.ip == '192.168.1.100'
    assert client.port == 22
    assert client.username == 'root'
    assert client.password == 'test123'

@patch('paramiko.SSHClient')
def test_ssh_connect_password(mock_ssh_class):
    """测试使用密码连接SSH"""
    mock_ssh = Mock()
    mock_ssh_class.return_value = mock_ssh

    client = SSHClient('1.1.1.1', 22, 'user', 'pass')
    client.connect()

    mock_ssh.set_missing_host_key_policy.assert_called_once()
    mock_ssh.connect.assert_called_once_with(
        hostname='1.1.1.1',
        port=22,
        username='user',
        password='pass',
        timeout=10
    )

@patch('paramiko.RSAKey.from_private_key_file')
@patch('paramiko.SSHClient')
def test_ssh_connect_private_key(mock_ssh_class, mock_key_load):
    """测试使用私钥连接SSH"""
    mock_ssh = Mock()
    mock_ssh_class.return_value = mock_ssh
    mock_key = Mock()
    mock_key_load.return_value = mock_key

    client = SSHClient('1.1.1.1', 22, 'user', private_key_path='/path/to/key')
    client.connect()

    mock_key_load.assert_called_once_with('/path/to/key')
    mock_ssh.connect.assert_called_once_with(
        hostname='1.1.1.1',
        port=22,
        username='user',
        pkey=mock_key,
        timeout=10
    )

@patch('paramiko.SSHClient')
def test_execute_command(mock_ssh_class):
    """测试执行远程命令"""
    mock_ssh = Mock()
    mock_ssh_class.return_value = mock_ssh

    # 模拟命令执行返回
    mock_stdin = Mock()
    mock_stdout = Mock()
    mock_stderr = Mock()
    mock_stdout.read.return_value = b'command output\n'
    mock_stderr.read.return_value = b''
    mock_stdout.channel.recv_exit_status.return_value = 0
    mock_ssh.exec_command.return_value = (mock_stdin, mock_stdout, mock_stderr)

    client = SSHClient('1.1.1.1', 22, 'user', 'pass')
    client.connect()
    stdout, stderr, return_code = client.execute_command('echo "test"', '/work/dir')

    mock_ssh.exec_command.assert_called_once_with('cd /work/dir && echo "test"')
    assert stdout == 'command output'
    assert stderr == ''
    assert return_code == 0

@patch('paramiko.SFTPClient.from_transport')
@patch('paramiko.SSHClient')
def test_transfer_file(mock_ssh_class, mock_sftp_class):
    """测试传输单个文件"""
    mock_ssh = Mock()
    mock_ssh_class.return_value = mock_ssh
    mock_sftp = Mock()
    mock_sftp_class.return_value = mock_sftp

    client = SSHClient('1.1.1.1', 22, 'user', 'pass')
    client.connect()

    # 模拟os.path.exists
    with patch('os.path.exists', return_value=True):
        with patch('os.makedirs'):
            client.transfer_file('/local/path/file.txt', '/remote/path/file.txt')

    mock_sftp.put.assert_called_once_with('/local/path/file.txt', '/remote/path/file.txt')

@patch('paramiko.SSHClient')
def test_close_connection(mock_ssh_class):
    """测试关闭SSH连接"""
    mock_ssh = Mock()
    mock_ssh_class.return_value = mock_ssh

    client = SSHClient('1.1.1.1', 22, 'user', 'pass')
    client.connect()
    client.close()

    mock_ssh.close.assert_called_once()
