import os
import re
import time
from pathlib import Path
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv


def load_api_key() -> str:
    """从 .env 文件加载 API Key"""
    env_file = Path(__file__).parent / ".env"
    if not env_file.exists():
        raise FileNotFoundError("未找到 .env 文件，请在脚本同目录创建 .env 并写入 FAVICON_API=你的密钥")

    load_dotenv(env_file)
    api_key = os.getenv("FAVICON_API")
    if not api_key:
        raise ValueError("未在 .env 中找到 FAVICON_API 变量")
    return api_key


def extract_domain(url: str) -> str:
    """从网址提取干净的域名作为目录名"""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed = urlparse(url)
    domain = parsed.netloc or parsed.path

    # 移除端口
    domain = domain.split(":")[0]
    # 移除 www.
    if domain.startswith("www."):
        domain = domain[4:]

    # 清理非法文件名字符
    domain = re.sub(r'[<>:"/\\|？*]', '_', domain)
    return domain.strip("._-")


def fetch_favicon(url: str, size: int, api_key: str, max_retries: int = 2) -> bytes | None:
    """通过官方 API 获取网站图标"""
    base_url = "https://www.favicon.org.cn/api/get"

    params = {
        "url": url,
        "size": size,
        "key": api_key,
    }

    for attempt in range(max_retries + 1):
        try:
            response = requests.get(base_url, params=params, timeout=25)

            if response.status_code == 200:
                return response.content

            elif response.status_code == 400:
                print(f"  ❌ 400 参数错误（URL 格式非法）")
                return None
            elif response.status_code == 403:
                print(f"  ❌ 403 未授权（API Key 无效或域名不在白名单）")
                return None
            elif response.status_code == 404:
                print(f"  ❌ 404 未找到可用图标")
                return None
            elif response.status_code == 426:
                print(f"  ❌ 426 站点要求使用 HTTPS")
                return None
            elif response.status_code == 429:
                if attempt < max_retries:
                    wait = 2 ** attempt  # 指数退避
                    print(f"  ⚠️  429 频率限制，等待 {wait} 秒后重试...")
                    time.sleep(wait)
                    continue
                else:
                    print(f"  ❌ 429 请求频率过高")
                    return None
            elif response.status_code == 500:
                print(f"  ❌ 500 服务端内部错误")
                return None
            else:
                print(f"  ❌ 错误：HTTP {response.status_code}")
                return None

        except requests.exceptions.RequestException as e:
            print(f"  ❌ 请求异常: {e}")
            if attempt < max_retries:
                time.sleep(1)
                continue
            return None

    return None


def main():
    # 加载 API Key
    try:
        api_key = load_api_key()
    except (FileNotFoundError, ValueError) as e:
        print(f"❌ {e}")
        print("请确保 .env 文件内容类似：FAVICON_API=你的密钥")
        return

    # 用户输入
    website = input("请输入要获取图标的网址（例如：apple.com 或 https://github.com）：\n").strip()
    if not website:
        print("❌ 网址不能为空")
        return

    domain = extract_domain(website)
    icon_dir = Path(__file__).parent / "icon" / domain
    icon_dir.mkdir(parents=True, exist_ok=True)

    # 支持的尺寸（官方支持 16~512）
    sizes = [16, 32, 64, 128, 256, 512]

    print(f"\n正在为 {website} 获取图标...")
    print(f"保存目录：{icon_dir.relative_to(Path(__file__).parent)}")

    success_count = 0
    for size in sizes:
        icon_path = icon_dir / f"favicon-{size}x{size}.png"

        # 如果已存在则跳过
        if icon_path.exists():
            print(f"  ⏭️  {size}x{size} 已存在，跳过")
            success_count += 1
            continue

        print(f"  下载 {size}x{size} ...", end=" ")
        icon_data = fetch_favicon(website, size, api_key)

        if icon_data:
            with open(icon_path, "wb") as f:
                f.write(icon_data)
            print(f"✓ 保存成功")
            success_count += 1
        else:
            print("失败")

    print(f"\n✅ 完成！成功获取 {success_count}/{len(sizes)} 个图标")
    print(f"   目录位置：{icon_dir.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()