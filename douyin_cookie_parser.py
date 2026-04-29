#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音视频解析工具 - 使用浏览器Cookie
需要先登录抖音网页版获取cookie
"""

import os
import re
import json
import sqlite3
import requests
from pathlib import Path
from typing import Optional, Dict


class DouyinCookieParser:
    """使用浏览器Cookie解析抖音视频"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
        })
        self.cookies_loaded = False

    def load_chrome_cookies(self, domain: str = '.douyin.com') -> bool:
        """从Chrome浏览器加载cookies"""
        try:
            # Chrome cookie数据库路径
            local_app_data = os.environ.get('LOCALAPPDATA', '')
            cookie_path = Path(local_app_data) / 'Google' / 'Chrome' / 'User Data' / 'Default' / 'Cookies'

            if not cookie_path.exists():
                print(f"Chrome cookie文件不存在: {cookie_path}")
                return False

            # 读取cookie数据库
            conn = sqlite3.connect(str(cookie_path))
            cursor = conn.cursor()

            # 查询douyin.com的cookies
            cursor.execute(
                'SELECT name, value FROM cookies WHERE host_key LIKE ?',
                (f'%{domain}%',)
            )

            cookies = {}
            for name, value in cursor.fetchall():
                cookies[name] = value

            conn.close()

            if cookies:
                self.session.cookies.update(cookies)
                self.cookies_loaded = True
                print(f"已加载 {len(cookies)} 个cookies")
                return True
            else:
                print("未找到抖音相关cookies")
                return False

        except Exception as e:
            print(f"加载cookies失败: {e}")
            return False

    def load_manual_cookies(self, cookie_string: str) -> bool:
        """手动加载cookie字符串"""
        try:
            cookies = {}
            for item in cookie_string.split(';'):
                item = item.strip()
                if '=' in item:
                    name, value = item.split('=', 1)
                    cookies[name.strip()] = value.strip()

            if cookies:
                self.session.cookies.update(cookies)
                self.cookies_loaded = True
                print(f"已加载 {len(cookies)} 个cookies")
                return True

            return False

        except Exception as e:
            print(f"加载cookie失败: {e}")
            return False

    def extract_url(self, text: str) -> Optional[str]:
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

    def extract_video_id(self, url: str) -> Optional[str]:
        """提取视频ID"""
        if 'v.douyin.com' in url:
            try:
                resp = self.session.head(url, allow_redirects=True, timeout=10)
                url = resp.url
            except:
                return None

        match = re.search(r'/video/(\d+)', url)
        if match:
            return match.group(1)

        return None

    def get_video_info(self, video_id: str) -> Optional[Dict]:
        """获取视频信息"""
        url = f'https://www.douyin.com/video/{video_id}'

        try:
            resp = self.session.get(url, timeout=15)
            html = resp.text

            # 从页面中提取RENDER_DATA
            pattern = r'<script id="RENDER_DATA"[^>]*>(.*?)</script>'
            match = re.search(pattern, html, re.DOTALL)

            if match:
                from urllib.parse import unquote
                data_str = unquote(match.group(1))
                data = json.loads(data_str)
                return self.extract_from_render_data(data, video_id)

            return None

        except Exception as e:
            print(f"获取视频信息失败: {e}")
            return None

    def extract_from_render_data(self, data: Dict, video_id: str) -> Dict:
        """从RENDER_DATA中提取视频信息"""
        result = {
            'video_id': video_id,
            'video_url': None,
            'video_url_hd': None,
            'cover_url': None,
            'description': '',
            'author': {},
            'statistics': {},
        }

        def find_data(obj):
            if isinstance(obj, dict):
                # 查找视频URL
                if 'playApi' in obj:
                    result['video_url'] = obj['playApi']

                if 'play_addr' in obj and isinstance(obj['play_addr'], dict):
                    urls = obj['play_addr'].get('url_list', [])
                    if urls:
                        result['video_url'] = urls[0]

                # 查找描述
                if 'desc' in obj and isinstance(obj['desc'], str) and len(obj['desc']) > 3:
                    result['description'] = obj['desc']

                # 查找作者
                if 'nickname' in obj and 'unique_id' in obj:
                    result['author'] = {
                        'nickname': obj['nickname'],
                        'unique_id': obj['unique_id'],
                    }

                # 继续递归
                for v in obj.values():
                    find_data(v)

            elif isinstance(obj, list):
                for item in obj:
                    find_data(item)

        find_data(data)
        return result

    def parse(self, text: str) -> Optional[Dict]:
        """解析抖音视频"""
        url = self.extract_url(text)
        if not url:
            print("未找到有效的抖音链接")
            return None

        print(f"找到链接: {url}")

        video_id = self.extract_video_id(url)
        if not video_id:
            print("无法提取视频ID")
            return None

        print(f"视频ID: {video_id}")

        # 如果没有加载cookie，尝试自动加载
        if not self.cookies_loaded:
            print("正在尝试加载浏览器cookie...")
            if not self.load_chrome_cookies():
                print("提示: 请先在浏览器中登录抖音网页版")
                print("或者手动输入cookie字符串")

                cookie_input = input("请输入cookie (按Enter跳过): ").strip()
                if cookie_input:
                    self.load_manual_cookies(cookie_input)

        # 获取视频信息
        result = self.get_video_info(video_id)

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
    parser = DouyinCookieParser()

    print("=" * 60)
    print("抖音视频解析工具 (Cookie版)")
    print("=" * 60)
    print("\n请粘贴抖音分享内容:")

    user_input = input("\n> ").strip()

    if not user_input:
        return

    result = parser.parse(user_input)

    if result:
        print("\n" + "=" * 60)
        print("解析成功!")
        print("=" * 60)

        if result.get('description'):
            print(f"标题: {result['description']}")

        if result.get('author', {}).get('nickname'):
            print(f"作者: {result['author']['nickname']}")

        video_url = result.get('video_url_hd') or result.get('video_url')
        if video_url:
            print(f"\n视频地址:\n{video_url}")

            choice = input("\n是否下载? (y/n): ").strip().lower()
            if choice == 'y':
                filename = f"{result.get('video_id', 'video')}.mp4"
                parser.download(video_url, filename)
    else:
        print("\n解析失败")


if __name__ == '__main__':
    main()
