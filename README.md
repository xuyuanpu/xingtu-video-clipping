# 星图口播视频剪辑 · Codex Skill

把整份仓库安装到技能目录。换机无需拷贝星图内容助手工程。口播素材、讲者授权和本期选题由制作人提供。脚本负责转写、剪切、调速、画面、声音、字幕和技术检查，选段、逐字校正、分镜及人工听校仍需要判断。

## 在新电脑安装

可以直接把下面这段话发给新电脑上的 Codex。

> 请从 https://github.com/xuyuanpu/xingtu-video-clipping 安装完整的 xingtu-video-clipping Skill。保留已有同名目录的本地改动。读 README.md，检查系统依赖，执行 scripts/setup.py 完整安装并运行 --check。缺少系统工具时说明缺项。确认四组模型、字体和行为测试通过，再告诉我如何在新会话调用。不要上传我的素材。

**无需登录 GitHub。** 可以用 Git 通过 HTTPS 克隆，或在仓库页面选择 Code → Download ZIP，解压后将仓库根目录改名为 xingtu-video-clipping 并放入技能目录。运行需要 Node.js 20+ 与 npm、带 ffprobe、libx264、AAC 和 qtrle 的 FFmpeg，以及 Python 3.11 或 3.12。已有 Python 3.9+ 和 uv 时，安装脚本能用 uv 单独创建 Python 3.11 环境。macOS 可用 Homebrew 安装缺少的工具，如 `brew install python@3.11 node ffmpeg`。

macOS / Linux 终端可直接执行以下命令。使用其他技能根目录时相应调整 `SK`。如果当前电脑已安装，请先用 `git status --short` 确认改动，干净的 Git 副本可在目录内用 `git pull --ff-only` 更新后再次运行安装脚本。

```sh
SK="${CODEX_HOME:-$HOME/.codex}/skills/xingtu-video-clipping"
mkdir -p "$(dirname "$SK")"
git clone https://github.com/xuyuanpu/xingtu-video-clipping.git "$SK" &&
  cd "$SK" && python3.11 -B scripts/setup.py
```

- 使用 ZIP 时，进入解压后的技能目录执行 `python3.11 -B scripts/setup.py`。Python 3.12 用户把命令中的 `python3.11` 换成 `python3.12`。已有 uv 时可用 `uv run --no-project --python 3.11 scripts/setup.py`。
- Windows 可先用 WSL 的 Linux 环境并在同一环境里运行 Codex 和工具。原生 Windows 可尝试 PowerShell 在仓库中运行 `py -3.11 -X utf8 scripts/setup.py`，后续 Python 用 `.venv\Scripts\python.exe -X utf8`。只在 Apple Silicon Mac 做过端到端验证，其他平台需现场检查。
- 完整安装只在技能目录创建专用 `.venv`、安装锁定的 npm 模块、校验或下载四组权重，然后检查环境。模型合计约 2.7 GB，另需依赖和视频工作空间。首次需要访问 PyPI、npm、Hugging Face 和 ModelScope。没有上传媒体的步骤。星空舞台另在当期工作区安装 Remotion 和浏览器，详见[制作步骤](references/portable.md)。
- `python3 -B scripts/setup.py --check` 只检查。加 `--core` 仅检查基础绘图、字幕和媒体工具。单独执行 `python3.11 -B scripts/setup.py --core` 可暂不装语音识别，不能当作完整安装。安装中断可重跑。不要复制别台机器的 .venv 或 node_modules。
- 安装后重新打开 Codex 会话。可说「用 $xingtu-video-clipping 把这个竖屏口播剪成纯字幕短视频，保留原声，先给我看选段和剪点」。只要求诊断时不会自动下载或制作。

## 功能入口

| 场景 | 入口 |
|---|---|
| 选段、原片识别、冻结、变速、剪后双识别 | [剪辑规则](references/editing.md) 和 [实际命令](references/portable.md) |
| 真人口播、独立字幕、三种封面 | [口播字幕](paradigms/subtitle-talk.md) |
| 月运、许愿、情景演示、配乐及封面 | [星象秘境](references/kit.md) |
| 多星座进度、讲者圆窗、章末星笺 | [星空舞台](paradigms/astro-stage.md) 和 [可编辑工程](templates/astro-stage/src/Main.tsx) |
| 人工与机器验收 | [验收表](references/quality.md) |

## 换机差异和恢复

- ASR 默认 CPU。本机支持时可显式设置 `XT_ASR_DEVICE=mps` 或 `cuda` 给 Paraformer。Whisper 保持 CPU int8。模型在本机逐文件核验，识别时只读本地目录。缓存优先复用兼容的 Hugging Face / ModelScope 历史目录，新下载默认在 `~/.cache/xingtu-video-clipping/models`。
- 网络受限时，可在已装好的电脑用 `"$SK/.venv/bin/python" -B "$SK/scripts/models_local.py"` 查看四个目录。按 [模型清单](scripts/models.json) 将文件实际内容复制到新机的同一缓存根目录下，各子目录名取模型 ID 并把斜杠换成两个减号，如 `Systran--faster-whisper-small`。不能只复制符号链接。自选缓存根目录用 `XT_MODEL_DIR`，此时只读取该根目录。完成后重新运行安装。哈希不符时请核查版本，保留校验。
- 绘图优先使用已有的阿里巴巴普惠体，缺失时自动使用 npm 安装的 Noto Sans SC、Noto Serif SC。可用 `XT_FONT_DIR` 指定含 Alibaba-PuHuiTi-Heavy.ttf、Alibaba-PuHuiTi-Bold.ttf、Alibaba-PuHuiTi-Medium.ttf 和可选 Song.ttf 的目录。纯字幕可另设 `XT_SUBTITLE_FONT` 和 `XT_SUBTITLE_INDEX`。换字体后需复核行宽、遮挡和字形。旧环境设置过 `CANVAS_LIB` 时先取消失效的覆盖。
- 技能内有基准插图和讲者介绍图。未包含真人原片、历史项目文稿、商业字体文件、旧配乐、客户名单、账号凭证或模型权重。本期工作区留在素材项目中。仅在获准场景使用讲者身份和素材。历史主题、日期和宣传语不自动沿用。
