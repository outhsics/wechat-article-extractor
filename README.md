# WeChat Article Extractor

输入微信文章链接，自动提取完整内容（标题、作者、正文、封面图等）

## 功能

- 输入微信文章链接，自动提取：
  - 标题
  - 作者/公众号名称
  - 正文内容（HTML 或 Markdown）
  - 封面图
  - 发布时间
  - 阅读量、点赞数等
- 支持命令行工具
- 支持 Web API
- 支持 Docker 部署

## 安装

```bash
# 安装依赖
pip install -r requirements.txt

# 运行
python main.py
```

## 使用方法

### 命令行

```bash
# 提取单篇文章
python main.py "https://mp.weixin.qq.com/s/xxxxx"

# 输出 Markdown 格式
python main.py "https://mp.weixin.qq.com/s/xxxxx" -o markdown
```

### Web API

```bash
# 启动服务
python main.py --server

# API 调用
curl -X POST "http://localhost:8000/extract" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://mp.weixin.qq.com/s/xxxxx"}'
```

### Docker

```bash
# 构建
docker build -t wechat-extractor .

# 运行
docker run -p 8000:8000 wechat-extractor
```

## API 文档

启动后访问 http://localhost:8000/docs 查看 Swagger 文档。

## 技术栈

- Python 3.10+
- FastAPI - Web 框架
- Playwright / Requests - 网络请求
- BeautifulSoup - HTML 解析

## License

MIT