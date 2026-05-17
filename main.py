"""
WeChat Article Extractor
微信文章内容提取工具
"""
import asyncio
import re
import sys
from typing import Optional
import argparse

import httpx
from bs4 import BeautifulSoup
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


app = FastAPI(title="WeChat Article Extractor")


class ExtractorRequest(BaseModel):
    url: str


class Article(BaseModel):
    title: str
    author: str
    content: str
    content_html: str
    cover_image: Optional[str] = None
    publish_date: Optional[str] = None
    read_count: Optional[int] = None
    like_count: Optional[int] = None
    source_url: str


def extract_content_from_html(html: str) -> dict:
    """从微信文章页面 HTML 中提取内容"""
    soup = BeautifulSoup(html, 'lxml')

    # 尝试多种选择器定位正文
    selectors = [
        '#js_content',
        '.rich_media_content',
        '#img-content',
        '.article-content'
    ]

    content_div = None
    for selector in selectors:
        content_div = soup.select_one(selector)
        if content_div:
            break

    if not content_div:
        raise ValueError("无法定位文章正文内容")

    # 清理样式和脚本标签
    for tag in content_div.find_all(['style', 'script', 'iframe', 'form']):
        tag.decompose()

    # 提取图片真实地址
    for img in content_div.find_all('img'):
        data_src = img.get('data-src') or img.get('src')
        if data_src:
            img['src'] = data_src

    return {
        'content_html': str(content_div),
        'content_text': content_div.get_text(separator='\n', strip=True)
    }


async def fetch_wechat_article(url: str) -> Article:
    """获取微信文章内容"""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    }

    async with httpx.AsyncClient(follow_redirects=True, timeout=30) as client:
        response = await client.get(url, headers=headers)
        html = response.text

    soup = BeautifulSoup(html, 'lxml')

    # 提取标题
    title = ''
    title_tag = soup.select_one('#activity-name') or soup.select_one('.rich_media_title') or soup.title
    if title_tag:
        title = title_tag.get_text(strip=True)

    # 提取作者
    author = ''
    author_tag = soup.select_one('#js_name') or soup.select_one('.rich_media_meta_text')
    if author_tag:
        author = author_tag.get_text(strip=True)

    # 提取正文
    content_data = extract_content_from_html(html)

    # 尝试提取其他元信息
    publish_date = ''
    date_tag = soup.select_one('#publish_time') or soup.select_one('.rich_media_meta')
    if date_tag:
        publish_date = date_tag.get_text(strip=True)

    return Article(
        title=title,
        author=author,
        content=content_data['content_text'],
        content_html=content_data['content_html'],
        cover_image=None,
        publish_date=publish_date,
        source_url=url
    )


@app.post('/extract', response_model=Article)
async def extract_article(request: ExtractorRequest):
    """提取微信文章内容"""
    if 'mp.weixin.qq.com' not in request.url:
        raise HTTPException(status_code=400, detail="请提供有效的微信文章链接")

    try:
        article = await fetch_wechat_article(request.url)
        return article
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"提取失败: {str(e)}")


@app.get('/health')
async def health_check():
    """健康检查"""
    return {'status': 'ok'}


async def run_cli(url: str, output_format: str = 'text'):
    """命令行模式"""
    try:
        article = await fetch_wechat_article(url)

        if output_format == 'json':
            import json
            print(json.dumps(article.model_dump(), ensure_ascii=False, indent=2))
        elif output_format == 'markdown':
            print(f"# {article.title}\n")
            print(f"**作者**: {article.author}\n")
            if article.publish_date:
                print(f"**发布时间**: {article.publish_date}\n")
            print("---\n")
            print(article.content)
        else:
            print(f"标题: {article.title}")
            print(f"作者: {article.author}")
            print(f"发布时间: {article.publish_date}")
            print(f"\n正文:\n{article.content}")
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description='微信文章内容提取工具')
    parser.add_argument('url', nargs='?', help='微信文章链接')
    parser.add_argument('-o', '--output', choices=['text', 'markdown', 'json'], default='text', help='输出格式')
    parser.add_argument('--server', action='store_true', help='启动 Web 服务器')

    args = parser.parse_args()

    if args.server:
        import uvicorn
        uvicorn.run(app, host='0.0.0.0', port=8000)
    elif args.url:
        asyncio.run(run_cli(args.url, args.output))
    else:
        parser.print_help()


if __name__ == '__main__':
    main()