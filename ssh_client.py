import os
import paramiko
from typing import Optional, Tuple

class SSHClient:
    """SSH客户端封装，支持命令执行和文件传输"""

    def __init__(self, ip: str, port: int, username: str,
                 password: Optional[str] = None, private_key_path: Optional[str] = None):
        """
        初始化SSH客户端
        :param ip: 远程机器IP
        :param port: SSH端口
        :param username: 用户名
        :param password: 密码（可选，与私钥二选一）
        :param private_key_path: 私钥文件路径（可选，优先使用）
        """
        self.ip = ip
        self.port = port
        self.username = username
        self.password = password
        self.private_key_path = os.path.expanduser(private_key_path) if private_key_path else None
        self.client = None
        self.sftp = None

    def connect(self) -> None:
        """建立SSH连接"""
        if self.client is not None:
            return

        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        connect_kwargs = {
            'hostname': self.ip,
            'port': self.port,
            'username': self.username,
            'timeout': 10,
            'look_for_keys': False,  # 禁用自动查找私钥文件
            'allow_agent': False     # 禁用SSH agent认证
        }

        # 认证逻辑：优先使用用户明确提供的认证方式
        if self.private_key_path:
            # 用户提供了私钥路径，使用私钥认证
            if os.path.exists(self.private_key_path):
                try:
                    private_key = paramiko.RSAKey.from_private_key_file(self.private_key_path)
                    connect_kwargs['pkey'] = private_key
                except Exception as e:
                    raise ValueError(f"私钥文件读取失败: {self.private_key_path}, 错误: {str(e)}") from e
            else:
                raise ValueError(f"私钥文件不存在: {self.private_key_path}, 请检查路径是否正确")
        elif self.password:
            # 用户提供了密码，使用密码认证
            connect_kwargs['password'] = self.password
        else:
            # 没有提供任何认证方式
            raise ValueError("必须提供密码或私钥路径用于SSH认证")

        try:
            self.client.connect(**connect_kwargs)
        except paramiko.AuthenticationException as e:
            self.client = None
            raise RuntimeError(
                f"SSH连接失败: 认证失败\n"
                f"请检查以下内容:\n"
                f"1. 用户名是否正确: {self.username}\n"
                f"2. 密码是否正确\n"
                f"3. 私钥文件是否正确且权限合适（600）\n"
                f"4. 远程服务器是否允许该用户登录\n"
                f"原始错误: {str(e)}"
            ) from e
        except TimeoutError as e:
            self.client = None
            raise RuntimeError(
                f"SSH连接失败: 连接超时\n"
                f"请检查以下内容:\n"
                f"1. IP地址是否正确: {self.ip}\n"
                f"2. 端口是否正确: {self.port}\n"
                f"3. 网络是否能连通远程机器\n"
                f"4. 远程服务器防火墙是否允许SSH连接\n"
                f"原始错误: {str(e)}"
            ) from e
        except ConnectionRefusedError as e:
            self.client = None
            raise RuntimeError(
                f"SSH连接失败: 连接被拒绝\n"
                f"请检查以下内容:\n"
                f"1. 远程服务器是否开启SSH服务\n"
                f"2. 端口是否正确: {self.port}\n"
                f"3. IP地址是否正确: {self.ip}\n"
                f"原始错误: {str(e)}"
            ) from e
        except Exception as e:
            self.client = None
            raise RuntimeError(
                f"SSH连接失败: {str(e)}\n"
                f"请检查网络连接、IP、端口、认证信息是否正确"
            ) from e

    def execute_command(self, command: str, work_dir: Optional[str] = None) -> Tuple[str, str, int]:
        """
        在远程机器执行命令
        :param command: 要执行的命令
        :param work_dir: 工作目录（可选）
        :return: (stdout, stderr, return_code)
        """
        if self.client is None:
            raise RuntimeError("SSH连接未建立，请先调用connect()")

        # 如果指定了工作目录，先cd到目录再执行命令
        if work_dir:
            full_command = f"cd {work_dir} && {command}"
        else:
            full_command = command

        stdin, stdout, stderr = self.client.exec_command(full_command)
        stdout_str = stdout.read().decode('utf-8', errors='replace').strip()
        stderr_str = stderr.read().decode('utf-8', errors='replace').strip()
        return_code = stdout.channel.recv_exit_status()

        return stdout_str, stderr_str, return_code

    def _get_sftp_client(self) -> paramiko.SFTPClient:
        """获取SFTP客户端，懒加载"""
        if self.sftp is None:
            if self.client is None:
                raise RuntimeError("SSH连接未建立，请先调用connect()")
            self.sftp = paramiko.SFTPClient.from_transport(self.client.get_transport())
        return self.sftp

    def transfer_file(self, local_path: str, remote_path: str) -> None:
        """
        传输单个文件到远程机器
        :param local_path: 本地文件路径
        :param remote_path: 远程文件路径
        """
        sftp = self._get_sftp_client()

        # 确保远程目录存在
        remote_dir = os.path.dirname(remote_path)
        if remote_dir:
            try:
                sftp.stat(remote_dir)
            except FileNotFoundError:
                # 递归创建目录
                self.execute_command(f"mkdir -p {remote_dir}")

        sftp.put(local_path, remote_path)

    def transfer_files(self, file_list: list, local_base_path: str, remote_base_path: str) -> Tuple[int, int]:
        """
        批量传输文件
        :param file_list: 相对路径的文件列表
        :param local_base_path: 本地项目根路径
        :param remote_base_path: 远程项目根路径
        :return: (成功数量, 失败数量)
        """
        success = 0
        failed = 0

        for file_path in file_list:
            local_full_path = os.path.join(local_base_path, file_path)
            remote_full_path = os.path.join(remote_base_path, file_path).replace('\\', '/')

            try:
                self.transfer_file(local_full_path, remote_full_path)
                success += 1
            except Exception as e:
                print(f"文件传输失败: {file_path} - {str(e)}")
                failed += 1

        return success, failed

    def close(self) -> None:
        """关闭SSH连接"""
        if self.sftp:
            self.sftp.close()
            self.sftp = None
        if self.client:
            self.client.close()
            self.client = None

    def __enter__(self):
        """支持with语句"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """with语句退出时自动关闭连接"""
        self.close()
