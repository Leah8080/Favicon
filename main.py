import os
import re
from pathlib import Path
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv


def load_api_key() -> str:
    """从 .env 文件加载 API Key"""
    env_file = Path(__file__).parent / ".env"
    if not env_file.exists():
        raise FileNotFoundError("未找到 .env 文件，请确保 API Key 已配置")

    load_dotenv(env_file)
    api_key = os.getenv("FAVICON_API")
    if not api_key:
        raise ValueError("未在 .env 中找到 FAVICON_API 变量")
    return api_key


def extract_domain(url: str) -> str:
    """从网址提取域名作为目录名"""
    # 如果没有协议前缀，添加 https://
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed = urlparse(url)
    domain = parsed.netloc or parsed.path

    # 移除端口号
    domain = domain.split(":")[0]

    # 移除 www. 前缀
    if domain.startswith("www."):
        domain = domain[4:]

    # 替换非法文件名字符
    domain = re.sub(r'[<>:"/\\|？*]', '_', domain)

    return domain


def fetch_favicon(url: str, size: int, api_key: str) -> bytes | None:
    """通过 API 获取网站图标"""
    base_url = "https://favicon.org.cn/get.php"
    params = {
        "url": url,
        "size": size,
        "key": api_key,
    }

    response = requests.get(base_url, params=params, timeout=30)

    if response.status_code == 200:
        return response.content
    elif response.status_code == 403:
        print(f"  ❌ 403 未授权：API Key 无效或缺失")
    elif response.status_code == 404:
        print(f"  ❌ 404 未找到可用图标")
    elif response.status_code == 429:
        print(f"  ❌ 429 请求频率过高，请稍后重试")
    else:
        print(f"  ❌ 错误：HTTP {response.status_code}")
    return None


def main():
    # 加载 API Key
    try:
        api_key = load_api_key()
    except (FileNotFoundError, ValueError) as e:
        print(f"错误：{e}")
        return

    # 提示用户输入网址
    website = input("请输入要获取图标的网址（例如：apple.com 或 https://github.com）：\n").strip()
    if not website:
        print("错误：网址不能为空")
        return

    # 提取域名作为目录名
    domain = extract_domain(website)

    # 创建以域名命名的目录
    icon_dir = Path(__file__).parent / "icon" / domain
    icon_dir.mkdir(parents=True, exist_ok=True)

    # 不同尺寸
    sizes = [16, 32, 64, 128, 256]

    print(f"\n正在获取 {website} 的图标...")

    success_count = 0
    for size in sizes:
        print(f"  下载 {size}x{size} ...", end=" ")
        icon_data = fetch_favicon(website, size, api_key)
        if icon_data:
            icon_path = icon_dir / f"favicon-{size}x{size}.png"
            with open(icon_path, "wb") as f:
                f.write(icon_data)
            print(f"✓ 保存到 {icon_path.relative_to(Path(__file__).parent)}")
            success_count += 1
        else:
            print("失败")

    print(f"\n完成！成功获取 {success_count}/{len(sizes)} 个图标，保存在 {icon_dir.relative_to(Path(__file__).parent)} 目录下")


if __name__ == "__main__":
    main()
