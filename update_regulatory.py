
import os
import json
import re
import argparse
import urllib.request
from pathlib import Path
from datetime import datetime, date, timedelta, timezone
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "regulatory.json"

MODEL = os.getenv("OPENAI_MODEL") or "gpt-5.6-luna"
VN_TZ = timezone(timedelta(hours=7))

SOURCES = [
    "sbv.gov.vn",
    "vbpl.vn",
    "congbao.chinhphu.vn",
    "vanban.chinhphu.vn",
    "chinhphu.vn",
    "thoibaonganhang.vn",
    "thuvienphapluat.vn",
    "luatvietnam.vn",
    "vneconomy.vn",
    "baodautu.vn"
]


def load_data():
    if DATA.exists():
        return json.loads(DATA.read_text(encoding="utf-8"))
    return []


def allowed_url(url):
    try:
        parsed = urlparse(url)
        host = parsed.hostname or ""
        return (
            parsed.scheme == "https"
            and any(
                host == domain or host.endswith("." + domain)
                for domain in SOURCES
            )
        )
    except Exception:
        return False


def generate(start, end, max_calls):

    api_key = os.environ["OPENAI_API_KEY"]

    prompt = f"""
Bạn là Regulatory Intelligence Agent của Piko,
chuyên theo dõi thay đổi pháp lý liên quan
đến quản trị rủi ro ngân hàng tại Việt Nam.

Khoảng thời gian rà soát:
Từ {start} đến hết {end}.

Tìm kiếm thông tin về:
- Thông tư mới của NHNN.
- Quyết định, công văn, văn bản hướng dẫn.
- Văn bản sửa đổi, bổ sung, thay thế.
- Dự thảo và thông tin lấy ý kiến chính sách.

Chỉ lựa chọn nội dung liên quan đến
ngân hàng hoặc tổ chức tín dụng, đặc biệt:

- Quản trị rủi ro tổng thể.
- Rủi ro tín dụng.
- Rủi ro thị trường.
- Rủi ro thanh khoản.
- Rủi ro hoạt động.
- Rủi ro công nghệ và AI.
- An toàn vốn và Basel.
- Kiểm soát nội bộ.
- ESG và rủi ro khí hậu.
- Tuân thủ.

Ưu tiên nguồn chính thức của NHNN,
Cơ sở dữ liệu quốc gia về văn bản pháp luật,
Công báo và Cổng thông tin Chính phủ.

Có thể sử dụng báo chí uy tín để bổ sung
thông tin nhưng phải phân biệt bài báo
với văn bản gốc.

NGUYÊN TẮC:

1. Không bịa văn bản, số hiệu hoặc ngày hiệu lực.
2. Phân biệt rõ dự thảo và văn bản đã ban hành.
3. Chỉ ghi nhận thông tin được công bố
   trong khoảng thời gian rà soát.
4. Nếu chưa xác định được ngày hoặc số hiệu,
   để trống trường tương ứng.
5. Không suy diễn dự thảo là nghĩa vụ tuân thủ.
6. Không bắt buộc phải có văn bản mới mỗi ngày.
7. Điểm mới phải dựa trên thông tin có căn cứ.
   Nếu chưa xác định được, nói rõ.
8. Trích dẫn URL thực tế từ kết quả tìm kiếm.
9. Không tự tạo đường dẫn.
10. Nếu không tìm thấy thông tin phù hợp,
    trả về danh sách rỗng.

Mỗi văn bản phân tích đúng 4 nội dung:

- Nội dung trọng tâm.
- Điểm mới.
- Mốc thời gian.
- Hàm ý đối với ngân hàng/TCTD.

Viết bằng tiếng Việt, chuyên nghiệp,
ngắn gọn, khách quan và có trọng tâm.

Trả về duy nhất một JSON array,
không có Markdown, theo cấu trúc:

[
  {{
    "title": "Tên văn bản",
    "number": "Số hiệu văn bản",
    "type": "Thông tư/Quyết định/Công văn/Dự thảo",
    "status": "Ban hành mới/Sửa đổi, bổ sung/Dự thảo",
    "category": "Lĩnh vực rủi ro",
    "issuer": "Cơ quan ban hành",
    "publishedDate": "YYYY-MM-DD",
    "issuedDate": "YYYY-MM-DD hoặc chuỗi rỗng",
    "effectiveDate": "YYYY-MM-DD hoặc chuỗi rỗng",
    "summary": "Nội dung trọng tâm",
    "changes": "Điểm mới",
    "timeline": "Mốc thời gian",
    "implications": "Hàm ý đối với ngân hàng/TCTD",
    "documentUrl": "URL văn bản gốc hoặc chuỗi rỗng",
    "sources": [
      {{
        "title": "Tên nguồn",
        "url": "URL thực tế"
      }}
    ]
  }}
]
"""

    payload = {
        "model": MODEL,
        "input": prompt,
        "store": False,         "include": ["web_search_call.action.sources"],
        "tools": [
            {
                "type": "web_search",
                "search_context_size": "medium"
            }
        ],
        "tool_choice": "required",
        "max_tool_calls": max_calls,
        "max_output_tokens": 8000
    }

    request = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urllib.request.urlopen(
        request, timeout=600
    ) as response:
        result = json.load(response)

    if result.get("status") != "completed":
        raise RuntimeError("API response not completed")

    texts = []
    cited_urls = set()

    for search_item in result.get("output", []):
        if search_item.get("type") == "web_search_call":
            action = search_item.get("action") or {}
            for source in action.get("sources") or []:
                if isinstance(source, dict):
                    url = source.get("url")
                    if url:
                        cited_urls.add(url)

    for item in result.get("output", []):
        for content in item.get("content", []):
            if content.get("type") == "output_text":
                texts.append(content.get("text", ""))

                for annotation in content.get(
                    "annotations", []
                ):
                    if annotation.get("type") == "url_citation":
                        cited_urls.add(annotation.get("url", ""))

    raw = "\n".join(texts).strip()

    raw = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        raw
    ).strip()

    records = json.loads(raw)

    if not isinstance(records, list):
        raise ValueError("Invalid regulatory data")

    print(f"AI returned records: {len(records)}")
    print(f"Citation URLs found: {len(cited_urls)}")

    for candidate in records:
        if isinstance(candidate, dict):
            print("Candidate:", candidate.get("title"))
            print("Published:", candidate.get("publishedDate"))
            print("Sources:", candidate.get("sources"))

    verified = []

    for item in records:

        if not isinstance(item, dict):
            continue

        if not item.get("title"):
            continue

        try:
            published = date.fromisoformat(
                item.get("publishedDate", "")
            )
            if not start <= published <= end:
                continue
        except (ValueError, TypeError):
            continue

        sources = [
            source
            for source in item.get("sources", [])
            if isinstance(source, dict)
            and allowed_url(source.get("url", ""))
            and source.get("url") in cited_urls
        ]

        document_url = item.get("documentUrl", "")

        if (
            not allowed_url(document_url)
            or document_url not in cited_urls
        ):
            document_url = ""

        if not sources and not document_url:
            continue

        item["sources"] = sources
        item["documentUrl"] = document_url
        item["updatedAt"] = datetime.now(VN_TZ).isoformat()

        verified.append(item)

    return verified


def record_key(item):
    issuer = str(item.get("issuer") or "").lower().strip()
    number = str(item.get("number") or "").lower().strip()
    status = str(item.get("status") or "").lower().strip()

    if number:
        return issuer + "|" + number + "|" + status

    title = str(item.get("title") or "").lower().strip()
    title = re.sub(r"\s+", " ", title)

    return issuer + "|" + title + "|" + status


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        choices=["daily", "backfill", "preview"],
        default="daily"
    )

    args = parser.parse_args()
    today = datetime.now(VN_TZ).date()

    if args.mode in ["backfill", "preview"]:
        start = date(2026, 12, 8)
        end = date(2026, 12, 16)
        max_calls = 10
    else:
        start = today - timedelta(days=1)
        end = today
        max_calls = 5

    print(f"Mode: {args.mode}")
    print(f"Period: {start} - {end}")
    print(f"Max search tool calls: {max_calls}")

    old = load_data()

    if args.mode == "preview":
        print(f"Existing records: {len(old)}")
        print("Preview only. No API call.")
        return

    new = generate(start, end, max_calls)

    merged = {
        record_key(item): item
        for item in old
    }

    for item in new:
        key = record_key(item)
        previous = merged.get(key, {})
        merged[key] = {
            **previous,
            **item
        }

    output = sorted(
        merged.values(),
        key=lambda item: item.get("publishedDate", ""),
        reverse=True
    )

    temporary = DATA.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            output,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    temporary.replace(DATA)

    print(f"Records collected: {len(new)}")
    print(f"Total regulatory records: {len(output)}")


if __name__ == "__main__":
    main()
