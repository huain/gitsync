# Git 跨机器同步工具

一个Python3开发的命令行工具，用于将本地机器上git项目的未提交代码改动同步到远程SSH机器上的对应项目目录。

## 功能特性
- ✅ 支持多项目配置，JSON格式配置文件
- ✅ 支持密码和SSH密钥两种认证方式
- ✅ 同步前自动检查两端基准分支是否同步，可选择自动更新
- ✅ 分别获取本地和远程的git remote别名，多remote时支持选择
- ✅ 远程不在基准分支时自动暂存修改并切换到基准分支
- ✅ 自动清理远程基准分支的未提交修改
- ✅ 增量同步修改文件，自动创建不存在的目录
- ✅ 友好的命令行交互界面，支持多选项目
- ✅ 实时显示传输进度和最终汇总报告

## 安装依赖
```bash
pip install -r requirements.txt
```

## 配置文件
首次使用前需要创建配置文件，默认路径为 `~/.git_sync_config.json`，也可以通过`--config`参数指定。

参考配置：
```json
{
  "remote_machine": {
    "ip": "192.168.1.100",
    "port": 22,
    "username": "root",
    "password": "your_password",
    "private_key_path": "~/.ssh/id_rsa"
  },
  "projects": [
    {
      "name": "我的项目",
      "local_path": "/home/user/workspace/my-project",
      "remote_path": "/home/remote/workspace/my-project",
      "base_branch": "main"
    }
  ]
}
```

**配置说明：**
- `remote_machine`: 远程机器配置
  - `ip`: 远程机器IP地址
  - `port`: SSH端口，默认22
  - `username`: SSH用户名
  - `password`: SSH密码（可选，和私钥二选一）
  - `private_key_path`: SSH私钥路径（可选，优先使用）
- `projects`: 项目列表，可以配置多个
  - `name`: 项目名称，用于显示
  - `local_path`: 本地项目的绝对路径
  - `remote_path`: 远程机器上项目的绝对路径
  - `base_branch`: 项目的基准分支，如main、master、develop等

## 使用方法

### 基本用法（使用默认配置文件）
```bash
python git_sync.py
```
会显示项目列表，选择要同步的项目即可。

### 指定自定义配置文件
```bash
python git_sync.py --config /path/to/your/config.json
```

### 直接指定要同步的项目（跳过选择菜单）
```bash
python git_sync.py --project "项目1" --project "项目2"
```

### 查看帮助
```bash
python git_sync.py --help
```

## 工作流程
1. 加载并验证配置文件
2. 显示项目列表供用户选择（支持多选）
3. 建立与远程机器的SSH连接
4. 对每个选中的项目：
   - 检查本地git仓库，选择remote别名
   - 检查远程git仓库，选择remote别名
   - 比较两端基准分支的commit，不一致时询问是否更新
   - 远程不在基准分支时，暂存修改并切换到基准分支
   - 清理远程基准分支的未提交修改
   - 增量同步本地修改的文件到远程
5. 显示同步结果汇总

## 注意事项
- ⚠️  同步会自动执行`git reset --hard HEAD`清理远程基准分支的未提交修改，请确保远程没有需要保留的未提交改动
- ⚠️  远程非基准分支的修改会被自动暂存，不会丢失，可以通过`git stash list`查看
- ⚠️  建议先在测试项目上试用，确认符合预期后再用于重要项目
- ✅ 只会同步git跟踪的文件，忽略.gitignore中配置的文件

## 常见问题
### Q: 连接远程机器失败怎么办？
A: 请检查：
1. 远程机器IP、端口是否正确
2. 用户名、密码或私钥是否正确
3. 远程机器是否开启SSH服务
4. 本地网络是否能访问远程机器

### Q: 提示本地路径不是有效的git仓库？
A: 请检查配置文件中的`local_path`是否是正确的git项目根目录（包含.git文件夹）。

### Q: 提示远程路径不是有效的git仓库？
A: 请检查配置文件中的`remote_path`是否是远程机器上正确的git项目根目录。

## 开发
### 运行测试
```bash
pytest tests/ -v
```

## License
MIT
