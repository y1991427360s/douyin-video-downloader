#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音视频解析工具 - 使用第三方API
"""

import re
import json
import requests
from typing import Optional, Dict


class DouyinParserAPI:
    """使用第三方API解析抖音视频"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        })

    def extract_url(self, text: str) -> Optional[str]:
        """从文本中提取URL"""
        # 匹配抖音链接
        patterns = [
            r'https?://v\.douyin\.com/[A-Za-z0-9]+/?',
            r'https?://www\.douyin\.com/video/\d+',
            r'https?://www\.iesdouyin\.com/share/video/\d+',
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)

        return None

    def extract_video_id(self, url: str) -> Optional[str]:
        """提取视频ID"""
        # 处理短链接
        if 'v.douyin.com' in url:
            try:
                resp = self.session.head(url, allow_redirects=True, timeout=10)
                url = resp.url
            except:
                return None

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

    def parse_with_api(self, url: str) -> Optional[Dict]:
        """使用第三方API解析"""

        # 公共解析API列表
        apis = [
            {
                'url': 'https://api.douyin.wtf/api?url={url}&minimal=true',
                'headers': {'Accept': 'application/json'},
            },
            {
                'url': 'https://api.tikhub.io/api/v1/douyin/web/fetch_one_video_by_share_url?url={url}',
                'headers': {'Accept': 'application/json'},
            },
        ]

        for api in apis:
            try:
                api_url = api['url'].format(url=url)
                print(f"尝试API: {api_url[:60]}...")

                resp = self.session.get(
                    api_url,
                    headers=api.get('headers', {}),
                    timeout=20
                )

                if resp.status_code == 200:
                    data = resp.json()
                    if data and not data.get('error'):
                        return data

            except Exception as e:
                print(f"  API请求失败: {e}")
                continue

        return None

    def extract_from_html(self, html: str) -> Optional[Dict]:
        """从HTML中提取视频信息"""
        # 查找视频URL
        video_patterns = [
            r'"playAddr"\s*:\s*"([^"]+)"',
            r'"play_addr"\s*:\s*\{[^}]*"url_list"\s*:\s*\["([^"]+)"',
            r'playApi\s*=\s*"([^"]+)"',
        ]

        for pattern in video_patterns:
            match = re.search(pattern, html)
            if match:
                video_url = match.group(1).replace('\\u002F', '/')
                return {'video_url': video_url}

        return None

    def parse(self, input_text: str) -> Optional[Dict]:
        """解析抖音视频"""
        # 提取URL
        url = self.extract_url(input_text)
        if not url:
            print("未找到有效的抖音链接")
            return None

        print(f"找到链接: {url}")

        # 提取视频ID
        video_id = self.extract_video_id(url)
        if video_id:
            print(f"视频ID: {video_id}")

        # 尝试使用API解析
        result = self.parse_with_api(url)

        if result:
            return self.normalize_result(result, video_id)

        return None

    def normalize_result(self, data: Dict, video_id: str) -> Dict:
        """标准化返回结果"""
        # 根据不同API的返回格式提取信息
        result = {
            'video_id': video_id,
            'video_url': None,
            'video_url_hd': None,
            'cover_url': None,
            'description': '',
            'author': {},
            'statistics': {},
        }

        # 尝试从不同格式中提取
        if 'video_url' in data:
            result['video_url'] = data['video_url']

        if 'nwm_video_url' in data:
            result['video_url'] = data['nwm_video_url']

        if 'video' in data and isinstance(data['video'], dict):
            video = data['video']
            if 'play_addr' in video:
                result['video_url'] = video['play_addr']

        if 'author' in data:
            result['author'] = data['author']

        if 'desc' in data:
            result['description'] = data['desc']

        if 'statistics' in data:
            result['statistics'] = data['statistics']

        return result

    def download(self, url: str, filename: str) -> bool:
        """下载视频"""
        try:
            print(f"正在下载: {filename}")
            resp = self.session.get(url, stream=True, timeout=60)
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
    parser = DouyinParserAPI()

    print("=" * 60)
    print("抖音视频解析工具")
    print("=" * 60)
    print("\n请粘贴抖音分享内容（包含链接）:")
    print("示例: 2.82 复制打开抖音... https://v.douyin.com/xxxxx")

    user_input = input("\n> ").strip()

    if not user_input:
        print("输入为空")
        return

    result = parser.parse(user_input)

    if result:
        print("\n" + "=" * 60)
        print("解析结果")
        print("=" * 60)

        if result.get('description'):
            print(f"标题: {result['description']}")

        if result.get('author', {}).get('nickname'):
            print(f"作者: {result['author']['nickname']}")

        if result.get('video_url'):
            print(f"\n视频地址: {result['video_url']}")

        if result.get('video_url_hd'):
            print(f"高清地址: {result['video_url_hd']}")

        # 下载
        video_url = result.get('video_url_hd') or result.get('video_url')
        if video_url:
            print("\n" + "-" * 60)
            choice = input("是否下载视频到当前目录? (y/n): ").strip().lower()
            if choice == 'y':
                filename = f"{result.get('video_id', 'video')}.mp4"
                parser.download(video_url, filename)
    else:
        print("\n解析失败")


if __name__ == '__main__':
    main()
