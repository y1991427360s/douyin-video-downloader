#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音视频下载工具 - 最终版
使用Playwright浏览器自动化，最可靠的解析方法
"""

import re
import os
import sys
import asyncio
import requests
from typing import Optional, Dict, Tuple


async def extract_video_url(url: str) -> Tuple[Optional[str], Optional[Dict]]:
    """
    使用Playwright提取抖音视频URL

    Args:
        url: 抖音分享链接

    Returns:
        (视频URL, 视频信息) 元组
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("请先安装依赖:")
        print("pip install playwright")
        print("python -m playwright install chromium")
        return None, None

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        page = await context.new_page()

        video_urls = []
        info = {}

        async def on_response(response):
            if '.mp4' in response.url or 'video' in response.url.lower():
                if response.status == 200:
                    video_urls.append(response.url)

        page.on('response', on_response)

        try:
            await page.goto(url, wait_until='domcontentloaded', timeout=20000)
            await page.wait_for_timeout(5000)

            # 获取页面信息
            info['title'] = await page.title()
            info['current_url'] = page.url

            # 提取视频ID
            video_id_match = re.search(r'/video/(\d+)', info['current_url'])
            if video_id_match:
                info['video_id'] = video_id_match.group(1)

            # 从video元素获取URL
            video_src = await page.evaluate('''() => {
                const video = document.querySelector('video');
                return video ? video.currentSrc : null;
            }''')

            if video_src:
                return video_src, info

            # 从捕获的请求中查找
            if video_urls:
                # 优先查找包含'video'的URL
                for vurl in video_urls:
                    if 'v26-web' in vurl or 'v3-web' in vurl:
                        return vurl, info
                return video_urls[0], info

            return None, info

        except Exception as e:
            print(f"解析失败: {e}")
            return None, info

        finally:
            await browser.close()


def download_video(url: str, filename: str) -> bool:
    """下载视频到本地"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Referer': 'https://www.douyin.com/',
    }

    try:
        resp = requests.get(url, headers=headers, stream=True, timeout=60)
        resp.raise_for_status()

        total_size = int(resp.headers.get('content-length', 0))
        downloaded = 0

        with open(filename, 'wb') as f:
            for chunk in resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        percent = (downloaded / total_size) * 100
                        print(f'\r下载进度: {percent:.1f}%', end='')

        print()
        return True

    except Exception as e:
        print(f"\n下载失败: {e}")
        return False


def extract_url(text: str) -> Optional[str]:
    """从文本中提取抖音URL"""
    patterns = [
        r'https?://v\.douyin\.com/[A-Za-z0-9_]+/?',
        r'https?://www\.douyin\.com/video/\d+',
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0)

    return None


def sanitize_filename(filename: str) -> str:
    """清理文件名中的非法字符"""
    return re.sub(r'[<>:"/\\|?*]', '_', filename)


async def process_url(text: str, output_dir: str = '.') -> Optional[str]:
    """处理抖音链接并下载视频"""

    # 提取URL
    url = extract_url(text)
    if not url:
        print("未找到有效的抖音链接")
        return None

    print(f"链接: {url}")

    # 解析视频
    print("正在解析...")
    video_url, info = await extract_video_url(url)

    if not video_url:
        print("无法获取视频地址")
        return None

    print(f"视频ID: {info.get('video_id', '未知')}")
    print(f"标题: {info.get('title', '未知')}")

    # 生成文件名
    video_id = info.get('video_id', 'video')
    title = info.get('title', '抖音视频')[:30]
    filename = sanitize_filename(f"{title}_{video_id}.mp4")
    filepath = os.path.join(output_dir, filename)

    # 下载视频
    print(f"正在下载: {filename}")
    if download_video(video_url, filepath):
        size = os.path.getsize(filepath)
        print(f"下载完成: {filepath} ({size / 1024 / 1024:.2f} MB)")
        return filepath

    return None


def main():
    """主函数"""
    print("=" * 60)
    print("抖音视频下载工具")
    print("=" * 60)

    if len(sys.argv) > 1:
        # 命令行模式
        text = ' '.join(sys.argv[1:])
    else:
        # 交互模式
        print("\n请粘贴抖音分享内容:")
        print("示例: 2.82 复制打开抖音... https://v.douyin.com/xxxxx")
        text = input("\n> ").strip()

    if not text:
        print("输入为空")
        return

    # 处理URL
    result = asyncio.run(process_url(text))

    if result:
        print("\n" + "=" * 60)
        print("任务完成!")
        print(f"视频已保存到: {result}")
    else:
        print("\n下载失败")


if __name__ == '__main__':
    main()
