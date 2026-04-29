#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音视频下载工具 - 使用yt-dlp配合cookie
使用前需要先获取抖音的cookie
"""

import os
import sys
import json
import yt_dlp
from pathlib import Path


def get_cookie_file_path():
    """获取cookie文件路径"""
    return Path(__file__).parent / 'douyin_cookies.txt'


def create_cookie_guide():
    """显示获取cookie的指南"""
    print("\n" + "=" * 60)
    print("获取抖音Cookie指南")
    print("=" * 60)
    print("""
1. 打开Chrome浏览器，访问 https://www.douyin.com
2. 按F12打开开发者工具
3. 切换到 Network 标签
4. 刷新页面
5. 点击任意一个请求
6. 在 Headers 中找到 Cookie 字段
7. 复制整个Cookie值

然后将Cookie保存到文件: douyin_cookies.txt
格式如下:
---
# Netscape HTTP Cookie File
.douyin.com	TRUE	/	FALSE	0	sessionid	xxxx
.douyin.com	TRUE	/	FALSE	0	ttwid	xxxx
---
""")


def download_with_ytdlp(url: str, cookie_file: str = None):
    """使用yt-dlp下载视频"""

    ydl_opts = {
        'outtmpl': '%(title)s.%(ext)s',
        'quiet': False,
        'no_warnings': False,
        'extract_flat': False,
    }

    # 如果有cookie文件
    if cookie_file and os.path.exists(cookie_file):
        ydl_opts['cookiefile'] = cookie_file
        print(f"使用cookie文件: {cookie_file}")
    else:
        print("警告: 未提供cookie，可能会下载失败")
        print("请先按照指南获取cookie")

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            print(f"\n正在解析: {url}")

            # 获取视频信息
            info = ydl.extract_info(url, download=False)

            print("\n" + "-" * 60)
            print("视频信息:")
            print("-" * 60)
            print(f"标题: {info.get('title', '未知')}")
            print(f"作者: {info.get('uploader', '未知')}")
            print(f"时长: {info.get('duration', 0)}秒")
            print(f"视频ID: {info.get('id', '未知')}")

            # 显示可用格式
            if 'formats' in info:
                print(f"\n可用格式: {len(info['formats'])} 种")
                for i, fmt in enumerate(info['formats'][:5]):
                    quality = fmt.get('format_note', '未知')
                    ext = fmt.get('ext', '未知')
                    print(f"  {i+1}. {quality} ({ext})")

            # 下载
            print("\n" + "-" * 60)
            choice = input("是否下载到当前目录? (y/n): ").strip().lower()

            if choice == 'y':
                print("\n开始下载...")
                ydl.download([url])
                print("\n下载完成!")

                # 显示下载的文件
                title = info.get('title', 'video')
                for ext in ['mp4', 'webm', 'mkv']:
                    if os.path.exists(f"{title}.{ext}"):
                        print(f"文件已保存: {title}.{ext}")
                        break

            return info

    except Exception as e:
        print(f"\n下载失败: {e}")
        print("\n可能原因:")
        print("1. Cookie无效或已过期")
        print("2. 视频已被删除或设为私密")
        print("3. 网络连接问题")
        return None


def main():
    """主函数"""
    print("=" * 60)
    print("抖音视频下载工具")
    print("=" * 60)

    # 检查cookie文件
    cookie_file = get_cookie_file_path()

    if not cookie_file.exists():
        print("\n未找到cookie文件!")
        create_cookie_guide()

        choice = input("\n是否继续尝试下载(无cookie)? (y/n): ").strip().lower()
        if choice != 'y':
            return
        cookie_file = None

    # 获取URL
    print("\n请输入抖音视频链接或分享内容:")
    user_input = input("> ").strip()

    if not user_input:
        print("输入为空")
        return

    # 提取URL
    import re
    url_match = re.search(r'https?://[^\s]+douyin[^\s]+', user_input)
    if url_match:
        url = url_match.group(0)
    else:
        url = user_input

    # 下载
    download_with_ytdlp(url, str(cookie_file) if cookie_file else None)


if __name__ == '__main__':
    main()
