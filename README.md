# Video Studio Skill


把一段口播稿变成一份能动手制作的短视频方案。适合做技术科普、产品演示和实测对比，也可以搭配自己的虚拟主持人。

当前版本提供 [Skill 指令](SKILL.md)、[分镜接口](docs/storyboard.md)、[Qwen3-TTS 配音脚本](scripts/tts.py) 和两套竖屏渲染模板。画幅为 1080 × 1920，24 fps。文字模型只写分镜，渲染器负责布局、字体和动效。

## 第一次用，直接告诉 Agent

> 用 video-studio-skill 讲讲为什么千兆宽带下载只有一百多兆。先让我看风格和角色，逐步和我一起做。

也可以直接说“我给主题，你全做”“我已经有稿子，别改台词”或“沿用上次设置”。输入 `python scripts/guide.py menu` 即可查看可用角色和模式。安装轻量依赖后加 `--gallery output/options.png` 可生成带角色的选择页。详见[共创向导](docs/guide.md)。

## 先运行自带示例

在本目录运行。预览和无声视频不需要显卡、角色包或 API Key。视频需 FFmpeg 在 PATH 中。字体默认查找微软雅黑、苹方或 Noto CJK，也可将环境变量 STUDIO_FONT 设为有权使用的本地中文字体文件路径。

```shell
python -m pip install "Pillow>=10" "numpy>=1.26" "soundfile>=0.12"
python scripts/studio.py check examples/bandwidth.json
python scripts/studio.py preview examples/bandwidth.json -o output/look.png
python scripts/studio.py render examples/bandwidth.json --theme paper -o output/paper.mp4
python scripts/studio.py render examples/bandwidth.json --theme macos -o output/mac.mp4
```

macOS 模板会按镜头类型高亮 Dock 的应用。纸质实验台使用方格纸、纸片、胶带和手绘标记。两套模板共用封面、对照、聚合、步骤、图表、本地图片、终端及对话示意八种组件。终端示意不执行里面的命令。预览为每镜 80% 时的静帧，短动作请在视频里核对。输出已存在时请使用新文件名。

需要有声成片时，先按下面的配音说明安装依赖和准备参考音色。角色包可选。

```shell
python scripts/studio.py script examples/bandwidth.json -o output/lines.txt
python scripts/tts.py -f output/lines.txt -o output/voice.wav --timings
python scripts/studio.py render examples/bandwidth.json --audio output/voice.wav --character deepseek -o output/host.mp4
```

没有角色包时去掉 `--character whale`。音频旁边的 voice.timing.json 记录每镜原文和结束采样点，换风格无须重配音。改过台词则要重新生成音频与时间表。字幕按整镜显示，建议每镜一句。

### 使用 DeepSeek Harness

将包含 SKILL.md 的目录放到项目根目录的 `.dsh/skills/video-studio-skill/`。在 DSH 中选用已配置的官方 DeepSeek API。建议先用示例验证安装，再尝试自己的题材。

> 使用 video-studio-skill，读 docs/storyboard.md。按 examples/bandwidth.json 的格式讲清楚一个知识点。先保存 plan.json，执行 check，出错只修错误字段。使用 macos 和 paper 各出一份预览，再让我选。

其他模型也可只返回分镜 JSON，在本地执行同样的校验和渲染命令。对同一个任务重复测试时，保留原始输出，分别记录首轮通过率、修复次数、原稿是否变化及成片画面是否正确。

## 快速开始

### 使用 Codex

下载仓库并解压，或直接使用本地项目目录。把含有 `SKILL.md` 的这一层目录命名为 `video-studio-skill`，复制到以下位置之一。只需选一处。

| 使用范围 | 放置位置 |
| --- | --- |
| 仅当前项目 | `<项目根目录>/.agents/skills/video-studio-skill/` |
| 当前用户的所有项目 | `~/.agents/skills/video-studio-skill/` |

确认目录中能直接找到 `video-studio-skill/SKILL.md`。在 Codex 中打开视频工作目录，重新开始会话，输入下面这段话。

> 用 $video-studio-skill 做一条 45 秒的竖屏科普。主题是为什么显卡算力很高，跑大模型却不一定快。观众是第一次装机的人。用 macOS 桌面风格，先给我两个不同的开场，等我选完再写正文。

### 使用其他 AI 工具

让工具读取 [SKILL.md](SKILL.md)，或把文件内容粘贴到对话里，再给出你的主题、原稿或素材。没有文件写入能力的工具可以直接在对话里输出方案。

## 已经有口播稿，怎么用？

把原稿和素材放在自己的视频工作目录中。下面三种需求可以独立使用。

**保留原话，只做画面**

> 用 $video-studio-skill 读取我的口播稿。原文一个字都别改。用纸质实验台做分镜，告诉我每个关键句说到哪个词时，画面里的哪个物件要动。

**把实测数据讲清楚**

> 用 $video-studio-skill 读取我的测试表和录屏。先让观众看到结果，再解释测试条件。用 macOS 桌面展示录屏，图表跟着口播依次突出数据点。没有测过的数据留空。

**换成自己的 VTuber**

> 用 $video-studio-skill 看一下我提供的角色素材。开场用主持人，演示时让出画面。只有一张立绘就用静态版，先列出还缺哪些表情。

## 一条命令生成配音

所有角色共用一份参考音频。换角色只换形象。脚本一次读入模型和音色，按顺序将口播写成一个 WAV，完成后退出，不需要常驻服务。

**首次安装**　在仓库根目录打开终端。建议使用 Python 3.12。需要 NVIDIA 显卡加速时，先按 [PyTorch 安装页](https://pytorch.org/get-started/locally/) 在下方新环境中装好对应的 torch 和 torchaudio，再安装其余依赖。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**准备音色**　本地已配置大肥鱼的版本可以直接使用。公开仓库不附带参考录音。首次使用请把有权使用的清晰单人干声放到 `voices/whale.wav`，也可在命令末尾加 `--ref "自己的声音.wav"`。实际音色取决于这份录音，缺失时会提示补齐。

**Windows 配音**　下面两种写法任选一种。稿件请用 UTF-8 纯文本，只放要念的句子。空行分段，长段落会优先在句末拆分。同名输出会被替换。

```powershell
.\tts.cmd "大家好，今天咱们来做个小实验。" -o output/开场.wav
.\tts.cmd -f 口播.txt -o output/配音.wav
```

**macOS / Linux**　创建环境后依次执行以下命令。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/tts.py -f 口播.txt -o output/配音.wav
```

首次运行会下载 [Qwen3-TTS 0.6B Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base)。已有模型可加 `--model "本地模型目录"`。脚本优先使用 CUDA，无 CUDA 时使用 CPU，速度较慢。更多安装方式见 [Qwen3-TTS 官方说明](https://github.com/QwenLM/Qwen3-TTS#quickstart)。

## 用大肥鱼讲解

默认主持人是大肥鱼（DeepSeek），使用 See-through 教程里的长裙版。沿用原分层、动作控制器和 R3 嘴型修复。运行时只读取音频和本地角色包，无需重新拆图。请先安装 FFmpeg，并把有权使用的教程版分层 PNG 和 `character.json` 直接放到 `characters/whale_tutorial/`。

在上一步配音所用的环境里运行以下命令。MP4 用于预览，透明 WebM 可叠到其他画面上。Windows 本机已有独立 Python 环境时，把命令开头换成相应解释器即可。

```powershell
.\.venv\Scripts\python.exe scripts/avatar.py output/配音.wav -o output/大肥鱼.mp4
.\.venv\Scripts\python.exe scripts/avatar.py output/配音.wav -o output/大肥鱼.webm
```

默认自然眨眼，按音量切换闭嘴、小张嘴和大张嘴。需要调整表情时，加上 `--cues 表情.txt`。每行写起始秒数和表情，持续到下一行，也可将表情替换成台词，沿用教程中的关键词判断。

```text
0 平静
1.6 疑惑
4 开心
```

支持平静、开心、疑惑、委屈和认真。时间按配音实际长度填写。默认包缺失时会提示补齐，不会切换到其他造型。

## 一份配音切换五位角色

同一个 `scripts/avatar.py` 支持以下本地角色包。V1 可用 `--character deepseek` 或 `--character 大肥鱼`，旧参数 `whale` 继续有效。角色路径和文件名保留原样。省略 `--character` 时仍用教程版大肥鱼。换人时可复用同一份 WAV 和表情表，播放时只需 Pillow、NumPy、SoundFile 和 FFmpeg。

| 形象 | 参数 | 简写 | 本地目录 |
| --- | --- | --- | --- |
| 大肥鱼（DeepSeek） | deepseek | V1、whale、大肥鱼 | `characters/whale_tutorial/` |
| Claude | claude | C1 | `characters/claude_tutorial/` |
| Qwen | qwen | Q1 | `characters/qwen_tutorial/` |
| GPT | gpt | G1 | `characters/gpt_tutorial/` |
| Gemini | gemini | M1 | `characters/gemini_tutorial/` |

```powershell
python scripts/avatar.py output/配音.wav --character Q1 -o output/Qwen.webm
python scripts/avatar.py output/配音.wav --cast 换角.txt --cues 表情.txt -o output/换角.mp4
```

换角表和表情表相互独立。换角表每行填写起始秒数和角色名，按时间升序排列。下面的例子需要一段超过 6 秒的配音。

```text
0 deepseek
1.5 C1
3 Q1
4.5 G1
6 M1
```

四个 Q 版包使用 `layered-chibi-v1`。每包保留透明立绘 `source.png`、See-through 在同一画布上拆出的 `layers/*.png`、五份对齐的局部表情图和 `character.json`。头发、衣袖、道具及尾翼图层的透明度决定各关节影响范围，原画提供纹理。闭嘴、小口、大口独立切换。请整包复制，单独替换底图会使脸部坐标失效。大肥鱼沿用原版控制器。

## 旧版网格角色包

下面七套是另一个网格驱动框架的备选角色。只有用户明确指定时才选用，不能传给教程版的 `avatar.py`。

| 角色 | 本地目录 | 动作示例 |
| --- | --- | --- |
| 大肥鱼（旧版） | `characters/whale/` | 挥手 `wave`、好奇 `curious`、欢呼 `cheer` |
| 大肥鱼（网格长裙版） | `characters/whale_v2/` | 挥手 `wave`、介绍 `present`、抱臂 `arms_crossed` |
| Claude 娘 | `characters/claude/` | 问好 `greet`、介绍 `present`、托腮 `chin` |
| Gemini 娘 | `characters/gemini/` | 问好 `greet`、介绍 `present`、托腮 `chin` |
| GPT 娘 | `characters/gpt/` | 问好 `greet`、介绍 `present`、托腮 `chin` |
| Kimi 娘 | `characters/kimi/` | 问好 `greet`、介绍 `present`、托腮 `chin` |
| Qwen 娘 | `characters/qwen/` | 问好 `greet`、介绍 `present`、托腮 `chin` |

> 用 $video-studio-skill 让教程版大肥鱼主讲，提问时用疑惑表情，演示时让出画面。

每个角色包保留 `character.json`、`manifest.json`、`calibration.json` 和 `assets/`。Skill 可读取配置来安排动作。实际播放需要兼容该角色包的 VTuber 运行时。没有角色包也可以用自己的立绘或直接以操作画面讲解。

公开文件包含五人通用配音驱动脚本，不含角色原画、参考录音和旧版网格运行时。`characters/` 默认被 Git 忽略，直接压缩整个本地目录仍会包含素材。发布时请只打包经过检查的 Git 跟踪文件。

## 两种风格怎么选？

| 风格 | 适合的内容 | 画面怎么演 |
| --- | --- | --- |
| macOS 桌面与主持人工位 | 软件教程、项目演示、性能实测 | 在同一扇窗口里完成操作，保留前后状态。字幕靠近 Dock，给手机底部控件留空间。 |
| 纸质实验台 | 原理拆解、因果关系、方案对照 | 让纸片、刻度和实物承担讲解。比如用两条纸带错开移动，演示搬运与计算如何同时进行。 |

举个例子，口播说「这会儿显卡在等数据」。画面让计算轨停住，搬运轨继续走，等数据到达再恢复计算。观众能看见时间耗在了哪里。

## 每一步能拿到什么？

1. **口播**　`production-plan.md` 保存原稿、章节和已确认的台词。
2. **分镜**　`visual-design.md` 逐段对应口播、画面动作、注意力落点和转场。
3. **素材**　`assets.md` 列出可用素材、来源、授权情况和缺口。
4. **预览**　有制作工具时先看代表帧和关键动作。只有文字工具时提供预览检查单。
5. **成片**　使用内置模板或外部工具渲染，核对声音、字幕、画面和手机安全区。

这些产物放在自己的视频工作目录里。只想做其中一步，直接指定即可。

## 发布与素材授权

对外发布前请选定开源许可证，并单独确认每个模板、角色、字体、音乐和录屏的再分发权限。个人配音、账号凭据和未公开的项目文件请保留在本地。