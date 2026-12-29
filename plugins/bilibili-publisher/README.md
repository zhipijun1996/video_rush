# B 站投稿助手

装在支持插件和终端的 Codex 环境中。手机上直接把任务交给 Codex，可说「查一下我的待发布视频」「把刚确认的成片预约到北京时间今天 18:00，带上活动话题，发布后核对」。有多份成片或多个账号时，请明确哪一份、哪个 UID。只有明确的上传指令才允许提交。

## 安装和更新

在含有 `.agents/plugins/marketplace.json` 的仓库根目录或解压目录运行以下命令。保留这个目录供以后更新。

```sh
codex plugin marketplace add "$PWD"
codex plugin add bilibili-publisher@video-rush
codex plugin list --marketplace video-rush --json
```

也可把第一行换成 `codex plugin marketplace add zhipijun1996/video_rush`。本地来源更新后重跑第二行。新会话可加载已启用的技能。云端宿主、插件目录、账号和本地 CLI 的安装范围可能不同。账号级技能请使用新版 `skills/bilibili-publish/SKILL.md` 替换同名技能的说明。只同步这一份文件也可以运行。更新本机插件不会写入账号。新会话须能读取新版技能，需有 Python 3.10+ 和外网，投稿预检还需要 ffprobe。

自引导模式将两个脚本下载至用户目录 `~/.cache/video-rush/bilibili-publish/<commit>/`，逐个验证固定的 SHA-256，命中缓存直接复用。离线时可设置 `BILI_SCRIPTS` 指向随包的 scripts 绝对目录。换版时用已推送的脚本提交更新 SKILL.md 的 rev 和两个摘要，再运行 `pytest tests/test_bili_plugin.py`。首次登录或投稿缺少 biliup 时自动执行固定版本安装，需 Linux x86_64 或已提供兼容版本。新环境可能需要重新扫码。

## 登录与投稿

运行需要 Python 3.10 以上和 FFmpeg 的 ffprobe。以下示例从仓库根目录执行。

```sh
BILI=plugins/bilibili-publisher/skills/bilibili-publish/scripts/bili.py
python3 "$BILI" setup
python3 "$BILI" login
python3 "$BILI" list --pending
python3 "$BILI" list
python3 "$BILI" show 123456789
```

setup 安装校验过的 biliup 1.3.4 Linux x86_64 发行包中的可执行文件。其他桌面系统请自行提供兼容的 biliup。已有有效登录可直接查稿。扫码登录需要交互式终端，手机上保存本次二维码后由哔哩哔哩 App 扫一扫选相册。勿分享登录文件、二维码或带签名链接。登录、安装的二进制和提交记录在当前用户的 ~/.config/video-rush/bilibili 下，与插件代码分开，插件不会云同步登录。这是本机文件权限保护，设备、环境或登录状态变化时可能要重新扫码。

按技能说明在工作目录创建私有任务单。支持 Video Rush 交付目录，或任意已授权自制单 P / 多 P 文件与封面。明确 UID、分区、是否有 AI 内容、活动信息、公开文案和北京时间。用 plan 生成本地预检与摘要，不上传。用户确认的版本与任务单一致后才执行 submit。摘要用于防误改，不能代替用户授权。

```sh
python3 "$BILI" plan build/job.json
python3 "$BILI" submit build/job.json --approved 已核对的摘要
```

插件通过 biliup 投稿，创作中心接口回查。标题、分 P、简介、时间、分区、话题、AI 标注和可见性分别检查。回查有差异或超时不能直接重试。查当前账号稿件和 attempts 目录，先确定平台究竟有没有收到。同名、同账号本机相同文件组合会拦截，跨环境没有共享记录。B 站可能调整接口、限制投稿或要求额外验证。活动资格、作品授权和最终审核以平台要求为准。插件不自动编辑、撤回、删除、重投旧稿，不代填授权、不自动加入合集。
