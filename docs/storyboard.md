# 分镜接口 v1

模型负责选择素材、台词和构图。播放器统一管理尺寸、字体、位置、配色、动作与安全区。禁止输出 Python、CSS、坐标或任意执行指令。要求 JSON 时，只交付一个合法 JSON 对象，使用半角双引号，不加 Markdown，不要多余说明。

根字段必须且只能有 version（整数 1）、theme（macos 或 paper）、title（1–14 字）、scenes（1–60 项数组）。

每镜必须有 type、heading（1–12 字）、say（1–36 字的单行口播，含标点）。保留指定原稿，按顺序每行一镜。可选 emotion 为 neutral、curious、happy、sad、angry。按类型补充以下字段，其余字段省略。

| type | 用途 | 附加字段 |
|---|---|---|
| cover | 开场或揭晓 | items 为 1 个字符串，最多 14 字 |
| compare | 两项并列对照 | items 为 2 个字符串，每项最多 10 字。可选 labels 为两个标题，各最多 8 字。可选 focus 为 0 或 1，固定强调其中一项。或用 switch 指定由左转右的时间比例，严格大于 0 小于 1，默认 0.56，不与 focus 同用 |
| build | 相同单元汇成一个整体 | items 为两个标签，顺序是单元、整体，每项最多 10 字。count 为 2 到 12 的整数 |
| steps | 依次展示操作或计算 | items 为 2 到 4 个字符串，每项最多 14 字 |
| chart | 同单位横条图 | items 为 2 到 4 个名称，每项最多 8 字。values 是等长非负数值数组，至少一个正数。unit 是 1 到 8 字的单位 |
| image | 展示本地图片 | src 为项目内 PNG 或 JPG 相对路径。可选 focus 为 0、1、2，依次放大左、中、右区域 |
| terminal 或 chat | 命令回放或问答示意 | items 为 2 到 4 行字符串，每行最多 22 字。终端内容只展示不执行 |

示例
```json
{"version":1,"theme":"paper","title":"一字节有多大","scenes":[{"type":"build","heading":"一起数一数","say":"八个比特，才凑成一个字节。","items":["1 bit","1 Byte"],"count":8}]}
```

只用用户已确认的数字，不编造实测。不同单位不要画在同一张图表上。没有图片时选择其他类型。
