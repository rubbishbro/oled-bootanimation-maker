# oled-bootanim

[![CI](https://github.com/rubbishbro/oled-bootanimation-maker/actions/workflows/ci.yml/badge.svg)](https://github.com/rubbishbro/oled-bootanimation-maker/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](pyproject.toml)

把视频或 GIF 转换成单色 OLED（默认 `128x64`）的逐帧位图数据，输出可直接烧进固件的 C 头文件，同时生成预览 GIF。配套一个零动态分配的 C 播放器，可直接跑在 STM32 / ESP32 / AVR 上。

## 网页版

**[在线使用 OLED 开机动画工具](https://rubbishbro.github.io/oled-bootanimation-maker/)**

选择 GIF 或浏览器能解码的视频，或填写允许跨域读取的 HTTPS 媒体直链。转换后可以下载预览 GIF 和 C 头文件。默认的 128×64、`page-lsb` 适用于常见的 SSD1306 / SH1106。

离线使用时，下载 [oled.html](oled_anim/oled.html) 后直接打开。已安装命令行工具时，也可以用 `oled-bootanim web` 打开同一个 HTML 文件。

## 特性

- **视频 / GIF → 动画**：时间区间截取、裁剪或等比适配、缩放、灰度化。
- **高质量二值化**：阈值、Otsu 自动阈值、Bayer / Floyd–Steinberg / Atkinson 抖动，另有亮度、对比度、Gamma、反色。
- **控制器预设**：`ssd1306` / `sh1106` / `ssd1309` / `u8g2-xbm` / `adafruit` 一键匹配打包格式。
- **4 种字节打包**：`row-msb` / `row-lsb` / `page-lsb` / `page-msb`。
- **多格式输出**：C 头文件、原始 `.bin`、PNG 序列、ASCII 预览、预览 GIF。
- **体积优化**：连续帧去重 + 帧间差分 + RLE 压缩头文件，通常可省 40%–90% Flash。
- **批处理与配置**：多输入批量转换，TOML 配置文件保存预设。
- **轻量基础安装**：核心仅 NumPy + Pillow；命令行的视频处理需要 `video` extra。
- **嵌入式播放器**：`embedded/` 下提供解码器与播放示例。

## 安装

需要 Python 3.9+。

```bash
pip install oled-bootanim            # 仅 GIF 流程
pip install "oled-bootanim[video]"   # 额外支持视频流程
```

从源码开发安装：

```bash
git clone https://github.com/rubbishbro/oled-bootanimation-maker.git
cd oled-bootanimation-maker
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## 快速开始

### 从视频生成

```bash
oled-bootanim video --input samples/2560x1280.mp4 --fps 30 --seconds 10 --start 0
```

把待处理的视频放进 `samples/` 目录（该目录下的视频不会提交到仓库）。

### 从 GIF 生成

```bash
oled-bootanim gif --input examples/input.gif --frames 30
```

### 为 SSD1306 生成压缩动画

```bash
oled-bootanim video --input boot.mp4 --preset ssd1306 --dither floyd-steinberg \
    --auto-threshold --output-compressed boot_anim.h
```

### 批量转换

```bash
oled-bootanim video --input a.mp4 b.mp4 c.mp4 --output-dir build/ --preset ssd1306
```

### 使用配置文件

```bash
oled-bootanim video --config oled-bootanim.example.toml --input boot.mp4
```

### 兼容旧脚本

旧的入口脚本已归档到 [`legacy/`](legacy/)，仍可运行：

```bash
python legacy/final.py --input samples/2560x1280.mp4 --fps 30 --seconds 10
python legacy/convert_gif_to_mask.py --input examples/input.gif --frames 30
```

## 图像处理

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--threshold` | `128` | 二值化阈值（0-255） |
| `--auto-threshold` | 关 | 用 Otsu 自动计算阈值 |
| `--dither` | `none` | `bayer` / `floyd-steinberg` / `atkinson`（`bayer` 忽略阈值） |
| `--brightness` | `1.0` | 亮度倍率 |
| `--contrast` | `1.0` | 对比度倍率 |
| `--gamma` | `1.0` | Gamma，>1 提亮 |
| `--invert` | 关 | 黑白反转 |
| `--rotate` | `0` | `0/90/180/270`，顺时针 |
| `--flip` | `none` | `h` / `v` / `both` |

> 抖动会明显改善照片类画面的 1-bit 观感；1-bit 预览可直接用 `binary.gif` 查看。

## 裁剪与适配

`--fit` 决定源画面如何映射到目标分辨率：

| `--fit` | 行为 |
| --- | --- |
| `crop`（视频默认） | 居中裁剪 `--crop-width × --crop-height` 后缩放到目标 |
| `pad`（GIF 默认） | 等比缩放后居中补黑边 |
| `stretch` | 直接拉伸到目标（可能变形） |

裁剪可用 `--crop-x` / `--crop-y` 指定左上角，默认居中。

## 控制器预设与打包

| `--preset` | `--packing` | 目标 |
| --- | --- | --- |
| `ssd1306` / `sh1106` / `ssd1309` | `page-lsb` | 驱动原生 page 写入 |
| `u8g2-xbm` | `row-lsb` | U8g2 `u8g2_DrawXBMP` |
| `adafruit` | `row-msb` | Adafruit GFX `drawBitmap` |

显式传入的 `--width/--height/--packing` 会覆盖预设。

## 输出格式

| 参数 | 产物 |
| --- | --- |
| `--output-header` | C 头文件（默认 `output.h`） |
| `--output-gif` | 预览 GIF（默认 `binary.gif`） |
| `--output-bin` | 原始打包字节流 |
| `--output-png-dir` | 逐帧 PNG 序列 |
| `--output-ascii` | ASCII 文本预览 |
| `--output-compressed` | 去重 + 差分 + RLE 压缩头文件 |
| `--print-ascii` | 在终端打印一帧 |

`--output-header` 形如：

```c
// Auto-generated monochrome OLED animation data
// 128x64, 300 frames, packing: row-msb
const uint8_t gif_frames[300][1024] = { ... };
```

压缩头文件形如：

```c
#define GIF_FRAMES_WIDTH 128
#define GIF_FRAMES_HEIGHT 64
#define GIF_FRAMES_FRAME_BYTES 1024
#define GIF_FRAMES_FRAME_COUNT 87    /* unique frames */
#define GIF_FRAMES_TOTAL_FRAMES 300  /* after hold counts */
const uint16_t gif_frames_hold[87];
const uint32_t gif_frames_offsets[88];
const uint8_t  gif_frames_data[...];
```

配套解码器见 [`embedded/README.md`](embedded/README.md)。

> 预览 GIF 可能比头文件帧数少：GIF 编码器会合并连续完全相同的帧（并延长前一帧时长）。播放时长一致，固件数据完整。

## 配置文件与批处理

TOML 文件使用与命令行一致的选项名（`-` 换成 `_`），可包含 `[defaults]`
以及 `[video]` / `[gif]` / `[mp4-to-gif]` / `[mp4-cut]` 分节。命令行参数优先。
示例见 [`oled-bootanim.example.toml`](oled-bootanim.example.toml)。

`--input` 接受多个文件；配合 `--output-dir` 会为每个输入生成
`<name>.h` / `<name>.gif`（以及请求的其它产物）。

## Docker

```bash
docker build -t oled-bootanim .
docker run --rm -v "$PWD:/data" oled-bootanim video --input /data/boot.mp4 \
    --preset ssd1306 --output-compressed /data/boot_anim.h
```

镜像内置 ffmpeg，无需本机安装 MoviePy 依赖。

## 项目结构

```
.
├── oled_anim/
│   ├── cli.py             # oled-bootanim 命令入口
│   ├── packing.py         # 打包 / 头文件 / 预览导出
│   ├── image_ops.py       # 色调 / 阈值 / 抖动 / 旋转
│   ├── pipeline.py        # 处理与输出编排
│   ├── compress.py        # 去重 + 差分 + RLE
│   ├── outputs.py         # bin / PNG / ASCII 输出
│   ├── options.py         # 共享选项与控制器预设
│   ├── config.py          # TOML 配置
│   ├── progress.py        # 进度显示
│   ├── moviepy_compat.py  # MoviePy 1.x / 2.x 兼容层
│   ├── video.py / gif.py / mp4_tools.py
│   └── oled.html          # 单文件离线网页
├── embedded/              # C 解码器 / 播放器
├── examples/              # 示例输入、产物与 C 播放示例
├── legacy/                # 旧入口脚本（已弃用，保留兼容）
├── samples/               # 本地源视频（不提交）
├── tests/                 # pytest 测试
├── Dockerfile
├── pyproject.toml
└── .github/workflows/ci.yml
```

## 开发

```bash
pip install -e ".[dev]"
ruff check .
black --check .
pytest -q
```

参见 [CONTRIBUTING.md](CONTRIBUTING.md)。版本变更见 [CHANGELOG.md](CHANGELOG.md)。

## 许可证

[MIT](LICENSE)
