#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音视频解析工具 v2
使用多种方法尝试解析视频
"""

import re
import json
import requests
from urllib.parse import unquote


class DouyinParserV2:
    """抖音视频解析器 v2"""

    def __init__(self):
        self.session = requests.Session()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
        }
        self.session.headers.update(self.headers)

    def extract_video_id(self, url: str) -> str:
        """提取视频ID"""
        # 处理短链接
        if 'v.douyin.com' in url:
            try:
                resp = self.session.head(url, allow_redirects=True, timeout=10)
                url = resp.url
            except Exception as e:
                print(f"解析短链接失败: {e}")
                return None

        # 提取ID
        patterns = [
            r'/video/(\d+)',
            r'/share/video/(\d+)',
            r'modal_id=(\d+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)

        return None

    def get_page_data(self, video_id: str) -> dict:
        """从网页获取视频数据"""
        url = f'https://www.douyin.com/video/{video_id}'

        headers = {
            **self.headers,
            'Referer': 'https://www.douyin.com/',
        }

        try:
            resp = self.session.get(url, headers=headers, timeout=15)
            html = resp.text

            # 方法1: 查找RENDER_DATA
            pattern = r'<script id="RENDER_DATA"[^>]*>(.*?)</script>'
            match = re.search(pattern, html, re.DOTALL)
            if match:
                data_str = unquote(match.group(1))
                return json.loads(data_str)

            # 方法2: 查找SSR_DATA
            pattern2 = r'window\._SSR_DATA\s*=\s*({.*?})\s*;'
            match2 = re.search(pattern2, html, re.DOTALL)
            if match2:
                return json.loads(match2.group(1))

            # 方法3: 查找INIT_PROPS
            pattern3 = r'window\._INIT_PROPS_\s*=\s*({.*?})\s*;'
            match3 = re.search(pattern3, html, re.DOTALL)
            if match3:
                return json.loads(match3.group(1))

            return None

        except Exception as e:
            print(f"获取页面失败: {e}")
            return None

    def extract_video_info(self, data: dict, video_id: str) -> dict:
        """从页面数据中提取视频信息"""
        if not data:
            return None

        result = {
            'video_id': video_id,
            'video_url': None,
            'video_url_hd': None,
            'cover_url': None,
            'description': '',
            'author': {},
            'statistics': {},
        }

        # 递归查找视频URL
        def find_video_urls(obj, path=''):
            if isinstance(obj, dict):
                # 查找play_addr
                if 'play_addr' in obj:
                    play_addr = obj['play_addr']
                    if isinstance(play_addr, dict) and 'url_list' in play_addr:
                        urls = play_addr['url_list']
                        if urls:
                            if 'video_url' not in result or not result['video_url']:
                                result['video_url'] = urls[0]

                # 查找高清地址
                if 'play_addr_h265' in obj:
                    play_addr = obj['play_addr_h265']
                    if isinstance(play_addr, dict) and 'url_list' in play_addr:
                        urls = play_addr['url_list']
                        if urls:
                            result['video_url_hd'] = urls[0]

                # 查找封面
                if 'cover' in obj and isinstance(obj['cover'], dict):
                    cover = obj['cover']
                    if 'url_list' in cover and cover['url_list']:
                        result['cover_url'] = cover['url_list'][0]

                # 查找描述
                if 'desc' in obj and isinstance(obj['desc'], str) and len(obj['desc']) > 5:
                    if not result['description']:
                        result['description'] = obj['desc']

                # 查找作者信息
                if 'author' in obj and isinstance(obj['author'], dict):
                    author = obj['author']
                    if 'nickname' in author:
                        result['author']['nickname'] = author['nickname']
                    if 'unique_id' in author:
                        result['author']['unique_id'] = author['unique_id']

                # 查找统计数据
                if 'statistics' in obj and isinstance(obj['statistics'], dict):
                    stats = obj['statistics']
                    result['statistics'] = {
                        'digg_count': stats.get('digg_count', 0),
                        'comment_count': stats.get('comment_count', 0),
                        'share_count': stats.get('share_count', 0),
                        'play_count': stats.get('play_count', 0),
                    }

                # 继续递归
                for key, value in obj.items():
                    find_video_urls(value, f'{path}.{key}')

            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    find_video_urls(item, f'{path}[{i}]')

        find_video_urls(data)
        return result if result['video_url'] else None

    def parse(self, url: str) -> dict:
        """解析视频"""
        print(f"正在解析: {url}")

        # 提取视频ID
        video_id = self.extract_video_id(url)
        if not video_id:
            print("无法提取视频ID")
            return None

        print(f"视频ID: {video_id}")

        # 获取页面数据
        data = self.get_page_data(video_id)
        if not data:
            print("无法获取页面数据")
            return None

        # 提取视频信息
        result = self.extract_video_info(data, video_id)
        if result:
            print(f"解析成功!")
        else:
            print("无法提取视频信息")

        return result

    def download(self, url: str, filename: str = None) -> bool:
        """下载视频"""
        if not filename:
            filename = 'douyin_video.mp4'

        try:
            print(f"正在下载: {filename}")
            resp = self.session.get(url, stream=True, timeout=30)
            resp.raise_for_status()

            with open(filename, 'wb') as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)

            print(f"下载完成: {filename}")
            return True

        except Exception as e:
            print(f"下载失败: {e}")
            return False


def main():
    """主函数"""
    parser = DouyinParserV2()

    print("=" * 60)
    print("抖音视频解析工具 v2")
    print("=" * 60)

    url = input("\n请输入抖音视频链接: ").strip()

    if not url:
        print("请输入有效的链接")
        return

    result = parser.parse(url)

    if result:
        print("\n" + "=" * 60)
        print("视频信息")
        print("=" * 60)

        if result.get('description'):
            print(f"标题: {result['description']}")

        if result.get('author', {}).get('nickname'):
            print(f"作者: {result['author']['nickname']}")

        if result.get('statistics'):
            stats = result['statistics']
            print(f"点赞: {stats.get('digg_count', 0)}")
            print(f"评论: {stats.get('comment_count', 0)}")
            print(f"分享: {stats.get('share_count', 0)}")
            print(f"播放: {stats.get('play_count', 0)}")

        print("\n" + "-" * 60)
        print("下载地址:")

        if result.get('video_url_hd'):
            print(f"\n[高清] {result['video_url_hd']}")

        if result.get('video_url'):
            print(f"\n[普通] {result['video_url']}")

        if result.get('cover_url'):
            print(f"\n[封面] {result['cover_url']}")

        # 下载视频
        print("\n" + "-" * 60)
        choice = input("是否下载视频到当前目录? (y/n): ").strip().lower()

        if choice == 'y':
            video_url = result.get('video_url_hd') or result.get('video_url')
            if video_url:
                # 生成文件名
                author = result.get('author', {}).get('nickname', 'unknown')
                desc = result.get('description', 'video')[:30]
                # 清理文件名中的非法字符
                safe_name = re.sub(r'[<>:"/\\|?*]', '_', f"{author}_{desc}")
                filename = f"{safe_name}.mp4"

                parser.download(video_url, filename)
            else:
                print("未找到可用的下载地址")

    else:
        print("\n解析失败，可能原因:")
        print("1. 链接格式不正确")
        print("2. 视频已被删除或设为私密")
        print("3. 抖音API限制")


if __name__ == '__main__':
    main()
