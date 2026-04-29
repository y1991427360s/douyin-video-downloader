#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音视频解析工具
支持解析抖音分享链接，获取无水印视频下载地址
"""

import re
import json
import requests
from urllib.parse import urlparse, parse_qs


class DouyinParser:
    """抖音视频解析器"""

    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    def extract_video_id(self, url: str) -> str:
        """
        从抖音分享链接中提取视频ID

        Args:
            url: 抖音分享链接，支持以下格式：
                 - https://v.douyin.com/xxxxx
                 - https://www.douyin.com/video/xxxxx
                 - https://www.iesdouyin.com/share/video/xxxxx

        Returns:
            视频ID字符串
        """
        # 处理短链接，获取重定向后的真实链接
        if 'v.douyin.com' in url:
            try:
                response = self.session.head(url, allow_redirects=True, timeout=10)
                url = response.url
            except Exception as e:
                print(f"解析短链接失败: {e}")
                return None

        # 从URL中提取视频ID
        patterns = [
            r'/video/(\d+)',
            r'/share/video/(\d+)',
            r'modal_id=(\d+)',
            r'/note/(\d+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)

        # 尝试从URL路径中提取
        path = urlparse(url).path
        segments = [s for s in path.split('/') if s.isdigit() and len(s) > 10]
        if segments:
            return segments[0]

        return None

    def get_video_info(self, video_id: str) -> dict:
        """
        获取视频详细信息

        Args:
            video_id: 视频ID

        Returns:
            包含视频信息的字典
        """
        api_url = f'https://www.douyin.com/aweme/v1/web/aweme/detail/'

        params = {
            'aweme_id': video_id,
            'aid': '1128',
            'version_name': '23.5.0',
            'device_platform': 'android',
            'os_version': '2333',
        }

        headers = {
            **self.headers,
            'Referer': f'https://www.douyin.com/video/{video_id}',
        }

        try:
            response = self.session.get(api_url, params=params, headers=headers, timeout=15)
            response.raise_for_status()
            data = response.json()
            return data
        except Exception as e:
            print(f"获取视频信息失败: {e}")
            return None

    def parse_video_data(self, data: dict) -> dict:
        """
        解析视频数据，提取关键信息

        Args:
            data: API返回的原始数据

        Returns:
            解析后的视频信息字典
        """
        if not data or 'aweme_detail' not in data:
            return None

        detail = data['aweme_detail']

        result = {
            'video_id': detail.get('aweme_id', ''),
            'description': detail.get('desc', ''),
            'author': {
                'nickname': detail.get('author', {}).get('nickname', ''),
                'uid': detail.get('author', {}).get('uid', ''),
                'unique_id': detail.get('author', {}).get('unique_id', ''),
            },
            'statistics': {
                'digg_count': detail.get('statistics', {}).get('digg_count', 0),
                'comment_count': detail.get('statistics', {}).get('comment_count', 0),
                'share_count': detail.get('statistics', {}).get('share_count', 0),
                'play_count': detail.get('statistics', {}).get('play_count', 0),
            },
            'create_time': detail.get('create_time', 0),
            'duration': detail.get('duration', 0),
        }

        # 提取视频下载地址
        video_data = detail.get('video', {})
        if video_data:
            # 优先获取无水印播放地址
            play_addr = video_data.get('play_addr', {})
            if play_addr and 'url_list' in play_addr:
                result['video_url'] = play_addr['url_list'][0] if play_addr['url_list'] else None

            # 尝试获取高清地址
            bit_rate = video_data.get('bit_rate', [])
            if bit_rate:
                # 按码率排序，选择最高清晰度
                sorted_rates = sorted(bit_rate, key=lambda x: x.get('bit_rate', 0), reverse=True)
                best_rate = sorted_rates[0]
                play_addr = best_rate.get('play_addr', {})
                if play_addr and 'url_list' in play_addr:
                    result['video_url_hd'] = play_addr['url_list'][0] if play_addr['url_list'] else None

            # 封面图
            cover = video_data.get('cover', {})
            if cover and 'url_list' in cover:
                result['cover_url'] = cover['url_list'][0] if cover['url_list'] else None

        # 提取音乐信息
        music_data = detail.get('music', {})
        if music_data:
            result['music'] = {
                'title': music_data.get('title', ''),
                'author': music_data.get('author', ''),
                'play_url': music_data.get('play_url', {}).get('uri', ''),
            }

        return result

    def parse(self, url: str) -> dict:
        """
        解析抖音视频链接

        Args:
            url: 抖音分享链接

        Returns:
            视频信息字典，包含下载链接
        """
        print(f"正在解析链接: {url}")

        # 1. 提取视频ID
        video_id = self.extract_video_id(url)
        if not video_id:
            print("无法从链接中提取视频ID")
            return None

        print(f"视频ID: {video_id}")

        # 2. 获取视频信息
        data = self.get_video_info(video_id)
        if not data:
            print("无法获取视频信息")
            return None

        # 3. 解析视频数据
        result = self.parse_video_data(data)
        if result:
            print(f"解析成功: {result['description'][:50]}...")

        return result

    def download_video(self, url: str, save_path: str = None) -> bool:
        """
        下载视频

        Args:
            url: 视频下载链接
            save_path: 保存路径，默认为当前目录

        Returns:
            是否下载成功
        """
        if not save_path:
            save_path = '.'

        try:
            response = self.session.get(url, stream=True, timeout=30)
            response.raise_for_status()

            # 从Content-Disposition或URL中获取文件名
            filename = 'douyin_video.mp4'
            content_disp = response.headers.get('Content-Disposition', '')
            if 'filename' in content_disp:
                filename_match = re.search(r'filename="?([^"]+)"?', content_disp)
                if filename_match:
                    filename = filename_match.group(1)

            filepath = f"{save_path}/{filename}"

            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)

            print(f"视频已保存到: {filepath}")
            return True

        except Exception as e:
            print(f"下载失败: {e}")
            return False


def main():
    """主函数"""
    parser = DouyinParser()

    print("=" * 60)
    print("抖音视频解析工具")
    print("=" * 60)
    print("\n使用方法:")
    print("1. 复制抖音视频分享链接")
    print("2. 粘贴到下方")
    print("3. 获取无水印视频下载地址")
    print("\n支持的链接格式:")
    print("  - https://v.douyin.com/xxxxx")
    print("  - https://www.douyin.com/video/xxxxx")
    print("  - https://www.iesdouyin.com/share/video/xxxxx")
    print("\n" + "-" * 60)

    while True:
        print("\n请输入抖音视频链接 (输入 q 退出):")
        user_input = input("> ").strip()

        if user_input.lower() in ['q', 'quit', 'exit']:
            print("感谢使用，再见！")
            break

        if not user_input:
            print("请输入有效的链接")
            continue

        # 解析视频
        result = parser.parse(user_input)

        if result:
            print("\n" + "=" * 60)
            print("视频信息:")
            print("=" * 60)
            print(f"标题: {result['description']}")
            print(f"作者: {result['author']['nickname']}")
            print(f"点赞数: {result['statistics']['digg_count']}")
            print(f"评论数: {result['statistics']['comment_count']}")
            print(f"分享数: {result['statistics']['share_count']}")
            print(f"播放数: {result['statistics']['play_count']}")
            print(f"时长: {result['duration'] / 1000:.1f}秒")

            print("\n" + "-" * 60)
            print("下载地址:")

            if 'video_url_hd' in result and result['video_url_hd']:
                print(f"\n高清视频:")
                print(result['video_url_hd'])

            if 'video_url' in result and result['video_url']:
                print(f"\n普通视频:")
                print(result['video_url'])

            if 'cover_url' in result and result['cover_url']:
                print(f"\n封面图:")
                print(result['cover_url'])

            print("\n" + "-" * 60)
            download = input("是否下载视频? (y/n): ").strip().lower()
            if download == 'y':
                video_url = result.get('video_url_hd') or result.get('video_url')
                if video_url:
                    parser.download_video(video_url)
                else:
                    print("未找到可用的下载地址")
        else:
            print("\n解析失败，请检查链接是否正确")


if __name__ == '__main__':
    main()
