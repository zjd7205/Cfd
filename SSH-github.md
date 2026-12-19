# 集群 GitHub SSH 登录、同步与故障记录

2026-12-19 已在集群通过 GitHub SSH 账号认证。以后处理集群 Git 访问时先读本页，优先使用 SSH。首次配置完成后直接从第一节开始。本文公开，仅保留通用命令和脱敏记录。

## 1. 日常登录

在集群登录节点的 Bash 会话中检查代理。如果没有可用代理，下面一行会启动一个。已有代理会继续使用。

~~~bash
ssh-add -l >/dev/null 2>&1; rc=$?; if [ "$rc" = 2 ]; then eval "$(ssh-agent -s)"; fi; ssh-add -l
~~~

若列表已包含专用密钥，可跳过加载。否则执行下行并在本地提示中输入密钥口令。默认示例缓存 8 小时。换节点、换会话或缓存到期后重新检查。

~~~bash
ssh-add -t 8h ~/.ssh/id_ed25519_github
~~~

单独执行认证测试。首次连接先按第二节核对主机指纹。

~~~bash
ssh -T -o ConnectTimeout=15 git@github.com
~~~

出现下列回复且用户名正确即为认证成功。GitHub 不提供交互式 shell，测试成功时也可能返回状态码 1，避免用 && 串接下一步。

~~~text
Hi zjd7205! You've successfully authenticated, but GitHub does not provide shell access.
~~~

## 2. 新环境首次配置

已有可用配置时跳过本节。保留原有 id_rsa、authorized_keys、known_hosts 及集群登录设置。新建专用密钥，设置口令，已有同名文件时停止并检查。

~~~bash
mkdir -p ~/.ssh && chmod 700 ~/.ssh && test ! -e ~/.ssh/id_ed25519_github && test ! -e ~/.ssh/id_ed25519_github.pub && ssh-keygen -t ed25519 -C "cluster-github" -f ~/.ssh/id_ed25519_github
~~~

只把下一行显示的公钥粘贴到 [GitHub SSH keys](https://github.com/settings/ssh/new)，类型选择 Authentication Key。不要发送私钥、口令或访问令牌。

~~~bash
cat ~/.ssh/id_ed25519_github.pub
~~~

检查 ~/.ssh/config 中是否已有匹配条目。将以下配置合并到现有文件，具体主机放在通配规则之前，避免重复追加。

~~~sshconfig
Host github.com
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_ed25519_github
    IdentitiesOnly yes
    ConnectTimeout 15
    ServerAliveInterval 30
    ServerAliveCountMax 6
~~~

~~~bash
chmod 600 ~/.ssh/config ~/.ssh/id_ed25519_github && ssh -G github.com | grep -E '^(hostname|port|user|identityfile) '
~~~

首次连接时按算法核对 [GitHub 官方主机指纹](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints)，一致后再接受。指纹变化时暂停连接并核实原因。返回第一节加载密钥并测试。

## 3. 让已有 Git 仓库走 SSH

以下规则只处理 zjd7205 名下匹配前缀的 Git 地址，在当前集群用户下生效。先查看已有规则，如有自定义映射先核实。普通 curl、浏览器与 GitHub API 的认证不受影响。

~~~bash
git config --global --get-all url."git@github.com:zjd7205/".insteadOf
~~~

未配置时执行一次。

~~~bash
git config --global url."git@github.com:zjd7205/".insteadOf "https://github.com/zjd7205/"
~~~

在实际 Git 工作树内核对有效读写地址及读权限。预期地址以 git@github.com: 开头。请勿将含凭据的地址粘贴到公开记录。

~~~bash
git remote get-url origin && git remote get-url --push origin && git ls-remote origin HEAD
~~~

如需撤销上面这条规则，仅删除对应值。

~~~bash
git config --global --unset-all url."git@github.com:zjd7205/".insteadOf '^https://github[.]com/zjd7205/$'
~~~

## 4. 下载、修改和断线重传

首次克隆公开指南仓库可执行以下命令。已有工作树时直接进入原目录。

~~~bash
git clone git@github.com:zjd7205/Cfd.git
~~~

修改前核对分支、提交和未提交变更。工作区干净且上游正确时才执行快进更新。

~~~bash
git status --short --branch && git log -1 --oneline && git fetch origin
~~~

~~~bash
git pull --ff-only
~~~

本页修改后，只暂存本页并核对差异。确认没有其他已暂存内容后再提交。

~~~bash
git add -- SSH-github.md && git diff --cached --stat && git diff --cached -- SSH-github.md
~~~

~~~bash
git commit -m "Update cluster SSH troubleshooting notes" -- SSH-github.md
~~~

断线后进入实际上传用的 Git 目录。先将下行的占位值改为原目标分支。独立归档目录的本地分支名可能与远端目标不同。

~~~bash
branch='替换为原目标分支'; git rev-parse HEAD && git ls-remote --exit-code origin "refs/heads/$branch"
~~~

两个提交 ID 一致就无需重传。若远端落后且确认本地提交正确，可复用本地提交推送。出现非快进拒绝时先核查历史，禁止强推覆盖。

~~~bash
git push origin "HEAD:refs/heads/$branch" && git ls-remote --exit-code origin "refs/heads/$branch"
~~~

已有独立归档脚本的工程可使用其仅推送模式。先在各上传目录验证 SSH 地址。不要重复提取数据、提交计算或清空工作树。

## 5. 网络与认证排障

TCP 测试只验证端口能建立连接。结合 ssh -T、git ls-remote 及实际推送判断具体故障阶段。

~~~bash
for h in github.com:22 ssh.github.com:443 github.com:443 api.github.com:443; do echo "$h"; timeout 8 bash -c "echo > /dev/tcp/${h%:*}/${h#*:}" && echo CONNECTED || echo FAILED; done
~~~

如果 22 端口不通，可按 [GitHub 官方说明](https://docs.github.com/en/authentication/troubleshooting-ssh/using-ssh-over-the-https-port) 测试 443。确认主机指纹和账号后，再将上面 Host github.com 块中的 HostName 改为 ssh.github.com，并添加 Port 443。

~~~bash
ssh -T -o ConnectTimeout=15 -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_github -p 443 git@ssh.github.com
~~~

| 现象 | 优先检查 |
| --- | --- |
| Permission denied (publickey) | ssh-add -l、实际 IdentityFile、公钥归属和权限 |
| SSH 问候正确，私有仓库拒绝访问 | 仓库地址、账号权限、组织 SSO 和分支保护 |
| 仍询问 HTTPS 用户名或令牌 | 在真实上传工作树检查 origin、pushurl 和 URL 前缀 |
| HTTP 408 或 unexpected disconnect | 对比两端提交 ID。优先切换 SSH 再重传，反复失败再评估分批上传 |
| Connection timed out 或 Empty reply from server | 检查当前节点网络与端口，认证缓存无法修复网络中断 |
| CRLF 将被 LF 替换 | 检查文本换行策略，单独排查传输错误 |

## 6. 维护记录

后续处理集群 GitHub 登录、拉取和上传问题时，在此处追加日期、脱敏报错、定位依据、修复命令、验证结果和未决事项。验证成功后更新日常流程。不要发布私有仓库名、集群账号、内部路径、实际密钥、令牌或未脱敏日志。

| 日期 | 现象与处理 | 验证结果 |
| --- | --- | --- |
| 2026-12-09 | 当时 SSH 克隆失败，使用 HTTPS 与 PAT | 当时 HTTPS 可用 |
| 2026-12-19 | 约 145.53 MiB 归档通过 HTTPS 推送时收到 HTTP 408，重试遇到 443 超时。稍后四个 TCP 测试均连通，改用 SSH 验证 | ssh -T 已识别 zjd7205。后续传输结果见下一行 |
| 2026-12-19 | 在原归档目录通过 SSH 重推已有提交，主归档 145.54 MiB，另一次推送 522.73 KiB，期间拉取 149.60 MiB | 两个分支的远端提交 ID 均与终端输出一致，分窗表和四份错误日志均可回读。CRLF 提示未阻断本次上传 |
