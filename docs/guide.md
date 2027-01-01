# 视频向导

在支持 Skill 的工具中直接说“用 video-studio-skill 帮我做一期科普，先让我选风格和角色”。只给主题也可以。可以随时说“用第二个开头，最后一段按我写的来”“换成 Qwen，其他不动”或“继续上次的项目”。

## 选择方式

| 选择 | 什么时候需要你决定 |
|---|---|
| A 一键生成 | 提供主题，后续由 Agent 负责写分镜、预览和生成，不自动发布 |
| B 共创 | 选择大纲、确认口播、选择核心演法、检查预览 |
| C 逐步确认 | 开头先选方向，另有素材审核和最终渲染确认 |

| 选项 | 可选内容 |
|---|---|
| 风格 | T1 macOS 桌面 · T2 纸质实验台 |
| 主持人 | V1 大肥鱼（DeepSeek） · V2 Claude · V3 Qwen · V4 GPT · V5 Gemini · V0 不出镜 |
| 声音 | S1 共用参考音色 · S2 项目自备 voice.wav 和 voice.timing.json · S3 无声字幕 |

V1 大肥鱼也可直接用 `--host deepseek` 或 `--host 大肥鱼`，原有的 `--host whale` 保持兼容。角色与音色独立。装了哪个角色包就能选哪个。V0 也能配音。S2 需要同样台词的配套时间表，可由脚本的 --timings 生成。只带一段录音不能推定准确的分镜边界。S3 使用估算时长，角色保持闭嘴。

## 先试一次

下面是终端用法。也可以让 Agent 代为操作。首次预览先安装 README 中的轻量依赖，正式输出还需 FFmpeg。运行目录为 Skill 根目录。每期请换独立工作目录。

```shell
python scripts/guide.py menu --gallery output/options.png
python scripts/guide.py start output/demo --topic 千兆宽带 --mode A --theme T1 --host V0 --voice S3
python -c "import shutil;shutil.copyfile('examples/bandwidth.json','output/demo/plan.json')"
python scripts/guide.py preview output/demo
python scripts/guide.py render output/demo
```

向导管理选择、校验和渲染，写作由当前 Agent 或你自己完成。命令行用户可以用以下命令逐项选择。项目状态保存在 work/.video-studio.json。

```shell
python scripts/guide.py start work --interactive --topic "我的视频"
python scripts/guide.py status work
```

### 确认和修改

先读取 next 和 hint。B 模式依次确认以下文件。C 模式还要先选择 direction.md，在分镜之后确认 assets.md，最后确认 final。每一步先讨论，再写入已经选定的结果。示例中的选择文字换成你本人的决定。

| 步骤 | 要看什么 |
|---|---|
| outline | outline.md，大纲和节奏 |
| script | lines.txt，空行分隔，单镜 1–36 字；与分镜逐字对应 |
| visual | plan.json，见[分镜接口](storyboard.md) |
| preview | 运行 preview，生成代表帧和可选配音，不用 confirm |
| review | 打开预览图，试听配音，核对角色和字幕 |
| render | 运行 render，输出按顺序编号的 MP4 |

```shell
python scripts/guide.py confirm work outline --choice "开头用测速，结尾给换算方法"
python scripts/guide.py back work script
python scripts/guide.py set work --host V3 --theme T2
```

切换风格或角色后，已确认的台词和大纲保持不变，预览需重新生成。修改已确认的文件会回到相应阶段。切换模式会重置审批记录。调整后需用向导再次检查。操作确认用于流程管理，不是权限系统。

只有明确想复用时才给 start 或 set 添加 --remember。保存在 Skill 的 local/preferences.json 中，仅记模式、主题风格、角色、声音选项，不保存台词、题目、密钥或音频。不同 Agent 指向同一安装目录时可复用。也能用 VIDEO_STUDIO_PREFS 指定自己的偏好文件。
