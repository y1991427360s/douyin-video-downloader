# 抖音视频解析工具

一个用于解析抖音视频链接并下载无水印视频的 Python 工具集。

## 功能特点

- 解析抖音分享链接（短链接/长链接）
- 获取无水印视频下载地址
- 支持视频下载到本地
- 显示视频详细信息（标题、作者、统计数据等）

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
python -m playwright install chromium
```

### 使用方法

**推荐方式（最可靠）：**

```bash
python douyin_downloader.py
```

然后粘贴抖音分享链接即可。

**命令行模式：**

```bash
python douyin_downloader.py "https://v.douyin.com/xxxxx"
```

### 支持的链接格式

- `https://v.douyin.com/xxxxx`（短链接）
- `https://www.douyin.com/video/xxxxx`
- `https://www.iesdouyin.com/share/video/xxxxx`

## 工具说明

| 文件 | 说明 |
|------|------|
| `douyin_downloader.py` | **推荐** - 最终版下载工具，使用浏览器自动化 |
| `douyin_browser_parser.py` | 浏览器解析器（Playwright） |
| `douyin_parser.py` | 基础解析器（交互模式） |
| `douyin_parser_v2.py` | 改进版解析器 |
| `douyin_parser_api.py` | 使用第三方API的解析器 |
| `douyin_cookie_parser.py` | 使用浏览器Cookie的解析器 |
| `download_with_cookie.py` | 使用yt-dlp下载（需要Cookie） |
| `simple_cli.py` | 简化命令行工具 |

## 工作原理

使用 Playwright 无头浏览器访问抖音页面，捕获视频流请求，提取无水印视频URL并下载。

## 注意事项

1. 本工具仅供学习和研究使用
2. 请尊重视频创作者的版权
3. 下载的视频仅供个人使用，请勿用于商业用途

## License

MIT
