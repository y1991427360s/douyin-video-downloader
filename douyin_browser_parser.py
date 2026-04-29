#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音视频解析工具 - 使用Playwright浏览器自动化
这是最可靠的解析方法
"""

import re
import json
import asyncio
from typing import Optional, Dict


async def parse_douyin_video(url: str) -> Optional[Dict]:
    """
    使用Playwright解析抖音视频

    Args:
        url: 抖音分享链接

    Returns:
        视频信息字典
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("请先安装playwright: pip install playwright")
        print("然后运行: python -m playwright install chromium")
        return None

    async with async_playwright() as p:
        # 启动浏览器
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080},
        )

        page = await context.new_page()

        # 存储捕获的视频URL
        video_urls = []
        page_data = {}

        # 监听网络请求，捕获视频URL
        async def handle_response(response):
            resp_url = response.url
            if any(ext in resp_url for ext in ['.mp4', 'video', 'play']):
                if response.status == 200:
                    video_urls.append(resp_url)

            # 尝试捕获API响应
            if 'aweme/detail' in resp_url or 'web/aweme' in resp_url:
                try:
                    data = await response.json()
                    if 'aweme_detail' in data:
                        page_data['detail'] = data['aweme_detail']
                except:
                    pass

        page.on('response', handle_response)

        try:
            # 访问视频页面
            print(f"正在打开页面: {url}")
            await page.goto(url, wait_until='networkidle', timeout=30000)

            # 等待页面加载
            await page.wait_for_timeout(3000)

            # 获取页面标题和描述
            title = await page.title()

            # 尝试从页面元素获取视频信息
            video_info = await page.evaluate('''() => {
                const info = {};

                // 获取视频描述
                const descEl = document.querySelector('[class*="desc"]') ||
                              document.querySelector('[class*="title"]') ||
                              document.querySelector('h1');
                if (descEl) {
                    info.description = descEl.textContent.trim();
                }

                // 获取作者信息
                const authorEl = document.querySelector('[class*="author"]') ||
                                document.querySelector('[class*="nickname"]');
                if (authorEl) {
                    info.author = authorEl.textContent.trim();
                }

                // 获取视频元素
                const videoEl = document.querySelector('video');
                if (videoEl) {
                    info.video_src = videoEl.src;
                    info.video_poster = videoEl.poster;
                }

                // 获取所有视频源
                const sources = document.querySelectorAll('video source');
                info.sources = Array.from(sources).map(s => s.src).filter(s => s);

                return info;
            }''')

            # 组装结果
            result = {
                'title': title,
                'video_urls': video_urls,
                'page_info': video_info,
                'api_data': page_data.get('detail'),
            }

            # 如果从API获取到了数据，提取详细信息
            if 'detail' in page_data:
                detail = page_data['detail']
                result['description'] = detail.get('desc', '')
                result['author'] = detail.get('author', {}).get('nickname', '')
                result['video_id'] = detail.get('aweme_id', '')

                # 提取视频URL
                video_data = detail.get('video', {})
                if 'play_addr' in video_data:
                    urls = video_data['play_addr'].get('url_list', [])
                    if urls:
                        result['main_video_url'] = urls[0]

            return result

        except Exception as e:
            print(f"解析失败: {e}")
            return None

        finally:
            await browser.close()


async def download_video(url: str, filename: str) -> bool:
    """下载视频"""
    try:
        import aiohttp

        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    with open(filename, 'wb') as f:
                        async for chunk in response.content.iter_chunked(8192):
                            f.write(chunk)
                    print(f"下载完成: {filename}")
                    return True

        return False

    except Exception as e:
        print(f"下载失败: {e}")
        return False


def extract_url(text: str) -> Optional[str]:
    """从文本中提取URL"""
    patterns = [
        r'https?://v\.douyin\.com/[A-Za-z0-9]+/?',
        r'https?://www\.douyin\.com/video/\d+',
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0)

    return None


def main():
    """主函数"""
    print("=" * 60)
    print("抖音视频解析工具 (浏览器版)")
    print("=" * 60)
    print("\n请粘贴抖音分享内容:")
    print("示例: 2.82 复制打开抖音... https://v.douyin.com/xxxxx")

    user_input = input("\n> ").strip()

    if not user_input:
        print("输入为空")
        return

    # 提取URL
    url = extract_url(user_input)
    if not url:
        print("未找到有效的抖音链接")
        return

    print(f"\n找到链接: {url}")
    print("\n正在启动浏览器解析...")

    # 解析视频
    result = asyncio.run(parse_douyin_video(url))

    if result:
        print("\n" + "=" * 60)
        print("解析结果")
        print("=" * 60)

        # 显示信息
        if result.get('description'):
            print(f"标题: {result['description']}")
        elif result.get('page_info', {}).get('description'):
            print(f"标题: {result['page_info']['description']}")

        if result.get('author'):
            print(f"作者: {result['author']}")
        elif result.get('page_info', {}).get('author'):
            print(f"作者: {result['page_info']['author']}")

        # 显示视频URL
        print("\n" + "-" * 60)
        print("视频地址:")

        video_url = result.get('main_video_url')
        if video_url:
            print(f"\n主视频: {video_url}")

        if result.get('video_urls'):
            print(f"\n捕获到 {len(result['video_urls'])} 个视频URL:")
            for i, url in enumerate(result['video_urls'][:5], 1):
                print(f"  {i}. {url[:100]}...")

        if result.get('page_info', {}).get('video_src'):
            print(f"\n页面视频: {result['page_info']['video_src']}")

        # 下载视频
        download_url = video_url or (
            result.get('video_urls', [None])[0] if result.get('video_urls') else None
        ) or result.get('page_info', {}).get('video_src')

        if download_url:
            print("\n" + "-" * 60)
            choice = input("是否下载视频到当前目录? (y/n): ").strip().lower()

            if choice == 'y':
                video_id = result.get('video_id', 'video')
                filename = f"douyin_{video_id}.mp4"
                asyncio.run(download_video(download_url, filename))
        else:
            print("\n未找到可用的下载地址")

    else:
        print("\n解析失败")
        print("\n建议:")
        print("1. 检查链接是否正确")
        print("2. 检查网络连接")
        print("3. 尝试使用在线解析网站")


if __name__ == '__main__':
    main()
