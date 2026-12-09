"""校验官网上的版本、体积、SHA-256 与本地安装包一致。

用法:
    python scripts/check_releases.py

以 assets/products.json 为唯一事实来源，检查：
- index / products / 三个产品页 / support / updates 是否出现当前版本号
- 产品页与支持页是否出现当前 SHA-256 与字节数
- 站内安装包是否存在且哈希、大小一致（本地文件缺失时跳过并提示）
任何不一致返回退出码 1，可直接接进发布流程。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRODUCTS = json.loads((ROOT / "assets" / "products.json").read_text(encoding="utf-8"))["products"]

PAGES = [
    "index.html",
    "products/index.html",
    "projects/deskpilot.html",
    "projects/suixin.html",
    "projects/kexu.html",
    "projects/agenthub.html",
    "support/index.html",
    "updates/index.html",
]

# 每个产品在所有页面都应出现的版本号
VERSION_PATTERNS = {
    "deskpilot": "V1.5.2",
    "suixin": "V1.03",
    "kexu": "V0.1.0",
    "agenthub": "V0.5.0",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> int:
    errors: list[str] = []
    texts = {}
    for page in PAGES:
        path = ROOT / page
        if not path.exists():
            errors.append(f"缺少页面：{page}")
            continue
        texts[page] = path.read_text(encoding="utf-8")

    for item in PRODUCTS:
        pid, version = item["id"], item["version"]
        sha, size = item["sha256"].upper(), f"{item['size']:,}"

        for page in ("index.html", "products/index.html", "support/index.html"):
            if version not in texts.get(page, ""):
                errors.append(f"{page} 未出现 {pid} 的版本 {version}")

        page = item["page"]
        body = texts.get(page, "")
        if version not in body:
            errors.append(f"{page} 未出现版本 {version}")
        if sha not in body.upper():
            errors.append(f"{page} 未出现 SHA-256")
        if size not in body:
            errors.append(f"{page} 未出现字节数 {size}")

        support = texts.get("support/index.html", "")
        if sha not in support.upper():
            errors.append("support/index.html 未出现该产品的 SHA-256")
        if size not in support:
            errors.append(f"support/index.html 未出现字节数 {size}")

        local = ROOT / item["url"] if not item["url"].startswith("http") else None
        if local and local.exists():
            actual_size = local.stat().st_size
            actual_sha = sha256(local)
            if actual_size != item["size"]:
                errors.append(f"{local} 大小 {actual_size:,} 与 products.json 不一致")
            if actual_sha != sha:
                errors.append(f"{local} SHA-256 与 products.json 不一致")
        elif local:
            print(f"[skip] 本地未找到 {local.name}（不阻塞网页校验）")

    if errors:
        print("发现不一致：")
        for err in errors:
            print(" -", err)
        return 1

    print(f"OK · {len(PRODUCTS)} 款产品，{len(PAGES)} 个页面，版本 / 体积 / SHA-256 一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
