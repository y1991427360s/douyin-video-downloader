#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音视频解析工具 - 简化命令行版本
"""

import sys
from douyin_parser import DouyinParser


def main():
    """简单的命令行入口"""
    if len(sys.argv) < 2:
        print("抖音视频解析工具")
        print("\n使用方法:")
        print("  python simple_cli.py <抖音链接>")
        print("\n示例:")
        print("  python simple_cli.py https://v.douyin.com/xxxxx")
        print("  python simple_cli.py https://www.douyin.com/video/xxxxx")
        print("\n或者直接运行交互模式:")
        print("  python douyin_parser.py")
        return

    url = sys.argv[1]
    parser = DouyinParser()

    result = parser.parse(url)

    if result:
        print("\n" + "=" * 50)
        print("视频信息")
        print("=" * 50)
        print(f"标题: {result['description']}")
        print(f"作者: {result['author']['nickname']}")
        print(f"点赞: {result['statistics']['digg_count']}")
        print(f"评论: {result['statistics']['comment_count']}")
        print(f"分享: {result['statistics']['share_count']}")
        print(f"播放: {result['statistics']['play_count']}")
        print(f"时长: {result['duration'] / 1000:.1f}秒")

        print("\n" + "=" * 50)
        print("下载地址")
        print("=" * 50)

        if result.get('video_url_hd'):
            print(f"\n[高清] {result['video_url_hd']}")

        if result.get('video_url'):
            print(f"\n[普通] {result['video_url']}")

        if result.get('cover_url'):
            print(f"\n[封面] {result['cover_url']}")

        print("\n" + "-" * 50)
        print("提示: 复制上方链接到浏览器或下载工具即可下载视频")
    else:
        print("解析失败，请检查链接是否正确")
        print("\n支持的链接格式:")
        print("  - https://v.douyin.com/xxxxx")
        print("  - https://www.douyin.com/video/xxxxx")
        print("  - https://www.iesdouyin.com/share/video/xxxxx")


if __name__ == '__main__':
    main()
